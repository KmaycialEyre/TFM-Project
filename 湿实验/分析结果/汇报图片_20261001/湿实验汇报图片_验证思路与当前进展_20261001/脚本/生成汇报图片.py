"""Create six presentation figures from verified measurements and the study plan."""
from pathlib import Path
import csv
import hashlib
import json
import os
import zipfile

os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/tfm-presentation-matplotlib')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch, Circle, Rectangle
from matplotlib.lines import Line2D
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


def workflow():
    fig = plt.figure(figsize=(20, 10.8), dpi=120)
    ax = fig.add_axes([0, 0, 1, 1], xlim=(0, 20), ylim=(0, 10.8))
    ax.set_axis_off()
    label(ax, .7, 10.3, 'Target loci', size=22, weight='bold', ha='left')
    edits = ['A → C', 'A → G', 'T → A', 'G → T']
    for i, (gene, edit) in enumerate(zip(LOCI, edits)):
        x = .7 + 4.8 * i
        card(ax, x, 8.55, 4.2, 1.2, '#F6F9FC')
        label(ax, x + 2.1, 9.34, gene, 23, 'bold')
        label(ax, x + 2.1, 8.86, edit, 21)

    xs = [.7, 4.5, 8.3, 12.1, 15.9]
    headings = ['PrimeTab\nranking', 'HeLa + PE2\nediting', 'DNA + PCR', 'Sequencing', 'Ranking\ncomparison']
    fills = ['#EDF5FD', '#F0F7F0', '#FFF9E9', '#FFF3EA', '#F5F1FA']
    for i, (x, heading, fill) in enumerate(zip(xs, headings, fills)):
        card(ax, x, 2.5, 3.4, 5.15, fill)
        label(ax, x + 1.7, 6.89, heading, 24, 'bold')
        if i < 4:
            arrow(ax, (x + 3.44, 4.99), (xs[i + 1] - .04, 4.99))
    # Ordered candidates are symbolic ranks, with no invented prediction values.
    for i in range(4):
        x = xs[0] + .5 + .78 * i
        ax.add_patch(Circle((x, 5.15), .26, facecolor=['#84B8E2', '#A0C7E8', '#BDDAEF', '#D8E8F5'][i],
                            edgecolor='#7BA1C0', linewidth=1))
        label(ax, x, 5.15, str(i + 1), 18, 'bold')
    label(ax, xs[0] + 1.7, 4.55, 'High → Low', 18)
    label(ax, xs[0] + 1.7, 3.51, '4 pegRNAs + control\nC: empty vector\nSame target / spacer\nVary PBS / RTT', 17)

    # Twenty occupied wells illustrate one 24-well plate in the plan.
    card(ax, 5.22, 4.61, 1.96, 1.38, 'white', '#739E7A', .1)
    for row in range(4):
        for col in range(6):
            index = row * 6 + col
            ax.add_patch(Circle((5.42 + col * .315, 4.83 + row * .3), .091,
                                facecolor='#B7D8BC' if index < 20 else '#F1F3F4',
                                edgecolor='#86AB8D', linewidth=.7))
    label(ax, 6.2, 3.55, 'Co-transfection\n72 h to DNA collection', 18)

    ys = np.linspace(4.45, 5.94, 120)
    helix1 = 10 + .25 * np.sin((ys - 4.45) * 8)
    helix2 = 10 - .25 * np.sin((ys - 4.45) * 8)
    ax.plot(helix1, ys, color='#6B8FAC', linewidth=2.4)
    ax.plot(helix2, ys, color='#CC9A57', linewidth=2.4)
    for y in np.linspace(4.48, 5.91, 10):
        d = .25 * np.sin((y - 4.45) * 8)
        ax.plot([10 - d, 10 + d], [y, y], color='#AFB8C0', linewidth=1.3)
    label(ax, 10, 3.55, 'gDNA extraction\nTarget amplification', 18)

    for i, offset in enumerate([0, .18, -.08, .1]):
        for j, color in enumerate([BLUE, GREEN, ORANGE, PURPLE, BLUE, GREEN]):
            ax.add_patch(Rectangle((12.85 + offset + j * .31, 4.72 + i * .29), .27, .16,
                                   facecolor=color, edgecolor='none'))
    label(ax, 13.8, 3.55, 'Sanger: verify sequence\nNGS: quantify editing', 17)

    # The measured order is deliberately left undetermined until NGS.
    for i in range(4):
        label(ax, 17, 5.83 - .38 * i, str(i + 1), 17)
        label(ax, 18.1, 5.83 - .38 * i, '?', 18, color='#7C718A')
    arrow(ax, (17.37, 5.24), (17.76, 5.24), '#8C789F')
    label(ax, 17.6, 3.55, 'High–low separation\nRanking agreement\nRepeatability', 17)

    label(ax, .78, 1.15, 'Planned\nstudy', 22, 'bold', ha='left')
    for x, value, text in [(4.5, '3', 'Independent biological replicates'),
                           (9.55, '60', 'Cell samples'), (14.6, '15', 'NGS libraries')]:
        card(ax, x, .45, 4.7, 1.5, '#F8FAFC')
        label(ax, x + 2.35, 1.39, value, 34, 'bold')
        label(ax, x + 2.35, .81, text, 16)
    export(fig, 'W01_湿实验验证整体思路_PrimeTab预测至细胞编辑排序',
           dict(kind='native vector schematic', source='实验计划/TFM_HeLa_PE2_课题方案_20260928.md',
                planned_replicates=3, planned_cell_samples=60, planned_libraries=15,
                candidate_order='Predicted high to low; measured order pending.'))


