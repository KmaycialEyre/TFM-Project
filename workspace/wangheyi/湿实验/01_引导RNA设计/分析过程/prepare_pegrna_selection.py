import json
import re
from pathlib import Path

import pandas as pd


INPUT = Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv")
OUTPUT_JSON = Path("workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/selected_pegrna_12.json")

LOCUS_BY_ROW = {1: "FANCF", 2: "RUNX1", 3: "DNMT1", 4: "VEGFA"}
GENOMIC_EDIT = {"FANCF": "A>C", "DNMT1": "A>G", "VEGFA": "T>G"}
PUBLISHED_SPACER = {
    "FANCF": "GGAATCCCTTCTGCAGCACC",
    "DNMT1": "GATTCCTGGTGCCAGAAACA",
    "VEGFA": "GATGTCTGCAGGCCAGATGA",
}

# Final panel: four score tiers per locus.  These rank values are unique within
# source_task_row, not within sequence_name (which is malformed in the source).
SELECTION = {
    "FANCF": [("梯度1", 7), ("梯度2", 8), ("梯度3", 22), ("梯度4", 60)],
    "DNMT1": [("梯度1", 2), ("梯度2", 3), ("梯度3", 5), ("梯度4", 7)],
    "VEGFA": [("梯度1", 1), ("梯度2", 2), ("梯度3", 4), ("梯度4", 6)],
}


def revcomp(seq: str) -> str:
    return str(seq).upper().translate(str.maketrans("ACGT", "TGCA"))[::-1]


def gc(seq: str) -> float:
    seq = str(seq).upper()
    return (seq.count("G") + seq.count("C")) / len(seq)


def max_run(seq: str) -> int:
    return max((len(x) for x in re.findall(r"A+|C+|G+|T+", str(seq).upper())), default=0)


df = pd.read_csv(INPUT)
df["locus"] = df["source_task_row"].map(LOCUS_BY_ROW)

rows = []
for locus, tier_ranks in SELECTION.items():
    for tier, rank in tier_ranks:
        hit = df[(df["locus"] == locus) & (df["rank"] == rank)]
        assert len(hit) == 1, (locus, tier, rank, len(hit))
        row = hit.iloc[0].copy()
        row["tier"] = tier
        rows.append(row)

selected = pd.DataFrame(rows).reset_index(drop=True)
selected.insert(0, "panel_id", [f"{locus}-{i}" for locus in ["FANCF", "DNMT1", "VEGFA"] for i in range(1, 5)])
selected["genomic_edit"] = selected["locus"].map(GENOMIC_EDIT)
selected["spacer_gc"] = selected["spacer"].map(gc)
selected["extension_gc"] = selected["extension"].map(gc)
selected["published_anchor_spacer"] = [
    row.spacer == PUBLISHED_SPACER[row.locus] for row in selected.itertuples()
]
selected["u6_5p_g_adjusted"] = selected["spacer"] != selected["spacer_u6"]
selected["max_homopolymer_insert"] = (
    selected["spacer_u6"].fillna("") + selected["extension"].fillna("")
).map(max_run)
selected["sequence_qc"] = "PASS"

for i, row in selected.iterrows():
    assert row["locus"] != "RUNX1"
    assert not bool(row["outside_validated_range"])
    assert int(row["rt_overhang_matches"]) == 1
    assert len(row["spacer"]) == 20
    assert len(row["spacer_u6"]) == 20
    assert len(row["pbs"]) == int(row["pbs_length"])
    assert len(row["rtt"]) == int(row["rtt_length"])
    assert row["extension"] == row["rtt"] + row["pbs"]
    assert row["pegrna"] == row["spacer_u6"] + row["scaffold"] + row["extension"]
    assert row["spacer_oligo_forward"] == "CACC" + row["spacer_u6"] + "GTTTC"
    assert row["spacer_oligo_reverse"] == "CTCTGAAAC" + revcomp(row["spacer_u6"])
    assert row["extension_oligo_forward"] == "GTGC" + row["extension"]
    assert row["extension_oligo_reverse"] == "AAAA" + revcomp(row["extension"])
    for field in [
        "spacer", "spacer_u6", "pbs", "rtt", "extension", "scaffold", "pegrna",
        "spacer_oligo_forward", "spacer_oligo_reverse",
        "extension_oligo_forward", "extension_oligo_reverse",
        "pcr_gg_oligo1", "pcr_gg_oligo2",
    ]:
        assert re.fullmatch(r"[ACGT]+", str(row[field]).upper()), (row["panel_id"], field)
    assert "TTTT" not in (row["spacer_u6"] + row["extension"])
    assert not re.search(r"GGTCTC|GAGACC", row["spacer_u6"] + row["scaffold"] + row["extension"])
    assert not row["extension"].startswith("C")
    assert 8 <= int(row["pbs_length"]) <= 15
    assert 10 <= int(row["rtt_length"]) <= 34
    assert 0.35 <= row["spacer_gc"] <= 0.75
    assert row["max_homopolymer_insert"] <= 5
    original = str(row["original_sequence_oriented"])
    edited = str(row["edited_sequence_oriented"])
    assert len(original) == len(edited)
    assert sum(a != b for a, b in zip(original, edited)) == 1

