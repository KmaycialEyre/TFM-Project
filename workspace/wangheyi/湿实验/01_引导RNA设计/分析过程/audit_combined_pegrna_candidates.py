import json
import math
import re
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project")
INPUTS = [
    {
        "path": Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_原始下载.csv"),
        "round": "第一轮",
        "locus_by_row": {1: "FANCF", 2: "RUNX1", 3: "DNMT1", 4: "VEGFA"},
    },
    {
        "path": Path("/Users/kmaycial/Downloads/agent/TFM Project/workspace/wangheyi/湿实验/01_引导RNA设计/来源文件/ranked_candidates_all_第2次下载.csv"),
        "round": "第二轮",
        "locus_by_row": {1: "HEK3", 2: "EMX1", 3: "HEK4"},
    },
]
OUTPUT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/combined_pegrna_candidate_audit.json"

PUBLISHED_SPACER = {
    "FANCF": "GGAATCCCTTCTGCAGCACC",
    "DNMT1": "GATTCCTGGTGCCAGAAACA",
    "VEGFA": "GATGTCTGCAGGCCAGATGA",
    "HEK3": "GGCCCAGACTGAGCACGTGA",
    "EMX1": "GAGTCCGAGCAGAAGAAGAA",
    "HEK4": "GGCACTGCGGCTGGAGGTGG",
}


def gc_fraction(seq: str) -> float:
    seq = str(seq).upper()
    return (seq.count("G") + seq.count("C")) / len(seq) if seq else math.nan


def max_homopolymer(seq: str) -> int:
    runs = re.findall(r"A+|C+|G+|T+", str(seq).upper())
    return max(map(len, runs), default=0)


def revcomp(seq: str) -> str:
    return str(seq).upper().translate(str.maketrans("ACGT", "TGCA"))[::-1]


def seq_diff_count(a: str, b: str) -> int:
    a = str(a).upper()
    b = str(b).upper()
    return sum(x != y for x, y in zip(a, b)) if len(a) == len(b) else -1


def quantiles(values):
    s = pd.Series(values, dtype=float).dropna()
    if s.empty:
        return {}
    return {str(q): float(s.quantile(q)) for q in [0, 0.05, 0.25, 0.5, 0.75, 0.95, 1]}


frames = []
for source in INPUTS:
    frame = pd.read_csv(source["path"])
    frame["source_file"] = source["path"].name
    frame["round"] = source["round"]
    frame["locus"] = frame["source_task_row"].map(source["locus_by_row"])
    frames.append(frame)

df = pd.concat(frames, ignore_index=True, sort=False)
df["candidate_key"] = df["round"] + "|" + df["locus"] + "|" + df["design_id"].astype(str)
df["spacer_gc"] = df["spacer"].map(gc_fraction)
df["pbs_gc"] = df["pbs"].map(gc_fraction)
df["extension_gc"] = df["extension"].map(gc_fraction)
df["max_homopolymer_insert"] = (
    df["spacer_u6"].fillna("") + df["extension"].fillna("")
).map(max_homopolymer)
df["poly_t4_spacer"] = df["spacer_u6"].str.upper().str.contains("TTTT", na=False)
df["poly_t4_extension"] = df["extension"].str.upper().str.contains("TTTT", na=False)
df["internal_bsai"] = (
    df["spacer_u6"].fillna("") + df["scaffold"].fillna("") + df["extension"].fillna("")
).str.upper().str.contains("GGTCTC|GAGACC", regex=True, na=False)
df["extension_starts_c"] = df["extension"].str.upper().str.startswith("C", na=False)
df["poly_g4_spacer"] = df["spacer"].str.upper().str.contains("GGGG", na=False)
df["u6_5p_g_adjusted"] = df["spacer"].astype(str) != df["spacer_u6"].astype(str)
df["published_spacer"] = [
    row.spacer == PUBLISHED_SPACER.get(row.locus) for row in df.itertuples()
]

