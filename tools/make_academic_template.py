"""生成一份「精品学术报告」PPT 模板（16:9，15 页）—— 浅色学术风 v2。

设计语言（参考研究生答辩主流）：白底 + 一种学术校色蓝作主色 + 黑白灰 + 克制跳色，
高对比、投影清晰、大留白、无衬线、严格对齐。形状顺序与 v1 完全一致，故 shape_id
不变、semantics.json 无需改动。

用法：python tools/make_academic_template.py
"""
from pathlib import Path

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN, MSO_ANCHOR
from pptx.enum.shapes import MSO_SHAPE
from pptx.oxml.ns import qn

OUT = Path(__file__).resolve().parent.parent / "data-external" / "templates" / "学术报告" / "学术报告.pptx"

# ── 设计 token（浅色学术）──
PAPER = RGBColor(0xFF, 0xFF, 0xFF)   # 内容页底：纯白
TINT  = RGBColor(0xEE, 0xF4, 0xFB)   # 分隔/致谢页浅蓝底
CARD  = RGBColor(0xF5, 0xF8, 0xFC)   # 卡片/占位浅蓝填充
GHOST = RGBColor(0xD3, 0xE1, 0xF2)   # 分隔页巨大底纹数字
PRIM  = RGBColor(0x21, 0x50, 0x8A)   # 学术校色蓝（主色：标题/线/强调）
PRIMD = RGBColor(0x18, 0x3B, 0x66)   # 更深的蓝（大标题）
INK   = RGBColor(0x23, 0x2A, 0x33)   # 正文深字
GRAY  = RGBColor(0x55, 0x5B, 0x66)   # 次级正文
MUTE  = RGBColor(0x8A, 0x90, 0x9B)   # 弱化信息
LINE  = RGBColor(0xE4, 0xE8, 0xEE)   # 细分隔线

HEAD = "微软雅黑"
BODY = "微软雅黑"
SERIF = "Times New Roman"   # 英文/编号点缀

PW, PH = 13.333, 7.5
ML = 0.95                   # 左右页边距
CW = PW - 2 * ML           # 内容宽


def _font(run, name):
    run.font.name = name
    rPr = run._r.get_or_add_rPr()
    for tag in ("a:latin", "a:ea", "a:cs"):
        el = rPr.find(qn(tag))
        if el is None:
            el = rPr.makeelement(qn(tag), {})
            rPr.append(el)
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
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    for m in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, m, 0)
    if isinstance(lines, str):
        lines = [lines]
    for i, ln in enumerate(lines):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        r = p.add_run(); r.text = ln
        r.font.size = Pt(size); r.font.bold = bold
        r.font.color.rgb = color
        _font(r, font)
        if letter is not None:
            rPr = r._r.get_or_add_rPr(); rPr.set("spc", str(int(letter * 100)))
    return tb


def chrome(slide, eyebrow, title):
    """内容页统一页眉：蓝色小标 + 大标题 + 短蓝线；重复页脚（自动判为装饰）。"""
    rect(slide, 0, 0, PW, PH, PAPER)
    text(slide, ML, 0.62, CW, 0.3, eyebrow, 11, PRIM, SERIF, bold=True, letter=2.0)
    t = text(slide, ML, 0.92, CW, 0.7, title, 27, INK, HEAD, bold=True)
    hline(slide, ML, 1.66, 0.62, PRIM, pt=2.2)
    hline(slide, ML, PH - 0.62, CW, LINE, pt=0.8)
    text(slide, ML, PH - 0.52, CW * 0.7, 0.3, "学术研究报告  ·  2026", 9, MUTE, SERIF, letter=1.0)
    return t


def divider(slide, num, cn, en):
    rect(slide, 0, 0, PW, PH, TINT)
    rect(slide, 0, 0, 0.18, PH, PRIM)                       # 左侧蓝条
    text(slide, ML + 0.1, 1.5, 6, 2.4, num, 150, GHOST, SERIF, bold=True)  # 巨大底纹数字
    text(slide, ML + 0.15, 3.55, CW, 0.4, en, 13, PRIM, SERIF, bold=True, letter=3.0)
    text(slide, ML + 0.1, 3.9, CW, 1.1, cn, 40, PRIMD, HEAD, bold=True)


