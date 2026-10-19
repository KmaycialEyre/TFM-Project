"""Exploratory matched-control recovery of paired Sanger substitution signals.

Fits nuisance response OUTSIDE both the original and opposite-component edit
positions. Uses signed WT-to-ALT exchange, never clips negative estimates into
apparently plausible editing fractions. Output units are fluorescence pp.
No TFM scores or group ordering enter any fitting step.
"""
from pathlib import Path
import json,csv
import numpy as np
from scipy.stats import spearmanr

WORK=Path(__file__).resolve().parent
BASE=WORK.parents[1]
OLD=BASE/'分析过程/Sanger分析_20260923'
OUT=BASE/'交付文件/Sanger数学恢复_20260924'
OUT.mkdir(parents=True,exist_ok=True)
DATA=json.loads((OLD/'traces.json').read_text())
REFS=json.loads((BASE/'交付文件/PCR条码设计_20260831/design_release.json').read_text())['references']
DIAG=list(csv.DictReader((OLD/'strand_diagnostic.tsv').open(),delimiter='\t'))
B='ACGT';COMP=str.maketrans('ACGT','TGCA');EYE=np.eye(4)
RC=lambda s:s.translate(COMP)[::-1]
MODELS=['channel_affine','channel_position','channel_phase','template_adjusted']
LOOK={(r['locus'],r['direction'],r['plate'],r['group']):r for r in DATA}

def prepare(r,c,metric):
    ref=REFS[r['locus']];wt=ref['amplicon_WT'];n=len(wt)
    phase=int(next(x for x in DIAG if x['locus']==r['locus'] and x['direction']==r['direction'] and x['signal_metric']==metric and x['secondary_model']=='opposite')['phase_from_C1'])
    spacer=2 if r['locus']=='HEK3' else 0
    offset=spacer if r['direction']=='R' else 0
    main=wt if r['direction']=='F' else RC(wt)
    sec=('AC' if spacer else '')+RC(wt) if r['direction']=='F' else wt
    sm={int(k):int(v) for k,v in r['map_ref0_call0'].items()};cm={int(k):int(v) for k,v in c['map_ref0_call0'].items()}
    ks=np.array([k for k in range(30,n-15) if k in sm and k in cm and sm[k]>=35 and cm[k]>=35 and 0<=k+offset+phase<len(sec)])
    ys=np.array([r[metric][sm[k]] for k in ks]);yc=np.array([c[metric][cm[k]] for k in ks])
    deriv=np.gradient(yc,ks,axis=0)
    pm=np.array([B.index(main[k]) for k in ks]);ss=np.array([B.index(sec[k+offset+phase]) for k in ks])
    def positions(p0):
        kp=p0 if r['direction']=='F' else n-1-p0
        so=n-1-p0+spacer if r['direction']=='F' else p0
        ko=so-offset-phase
        return kp,ko
    return ks,ys,yc,deriv,pm,ss,positions

def robust_lstsq(x,y):
    # Iteratively reweighted Huber regression; weak ridge stabilizes nuisance
    # fits. Intercept is unpenalized. No target observations enter the fit.
    weights=np.ones(len(y));ridge=np.eye(x.shape[1])*1e-5;ridge[0,0]=0
    for _ in range(6):
        coef=np.linalg.solve(x.T@(weights[:,None]*x)+ridge,x.T@(weights*y))
        residual=y-x@coef
        scale=1.4826*np.median(np.abs(residual-np.median(residual)))+1e-4
        weights=np.minimum(1,1.5*scale/np.maximum(np.abs(residual),1e-8))
    return coef

