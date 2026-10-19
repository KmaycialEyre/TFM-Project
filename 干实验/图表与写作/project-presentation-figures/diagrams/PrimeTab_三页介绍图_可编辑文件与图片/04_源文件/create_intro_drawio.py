"""Create three native draw.io method diagrams and matching vector/raster previews."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
from dataclasses import dataclass, field
import xml.etree.ElementTree as ET
import math, json, zipfile
from PIL import Image, ImageDraw, ImageFont

BASE=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/diagrams/PrimeTab_三页介绍图_可编辑文件与图片')
OUT=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/diagrams/PrimeTab_三页介绍图_可编辑文件与图片/diagrams')
OUT.mkdir(exist_ok=True)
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
    def stage(self,num,x,w,title):
        self.box(f'stage{num}',x,56,34,34,BLUE,BLUE,radius=17)
        self.text(f'num{num}',x,56,34,34,str(num),20,'#FFFFFF',True)
        self.text(f'label{num}',x+47,48,w-47,50,title,27,BLUE,True,'left')
    def footer(self,text):
        self.box('conclusion',55,785,1490,76,'#FFF7F5','#EBD1CE',radius=12)
        self.text('conclusionText',75,797,1450,48,text,29,RED,True)
    def evidence(self,text):
        self.text('evidence',1240,111,305,35,'对应实验：'+text,20,GREY,False,'right')

p1=Page('01 泛化能力｜统一表征','01_跨数据集与跨细胞泛化_统一表征介绍图')
p1.stage(1,65,350,'汇集多来源测量')
p1.stage(2,475,435,'统一为可用的信息')
p1.stage(3,995,550,'同一模型用于多种条件')
p1.evidence('E03')
for i,(title,fill) in enumerate([('文献数据',PALE),('团队实验数据',GREEN),('目标细胞新测量',ORANGE)]):
    y=185+i*163
    p1.card('source'+str(i),65,y,325,128,title,'pegRNA · 实验条件\n实测编辑效率',fill,title_size=26,body_size=20)
    p1.edge('sourceEdge'+str(i),[(390,y+64),(430,y+64),(430,416),(475,416)])
p1.box('schema',475,185,435,480,'#FFFFFF',BORDER)
p1.text('schemaTitle',495,205,395,43,'统一数据记录',29,BLUE,True)
p1.box('sequence',495,267,395,88,LIGHT,BORDER,radius=8)
p1.text('seqTitle',510,273,365,30,'pegRNA 与编辑信息',22,INK,True)
for i,(label,fill,sw) in enumerate([('Spacer','#B8D6F0',135),('PBS','#BBDCB5',83),('RTT','#CFC1DF',128)]):
    xx=516+[0,147,242][i]
    p1.box('seq'+str(i),xx,313,sw,25,fill,fill,4)
    p1.text('seqLabel'+str(i),xx,312,sw,27,label,17)
p1.card('feature',495,377,395,105,'有明确含义的编辑特征','长度 · 编辑位置 · 序列组成 · 结构',PALE,title_size=23,body_size=20)
p1.card('conditions',495,506,395,105,'显式记录实验条件','细胞 · PE体系 · 实验设置',ORANGE,title_size=23,body_size=20)
p1.text('readout',495,620,395,33,'统一字段与效率读出格式',20,GREY)
p1.card('context',995,190,250,116,'相关实测样本','Context',GREEN,title_size=25,body_size=23)
p1.card('model',995,390,250,176,'PrimeTab','编辑特征\n＋上下文样本',PALE,BLUE,title_size=33,body_size=24)
p1.edge('fToModel',[(910,430),(995,430)],source='feature',target='model')
p1.edge('conditionToCtx',[(910,555),(954,555),(954,248),(995,248)],dash=True,source='conditions',target='context')
p1.text('contextChoice',920,590,365,45,'按目标条件组织上下文',19,GREY)
p1.edge('ctxToModel',[(1120,306),(1120,390)],source='context',target='model')
p1.text('outputTitle',1315,210,220,44,'编辑效率预测',26,BLUE,True)
for i,label in enumerate(['目标细胞 A','目标细胞 B','目标数据集']):
    y=282+i*140
    p1.box('output'+str(i),1315,y,220,95,'#FFFFFF',BORDER)
    p1.text('outText'+str(i),1325,y+26,200,42,label,25,INK,True)
    p1.edge('outEdge'+str(i),[(1245,478),(1280,478),(1280,y+47.5),(1315,y+47.5)],source='model',target='output'+str(i))
p1.text('outputNote',1010,677,525,48,'共享编辑特征，在目标条件中应用',22,GREY)
p1.footer('让模型学习可迁移的编辑规律而非数据集身份。')

p2=Page('02 更新成本｜上下文更新','02_低成本数据更新_冻结参数与上下文学习介绍图')
for i,x,w,t in [(1,65,310,'新测量进入样本库'),(2,430,280,'按问题检索'),(3,785,315,'组成上下文'),(4,1175,330,'冻结参数预测')]: p2.stage(i,x,w,t)
p2.evidence('E09 · E10')
p2.box('bank',65,187,300,404,'#FFFFFF',BORDER)
p2.text('bankTitle',80,205,270,43,'持续积累的样本库',25,BLUE,True)
p2.card('history',85,270,260,114,'已有实验数据','特征 ＋ 实测效率',PALE,title_size=24,body_size=20)
p2.card('newData',85,433,260,126,'新增实验数据','特征 ＋ 实测效率',ORANGE,'#D6B28E',title_size=24,body_size=20)
p2.text('plus',185,390,60,36,'＋',30,GREY,True)
p2.card('query',430,200,275,112,'待预测 pegRNA','＋目标实验条件',LIGHT,title_size=24,body_size=21)
p2.card('retrieval',430,402,275,115,'检索相关测量','Retrieval',GREEN,title_size=25,body_size=22)
p2.edge('querySearch',[(568,312),(568,402)],source='query',target='retrieval')
p2.edge('bankSearch',[(365,460),(430,460)],source='bank',target='retrieval')
p2.box('context',785,326,315,270,'#FFFFFF',BLUE,width=2)
p2.text('contextTitle',800,342,285,38,'Context',29,BLUE,True)
p2.text('contextSubtitle',800,387,285,32,'预测时可用的实测示例',20,GREY)
p2.box('tableHeader',805,434,275,39,LIGHT,BORDER,radius=0)
p2.text('tableHeaderText',815,437,255,32,'输入特征      实测效率',20,INK,True)
for i,(label,fill) in enumerate([('已有相关样本',PALE),('已有相关样本',PALE),('新增目标测量',ORANGE)]):
    yy=477+i*35
    p2.box('example'+str(i),805,yy,275,32,fill,fill,radius=0)
    p2.text('exampleText'+str(i),815,yy,255,32,label,20,INK,False,'left')
p2.edge('toCtx',[(705,460),(785,460)],source='retrieval',target='context')
p2.box('model',1175,362,280,260,PALE,BLUE)
p2.text('modelTitle',1187,378,256,44,'PrimeTab',34,BLUE,True)
p2.text('modelBody',1191,430,248,108,'使用当前 Context\n进行预测',24)
p2.box('frozen',1205,574,220,48,'#FFFFFF',BLUE,radius=24)
p2.text('frozenText',1215,580,200,34,'模型参数冻结',23,BLUE,True)
p2.edge('ctxModel',[(1100,460),(1175,460)],source='context',target='model')
p2.edge('queryModel',[(705,256),(1120,256),(1120,400),(1175,400)],source='query',target='model')
p2.text('queryModelLabel',815,215,260,32,'待预测输入',20,GREY)
p2.box('output',1190,662,250,75,GREEN,'#BDCFBA')
p2.text('outputText',1202,680,226,40,'新的编辑效率预测',24,INK,True)
p2.edge('prediction',[(1315,622),(1315,662)],source='model',target='output')
p2.box('updateLane',65,642,1035,95,LIGHT,BORDER)
p2.text('updateLaneText',80,665,1005,46,'新增测量 → 更新样本库 → 更新 Context',27,BLUE,True)
p2.footer('让更新数据替代更新参数实现知识持续积累。')

p3=Page('03 可解释性｜特征扰动','03_生物学可解释性_特征扰动与交叉验证介绍图')
p3.stage(1,65,410,'构造特征扰动')
p3.stage(2,550,280,'同一模型预测')
p3.stage(3,925,615,'比较响应并交叉验证')
p3.evidence('E05 · E06')
p3.box('variants',65,194,400,409,'#FFFFFF',BORDER)
p3.text('variantsTitle',85,207,360,44,'同一输入的两种状态',27,BLUE,True)
p3.text('variantHeader',85,265,360,38,'特征组          原始      扰动后',20,INK,True)
for i,label in enumerate(['编辑几何','局部序列','延伸区组成','热稳定性','终止风险','RNA结构']):
    yy=315+i*43
    p3.box('row'+str(i),85,yy,360,39,ORANGE if i==0 else LIGHT,'none',radius=5)
    p3.text('featureLabel'+str(i),96,yy,146,39,label,21,INK,False,'left')
    p3.text('baseValue'+str(i),260,yy,75,39,'原值',20)
    p3.text('pertValue'+str(i),346,yy,88,39,'替换值' if i==0 else '保持',20,RED if i==0 else GREY,i==0)
p3.text('variantsNote',85,569,360,31,'每次替换一组特征通道',19,GREY)
p3.card('context',550,195,280,101,'Context 固定','使用同一组实测示例',GREEN,title_size=26,body_size=20)
p3.card('model',550,370,280,176,'PrimeTab','原始输入 / 扰动输入',PALE,BLUE,title_size=35,body_size=22)
p3.edge('fixedContext',[(690,296),(690,370)],source='context',target='model')
p3.edge('bothStates',[(465,457),(550,457)],source='variants',target='model')
p3.card('basePred',925,261,246,118,'原始预测','y',LIGHT,title_size=26,body_size=28)
p3.card('newPred',925,452,246,118,'扰动预测','y′',ORANGE,title_size=26,body_size=28)
p3.edge('basePrediction',[(830,420),(875,420),(875,320),(925,320)],source='model',target='basePred')
p3.edge('newPrediction',[(830,492),(875,492),(875,511),(925,511)],source='model',target='newPred')
p3.card('response',1260,335,275,173,'比较预测响应','Δ = y′ − y\n方向 · 幅度',PALE,BLUE,title_size=27,body_size=26)
p3.edge('baseToDiff',[(1171,320),(1210,320),(1210,380),(1260,380)],source='basePred',target='response')
p3.edge('newToDiff',[(1171,511),(1210,511),(1210,465),(1260,465)],source='newPred',target='response')
for id,x,w,title,body,fill in [('single',65,400,'单组特征响应','E05 · 哪类信息影响预测',PALE),('interaction',550,430,'两组特征交互','E05 · 联合变化与单组变化比较',PURPLE),('cross',1065,470,'跨模型交叉验证','E06 · 与 OptiPrime 的响应对应',GREEN)]:
    p3.card(id,x,640,w,106,title,body,fill,title_size=26,body_size=20)
p3.edge('responseToAnalyses',[(1398,508),(1398,611),(265,611)],arrow=False,color='#8C9CAC',width=1.8)
for i,xx in enumerate([265,765,1300]):p3.edge('analysis'+str(i),[(xx,611),(xx,640)],color='#8C9CAC',width=1.8)
p3.footer('让模型预测转化为可分析和可验证的生物学假设。')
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
            else:style=f'text;html=0;whiteSpace=wrap;overflow=hidden;rounded=0;strokeColor=none;fillColor=none;align={n["align"]};verticalAlign=middle;spacing=0;fontFamily=Microsoft YaHei;fontSize={n["size"]};fontColor={n["color"]};fontStyle={1 if n["bold"] else 0};'
            cell=ET.SubElement(root,'mxCell',id=n['id'],value=n.get('text',''),style=style,vertex='1',parent='1')
            ET.SubElement(cell,'mxGeometry',x=str(n['x']),y=str(n['y']),width=str(n['w']),height=str(n['h']),**{'as':'geometry'})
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
save_drawio(OUT/'PrimeTab_三页方法介绍图.drawio',PAGES)
(OUT/'图形布局源数据.json').write_text(json.dumps([p.__dict__ for p in PAGES],ensure_ascii=False,indent=2))
print(OUT.resolve())
