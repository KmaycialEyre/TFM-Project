"""Rebuild the five supplied figures with larger typography and exact source data.

Usage: python 干实验/图表与写作/project-presentation-figures/scripts/放大五张汇报图_20261012.py
Requires matplotlib, numpy and Pillow. Outputs a new dated revision, preserving previous files.
"""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import os
import shutil
import statistics
import zipfile

os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/tfm-presentation-matplotlib-20261012')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib import font_manager
from matplotlib.patches import Patch, Rectangle
from matplotlib.ticker import FuncFormatter
import numpy as np

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
REPO = REPOSITORY_ROOT
OUT = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/20261012_五张图字号放大_色标方向修订')
DATA = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results')
for directory in ['PNG', 'SVG', 'PDF', '预览', '作图数据', '脚本']:
    (OUT / directory).mkdir(parents=True, exist_ok=True)
FONT_DIR = Path('/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts')
for name in ['times.ttf', 'timesbd.ttf', 'timesi.ttf', 'arial.ttf', 'arialbd.ttf', 'ariali.ttf']:
    if (FONT_DIR / name).exists():
        font_manager.fontManager.addfont(str(FONT_DIR / name))
plt.rcParams.update({'font.family': 'Arial', 'font.size': 24,
                     'text.color': 'black', 'axes.labelcolor': 'black',
                     'xtick.color': 'black', 'ytick.color': 'black',
                     'svg.fonttype': 'none', 'pdf.fonttype': 42,
                     'savefig.facecolor': 'white', 'hatch.linewidth': .7})
FEATURES = [
    ('design_geometry', 'Edit\ngeometry'),
    ('spacer_and_local_sequence', 'Spacer / local\nsequence'),
    ('extension_composition', 'Extension\ncomposition'),
    ('thermodynamics', 'Thermal\nstability'),
    ('termination_risk', 'Termination\nrisk'),
    ('rna_structure', 'RNA\nstructure'),
]
COLORS = ['#C5DFF7', '#85C684', '#BEADCB', '#FBC48F', '#FFF59A', '#E8B3BF']
PROCESSES = [('pe_on', 'Binding'), ('syn', 'Synthesis'),
             ('rep_u', 'Unedited strand\nrepair'), ('rep_e', 'Edited strand\nrepair'),
             ('muts_off', 'Mutation'), ('mmr', 'Mismatch\nrepair')]
STATS = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/统计标注版_文献样式/全部统计检验结果.csv')


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as f:
        return list(csv.DictReader(f))


tests = [r for r in read(STATS) if r['figure'] == 'G8']
assert len(tests) == 21
test_lookup = {r['comparison']: r for r in tests}
sources = [DATA / name for name in ['G2_cell_metrics.csv', 'G7_feature_effects.csv',
           'G7_feature_interactions.csv', 'G8_efficiency_alignment.csv', 'G8_process_alignment.csv']]
RAW = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment/per_run_metrics.csv')
sources += [RAW, STATS]
initial_hashes = {p: hashlib.sha256(p.read_bytes()).hexdigest() for p in sources}
checks = []
stems = []


def style(ax):
    ax.grid(False)
    ax.tick_params(direction='out', width=1.1, length=6, pad=10)
    for side in ['top', 'right']:
        ax.spines[side].set_visible(False)
    for side in ['left', 'bottom']:
        ax.spines[side].set_linewidth(1.1)
        ax.spines[side].set_color('black')


def p_label(value):
    mantissa, exponent = f'{value:.2e}'.split('e')
    return rf'$P$ = {mantissa} × $10^{{{int(exponent)}}}$'


