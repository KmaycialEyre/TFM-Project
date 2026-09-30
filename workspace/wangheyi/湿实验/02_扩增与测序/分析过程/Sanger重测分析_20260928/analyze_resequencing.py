"""Read-only analysis of 30 new_F AB1 files. Fluorescence ratios are not editing rates."""
from pathlib import Path
import json, re, csv, hashlib
from collections import Counter
import numpy as np
from Bio import SeqIO, Align
from scipy.signal import find_peaks
from scipy.stats import spearmanr

WORK = Path(__file__).resolve().parent
BASE = WORK.parents[1]
SOURCE = Path('/Users/kmaycial/Downloads/王赫逸_2180512413_测序结果')
OUT = BASE / '交付文件/Sanger重测分析_20260928'
REF = BASE / '交付文件/PCR条码设计_20260831/design_release.json'
EXPECTED = BASE / '交付文件/单端Sanger测序引物_20260924/预期单端测序序列_WT与EDIT.fasta'
B = 'ACGT'
RC = lambda s: s.translate(str.maketrans('ACGT', 'TGCA'))[::-1]

def native(x):
    if isinstance(x, np.ndarray): return x.tolist()
    if isinstance(x, np.generic): return x.item()
    raise TypeError(type(x))

def align(ref, seq):
    aa = Align.PairwiseAligner(mode='local', match_score=2, mismatch_score=-2.5,
                              open_gap_score=-6, extend_gap_score=-1)
    al = aa.align(ref, seq)[0]
    mp = {int(i):int(j) for (s,t),(u,v) in zip(*al.aligned)
          for i,j in zip(range(s,t), range(u,v))}
    return al, mp

