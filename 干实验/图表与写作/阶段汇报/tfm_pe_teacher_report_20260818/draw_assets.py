#!/usr/bin/env python3
"""Draw teacher-talk figures in the blue scientific palette."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818')
ASSETS = (REPOSITORY_ROOT / '干实验/图表与写作/阶段汇报/tfm_pe_teacher_report_20260818/assets')

NAVY = (14, 40, 65)
STEEL = (21, 96, 130)
CYAN = (15, 158, 213)
ORANGE = (233, 113, 50)
GREEN = (25, 107, 36)
BURGUNDY = (192, 80, 77)
INK = (34, 34, 34)
MUTED = (90, 101, 112)
LINE = (210, 216, 222)
SOFT = (244, 247, 250)
BAND = (232, 241, 246)
WHITE = (255, 255, 255)
PALE_ORANGE = (255, 241, 232)
PALE_GREEN = (232, 244, 234)
PALE_RED = (250, 236, 236)


def font(size: int, bold: bool = False, latin: bool = False) -> ImageFont.FreeTypeFont:
    if latin:
        path = (
            "/System/Library/Fonts/Supplemental/Arial Bold.ttf"
            if bold
            else "/System/Library/Fonts/Supplemental/Arial.ttf"
        )
        return ImageFont.truetype(path, size)
    path = "/System/Library/Fonts/STHeiti Medium.ttc" if bold else "/System/Library/Fonts/STHeiti Light.ttc"
    return ImageFont.truetype(path, size, index=0)


def canvas(w: int = 2200, h: int = 1280) -> tuple[Image.Image, ImageDraw.ImageDraw]:
    im = Image.new("RGB", (w, h), WHITE)
    return im, ImageDraw.Draw(im)


def measure(draw: ImageDraw.ImageDraw, text: str, fnt: ImageFont.FreeTypeFont) -> tuple[int, int]:
    box = draw.textbbox((0, 0, 0, 0), text, font=fnt)
    return box[2] - box[0], box[3] - box[1]


def text(
    draw: ImageDraw.ImageDraw,
    xy: tuple[int, int],
    s: str,
    fnt: ImageFont.FreeTypeFont,
    fill=INK,
    anchor: str = "lt",
) -> None:
    draw.text(xy, s, font=fnt, fill=fill, anchor=anchor)


def center_text(draw, box, s, fnt, fill=INK) -> None:
    x1, y1, x2, y2 = box
    draw.text(((x1 + x2) / 2, (y1 + y2) / 2), s, font=fnt, fill=fill, anchor="mm")


def round_box(draw, box, r=18, fill=SOFT, outline=LINE, width=2) -> None:
    draw.rounded_rectangle(box, radius=r, fill=fill, outline=outline, width=width)


def arrow_right(draw, x1, y, x2, fill=STEEL, w=6) -> None:
    draw.line((x1, y, x2 - 18, y), fill=fill, width=w)
    draw.polygon([(x2, y), (x2 - 22, y - 12), (x2 - 22, y + 12)], fill=fill)


def save(im: Image.Image, name: str) -> Path:
    path = ASSETS / name
    im.save(path, "PNG")
    return path


def fig_pe_mechanism() -> Path:
    im, d = canvas(2200, 1260)
    title_f = font(36, bold=True)
    body = font(26)
    small = font(22)
    latin = font(24, latin=True, bold=True)
    tiny = font(20)

    steps = [
        ("1", "识别并切口", "nCas9 结合靶点\n在 PAM 链切口", BAND, STEEL),
        ("2", "PBS 杂交", "pegRNA 3' 端 PBS\n与切口 3' 端配对", (224, 238, 247), CYAN),
        ("3", "逆转录写入", "RT 以 RTT 为模板\n把目标编辑写进 DNA", PALE_ORANGE, ORANGE),
        ("4", "修复定型", "细胞修复竞争后\n留下目标编辑", PALE_GREEN, GREEN),
    ]
    gap = 36
    left = 50
    top = 40
    box_w = 470
    box_h = 250
    for i, (num, title, desc, bg, accent) in enumerate(steps):
        x = left + i * (box_w + gap + 40)
        y = top
        round_box(d, (x, y, x + box_w, y + box_h), r=22, fill=bg, outline=accent, width=3)
        d.ellipse((x + 22, y + 22, x + 72, y + 72), fill=accent)
        center_text(d, (x + 22, y + 22, x + 72, y + 72), num, font(30, bold=True, latin=True), WHITE)
        text(d, (x + 92, y + 34), title, title_f, NAVY)
        for j, line in enumerate(desc.split("\n")):
            text(d, (x + 36, y + 110 + j * 42), line, body, INK)
        if i < 3:
            arrow_right(d, x + box_w + 6, y + box_h // 2, x + box_w + gap + 34, STEEL, 7)

    # molecule strip
    y0 = 360
    round_box(d, (50, y0, 2150, 1210), r=24, fill=SOFT, outline=LINE, width=2)
    text(d, (80, y0 + 28), "PE2 核心：切口酶 + 逆转录酶 + 一条 pegRNA", font(32, bold=True), NAVY)

    # DNA duplex
    dna_y = 560
    d.line((120, dna_y, 2080, dna_y), fill=STEEL, width=10)
    d.line((120, dna_y + 36, 2080, dna_y + 36), fill=CYAN, width=10)
    text(d, (120, dna_y - 48), "靶 DNA", body, MUTED)
    # nick
    d.line((980, dna_y + 36, 1040, dna_y + 36), fill=WHITE, width=12)
    d.line((1010, dna_y + 28, 1010, dna_y + 70), fill=BURGUNDY, width=5)
    text(d, (1020, dna_y + 74), "切口", small, BURGUNDY)

    # PAM
    round_box(d, (1180, dna_y - 18, 1320, dna_y + 54), r=8, fill=NAVY, outline=NAVY)
    center_text(d, (1180, dna_y - 18, 1320, dna_y + 54), "PAM", latin, WHITE)

    # PE2 protein
    round_box(d, (700, 780, 1180, 980), r=20, fill=NAVY, outline=NAVY)
    center_text(d, (700, 790, 1180, 880), "nCas9 (H840A)", latin, WHITE)
    center_text(d, (700, 870, 1180, 960), "M-MLV RT", latin, (180, 220, 240))
    text(d, (740, 990), "PE2 融合蛋白", small, MUTED)

    # pegRNA
    px, py = 1280, 820
    parts = [
        (180, STEEL, "spacer"),
        (160, (90, 90, 90), "scaffold"),
        (220, ORANGE, "RTT"),
        (150, GREEN, "PBS"),
    ]
    x = px
    for w, color, label in parts:
        d.rounded_rectangle((x, py, x + w, py + 70), radius=10, fill=color)
        center_text(d, (x, py, x + w, py + 70), label, latin, WHITE)
        x += w + 8
    text(d, (px, py - 42), "pegRNA  5' → 3'", body, NAVY)
    # PBS anneal curve
    d.arc((1480, 600, 1760, 860), start=0, end=180, fill=GREEN, width=6)
    text(d, (1680, 700), "PBS 杂交到切口链", small, GREEN)

    text(
        d,
        (80, 1120),
        "2019 年 Liu 实验室：无需双链断裂即可做替换、小插入和小缺失，理论上覆盖约 89% ClinVar 致病变异。",
        tiny,
        MUTED,
    )
    return save(im, "fig_pe_mechanism.png")


def fig_pegrna() -> Path:
    im, d = canvas(2200, 1180)
    text(d, (60, 40), "同一目标编辑，合法 pegRNA 可以有很多条", font(34, bold=True), NAVY)

    # big pegRNA
    y = 160
    parts = [
        (420, STEEL, "spacer", "决定靶点与 PAM"),
        (380, (70, 78, 86), "scaffold", "Cas9 结合骨架"),
        (560, ORANGE, "RTT", "编码目标编辑和同源"),
        (420, GREEN, "PBS", "与切口 3' 端杂交"),
    ]
    x = 140
    for w, color, label, desc in parts:
        d.rounded_rectangle((x, y, x + w, y + 150), radius=16, fill=color)
        center_text(d, (x, y, x + w, y + 90), label, font(36, latin=True, bold=True), WHITE)
        center_text(d, (x, y + 70, x + w, y + 140), desc, font(24), WHITE)
        x += w + 18
    text(d, (140, y - 50), "5'", font(28, latin=True, bold=True), MUTED)
    text(d, (2050, y + 50), "3'", font(28, latin=True, bold=True), MUTED)

    # rules
    cards = [
        ("经验起点", "PBS 8–15 nt\nRTT 10–20 nt\n避开 ≥4 连续 U"),
        ("位点依赖", "最优 PBS/RTT\n不能由简单规则\n一次算准"),
        ("初筛习惯", "文献常建议\nPBS × RTT 的 3×3\n矩阵先做 9 条"),
        ("真正瓶颈", "候选合法不难\n难的是谁更高效\n实验测不过来"),
    ]
    for i, (t, body) in enumerate(cards):
        cx = 80 + i * 530
        round_box(d, (cx, 420, cx + 500, 780), r=20, fill=SOFT, outline=LINE)
        d.rectangle((cx, 420, cx + 500, 490), fill=NAVY)
        center_text(d, (cx, 420, cx + 500, 490), t, font(28, bold=True), WHITE)
        for j, line in enumerate(body.split("\n")):
            text(d, (cx + 36, 530 + j * 58), line, font(28), INK)

    text(
        d,
        (80, 860),
        "因此：生成候选是规则问题，选出高效候选才是计算问题。",
        font(32, bold=True),
        BURGUNDY,
    )
    text(
        d,
        (80, 940),
        "早期工具给出的是启发式排序；实验者面对几十到几百条合法 pegRNA，不可能全部合成。",
        font(26),
        MUTED,
    )
    return save(im, "fig_pegrna.png")


def fig_bottleneck() -> Path:
    im, d = canvas(2200, 1180)
    # funnel-like three layers
    layers = [
        (40, 70, "1 个目标编辑", "替换 / 插入 / 缺失", NAVY, WHITE),
        (300, 110, "多条合法 spacer", "PAM 与位置约束仍可枚举", STEEL, WHITE),
        (560, 160, "PBS × RTT 组合爆炸", "几十到几百条都合法", CYAN, NAVY),
        (820, 220, "实验室只能测很少几条", "3×3 初筛大约 9 条，其余全靠排序", BURGUNDY, WHITE),
    ]
    for y, pad, title, sub, bg, fg in layers:
        round_box(d, (pad, y, 2200 - pad, y + 220), r=22, fill=bg, outline=bg)
        text(d, (pad + 40, y + 42), title, font(36, bold=True), fg)
        sub_fill = MUTED if fg == NAVY else (fg if fg != WHITE else (230, 236, 240))
        text(d, (pad + 40, y + 120), sub, font(28), sub_fill)
    return save(im, "fig_bottleneck.png")


def fig_rule_tools() -> Path:
    im, d = canvas(2200, 1220)
    headers = ["工具", "做什么", "局限（文献/本仓库综述）"]
    rows = [
        ("PrimeDesign", "批量枚举 spacer / PBS / RTT", "20 个内源位点中仅 35%\n平均编辑 ≥10%"),
        ("PE-Designer\npegFinder / pegIT", "网页或脚本生成合法候选", "规则过滤为主\n不提供可靠效率排序"),
        ("PnB Designer", "全基因组变异批量设计", "pegRNA Score 与实验效率\n仅弱相关"),
        ("PlantPegDesigner\nEditABLE", "植物优化；或规则+ML 精选", "仍依赖后续模型\n跨体系问题没有消失"),
    ]
    col_w = [420, 720, 860]
    x0, y0 = 80, 40
    h_head, h_row = 90, 250
    # header
    x = x0
    for w, h in zip(col_w, headers):
        d.rectangle((x, y0, x + w, y0 + h_head), fill=NAVY)
        center_text(d, (x, y0, x + w, y0 + h_head), h, font(28, bold=True), WHITE)
        x += w
    for i, (a, b, c) in enumerate(rows):
        y = y0 + h_head + i * h_row
        bg = SOFT if i % 2 == 0 else WHITE
        x = x0
        vals = [a, b, c]
        for j, (w, val) in enumerate(zip(col_w, vals)):
            d.rectangle((x, y, x + w, y + h_row), fill=bg, outline=LINE, width=2)
            lines = val.split("\n")
            fnt = font(26, bold=j == 0)
            total_h = len(lines) * 44
            ty = y + (h_row - total_h) / 2
            for k, line in enumerate(lines):
                fill = BURGUNDY if j == 2 else INK
                text(d, (x + 28, ty + k * 44), line, fnt, fill)
            x += w
    text(d, (80, 1140), "共性：规则能生成候选，但不能告诉实验者该先合成哪一条。", font(28, bold=True), NAVY)
    return save(im, "fig_rule_tools.png")


def fig_ml_gap() -> Path:
    im, d = canvas(2200, 1200)
    text(d, (70, 30), "同源测试可以很高，换实验室或换细胞后明显回落", font(32, bold=True), NAVY)

    pairs = [
        ("PRIDICT", 0.85, 0.55, "自有测试 → 跨实验室", False),
        ("DeepPE\n(在 PRIDICT 数据)", 0.20, None, "外部数据几乎排不动", False),
        ("领域通病", 0.90, 0.50, "同源 0.85–0.95\n跨体系常到 0.4–0.6", False),
        ("ePRIDICT +\nPRIDICT2", 0.41, 0.66, "加染色质后回升\n但仍未解决跨细胞", True),
    ]
    for i, (name, a, b, note, improved) in enumerate(pairs):
        x = 70 + i * 530
        round_box(d, (x, 120, x + 500, 1080), r=22, fill=SOFT, outline=LINE)
        for j, line in enumerate(name.split("\n")):
            text(d, (x + 30, 150 + j * 44), line, font(28, bold=True), NAVY)
        d.ellipse((x + 170, 320, x + 330, 480), fill=STEEL)
        center_text(d, (x + 170, 320, x + 330, 480), f"{a:.2f}", font(40, latin=True, bold=True), WHITE)
        text(d, (x + 250, 500), "同源 / 起点", font(22), MUTED, anchor="ma")
        if b is not None:
            accent = GREEN if improved else BURGUNDY
            if improved:
                d.line((x + 250, 560, x + 250, 640), fill=accent, width=6)
                d.polygon([(x + 250, 560), (x + 232, 590), (x + 268, 590)], fill=accent)
            else:
                d.line((x + 250, 560, x + 250, 640), fill=accent, width=6)
                d.polygon([(x + 250, 660), (x + 232, 630), (x + 268, 630)], fill=accent)
            d.ellipse((x + 170, 680, x + 330, 840), fill=accent)
            center_text(d, (x + 170, 680, x + 330, 840), f"{b:.2f}", font(40, latin=True, bold=True), WHITE)
            text(d, (x + 250, 870), "跨实验室 / 跨位点", font(22), MUTED, anchor="ma")
        else:
            text(d, (x + 250, 700), "几乎无泛化", font(28, bold=True), BURGUNDY, anchor="ma")
        for j, line in enumerate(note.split("\n")):
            text(d, (x + 30, 940 + j * 40), line, font(22), MUTED)
    return save(im, "fig_ml_gap.png")


def fig_pipeline() -> Path:
    im, d = canvas(2200, 1180)
    boxes = [
        ("目标编辑", "位点 + 替换/Indel", STEEL),
        ("规则生成器", "PRIDICT2 兼容\n枚举合法 pegRNA", CYAN),
        ("73 列特征", "F1 sequence\n不跑生成器模型", NAVY),
        ("TFM 评分", "TabPFN3-Policy\n1,000 行上下文", ORANGE),
        ("排序交付", "先合成高分候选\n结果可回流 context", GREEN),
    ]
    y = 80
    bw, bh = 360, 280
    for i, (t, s, c) in enumerate(boxes):
        x = 50 + i * 430
        round_box(d, (x, y, x + bw, y + bh), r=20, fill=c, outline=c)
        center_text(d, (x, y + 20, x + bw, y + 110), t, font(32, bold=True), WHITE)
        for j, line in enumerate(s.split("\n")):
            text(d, (x + bw / 2, y + 150 + j * 44), line, font(24), WHITE, anchor="ma")
        if i < 4:
            arrow_right(d, x + bw + 6, y + bh // 2, x + 420, MUTED, 6)

    # three claims
    claims = [
        ("不重训编辑器", "蛋白工程不是本项目任务"),
        ("生成与评分解耦", "规则负责合法，TFM 负责排序"),
        ("context 可追加标签", "为多轮实验回流预留接口"),
    ]
    for i, (t, s) in enumerate(claims):
        x = 80 + i * 700
        round_box(d, (x, 460, x + 660, 700), r=18, fill=SOFT, outline=LINE)
        text(d, (x + 30, 490), t, font(30, bold=True), NAVY)
        text(d, (x + 30, 580), s, font(26), INK)

    round_box(d, (80, 760, 2120, 1100), r=18, fill=BAND, outline=STEEL, width=3)
    text(d, (110, 800), "要回答的问题", font(28, bold=True), STEEL)
    text(
        d,
        (110, 870),
        "给定一个新细胞，只允许用 64 个有标签靶点做适配，",
        font(32),
        INK,
    )
    text(
        d,
        (110, 940),
        "冻结的表格基础模型能不能为这个细胞可靠地排序 pegRNA？",
        font(32, bold=True),
        NAVY,
    )
    return save(im, "fig_pipeline.png")


def fig_data_protocol() -> Path:
    im, d = canvas(2200, 1220)
    # left data
    round_box(d, (50, 40, 1070, 1180), r=22, fill=SOFT, outline=LINE)
    d.rectangle((50, 40, 1070, 130), fill=NAVY)
    center_text(d, (50, 40, 1070, 130), "统一数据契约 v1.1", font(32, bold=True), WHITE)
    items = [
        ("DeepPrime S2", "原始 410,531 行"),
        ("PRIDICT2 补充表", "扩展第二来源"),
        ("on-target 观察", "465,080 条"),
        ("F1 序列特征", "73 列，参数冻结"),
        ("HEK293T 源池", "360,809 行"),
        ("DLD1", "全程密封，不算分"),
    ]
    for i, (k, v) in enumerate(items):
        y = 180 + i * 155
        text(d, (90, y), k, font(28, bold=True), NAVY)
        text(d, (90, y + 55), v, font(28), INK)

    # right protocol
    round_box(d, (1130, 40, 2150, 1180), r=22, fill=SOFT, outline=LINE)
    d.rectangle((1130, 40, 2150, 130), fill=STEEL)
    center_text(d, (1130, 40, 2150, 130), "跨细胞 64-shot 协议", font(32, bold=True), WHITE)
    items2 = [
        ("目标细胞", "8 个主榜细胞；HepG2 单列"),
        ("适配预算", "每细胞 64-shot（HepG2 为 12）"),
        ("防泄漏", "按 target_locus_id 与测试互斥"),
        ("重复", "5 个种子 × 8 细胞 = 315/315"),
        ("对照", "XGBoost / MLP / DeepPrime /\nPRIDICT2-74bp / OPED 同样微调"),
        ("主指标", "Spearman：关心的是排序"),
    ]
    for i, (k, v) in enumerate(items2):
        y = 180 + i * 155
        text(d, (1170, y), k, font(28, bold=True), STEEL)
        for j, line in enumerate(v.split("\n")):
            text(d, (1170, y + 55 + j * 40), line, font(26), INK)
    return save(im, "fig_data_protocol.png")


def fig_policy() -> Path:
    im, d = canvas(2200, 1200)
    text(d, (70, 30), "不是给更多行，而是为每一条 query 把该看的行找来", font(32, bold=True), NAVY)

    # left policy
    round_box(d, (50, 120, 1080, 1140), r=22, fill=BAND, outline=STEEL, width=4)
    text(d, (90, 150), "TabPFN3-Policy", font(34, bold=True), NAVY)
    text(d, (90, 210), "逐 query 检索 · 冻结权重 · 不更新参数", font(24), MUTED)

    blocks = [
        (64, "目标细胞 shot", "与测试位点互斥的少量标签", STEEL),
        (936, "HEK293T 邻居", "按 query 动态检索", CYAN),
    ]
    y = 300
    for n, title, sub, color in blocks:
        round_box(d, (90, y, 1040, y + 200), r=16, fill=WHITE, outline=color, width=3)
        text(d, (120, y + 40), str(n), font(56, latin=True, bold=True), color)
        text(d, (360, y + 50), title, font(30, bold=True), NAVY)
        text(d, (360, y + 115), sub, font(24), MUTED)
        y += 230
    text(d, (90, 780), "合计上下文 1,000 行", font(32, bold=True), NAVY)
    text(d, (90, 850), "HepG2 为 12-shot + 988 源域样本", font(24), MUTED)
    text(d, (90, 980), "固定检索：floor 0.25 / query 0.75 / label 0.5", font(22), MUTED)

    # right random
    round_box(d, (1140, 120, 2150, 1140), r=22, fill=SOFT, outline=LINE, width=3)
    text(d, (1180, 150), "TabPFN3-random", font(34, bold=True), MUTED)
    text(d, (1180, 210), "随机抽上下文 · 预算大 8 倍", font(24), MUTED)
    d.ellipse((1410, 380, 1890, 860), outline=LINE, width=8)
    center_text(d, (1410, 480, 1890, 700), "8,023", font(64, latin=True, bold=True), MUTED)
    center_text(d, (1410, 700, 1890, 800), "行", font(32, bold=True), MUTED)
    text(d, (1180, 920), "主实验里它的宏平均 Spearman", font(24), MUTED)
    text(d, (1180, 980), "只有 0.648，低于 1,000 行 Policy 的 0.757", font(26, bold=True), BURGUNDY)
    return save(im, "fig_policy.png")


def fig_ranking() -> Path:
    im, d = canvas(2200, 1240)
    rows = [
        ("TabPFN3-Policy  (1,000 行)", 0.7565, NAVY, True),
        ("XGBoost", 0.6983, STEEL, False),
        ("DeepPrime-F1", 0.6904, STEEL, False),
        ("PRIDICT2-74bp", 0.6812, STEEL, False),
        ("MLP", 0.6642, (120, 130, 140), False),
        ("TabPFN3-random  (8,023 行)", 0.6481, CYAN, False),
        ("OPED", 0.6209, (150, 160, 168), False),
    ]
    text(d, (70, 24), "八细胞宏平均 Spearman", font(28, bold=True), NAVY)
    xmax = 0.82
    left, right = 720, 2080
    top = 90
    bh = 140
    for i, (name, val, color, star) in enumerate(rows):
        y = top + i * (bh + 16)
        bg = BAND if star else SOFT
        round_box(d, (50, y, 2150, y + bh), r=16, fill=bg, outline=color if star else LINE, width=3 if star else 2)
        text(d, (80, y + 48), name, font(28, bold=star), NAVY if star else INK)
        bar_w = int((right - left) * (val / xmax))
        d.rounded_rectangle((left, y + 40, left + bar_w, y + 100), radius=10, fill=color)
        text(d, (left + bar_w + 20, y + 70), f"{val:.3f}", font(30, latin=True, bold=True), color, anchor="lm")
    return save(im, "fig_ranking.png")


def fig_per_cell_audit() -> Path:
    im, d = canvas(2200, 1240)
    # left per-cell
    cells = [
        ("HeLa", 0.8255),
        ("HCT116", 0.7857),
        ("NIH3T3", 0.7659),
        ("K562", 0.7399),
        ("MDA-MB-231", 0.7106),
        ("A549", 0.6442),
        ("mouse hep. in vivo", 0.6437),
        ("K562-MLH1dn", 0.9368),
    ]
    text(d, (60, 30), "Policy 在 8/8 个主榜细胞都最高", font(30, bold=True), NAVY)
    for i, (name, val) in enumerate(cells):
        col = i % 2
        row = i // 2
        x = 50 + col * 560
        y = 110 + row * 200
        round_box(d, (x, y, x + 530, y + 170), r=16, fill=SOFT, outline=LINE)
        text(d, (x + 28, y + 28), name, font(24, bold=True), MUTED)
        text(d, (x + 28, y + 80), f"{val:.3f}", font(44, latin=True, bold=True), NAVY)

    # right optiprime
    text(d, (1180, 30), "外部 OptiPrime held-out", font(30, bold=True), NAVY)
    text(d, (2140, 42), "灰 OptiPrime  ·  蓝 Policy", font(20), MUTED, anchor="ra")
    pairs = [
        ("HeLa", 0.671, 0.853),
        ("HCT116", 0.663, 0.793),
        ("NIH3T3", 0.697, 0.785),
        ("MDA-MB-231", 0.559, 0.727),
        ("A549", 0.643, 0.666),
    ]
    left, width = 1180, 960
    for i, (name, a, b) in enumerate(pairs):
        y = 110 + i * 200
        round_box(d, (left, y, left + width, y + 170), r=16, fill=SOFT, outline=LINE)
        text(d, (left + 24, y + 18), name, font(24, bold=True), MUTED)
        # two bars
        maxv = 0.95
        d.rounded_rectangle((left + 24, y + 70, left + 24 + int(700 * a / maxv), y + 100), radius=6, fill=(160, 168, 176))
        d.rounded_rectangle((left + 24, y + 112, left + 24 + int(700 * b / maxv), y + 142), radius=6, fill=NAVY)
        text(d, (left + width - 24, y + 85), f"{a:.2f}", font(20), MUTED, anchor="rm")
        text(d, (left + width - 24, y + 127), f"{b:.2f}", font(20, bold=True), NAVY, anchor="rm")
    return save(im, "fig_per_cell_audit.png")


def fig_mechanism() -> Path:
    im, d = canvas(2200, 1220)
    text(d, (60, 24), "模型最敏感的三组特征，并与 OptiPrime 伪速率对应", font(30, bold=True), NAVY)

    groups = [
        ("设计几何", "design geometry", "位移 10.1 pp", "Spearman 掉 0.189", "↔ rep_e  0.235\n↔ muts_off −0.231\n↔ mmr −0.191", ORANGE),
        ("spacer / 局部序列", "spacer & local", "位移 5.2 pp", "Spearman 掉 0.160", "↔ pe_on  0.436\n结合过程最对齐", STEEL),
        ("延伸区组成", "extension", "位移 5.1 pp", "Spearman 掉 0.073", "↔ pe_on  0.239", CYAN),
    ]
    for i, (cn, en, a, b, c, color) in enumerate(groups):
        x = 50 + i * 720
        round_box(d, (x, 110, x + 680, 780), r=22, fill=SOFT, outline=color, width=4)
        d.rectangle((x, 110, x + 680, 230), fill=color)
        center_text(d, (x, 110, x + 680, 180), cn, font(32, bold=True), WHITE)
        center_text(d, (x, 175, x + 680, 230), en, font(22, latin=True), WHITE)
        text(d, (x + 40, 280), a, font(36, bold=True), NAVY)
        text(d, (x + 40, 360), b, font(28), INK)
        for j, line in enumerate(c.split("\n")):
            text(d, (x + 40, 480 + j * 50), line, font(26), MUTED)

    round_box(d, (50, 820, 2150, 1180), r=18, fill=PALE_ORANGE, outline=ORANGE, width=3)
    text(d, (90, 860), "措辞必须克制", font(28, bold=True), ORANGE)
    text(d, (90, 930), "这是模型敏感性 + 跨模型对应，不是细胞里的因果证明。", font(30, bold=True), NAVY)
    text(d, (90, 1010), "PBS 热稳定性斜率多为正；编辑几何正向扰动稳定压低预测；RTT 链尚未闭合。", font(26), INK)
    text(d, (90, 1080), "它们的作用是提出可检验的湿实验假设。", font(26), MUTED)
    return save(im, "fig_mechanism.png")


def fig_wet_a() -> Path:
    im, d = canvas(2200, 1220)
    text(d, (60, 24), "方案 A：配对前瞻验证  ·  证明排序能不能变成实验收益", font(30, bold=True), NAVY)

    # 3 loci
    for i, loc in enumerate(["内源位点 1", "内源位点 2", "内源位点 3"]):
        x = 50 + i * 720
        round_box(d, (x, 110, x + 680, 620), r=20, fill=SOFT, outline=LINE)
        d.rectangle((x, 110, x + 680, 180), fill=NAVY)
        center_text(d, (x, 110, x + 680, 180), loc, font(28, bold=True), WHITE)
        # 4 high + 4 matched
        for j in range(4):
            yy = 210 + j * 50
            d.rounded_rectangle((x + 40, yy, x + 310, yy + 40), radius=8, fill=STEEL)
            center_text(d, (x + 40, yy, x + 310, yy + 40), f"TFM 高分 {j+1}", font(20), WHITE)
            d.rounded_rectangle((x + 360, yy, x + 640, yy + 40), radius=8, fill=(170, 176, 182))
            center_text(d, (x + 360, yy, x + 640, yy + 40), f"特征匹配对照 {j+1}", font(20), WHITE)
        text(d, (x + 40, 430), "同一位点内配对", font(24, bold=True), NAVY)
        text(d, (x + 40, 480), "GC、PBS/RTT 长度、编辑类型尽量对齐", font(22), MUTED)
        text(d, (x + 40, 530), "只让 TFM 分数不同", font(22), MUTED)

    # bottom specs
    specs = [
        ("细胞", "HeLa 或 A549\n一个主验证系"),
        ("重复", "3 个生物学重复\n盲法编号"),
        ("读出", "扩增子 NGS\n效率 + indel"),
        ("规模", "3 × 8 × 3\n= 72 个单元"),
        ("统计", "预注册配对\nWilcoxon / 分层"),
        ("预算口径", "约 10 万元方案\n合成 / 培养 / NGS"),
    ]
    for i, (t, s) in enumerate(specs):
        x = 50 + i * 360
        round_box(d, (x, 660, x + 340, 1180), r=16, fill=WHITE, outline=STEEL, width=2)
        text(d, (x + 24, 690), t, font(26, bold=True), STEEL)
        for j, line in enumerate(s.split("\n")):
            text(d, (x + 24, 780 + j * 50), line, font(24), INK)
    return save(im, "fig_wet_a.png")


def fig_wet_b() -> Path:
    im, d = canvas(2200, 1220)
    text(d, (60, 24), "方案 B：机制模块互换  +  多轮实验设计", font(30, bold=True), NAVY)

    # 6 versions
    versions = [
        ("原始", NAVY),
        ("PBS ↑", STEEL),
        ("PBS ↓", CYAN),
        ("RTT ↑", ORANGE),
        ("RTT ↓", (180, 90, 40)),
        ("PBS+RTT", GREEN),
    ]
    text(d, (60, 100), "每个位点至少 6 个版本，骨架和目标编辑保持不变", font(26), MUTED)
    for i, (name, color) in enumerate(versions):
        x = 60 + i * 355
        d.rounded_rectangle((x, 170, x + 330, 300), radius=16, fill=color)
        center_text(d, (x, 170, x + 330, 300), name, font(30, bold=True), WHITE)

    # measure order
    text(d, (60, 360), "测量顺序必须拆开，否则分不清是表达量还是机制", font(26, bold=True), NAVY)
    steps = [
        ("1", "pegRNA 丰度 / 稳定性", "先排除表达量假象"),
        ("2", "早期逆转录产物", "RTT 链的中间节点"),
        ("3", "终末编辑率 + 副产物", "才是实验者关心的终点"),
    ]
    for i, (n, t, s) in enumerate(steps):
        x = 60 + i * 710
        round_box(d, (x, 430, x + 680, 680), r=16, fill=SOFT, outline=LINE)
        d.ellipse((x + 28, 460, x + 88, 520), fill=STEEL)
        center_text(d, (x + 28, 460, x + 88, 520), n, font(28, latin=True, bold=True), WHITE)
        text(d, (x + 110, 468), t, font(26, bold=True), NAVY)
        text(d, (x + 40, 560), s, font(24), MUTED)

    # BO
    round_box(d, (60, 730, 2140, 1180), r=18, fill=BAND, outline=STEEL, width=3)
    text(d, (100, 760), "计算上可以先闭环：历史数据 in-silico 多轮 BO", font(28, bold=True), NAVY)
    text(d, (100, 840), "Round 0  用源域 context 排序  →  选一小批  →  把标签追加进 context  →  再排序剩余候选", font(26), INK)
    text(d, (100, 920), "比较 BO / 随机 / 规则 / 一次性 K-shot。这一步不花钱，但能展示“静态评分器 → 迭代实验设计”。", font(26), INK)
    text(d, (100, 1020), "候选对已在 A549 / HeLa / K562 中列出 31 对；PBS 支持 9 + 反证 4，RTT 支持 12 + 反证 6。", font(24), MUTED)
    text(d, (100, 1090), "真实多轮湿实验 BO 仍是规划，不能在答辩里说成已经做完。", font(24, bold=True), BURGUNDY)
    return save(im, "fig_wet_b.png")


def fig_competition() -> Path:
    im, d = canvas(2200, 1200)
    pillars = [
        ("真问题", "该选哪条 pegRNA\n是实验室每天会碰到的\n不是虚构任务"),
        ("真数据", "DeepPrime + PRIDICT2\n统一、可审计、防泄漏\n315/315 主实验可回追"),
        ("真验证", "计算基准已经冻结\n湿实验按配对方案规划\n不把规划说成结果"),
    ]
    for i, (t, s) in enumerate(pillars):
        x = 60 + i * 720
        round_box(d, (x, 40, x + 680, 520), r=22, fill=NAVY if i < 2 else STEEL, outline=NAVY)
        center_text(d, (x, 70, x + 680, 180), t, font(40, bold=True), WHITE)
        for j, line in enumerate(s.split("\n")):
            text(d, (x + 340, 230 + j * 70), line, font(28), WHITE, anchor="ma")

    # status table
    rows = [
        ("已完成", "统一数据、生成器、跨细胞主榜、官方权重审计、OptiPrime 对照、特征机制、in-silico 干预", GREEN),
        ("规划中", "3 位点配对湿实验、PBS/RTT 模块互换、多轮真实 BO、公开 scorer、DLD1 解封", ORANGE),
        ("不承诺", "大片段编辑、体内治疗、植物体系；也不宣称零样本或全新位点已经解决", BURGUNDY),
    ]
    for i, (k, v, c) in enumerate(rows):
        y = 580 + i * 190
        round_box(d, (60, y, 2140, y + 170), r=16, fill=SOFT, outline=c, width=3)
        d.rounded_rectangle((80, y + 45, 280, y + 125), radius=10, fill=c)
        center_text(d, (80, y + 45, 280, y + 125), k, font(26, bold=True), WHITE)
        text(d, (320, y + 60), v, font(26), INK)
    return save(im, "fig_competition.png")


def fig_summary() -> Path:
    im, d = canvas(2200, 1200)
    items = [
        ("01", "Prime Editing 已经能做编辑", "现在难的是从大量合法 pegRNA 里选出高效的那几条。"),
        ("02", "规则能生成，模型在同源数据上能排序", "跨细胞、跨实验室仍是短板；多数工具还是一次打分。"),
        ("03", "我们用冻结 TFM + 1,000 行检索", "八细胞 64-shot 宏平均 Spearman 0.757，8/8 第一；更会选上下文，而不是堆更多行。"),
        ("04", "下一步必须做配对湿实验", "高分 vs 特征匹配对照；机制上改 PBS/RTT。计算优势已冻结，湿实验还没有做。"),
    ]
    for i, (n, t, s) in enumerate(items):
        y = 40 + i * 280
        round_box(d, (50, y, 2150, y + 250), r=18, fill=SOFT, outline=LINE)
        d.ellipse((90, y + 70, 200, y + 180), fill=NAVY)
        center_text(d, (90, y + 70, 200, y + 180), n, font(28, latin=True, bold=True), WHITE)
        text(d, (240, y + 50), t, font(32, bold=True), NAVY)
        text(d, (240, y + 130), s, font(26), INK)
    return save(im, "fig_summary.png")


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    makers = [
        fig_pe_mechanism,
        fig_pegrna,
        fig_bottleneck,
        fig_rule_tools,
        fig_ml_gap,
        fig_pipeline,
        fig_data_protocol,
        fig_policy,
        fig_ranking,
        fig_per_cell_audit,
        fig_mechanism,
        fig_wet_a,
        fig_wet_b,
        fig_competition,
        fig_summary,
    ]
    for fn in makers:
        path = fn()
        print("wrote", path.name)


if __name__ == "__main__":
    main()
