"""Version 2: public GRCh38-plus templates, shorter HI-GEAS PCR products.

Preserves v1 candidates and Primer-BLAST evidence. Six-base dual inline tags
are budgeted for five groups. Full oligos <=60 nt permit complete Primer3
thermodynamic checks rather than silently checking only truncated sequences.
"""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

import primer3

from design_genomic_primers import PARAMS, SOURCE, WORK, fasta, rc


MAPPING = {
    "FANCF": ("NC_000011.10", "chr11", 22625674, 22625944, "-", 22625788),
    "DNMT1": ("NC_000019.10", "chr19", 10133528, 10133802, "+", 10133644),
    "HEK3": ("NC_000009.12", "chr9", 107422151, 107422550, "+", 107422356),
    "EMX1": ("NC_000002.12", "chr2", 72933681, 72934080, "+", 72933874),
}
BRIDGE_F = "ACACTCTTTCCCTACACGACGCTCTTCCGATCT"
BRIDGE_R = "GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCT"
BARCODE_LENGTH = 6


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--extended", action="store_true",
                        help="Allow longer genomic oligos; full-length DNA folding required")
    parser.add_argument("--allow_poly4", action="store_true",
                        help="Permit 4-base runs, retaining all other thermodynamic filters")
    parser.add_argument("--flank40", action="store_true",
                        help="Retain at least 40bp between the edit and each primer 3prime end")
    args = parser.parse_args()
    barcode_length = 8 if args.extended else BARCODE_LENGTH
    edit_flank = 40 if args.flank40 else 45
    source = json.loads(SOURCE.read_text())
    params = dict(PARAMS)
    params.update({
        "PRIMER_NUM_RETURN": 1200,
        "PRIMER_PRODUCT_SIZE_RANGE": [[150, 200]],
        "PRIMER_PRODUCT_OPT_SIZE": 175,
        "PRIMER_MIN_SIZE": 18,
        "PRIMER_OPT_SIZE": 20,
        "PRIMER_MAX_SIZE": 21,
        "PRIMER_PAIR_WT_PRODUCT_SIZE_LT": 0.03,
        "PRIMER_PAIR_WT_PRODUCT_SIZE_GT": 0.03,
    })
    if args.extended:
        params.update({"PRIMER_MAX_SIZE": 26,
                       "PRIMER_PRODUCT_SIZE_RANGE": [[150, 230]],
                       "PRIMER_OPT_SIZE": 21})
    if args.allow_poly4:
        assert args.extended, "poly4 evaluation uses the extended full-oligo workflow"
        params["PRIMER_MAX_POLY_X"] = 4
    result = {
        "status": ("V5_GENOMIC_CANDIDATES_NOT_AN_ORDER" if args.flank40 else
                   "V4_GENOMIC_CANDIDATES_NOT_AN_ORDER" if args.allow_poly4 else
                   "V3_GENOMIC_CANDIDATES_NOT_AN_ORDER" if args.extended
                   else "V2_GENOMIC_CANDIDATES_NOT_AN_ORDER"),
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "primer3_py_version": primer3.__version__,
        "parameters": params,
        "bridge_forward": BRIDGE_F,
        "bridge_reverse": BRIDGE_R,
        "inline_barcode_length": barcode_length,
        "coordinate_orientation": "GRCh38 genomic plus; all coordinates 1-based closed",
        "loci": [],
    }
    for locus, (acc, chrom, start, stop, strand, edit_genome) in MAPPING.items():
        rows = [x for x in source["selected_records"] if x["locus"] == locus]
        assert len(rows) == 4
        seq = rows[0]["original_sequence_oriented"].upper()
        alt = rows[0]["edited_sequence_oriented"].upper()
        if strand == "-":
            seq, alt = rc(seq), rc(alt)
        genome_fasta = WORK / f"{locus}_GRCh38_plus.fasta"
        genome_seq = next(iter(fasta(genome_fasta).values()))
        assert seq == genome_seq
        assert len(seq) == stop - start + 1
        edit = edit_genome - start
        assert [i for i, (a, b) in enumerate(zip(seq, alt)) if a != b] == [edit]
        out = primer3.bindings.design_primers(
            {"SEQUENCE_ID": locus, "SEQUENCE_TEMPLATE": seq,
             "SEQUENCE_TARGET": [edit - edit_flank, 2*edit_flank+1]}, params,
        )
        candidates = []
        for i in range(out["PRIMER_PAIR_NUM_RETURNED"]):
            left, flen = out[f"PRIMER_LEFT_{i}"]
            right, rlen = out[f"PRIMER_RIGHT_{i}"]
            f, r = out[f"PRIMER_LEFT_{i}_SEQUENCE"], out[f"PRIMER_RIGHT_{i}_SEQUENCE"]
            if not args.extended and len(BRIDGE_F) + barcode_length + flen > 60:
                continue
            if not args.extended and len(BRIDGE_R) + barcode_length + rlen > 60:
                continue
            assert seq[left:left + flen] == alt[left:left + flen] == f
            assert rc(seq[right-rlen+1:right+1]) == rc(alt[right-rlen+1:right+1]) == r
            ld, rd = edit-left, right-edit
            if not (ld-flen+1 >= edit_flank and rd-rlen+1 >= edit_flank):
                continue
            amp = seq[left:right+1]
            full_len = len(amp) + len(BRIDGE_F) + len(BRIDGE_R) + 2*barcode_length
            if not args.extended and full_len > 270:
                continue
            item = {
                "id": locus + "_" + hashlib.sha256((f+"|"+r).encode()).hexdigest()[:10],
                "primer3_candidate_index": i,
                "primer3_penalty": out[f"PRIMER_PAIR_{i}_PENALTY"],
                "forward": f, "reverse": r,
                "forward_start_0": left, "forward_end_exclusive": left+flen,
                "reverse_binding_start_0": right-rlen+1,
                "reverse_binding_end_exclusive": right+1,
                "forward_genomic_5prime": start+left,
                "forward_genomic_3prime": start+left+flen-1,
                "reverse_genomic_5prime": start+right,
                "reverse_genomic_3prime": start+right-rlen+1,
                "amplicon_start": start+left, "amplicon_end": start+right,
                "product_length": len(amp),
                "full_pcr_product_length": full_len,
                "sequenced_insert_length": len(amp)+2*barcode_length,
                "amplicon_gc_fraction": (amp.count("G")+amp.count("C"))/len(amp),
                "amplicon_WT": amp, "amplicon_programmed_edit": alt[left:right+1],
                "edit_amplicon_position_1": ld+1,
                "edit_bases_after_forward_3prime": ld-flen+1,
                "edit_bases_before_reverse_3prime": rd-rlen+1,
                "edit_cycle_R1": barcode_length+ld+1,
                "edit_cycle_R2": barcode_length+rd+1,
                "nominal_PE150_overlap": 300-len(amp)-2*barcode_length,
            }
            for side, label in [("LEFT", "F"), ("RIGHT", "R")]:
                for key, name in [("TM", "Tm"), ("GC_PERCENT", "GC_percent"),
                                  ("HAIRPIN_TH", "hairpin_Tm"),
                                  ("SELF_ANY_TH", "self_any_Tm"),
                                  ("SELF_END_TH", "self_end_Tm")]:
                    item[name+"_"+label] = out[f"PRIMER_{side}_{i}_{key}"]
            item["pair_any_Tm"] = out[f"PRIMER_PAIR_{i}_COMPL_ANY_TH"]
            item["pair_end_Tm"] = out[f"PRIMER_PAIR_{i}_COMPL_END_TH"]
            item["selection_cost"] = item["primer3_penalty"] + abs(ld-rd)*0.03
            candidates.append(item)
        candidates.sort(key=lambda x: x["selection_cost"])
        entry = {"locus": locus, "accession": acc, "chromosome": chrom,
                 "context_start": start, "context_end": stop,
                 "original_project_strand": strand,
                 "source_WT": seq, "source_programmed_edit": alt,
                 "source_edit_position_1": edit+1,
                 "genomic_edit_position_1": edit_genome,
                 "ref_allele_plus": seq[edit], "alt_allele_plus": alt[edit],
                 "reference_fasta_sha256": hashlib.sha256(genome_fasta.read_bytes()).hexdigest(),
                 "primer3_pair_count": out["PRIMER_PAIR_NUM_RETURNED"],
                 "passing_count": len(candidates),
                 "explain": {k:v for k,v in out.items() if k.endswith("EXPLAIN")},
                 "candidates": candidates}
        result["loci"].append(entry)
        print(locus, "returned", entry["primer3_pair_count"], "passing", len(candidates))
        for n, c in enumerate(candidates[:6]):
            print(n, json.dumps({k:c[k] for k in ["id", "forward", "reverse", "product_length", "full_pcr_product_length", "Tm_F", "Tm_R", "edit_cycle_R1", "edit_cycle_R2", "selection_cost"]}))
        if not candidates:
            print(entry["explain"])
    path = WORK/("short_genomic_primer_candidates_v5.json" if args.flank40 else
                 "short_genomic_primer_candidates_v4.json" if args.allow_poly4 else
                 "short_genomic_primer_candidates_v3.json" if args.extended
                 else "short_genomic_primer_candidates_v2.json")
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+"\n")


if __name__ == "__main__":
    main()
