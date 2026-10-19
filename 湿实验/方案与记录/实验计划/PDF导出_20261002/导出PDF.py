"""Export the current Markdown report with embedded images and embedded CJK fonts."""
from pathlib import Path
from xml.sax.saxutils import escape
from urllib.parse import unquote
import hashlib
import json
import re

from PIL import Image as PILImage
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.platypus import (
    BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, PageBreak,
    Table, TableStyle, Image, KeepTogether,
)
from pypdf import PdfReader

WORK = Path(__file__).resolve().parent
BASE = WORK.parent
SOURCE = BASE/'TFM_湿实验方案与完成进度_20261002_图文版.md'
OUTPUT = BASE/'TFM_湿实验方案与完成进度_20261002_图文版.pdf'
FONTS = Path('/Applications/Microsoft PowerPoint.app/Contents/Resources/DFonts')
pdfmetrics.registerFont(TTFont('ReportCJK', str(FONTS/'msyh.ttc'), subfontIndex=0))
pdfmetrics.registerFont(TTFont('ReportCJK-Bold', str(FONTS/'msyhbd.ttc'), subfontIndex=0))
pdfmetrics.registerFontFamily('ReportCJK',normal='ReportCJK',bold='ReportCJK-Bold',
                             italic='ReportCJK',boldItalic='ReportCJK-Bold')
INK = colors.HexColor('#202A35')
BLUE = colors.HexColor('#284C6D')
WIDTH, HEIGHT = A4
MARGIN = 52
BODY_WIDTH = WIDTH-2*MARGIN
STYLES = {}


def style(name, **overrides):
    settings = dict(fontName='ReportCJK',fontSize=10,leading=16,textColor=INK,
                    spaceAfter=6,wordWrap='CJK',splitLongWords=True,allowWidows=0,allowOrphans=0)
    settings.update(overrides)
    STYLES[name]=ParagraphStyle(name,**settings)


style('body')
style('title',fontName='ReportCJK-Bold',fontSize=21,leading=31,spaceAfter=14,keepWithNext=True)
style('part',fontName='ReportCJK-Bold',fontSize=17,leading=25,spaceAfter=13,keepWithNext=True)
style('section',fontName='ReportCJK-Bold',fontSize=13,leading=20,spaceBefore=13,spaceAfter=8,keepWithNext=True)
style('subsection',fontName='ReportCJK-Bold',fontSize=11,leading=18,spaceBefore=9,spaceAfter=6,keepWithNext=True)
style('protocol',fontName='ReportCJK-Bold',fontSize=10,leading=16,spaceBefore=5,spaceAfter=5,keepWithNext=True,textColor=BLUE)
style('list',leftIndent=10,firstLineIndent=-10,leading=15,spaceAfter=3)
style('table',fontSize=8.7,leading=13,spaceAfter=0)
style('tablehead',fontName='ReportCJK-Bold',fontSize=8.7,leading=13,spaceAfter=0)
style('caption',fontSize=9,leading=14,spaceBefore=5,spaceAfter=10)


def clean(text):
    return re.sub('[\u2010\u2011\u2012\u2013\u2014]', '-', text)


def inline(text):
    pieces=re.split(r'(\*\*.+?\*\*|`[^`]+`|\[[^\]]+\]\([^)]+\))',clean(text))
    out=[]
    for item in pieces:
        if item.startswith('**') and item.endswith('**'):
            out.append('<b>'+inline(item[2:-2])+'</b>')
        elif item.startswith('`') and item.endswith('`'):
            out.append(escape(item[1:-1]))
        elif re.fullmatch(r'\[[^\]]+\]\([^)]+\)',item):
            match=re.fullmatch(r'\[([^\]]+)\]\(([^)]+)\)',item)
            title,target=match.groups()
            if not target.startswith(('https://','http://')):
                target=(SOURCE.parent/unquote(target)).resolve().as_uri()
            out.append('<a href="'+escape(target,{'"':'&quot;'})+'" color="#284C6D">'+escape(title)+'</a>')
        else:
            out.append(escape(item))
    return ''.join(out).replace('₂','<sub>2</sub>')


def para(text,kind='body'):
    return Paragraph(inline(text),STYLES[kind])


class ReportDoc(BaseDocTemplate):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs)
        self.locations=[]

    def afterFlowable(self,flowable):
        if isinstance(flowable,Paragraph):
            value=flowable.getPlainText()
            if flowable.style.name in ['title','part','section','subsection']:
                key='section_'+str(len(self.locations))
                self.canv.bookmarkPage(key)
                level={'title':0,'part':0,'section':1,'subsection':2}[flowable.style.name]
                # Overview is a section before the first part; the title creates its parent.
                self.canv.addOutlineEntry(value,key,level=level,closed=False)
                self.locations.append(dict(heading=value,page=self.page))


def page_chrome(c,doc):
    c.saveState()
    c.setFont('ReportCJK',8)
    c.setFillColor(colors.HexColor('#76818B'))
    c.drawString(MARGIN,HEIGHT-31,'TFM  |  湿实验方案与完成进度')
    c.setStrokeColor(colors.HexColor('#D9DFE4'))
    c.line(MARGIN,HEIGHT-38,WIDTH-MARGIN,HEIGHT-38)
    c.drawRightString(WIDTH-MARGIN,28,str(doc.page))
    c.restoreState()


