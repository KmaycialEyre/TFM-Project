"""Create the corrected inline-barcode PCR release without supplier bridge tails.

This is a computational QC release. It preserves the validated genomic cores and
barcode assignment from the 2026-08-31 package, removes both supplier bridge
sequences from every ordered oligo, and recalculates full-oligo/pair properties.
"""
from __future__ import annotations

import copy
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

import primer3
import RNA


ROOT = Path(__file__).resolve().parents[6]
OLD_PROCESS = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/分析过程/PCR条码设计过程_20260831"
OLD_RELEASE = ROOT / "workspace/wangheyi/湿实验/02_扩增与测序/交付文件/PCR条码设计_20260831"
OUT = Path(__file__).resolve().parent

sys.path.insert(0, str(OLD_PROCESS))
from design_barcodes import LIMITS, THERMO, oligo_qc, pair_qc  # noqa: E402
from test_demux import test_manifest  # noqa: E402


def rc(seq: str) -> str:
    return seq.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def max_run(seq: str) -> dict:
    matches = list(re.finditer(r"(A+|C+|G+|T+)", seq))
    match = max(matches, key=lambda x: (len(x.group()), -x.start()))
    return {
        "base": match.group()[0],
        "length_nt": len(match.group()),
        "start_1based": match.start() + 1,
        "end_1based": match.end(),
    }


