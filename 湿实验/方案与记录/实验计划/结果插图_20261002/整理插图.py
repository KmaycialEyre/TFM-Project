"""Create report panels from verified AB1 signal arrays; preserve original inputs."""
from pathlib import Path
import hashlib
import json
import shutil
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WET = HERE.parents[1]
ROOT = WET.parents[2]
TRACE = WET / '02_扩增与测序/分析过程/Sanger重测分析_20260928/traces.json'
ROWS = json.loads(TRACE.read_text())
FONT_DIR = Path('/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts')
REGULAR = FONT_DIR / 'msyh.ttc'
BOLD = FONT_DIR / 'msyhbd.ttc'
COL = dict(A='#169444', C='#2468d7', G='#272727', T='#d63744')
AUDIT = {'measurement_cutoff': '2026-09-28', 'figures': [], 'gel_selections': []}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(draw, xy, value, size=25, color='#202A35', anchor='la', bold=False):
    draw.text(xy, value, font=ImageFont.truetype(str(BOLD if bold else REGULAR), size),
              fill=color, anchor=anchor)


def record(path, **details):
    AUDIT['figures'].append(dict(file=path.name, sha256=sha(path), **details))


def panel(draw, row, rect, center=None, radius=8, title=''):
    left, top, right, bottom = rect
    center = row['target_amplicon_pos1'] if center is None else center
    pairs = sorted((int(k)+1, int(q)) for k, q in row['map_ref0_call0'].items())
    ref = np.array([k for k, q in pairs])
    scans = np.array([row['peaks'][q] for k, q in pairs])
    scan_x = np.arange(int(scans.min()), int(scans.max())+1)
    x = np.interp(scan_x, scans, ref) - center
    mask = (x >= -radius-.35) & (x <= radius+.35)
    x = x[mask]
    signals = np.asarray(row['trace'])[scan_x[mask]]
    signals = signals / max(float(signals.max()), 1.)
    xmin, xmax = -radius-.35, radius+.35
    X = lambda value: left + (value-xmin)/(xmax-xmin)*(right-left)
    Y = lambda value: bottom - value*(bottom-top)
    draw.rectangle((X(-.22), top-30, X(.22), bottom), fill='#EAF1F8')
    for value in [0, .5, 1]:
        yy = Y(value)
        draw.line((left, yy, right, yy), fill='#E5E9ED', width=1)
        text(draw, (left-12, yy), f'{value:g}', size=19, anchor='rm', color='#66727E')
    for j, base in enumerate('ACGT'):
        pts = [(float(X(xx)), float(Y(yy))) for xx, yy in zip(x, signals[:, j])]
        draw.line(pts, fill=COL[base], width=3)
    draw.line((left, bottom, right, bottom), fill='#6B7780', width=2)
    draw.line((left, top, left, bottom), fill='#6B7780', width=2)
    for value in range(-radius, radius+1, 4):
        draw.line((X(value), bottom, X(value), bottom+5), fill='#6B7780', width=2)
        text(draw, (X(value), bottom+12), str(value), size=20, anchor='ma', color='#66727E')
    mp = {k: q for k, q in pairs}
    for pos in range(center-radius, center+radius+1):
        base = row['sequence'][mp[pos]]
        text(draw, (X(pos-center), top-35), base, size=22,
             anchor='ma', color=COL.get(base, '#666666'), bold=(pos == center))
    text(draw, (left, top-73), title, size=25, bold=True)


def legend(draw, y, width=1900):
    for j, base in enumerate('ACGT'):
        xx = width/2 - 200 + j*110
        draw.line((xx, y+14, xx+38, y+14), fill=COL[base], width=4)
        text(draw, (xx+51, y), base, size=25)


def target_figures():
    for gene in ['FANCF', 'EMX1', 'HEK3']:
        im = Image.new('RGB', (1900, 1740), 'white')
        draw = ImageDraw.Draw(im)
        row0 = next(r for r in ROWS if r['locus'] == gene)
        text(draw, (55, 25), f'{gene} 目标位点    {row0["WT"]}→{row0["ALT"]}', 35, bold=True)
        text(draw, (475, 96), '第一板', 28, anchor='ma', bold=True)
        text(draw, (1415, 96), '第二板', 28, anchor='ma', bold=True)
        sources = []
        for i, group in enumerate(['C', '1', '2', '3', '4']):
            for j, plate in enumerate([1, 2]):
                row = next(r for r in ROWS if (r['locus'], r['group'], r['plate']) == (gene, group, plate))
                left = 75 + j*940
                top = 225 + i*285
                label = 'C 组 · 空载体对照' if group == 'C' else f'{group} 组'
                panel(draw, row, (left, top, left+810, top+170), title=label)
                sources.append({'sample': row['sample'], 'AB1': row['file'], 'sha256': row['sha256']})
        text(draw, (950, 1628), '距目标位置的碱基数（bp）', 28, anchor='ma')
        legend(draw, 1682)
        path = HERE / f'{gene}_目标位点峰图.png'
        im.save(path, dpi=(200, 200))
        record(path, sources=sources, signal='AB1 DATA9–12; no smoothing',
               x='Reference-mapped coordinate relative to edit; linear interpolation between PLOC2 peaks',
               y='All four channels jointly divided by maximum signal in each displayed window',
               letters='Actual base calls', shading='Programmed edit position')