def write_csv(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def verify(fig, ident, heat=None, cax=None, legend=None):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    all_text = list(fig.texts)
    for ax in fig.axes:
        all_text += [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(),
                     *ax.get_yticklabels(), *ax.texts]
        for labels in [ax.get_xticklabels(), ax.get_yticklabels()]:
            labels = [t for t in labels if t.get_visible() and t.get_text()]
            for a, b in zip(labels, labels[1:]):
                if not a.get_window_extent(renderer).overlaps(b.get_window_extent(renderer)):
                    continue
                # A rotated multi-line label's bounding rectangle includes empty
                # corners. Test the glyph pixels when those rectangles intersect.
                masks = []
                for t in [a, b]:
                    glyph_renderer = RendererAgg(int(fig.bbox.width), int(fig.bbox.height), fig.dpi)
                    glyph_renderer.clear()
                    t.draw(glyph_renderer)
                    masks.append(np.array(glyph_renderer.buffer_rgba())[:, :, 3] > 10)
                assert not np.logical_and(*masks).any(), (ident, 'adjacent tick glyphs overlap')
    if legend:
        all_text += legend.get_texts()
    for t in all_text:
        if not t.get_visible() or not t.get_text():
            continue
        b = t.get_window_extent(renderer)
        assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, (ident, t.get_text(), tuple(b.bounds))
    check = {'figure': ident, 'text_within_canvas': True, 'tick_labels_do_not_overlap': True}
    if heat is not None:
        o, dx, dy = heat.transData.transform([(0, 0), (1, 0), (0, 1)])
        assert abs(np.linalg.norm(dx-o)-np.linalg.norm(dy-o)) < 1e-6
        assert np.allclose([heat.bbox.y0, heat.bbox.y1], [cax.bbox.y0, cax.bbox.y1])
        assert cax.yaxis.label.get_rotation() == 270
        color_label = cax.yaxis.label.get_window_extent(renderer)
        assert not any(color_label.overlaps(t.get_window_extent(renderer)) for t in cax.get_yticklabels())
        # All numeric labels and significance marks stay within their own square.
        for t in heat.texts:
            j, i = map(round, t.get_position())
            bounds = t.get_window_extent(renderer)
            coords = heat.transData.transform([(j-.5, i-.5), (j+.5, i+.5)])
            assert bounds.x0 >= min(coords[:, 0]) and bounds.x1 <= max(coords[:, 0])
            assert bounds.y0 >= min(coords[:, 1]) and bounds.y1 <= max(coords[:, 1])
        for i, a in enumerate(heat.texts):
            for b in heat.texts[i+1:]:
                assert not a.get_window_extent(renderer).overlaps(b.get_window_extent(renderer))
        check.update(square_cells=True, colorbar_aligned=True, numbers_and_stars_do_not_overlap=True,
                     colorbar_label_rotation=270, colorbar_label_does_not_overlap_ticks=True)
    checks.append(check)


def export(fig, stem, ident, rows, metadata, **verify_options):
    verify(fig, ident, **verify_options)
    for ext in ['png', 'svg', 'pdf']:
        fig.savefig(OUT / ext.upper() / (stem + '.' + ext), dpi=300)
    fig.savefig(OUT / '预览' / (stem + '.png'), dpi=100)
    write_csv(OUT / '作图数据' / (stem + '.csv'), rows)
    metadata.update(revision='2026-10-12', title=None, image_explanatory_footer=None,
                    figure_size_inches=list(fig.get_size_inches()), dpi=300,
                    data_and_statistics='Original numeric results retained; no new statistical tests.')
    (OUT / '作图数据' / (stem + '_说明.json')).write_text(json.dumps(metadata, ensure_ascii=False, indent=2))
    stems.append(stem)
    plt.close(fig)
    print(stem, flush=True)


def e03():
    models = [('tabpfn3_policy_per_query_ctx1000', 'PrimeTab'), ('xgboost', 'XGBoost'),
              ('deepprime', 'DeepPrime'), ('pridict2_74bp', 'PRIDICT2'), ('mlp', 'MLP'), ('oped', 'OPED')]
    cells = [('A549', 'A549'), ('HCT116', 'HCT116'), ('HeLa', 'HeLa'), ('HepG2', 'HepG2'),
             ('K562', 'K562'), ('K562-MLH1dn', 'K562-MLH1dn'), ('MDA-MB-231', 'MDA-MB-231'),
             ('NIH3T3', 'NIH3T3'), ('mouse_hepatocyte_in_vivo', 'Mouse hepatocyte')]
    summaries = {(r['cell'], r['model']): r for r in read(DATA / 'G2_cell_metrics.csv')}
    raw = read(RAW)
    # A warm orange provides complementary emphasis against the reference blues.
    colors = ['#E99542', '#BFBFBF', '#AEBCF2', '#DEDEDE', '#DAE4FB', '#AAADBF']
    rows = []
    with plt.rc_context({'font.family': 'Times New Roman'}):
        fig = plt.figure(figsize=(24, 10.65), dpi=120)
        ax = fig.add_axes([.075, .115, .91, .77])
        width = .13
        for m, ((model, name), color) in enumerate(zip(models, colors)):
            vals, errors = [], []
            for cell, _ in cells:
                v = [float(r['spearman']) for r in raw if r['cell'] == cell and r['model'] == model]
                assert len(v) == 5
                mean, sd = statistics.mean(v), statistics.stdev(v)
                source = summaries[cell, model]
                assert abs(mean-float(source['spearman'])) < 1e-10
                assert abs(sd-float(source['spearman_std'])) < 1e-10
                vals.append(mean)
                errors.append(sd)
                rows.append({'cell': cell, 'model': name, 'spearman': mean, 'sd': sd, 'seeds': 5})
            ax.bar(np.arange(9) + (m-2.5)*width, vals, width=width, color=color,
                   edgecolor='white', linewidth=.5, hatch='////' if m == 0 else None,
                   yerr=errors, capsize=2.2, error_kw={'ecolor': '#7D8190', 'elinewidth': .9, 'capthick': .9})
        ax.set_xlim(-.45, 8.45)
        ax.set_ylim(0, 1)
        ax.set_yticks(np.arange(0, 1.01, .2))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: f'{x:.1f}'))
        ax.set_xticks(np.arange(9), [label for _, label in cells])
        ax.set_ylabel('Spearman correlation', fontsize=32, fontweight='bold', labelpad=22)
        ax.tick_params(axis='x', labelsize=24, length=0, pad=12)
        ax.tick_params(axis='y', labelsize=27, length=0, pad=10)
        for t in ax.get_xticklabels():
            t.set_fontweight('bold')
        ax.set_axisbelow(True)
        ax.yaxis.grid(True, color='#EEEEEE', linewidth=.65)
        for spine in ax.spines.values():
            spine.set_color('#D9D9D9')
            spine.set_linewidth(.8)
        handles = [Patch(facecolor=c, edgecolor='white', linewidth=.5,
                         hatch='////' if i == 0 else None, label=name)
                   for i, ((_, name), c) in enumerate(zip(models, colors))]
        legend = ax.legend(handles=handles, ncol=6, loc='lower left',
                           bbox_to_anchor=(0, 1.02, 1, .095), mode='expand',
                           fontsize=28, borderaxespad=0, frameon=True, fancybox=False,
                           handlelength=1.5, handleheight=.85, handletextpad=.45, borderpad=.4)
        legend.get_frame().set_edgecolor('#D9D9D9')
        legend.get_frame().set_linewidth(.8)
        for t in legend.get_texts():
            t.set_fontweight('bold')
        assert len(ax.patches) == 54 and not ax.texts
        export(fig, '01_E03_九种细胞系模型比较_大字号与PrimeTab橙色突出', 'E03', rows,
               {'font': 'Times New Roman', 'bar_top_numbers': False,
                'prime_tab_color': colors[0], 'colors': dict(zip([x[1] for x in models], colors)),
                'model_order': [x[1] for x in models], 'cell_order': [x[0] for x in cells],
                'mean': 'Mean Spearman across seeds 42–46',
                'error_bar': 'Sample standard deviation, ddof=1; five runs per cell and model',
                'verified': '54 means and standard deviations recomputed from 270 original run records.',
                'font_sizes_pt': {'axis_label': 32, 'x_ticks': 24, 'y_ticks': 27, 'legend': 28}},
               legend=legend)


