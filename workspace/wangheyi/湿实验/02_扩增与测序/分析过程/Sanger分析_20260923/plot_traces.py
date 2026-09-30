from pathlib import Path
import json
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WORK=Path(__file__).resolve().parent
OUT=WORK.parents[1]/'交付文件/Sanger分析_20260923/峰图'
OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads((WORK/'traces.json').read_text())
COLORS={'A':'#189740','C':'#2474ca','G':'#242424','T':'#da303b'}

def plot_trace(ax,r,lo,hi,labels=True,refaxis=False):
    tr=np.array(r['trace']); pk=np.array(r['peaks']);idx=int(r['edit_basecall_1'])-1
    lo=max(0,lo);hi=min(len(pk)-1,hi)
    left=max(0,pk[lo]-4);right=min(len(tr),pk[hi]+5)
    x=np.interp(np.arange(left,right),pk,np.arange(len(pk)))
    for i,b in enumerate('ACGT'):ax.plot(x,tr[left:right,i],c=COLORS[b],lw=.85,label=b)
    ax.axvline(idx,c='#9b2fba',lw=1.0,ls='--')
    ymax=np.max(tr[left:right])*1.2
    ax.set_ylim(0,ymax);ax.set_xlim(lo-.4,hi+.4);ax.set_yticks([])
    ax.spines[['top','right','left']].set_visible(False)
    if labels:
        inv={int(v):int(k) for k,v in r['map_ref0_call0'].items()}
        for j in range(lo,hi+1):
            base=r['called_sequence'][j]
            ax.text(j,ymax*.89,base,ha='center',va='bottom',color=COLORS.get(base,'gray'),fontsize=7)
            ref=r['reference_oriented'][inv[j]] if j in inv else '-'
            ax.text(j,ymax*.98,ref,ha='center',va='bottom',fontsize=7,color='gray')
    ax.set_xticks(np.arange(lo,hi+1,5));ax.set_xticklabels([str(j+1) for j in np.arange(lo,hi+1,5)],fontsize=7)
    alt=r['alt_height_fraction']
    ax.set_title(f"{r['sample']}  Handle_{r['direction']} | {r['WT']}>{r['ALT']} | Q={r['edit_Q']} | target ALT signal={100*alt:.1f}%" if alt is not None else f"{r['sample']} Handle_{r['direction']} | target mapping ambiguous",fontsize=9,loc='left')

for locus in ['FANCF','EMX1','HEK3']:
    fig,axs=plt.subplots(10,2,figsize=(17,21),layout='constrained')
    for row,(plate,group) in enumerate((p,g) for p in [1,2] for g in ['C','1','2','3','4']):
        for col,d in enumerate(['F','R']):
            r=next(x for x in DATA if x['locus']==locus and x['plate']==plate and x['group']==group and x['direction']==d)
            j=r['edit_basecall_1']-1;plot_trace(axs[row,col],r,j-12,j+12)
    fig.suptitle(f'{locus}: raw target-region traces, two plates, F/R in separate columns\nTop letters: aligned WT reference; lower letters: vendor basecalls; dashed line: intended edit. Signal fraction is NOT editing efficiency.',fontsize=13)
    fig.savefig(OUT/f'{locus}_目标位点_全部样品.png',dpi=155);plt.close(fig)
    fig,axs=plt.subplots(4,1,figsize=(18,10),layout='constrained')
    for ax,(plate,d) in zip(axs,[(1,'F'),(1,'R'),(2,'F'),(2,'R')]):
        r=next(x for x in DATA if x['locus']==locus and x['plate']==plate and x['group']=='C' and x['direction']==d)
        plot_trace(ax,r,30,min(len(r['peaks'])-10,205),labels=False)
        ax.set_xticks(np.arange(30,206,10));ax.set_xticklabels(np.arange(31,207,10));ax.set_xlabel('Vendor basecall position (1-based)')
    axs[0].legend(ncol=4,loc='upper right')
    fig.suptitle(f'{locus}: empty-vector + PE2 controls have broad mixed signal\nThe purple line marks the programmed edit.',fontsize=14)
    fig.savefig(OUT/f'{locus}_对照组全段峰图.png',dpi=145);plt.close(fig)
print(str(OUT))

# Summarize all samples with both definitions of fluorescence signal. Do not
# connect groups: no experimental efficiency/rank trend is established here.
fig,axs=plt.subplots(3,2,figsize=(12,10),layout='constrained')
for i,locus in enumerate(['FANCF','EMX1','HEK3']):
    for j,direction in enumerate('FR'):
        ax=axs[i,j]
        for p,marker in [(1,'o'),(2,'s')]:
            for metric,color,dx,label in [('alt_height_fraction','#246ca5',-.16,'peak center'),('alt_area_fraction','#e08027',.16,'peak area')]:
                for k,group in enumerate(['C','1','2','3','4']):
                    r=next(x for x in DATA if x['locus']==locus and x['direction']==direction and x['plate']==p and x['group']==group)
                    y=r[metric]
                    if y is not None:ax.scatter(k+dx+(p-1.5)*.09,100*y,c=color,marker=marker,s=39,label=f'{label}, plate {p}' if k==0 else None)
        ax.set_xticks(range(5),['C','1','2','3','4']);ax.set_xlabel('Group')
        ax.set_ylabel('Target ALT fluorescence (%)')
        ax.set_ylim(-1,60 if locus=='FANCF' and direction=='F' else 38 if locus=='EMX1' else 20)
        ax.set_title(f'{locus} / Handle_{direction}')
        ax.grid(axis='y',alpha=.2);ax.spines[['right','top']].set_visible(False)
        if i==0 and j==0:ax.legend(fontsize=8,loc='lower left',ncol=2)
fig.suptitle('Target-channel fluorescence in controls and treated samples\nSignal fractions are NOT editing efficiencies. HEK3-4-1 reverse target is unquantified.',fontsize=13)
fig.savefig(OUT/'目标信号与对照.png',dpi=170);plt.close(fig)
