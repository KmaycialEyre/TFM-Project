"""Replace only the opening page of the sanitized report; keep pages 2-19 intact."""
from pathlib import Path
import importlib.util
import json
import re

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import BaseDocTemplate, Frame, PageTemplate, Paragraph, Table, TableStyle, Spacer

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
SOURCE = BASE / 'TFM_湿实验方案与完成进度_20261002_图文版_送审修订.pdf'
OUTPUT = BASE / 'TFM_湿实验方案与完成进度_20261002_图文版_送审修订_首页优化.pdf'
COVER = HERE / '首页.pdf'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


exporter = load('report_exporter', BASE / 'PDF导出_20261002' / '导出PDF.py')
audit = load('link_audit', BASE / 'PDF送审修订_20261002' / '清理本机链接.py')
W, H = exporter.WIDTH, exporter.HEIGHT
M, BW = exporter.MARGIN, exporter.BODY_WIDTH
body = ParagraphStyle('coverbody', parent=exporter.STYLES['body'], fontSize=10.5,
                      leading=18, spaceAfter=9)
heading = ParagraphStyle('coverheading', parent=exporter.STYLES['section'],
                         spaceBefore=14, spaceAfter=8)
cell = ParagraphStyle('covercell', parent=body, fontSize=9.5, leading=16, spaceAfter=0)
label = ParagraphStyle('coverlabel', parent=cell, fontName='ReportCJK-Bold')
meta = ParagraphStyle('covermeta', parent=body, fontSize=9, leading=15,
                     textColor=colors.HexColor('#76818B'), spaceAfter=7)


def p(text, style=body):
    # The cover source uses line breaks only for the concise page guide.
    return Paragraph(exporter.inline(text).replace('&lt;br/&gt;', '<br/>'), style)


def make_cover():
    lines = (HERE / '首页内容.md').read_text().splitlines()
    story = []
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        index += 1
        if not line:
            continue
        if line.startswith('# '):
            story.append(p(line[2:], exporter.STYLES['title']))
        elif line.startswith('## '):
            story.append(p(line[3:], heading))
        elif line.startswith('进度截至'):
            story.append(p(line, meta))
        elif line.startswith('|'):
            rows = [line]
            while index < len(lines) and lines[index].startswith('|'):
                rows.append(lines[index]); index += 1
            cells = [[s.strip() for s in row.strip('|').split('|')] for row in rows]
            cells = [row for row in cells if not all(re.fullmatch(r':?-+:?',s) for s in row)]
            table = Table([[p(value, label if c == 0 or r == 0 else cell)
                            for c,value in enumerate(row)] for r,row in enumerate(cells)],
                          colWidths=[BW * .285, BW * .715], hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#EDF2F6')),
                ('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#9CABB7')),
                ('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#DBE1E6')),
                ('VALIGN',(0,0),(-1,-1),'TOP'),
                ('LEFTPADDING',(0,0),(-1,-1),9),('RIGHTPADDING',(0,0),(-1,-1),9),
                ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
            ]))
            story.extend([table, Spacer(1, 2)])
        else:
            story.append(p(line))
    doc = BaseDocTemplate(str(COVER), pagesize=(W,H), leftMargin=M, rightMargin=M,
                          topMargin=53, bottomMargin=45, title='TFM项目湿实验方案与完成进度',
                          author='', pageCompression=1)
    frame = Frame(M,45,BW,H-98,leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)
    doc.addPageTemplates(PageTemplate(id='cover',frames=[frame],onPage=exporter.page_chrome))
    doc.build(story)
    cover = PdfReader(COVER)
    assert len(cover.pages) == 1, 'The overview must remain a single page.'
    return cover


def main():
    assert not OUTPUT.exists(), 'Preserve a previous export rather than overwriting it.'
    before_hash = audit.digest(SOURCE.read_bytes())
    original = PdfReader(SOURCE)
    cover = make_cover()
    writer = PdfWriter()
    writer.clone_document_from_reader(original)
    # Keep the first page object so existing outline destinations remain valid.
    # Replace its graphic/text stream and resources, leaving other pages untouched.
    for key in ['/Contents', '/Resources', '/MediaBox']:
        writer.pages[0][NameObject(key)] = cover.pages[0].raw_get(key).clone(writer)
    writer.pages[0].pop('/Annots', None)
    writer.compress_identical_objects(remove_duplicates=False, remove_unreferenced=True)
    with OUTPUT.open('wb') as stream:
        writer.write(stream)
    revised = PdfReader(OUTPUT)
    assert len(revised.pages) == 19
    assert [page.extract_text() for page in revised.pages[1:]] == [page.extract_text() for page in original.pages[1:]]
    assert [page.get_contents().get_data() for page in revised.pages[1:]] == [page.get_contents().get_data() for page in original.pages[1:]]
    assert audit.image_hashes(revised) == audit.image_hashes(original)
    assert audit.links(revised) == audit.links(original)
    assert len(audit.links(revised)) == 5
    inspected, hits = audit.scan_pdf_objects(revised)
    assert not hits, hits
    assert audit.digest(SOURCE.read_bytes()) == before_hash
    assert '第一部分 实验方案' in revised.pages[1].extract_text()
    assert '第二部分 当前完成进度' in revised.pages[10].extract_text()
    result = {'pages': 19, 'embedded_images': 7, 'revised_pages': [1],
              'pages_2_to_19_text_and_graphics_unchanged': True,
              'original_image_bytes_preserved': True, 'local_links': 0,
              'public_links': 5, 'private_path_or_name_hits': hits,
              'serialized_objects_checked': inspected,
              'source_sha256': before_hash, 'output_sha256': audit.digest(OUTPUT.read_bytes())}
    (HERE / '导出核验.json').write_text(json.dumps(result, ensure_ascii=False, indent=2))
    print(json.dumps({'output': str(OUTPUT), **result}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