required_cols = [
    "design_id", "spacer", "spacer_u6", "pbs", "rtt", "extension", "scaffold", "pegrna",
    "spacer_oligo_forward", "spacer_oligo_reverse", "extension_oligo_forward",
    "extension_oligo_reverse", "original_sequence_oriented", "edited_sequence_oriented",
]
df["required_missing"] = df[required_cols].isna().any(axis=1)

dna_fields = [
    "spacer", "spacer_u6", "pbs", "rtt", "extension", "scaffold", "pegrna",
    "spacer_oligo_forward", "spacer_oligo_reverse", "extension_oligo_forward",
    "extension_oligo_reverse", "pcr_gg_oligo1", "pcr_gg_oligo2",
]
df["dna_only"] = df[dna_fields].fillna("").apply(
    lambda row: all(bool(re.fullmatch(r"[ACGT]+", str(value).upper())) for value in row), axis=1
)
df["component_consistent"] = (
    (df["extension"] == df["rtt"] + df["pbs"])
    & (df["pegrna"] == df["spacer_u6"] + df["scaffold"] + df["extension"])
    & (df["spacer"].str.len() == 20)
    & (df["spacer_u6"].str.len().between(20, 21))
    & (df["pbs"].str.len() == df["pbs_length"])
    & (df["rtt"].str.len() == df["rtt_length"])
)
df["oligos_consistent"] = [
    (
        row.spacer_oligo_forward == "CACC" + row.spacer_u6 + "GTTTC"
        and row.spacer_oligo_reverse == "CTCTGAAAC" + revcomp(row.spacer_u6)
        and row.extension_oligo_forward == "GTGC" + row.extension
        and row.extension_oligo_reverse == "AAAA" + revcomp(row.extension)
    )
    for row in df.itertuples()
]
df["single_base_edit_consistent"] = [
    seq_diff_count(row.original_sequence_oriented, row.edited_sequence_oriented) == 1
    and seq_diff_count(row.wide_initial_target, row.wide_mutated_target) == 1
    for row in df.itertuples()
]

# Conservative hard screen for direct cloning and first-pass PE2 testing.
df["hard_pass"] = (
    (~df["outside_validated_range"].astype(bool))
    & (df["rt_overhang_matches"] == 1)
    & (~df["required_missing"])
    & df["dna_only"]
    & df["component_consistent"]
    & df["oligos_consistent"]
    & df["single_base_edit_consistent"]
    & (~df["poly_t4_spacer"])
    & (~df["poly_t4_extension"])
    & (~df["internal_bsai"])
    & (~df["extension_starts_c"])
    & df["pbs_length"].between(8, 15)
    & df["rtt_length"].between(10, 34)
    & df["spacer_gc"].between(0.35, 0.75)
    & (df["max_homopolymer_insert"] <= 5)
    & df["predicted_efficiency"].notna()
)

summaries = []
top_by_locus = {}
keep_cols = [
    "round", "locus", "source_task_row", "rank", "design_id", "predicted_efficiency",
    "nearest_hela_squared_distance", "nearest_hek293t_squared_distance", "spacer", "spacer_u6",
    "spacer_gc", "pbs", "pbs_length", "pbs_gc", "rtt", "rtt_length", "rt_overhang_length",
    "extension", "extension_gc", "pam_before", "pam_after", "pam_disrupted",
    "published_spacer", "u6_5p_g_adjusted", "poly_g4_spacer", "max_homopolymer_insert",
]

