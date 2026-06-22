"""模板解析：扫描模板 pptx → 把每页文字形状分成【装饰 / 用途提示 / 可填字段】，
产出可手工微调的 catalog.json。

模板库布局：DATA_HOME/templates/<模板id>/
    ├── *.pptx
    ├── catalog.json   (首次访问自动生成；之后允许人工改，不被覆盖)
    └── thumbs/        (render.py 渲染的每页缩略图 p1.png …)
"""
import json
import re
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt
from pptx.enum.shapes import MSO_SHAPE_TYPE

from settings import TEMPLATES_DIR

# 用途提示关键词（这些形状作为页描述喂 AI/前端，最终成品里删掉）
_HINT_KEYS = ("本页建议", "建议使用", "建议内容", "建议放", "可以放", "可自行", "可以修改",
              "字体：", "字体:", "严禁商用", "请您及时", "需要修改", "需要将")
# 真·装饰/品牌/水印 denylist（不让 AI 碰、不当可填字段）。
# 只列“确实是品牌/水印/系统标签”的词；像 NAMENAME/title/UID/PART/section 这类
# 每页的占位槽位不要进来——它们应当作为可填字段交给 AI 替换。
_DECO_PAT = re.compile(
    r"(rhodeskesi|rhine\s*lab|powered\s*by|from\s*rhodes|rhodes[\s\-]*kesi|"
    r"limited\s*access|confidentiality|database[_\s]*visitors|file\s*number|"
    r"synthesize|bioscience|b站|罗德岛|@)", re.I)

CATALOG_NAME = "catalog.json"
CATALOG_VERSION = 4   # 字数上限改为按文本框尺寸估算（不再用占位标签长度）→ 重建

# 手工语义标注层：与 catalog.json 分离、不被 build_catalog 重建覆盖。
# 开发时由人(强模型)看缩略图撰写，get_catalog 读取时合并到 catalog 上，
# 让运行时 AI 不看图也知道每个字段"该填什么"、整页是什么版式积木、哪些字段成组并列。
SEMANTICS_NAME = "semantics.json"
# 允许合并到 page 级 / field 级的键白名单（多余键忽略）。
_SEM_PAGE_KEYS = ("purpose", "block_type", "groups")
_SEM_FIELD_KEYS = ("role", "intent", "style_locked")


def _norm(t: str) -> str:
    return re.sub(r"\s+", " ", (t or "").strip()).lower()


def _font_pt(shape) -> float | None:
    try:
        for p in shape.text_frame.paragraphs:
            for r in p.runs:
                if r.font.size is not None:
                    return float(r.font.size) / 12700.0  # EMU→pt
    except Exception:
        pass
    return None


def _is_hint(text: str) -> bool:
    return any(k in text for k in _HINT_KEYS)


_EMU_PER_PT = 12700


def _estimate_capacity(shape, is_title: bool, pt: float | None) -> tuple[int, int]:
    """按文本框尺寸+字号估算可容纳的中文字数与行数。
    占位标签(如“正文内容”)本身很短，绝不能拿它的长度当上限。"""
    size = pt or (32.0 if is_title else 18.0)
    em = size * _EMU_PER_PT
    w = shape.width or 0
    h = shape.height or 0
    if em <= 0 or w <= 0 or h <= 0:
        return (8 if is_title else 60), 1
    per_line = max(1, int(w / em))                 # 中文字宽≈一个字号
    lines = max(1, int(h / (em * 1.3)))
    cap = per_line * lines
    if is_title:
        cap = min(cap, 24)                         # 标题别太长
    cap = max(4, min(cap, 260))                    # 合理上下限
    return cap, lines


def _classify(text: str, freq_ratio: float) -> str:
    """返回 'hint' | 'deco' | 'content'。freq_ratio: 该文本在全模板出现页数占比。"""
    t = text.strip()
    if _is_hint(t):
        return "hint"
    if freq_ratio >= 0.4:
        return "deco"          # 跨多页重复出现 = 品牌/页眉页脚水印
    if _DECO_PAT.search(t):
        return "deco"          # 命中品牌/水印 denylist
    return "content"           # 其余一律可填（含 NAMENAME/title/UID/PART 等占位槽）


