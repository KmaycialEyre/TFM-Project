"""Calculate exploratory comparisons and render separate annotated figure copies."""

from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import csv, json, itertools, shutil, zipfile, hashlib, os
os.environ.setdefault('MPLCONFIGDIR','/private/tmp/tfm-presentation-matplotlib')
os.environ.setdefault('XDG_CACHE_HOME','/private/tmp/tfm-presentation-cache')
import numpy as np
import pandas as pd
from scipy import stats
import scipy
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from PIL import Image
HERE=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures')
PROJECT=REPOSITORY_ROOT
OUT=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/统计标注版_文献样式')
OUT.mkdir(exist_ok=True)
R=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/results')
MODEL='tabpfn3_policy_per_query_ctx1000'
MODELS=['xgboost','deepprime','pridict2_74bp','mlp','oped']
NAMES=['XGBoost','DeepPrime','PRIDICT2','MLP','OPED']
records=[]
def add(family,figure,comparison,method,n,statistic,p,effect=None,note=''):
    row=dict(family=family,figure=figure,comparison=comparison,method=method,n=n,statistic=float(statistic),p_raw=float(p),effect=effect,note=note)
    records.append(row);return row

def holm(ps):
    p=np.asarray(ps);order=np.argsort(p);q=np.empty(len(p));q[order]=np.minimum(1,np.maximum.accumulate(p[order]*np.arange(len(p),0,-1)));return q

def stars(p):
    return '***' if p<.001 else '**' if p<.01 else '*' if p<.05 else ''

# The plotted G1 average gives each of eight benchmark conditions equal weight.
cells=pd.read_csv(R/'G2_cell_metrics.csv')
pivot=cells[cells.cell!='HepG2'].pivot(index='cell',columns='model',values='spearman')
assert len(pivot)==8
for model,name in zip(MODELS,NAMES):
    d=(pivot[MODEL]-pivot[model]).to_numpy()
    test=stats.wilcoxon(d,alternative='two-sided',method='exact')
    add('E03_overall_5','G1',name,'Exact paired Wilcoxon, two-sided',8,test.statistic,test.pvalue,float(d.mean()),'Unit: benchmark condition after averaging 5 seeds; fixed benchmark inference.')
