# -*- coding: utf-8 -*-
"""给海报型模板追加"高容量正文版式页"：复制一个干净基底页(保留品牌/背景/装饰)，
删掉它自带的占位文字，加上够大的标题框+正文框，让 AI 能装下成段信息。

增强页的形状名以 ENH_ 开头，便于识别与幂等重建（重跑先删旧的再加新的）。
"""
import copy
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.oxml.ns import qn

from core.catalog import build_catalog, _DECO_PAT
from core.pptx_fill import duplicate_slide

ENH_PREFIX = "ENH_"


def _txt(slide, name, l, t, w, h, text, size, color, bold=False, align=PP_ALIGN.LEFT):
    tb = slide.shapes.add_textbox(Inches(l), Inches(t), Inches(w), Inches(h))
    tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = MSO_ANCHOR.TOP
    lines = text.split("\n")
    first = True
    for ln in lines:
        p = tf.paragraphs[0] if first else tf.add_paragraph()
        first = False
        p.alignment = align
        p.space_after = Pt(10)
        r = p.add_run()
        r.text = ln
        r.font.size = Pt(size)
        r.font.bold = bold
        r.font.name = "思源黑体"
        r.font.color.rgb = color
    return tb


def _strip_enh_slides(prs):
    lst = prs.slides._sldIdLst
    for el in list(lst):
        rid = el.get(qn("r:id"))
        part = prs.part.rels[rid].target_part
        # 该页是否含 ENH_ 形状
        spTree = part._element.find(qn("p:cSld")).find(qn("p:spTree"))
        names = [c.get("name") for c in spTree.iter(qn("p:cNvPr"))]
        if any((n or "").startswith(ENH_PREFIX) for n in names):
            lst.remove(el)
            prs.part.drop_rel(rid)   # 同时断开 part 引用，避免遗留孤儿页导致重名/重复


def _clean_to_decoration(prs, ns, keep_ids: set):
    """清空新页里的占位文字，只保留真·品牌水印文字(命中 _DECO_PAT，如 RHINE LAB/
    POWERED BY/synthesize)；其余文字形状(含‘磨砂玻璃效果’这类版式说明)一律删掉。
    非文字形状(背景图/装饰图)全留。"""
    for shp in list(ns.shapes):
        if not shp.has_text_frame:
            continue
        txt = (shp.text_frame.text or "").strip()
        is_brand = shp.shape_id in keep_ids and bool(_DECO_PAT.search(txt))
        if not is_brand:
            shp._element.getparent().remove(shp._element)


def enhance_pptx(path: Path, base_index1: int, dark: bool) -> int:
    """在 path 模板上追加增强正文页。返回新增页数。"""
    path = Path(path)
    cat = build_catalog(path)              # 拿基底页的“装饰”形状(品牌/水印)→保留
    base = cat["pages"][base_index1 - 1]
    keep_ids = set(base.get("decorative", []))

    fg = RGBColor(0xFF, 0xFF, 0xFF) if dark else RGBColor(0x22, 0x22, 0x22)
    title_top = 1.6 if dark else 0.8       # 深色页顶部有 LOGO，标题放低些
    body_top = title_top + 1.05
    body_h = (4.3 if dark else 5.0)

    prs = Presentation(str(path))
    _strip_enh_slides(prs)

    added = []

    # 版式 A：标题 + 大正文
    a = duplicate_slide(prs, base_index1 - 1)
    _clean_to_decoration(prs, a, keep_ids)
    _txt(a, ENH_PREFIX + "TITLE", 0.7, title_top, 12.0, 0.95, "在此填写本页标题", 32, fg, bold=True)
    _txt(a, ENH_PREFIX + "BODY", 0.7, body_top, 12.0, body_h,
         "在此填写正文内容，可分多点，每点一行；这一页用于承载较多文字信息。", 20, fg)
    added.append(a)

    # 版式 B：标题 + 两栏正文
    b = duplicate_slide(prs, base_index1 - 1)
    _clean_to_decoration(prs, b, keep_ids)
    _txt(b, ENH_PREFIX + "TITLE", 0.7, title_top, 12.0, 0.95, "在此填写本页标题", 32, fg, bold=True)
    _txt(b, ENH_PREFIX + "BODYL", 0.7, body_top, 5.7, body_h, "左栏内容：要点一、要点二……", 20, fg)
    _txt(b, ENH_PREFIX + "BODYR", 6.9, body_top, 5.7, body_h, "右栏内容：要点三、要点四……", 20, fg)
    added.append(b)

    # 把新增页排到末尾（duplicate_slide 已 append，这里保持顺序即可）
    prs.save(str(path))
    return len(added)
