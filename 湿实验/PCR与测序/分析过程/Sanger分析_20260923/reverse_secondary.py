"""Reorient the putative opposite-read component and inspect its edit position.

Reorientation does not separate physical fluorescence sources. Figures retain
the main component. Exploratory primary/background-subtracted residuals are
signed diagnostic quantities, NOT recovered allele/editing percentages.
"""
from pathlib import Path
import json,csv
import numpy as np
from scipy.optimize import nnls
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WORK=Path(__file__).resolve().parent
BASE=WORK.parents[1]
OUT=BASE/'交付文件/Sanger分析_20260923/反向杂峰复核'
OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads((WORK/'traces.json').read_text())
REFS=json.loads((BASE/'交付文件/PCR条码设计_20260831/design_release.json').read_text())['references']
DIAG=list(csv.DictReader((WORK/'strand_diagnostic.tsv').open(),delimiter='\t'))
B='ACGT';COMP=str.maketrans('ACGT','TGCA');RC=lambda s:s.translate(COMP)[::-1]
EYE=np.eye(4)
COLORS={'A':'#189740','C':'#2474ca','G':'#242424','T':'#da303b'}

def geometry(r):
    wt=REFS[r['locus']]['amplicon_WT'];n=len(wt);g=r['locus'];d=r['direction']
    phase=int(next(x for x in DIAG if x['locus']==g and x['direction']==d and x['signal_metric']=='area_fractions' and x['secondary_model']=='opposite')['phase_from_C1'])
    prefix=2 if g=='HEK3' else 0
    offset=prefix if d=='R' else 0
    secondary=('AC' if prefix else '')+RC(wt) if d=='F' else wt
    def to_primary(p1):
        s0=n+prefix-p1 if d=='F' else p1-1
        return s0-offset-phase
    def to_plus(k):
        s0=np.asarray(k)+offset+phase
        return n+prefix-s0 if d=='F' else s0+1
    return wt,secondary,phase,offset,to_primary,to_plus

def fit(r,metric):
    wt,sec,phase,offset,to_primary,_=geometry(r)
    secondary_edit=to_primary(r['edit_amplicon_1'])
    mapping={int(k):int(v) for k,v in r['map_ref0_call0'].items()}
    pairs=[(k,q) for k,q in mapping.items() if 35<=k<len(wt)-15 and q>=40
           and abs(k-r['edit_oriented_ref0'])>10 and abs(k-secondary_edit)>10
           and 0<=k+offset+phase<len(sec)]
    a=np.array([B.index(r['reference_oriented'][k]) for k,q in pairs])
    b=np.array([B.index(sec[k+offset+phase]) for k,q in pairs])
    y=np.array(r[metric])[[q for k,q in pairs]]
    x=np.column_stack([EYE[a].ravel(),EYE[b].ravel(),np.full(len(a)*4,.25)])
    coef=nnls(x,y.ravel())[0]
    return coef,len(a)

rows=[];models={}
for r in DATA:
    wt,sec,phase,offset,to_primary,to_plus=geometry(r)
    k=int(to_primary(r['edit_amplicon_1']));q=r['map_ref0_call0'].get(str(k))
    swt=r['WT'].translate(COMP);salt=r['ALT'].translate(COMP)
    primary=r['reference_oriented'][k]
    ref=REFS[r['locus']]
    row={'sample':r['sample'],'locus':r['locus'],'plate':r['plate'],'group':r['group'],
         'source_direction':r['direction'],'putative_secondary_direction':'R' if r['direction']=='F' else 'F',
         'phase_from_control':phase,'edit_genomic_1':r['edit_genomic_1'],
         'secondary_target_primary_ref_1':k+1,'secondary_target_basecall_1':q+1 if q is not None else None,
         'secondary_WT_channel_original':swt,'secondary_ALT_channel_original':salt,
         'primary_WT_channel_original':primary,'ALT_overlaps_primary_WT':primary==salt,
         'secondary_WT_plus':ref['ref_allele_plus'],'secondary_ALT_plus':ref['alt_allele_plus'],
         'recoverable_editing_efficiency':'not_identifiable_or_not_validated'}
    for metric,label in [('fractions','height'),('area_fractions','area')]:
        coef,count=fit(r,metric)
        models[r['file'],label]=coef
        row[label+'_fit_primary']=float(coef[0]);row[label+'_fit_secondary']=float(coef[1]);row[label+'_fit_uniform']=float(coef[2])
        row[label+'_fit_positions']=count
        for which,base in [('ALT',salt),('WT',swt)]:
            val=float(r[metric][q][B.index(base)]) if q is not None else None
            row[label+'_'+which+'_observed_signal_pct']=100*val if val is not None else None
            # Keep negative residuals: clipping would hide model failure and
            # make an uncalibrated decomposition appear like an allele fraction.
            resid=val-coef[0]*(base==primary)-coef[2]/4 if val is not None else None
            row[label+'_'+which+'_residual_signal_pp']=100*resid if resid is not None else None
    rows.append(row)
controls={(x['locus'],x['plate'],x['source_direction']):x for x in rows if x['group']=='C'}
for row in rows:
    c=controls[row['locus'],row['plate'],row['source_direction']]
    for label in ['height','area']:
        key=label+'_ALT_residual_signal_pp';row[label+'_ALT_residual_minus_control_pp']=row[key]-c[key] if row[key] is not None and c[key] is not None else None
    row['interpretation']='ALT与主方向WT重合，不能独立拆分' if row['ALT_overlaps_primary_WT'] else '通道可区分，但局部错位和主峰尾部仍会干扰'