pivot.to_csv(OUT/'E03_八个条件配对数据.csv')
# Secondary repeat-level comparisons, including every baseline and condition.
rawpath=(REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation/reports/formal_v1/main_experiment/per_run_metrics.csv')
raw=pd.read_csv(rawpath)
for cell,sub in raw.groupby('cell'):
    p=sub.pivot(index='seed',columns='model',values='spearman')
    for model,name in zip(MODELS,NAMES):
        d=(p[MODEL]-p[model]).to_numpy();test=stats.wilcoxon(d,method='exact')
        add('E03_by_cell_45','G2',cell+' / '+name,'Exact paired Wilcoxon, two-sided',5,test.statistic,test.pvalue,float(d.mean()))
for cell,sub in pd.read_csv(R/'G4_repeat_comparisons.csv').groupby('cell'):
    d=sub.improvement.to_numpy();test=stats.wilcoxon(d,method='exact')
    add('E03_repeat_9','G4',cell,'Exact paired Wilcoxon against zero, two-sided',5,test.statistic,test.pvalue,float(d.mean()))
# Pre-existing complete ordered curve, with seed as a block. No best interval search.
updates=pd.concat([pd.read_csv(HERE/f'inputs/{e}/calibration_metrics.csv') for e in ['E09','E10']])
updates=updates[updates.method=='target_only']
updates.to_csv(OUT/'E09-E10_六档样本量五次运行数据.csv',index=False)
for metric in ['spearman','mae']:
    p=updates.pivot(index='seed',columns='k',values=metric)[[2,4,8,16,32,64]]
    assert p.shape==(5,6) and all(len(set(row))==6 for row in p.to_numpy())
    inc=stats.page_trend_test(p,method='exact');dec=stats.page_trend_test(-p,method='exact')
    two=min(1.,2*min(inc.pvalue,dec.pvalue))
    add('E09_E10_4','G5',metric,'Exact Page trend, two-sided (2 x smaller tail)',5,inc.statistic,two,float(p[64].mean()-p[2].mean()),'Six ordered context sizes, seed-blocked; conditional on fixed evaluation data.')
    d=(p[64]-p[32]).to_numpy();test=stats.wilcoxon(d,method='exact')
    add('E09_E10_4','G6',metric,'Exact paired Wilcoxon, two-sided',5,test.statistic,test.pvalue,float(d.mean()))
# Recompute the original pair-level large-sample Spearman p-values from rho and n.
# These p-values are NOT locus-cluster adjusted; existing CIs use cluster bootstrap.
for filename,kind in [('G8_efficiency_alignment.csv','efficiency'),('G8_process_alignment.csv','process')]:
    for row in pd.read_csv(R/filename).to_dict('records'):
        rho=row['spearman']
        if not np.isfinite(rho): continue
        n=int(row['n']);t=rho*np.sqrt((n-2)/(1-rho*rho));p=2*stats.t.sf(abs(t),n-2)
        assert np.isclose(p,row['spearman_p'],rtol=1e-10,atol=0)
        comp=row['group']+'/'+(row['rate'] if kind=='process' else kind)
        add('E06_pair_level_21','G8',comp,'Pair-level Spearman t approximation, two-sided',n,t,p,float(rho),'Exploratory pair-level p; repeated loci not adjusted in p. Existing 95% CI is query-locus bootstrap.')
for family in sorted(set(r['family'] for r in records)):
    rows=[r for r in records if r['family']==family]
    for r,q in zip(rows,holm([r['p_raw'] for r in rows])):
        r.update(p_holm=float(q),family_size=len(rows),stars=stars(q))
pd.DataFrame(records).to_csv(OUT/'全部统计检验结果.csv',index=False)
lookup={(r['figure'],r['comparison']):r for r in records}

def label(p):
    if p>=.001: return f'$P$ = {p:.4f}'.rstrip('0').rstrip('.')
    a,b=f'{p:.2e}'.split('e');return rf'$P$ = {a} × $10^{{{int(b)}}}$'

def annotate(fig,key):
    if key=='G1':
        fig.set_size_inches(12.8, 9.2)
        fig.subplots_adjust(top=.955, bottom=.22)
        ax=fig.axes[0]
        ax.set_ylim(0,1.12)
        ax.set_yticks(np.arange(0,1.01,.2))
        for i,name in enumerate(NAMES,1):
            y=.795+(i-1)*.06
            ax.plot([0,0,i,i],[y-.009,y,y,y-.009],color='black',linewidth=1.25,clip_on=False)
            ax.text(i/2,y+.0015,lookup[key,name]['stars'],ha='center',va='bottom',fontsize=21)
        fig.text(.55,.038,'* P < 0.05; all five comparisons: P = 0.0391 (Holm-adjusted)\nTwo-sided paired Wilcoxon · 8 benchmark conditions (5-seed means)',ha='center',fontsize=12.5,linespacing=1.5)
    elif key=='G5':
        for ax,metric in zip(fig.axes,['spearman','mae']):
            ax.text(.04,.95,label(lookup[key,metric]['p_holm']),transform=ax.transAxes,ha='left',va='top',fontsize=16)
        fig.text(.535,.015,'P: two-sided Page test across all 6 sample counts; seed-blocked; Holm-adjusted',ha='center',fontsize=11.5)
    elif key=='G6':
        for ax,metric in zip(fig.axes,['spearman','mae']):
            y=.93 if metric=='spearman' else 28
            h=.018 if metric=='spearman' else .5
            ax.plot([32,32,64,64],[y-h,y,y,y-h],color='black',lw=1.2)
            ax.text(48,y+h*.5,label(lookup[key,metric]['p_holm']),ha='center',va='bottom',fontsize=16)
        fig.text(.54,.018,'P: two-sided paired Wilcoxon; 5 seeds; Holm-adjusted across 4 update tests',ha='center',fontsize=11.5)
    elif key=='G8':
        left,heat,_=fig.axes
        groups=['design_geometry','spacer_and_local_sequence','extension_composition']
        eff=pd.read_csv(R/'G8_efficiency_alignment.csv').set_index('group')
        for i,g in enumerate(groups):
            left.text(i,eff.loc[g,'spearman_ci_high']+.012,label(lookup[key,g+'/efficiency']['p_holm']),ha='center',va='bottom',fontsize=13)
        rates=['pe_on','syn','rep_u','rep_e','muts_off','mmr']
        for t in heat.texts:
            j,i=map(round,t.get_position());st=lookup[key,groups[i]+'/'+rates[j]]['stars']
            if st: t.set_text(t.get_text()+'\n'+st);t.set_linespacing(.85)
        # Allocate extra footer space without shrinking the data panels.
        for text,y in zip(fig.texts,[.16,.119,.078]): text.set_y(y)
        fig.text(.515,.025,'Correlation tests against ρ = 0; all P values Holm-adjusted. Heatmap: * P < 0.05; ** P < 0.01; *** P < 0.001\nExploratory pair-level P values; 95% intervals use query-locus bootstrap.',ha='center',fontsize=11.5,linespacing=1.35)
    fig.canvas.draw()
    renderer=fig.canvas.get_renderer()
    texts=list(fig.texts)
    for ax in fig.axes: texts += list(ax.texts)
    for t in texts:
        b=t.get_window_extent(renderer)
        assert b.x0>=0 and b.y0>=0 and b.x1<=fig.bbox.width and b.y1<=fig.bbox.height,(key,t.get_text())

def render(script,key):
    path=HERE/'scripts'/script
    src=path.read_text()
    for parent in ['ROOT','HERE']:
        src=src.replace(f'OUT = {parent} / "figures"',f'OUT = Path({str(OUT)!r})')
    if key=='G1': src=src.replace('stem = OUT /','annotate(fig, "G1")\nstem = OUT /',1)
    elif key=='G5':src=src.replace('fig.canvas.draw()','annotate(fig, "G5")\nfig.canvas.draw()',1)
    else:src=src.replace('    fig.canvas.draw()','    annotate(fig, metadata["figure"])\n    fig.canvas.draw()',1)
    env={'__file__':str(path),'__name__':'stats_render','annotate':annotate}
    exec(compile(src,str(path),'exec'),env)
    if key=='remaining':env['g6']();env['g8']()

render('plot_g1_overall.py','G1')
render('plot_g5_update_curve.py','G5')
render('plot_remaining_figures.py','remaining')
# Read the existing package's immutable artifact index, without executing it.
import ast
module=ast.parse((HERE/'scripts/package_figures.py').read_text())
items=next(ast.literal_eval(n.value) for n in module.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='items' for t in n.targets))
for ident,exp,desc,stem,meta in items:
    if ident not in ['G1','G5','G6','G8']:
        for ext in ['png','svg','pdf']:shutil.copy2(HERE/'figures'/(stem+'.'+ext),OUT/(stem+'.'+ext))
        shutil.copy2(HERE/'figures'/meta,OUT/meta)
    data=json.loads((OUT/meta).read_text())
    data['png_pixels']=list(Image.open(OUT/(stem+'.png')).size)
    data['statistical_significance_annotations']={'status':'annotated' if ident in ['G1','G5','G6','G8'] else 'unchanged','results':'全部统计检验结果.csv','correction':'Holm within documented family','tests':[r for r in records if r['figure']==ident]}
    (OUT/meta).write_text(json.dumps(data,ensure_ascii=False,indent=2))
    for ext in ['png','svg','pdf']:
        p=OUT/(stem+'.'+ext)
        if ext=='png':
            with Image.open(p) as im:im.verify()
        elif ext=='svg':assert '<text' in p.read_text()
        else:assert p.read_bytes().startswith(b'%PDF')