def e05_bar():
    effects = {r['group']: r for r in read(DATA / 'G7_feature_effects.csv')}
    vals = [float(effects[g]['effect_percentage_points']) for g, _ in FEATURES]
    assert all(abs(v-100*float(effects[g]['mean_absolute_effect'])) < 1e-12 for (g, _), v in zip(FEATURES, vals))
    fig = plt.figure(figsize=(11.3, 9.2), dpi=120)
    ax = fig.add_axes([.15, .23, .82, .73])
    ax.bar(range(6), vals, width=.65, color=COLORS, edgecolor='black', linewidth=1.3)
    ax.set_xticks(range(6), [label for _, label in FEATURES])
    plt.setp(ax.get_xticklabels(), rotation=30, ha='right', rotation_mode='anchor')
    ax.set_ylim(0, 12)
    ax.set_yticks(range(0, 13, 2))
    ax.set_ylabel('Mean absolute prediction change (%)', labelpad=20, fontsize=30)
    style(ax)
    ax.tick_params(axis='x', labelsize=24)
    ax.tick_params(axis='y', labelsize=25)
    rows = [{'feature_group': g, 'mean_absolute_prediction_change_percent_scale': v} for (g, _), v in zip(FEATURES, vals)]
    export(fig, '02_E05_特征扰动预测变化幅度_大字号柱形图', 'E05_bar', rows,
           {'font': 'Arial', 'font_sizes_pt': {'axis_label': 30, 'x_ticks': 24, 'y_ticks': 25},
            'unit': 'Editing efficiency percentage scale; absolute differences are numerically percentage points.'})


