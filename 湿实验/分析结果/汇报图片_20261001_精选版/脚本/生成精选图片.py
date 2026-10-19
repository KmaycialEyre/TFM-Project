"""Revise W01 and W02; retain the original W06; package only the three selected figures."""
from pathlib import Path
import csv
import hashlib
import json
import os
import zipfile
import shutil

os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/tfm-presentation-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle
from matplotlib.lines import Line2D
from matplotlib import font_manager
import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parents[1]
WET = HERE.parent
ROOT = WET.parents[2]
DATA = HERE / '作图数据'
LOCI = ['FANCF', 'DNMT1', 'HEK3', 'EMX1']
MEASURED = ['FANCF', 'HEK3', 'EMX1']
BLUE, GREEN, PURPLE, ORANGE = '#C5DFF7', '#85C684', '#BEADCB', '#FBC48F'
INK, BORDER = '#202A35', '#AFC0CF'
DONE, OPTIMIZE, NEXT = '#D8EAD9', '#F8DFC7', '#EEF0F3'
BASE_COLORS = dict(A='#34985E', C='#3477C3', G='#262626', T='#D85460', N='#777777')
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 17, 'axes.labelsize': 22,
                     'xtick.labelsize': 19, 'ytick.labelsize': 18, 'svg.fonttype': 'none',
                     'pdf.fonttype': 42, 'savefig.facecolor': 'white',
                     'axes.labelcolor': 'black', 'text.color': 'black'})
outputs, checks = [], []
ORIGINAL = WET / '汇报图片_20261001'
FONT_FOLDER = Path('/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts')
for name in ['msyh.ttc', 'msyhbd.ttc']:
    path = FONT_FOLDER / name
    assert path.exists(), 'Microsoft YaHei font is required.'
    font_manager.fontManager.addfont(str(path))
assert font_manager.findfont(font_manager.FontProperties(family='Microsoft YaHei'),
                             fallback_to_default=False) == str(FONT_FOLDER / 'msyh.ttc')
CONTAINMENT = []


def read_csv(name):
    with (DATA / name).open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


def axis_style(ax):
    ax.grid(False)
    for side in ['top', 'right']:
        ax.spines[side].set_visible(False)
    ax.tick_params(direction='out', length=6, width=1, pad=8)


def export(fig, stem, description):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    text_objects = list(fig.texts)
    for ax in fig.axes:
        text_objects += [ax.title, *ax.texts]
        if ax.axison:
            text_objects += [ax.xaxis.label, ax.yaxis.label,
                             *ax.get_xticklabels(), *ax.get_yticklabels()]
    for legend in fig.legends:
        text_objects.extend(legend.get_texts())
    for text in text_objects:
        if text.get_visible() and text.get_text():
            box = text.get_window_extent(renderer)
            assert min(box.x0, box.y0) >= -1 and box.x1 <= fig.bbox.width + 1 and box.y1 <= fig.bbox.height + 1, (stem, text.get_text())
    for ext in ['png', 'svg', 'pdf']:
        fig.savefig(HERE / ext.upper() / (stem + '.' + ext), dpi=300)
    fig.savefig(HERE / '预览' / (stem + '.png'), dpi=100)
    description.update(stem=stem, title=None, text_language='English', png_dpi=300,
                       figure_size_inches=list(fig.get_size_inches()))
    (DATA / (stem + '_说明.json')).write_text(json.dumps(description, ensure_ascii=False, indent=2))
    checks.append(dict(figure=stem, text_within_canvas=True))
    outputs.append((stem, description))
    plt.close(fig)
    print(stem, flush=True)


def card(ax, x, y, width, height, fill='white', edge=BORDER, radius=.14):
    patch = FancyBboxPatch((x, y), width, height,
                           boxstyle=f'round,pad=0,rounding_size={radius}',
                           facecolor=fill, edgecolor=edge, linewidth=1.2)
    ax.add_patch(patch)
    return patch


def label(ax, x, y, text, size=18, weight='normal', color=INK, ha='center', va='center'):
    return ax.text(x, y, text, fontsize=size, fontweight=weight, color=color, ha=ha, va=va,
                   linespacing=1.35)


def arrow(ax, start, end, color='#65798B'):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle='-|>', mutation_scale=20,
                                 linewidth=2, color=color, shrinkA=0, shrinkB=0))


def inside(fig, ax, text, box):
    CONTAINMENT.append((ax, text, box))
    return text


def contained_label(fig, ax, box, x, y, text, size=18, weight='normal'):
    return inside(fig, ax, label(ax, x, y, text, size, weight), box)