# Independent exact check of the Page null distribution using 720 rank permutations,
# convolved over five blocks. This verifies the tiny exact tails without simulation.
null=np.bincount([sum((i+1)*v for i,v in enumerate(p)) for p in itertools.permutations(range(1,7))]).astype(float)/720
prob=np.array([1.])
for _ in range(5):prob=np.convolve(prob,null)
for metric in ['spearman','mae']:
    L=int(lookup['G5',metric]['statistic']);center=5*6*7**2/4
    p=prob[np.abs(np.arange(len(prob))-center)>=abs(L-center)-1e-10].sum()
    assert np.isclose(p,lookup['G5',metric]['p_raw'],rtol=1e-10,atol=0)
assert len([r for r in records if r['figure']=='G8'])==21
assert all(r['p_holm']>=r['p_raw']-1e-15 for r in records)
print(pd.DataFrame(records).query('figure in ["G1","G5","G6"]')[['figure','comparison','p_raw','p_holm']].to_string(index=False))
print('E06 significant:',sum(r['p_holm']<.05 for r in records if r['figure']=='G8'))
(OUT/'统计核验.json').write_text(json.dumps({'scipy':scipy.__version__,'tests':len(records),'page_exact_independent_convolution_check':True,'source_spearman_p_recomputed':21,'graphic_files':24,'original_figures_preserved':True},indent=2))