def progress():
    rows = read_csv('W02_四个位点进展.csv')
    fig = plt.figure(figsize=(16, 9), dpi=120)
    # 6 columns × 4 rows, each 1.2 inches square.
    ax = fig.add_axes([.14, .235, .45, 4.8 / 9], xlim=(-.5, 5.5), ylim=(3.5, -.5))
    ax.set_aspect('equal')
    headings = ['Cell\nsamples', 'DNA\nquantified', 'Target\nPCR', 'Sanger\nchecked', 'NGS\nediting\nrate', 'PrimeTab\nranking']
    ax.set_xticks(range(6), headings)
    ax.set_yticks(range(4), LOCI)
    ax.xaxis.tick_top()
    ax.tick_params(axis='both', length=0, pad=15, labelsize=16)
    ax.tick_params(axis='y', labelsize=20)
    for spine in ax.spines.values():
        spine.set_visible(False)
    for i, row in enumerate(rows):
        values = ['10', '10', 'Optimize' if row['locus'] == 'DNMT1' else '10',
                  'Next' if row['locus'] == 'DNMT1' else '10', 'Next', 'Next']
        for j, value in enumerate(values):
            fill = DONE if value == '10' else OPTIMIZE if value == 'Optimize' else NEXT
            ax.add_patch(Rectangle((j - .5, i - .5), 1, 1, facecolor=fill, edgecolor='white', linewidth=3))
            ax.text(j, i, value, ha='center', va='center', fontsize=23 if value == '10' else 14,
                    color=INK, fontweight='bold' if value == '10' else 'normal')
    fig.text(.145, .12, 'Completed', fontsize=17, color='#53765C')
    fig.text(.31, .12, 'Optimization', fontsize=17, color='#AB7749')
    fig.text(.49, .12, 'Next step', fontsize=17, color='#697480')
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
           dict(kind='native vector progress matrix', current_plates=2, DNA_samples=40,
                sequenced_samples=30, sequencing_records=90, measurement_cutoff='2026-09-28',
                cell_numbers='Samples covered at each locus and stage, not biological replicate counts.',
                DNA_complete_loci=LOCI, sequence_checked_loci=MEASURED,
                DNMT1='PCR optimization required; no Sanger result.', NGS='Next step', model_ranking='Next step',
                cells='Square; 1.2 inches per cell.'))


