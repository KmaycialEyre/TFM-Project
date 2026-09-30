"""Source-locked genomic PCR candidates; not a final tailed oligo order.

Run with the project environment (primer3-py 2.3.0). This script does not
change source designs. Library-preparation handles are deliberately absent
until Sangon confirms its actual workflow.
"""

from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import primer3


ROOT = next(p for p in Path(__file__).resolve().parents if (p / "pyproject.toml").is_file())
WORK = Path(__file__).resolve().parent
SOURCE = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_tfm_gradient16.json"
SYNTHESIS = ROOT / "workspace/wangheyi/湿实验/03_质粒与克隆/金斯瑞订单_C6362221G0/Fasta_Final C6362221G0.txt"


def rc(seq: str) -> str:
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def fasta(path: Path) -> dict[str, str]:
    records: dict[str, str] = {}
    name = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        if line.startswith(">"):
            name = line[1:].strip()
            if name in records:
                raise ValueError(f"Duplicate FASTA name: {name}")
            records[name] = ""
        elif line.strip():
            if name is None:
                raise ValueError("Sequence before first FASTA header")
            records[name] += re.sub(r"\s+", "", line).upper()
    return records


PARAMS = {
    "PRIMER_TASK": "generic",
    "PRIMER_PICK_LEFT_PRIMER": 1,
    "PRIMER_PICK_RIGHT_PRIMER": 1,
    "PRIMER_PICK_INTERNAL_OLIGO": 0,
    "PRIMER_NUM_RETURN": 400,
    "PRIMER_MIN_SIZE": 18,
    "PRIMER_OPT_SIZE": 21,
    "PRIMER_MAX_SIZE": 26,
    "PRIMER_MIN_TM": 59.0,
    "PRIMER_OPT_TM": 60.0,
    "PRIMER_MAX_TM": 62.0,
    "PRIMER_PAIR_MAX_DIFF_TM": 1.0,
    "PRIMER_MIN_GC": 35.0,
    "PRIMER_MAX_GC": 65.0,
    "PRIMER_MAX_POLY_X": 3,
    "PRIMER_GC_CLAMP": 1,
    "PRIMER_MAX_END_GC": 3,
    "PRIMER_MAX_NS_ACCEPTED": 0,
    "PRIMER_THERMODYNAMIC_OLIGO_ALIGNMENT": 1,
    "PRIMER_THERMODYNAMIC_TEMPLATE_ALIGNMENT": 1,
    "PRIMER_MAX_SELF_ANY_TH": 45.0,
    "PRIMER_MAX_SELF_END_TH": 35.0,
    "PRIMER_MAX_HAIRPIN_TH": 42.0,
    "PRIMER_PAIR_MAX_COMPL_ANY_TH": 42.0,
    "PRIMER_PAIR_MAX_COMPL_END_TH": 35.0,
    "PRIMER_MAX_TEMPLATE_MISPRIMING_TH": 40.0,
    "PRIMER_PAIR_MAX_TEMPLATE_MISPRIMING_TH": 70.0,
    "PRIMER_TM_FORMULA": 1,
    "PRIMER_SALT_CORRECTIONS": 1,
    "PRIMER_SALT_MONOVALENT": 50.0,
    "PRIMER_SALT_DIVALENT": 1.5,
    "PRIMER_DNTP_CONC": 0.6,
    "PRIMER_DNA_CONC": 50.0,
    "PRIMER_PRODUCT_SIZE_RANGE": [[190, 230]],
    "PRIMER_PRODUCT_OPT_SIZE": 210,
    "PRIMER_PAIR_WT_PRODUCT_SIZE_LT": 0.02,
    "PRIMER_PAIR_WT_PRODUCT_SIZE_GT": 0.02,
    "PRIMER_PAIR_WT_DIFF_TM": 2.0,
    "PRIMER_EXPLAIN_FLAG": 1,
}


