"""组卷：在模板副本上选页/重排 → 逐字段替换文字(保留格式) → 删用途提示形状 → 导出。

v1：单模板内子集 + 排序（每页至多用一次）。"""
import copy
import math
import time
from pathlib import Path

from pptx import Presentation
from pptx.util import Pt
from pptx.oxml.ns import qn
from pptx.enum.text import MSO_AUTO_SIZE

from settings import OUTPUT_DIR
from core.catalog import get_catalog, template_pptx_path

_EMU_PER_PT = 12700
_LINE_FACTOR = 1.2          # 单倍行距下，行高≈字号×1.2
_MAX_SPACE_AFTER = 6 * _EMU_PER_PT   # 段后距上限(6pt)：模板自带的 10pt 会让多段正文撑爆版面


def _first_run_pt(tf) -> float | None:
    for p in tf.paragraphs:
        for r in p.runs:
            if r.font.size is not None:
                return r.font.size.pt
    return None


def _bodypr_inset(bp, attr: str, default_emu: int) -> int:
    v = bp.get(attr)
    try:
        return int(v)
    except (TypeError, ValueError):
        return default_emu


def _space_after_emu(tf) -> int:
    """取首个设置了段后距的段落的 space_after(EMU)；没有则 0。"""
    for p in tf.paragraphs:
        sa = p.space_after
        if sa is not None:
            return int(sa)
    return 0


def _apply_autofit(shape, text: str) -> None:
    """给填好的文本框开启“溢出自动缩小字体”(normAutofit)，并按物理排版预估 fontScale，
    确保 WPS/PowerPoint 导出时文字绝不溢出版面、不跑到屏幕外。非破坏：不改原始字号。

    高度按【正文行高(随 fontScale 缩) + 段后距(绝对值，不随 fontScale 缩)】分别计：
    fontScale 只缩字与行高，撑高版面的段后距必须先扣掉，否则反解出的缩放仍会溢出。"""
    tf = shape.text_frame
    tf.word_wrap = True
    try:
        tf.auto_size = MSO_AUTO_SIZE.TEXT_TO_FIT_SHAPE   # 在正确位置插入 <a:normAutofit/>
    except Exception:
        return
    na = tf._bodyPr.find(qn("a:normAutofit"))
    if na is None:
        return
    size = _first_run_pt(tf) or 18.0
    w, h = shape.width or 0, shape.height or 0
    if not (w > 0 and h > 0 and size > 0):
        return
    em = size * _EMU_PER_PT
    bp = tf._bodyPr
    # 默认内边距：左右各 0.1in、上下各 0.05in
    avail_w = max(em, w - _bodypr_inset(bp, "lIns", 91440) - _bodypr_inset(bp, "rIns", 91440))
    avail_h = max(em, h - _bodypr_inset(bp, "tIns", 45720) - _bodypr_inset(bp, "bIns", 45720))

    per_line = max(1, int(avail_w / em))                 # 每行约多少汉字(汉字宽≈一个字号)
    paras = (text or "").split("\n")
    need_lines = sum(max(1, math.ceil(len(ln) / per_line)) for ln in paras)
    sa_total = _space_after_emu(tf) * len(paras)         # 段后距合计(不随字号缩)
    text_h = need_lines * em * _LINE_FACTOR              # 正文行高合计(随字号缩)

    if text_h + sa_total <= avail_h:
        return
    fittable = max(em, avail_h - sa_total)               # 留给正文行的高度
    pct = max(40, min(100, int((fittable / text_h) * 100)))   # 缩到能放下，下限 40%
    if pct >= 100:
        return
    na.set("fontScale", str(pct * 1000))                 # 千分之一百分比：100% -> 100000
    if pct < 85:
        na.set("lnSpcReduction", "10000")                # 顺带压缩 10% 行距


def _set_text(shape, text: str) -> None:
    """把形状文字整体替换为 text，保留第一个 run 的字体格式；多行拆成多段。"""
    tf = shape.text_frame
    p0 = tf.paragraphs[0]
    if p0.runs:
        r0 = p0.runs[0]
        for extra in list(p0.runs[1:]):
            extra._r.getparent().remove(extra._r)
    else:
        r0 = p0.add_run()

    lines = (text or "").split("\n")
    r0.text = lines[0]

    body = p0._p.getparent()
    # 删掉首段之后的所有段落
    for p in list(tf.paragraphs[1:]):
        body.remove(p._p)
    # 余下行：克隆首段（已带格式）→ 改文字 → 追加
    for line in lines[1:]:
        clone = copy.deepcopy(p0._p)
        runs = clone.findall(qn("a:r"))
        if runs:
            t = runs[0].find(qn("a:t"))
            if t is not None:
                t.text = line
            for extra in runs[1:]:
                clone.remove(extra)
        body.append(clone)

    # 模板自带 10pt 段后距，多段正文叠加会撑爆版面 → 统一压到 ≤6pt（只减不增）
    for p in tf.paragraphs:
        if p.space_after is not None and int(p.space_after) > _MAX_SPACE_AFTER:
            p.space_after = Pt(6)

    _apply_autofit(shape, text or "")


def _delete_shape(shape) -> None:
    shape._element.getparent().remove(shape._element)


