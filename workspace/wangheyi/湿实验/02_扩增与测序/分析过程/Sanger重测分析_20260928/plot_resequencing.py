"""Scientific chromatogram inspection, directly from extracted AB1 channels."""
from pathlib import Path
import json, csv
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

W=Path(__file__).resolve().parent; BASE=W.parents[1]
OUT=BASE/'交付文件/Sanger重测分析_20260928'; PLOT=OUT/'峰图'
PLOT.mkdir(exist_ok=True)
D=json.loads((W/'traces.json').read_text()); B='ACGT'
COL={'A':'#169444','C':'#2468d7','G':'#272727','T':'#d63744'}

def draw(ax,r,center=None,radius=9):
    e=r['target_amplicon_pos1'];center=e if center is None else center
    pairs=sorted((int(k)+1,int(q)) for k,q in r['map_ref0_call0'].items())
    ri=np.array([k for k,q in pairs]); sc=np.array([r['peaks'][q] for k,q in pairs])
    rawx=np.arange(int(sc.min()),int(sc.max())+1);x=np.interp(rawx,sc,ri)
    keep=(x>=center-radius-.4)&(x<=center+radius+.4)
    y=np.array(r['trace'])[rawx[keep]];x=x[keep]; ymax=max(y.max(),1)
    for j,b in enumerate(B):ax.plot(x,y[:,j]/ymax*100,c=COL[b],lw=.95,label=b)
    for i in range(center-radius,center+radius+1):
        if 1<=i<=len(r['reference']):ax.text(i,111,r['reference'][i-1],ha='center',fontsize=8,color=COL[r['reference'][i-1]])
    ax.axvline(center,c='#9b3cba',lw=.8,ls='--')
    ax.set_xlim(center-radius-.4,center+radius+.4);ax.set_ylim(0,123)
    ax.set_yticks([0,50,100]);ax.tick_params(labelsize=8)
    ax.set_xticks(range(center-radius,center+radius+1,3));ax.grid(axis='y',alpha=.12)
    ax.spines[['top','right']].set_visible(False)
    if center==e:
        title=f"{r['sample']}  {r['WT']}>{r['ALT']} | call={r['target_called']}, Q={r['target_Q']} | ALT center={r['ALT_height_pct']:.2f}%"
    else:title=f"{r['sample']} | reference mismatch at amplicon {center} (edit is {e})"
    ax.set_title(title,loc='left',fontsize=9)

for g in ['FANCF','EMX1','HEK3']:
    fig,axs=plt.subplots(5,2,figsize=(15,12),layout='constrained')
    for i,group in enumerate(['C','1','2','3','4']):
        for j,p in enumerate([1,2]):
            r=next(x for x in D if (x['locus'],x['group'],x['plate'])==(g,group,p))
            draw(axs[i,j],r)
            if j==0:axs[i,j].set_ylabel('Signal / local max (%)',fontsize=9)
            if i==4:axs[i,j].set_xlabel('Amplicon position (1-based)')
    axs[0,0].legend(ncol=4,loc='upper right',fontsize=7)
    fig.suptitle(f'{g}: all 10 new_F traces at the programmed edit\nAB1 processed fluorescence, individually scaled. Minor signal proportions are NOT editing efficiencies.',fontsize=13)
    fig.savefig(PLOT/f'{g}_全部目标峰图.png',dpi=160);plt.close(fig)

fig,axs=plt.subplots(3,2,figsize=(15,9),layout='constrained')
groups=['C','1','2','3','4']; colors=['#222222','#2568a2','#dc8b24','#8b55a6','#55946a']
for i,g in enumerate(['FANCF','EMX1','HEK3']):
    for j,p in enumerate([1,2]):
        ax=axs[i,j]
        for group,c in zip(groups,colors):
            r=next(x for x in D if (x['locus'],x['group'],x['plate'])==(g,group,p))
            q=r['target_call_pos1']-1;peak=r['peaks'][q];step=(r['peaks'][q+1]-r['peaks'][q-1])/2
            z=np.array(r['trace']);lo=max(0,int(peak-1.6*step));hi=min(len(z),int(peak+1.6*step)+1)
            scale=z[peak].sum();xx=(np.arange(lo,hi)-peak)/step
            ax.plot(xx,z[lo:hi,B.index(r['ALT'])]/max(scale,1)*100,c=c,lw=1.4,label=group)
        ax.axvline(0,c='gray',ls='--',lw=.8);ax.set_xlim(-1.5,1.5)
        ax.set_title(f'{g}, plate {p}: expected ALT channel',fontsize=11)
        ax.set_xlabel('Distance from target peak (local peak-spacing units)',fontsize=9)
        ax.set_ylabel('ALT / total signal at target (%)',fontsize=9)
        ax.spines[['top','right']].set_visible(False);ax.legend(title='Group',fontsize=8,ncol=5)
fig.suptitle('Target ALT morphology: a tail from an adjacent peak is not an independent edited-base peak\nSignal normalized within each sample; x=0 is the mapped target. Vertical scales differ by locus.',fontsize=12)
fig.savefig(PLOT/'目标ALT形状与邻峰拖尾.png',dpi=165);plt.close(fig)

fig,axs=plt.subplots(2,2,figsize=(15,7),layout='constrained')
for i,(g,pos) in enumerate([('FANCF',145),('HEK3',126)]):
    for j,p in enumerate([1,2]):
        r=next(x for x in D if (x['locus'],x['group'],x['plate'])==(g,'C',p))
        draw(axs[i,j],r,center=pos,radius=7)
        axs[i,j].set_xlabel('Amplicon position (1-based)')
fig.suptitle('Shared reference differences already present in both C controls\nAll 10 samples per locus share these calls; they are NOT the programmed edit.',fontsize=13)
fig.savefig(PLOT/'对照中已存在的参考序列差异.png',dpi=165);plt.close(fig)
print(PLOT)
