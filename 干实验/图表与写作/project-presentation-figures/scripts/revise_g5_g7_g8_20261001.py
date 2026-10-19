"""Update three scientific figures and both packages, preserving earlier exports.

Run from the original project. Statistical results are reused byte-for-byte.
Absolute differences are displayed on the editing-efficiency percentage scale.
"""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import ast
import csv
import hashlib
import json
import os
import shutil
import zipfile

os.environ.setdefault('MPLCONFIGDIR', '/private/tmp/tfm-presentation-matplotlib')
os.environ.setdefault('XDG_CACHE_HOME', '/private/tmp/tfm-presentation-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
REV = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/20261001_修订版')
REV.mkdir(parents=True, exist_ok=True)
OLD_ANNOTATED = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/统计标注版_文献样式')
STATS = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/统计标注版_文献样式/全部统计检验结果.csv')
# Allows a standalone extracted annotated package to use its copied results.
if not STATS.exists():
    STATS = HERE / '统计数据/全部统计检验结果.csv'
with STATS.open() as f:
    tests = list(csv.DictReader(f))
lookup = {(r['figure'], r['comparison']): r for r in tests}
assert len(tests) == 84
index_source = ast.parse((HERE / 'scripts/package_figures.py').read_text())
items = next(ast.literal_eval(n.value) for n in index_source.body
             if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == 'items' for t in n.targets))
BY_ID = {r[0]: r for r in items}
changed = {'G5', 'G7', 'G8'}
checks = []


def p_label(p):
    if p >= .001:
        return f'$P$ = {p:.4f}'.rstrip('0').rstrip('.')
    mantissa, exponent = f'{p:.2e}'.split('e')
    return rf'$P$ = {mantissa} × $10^{{{int(exponent)}}}$'


def modify(fig, ident, annotated):
    # All experimental and statistical footnotes now live in the companion files.
    for text in list(fig.texts):
        text.remove()
    assert not fig.texts
    if ident == 'G5':
        fig.subplots_adjust(bottom=.17, top=.95)
        fig.axes[1].set_ylabel('Mean absolute error (%)', labelpad=18, fontsize=21)
        if annotated:
            for ax, metric in zip(fig.axes, ['spearman', 'mae']):
                ax.text(.04, .95, p_label(float(lookup[ident, metric]['p_holm'])),
                        transform=ax.transAxes, ha='left', va='top', fontsize=17)
    elif ident == 'G7':
        left, heat, cax = fig.axes
        left.set_position([.07, .23, .36, .71])
        heat.set_position([.60, .25, .30, .65])
        cax.set_position([.918, .25, .016, .65])
        left.set_ylabel('Mean absolute prediction change (%)', labelpad=18, fontsize=21)
        cax.set_ylabel('Mean absolute interaction effect (%)', labelpad=13, fontsize=17)
        image = heat.images[0]
        cmap = plt.get_cmap('coolwarm').copy()
        cmap.set_bad('white')
        image.set_cmap(cmap)
        for patch in heat.patches:
            patch.set_edgecolor('#333333')
            patch.set_linewidth(.65)
        # Magnitudes have no signed direction, so 0–4.5 is an ordinary sequential
        # numerical normalization of the reference palette, not a centered rho scale.
        assert image.get_clim() == (0., 4.5)
    elif ident == 'G8':
        fig.set_size_inches(20, 8.6)
        left, heat, cax = fig.axes
        left.set_position([.075, .27, .30, .66])
        heat.set_position([.57, .29, .33, .59])
        cax.set_position([.918, .29, .014, .59])
        heat.images[0].set_cmap(plt.get_cmap('coolwarm'))
        assert heat.images[0].get_clim() == (-.5, .5)
        for patch in heat.patches:
            patch.set_edgecolor('#333333')
            patch.set_linewidth(.65)
        if annotated:
            groups = ['design_geometry', 'spacer_and_local_sequence', 'extension_composition']
            rates = ['pe_on', 'syn', 'rep_u', 'rep_e', 'muts_off', 'mmr']
            with (HERE / 'results/G8_efficiency_alignment.csv').open() as f:
                eff = {r['group']: r for r in csv.DictReader(f)}
            for i, g in enumerate(groups):
                left.text(i, float(eff[g]['spearman_ci_high']) + .014,
                          p_label(float(lookup[ident, g + '/efficiency']['p_holm'])),
                          ha='center', va='bottom', fontsize=13)
            numeric_texts = list(heat.texts)
            assert len(numeric_texts) == 18
            marked = 0
            for number in numeric_texts:
                j, i = map(round, number.get_position())
                star = lookup[ident, groups[i] + '/' + rates[j]]['stars']
                if star:
                    number.set_position((j, i - .12))
                    heat.text(j, i + .16, star, color='black', fontweight='bold',
                              fontsize=16, ha='center', va='center')
                    marked += 1
            assert marked == 9
        # All 18 numeric coefficients, including nonsignificant values, retained.
        assert sum(any(c.isdigit() for c in t.get_text()) for t in heat.texts) == 18
    assert not fig.texts


