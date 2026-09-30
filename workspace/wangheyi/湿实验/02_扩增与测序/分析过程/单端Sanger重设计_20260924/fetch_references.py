"""Retrieve public GRCh38 sequence; require agreement with the project and two providers."""
from pathlib import Path
import hashlib
import json
import re
import time
from datetime import datetime, timezone
import requests

WORK = Path(__file__).resolve().parent
BASE = WORK.parents[1]
SOURCE = BASE / '交付文件/PCR条码设计_20260831/design_release.json'

def main():
    release = json.loads(SOURCE.read_text())
    for gene, r in release['references'].items():
        path = WORK / f'{gene}_reference.json'
        if path.exists():
            print(gene, 'already retrieved; kept unchanged', flush=True)
            continue
        e = r['genomic_edit_position_1']
        lo, hi = e - 700, e + 700
        ucsc = f"https://api.genome.ucsc.edu/getData/sequence?genome=hg38;chrom={r['chromosome']};start={lo-1};end={hi}"
        ncbi = ('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi'
                f"?db=nuccore&id={r['accession']}&seq_start={lo}&seq_stop={hi}&rettype=fasta&retmode=text")
        a = requests.get(ucsc, timeout=(15, 35)); a.raise_for_status()
        j = a.json(); seq = j['dna'].upper()
        b = requests.get(ncbi, timeout=(15, 35)); b.raise_for_status()
        assert b.text.startswith('>'), b.text[:150]
        seq2 = ''.join(x.strip() for x in b.text.splitlines() if not x.startswith('>')).upper()
        assert seq == seq2 and len(seq) == hi-lo+1 and re.fullmatch('[ACGT]+', seq)
        original = r['source_WT']
        assert seq[r['context_start']-lo:r['context_end']-lo+1] == original
        assert seq[e-lo] == r['ref_allele_plus']
        edited = seq[:e-lo] + r['alt_allele_plus'] + seq[e-lo+1:]
        payload = {
            'gene': gene, 'assembly': 'GRCh38', 'accession': r['accession'],
            'chromosome': r['chromosome'], 'start_1': lo, 'end_1': hi,
            'edit_genomic_1': e, 'edit_offset_0': e-lo,
            'ref': r['ref_allele_plus'], 'alt': r['alt_allele_plus'],
            'sequence': seq, 'edited_sequence': edited,
            'ucsc_softmasked_sequence': j['dna'], 'ucsc_url': ucsc, 'ncbi_url': ncbi,
            'ncbi_header': b.text.splitlines()[0],
            'retrieved_utc': datetime.now(timezone.utc).isoformat(),
            'sequence_sha256': hashlib.sha256(seq.encode()).hexdigest(),
            'source_release_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
            'two_provider_exact_agreement': True, 'project_context_exact_agreement': True,
            'status': 'reference-genome verified; not a patient/cell-line genotype',
        }
        path.write_text(json.dumps(payload, ensure_ascii=False, indent=2)+'\n')
        print(gene, len(seq), 'NCBI=UCSC=project-overlap; allele verified', flush=True)
        time.sleep(.4)

if __name__ == '__main__':
    main()
