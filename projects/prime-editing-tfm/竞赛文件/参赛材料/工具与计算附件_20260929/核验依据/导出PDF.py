"""Render the two Markdown submissions with embedded CJK fonts."""
from pathlib import Path
import re
from xml.sax.saxutils import escape
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak

BASE=Path(__file__).resolve().parents[1]
pdfmetrics.registerFont(TTFont('CN','/System/Library/Fonts/STHeiti Light.ttc',subfontIndex=0))
pdfmetrics.registerFont(TTFont('CNBold','/System/Library/Fonts/STHeiti Medium.ttc',subfontIndex=0))
pdfmetrics.registerFontFamily('CN',normal='CN',bold='CNBold',italic='CN',boldItalic='CNBold')
INK=colors.HexColor('#192E40')
styles={
 'body':ParagraphStyle('body',fontName='CN',fontSize=10.3,leading=16,spaceAfter=7,textColor=INK,wordWrap='CJK'),
 'h1':ParagraphStyle('h1',fontName='CNBold',fontSize=21,leading=29,spaceAfter=16,textColor=INK,keepWithNext=True),
 'h2':ParagraphStyle('h2',fontName='CNBold',fontSize=14,leading=21,spaceBefore=8,spaceAfter=9,textColor=INK,keepWithNext=True),
 'h3':ParagraphStyle('h3',fontName='CNBold',fontSize=11.3,leading=18,spaceBefore=6,spaceAfter=6,textColor=INK,keepWithNext=True),
 'cell':ParagraphStyle('cell',fontName='CN',fontSize=9.2,leading=13.5,wordWrap='CJK',textColor=INK),
 'code':ParagraphStyle('code',fontName='Courier',fontSize=9,leading=13,spaceBefore=3,spaceAfter=9),
}

def inline(s):
    s=escape(s)
    s=re.sub(r'\[([^\]]+)\]\((https?://[^)]+)\)',r'<link href="\2" color="#235A7A">\1</link>',s)
    s=re.sub(r'\*\*(.+?)\*\*',r'<b>\1</b>',s)
    s=re.sub(r'`([^`]+)`',r'\1',s)
    return s

def widths(rows):
    n=len(rows[0])
    if n==6:return [87,58,57,92,60,60]
    if n==4:return [52,112,69,181]
    if n==3:
        if 'RTT' in rows[0][1]:return [80,196,138]
        if 'Spearman' in rows[0][1]:return [206,104,104]
        return [110,155,149]
    return [190,224]

def render(path):
    story=[]
    lines=path.read_text().splitlines()
    i=0
    while i<len(lines):
        line=lines[i].strip()
        if not line:i+=1;continue
        if line=='<!-- pagebreak -->':story.append(PageBreak());i+=1;continue
        if line.startswith('```'):
            code=[];i+=1
            while i<len(lines) and not lines[i].startswith('```'):
                text=lines[i]
                if re.fullmatch('[ACGT]+',text):code.extend(text[j:j+60] for j in range(0,len(text),60))
                else:code.append(text)
                i+=1
            story.append(Paragraph('<br/>'.join(escape(x) for x in code),styles['code']));i+=1;continue
        if line.startswith('|'):
            rows=[]
            while i<len(lines) and lines[i].strip().startswith('|'):
                cells=[s.strip() for s in lines[i].strip().strip('|').split('|')]
                if not all(re.fullmatch('[: -]+',c) for c in cells):rows.append(cells)
                i+=1
            col=[w*498/414 for w in widths(rows)]
            table=Table([[Paragraph(inline(x),styles['cell']) for x in row] for row in rows],colWidths=col,repeatRows=1,hAlign='LEFT')
            table.setStyle(TableStyle([
                ('BACKGROUND',(0,0),(-1,0),colors.HexColor('#E6EDF2')),
                ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F6F8FA')]),
                ('LINEBELOW',(0,0),(-1,0),0.6,colors.HexColor('#AAB9C5')),
                ('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),
                ('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),4),
                ('BOTTOMPADDING',(0,0),(-1,-1),4),
            ]))
            story.extend([table,Spacer(1,10)]);continue
        kind='body'
        for prefix,name in [('### ','h3'),('## ','h2'),('# ','h1')]:
            if line.startswith(prefix):kind=name;line=line[len(prefix):];break
        story.append(Paragraph(inline(line),styles[kind]));i+=1
    title=path.stem.replace('_',' ')
    def footer(canvas,doc):
        canvas.saveState()
        canvas.setStrokeColor(colors.HexColor('#CBD4DC'));canvas.setLineWidth(.4)
        canvas.line(48,40,A4[0]-48,40)
        canvas.setFont('CN',8);canvas.setFillColor(colors.HexColor('#647787'))
        canvas.drawString(48,27,'PrimeTab  /  '+title)
        canvas.drawRightString(A4[0]-48,27,str(doc.page));canvas.restoreState()
    doc=SimpleDocTemplate(str(path.with_suffix('.pdf')),pagesize=A4,leftMargin=48,rightMargin=48,
                          topMargin=42,bottomMargin=53,title=title,author='PrimeTab',subject='工具与计算分析材料')
    doc.build(story,onFirstPage=footer,onLaterPages=footer)
    print(path.with_suffix('.pdf').name)

for name in ['附件材料1_工具信息.md','附件材料2_计算分析.md']:
    render(BASE/name)