def check_containment(fig):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax, text, (x, y, w, h) in CONTAINMENT:
        p0, p1 = ax.transData.transform([(x, y), (x + w, y + h)])
        bounds = text.get_window_extent(renderer)
        assert bounds.x0 >= p0[0] and bounds.x1 <= p1[0] and bounds.y0 >= p0[1] and bounds.y1 <= p1[1], text.get_text()
    CONTAINMENT.clear()


def workflow():
    fig = plt.figure(figsize=(20, 4.3), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 20), ylim=(0, 4.3))
    ax.set_axis_off()

    xs = [.7, 4.5, 8.3, 12.1, 15.9]
    body_y, body_h, body_w = .4, 3.5, 3.4
    headings = ['PrimeTab\n候选排序', 'HeLa + PE2\n细胞编辑', 'DNA提取\n目标扩增', '测序读出\n检查与定量', '预测与实测\n排序比较']
    fills = ['#EDF5FD', '#F0F7F0', '#FFF9E9', '#FFF3EA', '#F5F1FA']
    boxes = []
    for i, (x, heading, fill) in enumerate(zip(xs, headings, fills)):
        box = (x, body_y, body_w, body_h)
        boxes.append(box)
        card(ax, *box, fill)
        contained_label(fig, ax, box, x + 1.7, 3.25, heading, 24, 'bold')
        if i < 4:
            # Every connector lies exactly on the cards' horizontal centerline.
            center_y = body_y + body_h / 2
            arrow(ax, (x + body_w + .04, center_y), (xs[i + 1] - .04, center_y))

    for i in range(4):
        x = xs[0] + .5 + .78 * i
        ax.add_patch(Circle((x, 1.71), .26, facecolor=['#84B8E2', '#A0C7E8', '#BDDAEF', '#D8E8F5'][i],
                            edgecolor='#7BA1C0', linewidth=1))
        contained_label(fig, ax, boxes[0], x, 1.71, str(i + 1), 18, 'bold')

    card(ax, 5.22, 1.13, 1.96, 1.38, 'white', '#739E7A', .1)
    for row in range(4):
        for col in range(6):
            ax.add_patch(Circle((5.42 + col * .315, 1.35 + row * .3), .091,
                                facecolor='#B7D8BC' if row * 6 + col < 20 else '#F1F3F4',
                                edgecolor='#86AB8D', linewidth=.7))

    ys = np.linspace(.96, 2.45, 120)
    offsets = .25 * np.sin((ys - .96) * 8)
    ax.plot(10 + offsets, ys, color='#6B8FAC', linewidth=2.4)
    ax.plot(10 - offsets, ys, color='#CC9A57', linewidth=2.4)
    for y in np.linspace(.99, 2.42, 10):
        d = .25 * np.sin((y - .96) * 8)
        ax.plot([10 - d, 10 + d], [y, y], color='#AFB8C0', linewidth=1.3)

    for i, offset in enumerate([0, .18, -.08, .1]):
        for j, color in enumerate([BLUE, GREEN, ORANGE, PURPLE, BLUE, GREEN]):
            ax.add_patch(Rectangle((12.85 + offset + j * .31, 1.24 + i * .29), .27, .16,
                                   facecolor=color, edgecolor='none'))

    # Two aligned rank lists: known candidate order and an empty measured order.
    # Equal-size rows convey ranks without introducing illustrative score values.
    comparison_panels = [(16.16, '预测排序'), (17.89, '实测排序')]
    for x, heading in comparison_panels:
        panel_box = (x, .75, 1.15, 1.80)
        card(ax, *panel_box, 'white', '#C7BCD4', .10)
        contained_label(fig, ax, panel_box, x + .575, 2.33, heading, 13, 'bold')
        ax.plot([x + .16, x + .99], [2.15, 2.15], color='#E4DFEA', linewidth=1)
    rank_colors = ['#A7C9E6', '#BDD8EE', '#D2E3F2', '#E5EFF8']
    for i, y in enumerate([1.96, 1.64, 1.32, 1.00]):
        predicted = (16.325, y - .125, .82, .25)
        card(ax, *predicted, rank_colors[i], '#9DB8CF', .08)
        contained_label(fig, ax, predicted, 16.735, y, str(i + 1), 12, 'bold')
        measured = (18.055, y - .125, .82, .25)
        placeholder = card(ax, *measured, '#F7F5FA', '#BEB2CD', .08)
        placeholder.set_linestyle((0, (2.2, 2.2)))
        contained_label(fig, ax, measured, 18.465, y, '?', 12)
    arrow(ax, (17.41, 1.65), (17.79, 1.65), '#8C789F')
    check_containment(fig)
    export(fig, 'W01_湿实验验证整体思路_PrimeTab预测至细胞编辑排序',
           dict(kind='native vector schematic', text_language='Chinese', font='Microsoft YaHei / 微软雅黑',
                regular_font=str(FONT_FOLDER / 'msyh.ttc'), bold_font=str(FONT_FOLDER / 'msyhbd.ttc'),
                main_cards='Only five core steps. Equal-size cards; aligned headings and vector illustrations.',
                arrows='Four horizontal connectors at the cards centerline.',
                ranking_comparison='Two aligned rank cards. Predicted candidate order 1-4; measured ranks are empty placeholders.',
                all_card_text_contained=True, figure_explanatory_paragraphs=False))
    # The shared export's English default is overridden for the Chinese schematic.
    meta = DATA / 'W01_湿实验验证整体思路_PrimeTab预测至细胞编辑排序_说明.json'
    info = json.loads(meta.read_text())
    info['text_language'] = 'Chinese'
    meta.write_text(json.dumps(info, ensure_ascii=False, indent=2))