def gc_percent(seq: str) -> float:
    return 100.0 * sum(base in "GC" for base in seq) / len(seq)


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    old_path = OLD_RELEASE / "design_release.json"
    old = json.loads(old_path.read_text())
    redesign_path = Path(__file__).resolve().parent / "barcode_design_no_bridge.json"
    redesign = json.loads(redesign_path.read_text())
    assert redesign["status"] == "PASS_COMPUTATIONAL_ONLY"
    data = copy.deepcopy(old)

    assert RNA.params_load_DNA_Mathews2004()
    assert "DNA" in RNA.last_parameter_file()

    old_bridge_f = data.pop("bridge_F")
    old_bridge_r = data.pop("bridge_R")
    data.update({
        "release_id": "TFM-PCR-INLINE-NO-BRIDGE-20260914-v1",
        "status": "PASS_COMPUTATIONAL_ONLY_WET_LAB_PILOT_PENDING",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "architecture_5to3": "8nt inline barcode-genomic primer core",
        "customer_primer_contains_supplier_bridge": False,
        "supplier_bridge_added_later": True,
        "supplier_bridge_sequence_in_this_release": None,
        "supersedes_release_id": old["release_id"],
        "superseded_manifest_sha256": sha256(old_path),
        "no_bridge_barcode_design_sha256": sha256(redesign_path),
    })
    data["codebook"] = redesign["codebook"]
    data["codebook_metrics"] = redesign["codebook_metrics"]

    oligo_index = {}
    new_oligos = []
    for old_oligo in redesign["oligos"]:
        oligo = {
            key: value
            for key, value in old_oligo.items()
            if key not in {
                "bridge", "without_bridge_sequence", "recommended_purification",
                "qc_status", "length_nt", "sequence",
            }
            and not key.startswith("primer3_")
            and not key.startswith("DNA_")
            and key not in {"self_exact_terminal_complement_nt", "max_full_homopolymer"}
        }
        seq = oligo["barcode"] + oligo["genomic_core"]
        qc = oligo_qc(seq)
        assert qc is not None, oligo["oligo_id"]
        core_tm = primer3.calc_tm(oligo["genomic_core"], **{k: v for k, v in THERMO.items() if k != "temp_c"})
        oligo.update(qc)
        oligo.update({
            "sequence": seq,
            "length_nt": len(seq),
            "barcode_length_nt": len(oligo["barcode"]),
            "genomic_core_length_nt": len(oligo["genomic_core"]),
            "genomic_core_Tm_C": core_tm,
            "genomic_core_GC_percent": gc_percent(oligo["genomic_core"]),
            "full_oligo_Tm_C_descriptive": primer3.calc_tm(seq, **{k: v for k, v in THERMO.items() if k != "temp_c"}),
            "full_oligo_GC_percent": gc_percent(seq),
            "full_oligo_max_homopolymer": max_run(seq),
            "three_prime_base": seq[-1],
            "three_prime_GC_count_last5": sum(base in "GC" for base in seq[-5:]),
            "barcode_core_junction": seq[max(0, len(oligo["barcode"]) - 4):len(oligo["barcode"]) + 4],
            "recommended_purification": "HPLC（40条统一；脱盐可作为预算受限备选）",
            "qc_status": "通过声明的计算筛选；实际gDNA小试待做",
        })
        new_oligos.append(oligo)
        oligo_index[oligo["oligo_id"]] = oligo
    data["oligos"] = new_oligos

    new_pairs = []
    for entry in redesign["pair_metrics"]:
        fid = f"{entry['locus']}_{entry['barcode_id']}_F"
        rid = f"{entry['locus']}_{entry['barcode_id']}_R"
        metrics = pair_qc(oligo_index[fid]["sequence"], oligo_index[rid]["sequence"])
        assert metrics is not None, (fid, rid)
        new_pairs.append({"locus": entry["locus"], "barcode_id": entry["barcode_id"], **metrics})
    data["pair_metrics"] = new_pairs

    for locus in data["loci"]:
        ref = data["references"][locus]
        assert ref["amplicon_WT"].startswith(ref["forward"])
        assert ref["amplicon_WT"].endswith(rc(ref["reverse"]))
        user_len = ref["product_length"] + 2 * data["barcode_length"]
        ref["customer_pcr_product_length"] = user_len
        ref["sequenced_insert_length"] = user_len
        ref["full_pcr_product_length"] = user_len
        ref["nominal_PE150_overlap"] = 300 - user_len
        ref["amplicon_gc_percent"] = 100 * ref["amplicon_gc_fraction"]
        ref["amplicon_max_homopolymer"] = max_run(ref["amplicon_WT"])
        ref["amplicon_length_assessment"] = "适合PE150；含双端barcode后仍低于270 bp，双端覆盖编辑位点"

    for sample in data["samples"]:
        code = next(c for c in data["codebook"] if c["locus"] == sample["locus"] and c["barcode_id"] == sample["barcode_id"])
        sample["barcode_F"] = code["F_tag_5to3"]
        sample["barcode_R"] = code["R_tag_5to3"]
        f = oligo_index[sample["forward_oligo_id"]]
        r = oligo_index[sample["reverse_oligo_id"]]
        sample["submission_F_without_bridge"] = f["sequence"]
        sample["submission_R_without_bridge"] = r["sequence"]
        sample["forward_order_sequence"] = f["sequence"]
        sample["reverse_order_sequence"] = r["sequence"]
        sample["customer_primer_contains_supplier_bridge"] = False
        user_len = data["references"][sample["locus"]]["customer_pcr_product_length"]
        sample["customer_pcr_product_length"] = user_len
        sample["sequenced_insert_length"] = user_len
        sample["full_pcr_product_length"] = user_len

    for library in data["libraries"]:
        ref = data["references"][library["locus"]]
        user_len = ref["customer_pcr_product_length"]
        library["customer_pcr_product_length"] = user_len
        library["sequenced_insert_length"] = user_len
        library["full_pcr_product_length"] = user_len
        library["supplier_bridge_added_later"] = True
        library["submission_note"] = (
            "本PCR产物两端各含8nt inline barcode，但不含生工bridge。生工后续加桥和外部UDI index；"
            "加桥必须位于barcode外侧并保留barcode，交付未截短的raw R1/R2。每库5组等摩尔混合。"
        )

    data["source_evidence"] = [
        {
            "file": Path(item.get("path", item.get("file", "unknown"))).name,
            "sha256": item.get("sha256"),
            "note": item.get("note"),
        }
        for item in old["source_evidence"]
    ]
    data["calculation_parameters"]["primer3_version"] = primer3.__version__
    data["calculation_parameters"]["vienna_version"] = RNA.__version__
    data["calculation_parameters"]["DNA_parameter_set"] = RNA.last_parameter_file()
    data["calculation_parameters"]["purification_basis"] = {
        "recommendation": "HPLC for all 40 oligos to improve 5prime barcode full-length consistency; standard desalt is a budget alternative",
        "genscript_source": "https://www.genscript.com/gsfiles/techfiles/Oligo%20brochure%20EN%202022.pdf",
        "idt_source": "https://www.eu.idtdna.com/page/support-and-education/decoded-plus/which-type-of-purification-should-i-choose",
    }
    data["limitations"] = [
        "Computational checks do not establish PCR success, yield, allelic balance, or editing accuracy in the actual cell-line gDNA.",
        "Reference-genome checks cannot establish actual HeLa/HepG2 primer-site alleles, copy number, or structural variation.",
        "Primer-BLAST results remain conditional on the saved search settings; the unchanged genomic cores were queried, not the non-annealing 5prime barcodes.",
        "The full-oligo Tm is descriptive. First-cycle annealing is governed mainly by the unchanged 3prime genomic core.",
        "HEK3 contains a native internal homopolymer that can elevate sequencing/PCR indel noise; controls and full allele tables are required.",
        "Sangon must add bridge/adapters outside the existing inline barcode and preserve barcode-containing raw R1/R2 reads.",
    ]

    oligo_lengths = [o["length_nt"] for o in new_oligos]
    full_hp = [o["primer3_hairpin_window60_max_Tm_C"] for o in new_oligos]
    full_self = [o["primer3_self_dimer_window60_full_partner_max_Tm_C"] for o in new_oligos]
    full_end = [o["primer3_3prime_anchor60_vs_full_self_Tm_C"] for o in new_oligos]
    pair_any = [p["primer3_pair_dimer_window60_full_partner_max_Tm_C"] for p in new_pairs]
    pair_end = [max(p["primer3_F_anchor60_vs_full_R_end_Tm_C"], p["primer3_R_anchor60_vs_full_F_end_Tm_C"]) for p in new_pairs]

    checks = []
    def check(label: str, condition: bool) -> None:
        assert condition, label
        checks.append({"check": label, "status": "PASS"})

    check("40 unique order sequences equal barcode plus genomic core", len(new_oligos) == len({o["sequence"] for o in new_oligos}) == 40 and all(o["sequence"] == o["barcode"] + o["genomic_core"] for o in new_oligos))
    check("No old supplier bridge is present in any order sequence", all(old_bridge_f not in o["sequence"] and old_bridge_r not in o["sequence"] for o in new_oligos))
    check("All order oligos are 27 to 33 nt", min(oligo_lengths) == 27 and max(oligo_lengths) == 33)
    check("All genomic-core Tm values are 59 to 62 C", all(59 <= o["genomic_core_Tm_C"] <= 62 for o in new_oligos))
    check("All full oligos and all 20 matched pairs pass recalculated declared filters", len(new_pairs) == 20)
    check("All full order oligos have maximum homopolymer at most 3 nt", max(o["full_oligo_max_homopolymer"]["length_nt"] for o in new_oligos) <= 3)
    check("All edit sites are at least 45 bp from both genomic-primer 3prime ends", all(min(r["edit_bases_after_forward_3prime"], r["edit_bases_before_reverse_3prime"]) >= 45 for r in data["references"].values()))
    check("Customer PCR products are 219 to 236 bp and retain 64 to 81 bp nominal PE150 overlap", {r["customer_pcr_product_length"] for r in data["references"].values()} == {219, 221, 235, 236} and all(64 <= r["nominal_PE150_overlap"] <= 81 for r in data["references"].values()))
    check("60 samples map five groups into each of 12 libraries", len(data["samples"]) == 60 and len(data["libraries"]) == 12 and all(sum(s["library_id"] == lib["library_id"] for s in data["samples"]) == 5 for lib in data["libraries"]))
    check("All saved Primer-BLAST results report only the intended product under their search conditions", len(data["primerblast"]) == 4 and all("Only the intended" in p["result_status"] for p in data["primerblast"]))

    data["validation"] = {
        "status": "PASS_COMPUTATIONAL_ONLY",
        "checks": checks,
        "recalculated_without_supplier_bridge": True,
        "thermodynamic_recalculation": {
            "oligos_checked": 40,
            "pairs_checked": 20,
            "full_oligo_length_nt_range": [min(oligo_lengths), max(oligo_lengths)],
            "max_hairpin_Tm_C": max(full_hp),
            "max_self_dimer_Tm_C": max(full_self),
            "max_self_end_Tm_C": max(full_end),
            "max_pair_dimer_Tm_C": max(pair_any),
            "max_pair_end_Tm_C": max(pair_end),
        },
        "synthetic_demultiplexing": {"status": "PENDING_RERUN_FOR_NEW_BARCODES"},
    }

    manifest_path = OUT / "design_release_no_bridge.json"
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    data["validation"]["synthetic_demultiplexing"] = test_manifest(manifest_path)
    manifest_path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")
    fasta_lines = []
    for locus in data["loci"]:
        ref = data["references"][locus]
        fasta_lines.extend([f">{locus}_WT", ref["amplicon_WT"], f">{locus}_EDIT", ref["amplicon_programmed_edit"]])
    (OUT / "amplicons_WT_and_EDIT.fasta").write_text("\n".join(fasta_lines) + "\n")
    (OUT / "核验证据/computational_validation_no_bridge.json").write_text(json.dumps(data["validation"], ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({
        "status": data["validation"]["status"],
        "release": data["release_id"],
        "oligos": len(new_oligos),
        "pairs": len(new_pairs),
        "samples": len(data["samples"]),
        "libraries": len(data["libraries"]),
        "customer_product_lengths_bp": sorted({r["customer_pcr_product_length"] for r in data["references"].values()}),
        "qc_maxima": data["validation"]["thermodynamic_recalculation"],
    }, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
