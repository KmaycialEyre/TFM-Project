"""Paired original/opposite-target and neighboring-position rank diagnostics.
No correlation in this output is an editing-efficiency/model validation result.
"""
from pathlib import Path
import json,csv,re,warnings
import numpy as np
from scipy.stats import spearmanr,ConstantInputWarning
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

WORK=Path(__file__).resolve().parent;BASE=WORK.parents[1]
OUT=BASE/'交付文件/Sanger分析_20260923/反向杂峰复核'
DATA=json.loads((WORK/'traces.json').read_text())
SEC=list(csv.DictReader((OUT/'反向杂峰目标位点核对.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
H=json.loads((BASE/'分析过程/PCR通用Handle设计过程_20260915/handle_release.json').read_text())
B='ACGT';COMP=str.maketrans('ACGT','TGCA')
warnings.simplefilter('ignore',ConstantInputWarning)
def rho(v,scores):
    return float(spearmanr(scores,v).statistic) if len(v)==4 and all(x is not None for x in v) else float('nan')

pred=[];score={}
for x in H['PCR1_map_20_per_biorep']:
    if x['predicted_efficiency'] is None:continue
    group=re.search(r'-([1-4])_',x['synthesis_name']).group(1)
    score[x['locus'],group]=x['predicted_efficiency']
    pred.append({'locus':x['locus'],'sample_group':group,'synthesis_name':x['synthesis_name'],
                 'original_rank':x['original_rank'],'model_score':x['predicted_efficiency'],
                 'mapping_source':'design manifest synthesis_name; actual bench tracking not independently supplied'})
with (OUT/'设计组别与模型分数.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(pred[0]),delimiter='\t');w.writeheader();w.writerows(pred)

lookup={(r['locus'],r['direction'],r['plate'],r['group']):r for r in DATA}
summary=[];near=[]
for gene in ['FANCF','EMX1','HEK3']:
    scores=[score[gene,g] for g in '1234']
    for direction in 'FR':
        for plate in [1,2]:
            rr=[lookup[gene,direction,plate,g] for g in ['C','1','2','3','4']]
            sec=next(x for x in SEC if x['sample']==rr[0]['sample'] and x['source_direction']==direction)
            for side in ['primary','opposite']:
                k=rr[0]['edit_oriented_ref0'] if side=='primary' else int(sec['secondary_target_primary_ref_1'])-1
                base=rr[0]['ALT'] if side=='primary' else rr[0]['ALT'].translate(COMP)
                for metric,label in [('fractions','height'),('area_fractions','area')]:
                    def value(r,kk):
                        q=r['map_ref0_call0'].get(str(kk))
                        return 100*r[metric][q][B.index(base)] if q is not None else None
                    vals=[value(r,k) for r in rr];rs=rho(vals[1:],scores)
                    neighbors=[]
                    for delta in range(-20,21):
                        kk=k+delta
                        if not 0<=kk<len(rr[0]['reference_oriented']):continue
                        nv=[value(r,kk) for r in rr]
                        nr=rho(nv[1:],scores)
                        # Positions where the queried channel is a non-WT
                        # channel of the primary template, avoiding saturation.
                        nonwt=rr[0]['reference_oriented'][kk]!=base
                        near.append({'locus':gene,'source_direction':direction,'plate':plate,'component':side,'metric':label,
                                     'offset_from_component_edit':delta,'primary_ref_position_1':kk+1,
                                     'queried_original_channel':base,'channel_is_nonWT_of_primary':nonwt,
                                     'C_signal_pct':nv[0],**{f'group_{g}_signal_pct':nv[int(g)] for g in '1234'},
                                     'score_signal_spearman':nr})
                        if delta and nonwt and np.isfinite(nr):neighbors.append(nr)
                    row={'locus':gene,'source_direction':direction,'plate':plate,'component':side,'metric':label,
                         'C_signal_pct':vals[0],**{f'group_{g}_signal_pct':vals[int(g)] for g in '1234'},
                         'score_signal_spearman':rs,
                         'group1_minus_group4_signal_pp':vals[1]-vals[4] if vals[1] is not None and vals[4] is not None else None,
                         'nearby_nonWT_channel_positions':len(neighbors),
                         'nearby_positions_rho_ge_0_8':sum(x>=.799999 for x in neighbors),
                         'opposite_ALT_overlaps_primary_WT':side=='opposite' and sec['ALT_overlaps_primary_WT']=='True'}
                    summary.append(row)
for name,rows in [('两处目标梯度核对.tsv',summary),('两处邻域梯度核对.tsv',near)]:
    with (OUT/name).open('w',encoding='utf-8-sig') as h:
        w=csv.DictWriter(h,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)

fig,axs=plt.subplots(3,4,figsize=(19,10),layout='constrained')
for i,gene in enumerate(['FANCF','EMX1','HEK3']):
    for j,(direction,side) in enumerate([(d,s) for d in 'FR' for s in ['primary','opposite']]):
        ax=axs[i,j]
        for plate,marker,ls in [(1,'o','-'),(2,'s','--')]:
            for metric,color in [('height','#2670ab'),('area','#d67b22')]:
                r=next(x for x in summary if x['locus']==gene and x['source_direction']==direction and x['plate']==plate and x['component']==side and x['metric']==metric)
                y=[r[f'group_{g}_signal_pct']-r['C_signal_pct'] if r[f'group_{g}_signal_pct'] is not None else np.nan for g in '1234']
                ax.plot(range(1,5),y,c=color,marker=marker,ls=ls,lw=1,ms=4,label=f'{metric}, plate {plate}')
        ax.axhline(0,c='gray',lw=.7);ax.set_xticks(range(1,5));ax.grid(axis='y',alpha=.2)
        ax.set_xlabel('Group 1 (predicted high) to 4 (low)')
        ax.set_ylabel('ALT signal minus same-plate C (pp)')
        suffix=' [ALT confounded]' if side=='opposite' and gene!='HEK3' else ''
        ax.set_title(f'{gene} / source {direction} / {side}{suffix}',fontsize=10)
        ax.spines[['right','top']].set_visible(False)
        if i==0 and j==0:ax.legend(fontsize=7,ncol=2)
fig.suptitle('Original target and reoriented opposite-component target: matched-control signal changes\nThese curves are NOT editing efficiencies. Components from one AB1 are not independent replicates.',fontsize=13)
fig.savefig(OUT/'两处目标_组别梯度对照.png',dpi=165);plt.close(fig)

print('Design mapping')
for gene in ['FANCF','EMX1','HEK3']:
    print(gene,[round(score[gene,g],4) for g in '1234'])
print('Spearman by plate1/2')
for gene in ['FANCF','EMX1','HEK3']:
    for side in ['primary','opposite']:
        for d in 'FR':
            for metric in ['height','area']:
                sel=[x for x in summary if x['locus']==gene and x['component']==side and x['source_direction']==d and x['metric']==metric]
                print(gene,side,d,metric,[(round(x['score_signal_spearman'],2),round(x['group1_minus_group4_signal_pp'],2) if x['group1_minus_group4_signal_pp'] is not None else None,x['nearby_positions_rho_ge_0_8'],x['nearby_nonWT_channel_positions']) for x in sel])