def dna():
    rows = read_csv('W03_DNA浓度_全部40份样品.csv')
    fig, ax = plt.subplots(figsize=(14, 7.8), dpi=120)
    fig.subplots_adjust(left=.13, right=.97, bottom=.18, top=.94)
    values = [[float(r['concentration_ng_uL']) for r in rows if r['locus'] == gene] for gene in LOCI]
    boxes = ax.boxplot(values, positions=range(4), widths=.56, patch_artist=True, showfliers=False,
                       boxprops={'facecolor': '#FFFDF6', 'edgecolor': 'black', 'linewidth': 1.5},
                       medianprops={'color': '#E29150', 'linewidth': 1.5},
                       whiskerprops={'color': 'black', 'linewidth': 1.4},
                       capprops={'color': 'black', 'linewidth': 1.4})
    for i, gene in enumerate(LOCI):
        for plate, color, marker, offset in [('1', '#699DC3', 'o', -.1), ('2', '#D59A74', '^', .1)]:
            group = [r for r in rows if r['locus'] == gene and r['plate'] == plate]
            jitter = np.linspace(-.075, .075, len(group))
            ax.scatter(i + offset + jitter, [float(r['concentration_ng_uL']) for r in group],
                       s=67, color=color, marker=marker, edgecolor='white', linewidth=.5, zorder=3)
    ax.set_xticks(range(4), LOCI)
    ax.set_ylim(0, 150)
    ax.set_yticks(range(0, 151, 25))
    ax.set_ylabel('DNA concentration (ng/μL)', labelpad=18)
    ax.set_xlabel('Target locus', labelpad=18)
    axis_style(ax)
    handles = [Line2D([], [], linestyle='none', marker=m, color=c, markersize=9, label=t)
               for m, c, t in [('o', '#699DC3', 'Plate 1'), ('^', '#D59A74', 'Plate 2')]]
    ax.legend(handles=handles, loc='upper right', frameon=False, fontsize=17)
    export(fig, 'W03_基因组DNA定量_四个位点全部40份样品',
           dict(kind='boxplots and all measured points', unit='ng/μL', n_per_locus=10,
                point='one original DNA concentration measurement', median='orange horizontal line',
                box='25th to 75th percentiles', whiskers='most distant values within 1.5 IQR',
                missing_points=0, exclusions=0, statistics='descriptive; no significance tests'))


def gels():
    rows = json.loads((DATA / 'W04_电泳原图与显示范围.json').read_text())
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.4), dpi=120)
    fig.subplots_adjust(left=.015, right=.985, bottom=.04, top=.83, wspace=.035)
    for ax, row in zip(axes, rows):
        path = ROOT / row['source']
        array = np.asarray(Image.open(path))
        assert array.dtype == np.uint16 and array.shape == (1944, 2592)
        x0, y0, x1, y1 = row['crop']
        ax.imshow(array[y0:y1, x0:x1], cmap='gray', vmin=0, vmax=65535, interpolation='nearest')
        ax.set_title(row['locus'] + '\n' + row['date'], fontsize=19, pad=12)
        ax.set_axis_off()
    export(fig, 'W04_目标PCR电泳_三个已完成序列检查位点的代表原图',
           dict(kind='original gel image panels', sources=rows, display='Full 16-bit range, linear.',
                crop='Only outside-gel margins removed; all lanes and ladder retained.',
                annotation='Loci and acquisition dates only. Lane identities and band sizes not inferred.'))


