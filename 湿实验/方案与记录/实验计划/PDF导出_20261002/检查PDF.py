from pathlib import Path
import importlib.util
import json
import re
from PIL import Image, ImageDraw, ImageFont
from pypdf import PdfReader
from reportlab.platypus import Paragraph

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('exporter',HERE/'导出PDF.py')
mod=importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
reader=PdfReader(mod.OUTPUT)
texts=[page.extract_text() or '' for page in reader.pages]
normalize=lambda s:re.sub(r'\s+','',s)
full=normalize('\n'.join(texts))
missing=[]
checked=0
for line in mod.SOURCE.read_text().splitlines():
    line=line.strip()
    if not line or line.startswith('!['):continue
    if line.startswith('|'):
        units=[x.strip() for x in line.strip('|').split('|')]
        if all(re.fullmatch(r':?-+:?',x) for x in units):continue
    else:
        units=[re.sub(r'^#{1,4}\s+','',line)]
    for value in units:
        expected=Paragraph(mod.inline(value),mod.STYLES['body']).getPlainText()
        if normalize(expected) not in full:missing.append(expected)
        checked+=1
assert not missing, missing
overview=[]
for i,(page,text) in enumerate(zip(reader.pages,texts),1):
    overview.append(dict(page=i,characters=len(text),images=len(page.images),
        start=text[:160],end=text[-160:]))
(HERE/'逐页核验.json').write_text(json.dumps(dict(visible_text_units_checked=checked,
    missing=[],pages=overview),ensure_ascii=False,indent=2))
files=sorted((HERE/'预览').glob('页面-*.png'))
assert len(files)==len(reader.pages)
font=ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial.ttf',19)
for n in range(0,len(files),4):
    sheet=Image.new('RGB',(1448,2040),'#DDE1E5')
    draw=ImageDraw.Draw(sheet)
    for j,p in enumerate(files[n:n+4]):
        pic=Image.open(p).convert('RGB')
        pic.thumbnail((694,982))
        x=16+(j%2)*716
        y=30+(j//2)*1014
        draw.text((x,y-24),f'Page {n+j+1}',font=font,fill='black')
        sheet.paste(pic,(x,y))
    sheet.save(HERE/'预览'/f'总览-{n//4+1}.png')
print(json.dumps(dict(checked_text_units=checked,pages=len(reader.pages),
    images=sum(len(p.images) for p in reader.pages),image_pages=[i+1 for i,p in enumerate(reader.pages) if p.images]),ensure_ascii=False))
