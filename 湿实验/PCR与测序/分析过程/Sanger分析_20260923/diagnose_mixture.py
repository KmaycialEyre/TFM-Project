"""Exploratory strand-mixture diagnostics; NOT editing-rate deconvolution.

Fit controls only, excluding the programmed edit +/-10 reference bases.
Select phase on plate 1 and evaluate the frozen phase on plate 2.
All source AB1 files remain untouched. Run with system Python (numpy/scipy).
"""
from pathlib import Path
import csv, json, hashlib, sys
import numpy as np
from scipy.optimize import nnls

WORK=Path(__file__).resolve().parent
BASE=WORK.parents[1]
DEST=BASE/'交付文件/Sanger分析_20260923'
DEST.mkdir(parents=True,exist_ok=True)
DATA=json.loads((WORK/'traces.json').read_text())
REFS=json.loads((BASE/'交付文件/PCR条码设计_20260831/design_release.json').read_text())['references']
HANDLES=json.loads((BASE/'分析过程/PCR通用Handle设计过程_20260915/handle_release.json').read_text())
BASES='ACGT'
EYE=np.eye(4)
RC=lambda s:s.translate(str.maketrans('ACGT','TGCA'))[::-1]
SHORT={'F':'CCCTACACGACGCTCTTCCGATCT','R':'TTCAGACGTGTGCTCTTCCGATCT'}

def get(r,mode,metric):
    wt=REFS[r['locus']]['amplicon_WT']
    primary=wt if r['direction']=='F' else RC(wt)
    offset=2 if r['direction']=='R' and r['locus']=='HEK3' else 0
    opposite=('AC' if r['locus']=='HEK3' else '')+RC(wt) if r['direction']=='F' else wt
    # Full read sequences from each handle's 3' terminus. For a same-strand
    # phase alternative include the initial reverse HEK3 AC spacer as well.
    secondary=opposite if mode=='opposite' else ('AC'*bool(offset)+primary)
    pairs=[(int(k),int(v)) for k,v in r['map_ref0_call0'].items()
           if 35<=int(k)<len(wt)-15 and int(v)>=40 and abs(int(k)-r['edit_oriented_ref0'])>10]
    pairs=[(k,q) for k,q in pairs if 12<=k+offset<len(secondary)-12]
    ks=np.array([k for k,q in pairs]); qs=np.array([q for k,q in pairs])
    a=np.array([BASES.index(primary[k]) for k in ks])
    y=np.array(r[metric])[qs]
    return ks,a,y,secondary,offset

def matrix(a,b=None):
    cols=[EYE[a].ravel()]
    if b is not None:cols.append(EYE[b].ravel())
    cols.append(np.full(len(a)*4,.25))
    return np.column_stack(cols)

def fit(r,mode,metric,shift=None,coef=None):
    ks,a,y,secondary,offset=get(r,mode,metric)
    x0=matrix(a);c0=nnls(x0,y.ravel())[0];mse0=float(np.mean((x0@c0-y.ravel())**2))
    phases=range(-10,11) if shift is None else [shift]
    models=[]
    for phase in phases:
        if mode=='same' and phase==0:continue
        b=np.array([BASES.index(secondary[k+offset+phase]) for k in ks])
        x=matrix(a,b);c=nnls(x,y.ravel())[0] if coef is None else np.asarray(coef)
        mse=float(np.mean((x@c-y.ravel())**2))
        nonref=y.copy();nonref[np.arange(len(a)),a]=-1
        observed=np.argmax(nonref,axis=1);different=a!=b
        support=float(np.mean(observed[different]==b[different]))
        models.append(dict(shift=int(phase),mse=mse,baseline_mse=mse0,
                           relative_mse_reduction=1-mse/mse0,
                           coefficients=c.tolist(),n_positions=len(a),n_distinct=int(different.sum()),
                           secondary_base_match_fraction=support))
    return min(models,key=lambda m:m['mse'])

rows=[];rng=np.random.default_rng(20260923)
for locus in ['FANCF','EMX1','HEK3']:
    for direction in 'FR':
        controls=[next(r for r in DATA if r['locus']==locus and r['group']=='C' and r['direction']==direction and r['plate']==p) for p in (1,2)]
        for metric in ['fractions','area_fractions']:
            for mode in ['opposite','same']:
                train=fit(controls[0],mode,metric)
                valid=fit(controls[1],mode,metric,shift=train['shift'])
                transfer=fit(controls[1],mode,metric,shift=train['shift'],coef=train['coefficients'])
                ks,a,y,secondary,offset=get(controls[1],mode,metric)
                b=np.array([BASES.index(secondary[k+offset+train['shift']]) for k in ks])
                nonref=y.copy();nonref[np.arange(len(a)),a]=-1;observed=np.argmax(nonref,axis=1)
                perm=[]
                for _ in range(2000):
                    shuffled=rng.permutation(b);mask=shuffled!=a
                    perm.append(np.mean(observed[mask]==shuffled[mask]))
                perm=np.asarray(perm)
                target_k=controls[1]['edit_oriented_ref0']+offset+train['shift']
                row={'locus':locus,'direction':direction,'signal_metric':metric,'secondary_model':mode,
                     'phase_from_C1':train['shift'],'C1_match_fraction':train['secondary_base_match_fraction'],
                     'C2_match_fraction':valid['secondary_base_match_fraction'],
                     'C2_n_distinct_positions':valid['n_distinct'],
                     'C2_permuted_match_median':float(np.median(perm)),
                     'C2_permuted_match_95pct':float(np.quantile(perm,.95)),
                     'C2_permutation_p_exploratory':float((1+np.sum(perm>=valid['secondary_base_match_fraction']))/(len(perm)+1)),
                     'C1_mse_reduction':train['relative_mse_reduction'],
                     'C2_mse_reduction_refit_weights':valid['relative_mse_reduction'],
                     'C2_mse_reduction_fixed_C1_weights':transfer['relative_mse_reduction'],
                     'secondary_base_at_target':secondary[target_k],
                     'target_WT':controls[1]['WT'],'target_ALT':controls[1]['ALT'],
                     'diagnostic_only_not_editing_efficiency':True}
                rows.append(row)