def evaluate(prepared,p0,wtplus,altplus,direction,model,exclusion):
    ks,ys,yc,deriv,pm,ss,positions=prepared
    kp,ko=positions(p0)
    if kp not in ks or ko not in ks:return None
    keep=(abs(ks-kp)>exclusion)&(abs(ks-ko)>exclusion)
    if keep.sum()<45:return None
    delta=[];prediction=np.zeros_like(ys)
    for b in range(4):
        cols=[np.ones(len(ks)),yc[:,b]]
        if model=='channel_position':cols.append((ks-ks.mean())/len(ks))
        if model=='channel_phase':cols.append(deriv[:,b])
        if model=='template_adjusted':cols.extend([(pm==b).astype(float),(ss==b).astype(float)])
        x=np.column_stack(cols)
        coef=robust_lstsq(x[keep],ys[keep,b]);prediction[:,b]=x@coef
    residual=ys-prediction
    for side,k in [('primary',kp),('opposite',ko)]:
        reverse=(direction=='R') if side=='primary' else (direction=='F')
        wb=wtplus.translate(COMP) if reverse else wtplus
        ab=altplus.translate(COMP) if reverse else altplus
        i=int(np.flatnonzero(ks==k)[0]);dw=100*residual[i,B.index(wb)];da=100*residual[i,B.index(ab)]
        delta.append({'ALT_change_pp':float(da),'WT_change_pp':float(dw),'exchange_pp':float((da-dw)/2),
                      'ALT_up_and_WT_down':bool(da>0 and dw<0)})
    return {'primary':delta[0],'opposite':delta[1],
            'joint_exchange_pp':(delta[0]['exchange_pp']+delta[1]['exchange_pp'])/2,
            'both_components_expected_sign':delta[0]['ALT_up_and_WT_down'] and delta[1]['ALT_up_and_WT_down'],
            'training_positions':int(keep.sum()),'background_rmse':float(np.sqrt(np.mean(residual[keep]**2)))}

rows=[];nullrows=[]
for idx,r in enumerate(DATA):
    ref=REFS[r['locus']];wt=ref['amplicon_WT'];p0=ref['edit_amplicon_position_1']-1
    other=3-r['plate']
    baselines=[other] if r['group']=='C' else [r['plate'],other]
    for cp in baselines:
        c=LOOK[r['locus'],r['direction'],cp,'C']
        for metric in ['fractions','area_fractions']:
            prep=prepare(r,c,metric)
            for model in MODELS:
                for exclusion in [5,10]:
                    result=evaluate(prep,p0,ref['ref_allele_plus'],ref['alt_allele_plus'],r['direction'],model,exclusion)
                    if result is None:continue
                    row={'sample':r['sample'],'locus':r['locus'],'group':r['group'],'plate':r['plate'],'direction':r['direction'],
                         'control_plate':cp,'control_relation':'same_plate' if cp==r['plate'] else 'other_plate',
                         'metric':metric,'model':model,'exclusion_radius':exclusion,
                         'joint_exchange_pp':result['joint_exchange_pp'],'both_components_expected_sign':result['both_components_expected_sign'],
                         'training_positions':result['training_positions'],'background_rmse':result['background_rmse']}
                    for side in ['primary','opposite']:
                        for key,val in result[side].items():row[side+'_'+key]=val
                    # Empirical pseudo-targets have the same reference and ALT
                    # letters, but lie away from both true edit observation sites.
                    pseudo=[]
                    if exclusion==10 and model in ['channel_affine','template_adjusted']:
                        p_real,o_real=prep[-1](p0)
                        for q0 in range(35,len(wt)-35):
                            if wt[q0]!=ref['ref_allele_plus'] or abs(q0-p0)<=15:continue
                            qp,qo=prep[-1](q0)
                            if min(abs(qp-p_real),abs(qp-o_real),abs(qo-p_real),abs(qo-o_real))<=10:continue
                            null=evaluate(prep,q0,wt[q0],ref['alt_allele_plus'],r['direction'],model,exclusion)
                            if null is not None:
                                pseudo.append(null['joint_exchange_pp'])
                                nullrows.append({'sample':r['sample'],'direction':r['direction'],'control_plate':cp,'metric':metric,
                                                 'model':model,'pseudo_amplicon_position_1':q0+1,'joint_exchange_pp':null['joint_exchange_pp']})
                    row['pseudo_target_count']=len(pseudo)
                    row['pseudo_target_median_pp']=float(np.median(pseudo)) if pseudo else None
                    row['pseudo_target_95pct_pp']=float(np.quantile(pseudo,.95)) if pseudo else None
                    row['target_exceeds_pseudo_95pct']=bool(result['joint_exchange_pp']>np.quantile(pseudo,.95)) if len(pseudo)>=8 else None
                    rows.append(row)
    if idx%10==9:print('Processed',idx+1,'/',len(DATA),flush=True)