def main() -> None:
    source = json.loads(SOURCE.read_text())
    constructs = fasta(SYNTHESIS)
    assert len(constructs) == 16
    result = {
        "status": "GENOMIC_CANDIDATES_ONLY_NOT_AN_ORDER",
        "source_sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
        "synthesis_sha256": hashlib.sha256(SYNTHESIS.read_bytes()).hexdigest(),
        "primer3_py_version": primer3.__version__,
        "parameters": PARAMS,
        "design_assumptions": {
            "platform": "Conservative PE150-compatible insert geometry, actual order unconfirmed",
            "inline_barcode_length_used_for_read_position_budget": 8,
            "sequenced_constant_handle_length": "UNKNOWN; not assumed to be zero for final release",
            "primer3_oligo_concentration_nM": "50 nM effective design assumption, not a PCR recipe",
            "genome_specificity": "NOT YET VERIFIED",
            "coordinate_orientation": "Source original_sequence_oriented; chromosome mapping pending",
        },
        "loci": [],
    }
    for locus in source["selected_loci"]:
        rows = [r for r in source["selected_records"] if r["locus"] == locus]
        assert len(rows) == 4
        assert len({r["original_sequence_oriented"] for r in rows}) == 1
        assert len({r["edited_sequence_oriented"] for r in rows}) == 1
        seq = rows[0]["original_sequence_oriented"].upper()
        edited = rows[0]["edited_sequence_oriented"].upper()
        assert len(seq) == len(edited) and re.fullmatch("[ACGT]+", seq)
        diffs = [(i, a, b) for i, (a, b) in enumerate(zip(seq, edited)) if a != b]
        assert len(diffs) == 1
        edit, ref, alt = diffs[0]
        synth_checks = []
        for ordinal, row in enumerate(rows, start=1):
            # Different PBS lengths can make one pegRNA a prefix of another;
            # resolve the ordered construct name and require its terminator.
            matched = [name for name, dna in constructs.items()
                       if f"_{locus}-{ordinal}_" in name
                       and (row["pegrna"] + "TTTTTTT" in dna
                            or rc(row["pegrna"] + "TTTTTTT") in dna)]
            assert len(matched) == 1, (locus, row["rank"], matched)
            assert locus in matched[0], matched[0]
            synth_checks.append({"rank": row["rank"], "design_id": row["design_id"], "fasta_header": matched[0]})
        outcome = primer3.bindings.design_primers(
            {"SEQUENCE_ID": locus, "SEQUENCE_TEMPLATE": seq, "SEQUENCE_TARGET": [edit - 55, 111]},
            PARAMS,
        )
        candidates = []
        for i in range(outcome["PRIMER_PAIR_NUM_RETURNED"]):
            left, llen = outcome[f"PRIMER_LEFT_{i}"]
            right, rlen = outcome[f"PRIMER_RIGHT_{i}"]
            f = outcome[f"PRIMER_LEFT_{i}_SEQUENCE"]
            r = outcome[f"PRIMER_RIGHT_{i}_SEQUENCE"]
            assert seq[left:left + llen] == f
            assert rc(seq[right - rlen + 1:right + 1]) == r
            assert edited[left:left + llen] == f
            assert rc(edited[right - rlen + 1:right + 1]) == r
            left_distance, right_distance = edit - left, right - edit
            # DNMT1's nearer reverse-primer sites contain poly-C4/poly-T4.
            # Preserve the no-poly-X4 constraint and allow its R edit cycle
            # farther into PE150. This tradeoff is explicit, not a silent
            # relaxation of primer sequence QC.
            max_distance = 134 if locus == "DNMT1" else 118
            if not (80 <= left_distance <= max_distance and 80 <= right_distance <= max_distance):
                continue
            amplicon = seq[left:right + 1]
            gc = (amplicon.count("G") + amplicon.count("C")) / len(amplicon)
            item = {
                "primer3_candidate_index": i,
                "primer3_penalty": outcome[f"PRIMER_PAIR_{i}_PENALTY"],
                "forward": f,
                "reverse": r,
                "forward_start_0": left,
                "forward_end_exclusive": left + llen,
                "reverse_binding_start_0": right - rlen + 1,
                "reverse_binding_end_exclusive": right + 1,
                "product_length": len(amplicon),
                "amplicon_gc_fraction": gc,
                "amplicon_WT": amplicon,
                "amplicon_programmed_edit": edited[left:right + 1],
                "edit_amplicon_position_1": left_distance + 1,
                "edit_bases_after_forward_3prime": left_distance - llen + 1,
                "edit_bases_before_reverse_3prime": right_distance - rlen + 1,
                "edit_read_cycle_from_F_with_8nt_tag": left_distance + 9,
                "edit_read_cycle_from_R_with_8nt_tag": right_distance + 9,
                "nominal_PE150_overlap_with_two_8nt_tags": 300 - len(amplicon) - 16,
                "Tm_F": outcome[f"PRIMER_LEFT_{i}_TM"],
                "Tm_R": outcome[f"PRIMER_RIGHT_{i}_TM"],
                "GC_percent_F": outcome[f"PRIMER_LEFT_{i}_GC_PERCENT"],
                "GC_percent_R": outcome[f"PRIMER_RIGHT_{i}_GC_PERCENT"],
                "hairpin_Tm_F": outcome[f"PRIMER_LEFT_{i}_HAIRPIN_TH"],
                "hairpin_Tm_R": outcome[f"PRIMER_RIGHT_{i}_HAIRPIN_TH"],
                "self_any_Tm_F": outcome[f"PRIMER_LEFT_{i}_SELF_ANY_TH"],
                "self_any_Tm_R": outcome[f"PRIMER_RIGHT_{i}_SELF_ANY_TH"],
                "self_end_Tm_F": outcome[f"PRIMER_LEFT_{i}_SELF_END_TH"],
                "self_end_Tm_R": outcome[f"PRIMER_RIGHT_{i}_SELF_END_TH"],
                "pair_any_Tm": outcome[f"PRIMER_PAIR_{i}_COMPL_ANY_TH"],
                "pair_end_Tm": outcome[f"PRIMER_PAIR_{i}_COMPL_END_TH"],
                "exact_F_matches_in_synthesis_plasmids": sum(f in dna or rc(f) in dna for dna in constructs.values()),
                "exact_R_matches_in_synthesis_plasmids": sum(r in dna or rc(r) in dna for dna in constructs.values()),
            }
            item["selection_cost"] = item["primer3_penalty"] + abs(left_distance - right_distance) * 0.03
            candidates.append(item)
        candidates.sort(key=lambda x: x["selection_cost"])
        entry = {
            "locus": locus,
            "source_orientation_label": rows[0]["target_strand"],
            "source_WT": seq,
            "source_programmed_edit": edited,
            "source_edit_position_1": edit + 1,
            "geometry_note": ("DNMT1 reverse read is expected to reach the edit later in PE150; inspect per-base quality and quantify from high-quality aligned molecules. Closer sites required C4/T4 primer runs."
                              if locus == "DNMT1" else "Edited base budgeted within cycle 127 from both ends with 8-nt tags and no extra read-through constant."),
            "ref_allele_oriented": ref,
            "alt_allele_oriented": alt,
            "synthesis_checks": synth_checks,
            "primer3_pair_count": outcome["PRIMER_PAIR_NUM_RETURNED"],
            "geometry_passing_count": len(candidates),
            "explain": {k: v for k, v in outcome.items() if k.endswith("EXPLAIN") or k in ("PRIMER_WARNING", "PRIMER_ERROR")},
            "candidates": candidates,
        }
        result["loci"].append(entry)
        print(locus, "returned", entry["primer3_pair_count"], "geometry_pass", len(candidates))
        for c in candidates[:3]:
            print(json.dumps({k: c[k] for k in ["forward", "reverse", "product_length", "edit_amplicon_position_1", "Tm_F", "Tm_R", "hairpin_Tm_F", "hairpin_Tm_R", "pair_end_Tm", "selection_cost"]}))
        if not candidates:
            print(json.dumps(entry["explain"]))
    (WORK / "genomic_primer_candidates.json").write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    main()