def heat_style(ax, xs, ys, tick_size=25):
    ax.set_xticks(range(len(xs)), xs)
    ax.set_yticks(range(len(ys)), ys)
    ax.tick_params(axis='both', length=0, pad=13, labelsize=tick_size)
    plt.setp(ax.get_xticklabels(), rotation=45, ha='right', va='top', rotation_mode='anchor', multialignment='center')
    plt.setp(ax.get_yticklabels(), ha='right', va='center')
    for spine in ax.spines.values():
        spine.set_visible(False)


def e05_heat():
    pairs = read(DATA / 'G7_feature_interactions.csv')
    index = {g: i for i, (g, _) in enumerate(FEATURES)}
    matrix = np.full((6, 6), np.nan)
    rows = []
    for r in pairs:
        i, j = sorted([index[r['group_a']], index[r['group_b']]])
        value = float(r['interaction_percentage_points'])
        assert abs(value-100*float(r['mean_absolute_synergy'])) < 1e-12
        matrix[i, j] = value
        rows.append({'feature_a': FEATURES[i][0], 'feature_b': FEATURES[j][0], 'interaction_percent_scale': value})
    assert np.isfinite(matrix).sum() == 15
    fig = plt.figure(figsize=(12, 10.0), dpi=120)
    heat = fig.add_axes([.285, .23, .56, .672])
    cax = fig.add_axes([.868, .23, .027, .672])
    cmap = plt.get_cmap('coolwarm').copy()
    cmap.set_bad('white')
    im = heat.imshow(np.ma.masked_invalid(matrix), cmap=cmap, vmin=0, vmax=4.5, aspect='equal', interpolation='nearest')
    heat_style(heat, [label for _, label in FEATURES], [label for _, label in FEATURES], 25)
    for i in range(6):
        for j in range(i+1, 6):
            heat.text(j, i, f'{matrix[i,j]:.2f}', ha='center', va='center', fontsize=23)
            heat.add_patch(Rectangle((j-.5, i-.5), 1, 1, fill=False, edgecolor='#333333', linewidth=.65))
    cb = fig.colorbar(im, cax=cax, ticks=[0, 1, 2, 3, 4])
    cb.set_label('Mean absolute interaction effect (%)', fontsize=27, labelpad=36, rotation=270, va='top')
    cax.tick_params(labelsize=24, width=1)
    export(fig, '03_E05_特征组合交互幅度_大字号正方形热图', 'E05_heat', rows,
           {'font': 'Arial', 'font_sizes_pt': {'tick_labels': 25, 'numbers': 23, 'colorbar_label': 27, 'colorbar_ticks': 24},
            'colormap': 'coolwarm', 'color_range': [0, 4.5], 'square_cells': True,
            'masked': 'Diagonal and lower triangle are blank, not zero.',
            'unit': 'Editing efficiency percentage scale; absolute interactions are numerically percentage points.'},
           heat=heat, cax=cax)


