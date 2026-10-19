"""Split an already index-demultiplexed HI-GEAS library into five groups.

Strict paired inline barcodes, explicit library manifest, optional 1-substitution
rescue. Removes inline tags only. Genomic PCR primer sequence is retained;
use the full genomic WT amplicon reference downstream. This is not an aligner
or an editing-efficiency estimator. Standard-library Python only.
"""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import gzip
from itertools import zip_longest
import json
from pathlib import Path


def hamming(a: str, b: str) -> int:
    return sum(x != y for x,y in zip(a,b)) if len(a)==len(b) else max(len(a),len(b))


def identify(tag: str, code: dict[str,str], max_mismatches: int):
    if set(tag) - set("ACGT"):
        return None,None
    hit = [(v,hamming(tag,k)) for k,v in code.items() if hamming(tag,k)<=max_mismatches]
    if len(hit) != 1:
        return None,None
    return hit[0]


def classify(seq1,qual1,seq2,qual2,samples,max_mismatches=0,min_barcode_q=30,
             max_primer_mismatches=1):
    n = len(samples[0]["barcode_F"])
    if min(len(seq1),len(seq2),len(qual1),len(qual2)) < n:
        return None,"short_read"
    if min(ord(q)-33 for q in qual1[:n]+qual2[:n]) < min_barcode_q:
        return None,"low_barcode_quality"
    fcodes = {s["barcode_F"]:s["sample_id"] for s in samples}
    rcodes = {s["barcode_R"]:s["sample_id"] for s in samples}
    f,df = identify(seq1[:n],fcodes,max_mismatches)
    r,dr = identify(seq2[:n],rcodes,max_mismatches)
    if f is None or r is None:
        return None,"barcode_unknown_or_ambiguous"
    if f != r:
        return None,"discordant_barcode_pair"
    sample = next(s for s in samples if s["sample_id"] == f)
    fp,rp = sample["genomic_forward"],sample["genomic_reverse"]
    if hamming(seq1[n:n+len(fp)],fp)>max_primer_mismatches or \
       hamming(seq2[n:n+len(rp)],rp)>max_primer_mismatches:
        return None,"primer_anchor_mismatch"
    return f,"assigned_exact" if df==dr==0 else "assigned_rescued"


def fastq_records(path):
    opener = gzip.open if str(path).endswith(".gz") else open
    with opener(path,"rt") as handle:
        while True:
            name = handle.readline()
            if not name:
                return
            seq = handle.readline().rstrip("\r\n")
            plus = handle.readline().rstrip("\r\n")
            qual = handle.readline().rstrip("\r\n")
            name = name.rstrip("\r\n")
            if not name.startswith("@") or not plus.startswith("+") or len(seq)!=len(qual):
                raise ValueError(f"Malformed FASTQ record in {path}: {name[:80]}")
            yield (name,seq.upper(),plus,qual)


def pair_name(header):
    token = header.split()[0]
    return token[:-2] if token.endswith(("/1","/2")) else token


def write_record(handle,record,trim=0):
    name,seq,_,qual = record
    handle.write(f"{name}\n{seq[trim:]}\n+\n{qual[trim:]}\n")


def run(manifest,library,r1,r2,out,max_mismatches=0,min_barcode_q=30,
        max_primer_mismatches=1):
    data = json.loads(Path(manifest).read_text())
    samples = [s for s in data["samples"] if s["library_id"]==library]
    if len(samples)!=5 or len({s["locus"] for s in samples})!=1:
        raise ValueError("Library must resolve to exactly five samples at one locus")
    if len({s["barcode_F"] for s in samples})!=5 or len({s["barcode_R"] for s in samples})!=5:
        raise ValueError("Barcode collision in library")
    # Fail early if correction spheres overlap, even if manifest was edited.
    for key in ("barcode_F","barcode_R"):
        for i,a in enumerate(samples):
            for b in samples[i+1:]:
                if hamming(a[key],b[key]) <= 2*max_mismatches:
                    raise ValueError("Barcodes too close for requested correction radius")
    out = Path(out)
    out.mkdir(parents=True,exist_ok=False)
    tally,counts = Counter(),Counter()
    n = len(samples[0]["barcode_F"])
    with ExitStack() as stack:
        handles = {s["sample_id"]:[stack.enter_context(gzip.open(out/f"{s['sample_id']}_R{j}.fastq.gz","wt"))
                                  for j in (1,2)] for s in samples}
        unassigned = [stack.enter_context(gzip.open(out/f"unassigned_R{j}.fastq.gz","wt")) for j in (1,2)]
        for a,b in zip_longest(fastq_records(r1),fastq_records(r2)):
            if a is None or b is None:
                raise ValueError("R1 and R2 record counts differ; outputs are partial, do not analyze")
            if pair_name(a[0]) != pair_name(b[0]):
                raise ValueError("R1/R2 record names/order differ; outputs are partial")
            tally["input_pairs"] += 1
            sample,status = classify(a[1],a[3],b[1],b[3],samples,max_mismatches,
                                     min_barcode_q,max_primer_mismatches)
            tally[status] += 1
            if sample is not None:
                counts[sample] += 1
                write_record(handles[sample][0],a,n)
                write_record(handles[sample][1],b,n)
            else:
                write_record(unassigned[0],a)
                write_record(unassigned[1],b)
    assert tally["input_pairs"] == sum(v for k,v in tally.items() if k!="input_pairs")
    summary = {"library_id":library,"counting_unit":"paired-end read pair, not unique genomic molecule",
               "max_barcode_mismatches_each_end":max_mismatches,"min_barcode_base_quality":min_barcode_q,
               "max_primer_anchor_mismatches_each_end":max_primer_mismatches,
               "trimming":"8nt inline tags removed; genomic primers retained",
               "counts":dict(tally),"sample_pair_counts":dict(counts),
               "analysis_note":"Inspect unassigned fractions and adapter/read-start interface before editing quantification"}
    (out/"demux_summary.json").write_text(json.dumps(summary,ensure_ascii=False,indent=2)+"\n")
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest",required=True)
    parser.add_argument("--library",required=True)
    parser.add_argument("--r1",required=True)
    parser.add_argument("--r2",required=True)
    parser.add_argument("--out",required=True,help="New output directory; existing path is rejected")
    parser.add_argument("--max-barcode-mismatches",type=int,choices=[0,1],default=0)
    parser.add_argument("--min-barcode-q",type=int,default=30)
    parser.add_argument("--max-primer-mismatches",type=int,choices=[0,1,2],default=1)
    a = parser.parse_args()
    print(json.dumps(run(a.manifest,a.library,a.r1,a.r2,a.out,a.max_barcode_mismatches,
                         a.min_barcode_q,a.max_primer_mismatches),indent=2))


if __name__ == "__main__":
    main()