def verify(fig, ident, annotated):
    fig.canvas.draw()
    renderer = fig.canvas.get_renderer()
    for ax in fig.axes:
        texts = [ax.xaxis.label, ax.yaxis.label, *ax.get_xticklabels(), *ax.get_yticklabels(), *ax.texts]
        for text in texts:
            if not text.get_visible() or not text.get_text():
                continue
            b = text.get_window_extent(renderer)
            assert b.x0 >= 0 and b.y0 >= 0 and b.x1 <= fig.bbox.width and b.y1 <= fig.bbox.height, (ident, text.get_text())
    if ident == 'G8' and annotated:
        heat = fig.axes[1]
        numbers = [t for t in heat.texts if any(c.isdigit() for c in t.get_text())]
        stars = [t for t in heat.texts if t.get_text().strip('*') == '']
        for number in numbers:
            for star in stars:
                assert not number.get_window_extent(renderer).overlaps(star.get_window_extent(renderer)), 'heatmap numeric/star overlap'
    checks.append(dict(figure=ident, annotated=annotated, no_footer=True, text_within_canvas=True))


def render_remaining(out, annotated):
    path = HERE / 'scripts/plot_remaining_figures.py'
    env = {'__file__': str(path), '__name__': 'figure_revision'}
    exec(compile(path.read_text(), str(path), 'exec'), env)
    env['OUT'] = out
    original_finish = env['finish']
    def revised_finish(fig, stem, preview, metadata, sources, rows):
        ident = metadata['figure']
        modify(fig, ident, annotated)
        verify(fig, ident, annotated)
        # finish exports the altered figure in all three formats and validates labels.
        original_finish(fig, stem, preview, metadata, sources, rows)
        update_metadata(out, ident, annotated)
    env['finish'] = revised_finish
    env['g7']()
    env['g8']()


def render_g5(out, annotated):
    path = HERE / 'scripts/plot_g5_update_curve.py'
    src = path.read_text().replace('OUT = HERE / "figures"', f'OUT = Path({str(out)!r})')
    # Remove the previous footer-label overlap check, since there are no footnotes.
    src = src.replace('for ax in axes:\n    assert not ax.xaxis.label.get_window_extent(renderer).overlaps(fig.texts[0].get_window_extent(renderer))', '')
    src = src.replace('fig.canvas.draw()', 'modify(fig, "G5", annotated)\nverify(fig, "G5", annotated)\nfig.canvas.draw()', 1)
    exec(compile(src, str(path), 'exec'), {'__file__': str(path), '__name__': 'figure_revision',
                                        'modify': modify, 'verify': verify, 'annotated': annotated})
    update_metadata(out, 'G5', annotated)