def e06_bar():
    efficiency = {r['group']: r for r in read(DATA / 'G8_efficiency_alignment.csv')}
    groups = FEATURES[:3]
    vals = [float(efficiency[g]['spearman']) for g, _ in groups]
    errors = np.array([[v-float(efficiency[g]['spearman_ci_low']) for (g, _), v in zip(groups, vals)],
                       [float(efficiency[g]['spearman_ci_high'])-v for (g, _), v in zip(groups, vals)]])
    assert (errors >= 0).all() and sum(int(efficiency[g]['n']) for g, _ in groups) == 3027
    fig = plt.figure(figsize=(9.8, 9.65), dpi=120)
    ax = fig.add_axes([.16, .225, .81, .71])
    ax.bar(range(3), vals, width=.55, color=COLORS[:3], edgecolor='black', linewidth=1.3,
           yerr=errors, capsize=6, error_kw={'elinewidth': 1.3, 'capthick': 1.3})
    ax.set_xticks(range(3), [label for _, label in groups])
    ax.set_xlim(-.60, 2.60)
    ax.set_ylim(0, .6)
    ax.set_yticks(np.arange(0, .61, .1))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda x, _: '0' if x == 0 else f'{x:.1f}'))
    ax.set_ylabel('Spearman correlation coefficient (ρ)', fontsize=29, labelpad=22)
    ax.set_xlabel('Feature group', fontsize=30, labelpad=23)
    style(ax)
    ax.tick_params(axis='x', labelsize=24)
    ax.tick_params(axis='y', labelsize=25)
    rows = []
    for i, (g, _) in enumerate(groups):
        p = float(test_lookup[g+'/efficiency']['p_holm'])
        ax.text(i, float(efficiency[g]['spearman_ci_high'])+.020, p_label(p), ha='center', va='bottom', fontsize=23)
        rows.append({'feature_group': g, 'spearman': vals[i], 'ci_low': efficiency[g]['spearman_ci_low'],
                     'ci_high': efficiency[g]['spearman_ci_high'], 'n': efficiency[g]['n'], 'p_holm': p})
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for text in ax.texts:
        bounds = text.get_window_extent(renderer)
        assert bounds.x0 >= ax.bbox.x0 and bounds.x1 <= ax.bbox.x1
    export(fig, '04_E06_PrimeTab与OptiPrime响应相关性_大字号柱形图', 'E06_bar', rows,
           {'font': 'Arial', 'font_sizes_pt': {'axis_labels': 29, 'x_ticks': 24, 'y_ticks': 25, 'P_values': 23},
            'error_bars': 'Original 95% query-locus-group bootstrap intervals',
            'P_values': 'Original two-sided pair-level Spearman t approximation, Holm correction across 21 comparisons.'})


def e06_heat():
    rates = {(r['group'], r['rate']): r for r in read(DATA / 'G8_process_alignment.csv')}
    groups = FEATURES[:3]
    matrix = np.array([[float(rates[g, rate]['spearman']) for rate, _ in PROCESSES] for g, _ in groups])
    fig = plt.figure(figsize=(14, 8.45), dpi=120)
    height = .62 * 14 / 2 / 8.45
    heat = fig.add_axes([.22, .39, .62, height])
    cax = fig.add_axes([.86, .39, .020, height])
    im = heat.imshow(matrix, cmap='coolwarm', vmin=-.5, vmax=.5, aspect='equal', interpolation='nearest')
    heat_style(heat, [label for _, label in PROCESSES], [label for _, label in groups], 25)
    heat.set_xlabel('OptiPrime process signal', fontsize=31, labelpad=24)
    rows = []
    marked = 0
    for i, (g, _) in enumerate(groups):
        for j, (rate, _) in enumerate(PROCESSES):
            test = test_lookup[g+'/'+rate]
            star = test['stars']
            heat.text(j, i-.13 if star else i, f'{matrix[i,j]:.3f}', ha='center', va='center', fontsize=23)
            if star:
                heat.text(j, i+.18, star, fontsize=26, color='black', fontweight='bold', ha='center', va='center')
                marked += 1
            heat.add_patch(Rectangle((j-.5, i-.5), 1, 1, fill=False, edgecolor='#333333', linewidth=.65))
            rows.append({'feature_group': g, 'process': rate, 'process_label': PROCESSES[j][1].replace('\n',' '),
                         'spearman': matrix[i,j], 'p_holm': test['p_holm'], 'stars': star})
    assert marked == 9
    assert all('_' not in t.get_text() for t in heat.get_xticklabels())
    cb = fig.colorbar(im, cax=cax, ticks=[-.5, -.25, 0, .25, .5])
    cb.set_label('Spearman ρ', fontsize=29, labelpad=38, rotation=270, va='top')
    cax.tick_params(labelsize=25, width=1)
    export(fig, '05_E06_特征响应与过程信号对应_大字号正方形热图', 'E06_heat', rows,
           {'font': 'Arial', 'font_sizes_pt': {'tick_labels': 25, 'numbers': 23, 'stars': 26, 'colorbar_label': 29, 'axis_label': 31},
            'colormap': 'coolwarm', 'color_range': [-.5, .5], 'square_cells': True, 'significant_cells': 9,
            'parameter_codes_on_axis': False, 'star_thresholds': {'*': .05, '**': .01, '***': .001}},
           heat=heat, cax=cax)