def duplicate_slide(prs, src_index0: int):
    """复制第 src_index0(0基) 页，返回新 slide：深拷贝形状 + 页级背景 + 重映射图片/媒体 rId。"""
    import copy as _copy
    source = prs.slides[src_index0]
    new_slide = prs.slides.add_slide(source.slide_layout)
    for shp in list(new_slide.shapes):
        shp._element.getparent().remove(shp._element)

    src_cSld = source._element.find(qn("p:cSld"))
    new_cSld = new_slide._element.find(qn("p:cSld"))

    # 1) 复制页级背景 <p:bg>（深色底/网格/背景图等都在这里），它必须是 cSld 的第一个子元素
    src_bg = src_cSld.find(qn("p:bg")) if src_cSld is not None else None
    if src_bg is not None:
        old_bg = new_cSld.find(qn("p:bg"))
        if old_bg is not None:
            new_cSld.remove(old_bg)
        new_cSld.insert(0, _copy.deepcopy(src_bg))

    # 2) 深拷贝所有形状
    for shp in source.shapes:
        new_slide.shapes._spTree.append(_copy.deepcopy(shp._element))

    # 3) 重映射整页(含背景图)的 r:embed / r:link，避免 rId 撞号/失效
    old_rels = source.part.rels
    new_part = new_slide.part
    for el in new_slide._element.iter():
        for attr in (qn("r:embed"), qn("r:link")):
            rid = el.get(attr)
            if rid and rid in old_rels:
                rel = old_rels[rid]
                if rel.is_external:
                    new_rid = new_part.rels.get_or_add_ext_rel(rel.reltype, rel._target_ref)
                else:
                    new_rid = new_part.rels.get_or_add(rel.reltype, rel._target)
                el.set(attr, new_rid)
    return new_slide


def _fill_slide(slide, page: dict, values: dict) -> None:
    hint_ids = set(page.get("hints", []))
    vals = {int(k): v for k, v in (values or {}).items()}
    for shp in list(slide.shapes):
        if not shp.has_text_frame:
            continue
        sid = shp.shape_id
        if sid in hint_ids:
            _delete_shape(shp)
        elif sid in vals and vals[sid] is not None:
            _set_text(shp, str(vals[sid]))


def assemble_deck(template_id: str, slides: list[dict], out_path: Path | None = None) -> Path:
    """大纲驱动组卷：每项 {"src": 模板页号(1基), "values": {field_id: 文字}}，
    可重复使用同一 src 页（复制），按 slides 顺序输出几十页成品。"""
    cat = get_catalog(template_id)
    pages_by_index = {p["index"]: p for p in cat["pages"]}

    prs = Presentation(str(template_pptx_path(template_id)))
    new_slides = []
    for spec in slides:
        src = int(spec["src"])
        if src < 1 or src > len(prs.slides._sldIdLst):
            continue
        ns = duplicate_slide(prs, src - 1)
        _fill_slide(ns, pages_by_index.get(src, {}), spec.get("values") or {})
        new_slides.append(ns)

    # 重建 sldIdLst：只保留新拼装的页，按顺序；原模板页全部移出引用
    lst = prs.slides._sldIdLst
    part_to_el = {}
    for el in list(lst):
        rid = el.get(qn("r:id"))
        part_to_el[prs.part.rels[rid].target_part] = el
    for el in list(lst):
        lst.remove(el)
    for ns in new_slides:
        lst.append(part_to_el[ns.part])

    if out_path is None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        out_path = OUTPUT_DIR / f"{template_id}_{stamp}.pptx"
    prs.save(str(out_path))
    return out_path


def generate_deck(template_id: str, selections: list[dict], out_path: Path | None = None) -> Path:
    """selections: 按展示顺序排列，每项 {"index": 原始页号(1基), "values": {field_id: 文字}}。"""
    cat = get_catalog(template_id)
    pages_by_index = {p["index"]: p for p in cat["pages"]}

    prs = Presentation(str(template_pptx_path(template_id)))
    slides = list(prs.slides)
    sldIdLst = prs.slides._sldIdLst
    sldIds = list(sldIdLst)  # 与 slides 同序

    # 1) 逐页填充 + 删提示形状
    for sel in selections:
        idx = int(sel["index"])
        page = pages_by_index.get(idx)
        if not page or idx < 1 or idx > len(slides):
            continue
        slide = slides[idx - 1]
        values = {int(k): v for k, v in (sel.get("values") or {}).items()}
        hint_ids = set(page.get("hints", []))
        for shp in list(slide.shapes):
            if not shp.has_text_frame:
                continue
            sid = shp.shape_id
            if sid in hint_ids:
                _delete_shape(shp)
            elif sid in values and values[sid] is not None:
                _set_text(shp, str(values[sid]))

    # 2) 子集 + 重排：清空 sldIdLst，按 selections 顺序重新追加选中的页
    keep_order = [int(s["index"]) for s in selections if 1 <= int(s["index"]) <= len(sldIds)]
    for el in list(sldIdLst):
        sldIdLst.remove(el)
    for idx in keep_order:
        sldIdLst.append(sldIds[idx - 1])

    # 3) 导出
    if out_path is None:
        OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
        stamp = time.strftime("%Y%m%d_%H%M%S")
        out_path = OUTPUT_DIR / f"{template_id}_{stamp}.pptx"
    prs.save(str(out_path))
    return out_path
