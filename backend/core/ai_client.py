"""调用 DeepSeek(OpenAI 兼容)：①规划大纲+反问 ②按字段写内容 ③专家模式直接填字段。"""
import json
import re
import time

from openai import OpenAI

from settings import DEFAULT_MAX_TOKENS, DEFAULT_TEMPERATURE, DATA_HOME
from core.config import get_active_provider, get_provider_config, resolve_api_key

_DEBUG_LOG = DATA_HOME / "ai_debug.log"


def _log(tag: str, text: str) -> None:
    """把 AI 原始返回写进调试日志，便于定位问题（截断防爆）。"""
    try:
        with open(_DEBUG_LOG, "a", encoding="utf-8") as f:
            f.write(f"\n===== {tag} {time.strftime('%H:%M:%S')} =====\n{text[:4000]}\n")
    except Exception:
        pass


def _client_and_cfg():
    provider = get_active_provider()
    cfg = get_provider_config(provider)
    api_key = resolve_api_key(provider)
    if not api_key:
        raise RuntimeError(f"未配置 {provider} 的 API Key，请在设置里填写。")
    return OpenAI(api_key=api_key, base_url=cfg.get("base_url")), cfg


def _extract_json(raw: str) -> dict:
    s = (raw or "").strip()
    if s.startswith("```"):
        s = re.sub(r"^```(?:json)?", "", s).strip()
        if s.endswith("```"):
            s = s[:-3].strip()
    try:
        return json.loads(s)
    except Exception:
        m = re.search(r"(\{.*\}|\[.*\])", s, re.S)
        if m:
            return json.loads(m.group(1))
        raise


# 非推理的“快模型”，用于填字段等纯格式化任务：不烧思考 token、几乎不会被截断。
# 可在 settings.yaml 用 write_model 覆盖；缺省回退到 flash。
_FALLBACK_WRITE_MODEL = "deepseek-v4-flash"


def _chat_json(system: str, user: str, max_tokens: int | None = None,
               model: str | None = None) -> dict:
    client, cfg = _client_and_cfg()
    use_model = model or cfg.get("model", _FALLBACK_WRITE_MODEL)
    resp = client.chat.completions.create(
        model=use_model,
        temperature=cfg.get("temperature", DEFAULT_TEMPERATURE),
        max_tokens=max_tokens or cfg.get("max_tokens", DEFAULT_MAX_TOKENS),
        response_format={"type": "json_object"},
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}],
    )
    choice = resp.choices[0]
    raw = choice.message.content or ""
    finish = getattr(choice, "finish_reason", "")
    _log(f"resp finish={finish} model={use_model}", raw)
    if finish == "length":
        _log("WARN", "输出被 max_tokens 截断！应减小批量或调大 max_tokens。")
    try:
        return _extract_json(raw)
    except Exception as e:
        _log("PARSE_FAIL", f"{e}\nRAW>>>{raw}")
        raise RuntimeError(f"AI 返回不是有效 JSON（可能被截断，finish={finish}）：{str(e)[:80]}")

_SYSTEM = """你是专业的中文 PPT 文案撰写助手。用户会给你一个主题，以及若干张幻灯片，每张幻灯片有若干"字段"需要填写。
要求：
1. 紧扣主题，为每个字段写出贴切、凝练、可直接放进 PPT 的文字。
2. 严格遵守每个字段的字数上限(budget)：标题尽量短、有力；正文可分点，用换行 \\n 分隔多行。
3. 参考字段的原始示例(sample)体会它在版式中的角色(是大标题、副标题还是正文)，但内容要换成主题相关。
4. 遵循每页的"用途说明"(desc)。
5. 不要输出 Markdown 符号(#、* 等)，PPT 里不需要。
只返回 JSON，格式：{"pages": {"<页号>": {"<字段id>": "文字"}}}，不要任何额外解释。"""


