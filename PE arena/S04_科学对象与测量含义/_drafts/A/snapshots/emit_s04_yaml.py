#!/usr/bin/env python3
"""Emit S04 Agent A YAML drafts. Minimal emitter (no PyYAML)."""
from __future__ import annotations

from pathlib import Path

ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project/PE arena/S04_科学对象与测量含义/_drafts/A")


def dump(obj, indent=0) -> str:
    sp = "  " * indent
    if obj is None:
        return "null"
    if isinstance(obj, bool):
        return "true" if obj else "false"
    if isinstance(obj, int) and not isinstance(obj, bool):
        return str(obj)
    if isinstance(obj, float):
        return repr(obj)
    if isinstance(obj, str):
        if obj == "":
            return '""'
        needs_quote = (
            any(c in obj for c in ":#{}[]&*!|>'\"%@`,\n")
            or obj.strip() != obj
            or obj.lower() in {"null", "true", "false", "yes", "no", "on", "off"}
            or obj in {"-", "+", "?"}
            or obj[:1] in {"-", "+", "?", "@", "`", "*", "&", "%", "!", "|", ">"}
        )
        if needs_quote:
            return '"' + obj.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'
        return obj
    if isinstance(obj, (list, tuple)):
        if not obj:
            return "[]"
        lines = []
        for x in obj:
            if isinstance(x, (dict, list, tuple)):
                inner = dump(x, indent + 1)
                if inner.startswith("{") or inner.startswith("["):
                    lines.append(sp + "- " + inner)
                else:
                    first, *rest = inner.splitlines()
                    lines.append(sp + "- " + first.lstrip())
                    for r in rest:
                        lines.append(r)
            else:
                lines.append(sp + "- " + dump(x, 0))
        return "\n".join(lines)
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        lines = []
        for k, v in obj.items():
            key = dump(str(k), 0) if any(c in str(k) for c in " :") else str(k)
            if isinstance(v, (dict, list, tuple)) and v:
                lines.append(sp + f"{key}:")
                inner = dump(v, indent + 1)
                lines.append(inner)
            else:
                lines.append(sp + f"{key}: {dump(v, 0)}")
        return "\n".join(lines)
    return dump(str(obj), 0)


def write(name: str, obj) -> None:
    text = dump(obj) + "\n"
    (ROOT / name).write_text(text, encoding="utf-8")
    print("wrote", name, "chars", len(text))


def mapping(**kwargs):
    return kwargs


