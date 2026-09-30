"""Expand final Sanger QC to orientation, target geometry and template features.

No new primer order, new PCR or external sequence submission is performed.
"""
from datetime import datetime, timezone
import hashlib
from itertools import groupby
import json
from pathlib import Path

from Bio import SeqIO
from Bio.Seq import Seq
import primer3
import audit_sequencing_primers as a

WORK = Path(__file__).resolve().parent
OUT = a.BASE / '交付文件/单端Sanger测序引物_20260924'


def sequence_features(seq, first_extension_0, edit_1):
    """All reported extension coordinates are 1-based inclusive."""
    extension = seq[first_extension_0:]
    homopolymers = []
    pos = 1
    for base, group in groupby(extension):
        n = len(list(group))
        if n >= 4:
            homopolymers.append(dict(base=base, count=n, extension_start_1=pos,
                                     extension_end_1=pos+n-1))
        pos += n
    repeats = []
    for period in [2, 3, 4]:
        for i in range(first_extension_0, len(seq)):
            motif = seq[i:i+period]
            if len(motif) != period or len(set(motif)) == 1:
                continue
            if i >= period and seq[i-period:i] == motif:
                continue
            copies = 1
            while seq[i+period*copies:i+period*(copies+1)] == motif:
                copies += 1
            if copies >= 3:
                repeats.append(dict(motif=motif, copies=copies,
                                    extension_start_1=i-first_extension_0+1,
                                    extension_end_1=i+period*copies-first_extension_0,
                                    entirely_before_edit=i+period*copies < edit_1))
    windows = [dict(GC_percent=100*sum(b in 'GC' for b in seq[i:i+50])/50,
                    full_product_start_1=i+1, full_product_end_1=i+50,
                    extension_start_1=i-first_extension_0+1,
                    extension_end_1=i+50-first_extension_0)
               for i in range(first_extension_0, edit_1-50)]
    highest = max(windows, key=lambda r: r['GC_percent'])
    return dict(homopolymers_at_least_4nt=homopolymers,
                tandem_repeats_period_2_to_4_at_least_3_copies=repeats,
                highest_GC_50nt_window_before_edit=highest,
                target_41nt=seq[edit_1-21:edit_1+20])