def table(name, rows):
    if not rows: return
    with (OUT/name).open('w', encoding='utf-8-sig', newline='') as h:
        w=csv.DictWriter(h, fieldnames=list(rows[0]), delimiter='\t')
        w.writeheader(); w.writerows(rows)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    refs=json.loads(REF.read_text())['references']
    ext={r.id.split('_')[0]:str(r.seq) for r in SeqIO.parse(EXPECTED,'fasta') if '_WT_' in r.id}
    old=json.loads((BASE/'分析过程/Sanger分析_20260923/traces.json').read_text())
    rows=[]; traces=[]; positions=[]; variants=[]; alignment_text=[]
    for f in sorted(SOURCE.glob('*.ab1')):
        gene, group, plate=re.search(r'\(([^-]+)-([C1-4])-([12])\)_\[new_F\]',f.name).groups()
        plate=int(plate); rec=SeqIO.read(f,'abi'); raw=rec.annotations['abif_raw']
        seq=str(rec.seq); qual=np.array(rec.letter_annotations['phred_quality'])
        peaks=np.array(raw['PLOC2']); order=raw['FWO_1'].decode()
        trace=np.array([raw[f'DATA{9+order.index(b)}'] for b in B]).T.astype(float)
        values=trace[peaks]; fraction=values/np.maximum(values.sum(axis=1,keepdims=True),1)
        edges=np.r_[max(0,peaks[0]-(peaks[1]-peaks[0])//2),(peaks[:-1]+peaks[1:])//2,
                    min(len(trace),peaks[-1]+(peaks[-1]-peaks[-2])//2)]
        area=np.array([trace[edges[i]:edges[i+1]].sum(axis=0) for i in range(len(peaks))])
        af=area/np.maximum(area.sum(axis=1,keepdims=True),1)
        narrow=np.array([trace[max(0,p-2):p+3].sum(axis=0) for p in peaks])
        nf=narrow/np.maximum(narrow.sum(axis=1,keepdims=True),1)
        ref=refs[gene]; wt=ref['amplicon_WT']; edit=ref['amplicon_programmed_edit']; e=ref['edit_amplicon_position_1']-1
        assert len(wt)==len(edit) and [i for i in range(len(wt)) if wt[i]!=edit[i]]==[e]
        al,mp=align(wt,seq); ea,em=align(ext[gene],seq)
        q=mp.get(e); assert q is not None, f.name
        assert em.get(e+12)==q, 'Amplicon and independently extended-reference mappings disagree'
        ai,wi=B.index(edit[e]), B.index(wt[e])
        core=[j for i,j in mp.items() if 30<=i<len(wt)-20]
        flank=[(i,j) for i,j in mp.items() if 35<=i<len(wt)-20 and abs(i-e)>10]
        sf=np.sort(fraction[core],axis=1)
        matches=[]
        for g,rr in refs.items():
            for direction,ss in [('F',rr['amplicon_WT']),('R',RC(rr['amplicon_WT']))]:
                a,m=align(ss,seq);matches.append((float(a.score),g,direction))
        best=max(matches)
        rawtr=np.array([raw[f'DATA{i}'] for i in range(1,5)])
        off=np.asarray(raw.get('OfSc1',[])); sat=np.asarray(raw.get('Satd1',[]))
        mm=[]
        for i,j in mp.items():
            if 30<=i<len(wt)-20 and wt[i]!=seq[j]:
                vr={'sample':f'{gene}-{group}-{plate}','locus':gene,'group':group,'plate':plate,
                    'amplicon_pos1':i+1,'genome_pos1':ref['genomic_edit_position_1']+i-e,
                    'distance_from_edit':i-e,'reference':wt[i],'called':seq[j],'Q':int(qual[j]),
                    'signal_fractions':json.dumps(dict(zip(B,fraction[j].round(5)))),
                    'is_programmed_edit':i==e and seq[j]==edit[e]}
                variants.append(vr);mm.append(vr)
        # A peak in the expected ALT channel within two processed scans is a
        # morphology diagnostic only; it is not a validated positive-edit test.
        pp,_=find_peaks(trace[:,ai]); close=pp[np.abs(pp-peaks[q])<=2]
        row={'file':f.name,'sha256':hashlib.sha256(f.read_bytes()).hexdigest(),
             'sample':f'{gene}-{group}-{plate}','locus':gene,'group':group,'plate':plate,'direction':'F',
             'best_reference':best[1]+'_'+best[2], 'called_length':len(seq),
             'mapped_amplicon_bases':len(mp), 'amplicon_identity':float(np.mean([seq[j]==wt[i] for i,j in mp.items()])),
             'core_median_Q':float(np.median(qual[core])), 'core_Q20_fraction':float(np.mean(qual[core]>=20)),
             'core_mixed_fraction':float(np.mean(sf[:,-2]/np.maximum(sf[:,-1],1e-8)>=.2)),
             'flank_nonref_median_pct':float(100*np.median([1-fraction[j,B.index(wt[i])] for i,j in flank])),
             'target_amplicon_pos1':e+1,'target_genome_pos1':ref['genomic_edit_position_1'],
             'target_call_pos1':q+1,'target_called':seq[q],'target_Q':int(qual[q]),'WT':wt[e],'ALT':edit[e],
             'ALT_height_pct':float(100*fraction[q,ai]),'WT_height_pct':float(100*fraction[q,wi]),
             'ALT_area_pct':float(100*af[q,ai]),'WT_area_pct':float(100*af[q,wi]),
             'ALT_narrow_pct':float(100*nf[q,ai]),'WT_narrow_pct':float(100*nf[q,wi]),
             'ALT_peak_within_2scans':bool(len(close)),
             'closest_ALT_peak_offset_scans':int(pp[np.argmin(abs(pp-peaks[q]))]-peaks[q]) if len(pp) else None,
             'OfSc_scan_count':len(off),'Satd_scan_count':len(sat),'last_OfSc_scan':int(off.max()) if len(off) else None,
             'raw_max':int(rawtr.max()),'raw_points_at_32767':int(np.sum(rawtr==32767)),
             'run_date':str(raw.get('RUND1')),'run_time':str(raw.get('RUNT1')),
             'basecaller_warnings':raw.get('BcRs1',b'').decode(errors='replace'),
             'target_secondary_base':raw.get('P2BA1',b'').decode()[q],
             'target_KB_primary_amp':raw['P1AM1'][q],'target_KB_secondary_amp':raw['P2AM1'][q],
             'target_KB_secondary_offset':raw['P2RL1'][q]/100,
             'interpretation_unit':'fluorescence proportion, NOT editing efficiency'}
        for i,j in mp.items():
            positions.append({'sample':row['sample'],'locus':gene,'group':group,'plate':plate,
                'amplicon_pos1':i+1,'call_pos1':j+1,'Q':int(qual[j]),'WT':wt[i],'called':seq[j],
                **{f'height_{b}':float(fraction[j,k]) for k,b in enumerate(B)},
                **{f'area_{b}':float(af[j,k]) for k,b in enumerate(B)}})
        # Same locus/sample, homologous positions; the repeat run is technical,
        # not a new biological replicate.
        oldr=next(x for x in old if x['sample']==row['sample'] and x['direction']=='F')
        common=[(i,j,int(oldr['map_ref0_call0'][str(i)])) for i,j in flank if str(i) in oldr['map_ref0_call0']]
        oi=[o for i,j,o in common]; ni=[j for i,j,o in common]
        of=np.array(oldr['fractions'])[oi];ns=np.sort(fraction[ni],axis=1);os=np.sort(of,axis=1)
        row.update({'paired_positions':len(common),'old_median_Q_matched':float(np.median(np.array(oldr['quality'])[oi])),
                    'new_median_Q_matched':float(np.median(qual[ni])),
                    'old_mixed_pct_matched':float(100*np.mean(os[:,-2]/np.maximum(os[:,-1],1e-8)>=.2)),
                    'new_mixed_pct_matched':float(100*np.mean(ns[:,-2]/np.maximum(ns[:,-1],1e-8)>=.2))})
        rows.append(row)
        traces.append({**row,'sequence':seq,'quality':qual,'peaks':peaks,'trace':trace,
                       'map_ref0_call0':mp,'reference':wt,'fractions':fraction,'area_fractions':af,
                       'narrow_fractions':nf,'mismatches':mm})
        alignment_text.extend([f.name,str(al),str(ea),''])
    controls={(r['locus'],r['plate']):r for r in rows if r['group']=='C'}
    for r in rows:
        c=controls[r['locus'],r['plate']]
        for metric in ['height','area','narrow']:
            for allele in ['ALT','WT']:
                key=f'{allele}_{metric}_pct';r[f'delta_{allele}_{metric}_pp']=r[key]-c[key]
    groups=[]
    for gene in ['FANCF','EMX1','HEK3']:
        for group in '1234':
            rr=[next(r for r in rows if (r['locus'],r['group'],r['plate'])==(gene,group,p)) for p in [1,2]]
            gr={'locus':gene,'group':group}
            for metric in ['height','narrow','area']:
                for p,r in enumerate(rr,1):
                    for field in [f'ALT_{metric}_pct',f'delta_ALT_{metric}_pp',f'delta_WT_{metric}_pp']:
                        gr[f'plate{p}_{field}']=r[field]
            gr['both_plates_height_and_narrow_ALT_up_WT_down']=all(r[f'delta_ALT_{m}_pp']>0 and r[f'delta_WT_{m}_pp']<0 for r in rr for m in ['height','narrow'])
            groups.append(gr)
    variant_groups=[]
    for key in sorted(set((v['locus'],v['amplicon_pos1'],v['reference'],v['called']) for v in variants)):
        vv=[v for v in variants if (v['locus'],v['amplicon_pos1'],v['reference'],v['called'])==key]
        variant_groups.append({'locus':key[0],'amplicon_pos1':key[1],'genome_pos1':vv[0]['genome_pos1'],
                'distance_from_programmed_edit':vv[0]['distance_from_edit'],'reference':key[2],'called':key[3],
                'samples':len(vv),'controls':sum(v['group']=='C' for v in vv),'minimum_Q':min(v['Q'] for v in vv)})
    table('逐样品指标.tsv',rows);table('处理组相对C.tsv',groups);table('参考差异_逐样品.tsv',variants)
    table('参考差异_汇总.tsv',variant_groups);table('逐碱基信号.tsv',positions)
    (WORK/'traces.json').write_text(json.dumps(traces,default=native))
    (WORK/'alignments.txt').write_text('\n'.join(alignment_text))
    summary={'source':str(SOURCE),'source_files':dict(Counter(f.suffix for f in SOURCE.iterdir() if f.is_file())),
             'reads':len(rows),'new_primer':'ACACTCTTTCCCTACACGACG','user_confirmation':'same retained PCR samples; new primer only; C and 1-4 unchanged',
             'reference_sha256':hashlib.sha256(REF.read_bytes()).hexdigest(),
             'expected_extension_sha256':hashlib.sha256(EXPECTED.read_bytes()).hexdigest(),
             'all_targets_WT':all(r['target_called']==r['WT'] for r in rows),
             'all_locus_direction_correct':all(r['best_reference']==r['locus']+'_F' for r in rows),
             'target_Q_range':[min(r['target_Q'] for r in rows),max(r['target_Q'] for r in rows)],
             'offscale_files':sum(r['OfSc_scan_count']>0 for r in rows),
             'clipped_files':sum(r['raw_points_at_32767']>0 for r in rows),
             'by_locus':{g:{'reads':sum(r['locus']==g for r in rows),
                **{k:float(np.median([r[k] for r in rows if r['locus']==g])) for k in
                   ['old_median_Q_matched','new_median_Q_matched','old_mixed_pct_matched','new_mixed_pct_matched']}}
                for g in ['FANCF','EMX1','HEK3']},'shared_reference_differences':variant_groups}
    (OUT/'核验摘要.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2,default=native))
    print(json.dumps(summary,ensure_ascii=False,indent=2,default=native))
    for g in groups:
        print(g['locus'],g['group'],'delta H',[round(g[f'plate{p}_delta_ALT_height_pp'],3) for p in [1,2]],
              'delta narrow',[round(g[f'plate{p}_delta_ALT_narrow_pp'],3) for p in [1,2]],
              'joint',g['both_plates_height_and_narrow_ALT_up_WT_down'])

if __name__=='__main__':main()