def save(name,rs):
    with (OUT/name).open('w',encoding='utf-8-sig') as h:
        w=csv.DictWriter(h,fieldnames=list(rs[0]),delimiter='\t');w.writeheader();w.writerows(rs)
save('对照校正恢复_全部模型.tsv',rows);save('伪目标位点经验背景.tsv',nullrows)

summaries=[]
for r in DATA:
    sel=[x for x in rows if x['sample']==r['sample'] and x['direction']==r['direction']]
    if not sel:continue
    scores=np.array([x['joint_exchange_pp'] for x in sel])
    s={'sample':r['sample'],'locus':r['locus'],'group':r['group'],'plate':r['plate'],'direction':r['direction'],
       'model_specifications':len(sel),'median_exchange_pp':float(np.median(scores)),
       'min_exchange_pp':float(scores.min()),'max_exchange_pp':float(scores.max()),
       'fraction_positive':float(np.mean(scores>0)),
       'fraction_both_components_expected_sign':float(np.mean([x['both_components_expected_sign'] for x in sel])),
       'editing_efficiency':'not_calibrated'}
    summaries.append(s)
save('恢复结果_稳健性汇总.tsv',summaries)
grad=[]
for gene in ['FANCF','EMX1','HEK3']:
    for plate in [1,2]:
        for direction in 'FR':
            ss=[next((x for x in summaries if x['sample']==f'{gene}-{g}-{plate}' and x['direction']==direction),None) for g in '1234']
            vals=[x['median_exchange_pp'] if x else None for x in ss]
            grad.append({'locus':gene,'plate':plate,'direction':direction,**{f'group_{g}_median_exchange_pp':vals[int(g)-1] for g in '1234'},
                         'spearman_expected_order':float(spearmanr([4,3,2,1],vals).statistic) if all(x is not None for x in vals) else None})
save('恢复后梯度.tsv',grad)

# Non-circular plumbing tests: reverse-complement involution; self-control zero;
# inject a known channel-exchange signal only at held-out target positions.
checks=[]
for gene in ['FANCF','EMX1','HEK3']:
    for d in 'FR':
        r=LOOK[gene,d,1,'C'];ref=REFS[gene];p0=ref['edit_amplicon_position_1']-1
        prep=prepare(r,r,'fractions')
        base=evaluate(prep,p0,ref['ref_allele_plus'],ref['alt_allele_plus'],d,'channel_affine',10)
        if base is None:continue
        assert abs(base['joint_exchange_pp'])<.01
        synthetic=list(prep);synthetic[1]=synthetic[1].copy();ks=prep[0]
        for side,k in zip(['primary','opposite'],prep[-1](p0)):
            reverse=(d=='R') if side=='primary' else (d=='F')
            wb=ref['ref_allele_plus'].translate(COMP) if reverse else ref['ref_allele_plus']
            ab=ref['alt_allele_plus'].translate(COMP) if reverse else ref['alt_allele_plus']
            i=int(np.flatnonzero(ks==k)[0]);synthetic[1][i,B.index(ab)]+=.02;synthetic[1][i,B.index(wb)]-=.02
        injected=evaluate(synthetic,p0,ref['ref_allele_plus'],ref['alt_allele_plus'],d,'channel_affine',10)
        assert abs(injected['joint_exchange_pp']-base['joint_exchange_pp']-2)<1e-6
        checks.append({'locus':gene,'direction':d,'self_control_exchange_pp':base['joint_exchange_pp'],
                       'injected_signed_signal_pp':2,'recovered_increment_pp':injected['joint_exchange_pp']-base['joint_exchange_pp'],
                       'scope':'algebraic unit test, not biological detection calibration'})
(OUT/'算法自检.json').write_text(json.dumps(checks,ensure_ascii=False,indent=2))
print('Wrote',len(rows),'target fits;',len(nullrows),'pseudo-target fits;',len(checks),'algebraic unit tests.')
print('Reciprocal control results:',[(s['sample'],s['direction'],round(s['median_exchange_pp'],2),round(s['min_exchange_pp'],2),round(s['max_exchange_pp'],2)) for s in summaries if s['group']=='C'])
for x in grad:print(x)