def quality():
    rows = read_csv('W05_Sanger质量_同一样品配对数据.csv')
    fig, axes = plt.subplots(1, 2, figsize=(20, 8), dpi=120)
    fig.subplots_adjust(left=.085, right=.98, bottom=.17, top=.87, wspace=.28)
    metrics = [('initial_quality_Q', 'repeat_quality_Q', 'Base-call quality (Phred Q)', 70),
               ('initial_mixed_positions_pct', 'repeat_mixed_positions_pct', 'Mixed-peak positions (%)', 100)]
    for ax, (first_key, repeat_key, ylabel, ymax) in zip(axes, metrics):
        for i, gene in enumerate(MEASURED):
            samples = sorted([r for r in rows if r['locus'] == gene], key=lambda r: r['sample'])
            first = [float(r[first_key]) for r in samples]
            repeat = [float(r[repeat_key]) for r in samples]
            left, right = 3 * i, 3 * i + 1
            for n, (a, b) in enumerate(zip(first, repeat)):
                jitter = (n - 4.5) * .031
                ax.plot([left + jitter, right + jitter], [a, b], color='#A5A5A5', alpha=.6, linewidth=.8, zorder=1)
            box = ax.boxplot([first, repeat], positions=[left, right], widths=.62,
                             patch_artist=True, showfliers=False,
                             boxprops={'edgecolor': 'black', 'linewidth': 1.4},
                             medianprops={'color': '#E18A42', 'linewidth': 1.6},
                             whiskerprops={'linewidth': 1.3}, capprops={'linewidth': 1.3})
            for patch, color in zip(box['boxes'], [BLUE, '#F4CEB2']):
                patch.set_facecolor(color)
                patch.set_alpha(.87)
            jitter = np.linspace(-.1395, .1395, len(samples))
            ax.scatter(left + jitter, first, s=25, color='#5786AA', edgecolor='white', linewidth=.25, zorder=4)
            ax.scatter(right + jitter, repeat, s=25, color='#BE805B', edgecolor='white', linewidth=.25, zorder=4)
        ax.set_xticks([.5, 3.5, 6.5], MEASURED)
        ax.set_xlim(-.7, 7.7)
        ax.set_ylim(0, ymax)
        ax.set_yticks(np.arange(0, ymax + 1, 10 if ymax == 70 else 20))
        ax.set_ylabel(ylabel, labelpad=18, fontsize=23)
        ax.set_xlabel('Target locus', labelpad=18)
        axis_style(ax)
    fig.legend(handles=[Rectangle((0, 0), 1, 1, facecolor=BLUE, edgecolor='black', label='Initial'),
                        Rectangle((0, 0), 1, 1, facecolor='#F4CEB2', edgecolor='black', label='Repeat')],
               loc='upper center', bbox_to_anchor=(.55, .98), frameon=False, ncol=2, fontsize=19)
    summary = {gene: {key: float(np.median([float(r[key]) for r in rows if r['locus'] == gene]))
                      for key in ['initial_quality_Q', 'repeat_quality_Q',
                                  'initial_mixed_positions_pct', 'repeat_mixed_positions_pct']} for gene in MEASURED}
    export(fig, 'W05_Sanger读出质量_同一样品初次与重测对比',
           dict(kind='paired technical readout comparison', n_per_locus=10, sequenced_samples=30,
                comparison='Initial Handle_F vs repeat new_F, same PCR products.',
                quality='Median Phred Q within shared reference positions of each paired read.',
                mixed_definition='Second-largest processed channel / largest channel >= 0.2.',
                matched_positions='Exclude first 35 and last 20 amplicon positions and target ±10 bp.',
                boxes='25th to 75th percentiles; orange median; whiskers within 1.5 IQR.',
                line='Same sample across sequencing rounds, not independent biological replicates.',
                summaries=summary, statistics='descriptive; no significance tests'))


