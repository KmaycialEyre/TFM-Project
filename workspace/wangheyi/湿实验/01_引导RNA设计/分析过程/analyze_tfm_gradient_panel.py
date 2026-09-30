import contextlib
import io
import itertools
import json
import math
import runpy
from pathlib import Path

import pandas as pd


ROOT = Path("/Users/kmaycial/Downloads/agent/TFM Project")
AUDIT_SCRIPT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/audit_combined_pegrna_candidates.py"
OUTPUT = ROOT / "workspace/wangheyi/湿实验/01_引导RNA设计/分析过程/tfm_gradient_family_analysis_moderate.json"


# Reuse the validated parsing and hard-screen logic from the combined audit.
with contextlib.redirect_stdout(io.StringIO()):
    namespace = runpy.run_path(str(AUDIT_SCRIPT))
df = namespace["df"].copy()


# Soft-clean candidates minimize non-model failure modes. These are preferences,
# not hard biological truths, so the output keeps the underlying measurements.
df["soft_clean"] = (
    df["hard_pass"]
    & (~df["u6_5p_g_adjusted"])
    & (~df["poly_g4_spacer"])
    & df["rtt_length"].between(10, 30)
    & df["pbs_gc"].between(0.25, 0.80)
    & df["extension_gc"].between(0.25, 0.80)
)


# Moderate-wide gradient: large enough to resolve a trend, but avoids choosing a
# near-zero design merely to maximize dynamic range.
TARGET_FRACTIONS = (1.0, 0.70, 0.30, 0.12)
MIN_LOW_SCORE = 0.030


def select_gradient(group: pd.DataFrame):
    """Choose one high, one medium-high, one medium-low, and one low candidate.

    The high candidate is fixed at the highest soft-clean score. Remaining levels
    are selected against multiplicative targets. A low-score floor avoids designs
    so close to zero that all may collapse below assay detection.
    """
    g = group.sort_values(["predicted_efficiency", "rank"], ascending=[False, True]).copy()
    g = g.drop_duplicates("design_id")
    high = g.iloc[0]
    eligible = g[(g["predicted_efficiency"] >= MIN_LOW_SCORE) & (g["predicted_efficiency"] < high["predicted_efficiency"])]
    if len(eligible) < 3:
        return None

    targets = [high["predicted_efficiency"] * f for f in TARGET_FRACTIONS[1:]]
    # Limit exhaustive search to the candidates nearest each target, while keeping
    # all distinct candidates in the union.
    pool_ids = set()
    for target in targets:
        nearest = eligible.assign(
            target_distance=(eligible["predicted_efficiency"] - target).abs()
        ).nsmallest(18, ["target_distance", "nearest_hela_squared_distance", "rank"])
        pool_ids.update(nearest.index.tolist())
    pool = eligible.loc[sorted(pool_ids)]

    best = None
    for rows in itertools.permutations(pool.index, 3):
        chosen = [high, *(pool.loc[i] for i in rows)]
        scores = [float(r["predicted_efficiency"]) for r in chosen]
        if not (scores[0] > scores[1] > scores[2] > scores[3]):
            continue
        # Ensure visibly separated adjacent predictions.
        if any(scores[i + 1] / scores[i] > 0.82 for i in range(3)):
            continue
        ratios = [score / scores[0] for score in scores]
        loss = sum((math.log(max(r, 1e-9)) - math.log(t)) ** 2 for r, t in zip(ratios, TARGET_FRACTIONS))
        # Prefer conventional lengths and lower model-distance when target fit ties.
        risk_penalty = sum(max(0, int(r["rtt_length"]) - 25) * 0.01 for r in chosen)
        distance_penalty = sum(float(r["nearest_hela_squared_distance"]) for r in chosen) / 10000
        objective = loss + risk_penalty + distance_penalty
        if best is None or objective < best[0]:
            best = (objective, chosen)
    if best is None:
        return None
    return best[1]