with (WORK/'strand_diagnostic.tsv').open('w') as h:
    writer=csv.DictWriter(h,fieldnames=list(rows[0]),delimiter='\t');writer.writeheader();writer.writerows(rows)
for r in rows:
    if r['signal_metric']=='fractions':print(r)

# Audit current order against the computational release, without changing it.
sys.path.insert(0,str(WORK/'依赖'))
import xlrd
order=BASE/'最终引物.xls'
sheet=xlrd.open_workbook(str(order)).sheet_by_name('引物合成订购表')
orders={str(sheet.cell_value(i,1)):str(sheet.cell_value(i,2)).strip().upper() for i in range(sheet.nrows)}
primer_checks=[]
for o in HANDLES['oligos']:
    ref=REFS[o['locus']];core=o['genomic_core'];wt=ref['amplicon_WT']
    match=wt.startswith(core) if o['direction']=='F' else wt.endswith(RC(core))
    assert match and orders[o['primer_id']]==o['order_sequence_5to3']
    primer_checks.append({'primer':o['primer_id'],'order_matches_release':True,'core_matches_reference_end':True,
                          'gene_specific_sequence_5to3':core,'core_length':len(core),
                          'edit_bases_after_core_3prime':ref['edit_bases_after_forward_3prime'] if o['direction']=='F' else ref['edit_bases_before_reverse_3prime']})
assert all(HANDLES['handles'][i]['sequence_5to3'].endswith(SHORT[d]) for i,d in enumerate('FR'))
suffix=0
for a,b in zip(SHORT['F'][::-1],SHORT['R'][::-1]):
    if a!=b:break
    suffix+=1
manifest={'user_confirmed_Sanger_primers_5to3':SHORT,'Sanger_primer_lengths':{d:len(s) for d,s in SHORT.items()},
          'shared_exact_3prime_suffix':SHORT['F'][-suffix:],'shared_suffix_length':suffix,
          'order_file':str(order),'order_sha256':hashlib.sha256(order.read_bytes()).hexdigest(),
          'primer_checks':primer_checks,
          'important_limitation':'Exploratory reference-guided mixture diagnostic; weights and target fluorescence are not allele fractions. No EditR/Tracy deconvolution claimed.'}
(WORK/'primer_and_method_audit.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2))

# Compact delivery rows, never assign editing efficiencies to contaminated traces.
trace_rows=list(csv.DictReader((WORK/'trace_summary.tsv').open(),delimiter='\t'))
by={(r['sample'],r['direction']):r for r in trace_rows}
sample_rows=[]
for locus in ['FANCF','EMX1','HEK3']:
    for plate in [1,2]:
        for group in ['C','1','2','3','4']:
            sample=f'{locus}-{group}-{plate}';f,r=[by[sample,d] for d in 'FR']
            out={'样品':sample,'位点':locus,'组别':group,'细胞板':plate,'细胞系':'HeLa',
                 '结论':'对照组亦存在广泛混峰' if group=='C' else '当前双向Sanger未提供可信的预定编辑阳性证据',
                 '编辑效率':'不可可靠估计'}
            for d,row in [('F',f),('R',r)]:
                for name,key in [('目标ALT峰高信号百分比','alt_height_fraction'),('目标ALT峰面积信号百分比','alt_area_fraction'),
                                 ('较同板对照峰高变化百分点','delta_alt_height_pp'),('较同板对照面积变化百分点','delta_alt_area_pp')]:
                    value=row[key]
                    out[d+'_'+name]=round(float(value)*(100 if key.endswith('fraction') else 1),3) if value else 'NA_定位不确定'
                out[d+'_目标碱基序号']=int(row['edit_basecall_1'])
                out[d+'_目标Q值']=int(row['edit_Q'])
                out[d+'_原始文件']=row['file']
            if sample=='HEK3-4-1':out['结论']+='；反向目标落于比对缺口，不量化'
            sample_rows.append(out)
with (DEST/'逐样品核对.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(sample_rows[0]),delimiter='\t');w.writeheader();w.writerows(sample_rows)
with (DEST/'逐条测序指标.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(trace_rows[0]),delimiter='\t');w.writeheader();w.writerows(trace_rows)
with (DEST/'反向混入诊断.tsv').open('w',encoding='utf-8-sig') as h:
    w=csv.DictWriter(h,fieldnames=list(rows[0]),delimiter='\t');w.writeheader();w.writerows(rows)
print('Verified order and exported',len(sample_rows),'sample rows;',len(trace_rows),'trace rows.')
