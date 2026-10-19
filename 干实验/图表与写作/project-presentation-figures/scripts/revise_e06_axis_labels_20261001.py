"""Simplify only the E06 process labels and update both complete figure packages."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv
import hashlib
import json
import zipfile

HERE = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
FIGURES = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures')
REV = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/20261001_E06横轴简化')
REV.mkdir(exist_ok=True)

# Reuse the most recent square-cell layout and its exact annotation rules.
layout_path = (REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/scripts/revise_heatmap_square_20261001.py')
prefix = layout_path.read_text().split('\nfor annotated, name in ')[0]
layout = {'__file__': str(layout_path), '__name__': 'e06_label_revision'}
exec(compile(prefix, str(layout_path), 'exec'), layout)
layout['REV'] = REV
ident = 'G8'
stem = layout['BY_ID'][ident][3]
meta_name = layout['BY_ID'][ident][4]
label_map = {
    'pe_on': 'Binding', 'syn': 'Synthesis',
    'rep_u': 'Unedited strand repair', 'rep_e': 'Edited strand repair',
    'muts_off': 'Mutation', 'mmr': 'Mismatch repair',
}

def render(out, annotated):
    path = HERE / 'scripts/plot_remaining_figures.py'
    env = {'__file__': str(path), '__name__': 'e06_label_revision'}
    exec(compile(path.read_text(), str(path), 'exec'), env)
    env['OUT'] = out
    finish = env['finish']

    def revised_finish(fig, file_stem, preview, metadata, sources, rows):
        layout['modify'](fig, ident, annotated)
        heat = fig.axes[1]
        # Keep long display names wrapped consistently, without parameter codes.
        heat.set_xticklabels([
            'Binding', 'Synthesis', 'Unedited strand\nrepair',
            'Edited strand\nrepair', 'Mutation', 'Mismatch\nrepair',
        ])
        env['plt'].setp(heat.get_xticklabels(), rotation=45, ha='right', va='top',
                       rotation_mode='anchor', multialignment='center')
        labels = [t.get_text().replace('\n', ' ') for t in heat.get_xticklabels()]
        assert labels == list(label_map.values())
        assert all('_' not in t and '(' not in t for t in labels)
        layout['verify'](fig, ident, annotated)
        finish(fig, file_stem, preview, metadata, sources, rows)
        layout['update_metadata'](out, ident, annotated)
        meta = json.loads((out / meta_name).read_text())
        meta.update(axis_revision='2026-10-01: human-readable process labels only',
                    process_label_mapping=label_map, parameter_codes_on_axis=False)
        (out / meta_name).write_text(json.dumps(meta, ensure_ascii=False, indent=2))

    env['finish'] = revised_finish
    env['g8']()

for annotated, folder in [(False, '不标注版'), (True, '标注版')]:
    out = REV / folder
    out.mkdir(exist_ok=True)
    old_name = ('项目汇报图表_标注版_含统计方法_正方形热图_20261001.zip'
                if annotated else '项目汇报图表_不标注版_正方形热图_20261001.zip')
    new_name = ('项目汇报图表_标注版_含统计方法_E06横轴简化_20261001.zip'
                if annotated else '项目汇报图表_不标注版_E06横轴简化_20261001.zip')
    render(out, annotated)
    previous_data = FIGURES / '20261001_正方形热图' / folder / (stem + '_作图数据.csv')
    assert (out / (stem + '_作图数据.csv')).read_bytes() == previous_data.read_bytes()
    # Parameter codes stay in source tables for provenance, outside the graphic.
    svg = (out / (stem + '.svg')).read_text()
    assert all('(' + code + ')' not in svg for code in label_map)
    assert '<text' in svg
    changes = {f'{ext.upper()}/{stem}.{ext}': (out / (stem + '.' + ext)).read_bytes()
               for ext in ['png', 'svg', 'pdf']}
    changes['数据说明/' + meta_name] = (out / meta_name).read_bytes()
    changes['scripts/plot_remaining_figures.py'] = (HERE / 'scripts/plot_remaining_figures.py').read_bytes()
    checks = {
        'changed_figure': 'E06', 'process_label_mapping': label_map,
        'parameter_codes_on_axis': False, 'displayed_data_unchanged': True,
        'statistics_unchanged': True,
        'layout': [c for c in layout['checks'] if c['annotated'] == annotated],
        'figure_sha256': {ext: hashlib.sha256(changes[f'{ext.upper()}/{stem}.{ext}']).hexdigest()
                          for ext in ['png', 'svg', 'pdf']},
    }
    (out / '横轴修改核验.json').write_text(json.dumps(checks, ensure_ascii=False, indent=2))
    note = ('E06横轴修改：删除过程名称下方的参数代码，保留英文过程名称。\n'
            '两列修复过程分别显示为 Unedited strand repair 与 Edited strand repair。\n'
            '沿用正方形热图、原配色、数值及统计标注。其他7幅图保持上一版文件。\n'
            '标注版的统计方法仍见包内统计检验说明.md。\n')
    with zipfile.ZipFile(FIGURES / old_name) as old, zipfile.ZipFile(FIGURES / new_name, 'w', zipfile.ZIP_DEFLATED) as new:
        for info in old.infolist():
            if info.filename not in changes:
                new.writestr(info, old.read(info.filename))
        for name, data in changes.items():
            new.writestr(name, data)
        new.writestr('20261001_E06横轴修改说明.txt', note)
        new.writestr('数据说明/20261001_E06横轴修改核验.json', json.dumps(checks, ensure_ascii=False, indent=2))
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
(REV / '横轴修改说明.txt').write_text(note)
