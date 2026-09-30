import contextlib
import io
import json
import runpy
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project")
AUDIT_SCRIPT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/audit_combined_pegrna_candidates.py"
OUTPUT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_tfm_gradient16.json"


with contextlib.redirect_stdout(io.StringIO()):
    namespace = runpy.run_path(str(AUDIT_SCRIPT))
df = namespace["df"].copy()

df["soft_clean"] = (
    df["hard_pass"]
    & (~df["u6_5p_g_adjusted"])
    & (~df["poly_g4_spacer"])
    & df["rtt_length"].between(10, 30)
    & df["pbs_gc"].between(0.25, 0.80)
    & df["extension_gc"].between(0.25, 0.80)
)


SELECTION = {
    "FANCF": {
        "spacer": "GGAATCCCTTCTGCAGCACC",
        "ranks": [1, 2, 7, 55],
        "locus_reason": "同一文献 spacer；PAM 由 TGG→GGG，编辑后不再是 SpCas9 NGG PAM；最高分高且四档跨度均衡。",
        "literature_status": "文献 benchmark spacer；HeLa prime-editing数据集中使用该类内源位点。",
    },
    "DNMT1": {
        "spacer": "GGATTCCTGGTGCCAGAAAC",
        "ranks": [3, 5, 19, 106],
        "locus_reason": "同一 clean spacer；保留 0.586 的高分候选，同时避开原 rank 1/2 的 5′U6加G与 GGGG 风险；四档接近统一目标比例。",
        "literature_status": "经典 DNMT1 单碱基 prime-editing benchmark 靶区；所选 spacer 与文献 spacer 重叠但向前平移 1 nt。",
    },
    "HEK3": {
        "spacer": "GGCCCAGACTGAGCACGTGA",
        "ranks": [2, 9, 21, 143],
        "locus_reason": "替代 VEGFA；同一文献 spacer 可形成更平滑的四档梯度，且无需 U6 5′加G；该位点为非编码 benchmark，功能性选择偏倚较低。",
        "literature_status": "经典 HEK3 benchmark；已有 HeLa prime-editing实验使用。",
    },
    "EMX1": {
        "spacer": "GAGTCCGAGCAGAAGAAGAA",
        "ranks": [12, 18, 46, 224],
        "locus_reason": "同一文献 spacer；PAM 由 GGG→GTG 被破坏；四档比例接近预设且 PBS/RTT 均在常规范围。",
        "literature_status": "文献 benchmark spacer；已有 HeLa prime-editing实验使用。",
    },
}

LEVELS = ["高", "中高", "中低", "低"]
row_fields = [
    "round", "source_file", "source_task_row", "locus", "rank", "candidate_count", "design_id",
    "target_strand", "editor_system", "mutation_type", "edit_type", "edit_length", "edit_position",
    "pam_relative_to_edit", "nick_to_edit_distance", "right_homology_arm_length",
    "original_allele", "edited_allele", "predicted_efficiency",
    "nearest_hela_squared_distance", "nearest_hek293t_squared_distance",
    "spacer", "spacer_u6", "spacer_gc", "pbs", "pbs_length", "pbs_gc", "rtt", "rtt_original",
    "rtt_overhang", "rtt_length", "rt_overhang_length", "extension", "extension_gc",
    "pam_before", "pam_after", "pam_disrupted",
    "published_spacer", "u6_5p_g_adjusted", "poly_g4_spacer", "max_homopolymer_insert",
    "poly_t4_spacer", "poly_t4_extension", "internal_bsai", "extension_starts_c",
    "outside_validated_range", "rt_overhang_matches", "hard_pass", "soft_clean",
    "scaffold", "pegrna", "spacer_oligo_forward", "spacer_oligo_reverse",
    "extension_oligo_forward", "extension_oligo_reverse", "pcr_gg_oligo1", "pcr_gg_oligo2",
    "original_sequence_oriented", "edited_sequence_oriented", "wide_initial_target", "wide_mutated_target",
    "canonical_target_74", "base_before_edit", "base_after_edit", "base_before_nick", "base_after_nick",
]


selected_records = []
locus_summaries = []
for locus, spec in SELECTION.items():
    group = df[
        (df["locus"] == locus)
        & (df["spacer"] == spec["spacer"])
        & (df["rank"].isin(spec["ranks"]))
    ].copy()
    group["selection_order"] = group["rank"].map({rank: idx for idx, rank in enumerate(spec["ranks"])})
    group = group.sort_values("selection_order")
    if len(group) != 4:
        raise ValueError(f"{locus}: expected 4 rows, found {len(group)}")
    if group["rank"].astype(int).tolist() != spec["ranks"]:
        raise ValueError(f"{locus}: selected ranks do not match source")
    if not group["soft_clean"].all():
        bad = group.loc[~group["soft_clean"], ["rank", "design_id"]].to_dict("records")
        raise ValueError(f"{locus}: non-clean selected rows: {bad}")
    scores = group["predicted_efficiency"].astype(float).tolist()
    if not all(scores[i] > scores[i + 1] for i in range(3)):
        raise ValueError(f"{locus}: score order is not strictly decreasing")

    high_score = scores[0]
    for level, (_, row) in zip(LEVELS, group.iterrows()):
        record = {field: row[field] for field in row_fields}
        record.update({
            "gradient_level": level,
            "relative_to_high": float(row["predicted_efficiency"]) / high_score,
            "locus_reason": spec["locus_reason"],
            "literature_status": spec["literature_status"],
            "selection_reason": {
                "高": "该 spacer 家族内最高 soft-clean 预测值，作为阳性端点。",
                "中高": "与高档仍有可测差距，同时保持常规 PBS/RTT 与无明显序列缺陷。",
                "中低": "进入低效区但未靠近零分地板，用于检验模型能否识别效率下降。",
                "低": "约为高档的 12%，仍通过全部克隆与序列硬筛选，作为可实验的低效端点。",
            }[level],
        })
        selected_records.append(record)

    adjacent_folds = [scores[i] / scores[i + 1] for i in range(3)]
    locus_summaries.append({
        "locus": locus,
        "spacer": spec["spacer"],
        "original_ranks": spec["ranks"],
        "predicted_scores": scores,
        "relative_scores": [score / high_score for score in scores],
        "adjacent_folds": adjacent_folds,
        "high_low_fold": high_score / scores[-1],
        "score_span": high_score - scores[-1],
        "pbs_length_range": [int(group["pbs_length"].min()), int(group["pbs_length"].max())],
        "rtt_length_range": [int(group["rtt_length"].min()), int(group["rtt_length"].max())],
        "pam_disrupted": bool(group["pam_disrupted"].all()),
        "all_soft_clean": bool(group["soft_clean"].all()),
        "locus_reason": spec["locus_reason"],
        "literature_status": spec["literature_status"],
    })


