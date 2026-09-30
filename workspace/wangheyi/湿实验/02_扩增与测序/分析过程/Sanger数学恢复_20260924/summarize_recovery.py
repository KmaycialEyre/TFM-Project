from pathlib import Path
import json,csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WORK=Path(__file__).resolve().parent;BASE=WORK.parents[1]
OUT=BASE/'交付文件/Sanger数学恢复_20260924'
DATA=json.loads((BASE/'分析过程/Sanger分析_20260923/traces.json').read_text())
ROWS=list(csv.DictReader((OUT/'恢复结果_稳健性汇总.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
B='ACGT'
summaries=[]
for gene in ['FANCF','EMX1','HEK3']:
    for group in '1234':
        row={'位点':gene,'组别':group,'生物样品数_两板':2}
        for metric,label in [('fractions','峰中心'),('area_fractions','峰面积')]:
            n=0;up=0;both=0
            for plate,d in [(1,'F'),(1,'R'),(2,'F'),(2,'R')]:
                r=next(x for x in DATA if x['locus']==gene and x['group']==group and x['plate']==plate and x['direction']==d)
                c=next(x for x in DATA if x['locus']==gene and x['group']=='C' and x['plate']==plate and x['direction']==d)
                if not r['edit_mapped']:
                    row[f'{label}_板{plate}{d}_ALT信号差百分点']=None;continue
                delta=np.array(r[metric][r['edit_basecall_1']-1])-np.array(c[metric][c['edit_basecall_1']-1])
                da=100*delta[B.index(r['ALT'])];dw=100*delta[B.index(r['WT'])]
                row[f'{label}_板{plate}{d}_ALT信号差百分点']=round(float(da),3)
                n+=1;up+=int(da>0);both+=int(da>0 and dw<0)
            row[f'{label}_可评估读段数']=n;row[f'{label}_ALT高于C读段数']=up;row[f'{label}_ALT升且WT降读段数']=both
        if gene=='EMX1' and group=='4':conclusion='弱升高线索，优先复测；尚未确认编辑阳性'
        elif gene=='EMX1' and group=='1':conclusion='R方向两板升高，F方向两板降低；方向矛盾'
        elif gene=='FANCF' and group=='3':conclusion='第1板双向升高，第2板未复现；单板线索'
        elif gene=='HEK3':conclusion='质量受限，未见稳定升高；不支持判为无编辑'
        else:conclusion='未见可重复的处理组升高证据'
        row['定性结论']=conclusion
        row['解释边界']='4条读段为两板样品的F/R技术观察，不是4个独立生物学重复；信号差不是编辑率'
        summaries.append(row)
with (OUT/'处理组相对C_定性结论.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(summaries[0]),delimiter='\t');w.writeheader();w.writerows(summaries)

fig,axs=plt.subplots(3,2,figsize=(12,10),layout='constrained')
for i,gene in enumerate(['FANCF','EMX1','HEK3']):
    for j,d in enumerate('FR'):
        ax=axs[i,j]
        for plate,color,marker,shift in [(1,'#2670ab','o',-.09),(2,'#df7b23','s',.09)]:
            for k,g in enumerate(['C','1','2','3','4']):
                r=next((x for x in ROWS if x['sample']==f'{gene}-{g}-{plate}' and x['direction']==d),None)
                if r is None:continue
                med,lo,hi=[float(r[key]) for key in ['median_exchange_pp','min_exchange_pp','max_exchange_pp']]
                ax.errorbar(k+shift,med,yerr=[[med-lo],[hi-med]],fmt=marker,c=color,capsize=3,ms=4,lw=1,label=f'Plate {plate}' if k==0 else None)
        ax.axhline(0,c='gray',lw=.8);ax.set_xticks(range(5),['C*','1','2','3','4'])
        ax.set_xlabel('Group');ax.set_ylabel('WT-to-ALT exchange score (signal pp)')
        ax.set_title(f'{gene} / source Handle_{d}');ax.spines[['top','right']].set_visible(False)
        ax.grid(axis='y',alpha=.2)
        if i==0 and j==0:ax.legend(fontsize=9)
fig.suptitle('Matched-control mathematical recovery: model sensitivity\nBars span model specifications, NOT confidence intervals. C* compares one control plate against the other. Not editing efficiency.',fontsize=12)
fig.savefig(OUT/'数学恢复稳健性.png',dpi=165);plt.close(fig)

raw=json.loads((WORK/'raw_examples.json').read_text())
fig,axs=plt.subplots(len(raw),1,figsize=(14,10),layout='constrained')
for ax,r in zip(axs,raw):
    y=np.array(r['channels']);x=np.arange(r['raw_scan_start'],r['raw_scan_start']+len(y))
    for j,color in enumerate(['#2a76b8','#e19224','#2a9562','#bf4265']):ax.plot(x,y[:,j],lw=.65,c=color,label=f'Raw channel {j+1}')
    off=[q for q in r['OfSc'] if x.min()<=q<=x.max()]
    ax.plot(off,np.full(len(off),34000),'|',c='#b11731',ms=3,label='Instrument OfSc flag')
    ax.axhline(32767,c='gray',ls='--',lw=.6);ax.set_xlim(x.min(),x.max());ax.set_ylim(0,36000)
    ax.set_title(r['sample']+' / Handle_'+r['direction'],loc='left',fontsize=11)
    ax.set_ylabel('Raw intensity');ax.set_xlabel('Raw scan index (not base number)')
    ax.spines[['top','right']].set_visible(False)
axs[0].legend(ncol=5,fontsize=8,loc='upper right')
fig.suptitle('Instrument raw fluorescence and offscale flags\nRaw scans are not mapped here to exact genomic target bases.',fontsize=13)
fig.savefig(OUT/'原始信号与饱和标记.png',dpi=150);plt.close(fig)

# Compact, literal comparison for the most reproducible weak trend.
gene='EMX1';group='4'
fig,axs=plt.subplots(1,2,figsize=(10,4),layout='constrained')
for ax,metric,title in zip(axs,['fractions','area_fractions'],['Peak-center signal','Peak-area signal']):
    for i,(plate,d) in enumerate([(1,'F'),(1,'R'),(2,'F'),(2,'R')]):
        r=next(x for x in DATA if x['locus']==gene and x['group']==group and x['plate']==plate and x['direction']==d)
        c=next(x for x in DATA if x['locus']==gene and x['group']=='C' and x['plate']==plate and x['direction']==d)
        da=100*(r[metric][r['edit_basecall_1']-1][B.index(r['ALT'])]-c[metric][c['edit_basecall_1']-1][B.index(c['ALT'])])
        ax.bar(i,da,color='#2670ab' if da>0 else '#858585')
        ax.text(i,da+(.15 if da>=0 else -.15),f'{da:+.2f}',ha='center',va='bottom' if da>=0 else 'top',fontsize=10)
    ax.set_xticks(range(4),['Plate 1 F','Plate 1 R','Plate 2 F','Plate 2 R']);ax.set_ylim(-1.3,5)
    ax.axhline(0,c='gray',lw=.8);ax.set_ylabel('ALT signal minus matched C (pp)');ax.set_title(title)
    ax.spines[['right','top']].set_visible(False)
fig.suptitle('EMX1-4: weak increase to follow up; NOT confirmed editing\nTwo plates with two sequencing directions each, not four biological replicates.',fontsize=12)
fig.savefig(OUT/'EMX1-4_弱升高线索.png',dpi=170);plt.close(fig)
print('Saved 12 group conclusions and three figures.')
