"""Sequencing-only oligos for retained PCR products; not a new PCR design.

Independently reconstruct both strands from the real original primer order,
test the reference and programmed allele, and reproduce the old handle risk.
All thermodynamic values are models, not a wet-lab success guarantee.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import re
import sys
from datetime import datetime, timezone

import primer3
from Bio.Seq import Seq

WORK = Path(__file__).resolve().parent
BASE = WORK.parents[1]
OUT = WORK / '基因特异候选_非最终交付'
REF = BASE / '交付文件/PCR条码设计_20260831/design_release.json'
HANDLE = BASE / '分析过程/PCR通用Handle设计过程_20260915/handle_release.json'
PREVIOUS = BASE / '分析过程/Sanger分析_20260923/primer_and_method_audit.json'
ORDER = BASE / '最终引物.xls'
LOCI = ['FANCF', 'HEK3', 'EMX1']
THERMO = dict(mv_conc=50, dv_conc=1.5, dntp_conc=.6, dna_conc=50)

def rc(s):
    return s.translate(str.maketrans('ACGT', 'TGCA'))[::-1]

def exact_sites(primer, sequence):
    hits = []
    for strand, oriented in [('+', sequence), ('-', rc(sequence))]:
        for start in range(len(oriented)-len(primer)+1):
            if oriented[start:start+len(primer)] == primer:
                hits.append({'primer_equivalent_strand': strand,
                             'start_on_oriented_strand_0': start,
                             'end_on_oriented_strand_exclusive': start+len(primer)})
    return hits

def suffix_sites(primer, sequence, min_length=7):
    hits = []
    for strand, oriented in [('+', sequence), ('-', rc(sequence))]:
        for end in range(1, len(oriented)+1):
            k = 0
            while k < min(len(primer), end) and primer[-1-k] == oriented[end-1-k]:
                k += 1
            if k >= min_length:
                hits.append({'primer_equivalent_strand': strand,
                             'end_on_oriented_strand_exclusive': end,
                             'exact_terminal_match_nt': k})
    return hits

def non_intended_end_tm(primer, sequence, intended_plus_start):
    # Physical complement of the intended primer site is on the minus strand.
    # Keep fragments separate: never create an artificial deletion junction.
    minus = rc(sequence)
    left = len(sequence)-(intended_plus_start+len(primer))
    right = left+len(primer)
    segments = [sequence, minus[:left], minus[right:]]
    results = [primer3.calc_end_stability(primer, frag, temp_c=50, **THERMO).tm
               for frag in segments if frag]
    return max(results)

def main():
    OUT.mkdir(parents=True, exist_ok=True)
    release = json.loads(REF.read_text())
    hs = json.loads(HANDLE.read_text())
    prior = json.loads(PREVIOUS.read_text())
    assert hashlib.sha256(ORDER.read_bytes()).hexdigest() == prior['order_sha256']
    # Source spreadsheet integrity was independently verified in the previous audit.
    # Re-read original literal order cells here as a second, independent check.
    sys.path.insert(0, str(BASE/'分析过程/Sanger分析_20260923/依赖'))
    import xlrd
    book = xlrd.open_workbook(ORDER)
    cells = [str(sh.cell_value(i, j)).strip().upper()
             for sh in book.sheets() for i in range(sh.nrows) for j in range(sh.ncols)]
    molecules = {}
    comparisons = []
    products = []
    for gene in LOCI:
        r = release['references'][gene]
        f, rev = [next(o for o in hs['oligos'] if (o['locus'],o['direction'])==(gene,d)) for d in 'FR']
        assert f['order_sequence_5to3'] in cells and rev['order_sequence_5to3'] in cells
        assert r['amplicon_WT'].startswith(f['genomic_core'])
        assert r['amplicon_WT'].endswith(rc(rev['genomic_core']))
        extra = json.loads((WORK/f'{gene}_reference.json').read_text())
        a, z = r['amplicon_start']-extra['start_1'], r['amplicon_end']-extra['start_1']+1
        assert extra['sequence'][a:z] == r['amplicon_WT']
        ext_f, ext_r = f['universal_handle']+f['spacer'], rev['universal_handle']+rev['spacer']
        for allele, key in [('WT','amplicon_WT'), ('EDIT','amplicon_programmed_edit')]:
            product = ext_f+r[key]+rc(ext_r)
            # Independent assembly using the actual complete oligo sequences.
            assembled = (f['order_sequence_5to3']
                         +r[key][len(f['genomic_core']):-len(rev['genomic_core'])]
                         +str(Seq(rev['order_sequence_5to3']).reverse_complement()))
            assert product == assembled
            molecules[gene,allele] = product
        wt, edited = molecules[gene,'WT'], molecules[gene,'EDIT']
        edits = [i for i,(a,b) in enumerate(zip(wt,edited)) if a!=b]
        e = len(ext_f)+r['edit_amplicon_position_1']-1
        assert edits == [e] and (wt[e],edited[e])==(r['ref_allele_plus'],r['alt_allele_plus'])
        products.append({'locus':gene, 'full_product_length':len(wt), 'genomic_product_length':r['product_length'],
                         'edit_full_product_position_1':e+1, 'target_41nt_annotation':r['target_41nt_annotation'],
                         'genomic_edit':r['programmed_edit_plus'], 'original_order_literal_match':True,
                         'WT':wt, 'EDIT':edited})
        for d, o in [('F',f),('R',rev)]:
            s = o['genomic_core']
            oriented = wt if d=='F' else rc(wt)
            target = e if d=='F' else len(wt)-1-e
            start = oriented.index(s)
            cycle = target-(start+len(s))+1
            assert cycle == r['edit_bases_after_forward_3prime' if d=='F' else 'edit_bases_before_reverse_3prime']
            comparisons.append({'locus':gene, 'direction':d, 'sequence_5to3':s,
                                'extension_cycle_of_edit':cycle,
                                'Tm_C':primer3.calc_tm(s, **THERMO),
                                'hairpin_Tm_C':primer3.calc_hairpin(s,**THERMO).tm})
    selected = []
    for gene in LOCI:
        p = next(x for x in products if x['locus']==gene)
        candidate = next(x for x in comparisons if (x['locus'],x['direction'])==(gene,'F'))
        s = candidate['sequence_5to3']
        assert re.fullmatch('[ACGT]+',s) and 18<=len(s)<=26
        own_start = p['WT'].index(s)
        checks = []
        for (other,allele),mol in molecules.items():
            hits, tails = exact_sites(s,mol), suffix_sites(s,mol)
            if other == gene:
                assert len(hits)==1 and hits[0]['primer_equivalent_strand']=='+'
                assert len(tails)==1 and tails[0]['exact_terminal_match_nt']==len(s)
            else:
                assert not hits
                # A partial suffix alone is a diagnostic, not a thermodynamic binding call.
            checks.append({'template_locus':other,'allele':allele,
                           'exact_sites':hits,'terminal_7nt_or_longer_sites':tails})
        own_tailmax = 0
        for k in range(1,len(s)):
            all_hits = suffix_sites(s,p['WT'],min_length=k)
            otherhits = [x for x in all_hits if not(x['primer_equivalent_strand']=='+' and x['end_on_oriented_strand_exclusive']==own_start+len(s))]
            if otherhits:own_tailmax=max(x['exact_terminal_match_nt'] for x in otherhits)
        edit0=p['edit_full_product_position_1']-1
        selected.append({
            **candidate, 'primer_id':gene+'_Sanger_F_GS', 'length_nt':len(s),
            'GC_percent':100*sum(x in 'GC' for x in s)/len(s),
            'homodimer_Tm_C':primer3.calc_homodimer(s,**THERMO).tm,
            'self_3prime_dimer_Tm_C':primer3.calc_end_stability(s,s,**THERMO).tm,
            'non_intended_3prime_binding_Tm_C':non_intended_end_tm(s,p['WT'],own_start),
            'longest_other_exact_terminal_match_nt':own_tailmax,
            'target_binding_plus_start_1':own_start+1, 'target_binding_plus_end_1':own_start+len(s),
            'full_product_length':len(p['WT']), 'edit_full_product_position_1':edit0+1,
            'bases_between_primer_3prime_and_edit_exclusive':candidate['extension_cycle_of_edit']-1,
            'bases_after_edit_in_full_product':len(p['WT'])-1-edit0,
            'sequencing_read_WT':p['WT'][own_start+len(s):],
            'sequencing_read_EDIT':p['EDIT'][own_start+len(s):],
            'identity_and_suffix_checks':checks,
            'choice_reason':'Forward gives larger primer-to-edit buffer; gene-specific 3-prime end; not selected by apparent editing signal.',
        })
    old_controls=[]
    for d,old in prior['user_confirmed_Sanger_primers_5to3'].items():
        for gene in LOCI:
            hits=suffix_sites(old,molecules[gene,'WT'],13)
            assert len(hits)>=2, (gene,d,hits)
            old_controls.append({'old_handle':d,'locus':gene,'terminal_13nt_sites':hits})
    payload={
        'scope':'Exactly three sequencing-only primers for retained FANCF, HEK3, EMX1 PCR products; no PCR redesign; no DNMT1; one locus per reaction.',
        'created_utc':datetime.now(timezone.utc).isoformat(),
        'status':'PASS_DEFINED_COMPUTATIONAL_CHECKS; WET_LAB_RESEQUENCING_NOT_DONE',
        'primer3_version':primer3.__version__, 'thermodynamic_assumptions':THERMO,
        'thermodynamic_limitation':'Assumed concentrations for comparison, not the provider reaction buffer or an annealing-temperature prescription.',
        'source_hashes':{str(x.relative_to(BASE)):hashlib.sha256(x.read_bytes()).hexdigest() for x in [REF,HANDLE,PREVIOUS,ORDER]},
        'direction_comparison':comparisons, 'selected':selected, 'products':products,
        'positive_control_old_handles':old_controls,
        'limitations':['Pure locus-specific priming does not undo pre-existing PCR heterogeneity or contamination.',
                      'Correct-template sequence and in-silico checks do not guarantee successful chemistry or a pure genotype.',
                      'Exact terminal-match screen is not proof that every mismatched binding event is impossible.',
                      'DNMT1 reference was retrieved before scope correction and is not included in the design.'],
    }
    (OUT/'三条测序引物_核验.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    fasta=''.join(f">{x['primer_id']}\n{x['sequence_5to3']}\n" for x in selected)
    (OUT/'三条测序引物_5to3.fasta').write_text(fasta)
    mol_fasta=''.join(f">{g}_{a}_original_PCR_full_product\n{s}\n" for (g,a),s in molecules.items())
    (OUT/'原PCR完整产物_WT与EDIT.fasta').write_text(mol_fasta)
    expected=''.join(f">{x['primer_id']}_{a}_expected_extension_edit_cycle_{x['extension_cycle_of_edit']}\n{x['sequencing_read_'+a]}\n" for x in selected for a in ['WT','EDIT'])
    (OUT/'预期单端测序序列_WT与EDIT.fasta').write_text(expected)
    for x in selected:
        print(x['primer_id'],x['sequence_5to3'],'distance',x['extension_cycle_of_edit'],
              'Tm',round(x['Tm_C'],2),'hairpin',round(x['hairpin_Tm_C'],2),
              'max_other_suffix',x['longest_other_exact_terminal_match_nt'],
              'other_end_Tm',round(x['non_intended_3prime_binding_Tm_C'],2),flush=True)
    print('PASS literal original order, two independent reconstructions, WT/EDIT, both strands, six templates, and old-handle positive control')

if __name__=='__main__':
    main()
