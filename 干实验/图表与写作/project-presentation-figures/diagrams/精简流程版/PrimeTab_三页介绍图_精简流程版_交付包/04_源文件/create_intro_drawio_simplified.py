"""Create three native draw.io method diagrams and matching vector/raster previews."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
from dataclasses import dataclass, field
import xml.etree.ElementTree as ET
import math, json, zipfile
from PIL import Image, ImageDraw, ImageFont

BASE=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/diagrams/精简流程版/PrimeTab_三页介绍图_精简流程版_交付包')
OUT=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/diagrams/精简流程版/PrimeTab_三页介绍图_精简流程版_交付包/diagrams/精简流程版')
OUT.mkdir(parents=True,exist_ok=True)
W,H=1600,900
BLUE='#0B4788'; INK='#17324D'; LINE='#4B6682'; PALE='#EAF3FC'; GREEN='#EDF5EB'; PURPLE='#F1EDF7'; ORANGE='#FFF0E3'; RED='#B53A36'; LIGHT='#F6F8FA'; BORDER='#C9D6E4'; GREY='#627184'
FONT='/System/Library/Fonts/STHeiti Light.ttc'
BOLD='/System/Library/Fonts/STHeiti Medium.ttc'
if not Path(BOLD).exists(): BOLD=FONT

@dataclass
class Page:
    name:str
    stem:str
    nodes:list=field(default_factory=list)
    edges:list=field(default_factory=list)
    groups:list=field(default_factory=list)
    def box(self,id,x,y,w,h,fill=PALE,stroke=BORDER,radius=14,width=1.5):
        self.nodes.append(dict(id=id,x=x,y=y,w=w,h=h,kind='box',fill=fill,stroke=stroke,radius=radius,width=width))
        return id
    def text(self,id,x,y,w,h,text,size=24,color=INK,bold=False,align='center'):
        self.nodes.append(dict(id=id,x=x,y=y,w=w,h=h,kind='text',text=text,size=size,color=color,bold=bold,align=align))
    def edge(self,id,points,color=LINE,width=2.3,dash=False,arrow=True,source=None,target=None):
        self.edges.append(dict(id=id,points=points,color=color,width=width,dash=dash,arrow=arrow,source=source,target=target))
    def card(self,id,x,y,w,h,title,body,fill=PALE,stroke=BORDER,title_size=27,body_size=21):
        self.box(id,x,y,w,h,fill,stroke)
        self.text(id+'title',x+12,y+15,w-24,44,title,title_size,BLUE,True)
        if body:self.text(id+'body',x+16,y+61,w-32,h-74,body,body_size)
    def group(self,id,x,y,w,h,members):
        self.groups.append(dict(id=id,x=x,y=y,w=w,h=h))
        for n in self.nodes:
            if n['id'] in members:n['parent']=id
    def group_since(self,id,x,y,w,h,start):
        self.group(id,x,y,w,h,[n['id'] for n in self.nodes[start:]])
    def stage(self,num,x,w,title):
        self.box(f'stage{num}',x,56,34,34,BLUE,BLUE,radius=17)
        self.text(f'num{num}',x,56,34,34,str(num),20,'#FFFFFF',True)
        self.text(f'label{num}',x+47,48,w-47,50,title,27,BLUE,True,'left')
    def footer(self,text):
        self.box('conclusion',55,785,1490,76,'#FFF7F5','#EBD1CE',radius=12)
        self.text('conclusionText',75,797,1450,48,text,29,RED,True)
    def evidence(self,text):
        self.text('evidence',1240,111,305,35,'对应实验：'+text,20,GREY,False,'right')


# DIAGRAMS

p1=Page('01 多数据集统一为显式特征表','01_E03_多数据集统一为显式特征表_流程图')
sources=[
    ('数据集 A','靶序列 · pegRNA\n编辑信息 · 实测效率',PALE),
    ('数据集 B','参考序列 · 编辑序列\nPBS / RTT · 实测效率',GREEN),
    ('数据集 C','pegRNA · 细胞条件\n编辑信息 · 实测效率',ORANGE),
]
for i,(title,body,fill) in enumerate(sources):
    y=225+i*180;start=len(p1.nodes)
    p1.card('source'+str(i),60,y,300,140,title,body,fill,title_size=28,body_size=22)
    p1.group_since('sourceGroup'+str(i),60,y,300,140,start)
    p1.edge('sourceEdge'+str(i),[(360,y+70),(410,y+70)],arrow=False,source='source'+str(i))
p1.edge('sourceBus',[(410,295),(410,655)],arrow=False)
p1.edge('mergedData',[(410,475),(460,475)],target='featureBuilder')

start=len(p1.nodes)
p1.box('featureBuilder',460,225,330,500,'#FFFFFF',BORDER)
p1.text('featureBuilderTitle',480,243,290,45,'统一字段与特征构建',27,BLUE,True)
p1.box('canonical',480,312,290,138,LIGHT,BORDER,radius=10)
p1.text('canonicalTitle',490,323,270,36,'统一序列与编辑信息',23,BLUE,True)
for i,(x,w,label,fill) in enumerate([(495,113,'Spacer','#B8D6F0'),(619,62,'PBS','#BBDCB5'),(692,63,'RTT','#CFC1DF')]):
    p1.box('sequence'+str(i),x,371,w,29,fill,fill,radius=4)
    p1.text('sequenceText'+str(i),x,371,w,29,label,19)
p1.text('canonicalFields',490,409,270,31,'编辑位置 · 实测效率',22)
p1.box('featureExtraction',480,475,290,227,PALE,BORDER,radius=10)
p1.text('featureExtractionTitle',490,487,270,39,'提取显式特征',25,BLUE,True)
for i,label in enumerate(['长度','编辑位置','序列组成','GC含量','热稳定性','RNA结构']):
    x=490+(i%2)*140;y=540+(i//2)*50
    p1.box('featureChip'+str(i),x,y,130,40,'#FFFFFF',BORDER,radius=6)
    p1.text('featureChipText'+str(i),x+3,y,124,40,label,22)
p1.group_since('builderGroup',460,225,330,500,start)
p1.edge('canonicalToFeatures',[(625,450),(625,475)],source='canonical',target='featureExtraction')
p1.edge('featuresToTable',[(790,475),(890,475)],source='featureBuilder',target='featureTable')

start=len(p1.nodes)
p1.box('featureTable',890,225,650,500,'#FFFFFF',BLUE,width=2)
p1.text('featureTableTitle',910,243,610,45,'统一显式特征表',29,BLUE,True)
widths=[78,86,86,86,86,86,102];xx=910
for i,(w,title) in enumerate(zip([78,430,102],['样本','显式特征','实测效率'])):
    p1.box('tableBand'+str(i),xx,305,w,36,LIGHT if i==0 else PALE if i==1 else GREEN,BORDER,radius=0,width=1)
    p1.text('tableBandText'+str(i),xx+3,305,w-6,36,title,21 if i!=2 else 20,BLUE,True)
    xx+=w
headers=['ID','PBS\n长度','RTT\n长度','编辑\n位置','GC\n含量','RNA\n结构','效率']
xx=910
for j,(w,label) in enumerate(zip(widths,headers)):
    p1.box('column'+str(j),xx,341,w,60,LIGHT,BORDER,radius=0,width=1)
    p1.text('columnText'+str(j),xx+3,341,w-6,60,label,21,INK,True)
    xx+=w
for i in range(6):
    xx=910;y=401+i*50
    for j,w in enumerate(widths):
        fill=sources[i//2][2] if j==0 else '#F8FBFE' if j<6 else '#F4F9F2'
        p1.box(f'data{i}_{j}',xx,y,w,50,fill,BORDER,radius=0,width=1)
        label='ABC'[i//2]+'-'+str(i%2+1) if j==0 else '…'
        p1.text(f'dataText{i}_{j}',xx+3,y,w-6,50,label,23,INK,j==0)
        xx+=w
p1.group_since('tableGroup',890,225,650,500,start)

p2=Page('02 冻结参数与上下文更新','02_E09_E10_冻结参数与上下文更新_流程图')
start=len(p2.nodes)
p2.box('bank',60,315,290,330,'#FFFFFF',BORDER)
p2.text('bankTitle',80,330,250,42,'实验样本库',27,BLUE,True)
p2.card('history',80,389,250,101,'已有测量','特征 ＋ 实测效率',PALE,title_size=25,body_size=20)
p2.card('newData',80,519,250,101,'新增测量','特征 ＋ 实测效率',ORANGE,title_size=25,body_size=20)
p2.group_since('bankGroup',60,315,290,330,start)

start=len(p2.nodes)
p2.box('query',430,175,200,115,LIGHT,BORDER)
p2.text('queryTitle',442,188,176,88,'待预测\npegRNA',26,BLUE,True)
p2.group_since('queryGroup',430,175,200,115,start)
start=len(p2.nodes)
p2.card('retrieval',430,395,200,170,'检索相关样本','Retrieval',GREEN,title_size=25,body_size=24)
p2.group_since('retrievalGroup',430,395,200,170,start)

start=len(p2.nodes)
p2.box('context',710,325,290,310,'#FFFFFF',BLUE,width=2)
p2.text('contextTitle',730,342,250,42,'Context',30,BLUE,True)
for j,(x,w,label) in enumerate([(730,102,'样本'),(832,68,'特征'),(900,80,'效率')]):
    p2.box('ctxHeader'+str(j),x,408,w,44,LIGHT,BORDER,radius=0,width=1)
    p2.text('ctxHeaderText'+str(j),x+3,408,w-6,44,label,20,INK,True)
for i,(label,fill) in enumerate([('已有样本',PALE),('已有样本',PALE),('新增样本',ORANGE)]):
    y=452+i*48
    for j,(x,w,txt) in enumerate([(730,102,label),(832,68,'…'),(900,80,'…')]):
        p2.box(f'ctxData{i}_{j}',x,y,w,48,fill,BORDER,radius=0,width=1)
        p2.text(f'ctxDataText{i}_{j}',x+3,y,w-6,48,txt,20)
p2.group_since('contextGroup',710,325,290,310,start)

start=len(p2.nodes)
p2.card('model',1080,395,230,170,'PrimeTab','参数冻结',PALE,BLUE,title_size=34,body_size=26)
p2.group_since('modelGroup',1080,395,230,170,start)
start=len(p2.nodes)
p2.box('output',1390,425,150,110,GREEN,BORDER)
p2.text('outputText',1400,437,130,86,'编辑效率\n预测',25,BLUE,True)
p2.group_since('outputGroup',1390,425,150,110,start)
p2.edge('bankToSearch',[(350,480),(430,480)],source='bank',target='retrieval')
p2.edge('queryToSearch',[(530,290),(530,395)],source='query',target='retrieval')
p2.edge('searchToContext',[(630,480),(710,480)],source='retrieval',target='context')
p2.edge('contextToModel',[(1000,480),(1080,480)],source='context',target='model')
p2.edge('queryToModel',[(630,232.5),(1195,232.5),(1195,395)],source='query',target='model')
p2.edge('modelToOutput',[(1310,480),(1390,480)],source='model',target='output')

p3=Page('03 特征扰动与预测响应比较','03_E05_E06_特征扰动至预测响应比较_流程图')
start=len(p3.nodes)
p3.box('variants',60,235,410,500,'#FFFFFF',BORDER)
p3.text('variantsTitle',80,253,370,43,'原始与扰动输入',28,BLUE,True)
for j,(x,w,label) in enumerate([(80,167,'特征组'),(247,96,'原始'),(343,107,'扰动后')]):
    p3.box('variantHeader'+str(j),x,321,w,52,LIGHT,BORDER,radius=0,width=1)
    p3.text('variantHeaderText'+str(j),x+3,321,w-6,52,label,22,INK,True)
for i,label in enumerate(['编辑几何','局部序列','延伸区组成','热稳定性','终止风险','RNA结构']):
    y=373+i*54;fill=ORANGE if i==0 else '#F8FAFC'
    for j,(x,w,txt) in enumerate([(80,167,label),(247,96,'原值'),(343,107,'替换值' if i==0 else '保持')]):
        p3.box(f'var{i}_{j}',x,y,w,54,fill,BORDER,radius=0,width=1)
        p3.text(f'varText{i}_{j}',x+6,y,w-12,54,txt,22,RED if i==0 and j==2 else INK,i==0 and j==2,'left' if j==0 else 'center')
p3.group_since('variantGroup',60,235,410,500,start)
start=len(p3.nodes)
p3.box('context',570,215,260,115,GREEN,BORDER)
p3.text('contextText',582,228,236,87,'同一 Context\n保持固定',25,BLUE,True)
p3.group_since('fixedContextGroup',570,215,260,115,start)
start=len(p3.nodes)
p3.card('model',570,395,260,180,'PrimeTab','原始 / 扰动输入',PALE,BLUE,title_size=35,body_size=24)
p3.group_since('modelGroup',570,395,260,180,start)
for id,y,title,body,fill in [('basePred',310,'原始预测','y',LIGHT),('newPred',540,'扰动预测','y′',ORANGE)]:
    start=len(p3.nodes)
    p3.card(id,930,y,230,120,title,body,fill,title_size=27,body_size=29)
    p3.group_since(id+'Group',930,y,230,120,start)
start=len(p3.nodes)
p3.card('response',1260,395,280,180,'比较预测响应','Δ = y′ − y\n方向 · 幅度',PALE,BLUE,title_size=28,body_size=26)
p3.group_since('responseGroup',1260,395,280,180,start)
p3.edge('inputToModel',[(470,485),(570,485)],source='variants',target='model')
p3.edge('contextToModel',[(700,330),(700,395)],source='context',target='model')
p3.edge('modelToOriginal',[(830,445),(880,445),(880,370),(930,370)],source='model',target='basePred')
p3.edge('modelToPerturbed',[(830,525),(880,525),(880,600),(930,600)],source='model',target='newPred')
p3.edge('originalToResponse',[(1160,370),(1210,370),(1210,445),(1260,445)],source='basePred',target='response')
p3.edge('perturbedToResponse',[(1160,600),(1210,600),(1210,525),(1260,525)],source='newPred',target='response')

PAGES=[p1,p2,p3]

# Preview and draw.io are generated from exactly the same geometry and text.
def font(size,bold=False,scale=1):return ImageFont.truetype(BOLD if bold else FONT,round(size*scale))
def metrics(node):
    f=font(node['size'],node['bold'])
    for line in node['text'].splitlines():
        assert f.getlength(line)<=node['w']-2,(node['id'],line,f.getlength(line),node['w'])
    assert len(node['text'].splitlines())*node['size']*1.35 <= node['h']+8,(node['id'],'height')
def render_svg(page):
    root=ET.Element('svg',{'xmlns':'http://www.w3.org/2000/svg','width':str(W),'height':str(H),'viewBox':f'0 0 {W} {H}'})
    ET.SubElement(root,'rect',x='0',y='0',width=str(W),height=str(H),fill='white')
    for n in page.nodes:
        if n['kind']=='box':ET.SubElement(root,'rect',x=str(n['x']),y=str(n['y']),width=str(n['w']),height=str(n['h']),rx=str(n['radius']),fill=n['fill'],stroke=n['stroke'],**{'stroke-width':str(n['width'])})
    for e in page.edges:
        points=' '.join(f'{x},{y}' for x,y in e['points'])
        attrs={'points':points,'fill':'none','stroke':e['color'],'stroke-width':str(e['width']),'stroke-linejoin':'round'}
        if e['dash']:attrs['stroke-dasharray']='7 5'
        ET.SubElement(root,'polyline',attrs)
        if e['arrow']:
            a,b=e['points'][-2:];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);u,v=dx/length,dy/length
            coords=[b,(b[0]-10*u+4.5*v,b[1]-10*v-4.5*u),(b[0]-10*u-4.5*v,b[1]-10*v+4.5*u)]
            ET.SubElement(root,'polygon',points=' '.join(f'{x},{y}' for x,y in coords),fill=e['color'])
    for n in page.nodes:
        if n['kind']!='text':continue
        metrics(n)
        lines=n['text'].splitlines();lh=n['size']*1.35
        anchor={'left':'start','right':'end','center':'middle'}[n['align']]
        x=n['x']+(0 if n['align']=='left' else n['w'] if n['align']=='right' else n['w']/2)
        y=n['y']+n['h']/2-(len(lines)-1)*lh/2
        t=ET.SubElement(root,'text',x=str(x),y=str(y),fill=n['color'],**{'font-family':'Arial, Microsoft YaHei, Heiti SC, sans-serif','font-size':str(n['size']),'font-weight':'700' if n['bold'] else '400','text-anchor':anchor,'dominant-baseline':'central'})
        for i,line in enumerate(lines):ET.SubElement(t,'tspan',x=str(x),y=str(y+i*lh)).text=line
    ET.ElementTree(root).write(OUT/(page.stem+'.svg'),encoding='utf-8',xml_declaration=True)
def render_png(page,scale=2):
    im=Image.new('RGB',(W*scale,H*scale),'white');d=ImageDraw.Draw(im)
    for n in page.nodes:
        if n['kind']=='box':d.rounded_rectangle([n['x']*scale,n['y']*scale,(n['x']+n['w'])*scale,(n['y']+n['h'])*scale],radius=n['radius']*scale,fill=n['fill'],outline=None if n['stroke']=='none' else n['stroke'],width=round(n['width']*scale))
    for e in page.edges:
        pts=[(x*scale,y*scale) for x,y in e['points']]
        if not e['dash']:d.line(pts,fill=e['color'],width=round(e['width']*scale),joint='curve')
        else:
            for a,b in zip(pts,pts[1:]):
                length=math.dist(a,b)
                for start in range(0,round(length),12*scale):
                    end=min(start+7*scale,length)
                    d.line([(a[0]+(b[0]-a[0])*start/length,a[1]+(b[1]-a[1])*start/length),(a[0]+(b[0]-a[0])*end/length,a[1]+(b[1]-a[1])*end/length)],fill=e['color'],width=round(e['width']*scale))
        if e['arrow']:
            a,b=pts[-2:];dx,dy=b[0]-a[0],b[1]-a[1];length=math.hypot(dx,dy);u,v=dx/length,dy/length
            d.polygon([b,(b[0]-10*scale*u+4.5*scale*v,b[1]-10*scale*v-4.5*scale*u),(b[0]-10*scale*u-4.5*scale*v,b[1]-10*scale*v+4.5*scale*u)],fill=e['color'])
    for n in page.nodes:
        if n['kind']!='text':continue
        lines=n['text'].splitlines();lh=n['size']*1.35*scale;f=font(n['size'],n['bold'],scale)
        x=(n['x']+(0 if n['align']=='left' else n['w'] if n['align']=='right' else n['w']/2))*scale
        y=(n['y']+n['h']/2)*scale-(len(lines)-1)*lh/2
        for i,line in enumerate(lines):d.text((x,y+i*lh),line,font=f,fill=n['color'],anchor={'left':'lm','right':'rm','center':'mm'}[n['align']])
    im.save(OUT/(page.stem+'.png'),dpi=(240,240))
    im.resize((1600,900)).save(OUT/(page.stem+'_预览.png'))

def mx_page(page):
    diagram=ET.Element('diagram',{'id':page.stem,'name':page.name})
    model=ET.SubElement(diagram,'mxGraphModel',{'dx':'1600','dy':'900','grid':'1','gridSize':'10','guides':'1','tooltips':'1','connect':'1','arrows':'1','fold':'1','page':'1','pageScale':'1','pageWidth':str(W),'pageHeight':str(H),'math':'0','shadow':'0'})
    root=ET.SubElement(model,'root');ET.SubElement(root,'mxCell',id='0');ET.SubElement(root,'mxCell',id='1',parent='0')
    for group in page.groups:
        cell=ET.SubElement(root,'mxCell',id=group['id'],value='',style='group',vertex='1',connectable='0',parent='1')
        ET.SubElement(cell,'mxGeometry',x=str(group['x']),y=str(group['y']),width=str(group['w']),height=str(group['h']),**{'as':'geometry'})
    groups={g['id']:g for g in page.groups}
    # Put background boxes below connectors and labels, matching the previews.
    for kind in ['box','edge','text']:
        elements=page.edges if kind=='edge' else [n for n in page.nodes if n['kind']==kind]
        for n in elements:
            if kind=='edge':
                style=f'edgeStyle=none;rounded=0;html=0;strokeColor={n["color"]};strokeWidth={n["width"]};endArrow={"block" if n["arrow"] else "none"};endFill=1;'
                if n['dash']:style+='dashed=1;dashPattern=7 5;'
                attrs={}
                boxes={b['id']:b for b in page.nodes if b['kind']=='box'}
                for role,pos,prefix in [('source',n['points'][0],'exit'),('target',n['points'][-1],'entry')]:
                    nodeid=n.get(role)
                    if nodeid:
                        b=boxes[nodeid];attrs[role]=nodeid
                        style+=f'{prefix}X={(pos[0]-b["x"])/b["w"]};{prefix}Y={(pos[1]-b["y"])/b["h"]};{prefix}Perimeter=0;'
                cell=ET.SubElement(root,'mxCell',id=n['id'],value='',style=style,edge='1',parent='1',**attrs)
                geo=ET.SubElement(cell,'mxGeometry',relative='1',as_='geometry');geo.attrib['as']=geo.attrib.pop('as_')
                pts=n['points']
                ET.SubElement(geo,'mxPoint',x=str(pts[0][0]),y=str(pts[0][1]),**{'as':'sourcePoint'})
                ET.SubElement(geo,'mxPoint',x=str(pts[-1][0]),y=str(pts[-1][1]),**{'as':'targetPoint'})
                if len(pts)>2:
                    arr=ET.SubElement(geo,'Array',**{'as':'points'})
                    for x,y in pts[1:-1]:ET.SubElement(arr,'mxPoint',x=str(x),y=str(y))
                continue
            if kind=='box':style=f'rounded={1 if n["radius"] else 0};absoluteArcSize=1;arcSize={n["radius"]*2};whiteSpace=wrap;html=0;fillColor={n["fill"]};strokeColor={n["stroke"]};strokeWidth={n["width"]};'
            else:style=f'text;html=0;whiteSpace=wrap;overflow=hidden;rounded=0;strokeColor=none;fillColor=none;align={n["align"]};verticalAlign=middle;spacing=0;fontFamily=Heiti SC;fontSize={n["size"]};fontColor={n["color"]};fontStyle={1 if n["bold"] else 0};'
            parent=n.get('parent','1');group=groups.get(parent)
            x=n['x']-(group['x'] if group else 0);y=n['y']-(group['y'] if group else 0)
            cell=ET.SubElement(root,'mxCell',id=n['id'],value=n.get('text',''),style=style,vertex='1',parent=parent)
            ET.SubElement(cell,'mxGeometry',x=str(x),y=str(y),width=str(n['w']),height=str(n['h']),**{'as':'geometry'})
    return diagram

def save_drawio(path,pages):
    root=ET.Element('mxfile',{'host':'app.diagrams.net','type':'device','version':'24.7.17','compressed':'false'})
    for p in pages:root.append(mx_page(p))
    ET.indent(root)
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)
    test=ET.parse(path).getroot();assert len(test.findall('diagram'))==len(pages)
    for diagram in test.findall('diagram'):
        cells=diagram.findall('./mxGraphModel/root/mxCell');ids=[c.get('id') for c in cells];assert len(ids)==len(set(ids))
        for c in cells:
            if c.get('edge')=='1':assert c.find('mxGeometry') is not None
            if c.get('vertex')=='1':
                g=c.find('mxGeometry');assert float(g.get('x'))>=0 and float(g.get('y'))>=0
                assert float(g.get('x'))+float(g.get('width'))<=W and float(g.get('y'))+float(g.get('height'))<=H

for page in PAGES:
    save_drawio(OUT/(page.stem+'.drawio'),[page]);render_svg(page);render_png(page)
save_drawio(OUT/'PrimeTab_三页方法介绍图_精简流程版.drawio',PAGES)
(OUT/'图形布局源数据.json').write_text(json.dumps([p.__dict__ for p in PAGES],ensure_ascii=False,indent=2))

notes='''PrimeTab 三页方法介绍图｜精简流程版

优先打开 PrimeTab_三页方法介绍图_精简流程版.drawio。文件含三个页面，另提供独立单页文件。
文字、方块和箭头可编辑；每个主要模块已将文字和形状组合，可整体移动。使用 draw.io 的取消组合功能可分别编辑对象。
PNG 为 3200 × 1800，预览 PNG 为 1600 × 900。SVG 为矢量图。画布比例 16:9。

修改内容
1. 全部去掉流程图之外的顶部步骤、实验编号、说明及底部总结条；统一模块间距、连线粗细和水平/垂直对齐。
2. E03 只保留多数据集 → 统一字段与特征构建 → 统一显式特征表，展开序列字段和具体特征，移除模型应用部分。
3. E09/E10 保留样本库 → 检索 → Context → 参数冻结的 PrimeTab → 效率预测，并保留待预测 pegRNA 的输入路径。
4. E05/E06 保留原始/扰动输入 → 固定 Context 下的 PrimeTab → 原始/扰动预测 → 比较预测响应，移除后续分析模块。

图示口径
E03 中 A/B/C 表示多来源数据的示意；表格省略号表示各条记录的特征值和实测值，不表示本轮新增实验数字。样本 ID 用于示意行的来源，不作为预测特征。
E03 的实际数值输入配置为 F1_sequence_v1；图中列名是该表格的代表性字段，并非完整字段清单。
E05 的输入表以替换编辑几何特征组为例，其余特征组保持固定。保持同一 Context 后比较 Δ = y′ − y。

依据
原内容稿：/Users/kmaycial/Downloads/1.rtf
E03：干实验/预测与排序/hek293t_cross_cell_adaptation/pipeline/schema.py
特征注册：code/configs/prime-editing/feature_registry_v1.yaml
E05：干实验/可解释性/tabpfn_feature_mechanism/README.md
实验编号：项目文档/研究规划/研究记录/GitHub各分支实验总结-20260917.md

生成脚本：干实验/图表与写作/project-presentation-figures/scripts/create_intro_drawio_simplified.py
本版保存到独立的“精简流程版”目录，保留上一版文件。
'''
(OUT/'使用说明.txt').write_text(notes)

archive=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/diagrams/精简流程版/PrimeTab_三页介绍图_精简流程版_交付包/diagrams/精简流程版/PrimeTab_三页介绍图_精简流程版_交付包.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.write(OUT/'使用说明.txt','使用说明.txt')
    for path in sorted(OUT.glob('*.drawio')):z.write(path,'01_可编辑drawio/'+path.name)
    for path in sorted(OUT.glob('*.png')):z.write(path,'02_PNG图片/'+path.name)
    for path in sorted(OUT.glob('*.svg')):z.write(path,'03_SVG矢量图/'+path.name)
    z.write(OUT/'图形布局源数据.json','04_源文件/图形布局源数据.json')
    z.write(Path(__file__),'04_源文件/'+Path(__file__).name)
with zipfile.ZipFile(archive) as z:assert z.testzip() is None
print(OUT.resolve())
