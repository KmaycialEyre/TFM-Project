"""Decision analysis for Round 3. Reads existing run files; does not refit TabPFN."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.metrics import mae_safe, spearman_safe
from unipe.nshot.episodes import generate_episode
from unipe.paths import experiment_path


def _median(values) -> float:
    array = np.asarray(list(values), dtype=float)
    array = array[np.isfinite(array)]
    if array.size == 0:
        return float("nan")
    return float(np.median(array))


def _mean(values) -> float:
    array = np.asarray(list(values), dtype=float)
    array = array[np.isfinite(array)]
    if array.size == 0:
        return float("nan")
    return float(np.mean(array))


def shot_pairwise_median(mechanism: str, seed: int, k: int) -> float:
    episode = generate_episode(mechanism=mechanism, seed=int(seed), split_role="eval", n_source=32, n_shot=int(k), n_query=8)
    if len(episode.shot_x) < 2:
        return float("nan")
    diffs = episode.shot_x[:, None, :] - episode.shot_x[None, :, :]
    dist = np.sqrt((diffs**2).sum(-1))
    upper = dist[np.triu_indices(len(episode.shot_x), k=1)]
    return float(np.median(upper))


def analyze(run_dir: Path) -> dict:
    p1 = pd.read_csv(run_dir / "p1_queries.csv")
    p2 = pd.read_csv(run_dir / "p2_queries.csv")
    retrieval = pd.concat(
        [pd.read_csv(run_dir / "p1_retrieval_dev.csv"), pd.read_csv(run_dir / "p1_retrieval_eval.csv")],
        ignore_index=True,
    )

    eval_p1 = p1[p1["split_role"] == "eval"].copy()
    eval_p2 = p2[p2["split_role"] == "eval"].copy()
    pred_p1 = eval_p1[eval_p1["path"] == "predictor"]

    sensitivity = []
    for (curve, k, condition), part in pred_p1.groupby(["curve", "k", "condition"]):
        if condition == "original":
            continue
        sensitivity.append(
            {
                "curve": curve,
                "k": int(k),
                "condition": condition,
                "n": int(len(part)),
                "median_abs_delta": _median(part["delta_vs_original"].abs()),
                "mean_delta": _mean(part["delta_vs_original"]),
                "mae_b": mae_safe(part["y_b"], part["pred"]),
                "mae_a": mae_safe(part["y_a"], part["pred"]),
                "spearman_b": spearman_safe(part["y_b"], part["pred"]).value,
            }
        )
    original = pred_p1[pred_p1["condition"] == "original"]
    sensitivity.append(
        {
            "curve": "all",
            "k": "all",
            "condition": "original",
            "n": int(len(original)),
            "median_abs_delta": 0.0,
            "mean_delta": 0.0,
            "mae_b": mae_safe(original["y_b"], original["pred"]),
            "mae_a": mae_safe(original["y_a"], original["pred"]),
            "spearman_b": spearman_safe(original["y_b"], original["pred"]).value,
        }
    )

    references = []
    for (curve, k, condition), part in eval_p1[eval_p1["path"] == "reference"].groupby(["curve", "k", "condition"]):
        references.append(
            {
                "curve": curve,
                "k": int(k),
                "condition": condition,
                "median_abs_delta": _median(part["delta_vs_original"].abs()),
                "mae_b": mae_safe(part["y_b"], part["pred"]),
                "mae_a": mae_safe(part["y_a"], part["pred"]),
            }
        )

    jac_stats = []
    for path in sorted(run_dir.glob("jacobian_*.npy")):
        jac = np.load(path)
        col_norm = np.linalg.norm(jac, axis=0)
        jac_stats.append(
            {
                "file": path.name,
                "shape": list(jac.shape),
                "median_abs": float(np.median(np.abs(jac))),
                "median_col_norm": float(np.median(col_norm)),
                "max_abs": float(np.max(np.abs(jac))),
            }
        )

    eval_jac = [row for row in jac_stats if "_eval_" in row["file"]]
    eval_col_norms = [row["median_col_norm"] for row in eval_jac]

    p1_eval_median_abs = {
        condition: _median(part["delta_vs_original"].abs())
        for condition, part in pred_p1[pred_p1["condition"] != "original"].groupby("condition")
    }
    sensitive_by_abs = any(value > 0.01 for value in p1_eval_median_abs.values())
    sensitive_by_jac = bool(eval_col_norms) and float(np.median(eval_col_norms)) > 0.05

    binding = []
    decisions = []
    for (mechanism, k), block in eval_p2.groupby(["mechanism", "k"]):
        wide = {}
        for condition, part in block.groupby("condition"):
            wide[condition] = part.sort_values(["episode_id", "query_index"])
        needed = ["blind_concat", "correct_binding", "query_swap", "random_marker"]
        if any(name not in wide for name in needed):
            continue
        correct = wide["correct_binding"]
        swap = wide["query_swap"]
        blind = wide["blind_concat"]
        random = wide["random_marker"]
        mae_b = {name: mae_safe(wide[name]["y_b"], wide[name]["pred"]) for name in wide}
        mae_a = {name: mae_safe(wide[name]["y_a"], wide[name]["pred"]) for name in wide}
        rho_b = {name: spearman_safe(wide[name]["y_b"], wide[name]["pred"]).value for name in wide}
        swap_closer_a = mae_a["query_swap"] < mae_a["correct_binding"]
        swap_worse_b = mae_b["query_swap"] > mae_b["correct_binding"]
        correct_beats_blind = mae_b["correct_binding"] < mae_b["blind_concat"]
        correct_beats_random = mae_b["correct_binding"] < mae_b["random_marker"]
        none_damage = (
            mae_b["correct_binding"] - mae_b["blind_concat"] if mechanism == "none" else float("nan")
        )
        recode = wide.get("consistent_recode")
        affine = wide.get("explicit_calibration")
        target = wide.get("target_only")
        shuffled = wide.get("correct_binding_shuffled")
        if shuffled is not None:
            shuffle_abs = _median(np.abs(shuffled["pred"].to_numpy() - correct["pred"].to_numpy()))
        else:
            shuffle_abs = float("nan")

        shot_med = {seed: shot_pairwise_median(str(mechanism), int(seed), int(k)) for seed in sorted(correct["seed"].unique())}
        correct = correct.copy()
        correct["shot_pair_median"] = correct["seed"].map(shot_med)
        far = correct[correct["nearest_shot_l2"] > correct["shot_pair_median"]]
        near = correct[correct["nearest_shot_l2"] <= correct["shot_pair_median"]]
        if len(far):
            far_keys = set(zip(far["episode_id"], far["query_index"]))
            blind_far = blind[blind.apply(lambda row: (row["episode_id"], row["query_index"]) in far_keys, axis=1)]
            far_mae_correct = mae_safe(far["y_b"], far["pred"])
            far_mae_blind = mae_safe(blind_far["y_b"], blind_far["pred"])
        else:
            far_mae_correct = float("nan")
            far_mae_blind = float("nan")
        record = {
            "mechanism": mechanism,
            "k": int(k),
            "n": int(len(correct)),
            "mae_b": mae_b,
            "mae_a": mae_a,
            "spearman_b": rho_b,
            "query_swap_closer_to_A": bool(swap_closer_a),
            "query_swap_worse_on_B": bool(swap_worse_b),
            "attribution_specific": bool(swap_closer_a and swap_worse_b),
            "correct_better_than_blind": bool(correct_beats_blind),
            "correct_better_than_random": bool(correct_beats_random),
            "correct_adaptation": bool(correct_beats_blind and correct_beats_random),
            "none_damage_mae": none_damage,
            "none_damage_ok": bool(mechanism != "none" or none_damage <= 0.02),
            "n_far": int(len(far)),
            "n_near": int(len(near)),
            "far_mae_b_correct": far_mae_correct,
            "far_mae_b_blind": far_mae_blind,
            "far_beats_blind": bool(np.isfinite(far_mae_correct) and far_mae_correct < far_mae_blind),
            "shuffle_median_abs_delta": shuffle_abs,
            "consistent_recode_mae_b": mae_b.get("consistent_recode"),
            "explicit_calibration_mae_b": mae_b.get("explicit_calibration"),
            "target_only_mae_b": mae_b.get("target_only"),
            "median_pred_correct_minus_blind": _median(correct["pred"].to_numpy() - blind["pred"].to_numpy()),
            "median_pred_swap_minus_correct": _median(swap["pred"].to_numpy() - correct["pred"].to_numpy()),
        }
        binding.append(record)
        decisions.append(
            {
                "mechanism": mechanism,
                "k": int(k),
                "attribution_specific": record["attribution_specific"],
                "correct_adaptation": record["correct_adaptation"],
                "none_damage_ok": record["none_damage_ok"],
                "far_beats_blind": record["far_beats_blind"],
            }
        )

    p1_by_curve = []
    for (curve, k, condition), part in pred_p1.groupby(["curve", "k", "condition"]):
        p1_by_curve.append(
            {
                "curve": curve,
                "k": int(k),
                "condition": condition,
                "median_abs_delta": _median(part["delta_vs_original"].abs()),
                "mean_delta": _mean(part["delta_vs_original"]),
                "mae_b": mae_safe(part["y_b"], part["pred"]),
                "mae_a": mae_safe(part["y_a"], part["pred"]),
            }
        )

    payload = {
        "run_dir": str(run_dir),
        "backend": "tabpfn3",
        "n_p1_eval_predictor_rows": int(len(pred_p1)),
        "n_p2_eval_rows": int(len(eval_p2)),
        "retrieval": {
            "feature_only_ids_stable": bool(retrieval["feature_only_ids_stable"].all()),
            "xy_joint_jaccard_all_one": bool((retrieval["xy_joint_jaccard_after_shot_y_permute"] == 1.0).all()),
            "xy_joint_note": "Jaccard is tautological because generated source bank size equals n_source; the retrieved set is the entire bank.",
        },
        "p1_eval_median_abs_delta_by_condition": p1_eval_median_abs,
        "p1_sensitive_abs": sensitive_by_abs,
        "p1_sensitive_jacobian": sensitive_by_jac,
        "p1_sensitive": bool(sensitive_by_abs or sensitive_by_jac),
        "jacobian_eval_median_of_median_col_norm": float(np.median(eval_col_norms)) if eval_col_norms else float("nan"),
        "jacobian_files": jac_stats,
        "p1_eval_by_curve": p1_by_curve,
        "p1_eval_references": references,
        "p2_eval_binding": binding,
        "p2_eval_decisions": decisions,
        "official_eval_seeds": [20, 21, 22],
        "not_run": [
            "k=64",
            "support_gap as official eval",
            "categorical_features_indices marker variant",
            "real PE X/shot_y intervention (no local prepared.npz)",
            "old CUDA create_pair_model wrapper",
        ],
    }
    (run_dir / "decisions.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    pd.DataFrame(p1_by_curve).to_csv(run_dir / "p1_eval_sensitivity.csv", index=False)
    flat = []
    for row in binding:
        flat.append(
            {
                "mechanism": row["mechanism"],
                "k": row["k"],
                "n": row["n"],
                "mae_b_blind": row["mae_b"].get("blind_concat"),
                "mae_b_correct": row["mae_b"].get("correct_binding"),
                "mae_b_swap": row["mae_b"].get("query_swap"),
                "mae_b_random": row["mae_b"].get("random_marker"),
                "mae_b_recode": row["mae_b"].get("consistent_recode"),
                "mae_b_affine": row["mae_b"].get("explicit_calibration"),
                "mae_b_target": row["mae_b"].get("target_only"),
                "mae_a_blind": row["mae_a"].get("blind_concat"),
                "mae_a_correct": row["mae_a"].get("correct_binding"),
                "mae_a_swap": row["mae_a"].get("query_swap"),
                "attribution_specific": row["attribution_specific"],
                "correct_adaptation": row["correct_adaptation"],
                "none_damage_mae": row["none_damage_mae"],
                "none_damage_ok": row["none_damage_ok"],
                "n_far": row["n_far"],
                "far_beats_blind": row["far_beats_blind"],
                "shuffle_median_abs_delta": row["shuffle_median_abs_delta"],
            }
        )
    pd.DataFrame(flat).to_csv(run_dir / "p2_eval_decisions.csv", index=False)
    return payload


if __name__ == "__main__":
    result = analyze(experiment_path("runs", "round3_nshot"))
    print(json.dumps({k: result[k] for k in ("p1_sensitive", "p1_eval_median_abs_delta_by_condition", "p2_eval_decisions", "retrieval", "jacobian_eval_median_of_median_col_norm")}, indent=2, default=str))
