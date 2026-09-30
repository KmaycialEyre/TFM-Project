import json
import math
import re
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project")
OLD_INPUT = Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv")
NEW_INPUT = Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_第2次下载.csv")
DUPLICATE_INPUT = Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_第1次下载.csv")
AUDIT_INPUT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/combined_pegrna_candidate_audit.json"
OUTPUT_JSON = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_pegrna_best16.json"

OLD_LOCUS_BY_ROW = {1: "FANCF", 2: "RUNX1", 3: "DNMT1", 4: "VEGFA"}
NEW_LOCUS_BY_ROW = {1: "HEK3", 2: "EMX1", 3: "HEK4"}
GENOMIC_EDIT = {"FANCF": "A>C", "DNMT1": "A>G", "VEGFA": "T>G", "HEK3": "T>A"}
LOCUS_TYPE = {
    "FANCF": "功能基因 / 文献benchmark",
    "DNMT1": "功能基因 / 文献benchmark",
    "VEGFA": "功能基因 / 文献benchmark",
    "HEK3": "非编码benchmark位点",
}
PUBLISHED_SPACER = {
    "FANCF": "GGAATCCCTTCTGCAGCACC",
    "DNMT1": "GATTCCTGGTGCCAGAAACA",
    "VEGFA": "GATGTCTGCAGGCCAGATGA",
    "HEK3": "GGCCCAGACTGAGCACGTGA",
}

# Preserve the previously agreed smooth-gradient 12 and add the four best
# constructable HEK3 designs from the second round.
SELECTION = {
    "FANCF": [7, 8, 22, 60],
    "DNMT1": [2, 3, 5, 7],
    "VEGFA": [1, 2, 4, 6],
    "HEK3": [2, 3, 5, 9],
}


def revcomp(seq: str) -> str:
    return str(seq).upper().translate(str.maketrans("ACGT", "TGCA"))[::-1]


def gc_fraction(seq: str) -> float:
    seq = str(seq).upper()
    return (seq.count("G") + seq.count("C")) / len(seq) if seq else math.nan


def max_run(seq: str) -> int:
    return max((len(x) for x in re.findall(r"A+|C+|G+|T+", str(seq).upper())), default=0)


def diff_count(a: str, b: str) -> int:
    a = str(a).upper()
    b = str(b).upper()
    return sum(x != y for x, y in zip(a, b)) if len(a) == len(b) else -1


old = pd.read_csv(OLD_INPUT)
old["locus"] = old["source_task_row"].map(OLD_LOCUS_BY_ROW)
old["round"] = "第一轮"
old["source_file"] = OLD_INPUT.name

new = pd.read_csv(NEW_INPUT)
new["locus"] = new["source_task_row"].map(NEW_LOCUS_BY_ROW)
new["round"] = "第二轮"
new["source_file"] = NEW_INPUT.name

df = pd.concat([old, new], ignore_index=True, sort=False)

rows = []
for locus, ranks in SELECTION.items():
    for tier_no, rank in enumerate(ranks, start=1):
        hit = df[(df["locus"] == locus) & (df["rank"] == rank)]
        assert len(hit) == 1, (locus, rank, len(hit))
        row = hit.iloc[0].copy()
        row["tier"] = f"梯度{tier_no}"
        row["tier_no"] = tier_no
        rows.append(row)

selected = pd.DataFrame(rows).reset_index(drop=True)
selected.insert(0, "panel_id", [f"{locus}-{i}" for locus in SELECTION for i in range(1, 5)])
selected["genomic_edit"] = selected["locus"].map(GENOMIC_EDIT)
selected["locus_type"] = selected["locus"].map(LOCUS_TYPE)
selected["spacer_gc"] = selected["spacer"].map(gc_fraction)
selected["pbs_gc"] = selected["pbs"].map(gc_fraction)
selected["extension_gc"] = selected["extension"].map(gc_fraction)
selected["published_anchor_spacer"] = [
    row.spacer == PUBLISHED_SPACER[row.locus] for row in selected.itertuples()
]
selected["u6_5p_g_adjusted"] = selected["spacer"] != selected["spacer_u6"]
selected["poly_g4_spacer"] = selected["spacer"].str.contains("GGGG", regex=False)
selected["max_homopolymer_insert"] = (
    selected["spacer_u6"].fillna("") + selected["extension"].fillna("")
).map(max_run)
selected["sequence_qc"] = "PASS"

