"""Read-only extraction and reference-anchored analysis of vendor AB1 traces.
Fractions below are fluorescence fractions, never allele/editing efficiencies.
"""
from pathlib import Path
import json, re, hashlib, csv
from collections import Counter
import numpy as np
from Bio import SeqIO, Align

BASE = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent
SOURCE = BASE / '王赫逸_2180510844_测序结果'
REF_FILE = BASE / '交付文件/PCR条码设计_20260831/design_release.json'
HANDLE_FILE = BASE / '分析过程/PCR通用Handle设计过程_20260915/handle_release.json'
B = 'ACGT'
COMP = str.maketrans('ACGT','TGCA')

def rc(s): return s.translate(COMP)[::-1]

def align_map(reference, called):
    aligner = Align.PairwiseAligner(mode='local',match_score=2,mismatch_score=-2.5,open_gap_score=-6,extend_gap_score=-1)
    aln = aligner.align(reference,called)[0]
    mapping = {}
    for (rs,re),(qs,qe) in zip(*aln.aligned):
        for ri,qi in zip(range(rs,re),range(qs,qe)): mapping[ri]=qi
    identity = np.mean([reference[i]==called[j] for i,j in mapping.items()])
    return aln, mapping, float(identity)

def safe(v):
    if isinstance(v,np.ndarray): return v.tolist()
    if isinstance(v,np.generic): return v.item()
    raise TypeError(type(v))

