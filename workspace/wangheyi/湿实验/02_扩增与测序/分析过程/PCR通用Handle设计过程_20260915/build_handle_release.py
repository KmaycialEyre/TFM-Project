"""Build the computational release for the universal-handle PCR design.

PCR1 is singleplex at each locus. Four purified PCR1 amplicons are pooled by
treatment group. PCR2 uses the two universal handles and is performed by the
sequencing provider to add the external library index and instrument adapters.
"""
from __future__ import annotations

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
EVIDENCE = OUT / "核验证据"

sys.path.insert(0, str(OLD_PROCESS))
from design_barcodes import LIMITS, THERMO, oligo_qc, pair_qc  # noqa: E402


HANDLE_F = "ACACTCTTTCCCTACACGACGCTCTTCCGATCT"
HANDLE_R = "GTGACTGGAGTTCAGACGTGTGCTCTTCCGATCT"
GROUPS = [
    ("H", "高"),
    ("MH", "中高"),
    ("ML", "中低"),
    ("L", "低"),
    ("CTRL", "对照"),
]
LOCUS_ORDER = ["FANCF", "DNMT1", "HEK3", "EMX1"]


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gc_percent(seq: str) -> float:
    return 100.0 * sum(base in "GC" for base in seq) / len(seq)


def max_run(seq: str) -> int:
    return max(len(match.group()) for match in re.finditer(r"A+|C+|G+|T+", seq))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    EVIDENCE.mkdir(parents=True, exist_ok=True)
    old_path = OLD_RELEASE / "design_release.json"
    old = json.loads(old_path.read_text())

    assert old["bridge_F"] == HANDLE_F
    assert old["bridge_R"] == HANDLE_R
    assert RNA.params_load_DNA_Mathews2004()
    assert "DNA" in RNA.last_parameter_file()

    spacers = {("HEK3", "R"): "AC"}
    oligos = []
    pairs = []
    oligo_index = {}
    loci = {}

    for locus in LOCUS_ORDER:
        ref = old["references"][locus]
        loci[locus] = {
            "locus": locus,
            "accession": ref["accession"],
            "chromosome": ref["chromosome"],
            "programmed_edit_plus": ref["programmed_edit_plus"],
            "forward_core": ref["forward"],
            "reverse_core": ref["reverse"],
            "genomic_product_length_bp": ref["product_length"],
            "edit_bases_after_forward_3prime": ref["edit_bases_after_forward_3prime"],
            "edit_bases_before_reverse_3prime": ref["edit_bases_before_reverse_3prime"],
            "amplicon_WT": ref["amplicon_WT"],
            "amplicon_programmed_edit": ref["amplicon_programmed_edit"],
            "primerblast_result_status": next(
                item["result_status"] for item in old["primerblast"] if item["locus"] == locus
            ),
        }
        for direction, handle_key, core_key in (
            ("F", HANDLE_F, "forward"),
            ("R", HANDLE_R, "reverse"),
        ):
            core = ref[core_key]
            spacer = spacers.get((locus, direction), "")
            sequence = handle_key + spacer + core
            qc = oligo_qc(sequence)
            assert qc is not None, (locus, direction, sequence)
            entry = {
                "primer_id": f"{locus}_{direction}",
                "locus": locus,
                "direction": direction,
                "universal_handle": handle_key,
                "spacer": spacer,
                "genomic_core": core,
                "order_sequence_5to3": sequence,
                "length_nt": len(sequence),
                "core_length_nt": len(core),
                "core_Tm_C": primer3.calc_tm(
                    core, **{key: value for key, value in THERMO.items() if key != "temp_c"}
                ),
                "core_GC_percent": gc_percent(core),
                "full_sequence_Tm_C_descriptive": primer3.calc_tm(
                    sequence, **{key: value for key, value in THERMO.items() if key != "temp_c"}
                ),
                "max_homopolymer_nt": max_run(sequence),
                "purification": "HPLC",
                "qc_status": "PASS_COMPUTATIONAL_ONLY",
                **qc,
            }
            oligos.append(entry)
            oligo_index[entry["primer_id"]] = entry

        pair = pair_qc(
            oligo_index[f"{locus}_F"]["order_sequence_5to3"],
            oligo_index[f"{locus}_R"]["order_sequence_5to3"],
        )
        assert pair is not None, locus
        pairs.append({"locus": locus, "status": "PASS_COMPUTATIONAL_ONLY", **pair})
        loci[locus]["PCR1_complete_product_length_bp"] = (
            ref["product_length"] + len(HANDLE_F) + len(HANDLE_R) + len(spacers.get((locus, "R"), ""))
        )

    handle_entries = []
    for handle_id, sequence in (("Universal_F", HANDLE_F), ("Universal_R", HANDLE_R)):
        qc = oligo_qc(sequence)
        assert qc is not None, handle_id
        handle_entries.append(
            {
                "handle_id": handle_id,
                "sequence_5to3": sequence,
                "length_nt": len(sequence),
                "Tm_C_descriptive": primer3.calc_tm(
                    sequence, **{key: value for key, value in THERMO.items() if key != "temp_c"}
                ),
                "GC_percent": gc_percent(sequence),
                "qc_status": "PASS_COMPUTATIONAL_ONLY",
                **qc,
            }
        )
    handle_pair = pair_qc(HANDLE_F, HANDLE_R)
    assert handle_pair is not None

    # The original sample map contains the real pegRNA group identities. Reuse one
    # representative biological replicate because the same 20 PCR1 definitions are
    # repeated independently for B1, B2 and B3.
    samples_b1 = {
        (sample["locus"], sample["group"]): sample
        for sample in old["samples"]
        if sample["biorep"] == 1
    }
    pcr1_map = []
    for group, level in GROUPS:
        for locus in LOCUS_ORDER:
            sample = samples_b1[(locus, group)]
            pcr1_map.append(
                {
                    "group": group,
                    "level": level,
                    "locus": locus,
                    "synthesis_name": sample["synthesis_name"],
                    "original_rank": sample["original_rank"],
                    "predicted_efficiency": sample["predicted_efficiency"],
                    "forward_primer_id": f"{locus}_F",
                    "reverse_primer_id": f"{locus}_R",
                    "genomic_product_length_bp": loci[locus]["genomic_product_length_bp"],
                    "PCR1_complete_product_length_bp": loci[locus]["PCR1_complete_product_length_bp"],
                    "repeated_in_bioreps": "B1;B2;B3",
                    "pooling_instruction": "各位点单独PCR1、纯化定量后，按组将4个位点等摩尔混合",
                }
            )

    libraries = []
    for biorep in range(1, 4):
        for group, level in GROUPS:
            libraries.append(
                {
                    "library_id": f"LIB_B{biorep}_{group}",
                    "biorep": f"B{biorep}",
                    "group": group,
                    "level": level,
                    "pooled_loci": ";".join(LOCUS_ORDER),
                    "pool_component_count": 4,
                    "external_index": "由生工分配；15库必须唯一",
                    "read_pairs_budget": 40000,
                    "nominal_read_pairs_per_locus_before_QC": 10000,
                    "identity_logic": "外部index区分15个文库；比对坐标区分4个位点",
                }
            )

    old_pb = {item["locus"]: item for item in old["primerblast"]}
    rejected_candidate_json = EVIDENCE / "PrimerBLAST_HEK3_handle_candidate_20260915T071059Z.json"
    rejected_candidate_html = EVIDENCE / "PrimerBLAST_HEK3_handle_candidate_20260915T071059Z.html"
    assert rejected_candidate_json.exists() and rejected_candidate_html.exists()
    html_text = rejected_candidate_html.read_text(errors="replace")
    assert "product length = 184" in html_text and "product length = 2191" in html_text
    assert "NC_000009.12" in html_text and "NC_000001.11" in html_text

    checks = []

    def check(label: str, condition: bool, evidence: str) -> None:
        assert condition, label
        checks.append({"check": label, "status": "PASS", "evidence": evidence})

    check(
        "8条完整订购序列仅含ACGT且互不重复",
        len(oligos) == len({item["order_sequence_5to3"] for item in oligos}) == 8
        and all(re.fullmatch(r"[ACGT]+", item["order_sequence_5to3"]) for item in oligos),
        "本次release序列重建",
    )
    check(
        "完整订购序列长度为52-58 nt",
        min(item["length_nt"] for item in oligos) == 52
        and max(item["length_nt"] for item in oligos) == 58,
        "长度计算",
    )
    check(
        "所有基因特异核心Tm位于59-62 C",
        all(59 <= item["core_Tm_C"] <= 62 for item in oligos),
        "Primer3，50 mM单价盐、1.5 mM Mg2+、0.6 mM dNTP、50 nM寡核苷酸",
    )
    check(
        "8条全长引物与4对配对通过声明的保守结构筛选",
        len(pairs) == 4,
        "Primer3 60 nt窗口 + ViennaRNA DNA Mathews2004参数",
    )
    check(
        "两条handle单独作为PCR2引物通过声明的结构筛选",
        handle_pair is not None,
        "同上",
    )
    check(
        "4组原始基因特异核心在保存的Primer-BLAST结果中仅报告目标产物",
        all("Only the intended" in old_pb[locus]["result_status"] for locus in LOCUS_ORDER),
        "2026-08-31保存的Primer-BLAST结果；本次未改变3'基因特异核心",
    )
    check(
        "HEK3新短候选因出现2191 bp chr1潜在产物而未采用",
        "product length = 2191" in html_text,
        "本次经授权提交的NCBI Primer-BLAST结果",
    )
    check(
        "每个生物学重复20个PCR1反应，最终共15个按组文库",
        len(pcr1_map) == 20 and len(libraries) == 15,
        "4位点×5组×3重复；每组按重复混合4个位点",
    )
    check(
        "每个PCR1产物覆盖programmed edit且编辑位点距两端3'至少45 bp",
        all(
            min(
                locus["edit_bases_after_forward_3prime"],
                locus["edit_bases_before_reverse_3prime"],
            )
            >= 45
            for locus in loci.values()
        ),
        "原始参考序列与引物几何",
    )

    validation = {
        "status": "PASS_COMPUTATIONAL_ONLY_WET_LAB_PILOT_PENDING",
        "checks": checks,
        "oligo_count": len(oligos),
        "matched_pair_count": len(pairs),
        "handle_pair_status": "PASS_COMPUTATIONAL_ONLY",
        "full_oligo_length_range_nt": [
            min(item["length_nt"] for item in oligos),
            max(item["length_nt"] for item in oligos),
        ],
        "max_full_oligo_hairpin_Tm_C": max(
            item["primer3_hairpin_window60_max_Tm_C"] for item in oligos
        ),
        "max_full_oligo_self_dimer_Tm_C": max(
            item["primer3_self_dimer_window60_full_partner_max_Tm_C"] for item in oligos
        ),
        "max_full_oligo_3prime_end_Tm_C": max(
            item["primer3_3prime_anchor60_vs_full_self_Tm_C"] for item in oligos
        ),
        "max_matched_pair_dimer_Tm_C": max(
            item["primer3_pair_dimer_window60_full_partner_max_Tm_C"] for item in pairs
        ),
        "DNA_parameter_set": RNA.last_parameter_file(),
        "primer3_version": primer3.__version__,
        "vienna_version": RNA.__version__,
    }

    release = {
        "release_id": "TFM-PCR-UNIVERSAL-HANDLE-20260915-v1",
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "status": validation["status"],
        "architecture": "PCR1: universal handle + optional spacer + genomic core; PCR2: provider handle primer + external index/adapters",
        "inline_barcode": False,
        "unique_order_oligos": 8,
        "PCR1_reactions_per_biorep": 20,
        "PCR1_reactions_total": 60,
        "final_libraries": 15,
        "pooling_unit": "same biological replicate and same treatment group; four loci pooled after separate PCR1, cleanup and quantification",
        "handles": handle_entries,
        "handle_pair_metrics": handle_pair,
        "oligos": oligos,
        "matched_pair_metrics": pairs,
        "loci": loci,
        "PCR1_map_20_per_biorep": pcr1_map,
        "libraries_15": libraries,
        "HEK3_decision": {
            "selected_core_pair": old["references"]["HEK3"]["id"],
            "reverse_spacer": "AC",
            "reason": "保留旧3'核心的保存Primer-BLAST特异性；2 nt spacer使全长reverse引物通过保守发卡阈值",
            "analysis_action": "剪切完整引物序列；至少从reverse read去除handle+AC+genomic core",
            "rejected_candidate": "HEK3_8ccad60740",
            "rejected_candidate_result": "184 bp chr9 target plus a 2191 bp chr1 potential R/R product",
            "rejected_candidate_result_sha256": sha256(rejected_candidate_json),
        },
        "source_release": {
            "file": old_path.name,
            "release_id": old["release_id"],
            "sha256": sha256(old_path),
        },
        "primerblast": [
            {
                "locus": locus,
                "core_pair_id": old_pb[locus]["primer_pair_id"],
                "status": old_pb[locus]["result_status"],
                "saved_result": old_pb[locus]["local_html"],
            }
            for locus in LOCUS_ORDER
        ],
        "calculation_parameters": {
            "primer3": THERMO,
            "screening_limits": LIMITS,
            "full_oligo_Tm_note": "描述性；PCR1首轮退火主要由3'基因特异核心决定",
        },
        "references": [
            {
                "name": "生工HI-GEAS操作指南（保存页）",
                "local_file": "HI_GEAS_guide_page1.png",
                "use": "标准33/34 nt搭桥序列、扩增区域和送样字段口径",
            },
            {
                "name": "Illumina Complete Long Read - Append Index Adapters",
                "url": "https://support-docs.illumina.com/LP/Ilmn_Complete_Long_Read/Content/LP/IlluminaLongRead/IndexLibraries.htm",
                "use": "index PCR添加测序接头的官方说明",
            },
            {
                "name": "eLife two-step amplicon PCR example",
                "url": "https://elifesciences.org/articles/85795/figures",
                "use": "第一轮handle尾引物与第二轮adapter-index-handle引物架构示例",
            },
            {
                "name": "Adapterama II",
                "url": "https://peerj.com/articles/7786.pdf",
                "use": "两轮扩增和通用尾序列的同行评议方法实例",
            },
        ],
        "limitations": [
            "计算筛选不能保证真实HeLa或HepG2 gDNA上的扩增成功率、产量、等位基因平衡或无偏倚。",
            "保存的Primer-BLAST基于参考基因组与当时的检索参数；未测定实际细胞亚系的引物结合位点变异、拷贝数和结构变异。",
            "PCR1必须按位点单独扩增；不得直接将4个位点引物在同一gDNA反应中多重PCR。",
            "PCR1纯化定量后按分子数等摩尔混合；等体积混合仅在四个产物浓度与长度已经校正一致时成立。",
            "15个组×重复文库必须保持分开，直到生工为每库添加唯一外部index。",
            "HEK3 reverse引物含2 nt AC非基因组spacer；分析时需随完整引物一起剪切。",
            "上机前仍需做小规模gDNA PCR、单一主带、阴性对照和产物定量验证。",
        ],
        "validation": validation,
    }

    release_path = OUT / "handle_release.json"
    release_path.write_text(json.dumps(release, ensure_ascii=False, indent=2) + "\n")
    (EVIDENCE / "computational_validation.json").write_text(
        json.dumps(validation, ensure_ascii=False, indent=2) + "\n"
    )
    print(
        json.dumps(
            {
                "status": release["status"],
                "release_id": release["release_id"],
                "oligos": len(oligos),
                "pairs": len(pairs),
                "libraries": len(libraries),
                "lengths_nt": [item["length_nt"] for item in oligos],
                "PCR1_complete_products_bp": {
                    locus: data["PCR1_complete_product_length_bp"] for locus, data in loci.items()
                },
                "qc_maxima": validation,
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