def update_metadata(out, ident, annotated):
    meta = out / BY_ID[ident][4]
    data = json.loads(meta.read_text())
    data['revision'] = '2026-10-01'
    data['figure_footer'] = None
    data['units_note'] = 'The displayed (%) uses the editing-efficiency percentage scale: absolute differences and MAE are fraction x 100, numerically percentage-point differences rather than relative percent changes. Spearman rho is dimensionless.'
    if ident == 'G5':
        data['y_right_label'] = 'Mean absolute error (%)'
    if ident == 'G7':
        data['y_label'] = 'Mean absolute prediction change (%)'
        data['colorbar_label'] = 'Mean absolute interaction effect (%)'
    if ident in ['G7', 'G8']:
        data['colormap'] = 'coolwarm; blue low values, white midpoint, red high values'
        data['heatmap_annotation'] = 'All numeric values; significant E06 cells add separate centered bold black stars below numbers.' if annotated and ident == 'G8' else 'All numeric values, without significance symbols.'
    data['statistical_significance_annotations'] = dict(
        status='annotated' if annotated and ident != 'G7' else 'none',
        results='全部统计检验结果.csv' if annotated else None,
        explanation='See 统计检验说明.md outside image',
        tests=[r for r in tests if r['figure'] == ident] if annotated else [])
    data['png_pixels'] = list(Image.open(out / (BY_ID[ident][3] + '.png')).size)
    meta.write_text(json.dumps(data, ensure_ascii=False, indent=2))