def _has_media(slide) -> bool:
    for s in slide.shapes:
        try:
            if s.shape_type == MSO_SHAPE_TYPE.PICTURE:
                return True
        except Exception:
            pass
    return False


def _guess_role(index: int, desc: str, fields: list, has_media: bool) -> str:
    """粗略的页面版式角色，供规划/界面参考（不精确，仅辅助）。"""
    d = (desc or "").lower()
    if index == 1:
        return "cover"
    if "感谢" in d or "thanks" in d or "结尾" in d:
        return "closing"
    if "人物" in d or "profile" in d or "name name" in d:
        return "profile"
    if "目录" in d or "part." in d or "section" in d:
        return "section"
    if "大标题" in d or "封面" in d or "welcome" in d:
        return "cover"
    return "content"


def _find_pptx(tpl_dir: Path) -> Path | None:
    for p in sorted(tpl_dir.glob("*.pptx")):
        if not p.name.startswith("~$"):
            return p
    return None


def build_catalog(pptx_path: Path) -> dict:
    prs = Presentation(str(pptx_path))
    slides = list(prs.slides)

    # 先统计每段归一化文本出现在多少页（判装饰）
    page_count = len(slides)
    text_pages: dict[str, set] = {}
    for si, slide in enumerate(slides):
        seen = set()
        for shp in slide.shapes:
            if shp.has_text_frame and shp.text_frame.text.strip():
                n = _norm(shp.text_frame.text)
                if n and n not in seen:
                    seen.add(n)
                    text_pages.setdefault(n, set()).add(si)

    pages = []
    for si, slide in enumerate(slides, 1):
        fields, deco_ids, hint_ids = [], [], []
        hint_texts = []
        shapes = []
        for shp in slide.shapes:
            if not shp.has_text_frame:
                continue
            txt = shp.text_frame.text.strip()
            if not txt:
                continue
            shapes.append(shp)

        # 按位置从上到下、从左到右排，表单更顺
        def _key(s):
            return (s.top if s.top is not None else 0, s.left if s.left is not None else 0)
        shapes.sort(key=_key)

        for shp in shapes:
            txt = shp.text_frame.text.strip()
            ratio = len(text_pages.get(_norm(txt), set())) / max(page_count, 1)
            kind = _classify(txt, ratio)
            sid = shp.shape_id
            if kind == "hint":
                hint_ids.append(sid)
                hint_texts.append(re.sub(r"\s+", " ", txt))
            elif kind == "deco":
                deco_ids.append(sid)
            else:
                name = shp.name or "文本"
                pt = _font_pt(shp)
                is_title = ("标题" in name and "副标题" not in name) or bool(pt and pt >= 28)
                cap, cap_lines = _estimate_capacity(shp, is_title, pt)
                fields.append({
                    "id": sid,
                    "name": name,
                    "is_title": is_title,
                    "budget": cap,
                    "lines": max(cap_lines, txt.count("\n") + 1),
                    "sample": txt,
                })

        desc = "；".join(hint_texts)[:120] if hint_texts else (
            fields[0]["sample"][:30] if fields else f"第{si}页")
        has_media = _has_media(slide)
        pages.append({
            "index": si,
            "desc": desc,
            "role": _guess_role(si, desc, fields, has_media),
            "has_media": has_media,
            "thumb": f"thumbs/p{si}.png",
            "fields": fields,
            "decorative": deco_ids,
            "hints": hint_ids,
        })

    return {
        "v": CATALOG_VERSION,
        "file": pptx_path.name,
        "page_count": page_count,
        "pages": pages,
    }


