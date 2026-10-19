"""Target-specificity and actual-template/design checks; no biological p values."""
from pathlib import Path
import json,csv
import numpy as np

W=Path(__file__).resolve().parent;BASE=W.parents[1]
OUT=BASE/'交付文件/Sanger重测分析_20260928'
D=json.loads((W/'traces.json').read_text())
REFS=json.loads((BASE/'交付文件/PCR条码设计_20260831/design_release.json').read_text())['references']
DESIGN=BASE.parent/'01_引导RNA设计/分析过程/selected_tfm_gradient16.json'
design=json.loads(DESIGN.read_text())
RC=lambda s:s.translate(str.maketrans('ACGT','TGCA'))[::-1]
B='ACGT'

def save(name,rs):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rs[0]),delimiter='\t');w.writeheader();w.writerows(rs)

rows=[];details=[]
for r in D:
    if r['group']=='C':continue
    c=next(x for x in D if x['locus']==r['locus'] and x['group']=='C' and x['plate']==r['plate'])
    e=r['target_amplicon_pos1']-1;ai=B.index(r['ALT']);qi=r['target_call_pos1']-1;cqi=c['target_call_pos1']-1
    for metric,label in [('fractions','height'),('narrow_fractions','narrow'),('area_fractions','area')]:
        vals=[]
        for k,q in r['map_ref0_call0'].items():
            i=int(k);cq=c['map_ref0_call0'].get(k)
            if cq is None or not 35<=i<len(r['reference'])-20 or abs(i-e)<=5:continue
            if r['reference'][i]!=r['WT'] or r['quality'][q]<20 or c['quality'][cq]<20:continue
            if r['sequence'][q]!=r['reference'][i] or c['sequence'][cq]!=r['reference'][i]:continue
            delta=100*(r[metric][q][ai]-c[metric][cq][ai]);vals.append(delta)
            details.append({'sample':r['sample'],'locus':r['locus'],'plate':r['plate'],'group':r['group'],
                            'metric':label,'background_amplicon_pos1':i+1,'signal_difference_pp':delta})
        target=100*(r[metric][qi][ai]-c[metric][cqi][ai]);v=np.array(vals)
        rows.append({'sample':r['sample'],'locus':r['locus'],'plate':r['plate'],'group':r['group'],
             'metric':label,'target_difference_pp':target,'background_positions':len(v),
             'background_median_difference_pp':float(np.median(v)),
             'target_minus_background_median_pp':float(target-np.median(v)),
             'background_p95_difference_pp':float(np.percentile(v,95)),
             'background_positions_ge_target':int(np.sum(v>=target)),
             'interpretation':'same-WT/channel empirical diagnostic; not a significance test or editing efficiency'})
save('同碱基背景核对.tsv',rows);save('同碱基背景_逐位置.tsv',details)

variant_rows=[]
for r in D:
    if r['locus'] not in ['FANCF','HEK3']:continue
    pos=145 if r['locus']=='FANCF' else 126;q=r['map_ref0_call0'][str(pos-1)]
    variant_rows.append({'sample':r['sample'],'locus':r['locus'],'group':r['group'],'plate':r['plate'],
         'amplicon_position_1':pos,'target_offset':pos-r['target_amplicon_pos1'],
         'reference':'G','main_called_base':r['sequence'][q],
         **{f'{b}_height_signal_pct':100*r['fractions'][q][i] for i,b in enumerate(B)}})
save('背景差异位点_四通道信号.tsv',variant_rows)

maps=[]
for z in design['selected_records']:
    gene=z['locus']
    if gene not in ['FANCF','HEK3']:continue
    ref=REFS[gene];wt=ref['amplicon_WT'];ed=ref['amplicon_programmed_edit'];v=145 if gene=='FANCF' else 126
    out={'locus':gene,'gradient_level':z['gradient_level'],'original_rank':z['rank'],
         'background_variant_amplicon_pos1':v,'reference_base_at_variant':wt[v-1],
         'observed_major_base_in_both_controls':'A','RTT_sequence_5to3':z['rtt']}
    for name,sequence,target in [('spacer',z['spacer'],wt),('PBS',z['pbs'],wt),('RTT',z['rtt'],ed)]:
        matches=[]
        for strand,s in [('direct',sequence),('reverse_complement',RC(sequence))]:
            for i in range(len(target)-len(s)+1):
                if target[i:i+len(s)]==s:matches.append((i,i+len(s),strand))
        assert len(matches)==1,(gene,name,matches)
        start,end,strand=matches[0]
        out[name+'_amplicon_start1']=start+1;out[name+'_amplicon_end1']=end
        out[name+'_sequence_orientation']=strand;out[name+'_contains_background_variant']=start<v<=end
    maps.append(out)
save('背景差异与pegRNA区域映射.tsv',maps)
print('EMX1-1 target vs same-G T-channel background')
for r in rows:
    if r['locus']=='EMX1' and r['group']=='1' and r['metric']=='height':print(r)
print('Design overlap')
for r in maps:print(r['locus'],r['gradient_level'],r['RTT_amplicon_start1'],r['RTT_amplicon_end1'],r['RTT_contains_background_variant'])