for annotated, name in [(False, '不标注版'), (True, '标注版')]:
    out = REV / name
    out.mkdir(exist_ok=True)
    render_g5(out, annotated)
    render_remaining(out, annotated)
    # Remaining five figure groups are copied from the previously approved package.
    oldzip = HERE / 'figures' / ('项目汇报图表_标注版_含统计方法.zip' if annotated else '项目汇报图表_不标注版.zip')
    with zipfile.ZipFile(oldzip) as source:
        for ident, _, _, stem, meta in items:
            if ident not in changed:
                for ext in ['png', 'svg', 'pdf']:
                    (out / (stem + '.' + ext)).write_bytes(source.read(ext.upper() + '/' + stem + '.' + ext))
                (out / meta).write_bytes(source.read('数据说明/' + meta))
        readme = ('# 图表更新说明（2026-10-01）\n\n'
                  '8幅图各提供PNG、SVG、PDF。更新G5（E09/E10）、G7（E05）、G8（E06），其余5幅保持已确认版本。\n\n'
                  '这三幅图删除底部实验与统计说明小字；有关设置、误差线、单位和统计方法保存在本文件、各图JSON及统计检验说明中。\n\n'
                  '单位按附件采用“指标名称 (%)”形式，刻度显示普通数字。E05预测变化、组合交互及E09/E10的MAE均按编辑效率的百分比刻度显示，即原始0–1数值乘100。例如预测与实测效率为30%和20%，绝对误差显示为10，其数值含义是10个百分点。这是绝对差值，不是相对误差或相对变化率。Spearman相关系数没有百分比单位。\n\n'
                  'G7热图采用附件的coolwarm蓝白红配色，数值越大越红，范围0–4.5（编辑效率百分比刻度）。数据是绝对交互幅度，蓝色不代表负值。上三角15项均保留数值，对角线与下三角空白。\n\n'
                  'G8热图采用同一配色，范围−0.5至0.5，零为白色、负值为蓝、正值为红；完整18个相关系数均保留。\n\n'
                  'G5：6档上下文样本量，5次运行均值；误差线是标准差，固定测试集18,199条。\n'
                  'G7：1,536个查询，4个条件；单组扰动和15项组合交互取原结果，没有新增检验。\n'
                  'G8：精确条件匹配的3,027对数据，误差线保留原报告的95%位点分组bootstrap区间。\n\n')
        if annotated:
            readme += ('标注版：G5保留完整曲线检验的具体P值；G8柱图保留相关性P值，热图9个显著格子分别显示数字和居中的黑色粗体星号。星号阈值为Holm校正后P<0.05、0.01、0.001分别对应*、**、***。\n\n')
            method = source.read('统计检验说明.md').decode()
            # Remove claims that statistical footnotes remain inside the revised images.
            method = method.replace('图注明确检验相关性是否为零', '包内说明明确检验相关性是否为零')
            method = method.replace('完整曲线检验的含义写入图注', '完整曲线检验的含义写入包内统计方法说明')
            method = method.replace('图注已明确区分两者', '统计方法说明明确区分两者')
            method = method.replace('校正方法移至图注', '校正方法写入包内统计方法说明')
            method += '\n\n## 2026-10-01 图表排版更新\n\n' + '单位按附件' + readme.split('单位按附件')[1].split('G5：')[0]
            method += '\nG5和G8图内仅保留数据及统计标记，实验与方法解释移入包内。本轮沿用相同84项检验，比较集合、P值和星号阈值均未改变。E06仍为配对记录层面的探索性P值，没有位点分组P值校正。\n'
            (REV / '统计检验说明.md').write_text(method)
            shutil.copy2(STATS, REV / '全部统计检验结果.csv')
        archive = HERE / 'figures' / ('项目汇报图表_标注版_含统计方法_20261001.zip' if annotated else '项目汇报图表_不标注版_20261001.zip')
        # Preserve the previous complete contents, replacing only selected graphics,
        # metadata and companion documentation; add the revision script and verification.
        replacements = {'PNG/' + BY_ID[i][3] + '.png' for i in changed}
        replacements |= {'SVG/' + BY_ID[i][3] + '.svg' for i in changed}
        replacements |= {'PDF/' + BY_ID[i][3] + '.pdf' for i in changed}
        replacements |= {'数据说明/' + BY_ID[i][4] for i in changed}
        replacements.add('请先阅读.txt')
        if annotated:
            replacements.add('统计检验说明.md')
        with zipfile.ZipFile(archive, 'w', zipfile.ZIP_DEFLATED) as z:
            for info in source.infolist():
                if info.filename not in replacements:
                    z.writestr(info, source.read(info.filename))
            for ident in changed:
                stem = BY_ID[ident][3]
                for ext in ['png', 'svg', 'pdf']:
                    z.write(out / (stem + '.' + ext), ext.upper() + '/' + stem + '.' + ext)
                z.write(out / BY_ID[ident][4], '数据说明/' + BY_ID[ident][4])
            z.writestr('20261001_修改与单位说明.md', readme)
            z.writestr('请先阅读.txt', '2026-10-01修订：三幅指定图已更新单位、热图配色和排版。PNG、SVG、PDF各8幅。\n图内单位写为(%)，实验和方法解释见20261001_修改与单位说明.md及包内统计检验说明.md（标注版）。\n')
            z.write(Path(__file__), 'scripts/' + Path(__file__).name)
            if annotated:
                z.writestr('统计检验说明.md', method)
            verification = {'changed_figures': ['G5', 'G7', 'G8'], 'checks': [r for r in checks if r['annotated'] == annotated],
                            'source_metrics_unchanged': True, 'statistics_unchanged': True,
                            'graphics': [{'file': p.name, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest()}
                                         for p in out.glob('*.png') if '预览' not in p.name]}
            z.writestr('数据说明/20261001_修订核验.json', json.dumps(verification, ensure_ascii=False, indent=2))
        (out / '修改与单位说明.md').write_text(readme)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        for ext in ['PNG', 'SVG', 'PDF']:
            assert sum(n.startswith(ext + '/') for n in z.namelist()) == 8
        # Confirm all five unaffected groups remain byte-identical.
        with zipfile.ZipFile(oldzip) as old:
            for ident, _, _, stem, _ in items:
                if ident not in changed:
                    for ext in ['PNG', 'SVG', 'PDF']:
                        member = ext + '/' + stem + '.' + ext.lower()
                        assert z.read(member) == old.read(member)
        if annotated:
            assert z.read('统计数据/全部统计检验结果.csv') == STATS.read_bytes()
    print(archive, flush=True)
(REV / '修订核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