def main():
    final = json.loads((OUT/'最终单端测序引物_核验.json').read_text())
    primer = final['order'][0]['sequence_5to3']
    assert primer == 'ACACTCTTTCCCTACACGACG'
    genomic = json.loads(a.REF.read_text())
    handles = json.loads(a.HANDLE.read_text())
    source_integrity = {}
    for rel, expected in final['source_hashes'].items():
        observed = hashlib.sha256((a.BASE/rel).read_bytes()).hexdigest()
        assert observed == expected, rel
        source_integrity[rel] = observed
    fasta = {r.id: str(r.seq) for r in SeqIO.parse(OUT/'原PCR完整产物_WT与EDIT.fasta', 'fasta')}
    assert len(fasta) == 6
    results = []
    for locus in final['loci']:
        gene = locus['locus']
        ref = genomic['references'][gene]
        f, r = [next(x for x in handles['oligos'] if (x['locus'], x['direction']) == (gene, d))
                for d in 'FR']
        alleles = {}
        checks = []
        for allele, key in [('WT', 'amplicon_WT'), ('EDIT', 'amplicon_programmed_edit')]:
            rebuilt = (f['order_sequence_5to3']
                       + ref[key][len(f['genomic_core']):-len(r['genomic_core'])]
                       + str(Seq(r['order_sequence_5to3']).reverse_complement()))
            seq = fasta[f'{gene}_{allele}_original_PCR_full_product']
            assert seq == rebuilt
            exact = []
            near = []
            maximum_other_suffix = 0
            # Explicit two-strand enumeration independent of stored hit lists.
            for strand, oriented in [('F', seq), ('R', str(Seq(seq).reverse_complement()))]:
                for start in range(len(oriented)-len(primer)+1):
                    window = oriented[start:start+len(primer)]
                    mismatch = sum(x != y for x, y in zip(primer, window))
                    if mismatch == 0:
                        exact.append(dict(direction=strand, start_1=start+1))
                    elif mismatch <= 2:
                        near.append(dict(direction=strand, start_1=start+1, mismatches=mismatch))
                for end in range(1, len(oriented)+1):
                    if strand == 'F' and end == len(primer):
                        continue
                    k = 0
                    while k < min(len(primer), end) and primer[-k-1] == oriented[end-k-1]:
                        k += 1
                    maximum_other_suffix = max(maximum_other_suffix, k)
            assert exact == [dict(direction='F', start_1=1)]
            assert not near and maximum_other_suffix < 7
            physical_minus = str(Seq(seq).reverse_complement())
            assert str(Seq(physical_minus[-len(primer):]).reverse_complement()) == primer
            other_tm = a.non_intended_end_tm(primer, seq, 0)
            stored = next(c for c in locus['allele_checks'] if c['allele'] == allele)
            assert abs(other_tm-stored['non_intended_3prime_binding_Tm_C']) < 1e-8
            assert maximum_other_suffix == stored['longest_other_exact_terminal_match_nt']
            checks.append(dict(allele=allele, full_exact_sites=exact,
                               non_intended_full_windows_with_at_most_2_mismatches=near,
                               longest_other_contiguous_3prime_match_nt=maximum_other_suffix,
                               non_intended_3prime_Tm_C=other_tm))
            alleles[allele] = seq
        changed = [i+1 for i, (w, e) in enumerate(zip(alleles['WT'], alleles['EDIT'])) if w != e]
        assert changed == [locus['edit_full_PCR_position_1']]
        assert changed[0]-len(primer) == locus['extension_cycle_of_edit']
        assert alleles['WT'][:len(primer)] == alleles['EDIT'][:len(primer)] == primer
        features = sequence_features(alleles['WT'], len(primer), changed[0])
        edit_features = sequence_features(alleles['EDIT'], len(primer), changed[0])
        results.append(dict(locus=gene, template_binding_checks=checks,
                            edit_overlaps_sequencing_primer=False,
                            full_product_length_bp=len(alleles['WT']),
                            edit_extension_position_1=changed[0]-len(primer),
                            bases_after_edit=len(alleles['WT'])-changed[0],
                            WT_features=features, EDIT_features=edit_features))

    # Direction comparison only, not an additional order. A simple switch to
    # the R handle adds a detectable hairpin and reduces the target distance.
    r_comparison = handles['handles'][1]['sequence_5to3'][:21]
    reverse_comparison = dict(status='COMPARISON_ONLY_NOT_AN_ORDER',
                              sequence_5to3=r_comparison,
                              Tm_C=primer3.calc_tm(r_comparison, **a.THERMO),
                              hairpin=primer3.calc_hairpin(r_comparison, **a.THERMO).todict(),
                              homodimer=primer3.calc_homodimer(r_comparison, **a.THERMO).todict(),
                              edit_extension_positions={x['locus']:x['full_PCR_length_bp']-x['edit_full_PCR_position_1']-len(r_comparison)+1 for x in final['loci']})
    payload = dict(created_utc=datetime.now(timezone.utc).isoformat(),
                   status='NO_NEW_PRIMER_SEQUENCE_DEFECT_DETECTED; TEMPLATE_SEQUENCE_WARNINGS_RECORDED',
                   sequence_5to3=primer, original_source_hashes_rechecked=source_integrity,
                   loci=results, reverse_handle_comparison=reverse_comparison,
                   limitations=['Checks cover intended reconstructed WT/EDIT products, not all laboratory molecules.',
                                'Primer lies entirely in an artificial PCR handle; these checks are not whole-genome specificity certification.',
                                'Short repeats and local GC enrichment are risk flags, not proof of slippage or failed sequencing.',
                                'No claim that all full-template secondary structures have been excluded.',
                                'Stored-template purity, residual primers, concentration, degradation and chemistry require vendor QC.',
                                'Sequencing-primer matching cannot reverse allelic bias introduced during the original PCR.'])
    (WORK/'最终测序引物_其他常见问题核验.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(dict(loci=results, reverse_handle_comparison=reverse_comparison), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