def _build_user_prompt(topic: str, pages: list[dict], instructions: str) -> str:
    lines = [f"主题：{topic}"]
    if instructions.strip():
        lines.append(f"补充要求：{instructions.strip()}")
    lines.append("\n需要填写的幻灯片：")
    for pg in pages:
        lines.append(f"\n【页号 {pg['index']}】用途：{pg.get('desc','') or '（无）'}")
        for f in pg.get("fields", []):
            role = "大标题" if f.get("is_title") else "文本"
            extra = ""
            if f.get("role"):
                extra += f"，作用:{f['role']}"
            if f.get("intent"):
                extra += f"，该填:{f['intent']}"
            if f.get("style_locked"):
                extra += "，[保持原风格]"
            lines.append(
                f"  - 字段id {f['id']}（{role}，{role}名:{f.get('name','')}，"
                f"字数上限 {f.get('budget', 20)}，建议{f.get('lines',1)}行{extra}）"
                f" 原示例：{(f.get('sample','') or '').replace(chr(10),'/')[:40]}"
            )
    lines.append('\n请输出 JSON：{"pages": {"页号": {"字段id": "文字"}}}')
    return "\n".join(lines)


def fill_fields(topic: str, pages: list[dict], instructions: str = "") -> dict[int, dict[int, str]]:
    # 专家模式批量填字段，同样是纯格式化任务 → 走非推理快模型，避免批量被截断。
    _, cfg = _client_and_cfg()
    write_model = cfg.get("write_model") or _FALLBACK_WRITE_MODEL
    data = _chat_json(_SYSTEM, _build_user_prompt(topic, pages, instructions), model=write_model)
    pages_obj = data.get("pages", data)  # 兼容模型直接返回 {页号:{...}}

    out: dict[int, dict[int, str]] = {}
    for k, v in pages_obj.items():
        try:
            idx = int(k)
        except (TypeError, ValueError):
            continue
        if not isinstance(v, dict):
            continue
        field_map: dict[int, str] = {}
        for fk, fv in v.items():
            try:
                field_map[int(fk)] = "" if fv is None else str(fv)
            except (TypeError, ValueError):
                continue
        out[idx] = field_map
    return out


# ════════════════════════════════════════════════════════════════════════════
# 向导式：①规划（选模板+大纲+反问）  ②按大纲写内容
# ════════════════════════════════════════════════════════════════════════════

_PLAN_SYSTEM = """你是资深 PPT 策划。用户会给你一篇文章，以及若干可用模板。每个模板由若干"版式页"组成，
每个版式页有：页号(index)、角色(role: cover封面/section章节/profile人物/content正文/closing结尾)、
版式积木类型(block_type)、用途说明(purpose/desc)、是否带图(has_media)、可填字段(fields)。

block_type 是这页版面的精确定位，按它来选页（比它的粗角色 role 更准）：
  cover封面 / chapter-divider章节分隔 / topic-grid-N 含N个并列卡片的总览页 /
  long-body 容纳一整段长正文 / body-with-points 正文+要点清单 / two-column 左右两栏 /
  quote 金句/单句强调 / closing 结尾。没有 block_type 的页就按 role 和字段容量判断。

你的任务：
1. 通读文章，从可用模板里选出最合适的一个(template_id)，简述理由(reason)。
2. 设计一份完整大纲 outline：有序的"输出页"列表。每个输出页指定复用哪个版式页(src=该模板的页号)，
   并给出这一页的标题(title)和内容要点(brief，简述这页要讲什么)。
   - 同一个版式页可以反复使用(比如正文页用很多次)，用几页模板拼出几十页的完整 PPT。
   - 第一页通常用 cover，最后用 closing；中间按文章逻辑铺排，可插入 chapter-divider 分隔。
   - 按内容形态选 block_type：成段论述→long-body；几条并列要点→topic-grid-N / body-with-points；
     金句/过渡→quote；新章节开头→chapter-divider。topic-grid-N 这类并列页，brief 里要说清这页放哪几个并列要点。
   - **重要：这些模板是海报风，每页文字容量很小（看每个字段的字数上限budget就知道）。所以宁可多用页数、一页只讲一个要点，也不要把大量信息硬塞进一页。**
   - 正文优先选 budget 较大、字段较多的版式页来承载内容；budget 很小或只有标题的页用于封面/章节分隔/金句。
   - 一段较长的文章内容要拆成多页来表达。页数可以比"自然段数"更多。(若用户给了 target_pages 就尽量贴近，否则按上述原则把信息铺开)
3. 列出 questions：为了把 PPT 做得更好，你还想向用户确认/补充的问题(如受众、风格、要突出的重点、缺失的数据等)，3-6 条。

只返回 JSON：
{"template_id":"...","reason":"...","target_pages":N,
 "outline":[{"src":页号,"title":"...","brief":"..."}],
 "questions":["...","..."]}"""