cols = [
    "round", "locus", "source_file", "source_task_row", "rank", "design_id",
    "target_strand", "editor_system", "mutation_type", "edit_type", "edit_length",
    "edit_position", "pam_relative_to_edit", "nick_to_edit_distance",
    "right_homology_arm_length", "original_allele", "edited_allele", "candidate_count",
    "predicted_efficiency", "nearest_hela_squared_distance", "nearest_hek293t_squared_distance",
    "spacer", "spacer_u6", "spacer_gc", "pbs", "pbs_length", "pbs_gc", "rtt",
    "rtt_length", "extension", "extension_gc", "pam_before", "pam_after",
    "pam_disrupted", "published_spacer", "u6_5p_g_adjusted", "poly_g4_spacer",
    "max_homopolymer_insert", "original_sequence_oriented", "edited_sequence_oriented",
    "wide_initial_target", "wide_mutated_target", "spacer_oligo_forward",
    "spacer_oligo_reverse", "extension_oligo_forward", "extension_oligo_reverse", "pegrna",
]


family_summaries = []
family_panels = []
for (locus, spacer), group in df[df["soft_clean"]].groupby(["locus", "spacer"], sort=False):
    group = group.sort_values(["predicted_efficiency", "rank"], ascending=[False, True])
    panel = select_gradient(group)
    summary = {
        "locus": locus,
        "spacer": spacer,
        "published_spacer": bool(group["published_spacer"].any()),
        "pam_disrupted": bool(group["pam_disrupted"].all()),
        "n_soft_clean": int(len(group)),
        "score_max": float(group["predicted_efficiency"].max()),
        "score_median": float(group["predicted_efficiency"].median()),
        "score_min": float(group["predicted_efficiency"].min()),
        "score_q05": float(group["predicted_efficiency"].quantile(0.05)),
        "hela_distance_median": float(group["nearest_hela_squared_distance"].median()),
        "pbs_lengths": sorted(group["pbs_length"].astype(int).unique().tolist()),
        "rtt_lengths": sorted(group["rtt_length"].astype(int).unique().tolist()),
    }
    if panel:
        panel_records = []
        high_score = float(panel[0]["predicted_efficiency"])
        for level, row in zip(["高", "中高", "中低", "低"], panel):
            record = {key: row[key] for key in cols}
            record["gradient_level"] = level
            record["relative_to_high"] = float(row["predicted_efficiency"]) / high_score
            panel_records.append(record)
        scores = [float(row["predicted_efficiency"]) for row in panel]
        summary.update({
            "panel_available": True,
            "panel_ranks": [int(row["rank"]) for row in panel],
            "panel_scores": scores,
            "panel_ratios": [score / scores[0] for score in scores],
            "high_low_fold": scores[0] / scores[-1],
            "min_adjacent_fold": min(scores[i] / scores[i + 1] for i in range(3)),
        })
        family_panels.append({"locus": locus, "spacer": spacer, "records": panel_records})
    else:
        summary["panel_available"] = False
    family_summaries.append(summary)


# Rank families for panel suitability. Published spacers and PAM disruption are
# useful bonuses, while high absolute prediction and large clean dynamic range
# are the main drivers.
summary_df = pd.DataFrame(family_summaries)
eligible = summary_df[summary_df["panel_available"]].copy()
eligible["family_score"] = (
    eligible["score_max"]
    + 0.10 * eligible["published_spacer"].astype(int)
    + 0.08 * eligible["pam_disrupted"].astype(int)
    + 0.04 * eligible["high_low_fold"].clip(upper=15) / 15
    - 0.001 * eligible["hela_distance_median"].clip(upper=150)
)
eligible = eligible.sort_values(["family_score", "score_max"], ascending=[False, False])


payload = {
    "target_fractions": TARGET_FRACTIONS,
    "min_low_score": MIN_LOW_SCORE,
    "soft_clean_definition": {
        "hard_pass": True,
        "u6_5p_g_adjusted": False,
        "poly_g4_spacer": False,
        "rtt_length": "10-30",
        "pbs_gc": "0.25-0.80",
        "extension_gc": "0.25-0.80",
    },
    "family_summaries": family_summaries,
    "ranked_families": eligible.to_dict("records"),
    "family_panels": family_panels,
}
OUTPUT.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=str), encoding="utf-8")


display_cols = [
    "locus", "spacer", "published_spacer", "pam_disrupted", "n_soft_clean",
    "score_max", "score_min", "panel_ranks", "panel_scores", "panel_ratios",
    "high_low_fold", "hela_distance_median", "family_score",
]
print(eligible[display_cols].to_string(index=False))
