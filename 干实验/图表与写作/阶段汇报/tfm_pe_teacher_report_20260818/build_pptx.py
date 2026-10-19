#!/usr/bin/env python3
"""16:9 teacher deck. Layouts follow generated comps in assets/layouts/."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818')
ORIG = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/assets/orig')
LAYOUT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/assets/layouts')
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/output/TFM_PrimeEditing_教师汇报_竞赛方案.pptx')

SLIDE_W = 13.3333333333
SLIDE_H = 7.5

NAVY = RGBColor(0x1A, 0x3A, 0x5C)
BLUE = RGBColor(0x2B, 0x6C, 0xB0)
ICE = RGBColor(0xE8, 0xF1, 0xF8)
INK = RGBColor(0x1A, 0x23, 0x32)
MUTED = RGBColor(0x5A, 0x6A, 0x7A)
RULE = RGBColor(0xC5, 0xD0, 0xDC)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)


def _set_run_font(run, name: str, size_pt: float, bold: bool | None, color: RGBColor) -> None:
    run.font.name = name
    run.font.size = Pt(size_pt)
    run.font.bold = bold
    run.font.color.rgb = color
    rpr = run._r.get_or_add_rPr()
    for tag in ("ea", "cs"):
        el = rpr.find(qn(f"a:{tag}"))
        if el is None:
            el = rpr.makeelement(qn(f"a:{tag}"), {})
            rpr.append(el)
        el.set("typeface", name)


def add_textbox(
    slide,
    x,
    y,
    w,
    h,
    text,
    *,
    font_name="黑体",
    size=22,
    bold=False,
    color=INK,
    align=PP_ALIGN.LEFT,
    anchor=MSO_ANCHOR.TOP,
    space_after=4,
):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.word_wrap = True
    tf.auto_size = None
    try:
        tf._txBody.bodyPr.set(
            "anchor",
            {MSO_ANCHOR.MIDDLE: "ctr", MSO_ANCHOR.TOP: "t", MSO_ANCHOR.BOTTOM: "b"}.get(anchor, "t"),
        )
    except Exception:
        pass
    for i, line in enumerate(text.split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(space_after)
        run = p.add_run()
        run.text = line
        _set_run_font(run, font_name, size, bold, color)
    return box


def add_rect(slide, x, y, w, h, fill, line=None, line_w=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
    shape.shadow.inherit = False
    return shape


def add_round(slide, x, y, w, h, fill, line=None, line_w=1.0, radius=0.08):
    shape = slide.shapes.add_shape(
        MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h)
    )
    shape.fill.solid()
    shape.fill.fore_color.rgb = fill
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = line
        shape.line.width = Pt(line_w)
    try:
        shape.adjustments[0] = radius
    except Exception:
        pass
    shape.shadow.inherit = False
    return shape


def add_bar(slide) -> None:
    add_rect(slide, 0, 0, SLIDE_W, 0.10, NAVY)


def add_title(slide, text: str, *, y=0.28, h=0.88, size=22) -> None:
    add_textbox(slide, 0.42, y, 12.5, h, text, size=size, bold=True, color=NAVY)
    rule_y = y + h + 0.02
    add_rect(slide, 0.42, rule_y, 12.5, 0.015, NAVY)


def add_number(slide, n: int) -> None:
    add_textbox(
        slide,
        12.35,
        7.12,
        0.70,
        0.28,
        f"{n:02d}",
        font_name="Arial",
        size=12,
        bold=True,
        color=NAVY,
        align=PP_ALIGN.RIGHT,
    )


def add_source(slide, text: str) -> None:
    add_textbox(slide, 0.42, 7.10, 11.6, 0.28, text, size=11, color=MUTED)


def add_notes(slide, text: str) -> None:
    slide.notes_slide.notes_text_frame.text = text


def fit_size(path: Path, max_w: float, max_h: float) -> tuple[float, float]:
    im = Image.open(path)
    ar = im.width / im.height
    if max_w / max_h > ar:
        h = max_h
        w = h * ar
    else:
        w = max_w
        h = w / ar
    return w, h


def add_figure(slide, path: Path, x, y, max_w, max_h, *, align="left"):
    w, h = fit_size(path, max_w, max_h)
    if align == "center":
        x = x + (max_w - w) / 2
        y = y + (max_h - h) / 2
    elif align == "left":
        y = y + (max_h - h) / 2
    slide.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
    return x, y, w, h


def blank(prs):
    return prs.slides.add_slide(prs.slide_layouts[6])


def crop_png(src: Path, box_frac, dest: Path) -> Path:
    im = Image.open(src)
    w, h = im.size
    l, t, r, b = box_frac
    cut = im.crop((int(w * l), int(h * t), int(w * r), int(h * b)))
    dest.parent.mkdir(parents=True, exist_ok=True)
    cut.save(dest)
    return dest


def slide_cover(prs) -> None:
    s = blank(prs)
    s.shapes.add_picture(str(LAYOUT / "layout-01-cover.png"), Emu(0), Emu(0), Inches(SLIDE_W), Inches(SLIDE_H))
    add_textbox(
        s,
        0.62,
        1.72,
        7.15,
        0.40,
        "第一届全球大学生生命科学挑战赛  ·  AI 基因编辑与核酸工具设计",
        size=13,
        color=MUTED,
    )
    add_textbox(
        s,
        0.62,
        2.28,
        7.20,
        1.55,
        "用表格基础模型为 Prime Editing\n选出更高效的 pegRNA",
        size=30,
        bold=True,
        color=NAVY,
        space_after=8,
    )
    add_textbox(s, 0.62, 4.05, 7.20, 0.38, "向老师汇报参赛方案", size=18, color=INK)
    add_textbox(s, 0.62, 5.35, 7.20, 0.32, "孙熙然    徐东冉    王鹤伊", size=15, color=MUTED)
    add_textbox(s, 0.62, 5.72, 7.20, 0.28, "2026.8.18", font_name="Arial", size=13, color=MUTED)
    add_notes(s, "开场一句话：PE 已经能做编辑，难的是选 pegRNA。我们用冻结 TFM 做跨细胞排序。计算已冻结，湿实验是规划。")


def slide_outline(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "这次汇报按四条论断展开")
    cards = [
        ("1", "Prime Editing 已经能写入指定编辑；真正难的是从大量合法 pegRNA 里选出高效的那几条。"),
        ("2", "现有工具能生成候选，也能在同源数据上排序；换细胞、换实验室后排序明显变差。"),
        ("3", "表格基础模型先学会读表，再冻结使用。每条候选检索 1,000 行上下文，八个未见细胞 64-shot 都排第一。"),
        ("4", "下一步必须做配对湿实验，才能把排序变成实验收益。"),
    ]
    positions = [(0.42, 1.38), (6.88, 1.38), (0.42, 4.18), (6.88, 4.18)]
    for (x, y), (num, text) in zip(positions, cards):
        add_round(s, x, y, 6.04, 2.55, ICE, radius=0.06)
        add_textbox(s, x + 0.22, y + 0.16, 0.55, 0.48, num, font_name="Arial", size=28, bold=True, color=NAVY)
        add_textbox(s, x + 0.22, y + 0.72, 5.60, 1.65, text, size=16, color=INK)
    add_number(s, 2)
    add_notes(s, "四条论断对应后文：原理原图、领域原图、TFM 是什么、我们的 Fig.1/Fig.2、湿实验规划。第三条先讲清 TFM，再讲用法。")


def slide_figure_rail(prs, n, title, figure, rail, source, notes, title_size=20):
    s = blank(prs)
    add_bar(s)
    add_title(s, title, size=title_size)
    top, box_h = 1.36, 5.55
    fx, fy, fw, fh = add_figure(s, ORIG / figure, 0.42, top, 8.55, box_h, align="left")
    rail_x = max(fx + fw + 0.28, 9.05)
    rail_w = 13.0 - rail_x
    gap = 0.14
    card_h = (box_h - gap * (len(rail) - 1)) / len(rail)
    for i, (head, body) in enumerate(rail):
        y = top + i * (card_h + gap)
        add_round(s, rail_x, y, rail_w, card_h, ICE, radius=0.07)
        add_textbox(s, rail_x + 0.16, y + 0.10, rail_w - 0.32, 0.34, head, size=14, bold=True, color=NAVY)
        add_textbox(s, rail_x + 0.16, y + 0.44, rail_w - 0.32, card_h - 0.56, body, size=13, color=INK)
    add_source(s, source)
    add_number(s, n)
    add_notes(s, notes)
    return s


def slide_figure_chips(prs, n, title, figure, chips, source, notes, title_size=20):
    s = blank(prs)
    add_bar(s)
    add_title(s, title, size=title_size)
    add_figure(s, ORIG / figure, 0.42, 1.28, 12.50, 4.62, align="center")
    n_chip = len(chips)
    gap = 0.18
    chip_w = (12.50 - gap * (n_chip - 1)) / n_chip
    for i, (head, body) in enumerate(chips):
        x = 0.42 + i * (chip_w + gap)
        add_round(s, x, 6.08, chip_w, 0.88, ICE, radius=0.10)
        add_textbox(s, x + 0.14, 6.14, chip_w - 0.28, 0.32, head, size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 0.14, 6.46, chip_w - 0.28, 0.42, body, size=12, color=INK, align=PP_ALIGN.CENTER)
    add_source(s, source)
    add_number(s, n)
    add_notes(s, notes)
    return s


def slide_figure_callout(prs, n, title, figure, stat, stat_label, source, notes, title_size=20):
    s = blank(prs)
    add_bar(s)
    add_title(s, title, size=title_size)
    add_figure(s, ORIG / figure, 0.42, 1.36, 9.15, 5.50, align="center")
    add_round(s, 9.80, 1.55, 3.10, 5.10, ICE, radius=0.06)
    add_textbox(s, 9.95, 2.35, 2.80, 1.15, stat, font_name="Arial", size=44, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 9.98, 3.60, 2.75, 2.40, stat_label, size=15, color=INK, align=PP_ALIGN.CENTER)
    add_source(s, source)
    add_number(s, n)
    add_notes(s, notes)
    return s


def slide_figure_metrics(prs, n, title, figure, metrics, source, notes, title_size=20):
    s = blank(prs)
    add_bar(s)
    add_title(s, title, size=title_size)
    add_figure(s, ORIG / figure, 0.42, 1.36, 8.55, 5.50, align="center")
    add_round(s, 9.20, 1.45, 3.70, 2.55, ICE, radius=0.07)
    add_textbox(s, 9.35, 1.70, 3.40, 0.95, metrics[0][0], font_name="Arial", size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 9.40, 2.70, 3.30, 1.05, metrics[0][1], size=14, color=INK, align=PP_ALIGN.CENTER)
    add_round(s, 9.20, 4.20, 3.70, 2.55, ICE, radius=0.07)
    add_textbox(s, 9.35, 4.45, 3.40, 0.95, metrics[1][0], font_name="Arial", size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 9.40, 5.45, 3.30, 1.05, metrics[1][1], size=14, color=INK, align=PP_ALIGN.CENTER)
    add_source(s, source)
    add_number(s, n)
    add_notes(s, notes)
    return s


def slide_tfm(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "表格基础模型把整张表一次读入：权重事先训好，推理时不再更新参数。", size=20)
    add_figure(s, ORIG / "tabpfn2025_fig1.png", 0.38, 1.36, 8.55, 5.50, align="left")
    cards = [
        ("1  读的是表", "一行一个样本，不是碱基序列。本项目把每条 pegRNA 写成 73 列特征中的一行。"),
        ("2  权重冻结", "预训练只做一次。下游不再更新参数，也不是为每个细胞重训网络。"),
        ("3  上下文预测", "已标注行当上下文，一次前向出预测。下一页才讲 1,000 行怎么选。"),
    ]
    for i, (head, body) in enumerate(cards):
        y = 1.36 + i * 1.88
        add_round(s, 9.15, y, 3.75, 1.74, ICE, radius=0.07)
        add_textbox(s, 9.32, y + 0.12, 3.42, 0.38, head, size=15, bold=True, color=NAVY)
        add_textbox(s, 9.32, y + 0.52, 3.42, 1.10, body, size=13, color=INK)
    add_source(s, "原图：Hollmann et al., Nature 2025, 637, 319–326, Fig. 1")
    add_number(s, 8)
    add_notes(
        s,
        "先把 TFM 讲清楚，再讲我们怎么用。"
        "不是 ChatGPT 读 DNA，也不是为每个细胞重训网络。"
        "左图 a：左边在上亿个合成表上预训练；右边把真实表整张喂进去，一次前向。"
        "左图 b：表的每个格子是一个节点，既看同一行的特征，也看上下文里的其他行。"
        "我们用的是冻结的 TabPFN3。下一页才讲 1,000 行怎么选。",
    )


def slide_pipeline(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "我们不重训编辑器，只用冻结 TFM 为每条候选检索 1,000 行上下文。", size=20)
    cropped = crop_png(
        LAYOUT / "layout-09-pipeline.png",
        (0.02, 0.10, 0.98, 0.88),
        LAYOUT / "_pipeline_crop.png",
    )
    add_figure(s, cropped, 0.35, 1.40, 12.60, 4.55, align="center")
    labels = ["目标编辑", "生成 pegRNA", "73 列特征", "冻结检索 1,000 行", "效率排序"]
    for i, label in enumerate(labels):
        x = 0.42 + i * 2.56
        add_textbox(s, x, 6.08, 2.40, 0.36, label, size=13, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_source(s, "方法：PRIDICT2 兼容生成器 + TabPFN3-Policy；64-shot 目标细胞 + 936 行 HEK293T")
    add_number(s, 9)
    add_notes(
        s,
        "上一页讲了 TFM 是什么。这一页落到 pegRNA：生成与评分解耦，模型参数冻结。"
        "Policy 为每条 query 选 1,000 行上下文，而不是随机堆 8,023 行。"
        "要回答的问题：新细胞只给 64 个标签，能不能排好。",
    )


def slide_result(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_textbox(s, 0.42, 0.28, 10.4, 0.88, "在防泄漏的八细胞 64-shot 协议下，TabPFN3-Policy 在每个细胞上都排第一。", size=20, bold=True, color=NAVY)
    add_round(s, 11.05, 0.40, 1.85, 0.52, NAVY, radius=0.18)
    add_textbox(
        s,
        11.05,
        0.44,
        1.85,
        0.44,
        "0.757",
        font_name="Arial",
        size=18,
        bold=True,
        color=WHITE,
        align=PP_ALIGN.CENTER,
        anchor=MSO_ANCHOR.MIDDLE,
    )
    add_rect(s, 0.42, 1.18, 12.50, 0.015, NAVY)
    add_figure(s, ORIG / "our_fig1.png", 0.42, 1.32, 12.50, 5.55, align="center")
    add_source(s, "本项目 Fig. 1；宏平均 Spearman 0.757；数据：formal_v1/main_experiment")
    add_number(s, 10)
    add_notes(
        s,
        "只记一个数：0.757。8/8 细胞第一。1,000 行 Policy 高于 8,023 行随机上下文。"
        "d 图是外部 OptiPrime held-out，五细胞全胜。DLD1 密封，不算分。",
    )


def slide_mechanism(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "模型最敏感的是设计几何和 spacer；这还不是细胞里的因果证明。", size=20)
    add_figure(s, ORIG / "our_fig2.png", 0.42, 1.26, 12.50, 4.68, align="center")
    add_round(s, 0.42, 6.08, 6.04, 0.88, ICE, radius=0.10)
    add_textbox(s, 0.58, 6.14, 5.72, 0.30, "Design geometry", font_name="Arial", size=14, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 0.58, 6.46, 5.72, 0.40, "位移 10.1 pp，Spearman 掉 0.189", size=13, color=INK, align=PP_ALIGN.CENTER)
    add_round(s, 6.88, 6.08, 6.04, 0.88, ICE, radius=0.10)
    add_textbox(s, 7.04, 6.14, 5.72, 0.30, "Spacer", font_name="Arial", size=14, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 7.04, 6.46, 5.72, 0.40, "与 pe_on 对齐 0.436", size=13, color=INK, align=PP_ALIGN.CENTER)
    add_source(s, "本项目 Fig. 2；特征扰动与 OptiPrime 伪速率对齐")
    add_number(s, 11)
    add_notes(
        s,
        "设计几何位移 10.1 pp，Spearman 掉 0.189。spacer 与 pe_on 对齐 0.436。"
        "必须说：这是模型敏感性，用来提出湿实验假设，不是新机制发现。",
    )


def slide_wetlab(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "下一步用配对湿实验检验：高分候选是否真的更高效。", size=20)
    for i, name in enumerate(["位点 1", "位点 2", "位点 3"]):
        x = 0.42 + i * 4.30
        add_round(s, x, 1.40, 4.10, 3.55, WHITE, line=BLUE, line_w=1.25, radius=0.05)
        add_round(s, x + 0.18, 1.56, 0.42, 0.42, NAVY, radius=0.5)
        add_textbox(s, x + 0.18, 1.58, 0.42, 0.38, str(i + 1), font_name="Arial", size=16, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 0.70, 1.60, 3.10, 0.36, name, size=16, bold=True, color=NAVY)
        add_round(s, x + 0.18, 2.20, 1.78, 2.50, ICE, radius=0.08)
        add_textbox(s, x + 0.26, 2.40, 1.62, 0.70, "4 条\nTFM 高分", size=14, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 0.26, 3.20, 1.62, 1.20, "处理组", size=13, color=INK, align=PP_ALIGN.CENTER)
        add_round(s, x + 2.14, 2.20, 1.78, 2.50, RGBColor(0xF4, 0xF7, 0xFA), line=RULE, radius=0.08)
        add_textbox(s, x + 2.22, 2.40, 1.62, 0.70, "4 条\n特征匹配", size=14, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 2.22, 3.20, 1.62, 1.20, "对照", size=13, color=INK, align=PP_ALIGN.CENTER)
    specs = [
        ("细胞", "HeLa 或 A549"),
        ("重复", "3 个生物学重复，盲法"),
        ("读出", "扩增子 NGS，效率 + indel"),
        ("规模", "3 × 8 × 3 = 72 单元"),
        ("状态", "规划中，尚未开始"),
    ]
    add_round(s, 0.42, 5.12, 12.50, 1.78, ICE, radius=0.06)
    for i, (k, v) in enumerate(specs):
        x = 0.58 + i * 2.48
        add_textbox(s, x, 5.28, 2.32, 0.32, k, size=13, bold=True, color=NAVY)
        add_textbox(s, x, 5.64, 2.32, 1.10, v, size=13, color=INK)
    add_source(s, "规划稿：BIB_BUDGET_PLAN_10W.md；3 位点 × 8 候选 × 3 重复；尚未开始")
    add_number(s, 12)
    add_notes(
        s,
        "每个位点 4 条高分对 4 条特征匹配对照。主细胞 HeLa 或 A549。NGS 读效率。"
        "成功标准：高分组显著高于对照，预测秩与实测相关。请明确说还没做。",
    )


def slide_status(prs) -> None:
    s = blank(prs)
    add_bar(s)
    add_title(s, "计算主结果已经冻结；湿实验和多轮闭环仍是规划。", size=20)
    cols = [
        ("已经完成", "统一数据\n候选生成器\n八细胞主榜\n官方权重审计\nOptiPrime 对照\n特征机制\n计算机干预"),
        ("规划中，不要说成结果", "3 位点配对湿实验\nPBS/RTT 模块互换\n真实多轮 BO\n公开 scorer\nDLD1 解封"),
        ("现在不承诺", "大片段编辑\n体内治疗\n植物体系\n零样本已经解决\n全新位点已经解决"),
    ]
    fills = [ICE, RGBColor(0xF0, 0xF5, 0xFA), WHITE]
    lines = [None, None, BLUE]
    for i, ((head, body), fill, line) in enumerate(zip(cols, fills, lines)):
        x = 0.42 + i * 4.30
        add_round(s, x, 1.42, 4.10, 5.40, fill, line=line, line_w=1.25, radius=0.05)
        add_round(s, x + 1.72, 1.62, 0.66, 0.66, NAVY, radius=0.5)
        mark = ["✓", "··", "–"][i]
        add_textbox(s, x + 1.72, 1.70, 0.66, 0.52, mark, font_name="Arial", size=18, bold=True, color=WHITE, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 0.22, 2.48, 3.66, 0.85, head, size=16, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
        add_textbox(s, x + 0.28, 3.40, 3.54, 3.10, body, size=15, color=INK)
    add_source(s, "竞赛要求：真问题、真数据、真验证。当前可答辩的是计算验证。")
    add_number(s, 13)
    add_notes(s, "老师若问能不能参赛：计算部分可复现。缺的是前瞻湿实验。建议先用主榜参赛，湿实验作为下一步。")


def slide_thanks(prs) -> None:
    s = blank(prs)
    s.shapes.add_picture(str(LAYOUT / "layout-14-thanks.png"), Emu(0), Emu(0), Inches(SLIDE_W), Inches(SLIDE_H))
    add_textbox(s, 1.2, 3.55, 10.9, 0.90, "谢谢老师", size=40, bold=True, color=NAVY, align=PP_ALIGN.CENTER)
    add_textbox(s, 1.2, 4.55, 10.9, 0.42, "欢迎批评和指定下一步", size=18, color=MUTED, align=PP_ALIGN.CENTER)
    add_notes(
        s,
        "可能的问题：为什么不用深度序列模型？跨细胞少样本时，冻结 TFM + 检索更合适。"
        "0.757 算不算大？在同一 64-shot 协议下对全部重训基线都高，且 8/8 一致。"
        "湿实验何时做？最小方案 72 个单元。",
    )


def build() -> Path:
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)

    slide_cover(prs)
    slide_outline(prs)
    slide_figure_rail(
        prs,
        3,
        "Prime Editing 无需双链断裂或供体 DNA，就能写入指定编辑。",
        "anzalone2019_fig1.png",
        [
            ("无需 DSB / 供体", "2019 年原文把编辑从双链断裂里解放出来。"),
            ("nCas9-RT + pegRNA", "切口、PBS 杂交、逆转录、flap 修复。"),
            ("覆盖面", "理论上可覆盖约 89% ClinVar 致病变异。"),
        ],
        "原图：Anzalone et al., Nature 2019, 576, 149–157, Fig. 1",
        "这是 2019 年原文 Fig.1。讲 b、c 两块：nCas9-RT + pegRNA；切口→PBS 杂交→逆转录→flap 修复。"
        "a 图说明理论上可覆盖约 89% ClinVar 致病变异。",
    )
    slide_figure_chips(
        prs,
        4,
        "pegRNA 同时指定靶点，并提供要写入基因组的模板。",
        "nrg2023_fig2.png",
        [
            ("Spacer", "找到靶点"),
            ("PBS", "当作引物"),
            ("RTT", "编码要写入的编辑"),
        ],
        "原图：Chen & Liu, Nat. Rev. Genet. 2023, 24, 161–177, Fig. 2",
        "用综述图把机制讲清楚：spacer 找靶点，PBS 当引物，RTT 编码编辑；PE3 再切另一条链提高定型。",
    )
    slide_figure_chips(
        prs,
        5,
        "与核酸酶和碱基编辑相比，PE 能做的编辑类型更广，但效率仍高度位点依赖。",
        "nrg2023_fig1.png",
        [
            ("核酸酶", "容易 indel"),
            ("碱基编辑", "只能做部分转换"),
            ("Prime Editing", "可替换、插入、删除"),
        ],
        "原图：Chen & Liu, Nat. Rev. Genet. 2023, 24, 161–177, Fig. 1",
        "左：核酸酶容易 indel；中：碱基编辑只能做部分转换；右：PE 可替换、插入、删除。"
        "综述也写了：效率随位点、细胞和编辑类型变化很大。这就是后面要排序的原因。",
    )
    slide_figure_callout(
        prs,
        6,
        "规则设计工具可以批量生成 pegRNA，但推荐设计的实测效率仍然不稳定。",
        "primedesign_fig3.png",
        "35%",
        "位点平均编辑 ≥10%\n规则解决的是“有没有候选”，不是“哪条最好”。",
        "原图：Hsu et al., Nat. Commun. 2021, 12, 1034, Fig. 3",
        "PrimeDesign 在 20 个致病变异上验证：只有约 35% 位点平均编辑 ≥10%。"
        "图 a 里有的位点很高，有的接近 0。规则解决的是“有没有候选”，不是“哪条最好”。",
    )
    slide_figure_metrics(
        prs,
        7,
        "深度学习在同源测试上已经能准确排序编辑效率。",
        "pridict2023_fig2.png",
        [
            ("0.85", "同源测试\nSpearman"),
            ("0.55", "跨实验室会掉\n规则不能直接搬到新细胞"),
        ],
        "原图：Mathis et al., Nat. Biotechnol. 2023, 41, 1151–1159, Fig. 2",
        "PRIDICT 在自有测试上 Spearman 约 0.85。这证明排序是可行的。"
        "但同一工作跨实验室会掉到约 0.55；HEK293T 还是 MMR 缺陷细胞，规则不能直接搬到新细胞。",
    )
    slide_tfm(prs)
    slide_pipeline(prs)
    slide_result(prs)
    slide_mechanism(prs)
    slide_wetlab(prs)
    slide_status(prs)
    slide_thanks(prs)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUT)
    return OUT


if __name__ == "__main__":
    print("wrote", build())