summary='''# 图表统计检验与标注说明

## 核心结果

本次生成独立的“统计标注版_文献样式”，原八幅图与原压缩包保留。图内仍为英文、无标题，沿用原配色和排版。

| 图 | 比较 | 结果与标注 |
|---|---|---|
| G1 · E03 | PrimeTab 与五个重新训练模型 | 按八个评测条件配对，五项校正后 p 均为 0.0391；分别用横括号连接 PrimeTab 与五个对照，星号居于括号上方 |
| G2 · E03 | 各条件内，五次重复的模型比较 | 双侧精确检验未达到显著性标准，保持原图 |
| G3 · E03 官方对照 | 同一测试样本上的不同模型相关性 | 当前本地材料为相关性汇总和权重结果，缺少同一样本的完整联合预测；保持原图 |
| G4 · E03 | 五次重复中，PrimeTab 与当次最强基线的差值 | 各条件原始 p 均为 0.0625，校正后未显著；保持原图 |
| G5 · E09/E10 | 2、4、8、16、32、64 条上下文样本的完整趋势 | 相关性上升：校正后 p=3.48×10⁻⁸；误差下降：p=1.77×10⁻⁸；两面板分别标实际 p 值 |
| G6 · E09/E10 | 32→64 条样本，五次配对运行 | 相关性与误差校正后 p 均为 0.125；标实际 p 值，不标星号 |
| G7 · E05 | 单组扰动幅度及组间交互幅度 | 保持原图；绝对变化天然非负，不以“绝对变化大于零”的检验代替机制证据 |
| G8 · E06 | 三类特征的跨模型相关性、18 个过程相关性 | 左侧三类跨模型响应标具体 P 值；热图9项保留星号，图注明确检验相关性是否为零 |

## 文献图式参考与本轮调整

实际查看了出版方原始图片：

- [PRIDICT，Nature Biotechnology 2023，Figure 4d](https://www.nature.com/articles/s41587-022-01613-7)：每对箱线图之间用带短竖线的横括号，星号放在括号中央上方。G1按此形式绘制五组比较，G6保留32与64之间的括号。
- [OptiPrime，Nature Biotechnology 2026，Figure 4](https://www.nature.com/articles/s41587-026-03261-7)：模型比较、相关性散点和过程信号分面分开展示，统计量放在其所属面板。仅参考布局，不复用论文数值或检验方法。另检查了Figure 5的分组柱图及曲线布局。

G5去掉“Trend:”前缀，直接显示斜体P和数值；完整曲线检验的含义写入图注。G8左侧把悬空星号换成每项相关性的具体P值；热图保留格内星号。G8不是三个特征组互相比，不能画连接三个柱的显著性括号。

本轮只修改表现形式，全部84项检验的数值与上一版完全一致，未改变检验方法、单双侧、比较集合或校正方式。旧图及旧压缩包均保留。

## 怎么算，为什么这样算

### E03：先在同一条件下比较，再看各条件是否一致

G1 对每个条件先平均五次种子结果，再把 PrimeTab 与同条件的对照模型配成一对，共八对。使用**双侧精确 Wilcoxon 配对检验**，不用正态分布假设。五个模型比较统一用 Holm 方法校正，避免比较次数增加导致偶然显著。原始 p 为 0.0078125，校正后为 0.0390625。

八个条件是现有图中预先确定的 64-shot 评测条件；HepG2 使用12条目标样本，未进入原图整体均值，所以也未加入本检验。没有把五个种子乘以八个条件当成40个独立样本。G2、G4 则保留每个条件内五次运行的配对关系，分别校正45项、9项比较。

G1 是现有评测条件层面的探索性比较。条件共享训练来源，K562 与 K562-MLH1dn 也有关联，因此星号不代表对任意新细胞总体的独立抽样推断。G2/G4 的五次运行也仅反映固定数据上的运行变化。

方法参考：[SciPy Wilcoxon 检验](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.wilcoxon.html)。

### E09/E10：完整曲线检验趋势，单次更新检验配对变化

G5 使用**精确 Page 趋势检验**：每个种子为一组，比较该组内六档样本量的表现顺序。它回答“样本量逐步增加时，表现是否有一致的变化趋势”。完整六档均纳入，没有挑选提升最大的区间；两个方向都考虑，采用两倍较小尾概率得到双侧 p 值。还用720种单组排序的分布进行五次卷积，独立复核了精确 p 值。

G6 使用双侧精确 Wilcoxon 检验，比较同种子的32条与64条结果。G5的两个趋势检验和G6的两个配对检验合并为一组，共四项 Holm 校正。五次配对的双侧精确检验最小可达 p 为0.0625，因此不会为了加星号临时改成单侧检验。完整曲线的趋势显著，不等于每个相邻样本量之间都显著。

这些检验以固定的18,199条测试样本和五组种子为条件，不把重复使用的测试样本当作独立实验。权重固定这一事实来自实验设置，不需要显著性检验；没有计算时间或费用节省的数值。

方法参考：[SciPy Page 趋势检验](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.page_trend_test.html)。

### E06：核对原报告 p 值，再统一校正

原报告使用配对记录层面的双侧 Spearman 相关性检验。这里用保存的相关系数与配对数，按原实现的 t 近似重新计算21个 p 值，均与原表一致；再对3个效率响应和18个可变过程信号一起做 Holm 校正。配对内不变的3个信号没有可定义的相关性，不算作检验，也不补零。

热图上的星号表示“相关性与零有差异”，不表示三个特征组相互之间有显著差异。正、负相关按同一标准标注，不按有利方向筛选。图中的95%区间保留原报告按 query locus 分组的 bootstrap 结果。

**E06 的 p 值仍是配对记录层面的探索性 p 值，未按重复位点校正。** 当前本地没有逐对原始预测，无法重新做位点分组检验；区间使用了分组 bootstrap，但不能把区间的分组处理说成 p 值也已完成同样处理。图注已明确区分两者。三类效率响应的95%区间均高于零，与 P 值所示结果一致。它支持跨模型响应的一致性，不能单凭星号证明生物学因果关系。

方法参考：[SciPy Spearman 检验](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html)；[Holm 多重比较校正](https://www.statsmodels.org/stable/generated/statsmodels.stats.multitest.multipletests.html)。

## 标注标准与结果留存

- 所有图内 P 值均经过 Holm 校正；统一用斜体 P，校正方法移至图注。
- *：p_adj < 0.05；**：p_adj < 0.01；***：p_adj < 0.001。没有将很小的 p 写成0。
- 每组完整结果，包括未显著结果，保存在“全部统计检验结果.csv”。
- 每图提供 PNG、SVG、PDF；统计标注版目录包含未改动的四幅图，方便整套使用。
- 原始未标注版仍位于上级 figures 目录，未覆盖。

## E06 三类效率响应的校正后 p 值

'''
for group in ['design_geometry','spacer_and_local_sequence','extension_composition']:
    row=lookup['G8',group+'/efficiency'];summary+=f'- {group}：ρ={row["effect"]:.4f}，p_adj={row["p_holm"]:.6g}。\n'
