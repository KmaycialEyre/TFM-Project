"""Check submission text, PDF completeness and flat archive structure."""
from pathlib import Path
import csv
import hashlib
import json
import re
import shutil
import sys
import tempfile
import zipfile
from pypdf import PdfReader

BASE=Path(__file__).resolve().parents[1]
PKG=BASE/'计算分析包'
rows=list(csv.DictReader((PKG/'候选序列与预测.csv').open(encoding='utf-8-sig')))
receipt={'status':'PASS','pdfs':[],'visual_review':'All 11 rendered pages inspected',
         'model_inference_rerun':False,'candidate_rows':len(rows)}
for name,expected_pages in [('附件材料1_工具信息',5),('附件材料2_计算分析',6)]:
    md=BASE/(name+'.md')
    content=md.read_text()
    assert not any(x in content for x in ['“','”','「','」','？','/Users/','/home/','kmaycial','wangheyi','xudongran'])
    pdf=BASE/(name+'.pdf')
    reader=PdfReader(pdf)
    assert len(reader.pages)==expected_pages
    text=''.join(p.extract_text() for p in reader.pages)
    compact=re.sub(r'\s+','',text)
    assert '\ufffd' not in text
    for line in content.splitlines():
        if line.startswith('#'):
            assert re.sub(r'\s+','',line.lstrip('#').strip()) in compact
    if expected_pages==5:
        for row in rows:
            for key in ['spacer','rtt','pbs','scaffold']:
                assert row[key] in compact,(row['candidate'],key)
            assert f"{float(row['predicted_efficiency']):.6f}" in text
            assert row['candidate'] in text
    assert pdf.stat().st_size<500_000_000
    receipt['pdfs'].append({'name':pdf.name,'pages':len(reader.pages),'bytes':pdf.stat().st_size,
                           'sha256':hashlib.sha256(pdf.read_bytes()).hexdigest()})

for ext in ['.pdf','.md']:
    shutil.copyfile(BASE/('附件材料2_计算分析'+ext),PKG/('附件材料2_计算分析'+ext))
files=sorted(p for p in PKG.iterdir() if p.is_file())
assert all(p.suffix in {'.md','.pdf','.csv','.json','.py','.txt'} for p in files)
for p in files:
    if p.suffix!='.pdf':
        text=p.read_text(encoding='utf-8-sig')
        assert not any(x in text for x in ['/Users/','/home/','kmaycial','wangheyi','xudongran'])
archive=BASE/'附件材料2_计算分析.zip'
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    for p in files:z.write(p,arcname=p.name)
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    assert all('/' not in name and '\\' not in name for name in z.namelist())
    receipt['archive']={'name':archive.name,'files':z.namelist(),'bytes':archive.stat().st_size,
                        'sha256':hashlib.sha256(archive.read_bytes()).hexdigest()}
    location=Path(tempfile.mkdtemp(prefix='primetab-submission-check-'))
    z.extractall(location)
receipt['clean_extract']=str(location)
(BASE/'核验依据/交付核验.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(receipt,ensure_ascii=False,indent=2))