for row in selected.itertuples():
    assert not bool(row.outside_validated_range)
    assert int(row.rt_overhang_matches) == 1
    assert len(row.spacer) == 20
    assert len(row.spacer_u6) in (20, 21)
    assert len(row.pbs) == int(row.pbs_length)
    assert len(row.rtt) == int(row.rtt_length)
    assert row.extension == row.rtt + row.pbs
    assert row.pegrna == row.spacer_u6 + row.scaffold + row.extension
    assert row.spacer_oligo_forward == "CACC" + row.spacer_u6 + "GTTTC"
    assert row.spacer_oligo_reverse == "CTCTGAAAC" + revcomp(row.spacer_u6)
    assert row.extension_oligo_forward == "GTGC" + row.extension
    assert row.extension_oligo_reverse == "AAAA" + revcomp(row.extension)
    for field in [
        "spacer", "spacer_u6", "pbs", "rtt", "extension", "scaffold", "pegrna",
        "spacer_oligo_forward", "spacer_oligo_reverse", "extension_oligo_forward",
        "extension_oligo_reverse", "pcr_gg_oligo1", "pcr_gg_oligo2",
    ]:
        assert re.fullmatch(r"[ACGT]+", str(getattr(row, field)).upper()), (row.panel_id, field)
    assert "TTTT" not in (row.spacer_u6 + row.extension)
    assert not re.search(r"GGTCTC|GAGACC", row.spacer_u6 + row.scaffold + row.extension)
    assert not row.extension.startswith("C")
    assert 8 <= int(row.pbs_length) <= 15
    assert 10 <= int(row.rtt_length) <= 34
    assert 0.35 <= row.spacer_gc <= 0.75
    assert row.max_homopolymer_insert <= 5
    assert diff_count(row.original_sequence_oriented, row.edited_sequence_oriented) == 1
    assert diff_count(row.wide_initial_target, row.wide_mutated_target) == 1


REASONS = {
    "FANCF-1": "避开原始rank 1/2两个离群高分后，作为平滑梯度上界；文献spacer且编辑破坏PAM。",
    "FANCF-2": "与FANCF-1共享spacer和PBS，仅缩短RTT，便于观察扩展区设计效应。",
    "FANCF-3": "同一文献spacer，PBS缩短为11 nt；分数位于组内中低档且仍破坏PAM。",
    "FANCF-4": "同一文献spacer的低档设计；与上界约2.06倍，保留差异但避免极端跨度。",
    "DNMT1-1": "原始第2名；完整通过硬筛，比分数最高者更适合作为平滑梯度上界。",
    "DNMT1-2": "无GGGG且无需U6首位调整；13-nt PBS/12-nt RTT，序列性质稳健。",
    "DNMT1-3": "与DNMT1-2共享spacer/PBS，仅将RTT缩短1 nt，形成受控比较。",
    "DNMT1-4": "文献锚定spacer；组内低档，最高/最低约1.90倍。",
    "VEGFA-1": "最高合格分；作为组内上界，并引入第一个独立spacer家族。",
    "VEGFA-2": "第二个spacer家族；分数与上界接近，可检验spacer本身的影响。",
    "VEGFA-3": "第三个spacer家族；HeLa模型距离较低，维持平滑下降。",
    "VEGFA-4": "文献锚定的第四个spacer家族；组内最高/最低仅约1.37倍。",
    "HEK3-1": "第二轮最高硬筛合格项；原始rank 1因RTT端为C而剔除，本条成为实验上界。",
    "HEK3-2": "与HEK3-1共享文献spacer/PBS，仅改变RTT长度；分数下降平滑。",
    "HEK3-3": "同一文献spacer、13-nt PBS/14-nt RTT；位于中低档。",
    "HEK3-4": "第二轮前四条硬筛合格项的最低档；最高/最低约1.30倍。",
}
selected["selection_reason"] = selected["panel_id"].map(REASONS)


