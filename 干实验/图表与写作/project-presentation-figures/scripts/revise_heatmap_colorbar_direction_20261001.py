"""Render E05/E06 with left-facing vertical colorbar labels in both packages."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import hashlib
import json
import zipfile

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
FIGURES = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
REV = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/20261001_热图色标文字向左')
REV.mkdir(exist_ok=True)
layout_path = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/scripts/revise_heatmap_square_20261001.py')
prefix = layout_path.read_text().split('\nfor annotated, name in ')[0]
layout = {'__file__': str(layout_path), '__name__': 'colorbar_revision'}
exec(compile(prefix, str(layout_path), 'exec'), layout)
layout['REV'] = REV
changed = ['G7', 'G8']

def render(out, annotated):
    path = HERE / 'scripts/plot_remaining_figures.py'
    env = {'__file__': str(path), '__name__': 'colorbar_revision'}
    exec(compile(path.read_text(), str(path), 'exec'), env)
    env['OUT'] = out
    finish = env['finish']

    def revised_finish(fig, stem, preview, metadata, sources, rows):
        ident = metadata['figure']
        layout['modify'](fig, ident, annotated)
        if ident == 'G8':
            heat = fig.axes[1]
            heat.set_xticklabels(['Binding', 'Synthesis', 'Unedited strand\nrepair',
                                  'Edited strand\nrepair', 'Mutation', 'Mismatch\nrepair'])
            env['plt'].setp(heat.get_xticklabels(), rotation=45, ha='right', va='top',
                           rotation_mode='anchor', multialignment='center')
        cax = fig.axes[2]
        cax.yaxis.labelpad = 24
        cax.yaxis.label.set_rotation(90)
        cax.yaxis.label.set_verticalalignment('bottom')
        assert cax.yaxis.label.get_rotation() == 90
        layout['verify'](fig, ident, annotated)
        renderer = fig.canvas.get_renderer()
        label_box = cax.yaxis.label.get_window_extent(renderer)
        assert not any(label_box.overlaps(t.get_window_extent(renderer))
                       for t in cax.get_yticklabels()), 'Colorbar label overlaps ticks'
        layout['checks'][-1]['colorbar_label_does_not_overlap_ticks'] = True
        finish(fig, stem, preview, metadata, sources, rows)
        layout['update_metadata'](out, ident, annotated)
        meta_path = out / layout['BY_ID'][ident][4]
        meta = json.loads(meta_path.read_text())
        meta['colorbar_label_rotation_degrees'] = 90
        meta['colorbar_label_direction'] = 'counterclockwise; bottom to top'
        if ident == 'G8':
            meta['parameter_codes_on_axis'] = False
        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    env['finish'] = revised_finish
    env['g7']()
    env['g8']()

for annotated, folder in [(False, '不标注版'), (True, '标注版')]:
    out = REV / folder
    out.mkdir(exist_ok=True)
    render(out, annotated)
    old_name = ('项目汇报图表_标注版_含统计方法_E06横轴简化_20261001.zip'
                if annotated else '项目汇报图表_不标注版_E06横轴简化_20261001.zip')
    new_name = ('项目汇报图表_标注版_含统计方法_热图色标文字向左_20261001.zip'
                if annotated else '项目汇报图表_不标注版_热图色标文字向左_20261001.zip')
    changes = {}
    for ident in changed:
        stem, meta_name = layout['BY_ID'][ident][3:5]
        previous_folder = ('20261001_E06横轴简化' if ident == 'G8' else '20261001_正方形热图')
        previous_data = FIGURES / previous_folder / folder / (stem + '_作图数据.csv')
        assert previous_data.read_bytes() == (out / (stem + '_作图数据.csv')).read_bytes()
        for ext in ['png', 'svg', 'pdf']:
            changes[f'{ext.upper()}/{stem}.{ext}'] = (out / (stem + '.' + ext)).read_bytes()
        changes['数据说明/' + meta_name] = (out / meta_name).read_bytes()
        svg = (out / (stem + '.svg')).read_text()
        assert '<text' in svg
        if ident == 'G8':
            assert all('(' + code + ')' not in svg for code in ['pe_on', 'syn', 'rep_u', 'rep_e', 'muts_off', 'mmr'])
    for script_name in ['plot_remaining_figures.py', 'revise_heatmap_square_20261001.py']:
        changes['scripts/' + script_name] = (HERE / 'scripts' / script_name).read_bytes()
    checks = {
        'changed_figures': ['E05', 'E06'], 'colorbar_label_rotation_degrees': 90,
        'colorbar_label_direction': 'counterclockwise; bottom to top',
        'displayed_data_unchanged': True, 'statistics_unchanged': True,
        'layout': [c for c in layout['checks'] if c['annotated'] == annotated],
        'sha256': {name: hashlib.sha256(data).hexdigest() for name, data in changes.items()
                   if name.startswith(('PNG/', 'SVG/', 'PDF/'))},
    }
    (out / '色标文字方向核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
    note = ('E05、E06热图右侧色标说明文字改为逆时针旋转90度，自下向上阅读。\n'
            '保留E06简化后的横轴名称。两幅热图的数据与显著性标注保持原值。\n'
            '其余6幅图保持上一版文件，标注版含统计检验说明.md。\n')
    with zipfile.ZipFile(FIGURES / old_name) as old, zipfile.ZipFile(FIGURES / new_name, 'w', zipfile.ZIP_DEFLATED) as new:
        for info in old.infolist():
            if info.filename not in changes:
                new.writestr(info, old.read(info.filename))
        for name, data in changes.items():
            new.writestr(name, data)
        new.writestr('20261001_热图色标文字方向修改说明.txt', note)
        new.writestr('数据说明/20261001_热图色标文字方向核验.json', json.dumps(checks, ensure_ascii=False, indent=2))
        new.write(Path(__file__), 'scripts/' + Path(__file__).name)
    with zipfile.ZipFile(FIGURES / old_name) as old, zipfile.ZipFile(FIGURES / new_name) as new:
        assert new.testzip() is None
        assert len(new.namelist()) == len(set(new.namelist()))
        for ext in ['PNG', 'SVG', 'PDF']:
            assert sum(n.startswith(ext + '/') for n in new.namelist()) == 8
        for info in old.infolist():
            if info.filename not in changes:
                assert new.read(info.filename) == old.read(info.filename)
        if annotated:
            assert new.read('统计检验说明.md') == old.read('统计检验说明.md')
            assert new.read('统计数据/全部统计检验结果.csv') == old.read('统计数据/全部统计检验结果.csv')
    print(FIGURES / new_name, flush=True)
(REV / '色标文字方向修改说明.txt').write_text(note)