CANONICAL = {
    "meta": {
        "document": "canonical_objects",
        "date": "2026-09-23",
        "agent": "S04-A",
        "decision": "提案",
        "task_co_not_final": True,
        "not_accepted_baseline": True,
        "feasibility_audit_counts_are_risk_not_acceptance": True,
        "companion_md": "canonical_objects.md",
    },
    "id_rules": {
        "construct_id_excludes_pbs_rtt": True,
        "empty_values_must_not_share_one_global_id": True,
        "scoped_temp_id_pattern": "tmp.{source_family}.{asset}.{native_row_id}",
        "evidence_grades": ["source_explicit", "reconstructed", "inferred", "unknown", "ambiguous"],
    },
    "object_types": [
        {"id": "study_id", "represents": "研究"},
        {"id": "source_asset_id", "represents": "不可变文件资产"},
        {"id": "source_family_id", "represents": "原生实验来源族"},
        {"id": "library_family_id", "represents": "原生文库族"},
        {"id": "sequence_id", "represents": "确定序列"},
        {"id": "target_locus_id", "represents": "物种与装配下可核位点；不能定位则留空"},
        {"id": "construct_id", "represents": "被编辑靶标构建，不含 B1 可变 PBS/RTT"},
        {"id": "target_edit_id", "represents": "期望最终等位"},
        {"id": "design_id", "represents": "guide 或联合组件，角色化子表"},
        {"id": "context_id", "represents": "细胞/编辑器/递送/采样/选择"},
        {"id": "biosample_id", "represents": "可追溯培养或转染单位"},
        {"id": "replicate_id", "represents": "嵌套重复"},
        {"id": "measurement_id", "represents": "一次测量事件"},
        {"id": "observation_id", "represents": "设计×终点×处理版本"},
    ],
    "families": {
        "SF.PRIDICT2.MATHIS2024": {
            "libraries": ["LIB.PRIDICT2.DIVERSE", "LIB.PRIDICT2.TRIP", "LIB.PRIDICT2.ENDOGENOUS", "LIB.PRIDICT2.IN_VIVO", "LIB.PRIDICT2.TABLE8_NONPE"],
            "derived_not_native": ["LIB.DEEPPRIME.CLINVAR"],
        },
        "SF.DEEPPRIME.YU2023": {
            "libraries": ["LIB.DEEPPRIME.CLINVAR", "LIB.DEEPPRIME.SMALL", "LIB.DEEPPRIME.FINETUNE_MULTI_CONDITION"],
        },
        "SF.TP53.GOULD2024": {
            "libraries": ["LIB.TP53.SENSOR_D16"],
            "single_gene": True,
        },
        "SF.MINSEPIE.KOEPPEL2023": {
            "libraries": ["LIB.MINSEPIE.INSERTION"],
            "relative_abundance_not_B2": True,
        },
    },
    "samples": [
        {
            "sample_id": "SAMP.TP53.plus_SNV.peg_7047",
            "study_id": "STUDY.TP53.GOULD2024",
            "source_asset_id": "A.CACHE.049",
            "source_family_id": "SF.TP53.GOULD2024",
            "library_family_id": "LIB.TP53.SENSOR_D16",
            "sequence_id": "seq.WT_sensor.peg_7047",
            "target_locus_id": "tmp.SF.TP53.GOULD2024.chr17.7578406_unverified_assembly",
            "target_locus_note": "gene=TP53 chr17; assembly reconstructed hg19 not source_explicit",
            "construct_id": "con.TP53.sensor.L257R.WT60_plus_CorrectEdit60",
            "construct_id_components": ["WT_sensor", "CorrectEdit_sensor"],
            "target_edit_id": "edit.TP53.HGVSp.L257R",
            "design_id": "des.SF.TP53.GOULD2024.peg_7047",
            "design_roles": {"spacer": "protospacer column", "PBS": "CACCGAGGAC", "RTT": "TGGACCTCAGAAGGGCACACTACTA", "ngRNA": None},
            "context_id": "ctx.A549.D16.no_nutlin",
            "PAM_strand": "+",
            "variant_type": "SNV",
            "PBS_RTT_5to3": "ATCATCACACGGGAAGACTCCAGGTCAGGAGCCAC",
            "WT_sensor": "GCCCATCCTCACCATCATCACACTGGAAGACTCCAGGTCAGGAGCCACTTGCCACCCTGC",
            "CorrectEdit_sensor": "GCCCATCCTCACCATCATCACACGGGAAGACTCCAGGTCAGGAGCCACTTGCCACCCTGC",
            "measurement_id": None,
            "observation_id": None,
            "evidence_grade": "source_explicit",
            "class": "direction_plus_SNV",
        },
        {
            "sample_id": "SAMP.TP53.minus_DEL.peg_26392",
            "source_family_id": "SF.TP53.GOULD2024",
            "design_id": "des.SF.TP53.GOULD2024.peg_26392",
            "PAM_strand": "-",
            "variant_type": "DEL",
            "HGVSp": "R280EfsTer65",
            "PBS_RTT_5to3": "GCCGGTCTCCCCAGGACAGGCACAA",
            "class": "direction_minus_DEL",
        },
        {
            "sample_id": "SAMP.TP53.zero.peg_0",
            "source_family_id": "SF.TP53.GOULD2024",
            "design_id": "des.SF.TP53.GOULD2024.peg_0",
            "measurement_id": "meas.TP53.D16.R1",
            "observation_id": "obs.TP53.D16.R1.unfiltered.peg_0",
            "Reads_aligned_all_amplicons": 0,
            "corr_perc": 0.0,
            "WT_perc_backsub": 100.0,
            "missing_status": "undefined_no_coverage",
            "class": "missing_zero_aligned",
        },
        {
            "sample_id": "SAMP.P2.div.ACGGGCAG",
            "source_family_id": "SF.PRIDICT2.MATHIS2024",
            "library_family_id": "LIB.PRIDICT2.DIVERSE",
            "construct_id": "con.P2.diverse.win.99nt.ACGGGCAG",
            "design_id": "des.P2.barcode.ACGGGCAG",
            "barcode": "ACGGGCAG",
            "Name": "2956_NM_000374.5(UROD):c.499G>A (p.Glu167Lys)_editonly",
            "Mutation_Type": "1bpReplacement",
            "spacer": "20nt_starts_G",
            "wt_window_len": 99,
            "HEKaverageedited": 77.2001633717504,
            "class": "diverse_replacement_HEK_present",
        },
        {
            "sample_id": "SAMP.P2.div.deletion_0.pair",
            "source_family_id": "SF.PRIDICT2.MATHIS2024",
            "library_family_id": "LIB.PRIDICT2.DIVERSE",
            "Name": "deletion_0",
            "note": "same Name is not same construct",
            "designs": [
                {"barcode": "ACGCCGCG", "RTT": "AAAATA", "wide_initial_target_prefix": "GGCGTTTA"},
                {"barcode": "CCTCCAAA", "RTT": "ATGTGGGAAAATA", "wide_initial_target_prefix": "GGAGGTTA"},
            ],
            "class": "same_name_distinct_reporters",
        },
        {
            "sample_id": "SAMP.P2.div.TCTCTCTG.HEK_null",
            "barcode": "TCTCTCTG",
            "HEKaverageedited": None,
            "missing_status": "not_measured_in_HEK",
            "class": "missing_label",
        },
        {
            "sample_id": "SAMP.P2.sheet7.503NM",
            "library_family_id": "LIB.PRIDICT2.ENDOGENOUS",
            "design_id": "des.P2.sheet7.503NM",
            "pegRNA_shortname": "503NM",
            "original_target_prefix": "AGCTGGACTCACCCACTCATTTTAACAGATGGCCAAGC",
            "K562_edited_percentage_endogenous": 13.6945654746008,
            "K562_edited_percentage_reporter": 2.23025603305119,
            "prediction_columns_isolated": ["PRIDICT1_editing_score_Mathis2023", "PRIDICT2_0_editing_Score_deep_HEK", "ePRIDICT_prediction_full"],
            "class": "reporter_endogenous_pairing",
        },
        {
            "sample_id": "SAMP.P2.sheet12.TTGAGGTGTACCGGAG",
            "library_family_id": "LIB.PRIDICT2.TRIP",
            "barcode": "TTGAGGTGTACCGGAG",
            "chromosome": "chr3",
            "position": 5775523,
            "PE_editing_efficiency": 50.4289178086731,
            "construct_id": "tmp.SF.PRIDICT2.TRIP.barcode.TTGAGGTGTACCGGAG",
            "target_locus_id": None,
            "block": "BLK.TRIP.LUT",
            "class": "trip_unverified_coordinates",
        },
        {
            "sample_id": "SAMP.P2.sheet8.ABE8e",
            "library_family_id": "LIB.PRIDICT2.TABLE8_NONPE",
            "editor": "ABE8e",
            "exclude_from_pe_truth": True,
            "class": "non_pe_control",
        },
        {
            "sample_id": "SAMP.DP.feat8.No1",
            "source_family_id": "SF.DEEPPRIME.YU2023",
            "library_family_id": "LIB.DEEPPRIME.CLINVAR",
            "design_id": "des.DP.No.1",
            "No": 1,
            "WT74_On": "GTGTTTTGGCGTGGAGGGAGGTCCAGGGGTGAAAATCATATCTATTCTGAAAGAAACAAACAGAGCAGGGATTA",
            "Edited74_On": "xxxxxxxxxxGTGGAGGGAGGTCCGGGGTGAAAATxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx",
            "type_del": 1,
            "Fold": "Test",
            "Measured_PE_efficiency": 9.89010989,
            "product_kind": "author_masked_edited74",
            "class": "clinvar_deletion_masked",
        },
        {
            "sample_id": "SAMP.DP.feat8.No153316.zero",
            "No": 153316,
            "type_ins": 1,
            "Measured_PE_efficiency": 0.0,
            "missing_status": "unknown_denominator_processed_zero",
            "class": "processed_zero",
        },
        {
            "sample_id": "SAMP.DP.small.293T.No7",
            "library_family_id": "LIB.DEEPPRIME.SMALL",
            "subexperiment_id": "SE.SMALL_HEK293T",
            "context_id": "ctx.HEK293T.PE2.Conv",
            "No": 7,
            "class": "small_293T",
        },
        {
            "sample_id": "SAMP.DP.small.A549.No4",
            "subexperiment_id": "SE.SMALL_A549",
            "context_id": "ctx.A549.PE2max.Opti",
            "not_optiprime_hsu2026": True,
            "No": 4,
            "class": "small_A549",
        },
        {
            "sample_id": "SAMP.MP.Gly4.FANCF",
            "source_family_id": "SF.MINSEPIE.KOEPPEL2023",
            "construct_id": "con.MINSEPIE.target.FANCF",
            "design_id": "des.MINSEPIE.Gly4",
            "name": "Gly4",
            "insertion": "GGG",
            "target": "FANCF",
            "cell_line": "HEK293T",
            "experiment": "FANCF_293T_PE2_3",
            "percIns": 1.8754581841027285,
            "endpoint_contract_id": "EC.MINSEPIE.RESULTS.percIns.v0",
            "class": "relative_abundance_near_replicate_mean",
        },
        {
            "sample_id": "SAMP.MP.scaled.FANCF_10nt",
            "name": "FANCF_10nt_seqs",
            "experiment": "FANCF_293T_PE2_6",
            "percIns": 1.1462816646945242,
            "arith_mean_R": 1.3352924436178795,
            "class": "percIns_not_replicate_mean",
        },
        {
            "sample_id": "SAMP.MP.rc_not_cell",
            "cell_line_field": "rc",
            "experiment_examples": ["ACTBrc_293T_barnacle", "LMNB1rc_293T_barnacle", "TP53rc_293T_barnacle"],
            "class": "ambiguous_cell_line_name",
        },
        {
            "sample_id": "SAMP.OPED.no_raw",
            "source_family_id": "SF.DESIGN.OPEDVAR.LIU2023",
            "rows": [],
            "parse_status": "unknown_missing_files",
            "class": "oped_bed_rule_only",
        },
        {
            "sample_id": "SAMP.CLINVAR.no_vcf",
            "source_family_id": "SF.DESIGN.CLINVAR.CATALOG",
            "rows": [],
            "parse_status": "unknown_missing_files",
            "class": "clinvar_variation_vs_allele_rule_only",
        },
        {
            "sample_id": "SAMP.EASYPRIME.no_rawX",
            "source_family_id": "SF.EASYPRIME.LI2021",
            "rows": [],
            "parse_status": "unknown_missing_files",
            "readme_rule": "four component rows equal one candidate",
            "class": "easyprime_four_component_rule_only",
        },
    ],
    "s01_hanging_proposal_only": [
        {"objects": "Diverse library", "scientific_task_ids": ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.B3.cross_cell_editor_source_regime", "S01.ST.R0.native_replay_access_check"], "not": "B1_multicandidate_under_full_window"},
        {"objects": "sheet7", "scientific_task_ids": ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime", "S01.ST.B2.matched_endpoint_precise_edit_prediction"]},
        {"objects": "MinsePIE percIns", "scientific_task_ids": ["S01.ST.INS.relative_insertion_abundance"], "not": "S01.ST.B2"},
        {"objects": "TP53 D16", "scientific_task_ids": ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.B1.exact_edit_candidate_selection"], "note": "B1 only as existence of multi-design constructs; not eligible"},
        {"objects": "DeepPrime ClinVar", "scientific_task_ids": ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.R0.native_replay_access_check"], "not": "PRIDICT2_joint_unseen"},
        {"objects": "Nutlin P0 FUNC", "scientific_task_ids": ["S01.ST.FUNC.functional_recovery", "S01.ST.SCREEN.enrichment_or_dropout"], "endpoint_contract": "unknown_missing_files"},
    ],
}

FIELD_DICTS = {
    "meta": {
        "document": "field_semantic_dictionary",
        "date": "2026-09-23",
        "agent": "S04-A",
        "decision": "提案",
        "companion_md": "field_semantic_dictionary.md",
    },
    "mappings": [
        mapping(id="F.TP53.PBS_RTT_5to3", native_field="PBS_RTT_5to3", object="design", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="nt string", direction="pegRNA 5to3 extension", computation="plus: rev(RTT)+rev(PBS); minus: RTT+PBS", value_range="len=PBS+RTT", missing="none in design table", evidence="p53_design.csv; snapshots independent_probe", target_field="extension_5to3", transform="reconstruct then match native column", evidence_grade="reconstructed"),
        mapping(id="F.TP53.PBS", native_field="PBS", object="design", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="nt", direction="display strand; plus needs reverse to 5to3", computation="as published", value_range="PBS_length matches strlen", missing="none", evidence="p53_design.csv", target_field="pbs_display", transform="keep native; do not concatenate as 5to3 on plus", evidence_grade="source_explicit"),
        mapping(id="F.P2.Extension_seq", native_field="Extension_seq", object="design", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="nt", direction="5to3 as published", computation=None, value_range="string", missing="unknown if empty", evidence="pridict2_supplement.xlsx sheet 2", target_field="extension_5to3_native", transform="do not swap with RT-PBS", evidence_grade="source_explicit"),
        mapping(id="F.DP.RT-PBSlen", native_field="RT-PBSlen", object="design", subexperiment="SE.HT_CLINVAR_LIBRARY", unit="nt count", direction="RT then PBS naming", computation="PBSlen+RTlen", value_range="positive int", missing="none observed", evidence="Feat8 census", target_field="rt_pbs_len", transform="identity check only", evidence_grade="source_explicit"),
        mapping(id="F.TP53.RTT_length", native_field="RTT_length", object="design", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="nt", direction="length of RTT string including edit and overhang", computation="len(RTT)", value_range="matches strlen 28219/28219 observed", missing="none", evidence="p53_design.csv", target_field="rtt_len_native", transform="recompute from fragment if public length needed", evidence_grade="source_explicit"),
        mapping(id="F.P2.RTTlength", native_field="RTTlength", object="design", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="nt", direction="includes overhang separately as RTToverhanglength", computation=None, value_range="int", missing="unknown", evidence="sheet 2", target_field="rtt_len_native", transform="do not merge with DeepPrime RTlen", evidence_grade="source_explicit"),
        mapping(id="F.DP.RTlen", native_field="RTlen", object="design", subexperiment="SE.HT_CLINVAR_LIBRARY", unit="nt", direction="RT template length in Feat8", computation=None, value_range="int", missing="none", evidence="Feat8", target_field="rt_len_native", transform="not TP53 RTT_length", evidence_grade="source_explicit"),
        mapping(id="F.TP53.distance_to_nick", native_field="distance_to_nick", object="target_edit", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="bp", direction="plus-strand example matches 1-based nick arithmetic", computation="variant vs nick", value_range="positive int", missing="none in sampled", evidence="peg_0 reconstruction", target_field="distance_to_nick_native", transform="keep interval not scalar merge", evidence_grade="reconstructed"),
        mapping(id="F.P2.Editing_Position", native_field="Editing_Position", object="target_edit", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="index", direction="0/1 origin undeclared", computation=None, value_range="int", missing="unknown", evidence="sheet 2 header", target_field="edit_index_native", transform="do not merge with Edit_pos", evidence_grade="ambiguous"),
        mapping(id="F.DP.Edit_pos", native_field="Edit_pos", object="target_edit", subexperiment="SE.HT_CLINVAR_LIBRARY", unit="index in WT74", direction="origin undeclared", computation=None, value_range="int", missing="none", evidence="Feat8", target_field="edit_pos_wt74", transform="window-local only", evidence_grade="source_explicit"),
        mapping(id="F.MP.cell_line", native_field="cell_line", object="context", subexperiment="SE.FOUR_SITES_THREE_LINES_3604_INSERTS", unit=None, direction=None, computation=None, value_range="HEK293T,HAP1,HAP1dMLH1,rc", missing="none", evidence="minsepie_results.tsv", target_field="cell_or_control", transform="rc with experiment *rc_293T_barnacle is not a cell line", evidence_grade="reconstructed"),
        mapping(id="F.DP.A549_Opti_filename", native_field="file name PE2max_Opti", object="context", subexperiment="SE.SMALL_A549", unit=None, direction=None, computation=None, value_range=None, missing=None, evidence="dp_DP_variant_A549_PE2max_Opti_221114.csv", target_field="context_id", transform="not SF.OPTIPRIME.HSU2026", evidence_grade="inferred"),
        mapping(id="F.P2.HEKaverageedited", native_field="HEKaverageedited", object="observation", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="percent native_label", direction=None, computation="author average after library processing", value_range="0-100 or empty", missing="not_measured (7184 observed empties)", evidence="sheet 2", target_field="native_precise_edit_percent_HEK", transform="null stays not_measured; predictions isolated", evidence_grade="source_explicit"),
        mapping(id="F.DP.Measured_PE_efficiency", native_field="Measured_PE_efficiency", object="observation", subexperiment="SE.HT_CLINVAR_LIBRARY", unit="processed efficiency", direction=None, computation="author filter and correction; no class counts", value_range="non-negative; many zeros", missing="zeros are unknown_denominator not assayed zero", evidence="Feat8", target_field="native_processed_efficiency", transform="do not treat as TP53 corr_perc", evidence_grade="source_explicit"),
        mapping(id="F.TP53.corr_perc", native_field="corr_perc", object="observation", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="percent", direction=None, computation="100*correct_edit/aligned", value_range="0-100", missing="aligned 0 => undefined_no_coverage", evidence="D16 unfiltered census", target_field="native_precise_over_aligned", transform="matches 100-read example first denominator", evidence_grade="reconstructed"),
        mapping(id="F.MP.percIns", native_field="percIns", object="observation", subexperiment="SE.FOUR_SITES_THREE_LINES_3604_INSERTS", unit="relative abundance", direction=None, computation="often mean of R1-3; sometimes library scaling", value_range="non-negative", missing="0 is relative zero not B2", evidence="minsepie_results.tsv", target_field="native_relative_insertion", transform="never rename to absolute efficiency", evidence_grade="source_explicit"),
        mapping(id="F.TP53.PEGG_score", native_field="PEGG_score", object="design", subexperiment="SE.TP53_SINGLE_GENE_SENSOR", unit="score", direction=None, computation="author designer", value_range="numeric", missing="none", evidence="p53_design.csv", target_field="author_design_score", transform="not a measurement", evidence_grade="source_explicit"),
        mapping(id="F.P2.wide_initial_target", native_field="wide_initial_target", object="construct", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="nt", direction="physical reporter 99nt", computation=None, value_range="99 nt complete rows", missing="36 incomplete windows observed as 29803-29767", evidence="sheet 2 vs splits join", target_field="physical_wt_window", transform="not equal to splits column of same name", evidence_grade="source_explicit"),
        mapping(id="F.P2.wide_initial_train", native_field="wide_initial_train", object="construct", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="nt", direction="training view", computation=None, value_range="string", missing=None, evidence="sheet 2 equals splits wide_initial_target 22956/22956", target_field="train_wt_window", transform="keep separate from physical", evidence_grade="reconstructed"),
        mapping(id="F.P2.spacer", native_field="spacer", object="design", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS", unit="nt", direction="20 nt including extra G", computation="G + 19 nt binding", value_range="len 20 complete rows", missing="none complete", evidence="sheet 2; genet_PrimeEditor.py MFE4", target_field="spacer_20", transform="do not reject for len!=19", evidence_grade="source_explicit"),
        mapping(id="F.DP.PE2_PEmax", native_field="PE2 / PE2max in filenames", object="context", subexperiment="SE.SMALL_HEK293T / SE.SMALL_A549", unit=None, direction=None, computation=None, value_range=None, missing="composition beyond name unknown", evidence="filenames", target_field="editor_label_author", transform="save author name; do not impute ngRNA or MMR", evidence_grade="inferred"),
        mapping(id="F.P2.PRIDICT_pred", native_field="PRIDICT2_0_editing_Score_deep_HEK", object="model_prediction", subexperiment="SE.DIVERSE_HEK293T_K562_BACKGROUNDS and sheet7", unit="score", direction=None, computation="model", value_range="numeric", missing="not a missing measurement", evidence="sheet 2 and 7", target_field="model_prediction", transform="never fill measurement", evidence_grade="source_explicit"),
    ],
}


def contract(
    cid, source_family, library, subexperiment, assets, measurement_object, numerator, denominator,
    decision_window, background, tech, replicate_unit, limits, native_vs_derived, s01, status="interpretable_partial",
    extra=None,
):
    d = {
        "endpoint_contract_id": cid,
        "source_family_id": source_family,
        "library_family_id": library,
        "subexperiment_id": subexperiment,
        "assets": assets,
        "measurement_object": measurement_object,
        "numerator": numerator,
        "denominator": denominator,
        "decision_window": decision_window,
        "background": background,
        "technical_processing": tech,
        "replicate_and_unit": replicate_unit,
        "measurement_limits": limits,
        "native_vs_derived": native_vs_derived,
        "s01_hanging_proposal_only": s01,
        "status": status,
        "task_eligible": False,
        "model_comparable": False,
    }
    if extra:
        d.update(extra)
    return d


CONTRACTS = {
    "meta": {
        "document": "endpoint_contracts",
        "date": "2026-09-23",
        "agent": "S04-A",
        "decision": "提案",
        "companion_md": "测量合同.md",
        "three_denominator_example": {
            "valid_reads": 100,
            "precise": 20,
            "other": 20,
            "WT": 60,
            "precise_over_all": 0.20,
            "precise_over_precise_plus_WT": 0.25,
            "precise_over_edited": 0.50,
            "note": "same ratio unit, different endpoints; cannot recover one from another by unit change alone",
        },
    },
    "contracts": [
        contract(
            "EC.PRIDICT2.DIVERSE.library_precise_edit.v0",
            "SF.PRIDICT2.MATHIS2024", "LIB.PRIDICT2.DIVERSE", "SE.DIVERSE_HEK293T_K562_BACKGROUNDS",
            ["A.CACHE.026 sheet2", "A.CACHE.025 splits"],
            "pooled reporter library; HEK293T/K562/K562-MLH1dn/AdV as condition columns",
            "*averageedited precise-edit-related percent (author)",
            "author processed valid-edit denominator; class counts absent",
            "physical wide_initial_target / wide_mutated_target 99nt; not wide_initial_train",
            "library background-ratio correction described in paper; not invertible here",
            "FASTQ not fetched; barcode demux unreproduced",
            "column says average; replicate hierarchy unknown; percent",
            "conservative full-window multicandidate groups observed 0; Name is not construct; HEK null=not measured",
            "native_label percents; predictions isolated; splits are not a new experiment",
            ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.B3.cross_cell_editor_source_regime", "S01.ST.R0.native_replay_access_check"],
            extra={"hard_limit": "full_window_B1_groups_observed_0", "observed_n_rows_not_baseline": 29803},
        ),
        contract(
            "EC.PRIDICT2.SHEET7.reporter_endogenous_pairing.v0",
            "SF.PRIDICT2.MATHIS2024", "LIB.PRIDICT2.ENDOGENOUS", "SE.REPORTER_ENDOGENOUS_PAIRING",
            ["A.CACHE.026 sheet7"],
            "endogenous locus AND matched reporter; cells K562 HEK293T HepG2",
            "edited_percentage_endogenous and _reporter as separate numerators",
            "author percent; no reads",
            "endogenous chr/pos/hg38 in sheet; reporter window not 99nt here",
            "CRISPResso2 plus control subtraction claimed in paper; FASTQ unreproduced",
            "pairing completeness uncertified",
            "cell columns are contexts not technical replicates; *_ratio is derived",
            "do not sum cell pairs as new guides; isolate PRIDICT/ePRIDICT prediction columns",
            "native percents; ratio reconstructed from two percents; predictions not measurements",
            ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime", "S01.ST.B2.matched_endpoint_precise_edit_prediction"],
            extra={"observed_n_rows_not_baseline": 146},
        ),
        contract(
            "EC.PRIDICT2.SHEET12.TRIP_unverified_LUT.v0",
            "SF.PRIDICT2.MATHIS2024", "LIB.PRIDICT2.TRIP", "SE.TRIP_K562_ACTUAL_INTEGRATION",
            ["A.CACHE.026 sheet12"],
            "claimed integrated reporters; actual-integration LUT uncertified",
            "PE_editing_efficiency (ABE/BE/Cas9 columns are non-PE)",
            "unknown processed proportion",
            "chromosome/position in table; MUST NOT be used as source-genome LUT",
            "ENCODE window means are chromatin not edit background",
            "conversion of locus/chromatin truth paused",
            "barcode-level rows; mixed editors",
            "1182 PE non-null of 1202 observed; not a certified LUT",
            "native_label efficiencies; ENCODE aggregates are external features",
            ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime"],
            status="registered_conversion_paused",
            extra={"block_id": "BLK.TRIP.LUT"},
        ),
        contract(
            "EC.PRIDICT2.SHEET8.nonPE_exclude.v0",
            "SF.PRIDICT2.MATHIS2024", "LIB.PRIDICT2.TABLE8_NONPE", "SE.ABE_BE_CAS9_EXCLUDE_FROM_PE_TRUTH",
            ["A.CACHE.026 sheet8"],
            "ABE8e/BE4max/Cas9 controls",
            "non-PE edited_percentage",
            "author percent",
            "endogenous/reporter columns present",
            "not applicable to PE B2",
            "exclude from PE truth",
            "51 rows; 17 per editor observed",
            "must not enter PE B2/INS labels",
            "native non-PE",
            ["S01.ST.R0.native_replay_access_check"],
            status="registered_excluded_from_pe_truth",
        ),
        contract(
            "EC.PRIDICT2.INVIVO.unknown_missing_files.v0",
            "SF.PRIDICT2.MATHIS2024", "LIB.PRIDICT2.IN_VIVO", "SE.PRIMARY_OR_IN_VIVO_INSTALL",
            [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "dedicated in-vivo table not separately cached",
            "no invented sequences or denominators",
            ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.DEEPPRIME.CLINVAR.measured_pe_efficiency.v0",
            "SF.DEEPPRIME.YU2023", "LIB.DEEPPRIME.CLINVAR", "SE.HT_CLINVAR_LIBRARY",
            ["A.CACHE.009 Feat8 not copied into S04"],
            "ClinVar-style HT reporter",
            "Measured_PE_efficiency processed endpoint",
            "author filtered/corrected; class counts absent",
            "WT74_On 74nt; Edited74_On is masked",
            "paper-level; raw counts not recovered",
            "FASTQ not fetched; publisher counts missing",
            "Fold is recipe membership not biology replicate; percent-like processed unit",
            "cannot be PRIDICT2 new N or joint unseen; zeros lack depth",
            "native_label only; author_feature columns isolated",
            ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.R0.native_replay_access_check"],
            extra={"reuse": "R015 derived supervision in PRIDICT2"},
        ),
        contract(
            "EC.DEEPPRIME.SMALL.293T_PE2_Conv.v0",
            "SF.DEEPPRIME.YU2023", "LIB.DEEPPRIME.SMALL", "SE.SMALL_HEK293T",
            ["A.CACHE.010"],
            "same-study small library HEK293T PE2 Conv",
            "Measured_PE_efficiency",
            "same as ClinVar processed endpoint, not interchangeable by unit",
            "WT74",
            "unreproduced",
            "Test vs non-Test sequence-key overlap observed 11",
            "Fold membership; processed unit",
            "same study not new source_family",
            "native_label",
            ["S01.ST.B3.cross_cell_editor_source_regime", "S01.ST.B2.matched_endpoint_precise_edit_prediction"],
        ),
        contract(
            "EC.DEEPPRIME.SMALL.A549_PE2max_Opti.v0",
            "SF.DEEPPRIME.YU2023", "LIB.DEEPPRIME.SMALL", "SE.SMALL_A549",
            ["A.CACHE.011"],
            "same-study A549 PE2max Opti",
            "Measured_PE_efficiency",
            "processed; not OptiPrime Hsu2026",
            "WT74",
            "unreproduced",
            "filename Opti is not SF.OPTIPRIME",
            "Fold membership",
            "Test key overlap observed 11",
            "native_label",
            ["S01.ST.B3.cross_cell_editor_source_regime", "S01.ST.B2.matched_endpoint_precise_edit_prediction"],
        ),
        contract(
            "EC.DEEPPRIME.FINETUNE.unknown_missing_runmap.v0",
            "SF.DEEPPRIME.YU2023", "LIB.DEEPPRIME.FINETUNE_MULTI_CONDITION", "SE.ADDITIONAL_CELL_EDITOR_CONDITIONS",
            [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "condition-to-run map missing; pause covered-cross-cell claims",
            "no invented denominators",
            ["S01.ST.B3.cross_cell_editor_source_regime"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.TP53.D16.unfiltered_counts.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_D16_R1/R2/R3_unfiltered.csv"],
            "A549 TP53 sensor library D16 without Nutlin",
            "correct_edit counts (precise); byproduct_all separate",
            "Reads_aligned_all_amplicons; identity aligned=WT+correct+byproduct observed fail 0",
            "author CRISPResso amplicons; wt_qwc/edit_qwc often 5-55; FASTQ unreproduced",
            "this contract does not subtract plasmid",
            "unfiltered table includes 455 peg_id not in clean design",
            "R1 R2 R3 independent files; percent native from counts; three-denominator example applicable because class counts exist",
            "zero aligned is undefined_no_coverage not assayed zero edit; single gene",
            "raw counts and native_label percents",
            ["S01.ST.B2.matched_endpoint_precise_edit_prediction", "S01.ST.B1.exact_edit_candidate_selection"],
            extra={"note_B1": "multi-design constructs exist; B1 not approved in S04"},
        ),
        contract(
            "EC.TP53.D16.backsub.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_D16_R1/R2/R3_backsub.csv"],
            "same measurements as unfiltered",
            "corr_perc_backsub",
            "same aligned counts; formula max(0, corr_perc - plasmid_corr_perc) fail 0 on 28219 design keys",
            "same windows",
            "plasmid library composition as background",
            "not a new experiment",
            "WT_perc_backsub=100 can coexist with aligned 0",
            "backsub != new wet experiment",
            "reconstructed from parent unfiltered + plasmid",
            ["S01.ST.B2.matched_endpoint_precise_edit_prediction"],
            extra={"parent_contract_id": "EC.TP53.D16.unfiltered_counts.v0"},
        ),
        contract(
            "EC.TP53.PLASMID.library_composition.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_plasmid_unfiltered.csv"],
            "plasmid library composition not cellular editing",
            "correct_edit-like counts in plasmid context",
            "aligned reads of plasmid amplicons",
            "same schema as D16",
            "this table IS the background source for backsub",
            "not B2",
            "single table",
            "cannot be used as cellular efficiency",
            "raw/native in plasmid context",
            ["S01.ST.R0.native_replay_access_check"],
        ),
        contract(
            "EC.TP53.D3.format_viewed_not_requantified.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_D3_A549_sensor.csv", "p53_D3_endogenous.csv"],
            "per-read classifications",
            "not requantified",
            "not requantified",
            "format only",
            "n/a",
            "large files not copied into S04",
            "n/a",
            "D3 efficiency contract not recovered",
            "raw read classifications only",
            ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime"],
            status="format_viewed_not_requantified",
        ),
        contract(
            "EC.TP53.NUTLIN.unknown_missing_files.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_NUTLIN3_SELECTION",
            [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "Nutlin MAGeCK directories not in 58-file cache; pe_screening_tree.html is the wrong repo",
            "do not fill with PEGG_score or D16 corr_perc",
            ["S01.ST.FUNC.functional_recovery", "S01.ST.SCREEN.enrichment_or_dropout"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.MINSEPIE.RESULTS.percIns.v0",
            "SF.MINSEPIE.KOEPPEL2023", "LIB.MINSEPIE.INSERTION", "SE.FOUR_SITES_THREE_LINES_3604_INSERTS",
            ["minsepie_results.tsv"],
            "pooled insertion screens at named loci",
            "relative insertion abundance related quantity percIns",
            "NOT single-guide absolute edited probability",
            "insertion content vs guide; not PE precise-edit amplicon window",
            "library scaling on some experiments (fixed multipliers observed)",
            "no SRA; cannot pretend FASTQ reproduced",
            "R1 R2 R3 plus percIns which may differ from mean; relative unit",
            "hard limit: not B2; do not add to screendata row counts",
            "native percIns; z-score is later standardization not this contract",
            ["S01.ST.INS.relative_insertion_abundance"],
            extra={"hard_limit": "relative_abundance_not_B2"},
        ),
        contract(
            "EC.MINSEPIE.SCREENDATA.percIns.v0",
            "SF.MINSEPIE.KOEPPEL2023", "LIB.MINSEPIE.INSERTION", "SE.FOUR_SITES_THREE_LINES_3604_INSERTS",
            ["minsepie_screendata.csv"],
            "author main-screen view four targets with HA/PBS/spacer",
            "percIns",
            "same relative semantics as results view, fewer experiments",
            "four targets CLYBL EMX1 FANCF HEK3",
            "same family of processing",
            "view not a new source_family",
            "axis_name used later for percIns_z",
            "cannot be added to results 40436",
            "native percIns on a subset view",
            ["S01.ST.INS.relative_insertion_abundance"],
        ),
        contract(
            "EC.HERGER.unknown_missing_files.v0",
            "SF.HERGER2025", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "Zenodo processed not fetched; FASTQ intentionally not bulk-downloaded",
            "HAP1 is not primary T cells",
            ["S01.ST.FUNC.functional_recovery"],
            status="unknown_missing_files",
            extra={"hard_limit": "HAP1_not_primary_T"},
        ),
        contract(
            "EC.PE7.unknown_missing_files.v0",
            "SF.PE7.YAN2024", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "processed matrices not fetched; GSE253424 is not pegRNA HT",
            "cell fraction vs allele efficiency uncertified",
            ["S01.ST.FUNC.functional_recovery"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.CFTR.unknown_missing_files.v0",
            "SF.CFTR.SOUSA2024", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "counts not fetched",
            "DNA edit vs functional rescue must be split when files arrive",
            ["S01.ST.FUNC.functional_recovery"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.UTPE.unknown_missing_files.v0",
            "SF.UTPE.VU2026", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "source XLSX not fetched",
            "callus vs T0 denominators unknown",
            ["S01.ST.CELL.edited_cell_fraction"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.FERREIRA.unknown_missing_files.v0",
            "SF.FERREIRA2022.MMR", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "Source Data not fetched",
            "do not merge with Chen as one MMR library",
            ["S01.ST.B3.cross_cell_editor_source_regime"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.LARGEDEL.unknown_missing_files.v0",
            "SF.LARGEDEL.2024", None, None, [],
            "unknown", "unknown", "unknown", "unknown", "unknown", "unknown", "unknown",
            "long-read tables not fetched; PE vs Cas9/BE not split",
            "pause B6 large-deletion truth",
            ["S01.ST.B6.product_purity", "S01.ST.B6.offtarget_risk"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.OPED.BED.parse_unknown_no_raw.v0",
            "SF.DESIGN.OPEDVAR.LIU2023", None, None, [],
            "no instance rows", "n/a", "n/a",
            "proprietary 5-column BED; EndLocation is edit; ignore StartLocation; A(/T) syntax",
            "n/a", "no runnable author example cached", "n/a",
            "do not invent rows",
            "rule-only",
            ["S01.ST.R0.native_replay_access_check"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.CLINVAR.VCF.parse_unknown_no_raw.v0",
            "SF.DESIGN.CLINVAR.CATALOG", None, None, [],
            "no frozen VCF rows", "n/a", "n/a",
            "Variation ID vs ALLELEID; install REF->ALT vs repair ALT->REF",
            "n/a", "no version-pinned VCF", "n/a",
            "Feat8 does not backfill ClinVar IDs",
            "rule-only",
            ["S01.ST.R0.native_replay_access_check"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.EASYPRIME.rawX.parse_unknown_no_raw.v0",
            "SF.EASYPRIME.LI2021", None, None, [],
            "no rawX rows", "n/a", "n/a",
            "four component rows per sample_ID equal one candidate",
            "n/a", "S03 README snapshot only", "n/a",
            "do not treat four rows as four candidates",
            "rule-only",
            ["S01.ST.R0.native_replay_access_check"],
            status="unknown_missing_files",
        ),
        contract(
            "EC.TP53.DESIGN.pegg_score_not_measurement.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_design.csv"],
            "design table only",
            "PEGG_score is not a numerator",
            "n/a",
            "n/a",
            "n/a",
            "n/a",
            "n/a",
            "design score must not fill edit truth",
            "author_feature",
            ["S01.ST.B1.exact_edit_candidate_selection"],
            status="design_only",
        ),
        contract(
            "EC.TP53.SENSOR_ENDOGENOUS.pairing_no_peg_id.v0",
            "SF.TP53.GOULD2024", "LIB.TP53.SENSOR_D16", "SE.TP53_SINGLE_GENE_SENSOR",
            ["p53_sensor_endogenous.csv"],
            "eight mutation names sensor vs endogenous D3/D7",
            "published percents",
            "unknown at guide resolution",
            "no peg_id",
            "unknown",
            "cannot certify eight exact designs",
            "mutation-name rows",
            "pairing entry only",
            "native_label without design key",
            ["S01.ST.B5.sensor_to_endogenous_or_in_vivo_regime"],
            status="interpretable_partial",
        ),
    ],
}

E1 = {
    "meta": {
        "document": "e1_representation_audit",
        "date": "2026-09-23",
        "agent": "S04-A",
        "decision": "提案",
        "companion_md": "E1分层报告.md",
        "do_not_merge_probability_and_stress_into_one_accuracy": True,
        "reference_zero_error_is_not_full_library_error_free": True,
        "parser_does_not_generate_reference": True,
        "no_second_adjudicator": True,
    },
    "splits": {
        "dev": {"seed": 7, "n": 24, "role": "choose TP53 strand formula only", "excluded_from_e1": True},
        "probability": {
            "seed": 20260923,
            "n": 36,
            "by_family": {"TP53": 16, "PRIDICT2": 8, "MinsePIE": 6, "DeepPrime": 6},
            "files": ["snapshots/e1_probability_rows_2026-09-23.json"],
        },
        "stress": {"n": 8, "files": ["snapshots/e1_stress_rows_2026-09-23.json"]},
        "census_not_e1": ["PBS_RTT_5to3 full-table identity", "D16 count identities", "Diverse window uniqueness"],
    },
    "probability_results": {
        "TP53": {
            "n": 16,
            "correct": {"peg_id": 16, "PBS_RTT_formula": 16, "extension_in_oligo": 16, "WT_neq_edit": 16},
            "error": {},
            "ambiguous": {"assembly_name": 16},
            "omission": {"full_CorrectEdit_not_substring_of_oligo": 16},
            "mis_isolation": 0,
        },
        "PRIDICT2": {
            "n": 8,
            "correct": {"barcode": 8, "spacer20_extra_G": 8, "length_fields": 8, "wt_in_finaloligo": 8, "HEK_null_as_not_measured": 1},
            "error": {},
            "ambiguous": {},
            "omission": {},
            "mis_isolation": 0,
        },
        "MinsePIE": {
            "n": 6,
            "correct": {"keys_readable": 6, "percIns_equals_mean_in_this_sample_only": 6},
            "error": {},
            "ambiguous": {},
            "omission": {"does_not_estimate_scaling_prevalence": True},
            "mis_isolation": 0,
            "note": "do not generalize percIns==mean; scaling lives in stress set",
        },
        "DeepPrime": {
            "n": 6,
            "correct": {"WT74_len": 6, "RTPBS_len_identity": 6, "type_onehot": 6},
            "error": {},
            "ambiguous": {"processed_zero_denominator": 1},
            "omission": {"no_class_counts": 6},
            "mis_isolation": 0,
        },
    },
    "stress_results": {
        "n": 8,
        "passed_identity_or_correct_isolation": [
            "TP53_plus_INS_formula",
            "TP53_minus_INS_formula",
            "peg_0_undefined_no_coverage",
            "peg_4_count_identity",
            "deletion_0_split_constructs",
            "spacer_extra_G",
            "percIns_ne_mean_keep_scaling",
            "feat8_masked_deletion_product_omission",
        ],
        "errors": [],
        "do_not_extrapolate_population_error_rate": True,
    },
    "census_observations_not_e1_accuracy": {
        "tp53_plus_formula": "14810/14810",
        "tp53_minus_formula": "13409/13409",
        "d16_aligned_identity_fail": 0,
        "d16_backsub_fail_on_design_keys": 0,
        "diverse_complete_window_pairs_with_gt1_row": 0,
        "sheet2_physical_vs_splits_name_equal": 0,
        "sheet2_train_vs_splits_name_equal": "22956/22956",
        "not_accepted_baseline": True,
    },
}


def main():
    write("canonical_objects.yaml", CANONICAL)
    write("field_semantic_dictionary.yaml", FIELD_DICTS)
    write("endpoint_contracts.yaml", CONTRACTS)
    write("e1_representation_audit.yaml", E1)


if __name__ == "__main__":
    main()
