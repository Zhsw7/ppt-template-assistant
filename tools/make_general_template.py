"""生成一份「通用商务」PPT 模板（16:9，14 页）—— 浅色青绿风。

定位：不限主题的通用汇报/分享模板，版式覆盖封面/目录/章节分隔/概述/要点网格/
两栏/实施流程/关键数据/图文/金句/总结/致谢。浅底深字、青绿校色、无衬线、大留白。

用法：python tools/make_general_template.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

OUT = Path(__file__).resolve().parent.parent / "data-external" / "templates" / "通用商务" / "通用商务.pptx"

# ── 设计 token（浅色青绿）──
PAPER = RGBColor(0xFF, 0xFF, 0xFF)
TINT  = RGBColor(0xEA, 0xF4, 0xF2)   # 分隔/金句/致谢浅青底
CARD  = RGBColor(0xF3, 0xF8, 0xF7)   # 卡片填充
GHOST = RGBColor(0xCF, 0xE6, 0xE0)   # 分隔页巨大底纹数字
PRIM  = RGBColor(0x0F, 0x76, 0x6E)   # 青绿主色
PRIMD = RGBColor(0x0B, 0x54, 0x4E)   # 更深青绿（大标题）
INK   = RGBColor(0x1F, 0x29, 0x33)
GRAY  = RGBColor(0x55, 0x5B, 0x66)
MUTE  = RGBColor(0x8A, 0x90, 0x9B)
LINE  = RGBColor(0xE4, 0xE8, 0xEE)

HEAD = "微软雅黑"
BODY = "微软雅黑"
SERIF = "Times New Roman"

PW, PH = 13.333, 7.5
ML = 0.95
CW = PW - 2 * ML


def _font(run, name):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {}); rPr.append(el)
        el.set("typeface", name)


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def rect(slide, x, y, w, h, color, shape=MSO_SHAPE.RECTANGLE, border=None, bw=1.0):
    sp = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    sp.fill.solid(); sp.fill.fore_color.rgb = color
    if border is None:
        sp.line.fill.background()
    else:
        sp.line.color.rgb = border; sp.line.width = Pt(bw)
    sp.shadow.inherit = False
    return sp


def hline(slide, x, y, w, color, pt=1.0):
    return rect(slide, x, y, w, pt / 72.0, color)


def text(slide, x, y, w, h, lines, size, color, font=BODY, bold=False,
         align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, spacing=1.0, letter=None):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame; tf.word_wrap = True; tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    if isinstance(lines, str):
        lines = [lines]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align; p.line_spacing = spacing
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold; r.font.color.rgb = color
        _font(r, font)
        if letter is not None:
            r._r.get_or_add_rPr().set("spc", str(int(letter * 100)))
    return tb


def chrome(slide, eyebrow, title):
    rect(slide, 0, 0, PW, PH, PAPER)
    text(slide, ML, 0.62, CW, 0.3, eyebrow, 11, PRIM, SERIF, bold=True, letter=2.0)
    t = text(slide, ML, 0.92, CW, 0.7, title, 27, INK, HEAD, bold=True)
    hline(slide, ML, 1.66, 0.62, PRIM, pt=2.2)
    hline(slide, ML, PH - 0.62, CW, LINE, pt=0.8)
    text(slide, ML, PH - 0.52, CW * 0.7, 0.3, "通用商务汇报  ·  2026", 9, MUTE, SERIF, letter=1.0)
    return t


def divider(slide, num, cn, en):
    rect(slide, 0, 0, PW, PH, TINT)
    rect(slide, 0, 0, 0.18, PH, PRIM)
    text(slide, ML + 0.1, 1.5, 6, 2.4, num, 150, GHOST, SERIF, bold=True)
    text(slide, ML + 0.15, 3.55, CW, 0.4, en, 13, PRIM, SERIF, bold=True, letter=3.0)
    text(slide, ML + 0.1, 3.9, CW, 1.1, cn, 40, PRIMD, HEAD, bold=True)


def main():
    prs = Presentation()
    prs.slide_width = Inches(PW); prs.slide_height = Inches(PH)

    # ── P1 封面 ──
    s = blank(prs)
    rect(s, 0, 0, PW, PH, PAPER)
    rect(s, 0, 0, 0.18, PH, PRIM)
    text(s, ML, 1.15, CW, 0.4, "PRESENTATION", 13, PRIM, SERIF, bold=True, letter=4.0)
    text(s, ML, 2.0, CW, 2.0, "在此输入演示主题标题", 38, PRIMD, HEAD, bold=True, spacing=1.1)
    text(s, ML, 3.75, CW - 1.5, 0.7, "一句话副标题，点明本次汇报的主题或目的", 16, GRAY, BODY, spacing=1.1)
    hline(s, ML + 0.02, 4.75, 1.1, PRIM, pt=2.5)
    text(s, ML, 5.15, CW, 0.4, "汇报人：XXX        部门 / 团队：XXX", 15, INK, BODY)
    text(s, ML, 5.65, CW, 0.4, "公司 / 组织名称", 12.5, MUTE, BODY)
    text(s, ML, PH - 0.95, CW, 0.4, "2026 年 6 月", 11.5, MUTE, SERIF, letter=0.5)

    # ── P2 目录 ──
    s = blank(prs)
    chrome(s, "AGENDA", "目录")
    items = ["背景与目标", "核心内容", "数据与成果", "总结与计划"]
    y = 2.35
    for i, it in enumerate(items):
        text(s, ML, y - 0.12, 1.2, 0.9, f"0{i+1}", 38, PRIM, SERIF, bold=True)
        text(s, ML + 1.25, y + 0.06, CW - 1.25, 0.6, it, 20, INK, HEAD, bold=True)
        if i < len(items) - 1:
            hline(s, ML + 1.25, y + 0.78, CW - 1.25, LINE, pt=0.8)
        y += 1.02

    # ── P3 分隔 01 ──
    s = blank(prs); divider(s, "01", "背景与目标", "OVERVIEW")

    # ── P4 概述 ──
    s = blank(prs)
    chrome(s, "01 / OVERVIEW", "背景与目标")
    text(s, ML, 2.05, CW, 1.2,
         "用两三句话交代本次汇报的背景：当前所处的情况、要解决的问题或要达成的目标，"
         "让听众快速建立全局认识。", 15, INK, BODY, spacing=1.45)
    for i, (h, d) in enumerate([
        ("现状", "简述当前的情况或起点。"),
        ("问题", "点出待解决的核心痛点。"),
        ("目标", "明确本次要达成的目标。"),
    ]):
        y = 3.7 + i * 0.78
        rect(s, ML, y + 0.07, 0.14, 0.14, PRIM)
        text(s, ML + 0.34, y, 2.0, 0.4, h, 15, PRIMD, HEAD, bold=True)
        text(s, ML + 2.5, y, CW - 2.5, 0.5, d, 13.5, GRAY, BODY, spacing=1.3)

    # ── P5 核心要点（三栏要点网格） ──
    s = blank(prs)
    chrome(s, "01 / KEY POINTS", "核心要点")
    cw3 = (CW - 2 * 0.5) / 3
    feats = [
        ("01", "要点一", "概括第一个核心要点，与其他要点同构、字数相近。"),
        ("02", "要点二", "概括第二个核心要点，保持并列一致的句式。"),
        ("03", "要点三", "概括第三个核心要点，便于听众对照理解。"),
    ]
    for i, (no, tt, dd) in enumerate(feats):
        x = ML + i * (cw3 + 0.5)
        rect(s, x, 2.25, cw3, 3.0, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.25, cw3, PRIM, pt=2.5)
        text(s, x + 0.3, 2.6, 1.5, 0.6, no, 30, PRIM, SERIF, bold=True)
        text(s, x + 0.3, 3.45, cw3 - 0.6, 0.5, tt, 17, PRIMD, HEAD, bold=True)
        text(s, x + 0.3, 4.05, cw3 - 0.6, 1.0, dd, 13, GRAY, BODY, spacing=1.45)

    # ── P6 分隔 02 ──
    s = blank(prs); divider(s, "02", "核心内容", "CONTENT")

    # ── P7 详情（两栏） ──
    s = blank(prs)
    chrome(s, "02 / CONTENT", "内容详情")
    colw = (CW - 0.6) / 2
    for ci, (head, body) in enumerate([
        ("方面一", "展开说明第一方面的内容，保持与右栏字数相近、句式一致。"),
        ("方面二", "展开说明第二方面的内容，与左栏并列同构、便于对照。"),
    ]):
        x = ML + ci * (colw + 0.6)
        rect(s, x, 2.15, colw, 3.3, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.15, colw, PRIM, pt=2.5)
        text(s, x + 0.3, 2.5, colw - 0.6, 0.5, head, 17, PRIMD, HEAD, bold=True)
        text(s, x + 0.3, 3.2, colw - 0.6, 2.0, body, 13.5, GRAY, BODY, spacing=1.5)

    # ── P8 实施流程（四步） ──
    s = blank(prs)
    chrome(s, "02 / PROCESS", "实施流程")
    cw4 = (CW - 3 * 0.35) / 4
    steps = [
        ("STEP 1", "第一步", "本步骤要做的事。"),
        ("STEP 2", "第二步", "本步骤要做的事。"),
        ("STEP 3", "第三步", "本步骤要做的事。"),
        ("STEP 4", "第四步", "本步骤要做的事。"),
    ]
    for i, (lab, tt, dd) in enumerate(steps):
        x = ML + i * (cw4 + 0.35)
        rect(s, x, 2.5, cw4, 2.4, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.5, cw4, PRIM, pt=2.5)
        text(s, x + 0.22, 2.8, cw4 - 0.44, 0.4, lab, 11, PRIM, SERIF, bold=True, letter=1.5)
        text(s, x + 0.22, 3.25, cw4 - 0.44, 0.5, tt, 16, PRIMD, HEAD, bold=True)
        text(s, x + 0.22, 3.8, cw4 - 0.44, 1.0, dd, 12.5, GRAY, BODY, spacing=1.35)

    # ── P9 分隔 03 ──
    s = blank(prs); divider(s, "03", "数据与成果", "RESULTS")

    # ── P10 关键数据 ──
    s = blank(prs)
    chrome(s, "03 / RESULTS", "关键数据与成果")
    cards = [("128%", "同比增长"), ("4.8M", "覆盖用户"), ("99.9%", "稳定性")]
    cw3 = (CW - 2 * 0.5) / 3
    for i, (num, lab) in enumerate(cards):
        x = ML + i * (cw3 + 0.5)
        rect(s, x, 2.25, cw3, 2.0, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.25, cw3, PRIM, pt=2.5)
        text(s, x, 2.65, cw3, 0.9, num, 40, PRIMD, SERIF, bold=True, align=PP_ALIGN.CENTER)
        text(s, x, 3.65, cw3, 0.4, lab, 14, GRAY, BODY, align=PP_ALIGN.CENTER)
    text(s, ML, 4.8, CW, 0.9,
         "一句话总结这些数据说明了什么：成果是否达到预期、关键亮点在哪里。",
         14, INK, BODY, spacing=1.45)

    # ── P11 图文 ──
    s = blank(prs)
    chrome(s, "03 / SHOWCASE", "图文展示")
    lw = CW * 0.46
    text(s, ML, 2.15, lw, 3.0,
         "在左侧用一段文字说明要点，右侧配一张关键图片/截图/示意图。文字与图片相互"
         "印证，让信息更直观、更有说服力。", 14.5, INK, BODY, spacing=1.55)
    fx = ML + lw + 0.6; fw = CW - lw - 0.6
    rect(s, fx, 2.15, fw, 3.0, CARD, border=LINE, bw=1.0)
    text(s, fx, 3.35, fw, 0.5, "建议放配图 / 截图 / 示意图", 12, MUTE, BODY, align=PP_ALIGN.CENTER)
    text(s, fx, 5.25, fw, 0.4, "图：在此填写图片说明", 12, PRIMD, HEAD, bold=True, align=PP_ALIGN.CENTER)

    # ── P12 金句 ──
    s = blank(prs)
    rect(s, 0, 0, PW, PH, TINT)
    rect(s, 0, 0, 0.18, PH, PRIM)
    text(s, ML, 1.7, 3, 1.6, "“", 120, GHOST, SERIF, bold=True)
    text(s, ML, 3.0, CW, 1.8,
         "在这里放一句最想让听众记住的话——可以是核心观点、口号或关键结论。",
         28, PRIMD, HEAD, bold=True, spacing=1.25)
    text(s, ML, 5.5, CW, 0.5, "—— 出处 / 说明", 14, GRAY, BODY)

    # ── P13 总结 ──
    s = blank(prs)
    chrome(s, "04 / SUMMARY", "总结与下一步")
    summ = [
        "凝练本次汇报的第一个关键结论。",
        "凝练本次汇报的第二个关键结论。",
        "凝练本次汇报的第三个关键结论。",
    ]
    y = 2.2
    for i, c in enumerate(summ):
        text(s, ML, y - 0.06, 0.8, 0.6, f"0{i+1}", 24, PRIM, SERIF, bold=True)
        text(s, ML + 0.95, y, CW - 0.95, 0.6, c, 16, INK, HEAD, bold=True)
        y += 0.82
    hline(s, ML, y + 0.05, CW, LINE, pt=0.8)
    text(s, ML, y + 0.25, 2.0, 0.4, "下一步", 14, PRIMD, HEAD, bold=True)
    text(s, ML + 1.7, y + 0.25, CW - 1.7, 0.8,
         "说明后续的行动计划、时间节点或需要的支持。", 13.5, GRAY, BODY, spacing=1.4)

    # ── P14 致谢 ──
    s = blank(prs)
    rect(s, 0, 0, PW, PH, TINT)
    rect(s, 0, 0, 0.18, PH, PRIM)
    text(s, ML, 2.6, CW, 0.5, "THANK YOU", 14, PRIM, SERIF, bold=True, letter=4.0)
    text(s, ML, 3.15, CW, 1.0, "感谢观看", 46, PRIMD, HEAD, bold=True)
    text(s, ML, 4.35, CW, 0.6, "欢迎提问与交流，期待你的反馈。", 16, GRAY, BODY)
    text(s, ML, PH - 1.0, CW, 0.4, "联系方式：name@example.com", 12.5, MUTE, SERIF)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"[ok] saved {OUT}  ({len(list(prs.slides))} slides)")


if __name__ == "__main__":
    main()