selected = pd.DataFrame(selected_records)
checks = {
    "n_selected": int(len(selected)),
    "n_loci": int(selected["locus"].nunique()),
    "four_per_locus": bool((selected.groupby("locus").size() == 4).all()),
    "one_spacer_per_locus": bool((selected.groupby("locus")["spacer"].nunique() == 1).all()),
    "unique_design_id": bool(selected["design_id"].is_unique),
    "unique_pegrna": bool(selected["pegrna"].is_unique),
    "all_hard_pass": bool(selected["hard_pass"].all()),
    "all_soft_clean": bool(selected["soft_clean"].all()),
    "no_u6_adjustment": bool((~selected["u6_5p_g_adjusted"]).all()),
    "no_poly_t4": bool((~selected["poly_t4_spacer"] & ~selected["poly_t4_extension"]).all()),
    "no_internal_bsai": bool((~selected["internal_bsai"]).all()),
    "no_extension_start_c": bool((~selected["extension_starts_c"]).all()),
    "no_poly_g4_spacer": bool((~selected["poly_g4_spacer"]).all()),
    "pbs_length_range": [int(selected["pbs_length"].min()), int(selected["pbs_length"].max())],
    "rtt_length_range": [int(selected["rtt_length"].min()), int(selected["rtt_length"].max())],
    "minimum_adjacent_fold": float(min(min(x["adjacent_folds"]) for x in locus_summaries)),
    "high_low_fold_range": [
        float(min(x["high_low_fold"] for x in locus_summaries)),
        float(max(x["high_low_fold"] for x in locus_summaries)),
    ],
}
if not all(value is True for key, value in checks.items() if isinstance(value, bool)):
    raise ValueError(f"Selection checks failed: {checks}")


alternative_loci = [
    {
        "locus": "VEGFA",
        "best_same_spacer_ranks": [6, 39, 57, 438],
        "scores": [0.4762584567, 0.1630305648, 0.1299106479, 0.0579144321],
        "decision": "未入选",
        "reason": "同一无U6加G的文献 spacer 缺少真正的中高档；中间两档仅约 1.25 倍，且高→中高约 2.9 倍，梯度不如 HEK3 均衡。其他高分 VEGFA spacer 需要 U6 5′加G。",
    },
    {
        "locus": "HEK4",
        "best_same_spacer_ranks": [4, 22, 408, 732],
        "scores": [0.2617019713, 0.1726719886, 0.0795339346, 0.0504181795],
        "decision": "未入选",
        "reason": "最高预测值偏低、spacer GC=75%、同家族最大跨度约5.2倍；同时存在启动子邻近与既往脱靶关注点。",
    },
    {
        "locus": "RUNX1",
        "best_same_spacer_ranks": [],
        "scores": [],
        "decision": "排除",
        "reason": "459/459 候选的 spacer 含 TTTT，存在 U6 Pol III 提前终止风险，硬筛选通过数为0。",
    },
]


payload = {
    "selection_objective": "验证 TFM 在同一位点内对 pegRNA 相对效率的排序能力；每个位点固定一个 spacer，仅改变 PBS/RTT 设计。",
    "gradient_target": "约 1.00 / 0.70 / 0.30 / 0.12（相对各位点高档）",
    "selected_loci": list(SELECTION),
    "locus_summaries": locus_summaries,
    "selected_records": selected_records,
    "alternative_loci": alternative_loci,
    "checks": checks,
    "data_quality_notes": [
        "ranked_candidates_all.csv 与 ranked_candidates_all (2).csv 是模型预测候选，不是湿实验效率结果。",
        "两个文件的 sequence_name 与 task_row 均为常量/错误占位；以 source_task_row、靶区上下文、design_id 追踪候选。",
        "ranked_candidates_all (1).csv 与第一轮文件重复，未重复计入。",
        "predicted_efficiency 仅用于相对排序；不得直接解释为湿实验编辑百分比。",
    ],
}
OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8")

print(pd.DataFrame(locus_summaries)[[
    "locus", "original_ranks", "predicted_scores", "relative_scores", "adjacent_folds",
    "high_low_fold", "score_span", "pbs_length_range", "rtt_length_range", "pam_disrupted",
]].to_string(index=False))
print(json.dumps(checks, indent=2, ensure_ascii=False))