def caveat(row) -> str:
    flags = []
    if row.u6_5p_g_adjusted:
        flags.append("生成器已将spacer首位调整为G；克隆时使用spacer_u6/oligo列")
    if row.poly_g4_spacer:
        flags.append("spacer含GGGG，为软性序列风险")
    if not row.pam_disrupted:
        flags.append("目标编辑不破坏PAM")
    if row.locus == "FANCF":
        flags.append("四条共享同一spacer，主要比较PBS/RTT")
    if row.locus == "HEK3":
        flags.append("HEK3为非编码benchmark位点，不代表功能基因表型")
    return "；".join(flags) + ("。" if flags else "")


selected["caveat"] = [caveat(row) for row in selected.itertuples()]

assert len(selected) == 16
assert selected["design_id"].nunique() == 16
assert selected["pegrna"].nunique() == 16
assert selected.groupby("locus").size().to_dict() == {k: 4 for k in SELECTION}
for locus, group in selected.groupby("locus", sort=False):
    assert group["predicted_efficiency"].tolist() == sorted(
        group["predicted_efficiency"].tolist(), reverse=True
    ), locus

old_dup = pd.read_csv(DUPLICATE_INPUT)
duplicate_check = {
    "same_shape": list(old.shape[:2]) == list(old_dup.shape[:2]),
    "same_columns": list(old.columns[:54]) == list(old_dup.columns),
    "same_design_rank_source": old[["design_id", "rank", "source_task_row"]].equals(
        old_dup[["design_id", "rank", "source_task_row"]
    ]),
    "max_predicted_efficiency_abs_diff": float(
        (old["predicted_efficiency"] - old_dup["predicted_efficiency"]).abs().max()
    ),
    "decision": "作为第一轮重复导出，不重复计入候选池。",
}

audit = json.loads(AUDIT_INPUT.read_text(encoding="utf-8"))
summary_by_locus = {item["locus"]: item for item in audit["summaries"]}

locus_decisions = [
    {
        "locus": "FANCF",
        "decision": "入选",
        "reason": "沿用已确认的平滑梯度；文献spacer、PAM破坏，适合受控比较。",
    },
    {
        "locus": "DNMT1",
        "decision": "入选",
        "reason": "候选空间足，保留原始第2名并形成平滑高分梯度；第2名的GGGG属于软风险。",
    },
    {
        "locus": "VEGFA",
        "decision": "入选",
        "reason": "四条覆盖四个spacer家族，分数高且梯度最紧，能测试spacer效应。",
    },
    {
        "locus": "HEK3",
        "decision": "入选（第二轮补位）",
        "reason": "非编码、HeLa/PE2文献benchmark；前四条硬筛合格项为0.428–0.328，梯度平滑。",
    },
    {
        "locus": "EMX1",
        "decision": "一级备选",
        "reason": "预测分最高且384条硬筛合格，但目标编辑位于编码基因，可能引入功能/选择偏倚。",
    },
    {
        "locus": "HEK4",
        "decision": "二级备选",
        "reason": "有HeLa/PE2证据，但大量spacer GC>75%，模型距离偏大，且邻近DNMT3B启动子并有已知近似脱靶。",
    },
    {
        "locus": "RUNX1",
        "decision": "剔除",
        "reason": "459/459候选spacer均含TTTT，U6提前终止风险无法通过硬筛。",
    },
]