def package():
    for p in sources:
        assert hashlib.sha256(p.read_bytes()).hexdigest() == initial_hashes[p]
    provenance = [{'path': str(p.relative_to(REPO)), 'sha256': initial_hashes[p]} for p in sources]
    (OUT / '作图数据/来源与排版核验.json').write_text(json.dumps({'sources': provenance, 'checks': checks,
        'original_source_files_unchanged': True}, ensure_ascii=False, indent=2))
    write_csv(OUT / '作图数据/E06_沿用的21项统计检验.csv', tests)
    for p in sources[:5]:
        shutil.copy2(p, OUT / '作图数据' / p.name)
    selected_raw = [r for r in read(RAW) if r['cell'] in {row['cell'] for row in read(DATA/'G2_cell_metrics.csv')}
                    and r['model'] in {row['model'] for row in read(DATA/'G2_cell_metrics.csv')}]
    assert len(selected_raw) == 270
    write_csv(OUT / '作图数据/E03_270条原始运行记录.csv', selected_raw)
    shutil.copy2(Path(__file__), OUT / '脚本' / Path(__file__).name)
    notes = '''本包包含附件对应的五张图，分别提供300 dpi PNG、文字可编辑SVG及矢量PDF。

01：保持九组柱形图及顶部图例，组别和模型顺序与附件一致。PrimeTab使用橙色及白色斜线突出，删除柱顶数值；字号统一放大。误差线为五次运行的样本标准差。
02、03：分别为E05单组特征扰动和组合交互，原始6个幅度和15个交互数值不变。保留附件的配色、刻度和无总标题的样式。
04、05：分别为E06跨模型响应相关性及过程热图。保留3个相关系数、原95%区间、原P值、18个热图数值及9个显著性标记。
热图格子保持正方形，色标文字保留顺时针竖排、自上向下的阅读方向。图片中不添加实验解释小字。

统计方法：E06沿用原有双侧Spearman相关性t近似检验，并对3个效率响应和18个过程响应共21项作Holm校正。星号阈值为校正后P<0.05、0.01、0.001，对应*、**、***。星号检验相关性是否异于零。95%区间沿用原按query靶位点分组的bootstrap区间；P值为配对记录层面的结果。本次仅修改表现形式，没有重新选择比较或计算新检验。
单位：Spearman为无量纲系数。E05的(%)表示编辑效率百分比刻度，原始0–1幅度乘100，绝对变化的数值为百分点。
复现：在原仓库运行脚本，依赖matplotlib、numpy及Pillow。脚本使用本机PowerPoint字体；SVG可编辑，PDF嵌入字体子集。
数据路径与文件哈希见“作图数据/来源与排版核验.json”。旧版本文件保留。
'''
    (OUT / '图片说明与统计方法.txt').write_text(notes)
    archive = OUT / '汇报图片_五张大字号_色标方向修订_20261012.zip'
    with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
        for directory in ['PNG', 'SVG', 'PDF', '作图数据', '脚本']:
            for p in sorted((OUT / directory).iterdir()):
                if p.is_file():
                    z.write(p, str(p.relative_to(OUT)))
        z.write(OUT / '图片说明与统计方法.txt', '图片说明与统计方法.txt')
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        for ext in ['PNG', 'SVG', 'PDF']:
            assert sum(n.startswith(ext+'/') for n in z.namelist()) == 5
    print(archive, flush=True)


if __name__ == '__main__':
    previous = HERE / 'figures/20261012_五张图字号放大'
    preserved = ['01_', '02_', '04_']
    preserved_files = {}
    for directory in ['PNG', 'SVG', 'PDF', '预览', '作图数据']:
        for path in (previous / directory).iterdir():
            if path.is_file() and any(path.name.startswith(prefix) for prefix in preserved):
                target = OUT / directory / path.name
                shutil.copy2(path, target)
                preserved_files[target] = hashlib.sha256(path.read_bytes()).hexdigest()
    checks.extend(c for c in json.loads((previous / '作图数据/来源与排版核验.json').read_text())['checks']
                  if c['figure'] in ['E03', 'E05_bar', 'E06_bar'])
    e05_heat()
    e06_heat()
    for target, digest in preserved_files.items():
        assert hashlib.sha256(target.read_bytes()).hexdigest() == digest
    for prefix in ['03_', '05_']:
        old_path = next((previous / '作图数据').glob(prefix + '*.csv'))
        new_path = OUT / '作图数据' / old_path.name
        assert new_path.read_bytes() == old_path.read_bytes()
    package()