with (OUT/'反向杂峰目标位点核对.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)

def plot_reoriented(ax,r):
    wt,sec,phase,offset,to_primary,to_plus=geometry(r)
    e=r['edit_amplicon_1'];lo=e-12;hi=e+12
    mapping=sorted((int(k),int(q)) for k,q in r['map_ref0_call0'].items())
    peaks=np.array(r['peaks']);trace=np.array(r['trace'])
    ri=np.array([k for k,q in mapping]);sc=np.array([peaks[q] for k,q in mapping])
    positions=np.arange(int(sc.min()),int(sc.max())+1)
    primary_x=np.interp(positions,sc,ri)
    plus=to_plus(primary_x)
    mask=(plus>=lo-.4)&(plus<=hi+.4)
    xs=plus[mask];ys=trace[positions[mask]]
    if r['direction']=='F':ys=ys[:,[B.index(b.translate(COMP)) for b in B]]
    for i,b in enumerate(B):ax.plot(xs,ys[:,i],c=COLORS[b],lw=.8)
    ymax=ys.max()*1.19;ax.set_ylim(0,ymax);ax.set_xlim(lo-.4,hi+.4)
    ax.set_yticks([]);ax.spines[['top','left','right']].set_visible(False)
    for pos in range(lo,hi+1):
        ax.text(pos,ymax*.98,wt[pos-1],ha='center',fontsize=7,color='gray')
        k=int(to_primary(pos));main=r['reference_oriented'][k]
        if r['direction']=='F':main=main.translate(COMP)
        ax.text(pos,ymax*.89,main,ha='center',fontsize=7,color=COLORS[main],alpha=.7)
    ax.axvline(e,c='#a52ba8',ls='--',lw=1)
    row=next(x for x in rows if x['sample']==r['sample'] and x['source_direction']==r['direction'])
    flag='ALT overlaps primary WT' if row['ALT_overlaps_primary_WT'] else 'ALT channel distinct from primary WT'
    ax.set_title(f"{r['sample']} | source Handle_{r['direction']} | opposite read mapped to plus | {flag}",fontsize=8,loc='left')
    ax.set_xticks(range(e-10,e+11,5));ax.tick_params(axis='x',labelsize=7)

for locus in ['FANCF','EMX1','HEK3']:
    fig,axs=plt.subplots(10,2,figsize=(18,21),layout='constrained')
    for i,(plate,group) in enumerate((p,g) for p in [1,2] for g in ['C','1','2','3','4']):
        for j,d in enumerate('FR'):
            r=next(x for x in DATA if x['locus']==locus and x['plate']==plate and x['group']==group and x['direction']==d)
            plot_reoriented(axs[i,j],r)
    fig.suptitle(f'{locus}: putative opposite-read target region, reoriented to genomic plus\nUpper letters: WT locus. Lower letters: interfering primary template. Four-channel signal is retained, NOT physically separated.',fontsize=12)
    fig.savefig(OUT/f'{locus}_相反方向调转峰图.png',dpi=150);plt.close(fig)

fig,axs=plt.subplots(3,2,figsize=(12,10),layout='constrained')
for i,locus in enumerate(['FANCF','EMX1','HEK3']):
    for j,d in enumerate('FR'):
        ax=axs[i,j]
        for plate,marker in [(1,'o'),(2,'s')]:
            for label,color,dx in [('height','#2368a6',-.15),('area','#df7c22',.15)]:
                for k,group in enumerate(['C','1','2','3','4']):
                    row=next(x for x in rows if x['locus']==locus and x['plate']==plate and x['group']==group and x['source_direction']==d)
                    y=row[label+'_ALT_residual_signal_pp']
                    if y is not None:ax.scatter(k+dx+(plate-1.5)*.08,y,c=color,marker=marker,s=35,label=f'{label}, plate {plate}' if k==0 else None)
        ax.axhline(0,c='gray',lw=.8);ax.set_xticks(range(5),['C','1','2','3','4'])
        ax.set_ylabel('ALT fluorescence residual (pp)');ax.set_xlabel('Group')
        ax.set_title(locus+' / source Handle_'+d+ (' / ALT confounded' if locus!='HEK3' else ''))
        ax.grid(axis='y',alpha=.2);ax.spines[['top','right']].set_visible(False)
        if i==0 and j==0:ax.legend(fontsize=8,ncol=2)
fig.suptitle('Exploratory subtraction of modeled primary signal and uniform background\nResiduals can be negative and C controls remain nonzero. These values are NOT editing efficiencies.',fontsize=12)
fig.savefig(OUT/'模型残差_不可作为编辑率.png',dpi=160);plt.close(fig)

for locus in ['FANCF','EMX1','HEK3']:
    for d in 'FR':
        sel=[x for x in rows if x['locus']==locus and x['source_direction']==d]
        print(locus,d,'ALT-confounded',sel[0]['ALT_overlaps_primary_WT'])
        for label in ['height','area']:
            for group in ['C','treated']:
                subset=[x for x in sel if (x['group']=='C')==(group=='C')]
                for suffix in ['ALT_observed_signal_pct','ALT_residual_signal_pp']:
                    vals=[x[label+'_'+suffix] for x in subset if x[label+'_'+suffix] is not None]
                    print(label,group,suffix,round(min(vals),2),round(max(vals),2))
print(str(OUT))
