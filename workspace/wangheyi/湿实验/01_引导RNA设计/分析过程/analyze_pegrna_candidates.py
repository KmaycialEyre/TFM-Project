import json
import math
import re
from pathlib import Path

import pandas as pd


INPUT = Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv")
OUTPUT = Path("workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/pegrna_candidate_audit.json")

LOCUS_BY_ROW = {1: "FANCF", 2: "RUNX1", 3: "DNMT1", 4: "VEGFA"}
PUBLISHED_SPACER = {
    "FANCF": "GGAATCCCTTCTGCAGCACC",
    "DNMT1": "GATTCCTGGTGCCAGAAACA",
    "VEGFA": "GATGTCTGCAGGCCAGATGA",
}


def gc_fraction(seq: str) -> float:
    seq = str(seq).upper()
    return (seq.count("G") + seq.count("C")) / len(seq) if seq else math.nan


def max_homopolymer(seq: str) -> int:
    runs = re.findall(r"(A+|C+|G+|T+)", str(seq).upper())
    return max(map(len, runs), default=0)


def quantiles(values):
    s = pd.Series(values, dtype=float)
    return {str(q): float(s.quantile(q)) for q in [0, 0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95, 1]}


def json_safe(value):
    if isinstance(value, dict):
        return {k: json_safe(v) for k, v in value.items()}
    if isinstance(value, list):
        return [json_safe(v) for v in value]
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


df = pd.read_csv(INPUT)
source_shape = df.shape
df["locus"] = df["source_task_row"].map(LOCUS_BY_ROW)
df["spacer_gc"] = df["spacer"].map(gc_fraction)
df["extension_gc"] = df["extension"].map(gc_fraction)
df["max_homopolymer_insert"] = (df["spacer_u6"].fillna("") + df["extension"].fillna("")).map(max_homopolymer)
df["poly_t4_spacer"] = df["spacer_u6"].str.upper().str.contains("TTTT", na=False)
df["poly_t4_extension"] = df["extension"].str.upper().str.contains("TTTT", na=False)
df["internal_bsai"] = (
    df["spacer_u6"].fillna("") + df["scaffold"].fillna("") + df["extension"].fillna("")
).str.upper().str.contains("GGTCTC|GAGACC", regex=True, na=False)
df["rtt_starts_c"] = df["rtt"].str.upper().str.startswith("C", na=False)
df["required_missing"] = df[[
    "design_id", "spacer", "spacer_u6", "pbs", "rtt", "extension", "pegrna",
    "spacer_oligo_forward", "spacer_oligo_reverse",
    "extension_oligo_forward", "extension_oligo_reverse",
]].isna().any(axis=1)
df["published_spacer"] = [
    row.spacer == PUBLISHED_SPACER.get(row.locus) for row in df.itertuples()
]

# Hard screen: generator validity + constructability/transcription risks.
df["hard_pass"] = (
    (~df["outside_validated_range"].astype(bool))
    & (df["rt_overhang_matches"] == 1)
    & (~df["required_missing"])
    & (~df["poly_t4_spacer"])
    & (~df["poly_t4_extension"])
    & (~df["internal_bsai"])
    & (~df["rtt_starts_c"])
    & df["pbs_length"].between(8, 17)
    & df["rtt_length"].between(10, 34)
    & df["spacer_gc"].between(0.35, 0.75)
    & (df["max_homopolymer_insert"] <= 5)
)

audit = {
    "input": str(INPUT),
    "shape": list(source_shape),
    "columns": list(df.columns),
    "sequence_name_unique": int(df["sequence_name"].nunique(dropna=False)),
    "sequence_name_values": df["sequence_name"].drop_duplicates().astype(str).tolist(),
    "task_row_unique": int(df["task_row"].nunique(dropna=False)),
    "task_row_values": df["task_row"].drop_duplicates().astype(str).tolist(),
    "design_id_duplicates": int(df["design_id"].duplicated().sum()),
    "missing_by_col": {k: int(v) for k, v in df.isna().sum().items() if v},
    "group_summary": [],
    "candidate_snapshots": {},
}

for locus, group in df.groupby("locus", sort=False):
    clean = group[group["hard_pass"]].copy().sort_values("predicted_efficiency", ascending=False)
    audit["group_summary"].append({
        "locus": locus,
        "source_task_row": int(group["source_task_row"].iloc[0]),
        "n_total": int(len(group)),
        "n_spacers": int(group["spacer"].nunique()),
        "n_hard_pass": int(len(clean)),
        "n_hard_fail": int((~group["hard_pass"]).sum()),
        "fail_counts": {
            "outside_validated_range": int(group["outside_validated_range"].astype(bool).sum()),
            "rt_overhang_mismatch": int((group["rt_overhang_matches"] != 1).sum()),
            "required_missing": int(group["required_missing"].sum()),
            "poly_t4_spacer": int(group["poly_t4_spacer"].sum()),
            "poly_t4_extension": int(group["poly_t4_extension"].sum()),
            "internal_bsai": int(group["internal_bsai"].sum()),
            "rtt_starts_c": int(group["rtt_starts_c"].sum()),
            "pbs_outside_8_17": int((~group["pbs_length"].between(8, 17)).sum()),
            "rtt_outside_10_34": int((~group["rtt_length"].between(10, 34)).sum()),
            "spacer_gc_outside_35_75": int((~group["spacer_gc"].between(0.35, 0.75)).sum()),
            "homopolymer_gt5": int((group["max_homopolymer_insert"] > 5).sum()),
        },
        "score_quantiles_all": quantiles(group["predicted_efficiency"]),
        "score_quantiles_hard_pass": quantiles(clean["predicted_efficiency"]),
        "published_spacer_total": int(group["published_spacer"].sum()),
        "published_spacer_hard_pass": int(clean["published_spacer"].sum()),
    })

    keep_cols = [
        "locus", "source_task_row", "design_id", "rank", "predicted_efficiency",
        "nearest_hela_squared_distance", "nearest_hek293t_squared_distance",
        "spacer", "spacer_u6", "spacer_gc", "pbs", "pbs_length", "rtt", "rtt_length",
        "rt_overhang_length", "extension", "pam_before", "pam_after", "pam_disrupted",
        "published_spacer", "max_homopolymer_insert",
    ]
    audit["candidate_snapshots"][locus] = {
        "top_20_clean": clean[keep_cols].head(20).to_dict("records"),
        "closest_to_score_targets": {},
        "best_by_spacer": clean.sort_values("predicted_efficiency", ascending=False).groupby("spacer", sort=False).head(1)[keep_cols].to_dict("records"),
        "published_clean_top10": clean[clean["published_spacer"]][keep_cols].head(10).to_dict("records"),
    }
    for target in [0.65, 0.5, 0.35, 0.25, 0.15, 0.08, 0.05, 0.03]:
        near = clean.assign(delta=(clean["predicted_efficiency"] - target).abs()).sort_values(
            ["delta", "nearest_hela_squared_distance", "rank"], ascending=[True, True, True]
        ).head(8)
        audit["candidate_snapshots"][locus]["closest_to_score_targets"][str(target)] = near[keep_cols].to_dict("records")

OUTPUT.parent.mkdir(parents=True, exist_ok=True)
OUTPUT.write_text(json.dumps(json_safe(audit), indent=2, ensure_ascii=False, allow_nan=False), encoding="utf-8")
print(json.dumps(audit["group_summary"], indent=2, ensure_ascii=False))