_WRITE_SYSTEM = """你是专业 PPT 文案。根据文章、用户补充答复和既定大纲，为每一页的每个字段写出可直接放进 PPT 的文字。
要求：
1. 紧扣该页 title/brief 和文章内容；严格遵守每个字段的字数上限(budget)；标题短而有力；正文可用 \n 分多行/分点；不要 Markdown 符号。
2. 每个给出的字段 id 都必须填，不要留空、不要照抄原示例占位词。
3. 字段的"原示例"若是英文占位（如 NAMENAME/TITLE/UID/PART.1/SECTION/DEFENDER 等），说明这是个槽位：
   请按它在页面里的角色填入贴合主题的内容——人名槽填名字(可中/英)、职称槽填头衔、编号槽填合理编号、栏目槽填栏目名，
   与该页其它内容呼应，别留下 NAMENAME 这种占位词。
只返回 JSON：{"slides":[{"seq":序号,"src":页号,"values":{"字段id":"文字"}}]}，slides 顺序与输入一致。"""


def plan_deck(article: str, menu: list[dict], target_pages: int | None = None,
              constraints: str = "") -> dict:
    lines = []
    if target_pages:
        lines.append(f"用户期望页数：约 {target_pages} 页")
    if constraints.strip():
        lines.append(f"用户补充要求：{constraints.strip()}")
    lines.append("\n=== 可用模板 ===")
    for t in menu:
        lines.append(f"\n模板 id={t['id']}  名称={t['name']}  共{t['page_count']}页")
        for p in t["pages"]:
            fs = "、".join(f"{f['name']}({'标题' if f['is_title'] else '正文'}≤{f['budget']})"
                          for f in p["fields"]) or "无可填字段"
            bt = f" 积木:{p['block_type']}" if p.get("block_type") else ""
            purpose = p.get("purpose") or p.get("desc", "")
            lines.append(f"  页{p['index']} [{p['role']}]{bt}{'带图' if p['has_media'] else ''} "
                         f"用途:{purpose[:50]} 字段:{fs}")
    lines.append("\n=== 文章 ===\n" + article.strip())
    data = _chat_json(_PLAN_SYSTEM, "\n".join(lines))
    # 规整
    outline = []
    for it in data.get("outline", []):
        try:
            outline.append({"src": int(it["src"]),
                            "title": str(it.get("title", "")),
                            "brief": str(it.get("brief", ""))})
        except (KeyError, TypeError, ValueError):
            continue
    return {
        "template_id": str(data.get("template_id", "")),
        "reason": str(data.get("reason", "")),
        "target_pages": data.get("target_pages") or len(outline),
        "outline": outline,
        "questions": [str(q) for q in data.get("questions", []) if str(q).strip()],
    }


_WRITE_ONE_SYSTEM = """你是专业 PPT 文案。下面只给你【一页】幻灯片的信息，请为这一页的每个字段写出可直接放进 PPT 的文字。
要求：
1. 紧扣该页标题/要点和文章内容；标题短而有力；正文类字段写得充实但**务必控制在字数上限(budget)以内——这是硬性版面限制，超了文字会溢出屏幕**，宁可点到为止、精炼成几条要点，也绝不要超长。可用 \n 分多行/分点，每行尽量短。不要 Markdown 符号。
2. 给出的每个字段 id 都必须填，不要留空、不要照抄原示例占位词。
3. **每个字段都标了它的"作用(role)"和"该填什么(intent)"——这是这个版面槽位的设计意图，务必严格照它来填**，别只看原示例。
   - 标了 style_locked 的字段：可换文字但要保持原风格（如英文全大写的装饰标识就仍写英文大写，别塞中文正文）。
   - 字段"原示例"若是英文占位（NAMENAME/TITLE/UID/PART.1/SECTION/DEFENDER 等），说明是个槽位：按其 role/intent 填贴合主题的内容，别留 NAMENAME 这种占位词。
4. **若本页给出了"并列分组"：同一组的字段构成一张卡片/一个并列项，必须成组同构填写——各组之间字数相近、句式一致、粒度对齐，像一套排比，不要有的组详尽有的组潦草。**
只返回 JSON，格式严格为：{"values": {"字段id": "文字", ...}}，键就是给你的字段 id 数字，不要返回页号、不要别的字段。"""