def checkmark(ax, x, y, size=.22, width=3.7):
    ax.plot([x - size, x - .06, x + size], [y, y + .16, y - .18],
            color='#279B52', linewidth=width, solid_capstyle='round', solid_joinstyle='round')


def progress():
    rows = read_csv('W02_四个位点进展.csv')
    fig = plt.figure(figsize=(16, 9), dpi=120)
    # Five columns × four rows; each cell is exactly 1.44 inches square.
    ax = fig.add_axes([.14, .185, .45, 5.76 / 9], xlim=(-.5, 4.5), ylim=(3.5, -.5))
    ax.set_aspect('equal')
    headings = ['Cell\nsamples', 'DNA\nquantified', 'Target\nPCR', 'Sanger\nchecked', 'NGS\nediting rate']
    ax.set_xticks(range(5), headings)
    ax.set_yticks(range(4), LOCI)
    ax.xaxis.tick_top()
    ax.tick_params(axis='both', length=0, pad=15, labelsize=16)
    ax.tick_params(axis='y', labelsize=20)
    for spine in ax.spines.values():
        spine.set_visible(False)
    complete = 0
    for i, row in enumerate(rows):
        states = ['complete', 'complete', 'ongoing' if row['locus'] == 'DNMT1' else 'complete',
                  'next' if row['locus'] == 'DNMT1' else 'complete', 'next']
        for j, state in enumerate(states):
            fill = '#E0F0E1' if state == 'complete' else OPTIMIZE if state == 'ongoing' else NEXT
            ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, facecolor=fill, edgecolor='white', linewidth=3))
            if state == 'complete':
                checkmark(ax, j, i)
                complete += 1
            else:
                ax.text(j, i, 'In progress' if state == 'ongoing' else 'Next',
                        ha='center', va='center', fontsize=15, color=INK)
    assert complete == 14
    legend = fig.add_axes([.14, .08, .47, .05], xlim=(0, 7.52), ylim=(0, .45))
    legend.set_axis_off()
    for x, color, text, done in [(0, '#E0F0E1', 'Completed', True), (2.55, OPTIMIZE, 'In progress', False),
                                 (4.55, NEXT, 'Next step', False)]:
        legend.add_patch(Rectangle((x, .03), .36, .36, facecolor=color, edgecolor='none'))
        if done:
            # This inset axis has a standard upward y-axis.
            legend.plot([x + .07, x + .145, x + .285], [.22, .12, .30],
                        color='#279B52', linewidth=2, solid_capstyle='round', solid_joinstyle='round')
        label(legend, x + .48, .21, text, 17, ha='left')
    panel = fig.add_axes([.67, .16, .29, .73], xlim=(0, 4.64), ylim=(0, 6.57))
    panel.set_axis_off()
    for y, value, text in [(5.08, '2', 'Cell plates'), (3.52, '40', 'DNA samples'),
                           (1.96, '30', 'Sequenced samples'), (.40, '90', 'Sequencing records')]:
        card(panel, .1, y, 4.44, 1.30, '#F7FAFD')
        label(panel, .72, y + .68, value, 34, 'bold', '#315F83')
        label(panel, 2.67, y + .68, text, 17)
    fig.canvas.draw()
    origin, dx, dy = ax.transData.transform([(0, 0), (1, 0), (0, 1)])
    assert np.isclose(np.linalg.norm(dx - origin), np.linalg.norm(dy - origin))
    header_boxes = [text.get_window_extent(fig.canvas.get_renderer()) for text in ax.get_xticklabels()]
    assert all(not a.overlaps(b) for a, b in zip(header_boxes, header_boxes[1:]))
    export(fig, 'W02_湿实验当前进展_四个位点样品与流程覆盖',
           dict(kind='native vector status matrix', completed='Green vector checkmark on light-green background.',
                ongoing='In progress', next='Next', removed_column='PrimeTab ranking',
                stage_columns=5, locus_rows=4, square_cells=True, green_checkmarks=14,
                current_plates=2, DNA_samples=40, sequenced_samples=30, sequencing_records=90,
                measurement_cutoff='2026-09-28'))


