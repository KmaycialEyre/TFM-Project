"""Audit ABIF instrument flags and KB fitted secondary-peak metadata.
Raw scan coordinates are NOT assumed identical to processed PLOC coordinates.
"""
from pathlib import Path
import json,csv
import numpy as np
from Bio import SeqIO
from collections import Counter

WORK=Path(__file__).resolve().parent;BASE=WORK.parents[1]
OLD=BASE/'分析过程/Sanger分析_20260923';OUT=BASE/'交付文件/Sanger数学恢复_20260924'
DATA=json.loads((OLD/'traces.json').read_text())
SECONDARY=list(csv.DictReader((BASE/'交付文件/Sanger分析_20260923/反向杂峰复核/反向杂峰目标位点核对.tsv').open(encoding='utf-8-sig'),delimiter='\t'))
COMP=str.maketrans('ACGT','TGCA')
rows=[];peakrows=[];rawexamples=[]
for r in DATA:
    a=SeqIO.read(BASE/'王赫逸_2180510844_测序结果'/r['file'],'abi').annotations['abif_raw']
    raw=np.array([a[f'DATA{i}'] for i in range(1,5)]).T
    off=np.asarray(a.get('OfSc1',[]),dtype=int);sat=np.asarray(a.get('Satd1',[]),dtype=int)
    clip=np.flatnonzero(np.any(raw==32767,axis=1))
    warning=a.get('BcRs1',b'').decode(errors='replace')
    row={'sample':r['sample'],'locus':r['locus'],'group':r['group'],'plate':r['plate'],'direction':r['direction'],
         'raw_max':int(raw.max()),'raw_channel_points_ge_32000':int(np.sum(raw>=32000)),
         'raw_channel_points_at_32767':int(np.sum(raw==32767)),'clipped_raw_scan_count':len(clip),
         'OfSc_flagged_scan_count':len(off),'Satd_flagged_scan_count':len(sat),
         'first_OfSc_raw_scan':int(off.min()) if len(off) else None,'last_OfSc_raw_scan':int(off.max()) if len(off) else None,
         'OfSc_raw_scans_after_2500':int(np.sum(off>2500)),'OfSc_raw_scans_after_3000':int(np.sum(off>3000)),
         'overflow_recovery_tags_present':any(k.startswith(('OvrI','OvrV')) for k in a),
         'basecaller_message':warning,'instrument_model':a.get('MODL1',b'').decode(errors='replace'),
         'dye_set':a.get('DySN1',b'').decode(errors='replace'),
         'run_date':str(a.get('RUND1')),'run_time':str(a.get('RUNT1')),
         'raw_processed_target_mapping':'not_established; do not assign offscale to a genomic base',
         'file':r['file']}
    rows.append(row)
    sec=next(x for x in SECONDARY if x['sample']==r['sample'] and x['source_direction']==r['direction'])
    for part,q in [('primary',r['edit_basecall_1']-1 if r['edit_mapped'] else None),
                   ('opposite',int(sec['secondary_target_basecall_1'])-1 if sec['secondary_target_basecall_1'] else None)]:
        if q is None:continue
        wt=r['WT'] if part=='primary' else r['WT'].translate(COMP)
        alt=r['ALT'] if part=='primary' else r['ALT'].translate(COMP)
        b1=a['PBAS2'].decode()[q];b2=a['P2BA1'].decode()[q];v1=a['P1AM1'][q];v2=a['P2AM1'][q]
        two={b1,b2}=={wt,alt};ampalt=(v1 if b1==alt else 0)+(v2 if b2==alt else 0)
        peakrows.append({'sample':r['sample'],'locus':r['locus'],'group':r['group'],'plate':r['plate'],'direction':r['direction'],
                         'component':part,'basecall_position_1':q+1,'expected_WT':wt,'expected_ALT':alt,
                         'KB_primary_base':b1,'KB_secondary_base':b2,'KB_primary_amplitude':v1,'KB_secondary_amplitude':v2,
                         'KB_secondary_scan_offset':a['P2RL1'][q]/100,
                         'WT_ALT_are_exact_top_two':two,
                         'ALT_fraction_of_KB_two_amplitudes_pct':100*ampalt/(v1+v2) if two and v1+v2 else None,
                         'not_editing_efficiency':True})
    if r['sample'] in ['FANCF-C-1','EMX1-C-1','HEK3-C-1','HEK3-1-2'] and r['direction']=='F':
        rawexamples.append({'sample':r['sample'],'direction':r['direction'],'channels':raw[1700:5100].tolist(),
                            'raw_scan_start':1700,'OfSc':off.tolist(),'Satd':sat.tolist()})

for name,rs in [('仪器原始信号审计.tsv',rows),('KB主次峰拟合复核.tsv',peakrows)]:
    with (OUT/name).open('w',encoding='utf-8-sig') as h:
        w=csv.DictWriter(h,fieldnames=list(rs[0]),delimiter='\t');w.writeheader();w.writerows(rs)
(WORK/'raw_examples.json').write_text(json.dumps(rawexamples))
summary={'total_reads':len(rows),'with_OfSc':sum(x['OfSc_flagged_scan_count']>0 for x in rows),
         'with_Satd':sum(x['Satd_flagged_scan_count']>0 for x in rows),
         'with_32767_clipping':sum(x['raw_channel_points_at_32767']>0 for x in rows),
         'with_OfSc_after_3000':sum(x['OfSc_raw_scans_after_3000']>0 for x in rows),
         'with_overflow_recovery_tags':sum(x['overflow_recovery_tags_present'] for x in rows),
         'warning_counts':{msg:sum(msg in x['basecaller_message'] for x in rows) for msg in ['Failed estimation of average peak spacing','Failed estimation of average peak width','Failed estimation of spacing curve','Analysis stopped due to low signal condition']},
         'by_locus':{g:{'reads':sum(x['locus']==g for x in rows),'OfSc':sum(x['locus']==g and x['OfSc_flagged_scan_count']>0 for x in rows),'clipped32767':sum(x['locus']==g and x['raw_channel_points_at_32767']>0 for x in rows)} for g in ['FANCF','EMX1','HEK3']}}
(OUT/'仪器审计汇总.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2))
print(json.dumps(summary,indent=2))
for g in ['FANCF','EMX1','HEK3']:
    for d in 'FR':
        for part in ['primary','opposite']:
            rr=[x for x in peakrows if x['locus']==g and x['direction']==d and x['component']==part]
            print(g,d,part,[(x['sample'],round(x['ALT_fraction_of_KB_two_amplitudes_pct'],1) if x['ALT_fraction_of_KB_two_amplitudes_pct'] is not None else 'third_channel') for x in rr])