def _write_one(article: str, slide: dict, answers: list[dict], constraints: str) -> dict[int, str]:
    lines = []
    if constraints.strip():
        lines.append(f"整体要求：{constraints.strip()}")
    if answers:
        lines.append("用户补充答复：")
        for qa in answers:
            q, a = qa.get("q", ""), qa.get("a", "")
            if a:
                lines.append(f"  {q} -> {a}")
    lines.append(f"\n本页标题：{slide.get('title','')}")
    lines.append(f"本页要点：{slide.get('brief','')}")
    if slide.get("block_type"):
        lines.append(f"本页版式：{slide['block_type']}")
    lines.append("本页字段：")
    for f in slide.get("fields", []):
        role = "标题" if f.get("is_title") else "正文"
        extra = ""
        if f.get("role"):
            extra += f"，作用:{f['role']}"
        if f.get("intent"):
            extra += f"，该填:{f['intent']}"
        if f.get("style_locked"):
            extra += "，[保持原风格]"
        lines.append(f"  字段id {f['id']}（{role}，≤{f.get('budget',20)}字，建议{f.get('lines',1)}行{extra}）"
                     f"原示例:{(f.get('sample','') or '').replace(chr(10),'/')[:30]}")
    groups = slide.get("groups") or []
    if groups:
        lines.append("\n本页并列分组（同组字段=一张卡片/一个并列项，须成组同构填写）：")
        for g in groups:
            ids = "、".join(str(i) for i in g.get("fields", []))
            lines.append(f"  {g.get('label','组')}: 字段[{ids}]")
    lines.append("\n=== 文章（全文，供参考）===\n" + article.strip())

    user = "\n".join(lines)
    # 填字段是纯格式化任务，不需要推理：用非推理的“快模型”，不烧思考 token、
    # 几乎不会被 max_tokens 截断；万一仍失败（如换了推理模型），翻倍重试一次兜底。
    _, cfg = _client_and_cfg()
    write_model = cfg.get("write_model") or _FALLBACK_WRITE_MODEL
    try:
        data = _chat_json(_WRITE_ONE_SYSTEM, user, max_tokens=4000, model=write_model)
    except RuntimeError as e:
        _log("WRITE_RETRY", f"{e} → 提高 max_tokens 重试")
        data = _chat_json(_WRITE_ONE_SYSTEM, user, max_tokens=16000, model=write_model)
    raw = data.get("values", data)   # 容错：模型可能直接回扁平 {id:text}
    vals: dict[int, str] = {}
    if isinstance(raw, dict):
        for fk, fv in raw.items():
            try:
                vals[int(fk)] = "" if fv is None else str(fv)
            except (TypeError, ValueError):
                continue
    return vals


def write_deck(article: str, slides_spec: list[dict], answers: list[dict] = None,
               constraints: str = "") -> list[dict]:
    """每页单独调用（页号由调用方掌握，不交给模型）→ 根除跨页错位与截断。
    返回与 slides_spec 等长同序的 [{seq,src,values:{field_id(int):text}}]。"""
    answers = answers or []
    out = []
    for s in slides_spec:
        try:
            vals = _write_one(article, s, answers, constraints)
        except Exception as e:
            _log("SLIDE_FAIL", f"第{s.get('seq')}页(src{s.get('src')}): {e}")
            vals = {}
        out.append({"seq": s["seq"], "src": s["src"], "values": vals})
    return out