def main():
    OUT.mkdir(exist_ok=True,parents=True)
    refs=json.loads(REF_FILE.read_text())['references']
    handles=json.loads(HANDLE_FILE.read_text())
    hf,hr=[x['sequence_5to3'] for x in handles['handles']]
    results=[]; summaries=[]; positions=[]; fasta=[]; alignments=[]
    for file in sorted(SOURCE.glob('*.ab1')):
        locus,group,rep,direction=re.search(r'\(([^-]+)-([C1-4])-([12])\)_\[Handle_([FR])\]',file.name).groups()
        record=SeqIO.read(file,'abi'); raw=record.annotations['abif_raw']
        called=str(record.seq); qual=np.array(record.letter_annotations['phred_quality']); peaks=np.array(raw['PLOC2'])
        trace=np.array([raw[f'DATA{9+raw["FWO_1"].decode().index(b)}'] for b in B]).T.astype(float)
        values=trace[peaks]
        vmax=np.array([trace[max(0,p-2):p+3].max(axis=0) for p in peaks])
        edges=np.r_[max(0,peaks[0]-(peaks[1]-peaks[0])//2),(peaks[:-1]+peaks[1:])//2,min(len(trace),peaks[-1]+(peaks[-1]-peaks[-2])//2)]
        areas=np.array([trace[edges[i]:edges[i+1]].sum(axis=0) for i in range(len(peaks))])
        frac=values/np.maximum(values.sum(axis=1,keepdims=True),1)
        afrac=areas/np.maximum(areas.sum(axis=1,keepdims=True),1)
        mfrac=vmax/np.maximum(vmax.sum(axis=1,keepdims=True),1)
        ref=refs[locus]; wt=ref['amplicon_WT']; edited=ref['amplicon_programmed_edit']; n=len(wt)
        edit0=ref['edit_amplicon_position_1']-1
        if direction=='F':
            template=wt+('GT' if locus=='HEK3' else '')+rc(hr)
            oriented=wt; e=edit0; wtbase=wt[edit0]; altbase=edited[edit0]
        else:
            template=rc(wt)+rc(hf)
            oriented=rc(wt); e=n-1-edit0; wtbase=wt[edit0].translate(COMP); altbase=edited[edit0].translate(COMP)
        aln,mapping,identity=align_map(template,called)
        target_idx=mapping.get(e)
        edit_mapped=target_idx is not None
        if not edit_mapped:
            # Only a plotting anchor. Do not report quantitative target fractions
            # from a gapped/ambiguous primary-base alignment.
            offsets=[qi-ri for ri,qi in mapping.items() if abs(ri-e)<=20]
            target_idx=int(round(e+np.median(offsets)))
        core_idx=[qi for ri,qi in mapping.items() if 0<=ri<n and 40<=qi<len(called)-10]
        genomic_identity=np.mean([oriented[ri]==called[qi] for ri,qi in mapping.items() if ri<n and qi>=40])
        flank=[(ri,qi) for ri,qi in mapping.items() if ri<n-10 and qi>=40 and abs(ri-e)>10]
        noise=np.array([1-frac[qi,B.index(template[ri])] for ri,qi in flank])
        second=np.sort(frac[core_idx],axis=1)[:,-2]/np.maximum(np.sort(frac[core_idx],axis=1)[:,-1],.0001)
        row=dict(file=file.name,sample=f'{locus}-{group}-{rep}',locus=locus,group=group,plate=int(rep),direction=direction,
                 basecalls=len(called),genomic_identity=float(genomic_identity),alignment_identity=identity,
                 edit_genomic_1=ref['genomic_edit_position_1'],edit_amplicon_1=edit0+1,
                 edit_basecall_1=target_idx+1,edit_mapped=edit_mapped,edit_Q=int(qual[target_idx]),edit_called=called[target_idx],WT=wtbase,ALT=altbase,
                 wt_height_fraction=float(frac[target_idx,B.index(wtbase)]),alt_height_fraction=float(frac[target_idx,B.index(altbase)]),
                 other_height_fraction=float(1-frac[target_idx,B.index(wtbase)]-frac[target_idx,B.index(altbase)]),
                 alt_area_fraction=float(afrac[target_idx,B.index(altbase)]),alt_localmax_fraction=float(mfrac[target_idx,B.index(altbase)]),
                 flank_nonref_median=float(np.median(noise)),flank_nonref_mean=float(np.mean(noise)),
                 mixed_position_fraction=float(np.mean(second>=.2)),median_core_Q=float(np.median(qual[core_idx])),
                 sha256=hashlib.sha256(file.read_bytes()).hexdigest())
        for b in B:row[f'edit_height_{b}']=float(values[target_idx,B.index(b)])
        if not edit_mapped:
            for k in ['wt_height_fraction','alt_height_fraction','other_height_fraction','alt_area_fraction','alt_localmax_fraction']:
                row[k]=None
        for ri,qi in mapping.items():
            if ri>=n:continue
            p=dict(file=file.name,sample=row['sample'],locus=locus,group=group,plate=int(rep),direction=direction,
                   amplicon_pos1=ri+1 if direction=='F' else n-ri,read_cycle_ref1=ri+1+(2 if direction=='R' and locus=='HEK3' else 0),
                   call_pos1=qi+1,Q=int(qual[qi]),reference=oriented[ri],called=called[qi],edit=ri==e)
            for b in B:p[f'height_fraction_{b}']=float(frac[qi,B.index(b)]);p[f'area_fraction_{b}']=float(afrac[qi,B.index(b)])
            positions.append(p)
        matches=[]
        for gene,r in refs.items():
            for d,seq in [('F',r['amplicon_WT']),('R',rc(r['amplicon_WT']))]:
                a,mp,ident=align_map(seq,called)
                matches.append([gene,d,float(a.score),ident,len(mp)])
        row['best_locus_direction']=str(sorted(matches,key=lambda x:-x[2])[0][:2])
        trace_result={**row,'called_sequence':called,'quality':qual,'peaks':peaks,'trace':trace,'base_order':B,
                      'reference_oriented':template,'map_ref0_call0':mapping,'edit_oriented_ref0':e,
                      'fractions':frac,'area_fractions':afrac,'all_reference_matches':matches}
        summaries.append(row);results.append(trace_result)
        fasta.extend(['>'+file.stem,called]);alignments.extend([file.name,str(aln),''])
    lookup={(r['locus'],r['direction'],r['plate']):r for r in summaries if r['group']=='C'}
    for r in summaries:
        c=lookup[r['locus'],r['direction'],r['plate']]
        r['control_alt_height_fraction']=c['alt_height_fraction']
        r['delta_alt_height_pp']=100*(r['alt_height_fraction']-c['alt_height_fraction']) if r['alt_height_fraction'] is not None and c['alt_height_fraction'] is not None else None
        r['control_alt_area_fraction']=c['alt_area_fraction']
        r['delta_alt_area_pp']=100*(r['alt_area_fraction']-c['alt_area_fraction']) if r['alt_area_fraction'] is not None and c['alt_area_fraction'] is not None else None
    for name,rows in [('trace_summary.tsv',summaries),('per_position.tsv',positions)]:
        with (OUT/name).open('w') as h:
            writer=csv.DictWriter(h,fieldnames=list(rows[0]),delimiter='\t');writer.writeheader();writer.writerows(rows)
    (OUT/'traces.json').write_text(json.dumps(results,default=safe))
    (OUT/'reference_alignments.txt').write_text('\n'.join(alignments))
    (OUT/'basecalls.fasta').write_text('\n'.join(fasta)+'\n')
    (OUT/'source_inventory.json').write_text(json.dumps({'source_directory':str(SOURCE),'ab1_count':len(results),
        'counts_by_locus':dict(Counter(r['locus'] for r in results)),
        'reference_sha256':hashlib.sha256(REF_FILE.read_bytes()).hexdigest(),
        'handle_manifest_sha256':hashlib.sha256(HANDLE_FILE.read_bytes()).hexdigest(),
        'user_metadata':{'cell_line':'HeLa','control':'empty vector + PE2 plasmid','plate_1_2':'two cell plates; independence to be documented',
                         'DNMT1':'not sequenced; user reports only approximately 100 bp PCR product'}},ensure_ascii=False,indent=2))
    for r in summaries:print(r['sample'],r['direction'],'ID',round(r['genomic_identity'],3),'Q',r['edit_Q'],
                           'call',r['edit_basecall_1'],'WT/alt',r['WT'],r['ALT'],'alt%',round(100*r['alt_height_fraction'],1) if r['edit_mapped'] else None,
                           'delta_pp',round(r['delta_alt_height_pp'],1) if r['delta_alt_height_pp'] is not None else None,'flank%',round(100*r['flank_nonref_median'],1),'mixed%',round(100*r['mixed_position_fraction'],1))

if __name__=='__main__':main()