def main():
    prs = Presentation()
    prs.slide_width = Inches(PW); prs.slide_height = Inches(PH)

    # ── P1 封面 ──
    s = blank(prs)
    rect(s, 0, 0, PW, PH, PAPER)
    rect(s, 0, 0, 0.18, PH, PRIM)
    text(s, ML, 1.15, CW, 0.4, "RESEARCH REPORT", 13, PRIM, SERIF, bold=True, letter=4.0)
    text(s, ML, 2.0, CW, 2.0,
         "面向真实场景的高效深度学习方法研究", 38, PRIMD, HEAD, bold=True, spacing=1.1)
    text(s, ML, 3.75, CW - 1.5, 0.7,
         "An Efficient Deep Learning Approach for Real-World Scenarios",
         16, GRAY, SERIF, spacing=1.1)
    hline(s, ML + 0.02, 4.75, 1.1, PRIM, pt=2.5)
    text(s, ML, 5.15, CW, 0.4, "汇报人：张三        指导教师：李四 教授", 15, INK, BODY)
    text(s, ML, 5.65, CW, 0.4, "某某大学 · 某某学院 · 某某重点实验室", 12.5, MUTE, BODY)
    text(s, ML, PH - 0.95, CW, 0.4,
         "学位论文答辩 / 学术报告        2026 年 6 月", 11.5, MUTE, SERIF, letter=0.5)

    # ── P2 目录 ──
    s = blank(prs)
    chrome(s, "OUTLINE", "目录")
    items = ["研究背景与意义", "研究方法与框架", "实验结果与分析", "结论与未来工作"]
    y = 2.35
    for i, it in enumerate(items):
        text(s, ML, y - 0.12, 1.2, 0.9, f"0{i+1}", 38, PRIM, SERIF, bold=True)
        text(s, ML + 1.25, y + 0.06, CW - 1.25, 0.6, it, 20, INK, HEAD, bold=True)
        if i < len(items) - 1:
            hline(s, ML + 1.25, y + 0.78, CW - 1.25, LINE, pt=0.8)
        y += 1.02

    # ── P3 分隔 01 ──
    s = blank(prs); divider(s, "01", "研究背景", "BACKGROUND")

    # ── P4 研究背景 ──
    s = blank(prs)
    chrome(s, "01 / BACKGROUND", "研究背景与意义")
    text(s, ML, 2.05, CW, 1.2,
         "用两到三句话交代研究所处的领域、当前面临的核心问题，以及为什么这个问题"
         "值得研究——点明动机与现实意义，为后文的方法做铺垫。",
         15, INK, BODY, spacing=1.45)
    pts = [
        ("现实需求", "说明该问题在真实业务/科研场景中的迫切性与价值。"),
        ("现存不足", "概括既有方案的主要局限，如效率、精度或可扩展性。"),
        ("本文目标", "一句话点出本研究要达成的核心目标与切入角度。"),
    ]
    y = 3.7
    for h, d in pts:
        rect(s, ML, y + 0.07, 0.14, 0.14, PRIM)
        text(s, ML + 0.34, y, 2.0, 0.4, h, 15, PRIMD, HEAD, bold=True)
        text(s, ML + 2.5, y, CW - 2.5, 0.5, d, 13.5, GRAY, BODY, spacing=1.3)
        y += 0.78

    # ── P5 研究现状（两栏） ──
    s = blank(prs)
    chrome(s, "01 / RELATED WORK", "国内外研究现状")
    colw = (CW - 0.6) / 2
    for ci, (head, body) in enumerate([
        ("国外研究进展", "概述国外代表性工作的思路与成果，指出其优势与遗留问题，"
                      "保持与右栏字数相近、句式一致。"),
        ("国内研究进展", "概述国内代表性工作的思路与成果，指出其优势与遗留问题，"
                      "与右栏并列同构、便于对照阅读。"),
    ]):
        x = ML + ci * (colw + 0.6)
        rect(s, x, 2.15, colw, 3.3, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.15, colw, PRIM, pt=2.5)
        text(s, x + 0.3, 2.5, colw - 0.6, 0.5, head, 17, PRIMD, HEAD, bold=True)
        text(s, x + 0.3, 3.2, colw - 0.6, 2.0, body, 13.5, GRAY, BODY, spacing=1.5)

    # ── P6 分隔 02 ──
    s = blank(prs); divider(s, "02", "研究方法", "METHOD")

    # ── P7 研究方法 ──
    s = blank(prs)
    chrome(s, "02 / METHOD", "研究方法与整体框架")
    lw = CW * 0.46
    text(s, ML, 2.15, lw, 3.0,
         "分点或成段阐述方法的核心思路：所提出的模型/算法由哪几个关键模块构成，"
         "各自解决什么问题，以及它们如何协同工作。建议先讲整体、再讲关键创新点。",
         14.5, INK, BODY, spacing=1.55)
    fx = ML + lw + 0.6; fw = CW - lw - 0.6
    rect(s, fx, 2.15, fw, 3.0, CARD, border=LINE, bw=1.0)
    text(s, fx, 3.35, fw, 0.5, "建议放方法整体框架示意图", 12, MUTE, BODY, align=PP_ALIGN.CENTER)
    text(s, fx, 5.25, fw, 0.4, "图 1：方法整体框架", 12, PRIMD, HEAD, bold=True, align=PP_ALIGN.CENTER)

    # ── P8 分隔 03 ──
    s = blank(prs); divider(s, "03", "实验结果", "EXPERIMENTS")

    # ── P9 关键指标 ──
    s = blank(prs)
    chrome(s, "03 / RESULTS", "实验结果与分析")
    cards = [("+12.3%", "准确率提升"), ("−41%", "推理耗时"), ("0.92", "F1 分数")]
    cw3 = (CW - 2 * 0.5) / 3
    for i, (num, lab) in enumerate(cards):
        x = ML + i * (cw3 + 0.5)
        rect(s, x, 2.25, cw3, 2.0, CARD, border=LINE, bw=1.0)
        hline(s, x, 2.25, cw3, PRIM, pt=2.5)
        text(s, x, 2.65, cw3, 0.9, num, 40, PRIMD, SERIF, bold=True, align=PP_ALIGN.CENTER)
        text(s, x, 3.65, cw3, 0.4, lab, 14, GRAY, BODY, align=PP_ALIGN.CENTER)
    text(s, ML, 4.8, CW, 0.9,
         "一句话总结实验关键发现：相较基线方法，本方法在保持精度的同时显著降低了开销，"
         "验证了所提思路的有效性。", 14, INK, BODY, spacing=1.45)

    # ── P10 结果可视化 ──
    s = blank(prs)
    chrome(s, "03 / RESULTS", "结果可视化与对比")
    rect(s, ML, 2.15, CW, 2.7, CARD, border=LINE, bw=1.0)
    text(s, ML, 3.3, CW, 0.5, "建议放结果对比图 / 消融实验图", 12, MUTE, BODY, align=PP_ALIGN.CENTER)
    text(s, ML, 5.0, CW, 0.4, "图 2：不同方法在基准数据集上的对比", 12.5, PRIMD, HEAD, bold=True)
    text(s, ML, 5.5, CW, 0.6,
         "对图表作简要解读：指出关键趋势、最优结果及其原因。", 13.5, GRAY, BODY, spacing=1.4)

    # ── P11 讨论 ──
    s = blank(prs)
    chrome(s, "03 / DISCUSSION", "讨论")
    text(s, ML, 2.05, CW, 1.1,
         "围绕结果展开讨论：方法为何有效、在什么条件下表现最好、是否存在局限或反例，"
         "以及这些发现对该领域的启示。", 15, INK, BODY, spacing=1.45)
    for i, (h, d) in enumerate([
        ("优势", "总结本方法相较已有工作的主要长处。"),
        ("局限", "客观指出当前方法尚未解决的问题或适用边界。"),
    ]):
        y = 3.6 + i * 0.95
        rect(s, ML, y + 0.05, 0.14, 0.14, PRIM)
        text(s, ML + 0.34, y, 1.6, 0.4, h, 15, PRIMD, HEAD, bold=True)
        text(s, ML + 1.9, y, CW - 1.9, 0.6, d, 13.5, GRAY, BODY, spacing=1.3)

    # ── P12 分隔 04 ──
    s = blank(prs); divider(s, "04", "结论与展望", "CONCLUSION")

    # ── P13 结论 ──
    s = blank(prs)
    chrome(s, "04 / CONCLUSION", "结论与未来工作")
    concl = [
        "凝练本文的第一项核心结论或贡献。",
        "凝练本文的第二项核心结论或贡献。",
        "凝练本文的第三项核心结论或贡献。",
    ]
    y = 2.2
    for i, c in enumerate(concl):
        text(s, ML, y - 0.06, 0.8, 0.6, f"0{i+1}", 24, PRIM, SERIF, bold=True)
        text(s, ML + 0.95, y, CW - 0.95, 0.6, c, 16, INK, HEAD, bold=True)
        y += 0.82
    hline(s, ML, y + 0.05, CW, LINE, pt=0.8)
    text(s, ML, y + 0.25, 2.0, 0.4, "未来工作", 14, PRIMD, HEAD, bold=True)
    text(s, ML + 1.7, y + 0.25, CW - 1.7, 0.8,
         "展望后续可改进的方向，如更大规模验证、更广的应用场景或方法上的延伸。",
         13.5, GRAY, BODY, spacing=1.4)

    # ── P14 参考文献 ──
    s = blank(prs)
    chrome(s, "REFERENCES", "参考文献")
    refs = [
        "[1] 作者. 论文标题. 期刊/会议, 年份.",
        "[2] 作者. 论文标题. 期刊/会议, 年份.",
        "[3] 作者. 论文标题. 期刊/会议, 年份.",
        "[4] Author A, Author B. Paper Title. Conference, Year.",
        "[5] Author C. Paper Title. Journal, Year.",
    ]
    text(s, ML, 2.15, CW, 3.6, refs, 13.5, GRAY, BODY, spacing=1.8)

    # ── P15 致谢 ──
    s = blank(prs)
    rect(s, 0, 0, PW, PH, TINT)
    rect(s, 0, 0, 0.18, PH, PRIM)
    text(s, ML, 2.6, CW, 0.5, "THANK YOU", 14, PRIM, SERIF, bold=True, letter=4.0)
    text(s, ML, 3.15, CW, 1.0, "致谢", 46, PRIMD, HEAD, bold=True)
    text(s, ML, 4.35, CW, 0.6, "感谢各位老师与同学的聆听，敬请批评指正。", 16, GRAY, BODY)
    text(s, ML, PH - 1.0, CW, 0.4, "联系方式：zhangsan@univ.edu.cn", 12.5, MUTE, SERIF)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(str(OUT))
    print(f"[ok] saved {OUT}  ({len(list(prs.slides))} slides)")


if __name__ == "__main__":
    main()