sources = [
    {
        "id": "S1",
        "source": "第一轮候选",
        "url_or_path": str(OLD_INPUT),
        "supports": "FANCF、RUNX1、DNMT1、VEGFA候选及HeLa预测分数。",
    },
    {
        "id": "S2",
        "source": "第二轮候选",
        "url_or_path": str(NEW_INPUT),
        "supports": "HEK3、EMX1、HEK4候选及HeLa预测分数。",
    },
    {
        "id": "S3",
        "source": "Anzalone et al., Nature 2019",
        "url_or_path": "https://www.nature.com/articles/s41586-019-1711-4",
        "supports": "PE2/pegRNA原理、PBS/RTT优化及避免RT模板末端C。",
    },
    {
        "id": "S4",
        "source": "Chen et al., Cell 2021",
        "url_or_path": "https://pmc.ncbi.nlm.nih.gov/articles/8584034/",
        "supports": "HEK3、EMX1等位点在HeLa中的PE2相关实验与文献序列。",
    },
    {
        "id": "S5",
        "source": "Mathis et al., Nature Biotechnology 2025",
        "url_or_path": "https://www.nature.com/articles/s41587-024-02268-2",
        "supports": "预测分数用于候选相对排序；染色质环境会影响跨位点/细胞系表现。",
    },
    {
        "id": "S6",
        "source": "Kwon et al., Nature Communications 2023",
        "url_or_path": "https://www.nature.com/articles/s41467-022-35743-y",
        "supports": "HEK4在HeLa中的PE2实验及已验证脱靶风险。",
    },
    {
        "id": "S7",
        "source": "Nelson et al., Nature Protocols 2022",
        "url_or_path": "https://pmc.ncbi.nlm.nih.gov/articles/PMC9799714/",
        "supports": "pegRNA设计、U6 poly(T)风险、PBS/RTT实验筛选与克隆实践。",
    },
    {
        "id": "S8",
        "source": "Wong et al., Genome Biology 2015",
        "url_or_path": "https://pmc.ncbi.nlm.nih.gov/articles/PMC4629399/",
        "supports": "spacer内GGGG与较低guide活性相关，因此作为软风险标记。",
    },
    {
        "id": "S9",
        "source": "Schene et al., Nature Communications 2020",
        "url_or_path": "https://www.nature.com/articles/s41467-020-19136-7",
        "supports": "pU6-pegRNA-GG/BsaI Golden Gate克隆实例。",
    },
]

output_cols = [
    "panel_id", "locus", "locus_type", "genomic_edit", "tier", "tier_no", "round",
    "source_file", "source_task_row", "baseline", "editor_system", "request_id", "design_id", "rank",
    "predicted_efficiency", "nearest_hela_squared_distance", "nearest_hek293t_squared_distance",
    "target_strand", "mutation_type", "edit_type", "edit_position", "nick_to_edit_distance",
    "pam_relative_to_edit", "original_allele", "edited_allele", "pam_before", "pam_after",
    "pam_disrupted", "outside_validated_range", "rt_overhang_matches", "candidate_count",
    "spacer", "spacer_u6",
    "spacer_gc", "pbs", "pbs_length", "pbs_gc", "rtt", "rtt_original", "rtt_length",
    "rtt_overhang", "rt_overhang_length", "extension", "extension_gc", "scaffold", "pegrna",
    "spacer_oligo_forward", "spacer_oligo_reverse", "extension_oligo_forward",
    "extension_oligo_reverse", "pcr_gg_oligo1", "pcr_gg_oligo2", "wide_initial_target",
    "wide_mutated_target", "canonical_target_74", "published_anchor_spacer",
    "u6_5p_g_adjusted", "poly_g4_spacer", "max_homopolymer_insert", "sequence_qc",
    "selection_reason", "caveat",
]

payload = {
    "generated_date": "2026-08-22",
    "decision_scope": "维持4个位点×4条pegRNA的原实验结构；不是把全部候选按分数直接取全局Top16。",
    "inputs": [str(OLD_INPUT), str(NEW_INPUT), str(DUPLICATE_INPUT)],
    "duplicate_check": duplicate_check,
    "selection": selected[output_cols].where(pd.notna(selected[output_cols]), None).to_dict("records"),
    "locus_decisions": locus_decisions,
    "candidate_pool_summary": [summary_by_locus[item["locus"]] for item in locus_decisions],
    "sources": sources,
}
OUTPUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

print(
    selected[[
        "panel_id", "locus", "tier", "rank", "predicted_efficiency", "spacer",
        "pbs_length", "rtt_length", "pam_disrupted", "published_anchor_spacer",
        "u6_5p_g_adjusted", "poly_g4_spacer", "nearest_hela_squared_distance", "sequence_qc",
    ]].to_string(index=False)
)
print("\nScore ranges:")
print(
    selected.groupby("locus", sort=False)["predicted_efficiency"]
    .agg(["max", "min"])
    .assign(ratio=lambda x: x["max"] / x["min"])
    .to_string()
)