# User-facing rationale and caveats.
reason = {
    "FANCF-1": "采用合格候选的中高分簇作为上界，避开0.710和0.505两个离群高分；文献锚定 spacer 且 PAM 被破坏。",
    "FANCF-2": "与梯度1共享 spacer/PBS，仅改变 RTT 长度；用于比较相近设计的效率差异。",
    "FANCF-3": "将 PBS 缩短至11 nt并使用14-nt RTT；维持PAM破坏和相同 spacer。",
    "FANCF-4": "同一 spacer 的11-nt PBS/16-nt RTT组合；全组最高/最低分数比约2.06。",
    "DNMT1-1": "原始第2名；通过全部硬筛，分数0.631；纳入以形成平滑高分梯度。",
    "DNMT1-2": "不含GGGG、无需U6首位替换；13-nt PBS/12-nt RTT，作为序列性质更稳健的高分候选。",
    "DNMT1-3": "与梯度2共享 spacer/PBS，仅将 RTT 从12 nt缩短为11 nt，构成受控比较。",
    "DNMT1-4": "文献锚定 spacer；13-nt PBS/11-nt RTT；全组最高/最低分数比约1.90。",
    "VEGFA-1": "全组最高合格分；13-nt PBS/24-nt RTT，作为梯度上界。",
    "VEGFA-2": "第二个 spacer 家族；13-nt PBS/11-nt RTT，分数与梯度1接近。",
    "VEGFA-3": "第三个 spacer 家族；13-nt PBS/12-nt RTT，保持平滑下降。",
    "VEGFA-4": "文献锚定且原始 spacer 以G开头；全组四个不同 spacer，最高/最低分数比约1.37。",
}
selected["selection_reason"] = selected["panel_id"].map(reason)
def caveat_text(row):
    parts = []
    if row.u6_5p_g_adjusted:
        parts.append("U6 spacer 首位已由生成器改为 G（20-nt guide 的第1位替换），属于 PAM 远端错配，需按生成器 oligo 原样克隆")
    if "GGGG" in row.spacer:
        parts.append("spacer 含 GGGG，属于软性序列风险；保留用于检验模型第2名")
    if not row.pam_disrupted:
        parts.append("PAM 未被目标编辑破坏")
    if row.rtt_length > 30:
        parts.append("RTT 较长，实验结果可能同时反映扩展区稳定性")
    if row.locus == "FANCF":
        parts.append("四条共享同一 spacer，主要比较 PBS/RTT 组合效应")
    return "；".join(parts) + ("。" if parts else "")


selected["caveat"] = [caveat_text(row) for row in selected.itertuples()]

assert len(selected) == 12
assert selected["design_id"].nunique() == 12
assert selected.groupby("locus").size().to_dict() == {"DNMT1": 4, "FANCF": 4, "VEGFA": 4}
assert selected["predicted_efficiency"].gt(0).all()
for locus, group in selected.groupby("locus"):
    scores = group["predicted_efficiency"].tolist()
    assert scores == sorted(scores, reverse=True), (locus, scores)

output_cols = [
    "panel_id", "locus", "genomic_edit", "tier", "source_task_row", "design_id", "rank",
    "predicted_efficiency", "nearest_hela_squared_distance", "nearest_hek293t_squared_distance",
    "target_strand", "edit_position", "nick_to_edit_distance", "pam_relative_to_edit",
    "pam_before", "pam_after", "pam_disrupted", "spacer", "spacer_u6", "spacer_gc",
    "pbs", "pbs_length", "rtt", "rtt_length", "rt_overhang_length", "extension", "extension_gc",
    "scaffold", "pegrna", "spacer_oligo_forward", "spacer_oligo_reverse",
    "extension_oligo_forward", "extension_oligo_reverse", "pcr_gg_oligo1", "pcr_gg_oligo2",
    "published_anchor_spacer", "u6_5p_g_adjusted", "max_homopolymer_insert", "sequence_qc",
    "selection_reason", "caveat",
]
payload = {
    "input": str(INPUT),
    "selection": selected[output_cols].where(pd.notna(selected[output_cols]), None).to_dict("records"),
}
OUTPUT_JSON.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")

print(selected[[
    "panel_id", "locus", "tier", "rank", "predicted_efficiency", "spacer", "pbs_length",
    "rtt_length", "pam_disrupted", "published_anchor_spacer", "u6_5p_g_adjusted",
    "nearest_hela_squared_distance", "sequence_qc",
]].to_string(index=False))
