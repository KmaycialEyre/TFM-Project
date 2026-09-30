#!/usr/bin/env python3
"""Read-only audit of the plan against local source sequences. Prints JSON."""
import hashlib
import json
import re
import warnings
from collections import Counter
from pathlib import Path
from urllib.parse import unquote

from Bio import SeqIO
from Bio.Seq import Seq

HERE = Path(__file__).resolve().parent
WETLAB = HERE.parent.parent
PLAN = HERE.parent / 'TFM_HeLa_PE2_完整实验计划_20260927.md'
SOURCES = {
    'selection': WETLAB / '01_引导RNA设计/分析过程/selected_tfm_gradient16.json',
    'pcr': WETLAB / '02_扩增与测序/分析过程/PCR通用Handle设计过程_20260915/handle_release.json',
    'construct_audit': WETLAB / '03_质粒与克隆/分析过程/金斯瑞序列核验/sequence_audit.json',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def rc(seq):
    return str(Seq(seq).reverse_complement())


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def audit():
    selected = json.loads(SOURCES['selection'].read_text())['selected_records']
    pcr = json.loads(SOURCES['pcr'].read_text())
    text = PLAN.read_text()
    check(len(selected) == 16, 'candidate count')
    check(len(pcr['oligos']) == 8, 'PCR oligo count')
    check(not re.search(r'\{\{[A-Z_]+\}\}', text), 'unfilled template')
    check(text.count('```') % 2 == 0, 'unpaired Markdown fence')
    folder = WETLAB / '03_质粒与克隆/金斯瑞订单_C6362221G0/质粒序列_GB格式'
    candidates = []
    group_counter = Counter()
    annotation_warnings = []
    for row in selected:
        gene = row['locus']
        group_counter[gene] += 1
        name = f'{gene}-{group_counter[gene]}'
        for field in ('spacer', 'scaffold', 'pbs', 'rtt', 'extension', 'pegrna'):
            check(set(row[field]) <= set('ACGT'), f'{name}: illegal DNA {field}')
        check(len(row['pbs']) == row['pbs_length'], f'{name}: PBS length')
        check(len(row['rtt']) == row['rtt_length'], f'{name}: RTT length')
        check(row['extension'] == row['rtt'] + row['pbs'], f'{name}: extension order')
        cassette = row['spacer'] + row['scaffold'] + row['rtt'] + row['pbs']
        check(cassette == row['pegrna'], f'{name}: cassette')
        files = list(folder.glob(f'*_{name}_*.gb'))
        check(len(files) == 1, f'{name}: GB identity')
        with warnings.catch_warnings(record=True) as captured:
            warnings.simplefilter('always')
            record = SeqIO.read(files[0], 'genbank')
        annotation_warnings.extend(str(w.message) for w in captured)
        seq = str(record.seq).upper()
        check((seq + seq).count(cassette) + (rc(seq) + rc(seq)).count(cassette) == 2,
              f'{name}: unique cassette on circular construct')
        check(row['pbs'] in text and row['rtt'] in text and row['spacer'] in text,
              f'{name}: plan sequence absent')
        table_line = next(line for line in text.splitlines()
                          if line.startswith(f'| {name} |') and row['gradient_level'] in line)
        check(f'| {row["rank"]} | {row["predicted_efficiency"]:.6f} |' in table_line,
              f'{name}: rank/score mapping')
        candidates.append({'name': name, 'design_id': row['design_id'],
                           'source_file': row['source_file'], 'rank': row['rank'],
                           'predicted_efficiency_raw': row['predicted_efficiency'],
                           'pbs_nt': len(row['pbs']), 'rtt_nt': len(row['rtt']),
                           'cassette_nt': len(cassette), 'gb_nt': len(seq),
                           'gb_file': str(files[0].relative_to(WETLAB)),
                           'gb_sha256': sha(files[0]), 'cassette_matches': True})
    check(set(group_counter.values()) == {4}, 'four candidates per locus')
    loci = []
    for gene, row in pcr['loci'].items():
        same_locus = [s for s in selected if s['locus'] == gene]
        check(len({r['spacer'] for r in same_locus}) == 1, f'{gene}: shared spacer')
        scores = [r['predicted_efficiency'] for r in same_locus]
        check(all(a > b for a, b in zip(scores, scores[1:])), f'{gene}: score order')
        wt, edit = row['amplicon_WT'], row['amplicon_programmed_edit']
        check(len(wt) == len(edit) == row['genomic_product_length_bp'], f'{gene}: length')
        differences = [i for i, (a, b) in enumerate(zip(wt, edit)) if a != b]
        check(len(differences) == 1, f'{gene}: one programmed substitution')
        i = differences[0]
        genomic_coord = int(row['programmed_edit_plus'].split(':')[1].split()[0])
        allele_change = row['programmed_edit_plus'].split()[-1]
        check(allele_change == f'{wt[i]}>{edit[i]}', f'{gene}: plus-strand allele')
        primers = {p['direction']: p for p in pcr['oligos'] if p['locus'] == gene}
        f, r = primers['F'], primers['R']
        check(wt.startswith(f['genomic_core']) and wt.endswith(rc(r['genomic_core'])),
              f'{gene}: core binding')
        full = f['universal_handle'] + f['spacer'] + wt + rc(r['spacer']) + rc(r['universal_handle'])
        check(len(full) == row['PCR1_complete_product_length_bp'], f'{gene}: full product')
        check(full.startswith(f['order_sequence_5to3']) and full.endswith(rc(r['order_sequence_5to3'])),
              f'{gene}: full primer structure')
        check(i - 20 >= len(f['genomic_core']) and i + 20 < len(wt) - len(r['genomic_core']),
              f'{gene}: fixed window within primer-trimmed region')
        forward_cycle = i + 1 - len(f['genomic_core'])
        reverse_cycle = len(wt) - len(r['genomic_core']) - i
        check(forward_cycle == row['edit_bases_after_forward_3prime'], f'{gene}: F distance')
        check(reverse_cycle == row['edit_bases_before_reverse_3prime'], f'{gene}: R distance')
        for p in (f, r):
            check(p['order_sequence_5to3'] == p['universal_handle'] + p['spacer'] + p['genomic_core'],
                  f'{gene}: order oligo')
            check(len(p['order_sequence_5to3']) == p['length_nt'], f'{gene}: primer length')
            check(p['order_sequence_5to3'] in text, f'{gene}: final primer absent')
        loci.append({'locus': gene, 'plus_edit': row['programmed_edit_plus'],
                     'genomic_start_1based': genomic_coord-i,
                     'genomic_end_1based': genomic_coord-i+len(wt)-1,
                     'edit_in_genomic_amplicon_1based': i+1,
                     'genomic_product_nt': len(wt), 'full_product_nt': len(full),
                     'F_core_edit_cycle': forward_cycle, 'R_core_edit_cycle': reverse_cycle,
                     'fixed_window_1based_in_genomic_amplicon': [i-19, i+21],
                     'fixed_window_0based_in_genomic_amplicon': [i-20, i+20]})
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if target.startswith(('https://', 'http://', '#')):
            continue
        target = unquote(target.split('#')[0])
        if target.endswith('设计核验记录.json'):
            continue  # Created from this audit's stdout after the first successful run.
        check((PLAN.parent / target).exists(), f'broken relative link: {target}')
    source_hashes = {k: {'path': str(p.relative_to(WETLAB)), 'sha256': sha(p)}
                     for k, p in SOURCES.items()}
    evidence_hashes = {p.name: sha(p) for p in HERE.iterdir()
                       if p.suffix in {'.pdf', '.png', '.fasta'}}
    return {'status': 'PASS_LOCAL_SEQUENCE_AND_DOCUMENT_CONSISTENCY',
            'scope': 'Local sequence, document, and arithmetic checks; no new genome-wide search or wet-lab verification.',
            'plan_sha256': sha(PLAN), 'source_files': source_hashes,
            'supporting_files_sha256': evidence_hashes,
            'candidate_checks': candidates, 'locus_checks': loci,
            'counts': {'biological_main': 4*5*3, 'cell_wells_with_qc': 24*3,
                       'main_pcr': 4*5*3*2, 'all_formal_pcr': (40+1+4+4+4+4+4)*3,
                       'main_libraries': 5*3*2, 'index_slots_with_qc': (10+3+3)*3},
            'annotation_warning_note': 'Some supplied GB files omit circular topology for origin-spanning features. Audit uses raw nucleotide sequences, not those feature annotations.',
            'annotation_warning_count': len(annotation_warnings),
            'limits': ['No claim of HeLa batch genotype identity.',
                       'No claim of experimentally qualified positive control.',
                       'No guarantee of PCR/Sanger success.',
                       'Plasmid concentration, pilot thresholds, and library interface require experimental sign-off.']}


if __name__ == '__main__':
    print(json.dumps(audit(), ensure_ascii=False, indent=2))