def traces():
    rows = json.loads((DATA / 'W06_Sanger峰图_原始处理信号窗口.json').read_text())
    fig, axes = plt.subplots(3, 2, figsize=(20, 10), dpi=120)
    fig.subplots_adjust(left=.09, right=.985, bottom=.14, top=.90, wspace=.13, hspace=.48)
    for i, gene in enumerate(MEASURED):
        for j, stage in enumerate(['Initial', 'Repeat']):
            row = next(r for r in rows if r['locus'] == gene and r['stage'] == stage)
            ax = axes[i, j]
            xs = np.interp(row['scans'], row['peaks'], row['relative_positions'])
            scale = max(max(values) for values in row['traces'].values())
            assert scale > 0
            for base in 'ACGT':
                ax.plot(xs, np.array(row['traces'][base]) / scale,
                        color=BASE_COLORS[base], linewidth=1.1)
            ax.axvspan(-.3, .3, color='#E0EBF5', zorder=0)
            ax.axvline(0, color='#7B8791', linewidth=.8, linestyle='--')
            for x, base in zip(row['relative_positions'], row['basecalls']):
                ax.text(x, 1.10, base, ha='center', va='center', fontsize=11,
                        fontweight='bold' if x == 0 else 'normal', color=BASE_COLORS.get(base, '#555555'))
            ax.text(0, 1.26, 'Target', ha='center', va='center', fontsize=12, color='#5E6A76')
            ax.set_title(row['sample'], fontsize=17, pad=12)
            ax.set_xlim(-12.4, 12.4)
            ax.set_ylim(0, 1.37)
            ax.set_xticks([-12, -8, -4, 0, 4, 8, 12])
            ax.set_yticks([0, .5, 1])
            ax.tick_params(labelsize=13)
            if j == 0:
                ax.set_ylabel('Normalized\nfluorescence', fontsize=17, labelpad=12)
            axis_style(ax)
    fig.text(.30, .965, 'Initial', ha='center', va='center', fontsize=24)
    fig.text(.77, .965, 'Repeat', ha='center', va='center', fontsize=24)
    fig.text(.54, .077, 'Position relative to target (bp)', ha='center', va='center', fontsize=20)
    fig.legend(handles=[Line2D([], [], color=BASE_COLORS[b], linewidth=2, label=b) for b in 'ACGT'],
               loc='lower center', bbox_to_anchor=(.54, .006), ncol=4, frameon=False, fontsize=17)
    export(fig, 'W06_Sanger真实峰图_三个同一样品初次与重测对比',
           dict(kind='processed AB1 chromatogram windows', samples=[g + '-C-1' for g in MEASURED],
                trace_points='All processed scans within each 25-basecall window; no smoothing.',
                x='Interpolated basecall position relative to the mapped target, in bp.',
                y='Largest processed signal in each displayed window normalized to 1.',
                target_shading='Mapped intended editing position, regardless of called base.',
                interpretation='Sequence-readout examples. Control traces do not measure editing activity.'))