def make_table(lines):
    rows=[[cell.strip() for cell in line.strip().strip('|').split('|')] for line in lines]
    rows=[r for r in rows if not all(re.fullmatch(r':?-+:?',cell) for cell in r)]
    n=len(rows[0])
    assert all(len(row)==n for row in rows)
    if n==2:
        ratios=[.28,.72]
    elif n==3:
        if '已完成工作' in rows[0]:ratios=[.16,.2,.64]
        elif '当前观察' in rows[0]:ratios=[.13,.47,.4]
        else:ratios=[.28,.36,.36]
    elif n==4:
        ratios=[.15,.21,.31,.33] if '对后续工作的帮助' in rows[0] else [.2,.27,.29,.24]
    else:
        ratios=[1/n]*n
    content=[[para(cell,'tablehead' if i==0 else 'table') for cell in row] for i,row in enumerate(rows)]
    table=Table(content,colWidths=[BODY_WIDTH*r for r in ratios],repeatRows=1,hAlign='LEFT')
    table.setStyle(TableStyle([
        ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#EDF2F6')),
        ('LINEBELOW',(0,0),(-1,0),.7,colors.HexColor('#9CABB7')),
        ('LINEBELOW',(0,1),(-1,-1),.35,colors.HexColor('#DBE1E6')),
        ('VALIGN',(0,0),(-1,-1),'TOP'),
        ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),
        ('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),6),
    ]))
    return table


def main():
    text=SOURCE.read_text()
    lines=text.splitlines()
    story=[]
    images=[]
    i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:
            i+=1
            continue
        heading=re.match(r'^(#{1,4})\s+(.+)$',line)
        if heading:
            level,title=len(heading[1]),heading[2]
            if level==2 and title.startswith(('第一部分','第二部分')):
                story.append(PageBreak())
            kind={1:'title',2:'part' if title.startswith(('第一部分','第二部分')) else 'section',3:'section',4:'subsection'}[level]
            story.append(para(title,kind))
            i+=1
            continue
        if line.startswith('|'):
            block=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                block.append(lines[i]);i+=1
            story.extend([KeepTogether([make_table(block)]),Spacer(1,9)])
            continue
        image=re.fullmatch(r'!\[([^\]]*)\]\(([^)]+)\)',line)
        if image:
            path=(SOURCE.parent/unquote(image[2])).resolve()
            assert path.exists(),path
            with PILImage.open(path) as picture:
                w,h=picture.size
            j=i+1
            while j<len(lines) and not lines[j].strip():j+=1
            assert lines[j].startswith('**图'), 'Every report figure must have a caption.'
            caption=para(lines[j].strip(),'caption')
            caption_h=caption.wrap(BODY_WIDTH,700)[1]
            scale=min(BODY_WIDTH/w,(HEIGHT-130-caption_h)/h)
            figure=Image(str(path),width=w*scale,height=h*scale)
            figure.hAlign='CENTER'
            story.append(KeepTogether([Spacer(1,7),figure,caption]))
            images.append(dict(path=str(path),sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               display_width_pt=w*scale,display_height_pt=h*scale,caption=lines[j]))
            i=j+1
            continue
        if line=='**Protocol**':
            story.append(para('Protocol','protocol'));i+=1;continue
        if re.match(r'^(\d+|[a-d])\.\s',line):
            story.append(para(line,'list'));i+=1;continue
        block=[line]
        i+=1
        while i<len(lines) and lines[i].strip() and not re.match(r'^(#|\||!\[|\d+\.\s|[a-d]\.\s)',lines[i].strip()):
            block.append(lines[i].strip());i+=1
        story.append(para(' '.join(block)))
    doc=ReportDoc(str(OUTPUT),pagesize=A4,leftMargin=MARGIN,rightMargin=MARGIN,
                  topMargin=53,bottomMargin=45,title='TFM项目湿实验方案与完成进度',
                  author='',pageCompression=1)
    doc.addPageTemplates(PageTemplate(id='report',frames=[Frame(MARGIN,45,BODY_WIDTH,HEIGHT-98,
        leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=page_chrome))
    doc.build(story)
    reader=PdfReader(OUTPUT)
    extracted='\n'.join(p.extract_text() or '' for p in reader.pages)
    assert extracted.count('Protocol')==22
    assert len(images)==7
    for number in range(1,8):assert f'图{number}' in extracted
    assert '第一板' not in extracted
    audit=dict(source=str(SOURCE),source_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
               output=str(OUTPUT),pages=len(reader.pages),images=images,headings=doc.locations,
               Protocol_count=extracted.count('Protocol'),embedded_image_count=sum(len(p.images) for p in reader.pages))
    (WORK/'导出核验.json').write_text(json.dumps(audit,ensure_ascii=False,indent=2))
    print(json.dumps(dict(output=str(OUTPUT),pages=len(reader.pages),images=len(images),
        embedded_images=audit['embedded_image_count'],bytes=OUTPUT.stat().st_size),ensure_ascii=False))


if __name__=='__main__':
    main()
