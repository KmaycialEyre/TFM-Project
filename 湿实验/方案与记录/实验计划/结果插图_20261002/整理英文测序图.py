"""Restyle existing chromatograms; retain identical samples and signal windows."""
from pathlib import Path
import hashlib
import json
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WET = HERE.parents[1]
SOURCE = WET/'02_扩增与测序/分析过程/Sanger重测分析_20260928/traces.json'
ROWS = json.loads(SOURCE.read_text())
FONT = Path('/System/Library/Fonts/Supplemental/Arial.ttf')
BOLD = FONT.with_name('Arial Bold.ttf')
COLORS = dict(A='#34985E', C='#3477C3', G='#262626', T='#D85460')
LABELS, PANELS, OUTPUTS = [], [], []


def label(im, xy, value, size=27, color='#202020', anchor='ma', bold=False):
    assert value.isascii(), value
    draw = ImageDraw.Draw(im)
    font = ImageFont.truetype(str(BOLD if bold else FONT), size)
    box = draw.textbbox(xy, value, font=font, anchor=anchor)
    assert box[0]>=0 and box[1]>=0 and box[2]<=im.width and box[3]<=im.height, (value, box)
    draw.text(xy, value, font=font, fill=color, anchor=anchor)
    LABELS.append(value)


def ylabel(im, center):
    layer = Image.new('RGBA', (280, 82), (255,255,255,0))
    font = ImageFont.truetype(str(FONT), 27)
    draw = ImageDraw.Draw(layer)
    draw.multiline_text((140, 4), 'Normalized\nfluorescence', font=font,
                        fill='#202020', align='center', anchor='ma', spacing=3)
    layer = layer.rotate(90, expand=True)
    im.paste(layer, (25, int(center-layer.height/2)), layer)
    LABELS.append('Normalized fluorescence')


def panel(im, row, left, top, center=None, radius=8, marker='Target', left_column=False):
    draw = ImageDraw.Draw(im)
    right, bottom = left+760, top+170
    center = row['target_amplicon_pos1'] if center is None else center
    pairs = sorted((int(k)+1, int(q)) for k, q in row['map_ref0_call0'].items())
    ref = np.array([k for k,q in pairs])
    scans = np.array([row['peaks'][q] for k,q in pairs])
    scan_x = np.arange(int(scans.min()), int(scans.max())+1)
    x = np.interp(scan_x, scans, ref)-center
    mask = (x>=-radius-.35)&(x<=radius+.35)
    x = x[mask]
    signals = np.asarray(row['trace'])[scan_x[mask]]
    signals = signals/max(float(signals.max()),1.)
    X = lambda value: left+(value+radius+.35)/(2*radius+.7)*(right-left)
    Y = lambda value: bottom-value*(bottom-top)
    draw.rectangle((X(-.22),top-64,X(.22),bottom),fill='#E0EBF5')
    for yy in range(top-62,bottom,9):
        draw.line((X(0), yy, X(0), min(yy+4,bottom)),fill='#87929A',width=1)
    for j, base in enumerate('ACGT'):
        draw.line([(float(X(xx)),float(Y(yy))) for xx,yy in zip(x,signals[:,j])],
                  fill=COLORS[base],width=2)
    draw.line((left,top-64,left,bottom,right,bottom),fill='#383838',width=2)
    for value in [0,.5,1]:
        draw.line((left-7,Y(value),left,Y(value)),fill='#383838',width=1)
        label(im,(left-14,Y(value)),f'{value:.1f}',size=22,anchor='rm')
    for value in range(-radius,radius+1,4):
        draw.line((X(value),bottom,X(value),bottom+7),fill='#383838',width=1)
        label(im,(X(value),bottom+14),str(value),size=23)
    mp={k:q for k,q in pairs}
    for pos in range(center-radius,center+radius+1):
        base=row['sequence'][mp[pos]]
        label(im,(X(pos-center),top-33),base,size=22,color=COLORS.get(base,'#666666'),bold=pos==center)
    label(im,((left+right)/2,top-106),row['sample'],size=31)
    label(im,(X(0),top-65),marker,size=23,color='#5E6A76')
    if left_column:
        ylabel(im,(top+bottom)/2-15)
    PANELS.append(dict(sample=row['sample'],center_amplicon_1=center,window_radius=radius,
        signal_window_sha256=hashlib.sha256(np.c_[x,signals].tobytes()).hexdigest(),
        AB1=row['file'],AB1_sha256=row['sha256']))


def footer(im, xlabel):
    label(im,(985,im.height-100),xlabel,size=31)
    draw=ImageDraw.Draw(im)
    for j,base in enumerate('ACGT'):
        x=775+j*118
        y=im.height-36
        draw.line((x,y,x+46,y),fill=COLORS[base],width=4)
        label(im,(x+64,y),base,size=29,anchor='lm')


def save(im,name):
    path=HERE/name
    im.save(path,dpi=(200,200))
    OUTPUTS.append(dict(file=name,sha256=hashlib.sha256(path.read_bytes()).hexdigest(),size=list(im.size)))


def main():
    for row in ROWS:
        path=WET/'我的实验结果/王赫逸_2180512413_测序结果'/row['file']
        assert hashlib.sha256(path.read_bytes()).hexdigest()==row['sha256']
    for gene in ['FANCF','EMX1','HEK3']:
        im=Image.new('RGB',(1900,2020),'white')
        for j,plate in enumerate([1,2]):
            left=145+j*920
            label(im,(left+380,28),f'Plate {plate}',size=39)
            for i,group in enumerate(['C','1','2','3','4']):
                row=next(r for r in ROWS if (r['locus'],r['group'],r['plate'])==(gene,group,plate))
                panel(im,row,left,225+i*340,left_column=j==0)
        footer(im,'Position relative to target (bp)')
        save(im,f'{gene}_目标位点峰图_EN.png')
    im=Image.new('RGB',(1900,960),'white')
    for j,plate in enumerate([1,2]):
        left=145+j*920
        label(im,(left+380,28),f'Plate {plate}',size=39)
        for i,(gene,center,offset) in enumerate([('FANCF',145,32),('HEK3',126,8)]):
            row=next(r for r in ROWS if (r['locus'],r['group'],r['plate'])==(gene,'C',plate))
            panel(im,row,left,225+i*340,center=center,marker=f'Variant (+{offset} bp)',left_column=j==0)
    footer(im,'Position relative to background variant (bp)')
    save(im,'对照组背景序列峰图_EN.png')
    audit=dict(language='English',style_reference='Sanger前后对比.png',
        signals='Same 30 AB1 files; same mapping, channels, windows and normalization as Chinese panels',
        font='Arial',labels=sorted(set(LABELS)),panels=PANELS,outputs=OUTPUTS,
        original_data_modified=False)
    (HERE/'英文测序图核验.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    print(json.dumps(dict(figures=len(OUTPUTS),panels=len(PANELS),all_labels_ascii=True)))


if __name__=='__main__':
    main()