def retain_sanger():
    stem = 'W06_Sanger真实峰图_三个同一样品初次与重测对比'
    for ext in ['PNG', 'SVG', 'PDF']:
        old = ORIGINAL / ext / (stem + '.' + ext.lower())
        new = HERE / ext / old.name
        shutil.copy2(old, new)
        assert old.read_bytes() == new.read_bytes()
    for relative in ['预览/' + stem + '.png', '作图数据/' + stem + '_说明.json']:
        shutil.copy2(ORIGINAL / relative, HERE / relative)
    checks.append(dict(figure=stem, retained_byte_for_byte=True))


def package():
    names = ['W01_湿实验验证整体思路_PrimeTab预测至细胞编辑排序',
             'W02_湿实验当前进展_四个位点样品与流程覆盖',
             'W06_Sanger真实峰图_三个同一样品初次与重测对比']
    for stem in names[:2]:
        svg = (HERE / 'SVG' / (stem + '.svg')).read_text()
        assert '<image' not in svg and '<text' in svg
    svg = (HERE / 'SVG' / (names[0] + '.svg')).read_text()
    assert 'Microsoft YaHei' in svg and '候选排序' in svg
    (DATA / '排版核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
    notes = '''湿实验汇报精选版：仅保留W01、W02、W06。

W01：仅保留一排五个核心流程及示意图，中文、微软雅黑。五个流程框等宽等高，箭头沿水平中心线连接。排序比较采用预测与实测两列对齐卡片，实测排序暂以问号占位。
W02：完成状态使用淡绿色背景和绿色对号；DNMT1目标PCR标记“In progress”；移除最后的PrimeTab ranking列。其余未完成环节保留Next。样品数量沿用原始核验结果。
W06：保留前一版的真实峰图，PNG、SVG、PDF均与原图字节一致。

所有图片没有整体标题和底部实验说明小字。PNG为300 dpi，SVG保留矢量图形与文字，PDF可用于排版。W01的SVG字体为Microsoft YaHei，即微软雅黑；PNG和PDF使用本机PowerPoint自带的微软雅黑常规与粗体文件渲染，PDF嵌入字体子集。

W01已移除位点信息、样品数量及解释段落。W02实际进展仍为2板、40份DNA、30份送测样品、90条测序记录。
W06直接来自三个已测位点的同一空载体对照样品第一板AB1。两次测序使用同批PCR产物。显示目标前后12个碱基的处理信号，不进行平滑。各窗口最大处理信号归一化为1；图用于查看测序读出，不换算编辑效率。

原始结果：湿实验/原始结果/实验批次记录/
实验计划：湿实验/方案与记录/实验计划/TFM_HeLa_PE2_课题方案_20260928.md
本版沿用上一版核验后的数据，来源与哈希见作图数据/来源与核验.json。
'''
    (HERE / '图片用途与数据来源.txt').write_text(notes)
    archive = HERE / '湿实验汇报图片_精选1-2-6_中文流程与进展修订.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for ext in ['PNG', 'SVG', 'PDF']:
            for stem in names:
                path = HERE / ext / (stem + '.' + ext.lower())
                z.write(path, str(path.relative_to(HERE)))
        for directory in ['脚本', '作图数据']:
            for path in sorted((HERE / directory).iterdir()):
                if path.is_file():
                    z.write(path, str(path.relative_to(HERE)))
        z.write(HERE / '图片用途与数据来源.txt', '图片用途与数据来源.txt')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        for ext in ['PNG', 'SVG', 'PDF']:
            assert sum(name.startswith(ext + '/') for name in z.namelist()) == 3
        assert not any('/W03_' in name or '/W04_' in name or '/W05_' in name for name in z.namelist())
    print(archive, flush=True)


if __name__ == '__main__':
    for name in ['W02_四个位点进展.csv', 'W06_Sanger峰图_原始处理信号窗口.json', '来源与核验.json']:
        shutil.copy2(ORIGINAL / '作图数据' / name, DATA / name)
    with plt.rc_context({'font.family': 'Microsoft YaHei'}):
        workflow()
        progress()
    retain_sanger()
    package()