summary+='\n## 图片索引\n\n| 图号 | 内容 | 文件 |\n|---|---|---|\n'
for ident,exp,desc,stem,_ in items:
    links=' · '.join(f'[{ext.upper()}](<{OUT/(stem+"."+ext)}>)' for ext in ['png','svg','pdf'])
    summary+=f'| {ident} | {desc} | {links} |\n'
report=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/reports/图表统计标注文献样式_修改说明.md')
report.write_text(summary)
assert (OUT/'全部统计检验结果.csv').read_bytes()==(HERE/'figures/统计标注版/全部统计检验结果.csv').read_bytes()
# Check that previously delivered figures remain byte-identical to the original ZIP.
with zipfile.ZipFile(HERE/'figures/项目汇报_全部八幅图表与作图数据.zip') as old:
    for _,_,_,stem,_ in items:
        for ext in ['png','svg','pdf']:
            assert old.read(ext.upper()+'/'+stem+'.'+ext)==(HERE/'figures'/(stem+'.'+ext)).read_bytes()
archive=(REPOSITORY_ROOT / '干实验/图表与写作/project-presentation-figures/figures/项目汇报_全部八幅图表_文献样式统计标注版.zip')
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
    z.writestr('统计检验说明.md',summary.split('## 图片索引')[0])
    for ident,_,_,stem,meta in items:
        for ext in ['png','svg','pdf']:z.write(OUT/(stem+'.'+ext),ext.upper()+'/'+stem+'.'+ext)
        z.write(OUT/meta,'数据说明/'+meta)
    for f in OUT.glob('*.csv'):z.write(f,'统计数据/'+f.name)
    z.write(OUT/'统计核验.json','数据说明/统计核验.json')
    for f in (HERE/'scripts').glob('*.py'):z.write(f,'scripts/'+f.name)
    for f in R.glob('*'):z.write(f,'results/'+f.name)
    for exp in ['E09','E10']:
        z.write(HERE/f'inputs/{exp}/calibration_metrics.csv',f'inputs/{exp}/calibration_metrics.csv')
    z.write(rawpath,'统计数据/E03_各条件各模型逐种子指标.csv')
    z.writestr('复现说明.txt','依赖 Python + numpy + pandas + scipy + matplotlib + Pillow。\n在原项目目录运行 scripts/add_statistical_annotations_literature.py。\n脚本复用 scripts/plot_*.py 的原始绘图布局，新增统计标注，不覆盖原版。\n压缩包提供绘图汇总、逐种子输入、统计结果与脚本；E03逐种子原路径见脚本 rawpath。\n')
with zipfile.ZipFile(archive) as z:
    assert z.testzip() is None
    for ext in ['PNG','SVG','PDF']:assert sum(n.startswith(ext+'/') for n in z.namelist())==8
print(archive)