def package():
    source = json.loads((DATA / '来源与核验.json').read_text())
    notes = '''湿实验汇报图片（2026-10-01制作；实验数据截至2026-09-28）

建议汇报顺序
W01：整体验证思路。四个位点，每个位点四条由高到低的预测候选加空载体对照；HeLa + PE2，DNA/PCR，Sanger检查，NGS编辑率定量，预测与实测排序比较。
W02：目前进展。两板共40份DNA，三个已测位点共30份样品，初次60条加重测30条，共90条原始测序记录。
W04：实际PCR电泳。展示FANCF、HEK3、EMX1的原图，保留全部泳道与分子量标准；不标注未经记录核实的泳道身份或实测片段大小。
W05：测序读出质量。从全部30对同一样品的正向读段显示质量与混峰位置比例，包含每个位点10对原始数据。
W06：真实峰图。固定使用三个已测位点同一空载体对照样品的第一板数据，展示同产物初次与重测，示例选择不以编辑信号强弱为依据。
W03：DNA定量，可作为补充。全部40份DNA均保留，包括两份带原始备注的记录；每个点对应一次原始浓度测定。

计划与当前样品
W01的3次独立生物学重复、60份细胞样品和15个NGS文库来自完整实验计划。
W02是已有两板样品的实际进展；两板的独立培养记录尚未在本材料中核实，因此不将其直接标为2次独立生物学重复。
DNA与测序数量已从原始定量表和原始AB1文件核对。90条记录对应同一批30份送测样品。
DNMT1已有DNA与首轮PCR记录，目标PCR仍需优化。三个已测位点已完成目标区域身份检查。
NGS编辑率定量和PrimeTab排序比较标记为下一步。

作图方法
各图英文标签，无整体标题、无底部实验说明小字，中文描述性文件名；PNG为300 dpi，SVG保留文字与矢量线条，PDF便于排版。
W01与W02是完全矢量图。W04的SVG内嵌实际凝胶图像。
W03与W05：箱体为第25至75百分位，橙色线为中位数，须线到1.5倍四分位距内的最远观测值；全部原始点都画出。没有额外显著性标记。
W03单位ng/μL，数值范围29至131；40条记录与原始gDNA定量.xlsx及之前核验记录一致。
W05每个点是一个技术读段的指标，连线连接同一样品的两次读出。质量取共同参考位置的Phred Q中位数。混峰定义为第二强通道/最强通道≥0.2，取共同参考位置中的比例；剔除扩增子前35 bp、末20 bp和目标前后10 bp。
W06只画原始AB1的DATA9至DATA12处理信号。横轴按峰位置换算为相对目标的碱基位置。每个25 bp窗口以自身最大通道信号归一化为1，用于查看峰形；不比较绝对信号强弱，也不从峰高换算编辑效率。没有平滑或拆峰。
W04原始16位灰度按完整0至65535范围线性显示，三个图统一裁去胶外黑色空白，保留胶体、全部泳道与ladder。没有局部增强、非线性调色或泳道拼接。

汇报表述
目前完成的是细胞处理、样品制备、目标扩增/序列检查及读出优化。已有Sanger结果支持目标位置与细胞背景序列核对；精确编辑率和候选排序的验证将通过NGS完成。

主要数据路径（相对于repo）
湿实验/原始结果/实验批次记录/TFM AGE/gDNA定量.xlsx
湿实验/原始结果/实验批次记录/TFM AGE/（电泳原图）
湿实验/原始结果/实验批次记录/王赫逸_2180510844_测序结果/（60个首次AB1）
湿实验/原始结果/实验批次记录/王赫逸_2180512413_测序结果/（30个重测AB1）
湿实验/PCR与测序/交付文件/Sanger重测分析_20260928/逐样品指标.tsv
湿实验/方案与记录/实验计划/TFM_HeLa_PE2_课题方案_20260928.md
湿实验/方案与记录/实验计划/TFM_湿实验方案与完成进度_20260929.md

详细图例与数据处理信息在作图数据中的各图说明JSON。原始文件哈希与核对结果在来源与核验.json。原始资料均保留原位。
'''
    (HERE / '图片用途与数据来源.txt').write_text(notes)
    for stem, _ in outputs:
        text = (HERE / 'SVG' / (stem + '.svg')).read_text()
        assert '<text' in text
        if stem.startswith(('W01', 'W02')):
            assert '<image' not in text
    (DATA / '排版核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
    archive = HERE / '湿实验汇报图片_验证思路与当前进展_20261001.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for directory in ['PNG', 'SVG', 'PDF', '作图数据', '脚本']:
            for path in sorted((HERE / directory).iterdir()):
                if path.is_file():
                    z.write(path, str(path.relative_to(HERE)))
        z.write(HERE / '图片用途与数据来源.txt', '图片用途与数据来源.txt')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert len(z.namelist()) == len(set(z.namelist()))
        for format in ['PNG', 'SVG', 'PDF']:
            assert sum(name.startswith(format + '/') for name in z.namelist()) == 6
    # Every raw source is checked again after plotting; no source is modified.
    for path, expected in source['sources'].items():
        assert hashlib.sha256((ROOT / path).read_bytes()).hexdigest() == expected
    print(archive, flush=True)


if __name__ == '__main__':
    workflow()
    progress()
    dna()
    gels()
    quality()
    traces()
    package()