def background_figure():
    im = Image.new('RGB', (1900, 860), 'white')
    draw = ImageDraw.Draw(im)
    for j, plate in enumerate([1, 2]):
        text(draw, (475+j*940, 25), f'第{["一", "二"][j]}板 C 组', 28, anchor='ma', bold=True)
        for i, (gene, center, desc) in enumerate([
            ('FANCF', 145, '目标下游 32 bp · 参考 G，实测以 A 为主'),
            ('HEK3', 126, '目标下游 8 bp · 实测 A/G 混合峰'),
        ]):
            row = next(r for r in ROWS if (r['locus'], r['group'], r['plate']) == (gene, 'C', plate))
            left = 75+j*940
            top = 180+i*300
            panel(draw, row, (left, top, left+810, top+175), center=center, radius=8,
                  title=f'{gene}  {desc}')
    text(draw, (950, 740), '距背景差异位置的碱基数（bp）', 28, anchor='ma')
    legend(draw, 793)
    path = HERE / '对照组背景序列峰图.png'
    im.save(path, dpi=(200, 200))
    record(path, centers={'FANCF':145, 'HEK3':126}, samples='Both C controls at each locus',
           signal='Same four-channel scaling as target panels; actual base-call letters')


def reuse_existing():
    for src, dest in [
        ('汇报图片_20261001/PNG/W03_基因组DNA定量_四个位点全部40份样品.png', 'DNA定量结果.png'),
        ('汇报图片_20261001_精选版/PNG/W06_Sanger真实峰图_三个同一样品初次与重测对比.png', 'Sanger前后对比.png'),
    ]:
        source = WET / src
        target = HERE / dest
        shutil.copyfile(source, target)
        assert sha(source) == sha(target)
        record(target, source=str(source.relative_to(ROOT)), byte_identical_copy=True)


def gels():
    choices = [
        ('FANCF', '260920 (FC-F4)^2+FC(2)+negtive.tif', (410, 640, 2230, 1180)),
        ('EMX1', '260920 (EC-E4)^2+E1(1)+negtive.tif', (435, 600, 2250, 1230)),
        ('HEK3', '260920 (HC-H4)^2+H1(2)+negtive.jpg', (380, 600, 2200, 1250)),
    ]
    panels = []
    for gene, name, box in choices:
        source = WET / '我的实验结果/TFM AGE' / name
        raw = Image.open(source)
        cropped = raw.crop(box)
        if raw.mode == 'I;16':
            cropped = Image.fromarray((np.asarray(cropped, dtype=np.uint32)//257).astype(np.uint8)).convert('RGB')
        else:
            cropped = cropped.convert('RGB')
        # Preserve ROI pixels exactly in the standalone crop; no contrast manipulation.
        dest = HERE / f'{gene}_0920电泳裁剪.png'
        cropped.save(dest)
        panels.append((gene, cropped))
        AUDIT['gel_selections'].append(dict(locus=gene, source=str(source.relative_to(ROOT)),
            sha256=sha(source), crop_xyxy=list(box), original_size=list(raw.size),
            output=dest.name, date='2026-09-20',
            selection_basis='User confirmed all Sep 20 gels meet sample-positive / NTC-negative criterion',
            pixel_processing='TIFF full-range uint16/257 to uint8; original JPEG RGB retained; rectangular crop only'))
    width = 1900
    height = sum(im.height+90 for gene, im in panels)+10
    canvas = Image.new('RGB', (width, height), 'white')
    draw = ImageDraw.Draw(canvas)
    yy = 0
    for gene, im in panels:
        text(draw, (45, yy+15), f'{gene}    2026年9月20日', size=31, bold=True)
        canvas.paste(im, (45, yy+65))
        yy += im.height+90
    output = HERE / 'PCR电泳结果_0920.png'
    canvas.save(output, dpi=(200, 200))
    record(output, sources=AUDIT['gel_selections'], arrangement='Three separate labeled panels; no lane splicing')


def main():
    manifest = json.loads((WET/'汇报图片_20261001/作图数据/来源与核验.json').read_text())
    verified = 0
    for source, digest in manifest['sources'].items():
        path = ROOT / source
        assert sha(path) == digest, source
        verified += 1
    for row in ROWS:
        path = WET / '我的实验结果/王赫逸_2180512413_测序结果' / row['file']
        assert sha(path) == row['sha256']
    AUDIT['source_hashes_checked'] = verified
    AUDIT['trace_json_sha256'] = sha(TRACE)
    target_figures()
    background_figure()
    reuse_existing()
    gels()
    (HERE/'插图来源.json').write_text(json.dumps(AUDIT, ensure_ascii=False, indent=2))
    print(json.dumps({'figures':len(AUDIT['figures']), 'verified_sources':verified}, ensure_ascii=False))


if __name__ == '__main__':
    main()
