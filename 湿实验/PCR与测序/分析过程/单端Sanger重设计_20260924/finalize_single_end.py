"""Final sequencing-only release: one F-specific upstream handle oligo.

The primer ends outside the old long shared 3-prime handle suffix. Its binding
is verified on both strands of each actual-order-derived WT/EDIT PCR molecule.
"""
from pathlib import Path
import hashlib
import json
from datetime import datetime, timezone
import primer3
from Bio.Seq import Seq
import audit_sequencing_primers as a

WORK=Path(__file__).resolve().parent
BASE=WORK.parents[1]
OUT=BASE/'交付文件/单端Sanger测序引物_20260924'
PRIMER='ACACTCTTTCCCTACACGACG'
NAME='Sanger_F_unique21'

def main():
    source=WORK/'基因特异候选_非最终交付/三条测序引物_核验.json'
    previous=json.loads(source.read_text())
    assert len(PRIMER)==21
    hs=json.loads(a.HANDLE.read_text())
    assert hs['handles'][0]['sequence_5to3'][:21]==PRIMER
    results=[]
    molecules={}
    for product in previous['products']:
        gene=product['locus']
        allele_checks=[]
        for allele in ['WT','EDIT']:
            sequence=product[allele]
            molecules[gene,allele]=sequence
            sites=a.exact_sites(PRIMER,sequence)
            tails=a.suffix_sites(PRIMER,sequence,7)
            assert sites==[{'primer_equivalent_strand':'+','start_on_oriented_strand_0':0,'end_on_oriented_strand_exclusive':21}]
            assert tails==[{'primer_equivalent_strand':'+','end_on_oriented_strand_exclusive':21,'exact_terminal_match_nt':21}]
            # Independent reverse-complement implementation and explicit substring count.
            assert sequence.count(PRIMER)==1
            assert str(Seq(sequence).reverse_complement()).count(PRIMER)==0
            min_mismatches=21
            close=[]
            for strand,oriented in [('+',sequence),('-',str(Seq(sequence).reverse_complement()))]:
                for start in range(len(oriented)-20):
                    if strand=='+' and start==0:continue
                    candidate=oriented[start:start+21]
                    mismatch=sum(x!=y for x,y in zip(PRIMER,candidate))
                    min_mismatches=min(min_mismatches,mismatch)
                    if mismatch<=2:close.append({'strand':strand,'start_0':start,'mismatches':mismatch})
            assert not close
            alltails=a.suffix_sites(PRIMER,sequence,1)
            others=[x for x in alltails if not (x['primer_equivalent_strand']=='+' and x['end_on_oriented_strand_exclusive']==21)]
            max_tail=max(x['exact_terminal_match_nt'] for x in others)
            other_tm=a.non_intended_end_tm(PRIMER,sequence,0)
            assert other_tm<30
            allele_checks.append({'allele':allele,'exact_sites':sites,'terminal_7nt_sites':tails,
                                  'longest_other_exact_terminal_match_nt':max_tail,
                                  'non_intended_3prime_binding_Tm_C':other_tm,
                                  'minimum_full_length_mismatches_at_other_windows':min_mismatches,
                                  'other_windows_with_at_most_2_mismatches':close})
        wt,ed=product['WT'],product['EDIT']
        changes=[i+1 for i,(x,y) in enumerate(zip(wt[21:],ed[21:])) if x!=y]
        cycle=product['edit_full_product_position_1']-21
        assert changes==[cycle] and cycle>=120
        results.append({'locus':gene,'direction':'F','primer_id':NAME,
                        'sequence_5to3':PRIMER,'length_nt':21,
                        'full_PCR_length_bp':len(wt),
                        'edit_full_PCR_position_1':product['edit_full_product_position_1'],
                        'extension_cycle_of_edit':cycle,
                        'intervening_bases_excluding_edit':cycle-1,
                        'bases_after_edit_to_template_end':len(wt)-product['edit_full_product_position_1'],
                        'target':product['genomic_edit'],'target_41nt_annotation':product['target_41nt_annotation'],
                        'expected_change_in_sequenced_strand':wt[21+cycle-1]+'>'+ed[21+cycle-1],
                        'allele_checks':allele_checks})
    thermo={'Tm_C':primer3.calc_tm(PRIMER,**a.THERMO),
            'GC_percent':100*sum(c in 'GC' for c in PRIMER)/len(PRIMER),
            'hairpin_Tm_C':primer3.calc_hairpin(PRIMER,**a.THERMO).tm,
            'homodimer_Tm_C':primer3.calc_homodimer(PRIMER,**a.THERMO).tm,
            'self_3prime_dimer_Tm_C':primer3.calc_end_stability(PRIMER,PRIMER,**a.THERMO).tm}
    old_controls=previous['positive_control_old_handles']
    assert len(old_controls)==6 and all(len(x['terminal_13nt_sites'])>=2 for x in old_controls)
    payload={'status':'FINAL_COMPUTATIONAL_DESIGN; NOT_WET_LAB_VALIDATED',
             'scope':'One newly synthesized single-end Sanger primer; retained individual FANCF/HEK3/EMX1 PCR products only. No new PCR; no DNMT1; no pooling.',
             'created_utc':datetime.now(timezone.utc).isoformat(),
             'order':[{'primer_id':NAME,'sequence_5to3':PRIMER,'length_nt':21,'modifications':'none; free 3-prime OH','purification':'standard desalting is sufficient for routine Sanger; provider may supply HPLC'}],
             'thermodynamic_assumptions':a.THERMO,'primer3_py_version':primer3.__version__,
             'thermodynamics':thermo,'loci':results,'old_handle_positive_controls':old_controls,
             'source_hashes':previous['source_hashes'],
             'source_candidate_audit_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
             'all_original_order_and_reconstruction_checks':True,
             'limitations':['Binding checks apply to the reconstructed intended PCR products, not all possible contaminants.',
                            'The same oligo also primes the other intended locus products, so these must never be pooled for Sanger.',
                            'Mismatched/gapped binding, PCR heterogeneity and unknown contaminants are not ruled out absolutely.',
                            'Reaction cleanup, original-primer removal and avoidance of saturation require provider QC.',
                            'Extension-cycle numbers are sequence distances, not guaranteed displayed basecall indices after trimming.'],
             'candidate_note':'Three gene-specific primers were assessed for comparison and are not the final order.'}
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/'最终单端测序引物_核验.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    (OUT/'只订购这一条测序引物.fasta').write_text(f'>{NAME}\n{PRIMER}\n')
    (OUT/'原PCR完整产物_WT与EDIT.fasta').write_text(''.join(f'>{g}_{al}_original_PCR_full_product\n{s}\n' for (g,al),s in molecules.items()))
    (OUT/'预期单端测序序列_WT与EDIT.fasta').write_text(''.join(f'>{g}_{al}_{NAME}_expected_extension\n{s[21:]}\n' for (g,al),s in molecules.items()))
    print(json.dumps({'primer':PRIMER,'thermo':thermo,'loci':results},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