def _merge_semantics(cat: dict, tpl_dir: Path) -> dict:
    """把手工 semantics.json 合并进 catalog（非破坏、缺失即跳过）。
    page 按 index 叠加 purpose/block_type/groups；field 按 id 叠加 role/intent/style_locked。"""
    sem_path = tpl_dir / SEMANTICS_NAME
    if not sem_path.exists():
        return cat
    try:
        with open(sem_path, "r", encoding="utf-8") as f:
            sem = json.load(f)
    except Exception as e:
        print(f"[WARN] 读取 {sem_path} 失败，忽略语义层: {e}")
        return cat

    pmap = sem.get("pages", {}) or {}
    for page in cat.get("pages", []):
        ps = pmap.get(str(page["index"]))
        if not ps:
            continue
        for k in _SEM_PAGE_KEYS:
            if ps.get(k) is not None:
                page[k] = ps[k]
        fmap = ps.get("fields", {}) or {}
        for fld in page.get("fields", []):
            fs = fmap.get(str(fld["id"]))
            if not fs:
                continue
            for k in _SEM_FIELD_KEYS:
                if fs.get(k) is not None:
                    fld[k] = fs[k]
    return cat


def get_catalog(template_id: str, rebuild: bool = False) -> dict:
    tpl_dir = TEMPLATES_DIR / template_id
    if not tpl_dir.is_dir():
        raise FileNotFoundError(f"模板不存在: {template_id}")
    pptx = _find_pptx(tpl_dir)
    if not pptx:
        raise FileNotFoundError(f"模板目录无 pptx: {template_id}")
    cat_path = tpl_dir / CATALOG_NAME
    if cat_path.exists() and not rebuild:
        with open(cat_path, "r", encoding="utf-8") as f:
            cached = json.load(f)
        if cached.get("v") == CATALOG_VERSION:
            return _merge_semantics(cached, tpl_dir)
        # 旧版本结构 → 重建
    cat = build_catalog(pptx)
    cat["id"] = template_id
    cat["name"] = template_id
    with open(cat_path, "w", encoding="utf-8") as f:
        json.dump(cat, f, ensure_ascii=False, indent=2)
    return _merge_semantics(cat, tpl_dir)


def list_templates() -> list[dict]:
    out = []
    if not TEMPLATES_DIR.is_dir():
        return out
    for tpl_dir in sorted(TEMPLATES_DIR.iterdir()):
        if not tpl_dir.is_dir():
            continue
        pptx = _find_pptx(tpl_dir)
        if not pptx:
            continue
        try:
            cat = get_catalog(tpl_dir.name)
            out.append({
                "id": tpl_dir.name,
                "name": cat.get("name", tpl_dir.name),
                "page_count": cat.get("page_count", 0),
                "file": pptx.name,
            })
        except Exception as e:
            print(f"[WARN] 解析模板 {tpl_dir.name} 失败: {e}")
    return out


def templates_menu() -> list[dict]:
    """供 AI 规划：所有模板及其每页【角色/用途/是否带图/可填字段】的精简菜单。"""
    menu = []
    for t in list_templates():
        cat = get_catalog(t["id"])
        pages = []
        for p in cat["pages"]:
            pages.append({
                "index": p["index"],
                "role": p.get("role", "content"),
                "block_type": p.get("block_type", ""),       # 手工语义：细粒度版式积木
                "purpose": p.get("purpose", ""),             # 手工语义：整页用途
                "desc": p.get("desc", ""),
                "has_media": p.get("has_media", False),
                "groups": p.get("groups", []),               # 并列字段成组
                "fields": [
                    {"id": f["id"], "name": f["name"], "is_title": f["is_title"],
                     "budget": f["budget"], "lines": f.get("lines", 1),
                     "role": f.get("role", ""), "intent": f.get("intent", "")}
                    for f in p["fields"]
                ],
            })
        menu.append({"id": t["id"], "name": t["name"],
                     "page_count": t["page_count"], "pages": pages})
    return menu


def template_pptx_path(template_id: str) -> Path:
    tpl_dir = TEMPLATES_DIR / template_id
    pptx = _find_pptx(tpl_dir)
    if not pptx:
        raise FileNotFoundError(f"模板不存在或无 pptx: {template_id}")
    return pptx