for (round_name, locus), group in df.groupby(["round", "locus"], sort=False):
    clean = group[group["hard_pass"]].copy().sort_values(
        ["predicted_efficiency", "nearest_hela_squared_distance", "rank"],
        ascending=[False, True, True],
    )
    best_by_spacer = (
        clean.sort_values(
            ["predicted_efficiency", "nearest_hela_squared_distance", "rank"],
            ascending=[False, True, True],
        )
        .groupby("spacer", sort=False)
        .head(1)
    )
    fail_counts = {
        "outside_validated_range": int(group["outside_validated_range"].astype(bool).sum()),
        "rt_overhang_mismatch": int((group["rt_overhang_matches"] != 1).sum()),
        "required_missing": int(group["required_missing"].sum()),
        "dna_or_component_or_oligo_error": int((~(group["dna_only"] & group["component_consistent"] & group["oligos_consistent"])).sum()),
        "edit_sequence_inconsistent": int((~group["single_base_edit_consistent"]).sum()),
        "poly_t4_spacer": int(group["poly_t4_spacer"].sum()),
        "poly_t4_extension": int(group["poly_t4_extension"].sum()),
        "internal_bsai": int(group["internal_bsai"].sum()),
        "extension_starts_c": int(group["extension_starts_c"].sum()),
        "pbs_outside_8_15": int((~group["pbs_length"].between(8, 15)).sum()),
        "rtt_outside_10_34": int((~group["rtt_length"].between(10, 34)).sum()),
        "spacer_gc_outside_35_75": int((~group["spacer_gc"].between(0.35, 0.75)).sum()),
        "homopolymer_gt5": int((group["max_homopolymer_insert"] > 5).sum()),
    }
    summaries.append(
        {
            "round": round_name,
            "locus": locus,
            "source_task_row": int(group["source_task_row"].iloc[0]),
            "n_total": int(len(group)),
            "n_spacers": int(group["spacer"].nunique()),
            "n_hard_pass": int(len(clean)),
            "n_clean_spacers": int(clean["spacer"].nunique()),
            "n_pam_disrupted_clean": int(clean["pam_disrupted"].astype(bool).sum()),
            "n_published_spacer_clean": int(clean["published_spacer"].sum()),
            "score_quantiles_all": quantiles(group["predicted_efficiency"]),
            "score_quantiles_clean": quantiles(clean["predicted_efficiency"]),
            "hela_distance_quantiles_clean": quantiles(clean["nearest_hela_squared_distance"]),
            "fail_counts": fail_counts,
        }
    )
    top_by_locus[locus] = {
        "top_30_clean": clean[keep_cols].head(30).to_dict("records"),
        "best_clean_by_spacer": best_by_spacer[keep_cols].to_dict("records"),
        "published_spacer_top_20": clean[clean["published_spacer"]][keep_cols].head(20).to_dict("records"),
    }

audit = {
    "inputs": [str(source["path"]) for source in INPUTS],
    "combined_shape": list(df.shape),
    "source_rows": [
        {"round": round_name, "source_file": source_file, "rows": int(rows)}
        for (round_name, source_file), rows in df.groupby(["round", "source_file"]).size().items()
    ],
    "duplicate_design_ids_across_combined": int(df["design_id"].duplicated().sum()),
    "duplicate_full_pegrna_across_combined": int(df["pegrna"].duplicated().sum()),
    "sequence_name_values": df.groupby("source_file")["sequence_name"].unique().apply(list).to_dict(),
    "task_row_values": df.groupby("source_file")["task_row"].unique().apply(list).to_dict(),
    "summaries": summaries,
    "top_by_locus": top_by_locus,
}

OUTPUT.write_text(json.dumps(audit, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
print(pd.DataFrame(summaries)[[
    "round", "locus", "source_task_row", "n_total", "n_spacers", "n_hard_pass",
    "n_clean_spacers", "n_pam_disrupted_clean", "n_published_spacer_clean",
]].to_string(index=False))
print("\nTop clean candidates by locus:")
print(
    df[df["hard_pass"]]
    .sort_values(["round", "locus", "predicted_efficiency"], ascending=[True, True, False])
    .groupby(["round", "locus"], sort=False)
    .head(12)[[
        "round", "locus", "rank", "predicted_efficiency", "nearest_hela_squared_distance",
        "spacer", "spacer_gc", "pbs_length", "rtt_length", "pam_disrupted",
        "published_spacer", "u6_5p_g_adjusted", "poly_g4_spacer",
    ]]
    .to_string(index=False)
)
