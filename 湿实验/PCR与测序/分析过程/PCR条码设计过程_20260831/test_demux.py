"""Deterministic synthetic tests. These are not experimental sequencing data."""
from __future__ import annotations

import gzip
import json
from pathlib import Path
import tempfile

from demux_inline import classify,run


def rc(s):
    return s.translate(str.maketrans("ACGT","TGCA"))[::-1]


def test_manifest(path):
    data = json.loads(Path(path).read_text())
    counts = {"perfect_WT_and_edited_pairs":0,"single_substitution_cases":0,
              "single_barcode_indel_cases":0,"discordant_pairs_rejected":0,
              "low_quality_cases_rejected":0,"end_to_end_fastq_pairs":0}
    for library in data["libraries"]:
        rows = [s for s in data["samples"] if s["library_id"]==library["library_id"]]
        refs = data["references"][library["locus"]]
        for s in rows:
            for ref in (refs["amplicon_WT"],refs["amplicon_programmed_edit"]):
                seq1 = (s["barcode_F"]+ref+rc(s["barcode_R"]))[:150]
                seq2 = (s["barcode_R"]+rc(ref)+rc(s["barcode_F"]))[:150]
                q1,q2 = "I"*len(seq1),"I"*len(seq2)
                assert classify(seq1,q1,seq2,q2,rows)==(s["sample_id"],"assigned_exact")
                counts["perfect_WT_and_edited_pairs"] += 1
                for side,seq in enumerate((seq1,seq2)):
                    for position in range(8):
                        for base in "ACGT":
                            if base == seq[position]:
                                continue
                            mutated = seq[:position]+base+seq[position+1:]
                            a,b = (mutated,seq2) if side==0 else (seq1,mutated)
                            assert classify(a,q1,b,q2,rows)[0] is None
                            assert classify(a,q1,b,q2,rows,max_mismatches=1)==(s["sample_id"],"assigned_rescued")
                            counts["single_substitution_cases"] += 1
                        variants = [seq[:position]+seq[position+1:]]
                        variants += [seq[:position]+base+seq[position:] for base in "ACGT"]
                        for v in variants:
                            a,b = (v,seq2) if side==0 else (seq1,v)
                            got = classify(a,"I"*len(a),b,"I"*len(b),rows,max_mismatches=1)[0]
                            assert got is None or got==s["sample_id"], "Barcode indel caused a wrong group assignment"
                            counts["single_barcode_indel_cases"] += 1
                assert classify(seq1,"!"+q1[1:],seq2,q2,rows)[0] is None
                counts["low_quality_cases_rejected"] += 1
            for other in rows:
                if other["sample_id"] == s["sample_id"]:
                    continue
                a = (s["barcode_F"]+refs["amplicon_WT"])[:150]
                b = (other["barcode_R"]+rc(refs["amplicon_WT"]))[:150]
                assert classify(a,"I"*len(a),b,"I"*len(b),rows)[1] == "discordant_barcode_pair"
                counts["discordant_pairs_rejected"] += 1
    with tempfile.TemporaryDirectory(prefix="tfm_demux_test_") as folder:
        root = Path(folder)
        lib = data["libraries"][0]
        samples = [s for s in data["samples"] if s["library_id"]==lib["library_id"]]
        ref = data["references"][lib["locus"]]["amplicon_WT"]
        with gzip.open(root/"test_R1.fastq.gz","wt") as f, gzip.open(root/"test_R2.fastq.gz","wt") as r:
            for i,s in enumerate(samples):
                a,b = (s["barcode_F"]+ref)[:150],(s["barcode_R"]+rc(ref))[:150]
                f.write(f"@synthetic_{i}/1\n{a}\n+\n{'I'*len(a)}\n")
                r.write(f"@synthetic_{i}/2\n{b}\n+\n{'I'*len(b)}\n")
        result = run(path,lib["library_id"],root/"test_R1.fastq.gz",root/"test_R2.fastq.gz",root/"split")
        assert result["counts"]["input_pairs"] == result["counts"]["assigned_exact"] == 5
        assert sorted(result["sample_pair_counts"].values()) == [1]*5
        for s in samples:
            with gzip.open(root/"split"/f"{s['sample_id']}_R1.fastq.gz","rt") as f:
                records = f.read().splitlines()
                assert len(records)==4 and records[1].startswith(s["genomic_forward"])
                assert len(records[1])==142
        counts["end_to_end_fastq_pairs"] = 5
    return {"status":"PASS","data_type":"synthetic, not wet-lab evidence",**counts}


if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("manifest")
    a = p.parse_args()
    print(json.dumps(test_manifest(Path(a.manifest).resolve()),indent=2))
