from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

from .constants import NEVER_MODEL_FEATURES
from .dld1 import assert_no_sealed_cells
from .diagnostics import all_zero_groups, feature_collisions
from .methods import predict_method
from .metrics import first_hit_budget
from .paths import A549_REPLAY, SOUSA_REPLAY, experiment_path


CHEAP_LEAK_COLUMNS = frozenset(
    {
        "cheap_efficiency_prior",
        "y_cheap",
        "editing_efficiency_fraction",
        "y",
        "DeepSpCas9_score",
        "deepcas9",
    }
)


@dataclass(frozen=True)
class AppTask:
    task_id: str
    intended_edit: str
    joint_condition_shift: bool
    candidate_ids: list[str]
    features: pd.DataFrame
    y_cheap: np.ndarray
    y_expensive: np.ndarray
    hit_threshold: float
    threshold_rule: str
    notes: str
    qualified: bool
    pairing_audit: tuple[dict[str, Any], ...] = ()
    feature_version: str = "v1"


def leak_columns(columns: list[str]) -> list[str]:
    return sorted(set(columns) & (CHEAP_LEAK_COLUMNS | NEVER_MODEL_FEATURES))


SOUSA_PAIR_KEYS = (
    "editor",
    "epeg",
    "silent",
    "dsg_minus40",
    "nick104",
    "mlh1dn",
    "pbs_nominal",
    "rtt_nominal",
)


def load_sousa_16hbe_task() -> AppTask:
    source = pd.read_csv(SOUSA_REPLAY / "source_candidates.csv")
    target = pd.read_csv(SOUSA_REPLAY / "target_candidates.csv")
    assert_no_sealed_cells(source, columns=("cell",), context="sousa source")
    assert_no_sealed_cells(target, columns=("cell",), context="sousa target")
    feature_cols = [
        "mlh1dn",
        "epeg",
        "dsg_minus40",
        "nick104",
        "pbs_nominal",
        "rtt_nominal",
    ]
    for frame in (source, target):
        if "silent" in frame.columns:
            frame["silent_se2"] = (frame["silent"].astype(str) == "SE2").astype(float)
    feature_cols.append("silent_se2")
    leaks = leak_columns(feature_cols)
    if leaks:
        raise ValueError(f"sousa feature leak: {leaks}")

    # Same intended edit: CFTR F508del CTT rescue. Cell and delivery both change.
    y_exp = target["y"].to_numpy(dtype=float)
    threshold = float(np.quantile(y_exp, 0.75))
    cheap_lookup = _nearest_cheap_prior(source, target, feature_cols)
    return AppTask(
        task_id="sousa_cftr_f508del_hek_to_16hbe",
        intended_edit="CFTR_F508del_CTT_rescue",
        joint_condition_shift=True,
        candidate_ids=target["condition"].astype(str).tolist(),
        features=target[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0),
        y_cheap=cheap_lookup,
        y_expensive=y_exp,
        hit_threshold=threshold,
        threshold_rule="pre_registered_target_75th_percentile",
        notes=(
            "Real published Sousa 16HBE 16-condition panel. "
            "Cell (HEK293T→16HBE) and delivery (plasmid vs RNA electroporation) change together. "
            "Single repair task; seeds are selection repeats, not independent biological tasks."
        ),
        qualified=True,
    )


def _sousa_model_features(frame: pd.DataFrame, *, version: str) -> pd.DataFrame:
    out = frame.copy()
    out["silent_se2"] = (out["silent"].astype(str) == "SE2").astype(float)
    cols = [
        "mlh1dn",
        "epeg",
        "dsg_minus40",
        "nick104",
        "pbs_nominal",
        "rtt_nominal",
        "silent_se2",
    ]
    if version == "v2":
        out["editor_pe6c"] = (out["editor"].astype(str) == "PE6c").astype(float)
        out["editor_pemax"] = (out["editor"].astype(str) == "PEmax").astype(float)
        cols.extend(["editor_pe6c", "editor_pemax"])
    features = out[cols].apply(pd.to_numeric, errors="coerce").fillna(0.0)
    leaks = leak_columns(list(features.columns))
    if leaks:
        raise ValueError(f"sousa feature leak: {leaks}")
    return features


def _nearest_cheap_prior(source: pd.DataFrame, target: pd.DataFrame, feature_cols: list[str]) -> np.ndarray:
    """Historical v1 mapper: nearest neighbor in the incomplete feature space."""

    src = source.copy()
    src["silent_se2"] = (src["silent"].astype(str) == "SE2").astype(float)
    src_x = src[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=float)
    tgt_x = target[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0.0).to_numpy(dtype=float)
    priors = []
    for row in tgt_x:
        dist = np.linalg.norm(src_x - row, axis=1)
        priors.append(float(src["y"].to_numpy(dtype=float)[int(np.argmin(dist))]))
    return np.asarray(priors, dtype=float)


def pair_cheap_priors(
    source: pd.DataFrame,
    target: pd.DataFrame,
    feature_cols: list[str],
) -> tuple[np.ndarray, list[dict[str, Any]]]:
    """Exact condition match first, then NN. Record distance, ties, missing fields."""

    src = source.copy()
    tgt = target.copy()
    src_feat = src[feature_cols].apply(pd.to_numeric, errors="coerce")
    tgt_feat = tgt[feature_cols].apply(pd.to_numeric, errors="coerce")
    src_x = src_feat.fillna(0.0).to_numpy(dtype=float)
    tgt_x = tgt_feat.fillna(0.0).to_numpy(dtype=float)
    src_y = src["y"].to_numpy(dtype=float)
    missing_source = sorted(k for k in SOUSA_PAIR_KEYS if k not in src.columns)
    missing_target = sorted(k for k in SOUSA_PAIR_KEYS if k not in tgt.columns)
    rows: list[dict[str, Any]] = []
    priors: list[float] = []
    for i in range(len(tgt)):
        exact = np.ones(len(src), dtype=bool)
        for key in SOUSA_PAIR_KEYS:
            if key in src.columns and key in tgt.columns:
                exact &= src[key].astype(str).to_numpy() == str(tgt.iloc[i][key])
        n_exact = int(exact.sum())
        if n_exact:
            chosen = np.flatnonzero(exact)
            dist = 0.0
            n_ties = n_exact
            prior = float(np.mean(src_y[chosen]))
            rule = "exact_pair_keys"
        else:
            dist_vec = np.linalg.norm(src_x - tgt_x[i], axis=1)
            minimum = float(np.min(dist_vec))
            tied = np.flatnonzero(np.isclose(dist_vec, minimum, atol=1e-12))
            n_ties = int(len(tied))
            dist = minimum
            prior = float(np.mean(src_y[tied]))
            rule = "nearest_feature_nn"
        missing_row = [
            col
            for col in feature_cols
            if not np.isfinite(pd.to_numeric(tgt.iloc[i].get(col, np.nan), errors="coerce"))
        ]
        rows.append(
            {
                "target_condition": str(tgt.iloc[i]["condition"]),
                "target_editor": str(tgt.iloc[i]["editor"]),
                "rule": rule,
                "distance": dist,
                "n_ties": n_ties,
                "n_exact_key_matches": n_exact,
                "prior": prior,
                "target_missing_feature_fields": missing_row,
                "source_missing_pair_keys": missing_source,
                "target_missing_pair_keys": missing_target,
            }
        )
        priors.append(prior)
    return np.asarray(priors, dtype=float), rows


def load_sousa_16hbe_task_v2() -> AppTask:
    source = pd.read_csv(SOUSA_REPLAY / "source_candidates.csv")
    target = pd.read_csv(SOUSA_REPLAY / "target_candidates.csv")
    assert_no_sealed_cells(source, columns=("cell",), context="sousa source v2")
    assert_no_sealed_cells(target, columns=("cell",), context="sousa target v2")
    features = _sousa_model_features(target, version="v2")
    source_features = _sousa_model_features(source, version="v2")
    source_enc = source.copy()
    target_enc = target.copy()
    for col in features.columns:
        source_enc[col] = source_features[col].to_numpy()
        target_enc[col] = features[col].to_numpy()
    y_exp = target["y"].to_numpy(dtype=float)
    threshold = float(np.quantile(y_exp, 0.75))
    cheap_lookup, pairing = pair_cheap_priors(source_enc, target_enc, list(features.columns))
    n_exact = sum(1 for row in pairing if row["rule"] == "exact_pair_keys")
    n_tied = sum(1 for row in pairing if int(row["n_ties"]) > 1)
    return AppTask(
        task_id="sousa_cftr_f508del_hek_to_16hbe_v2",
        intended_edit="CFTR_F508del_CTT_rescue",
        joint_condition_shift=True,
        candidate_ids=target["condition"].astype(str).tolist(),
        features=features,
        y_cheap=cheap_lookup,
        y_expensive=y_exp,
        hit_threshold=threshold,
        threshold_rule="pre_registered_target_75th_percentile",
        notes=(
            "v2 Sousa panel: editor/PE6c restored so the 16 binary conditions are unique. "
            "Cheap prior uses exact pair keys when present, otherwise NN. "
            f"exact_matches={n_exact}/16, nn_or_tied={16 - n_exact}, multi_ties={n_tied}. "
            "Nearest cheap is not a measured same-condition pair unless rule=exact_pair_keys. "
            "Cell and delivery still change together. Seeds are selection repeats."
        ),
        qualified=True,
        pairing_audit=tuple(pairing),
        feature_version="v2",
    )


def audit_a549_panel() -> dict[str, Any]:
    target = pd.read_csv(A549_REPLAY / "target_candidates.csv")
    source = pd.read_csv(A549_REPLAY / "source_candidates.csv")
    pairing = pd.read_csv(A549_REPLAY / "pairing_audit.csv")
    assert_no_sealed_cells(target, columns=(), context="a549 target")
    zeros = all_zero_groups(target, "edit_key", "editing_efficiency_fraction")
    return {
        "qualified_same_intended_edit": True,
        "n_edits": int(target["edit_key"].nunique()),
        "candidates_per_edit": target.groupby("edit_key").size().to_dict(),
        "all_zero_edits": int(zeros["all_zero"].sum()),
        "constant_edits": int(zeros["constant"].sum()),
        "pairing_rows": int(len(pairing)),
        "shared_edit_keys": int(((pairing.get("A549", 0) > 0) & (pairing.get("HEK293T", 0) > 0)).sum())
        if {"A549", "HEK293T"}.issubset(pairing.columns)
        else None,
        "model_features_in_published_tables": False,
        "notes": (
            "Each edit has 4 A549 candidates. Published CSVs lack model features, "
            "so model strategies are not rerun here. All-zero groups are listed, not zeroed Spearman."
        ),
        "zero_table": zeros.to_dict(orient="records"),
        "source_rows": int(len(source)),
    }


def replay_task(
    task: AppTask,
    *,
    strategies: tuple[str, ...] = (
        "cheap_topk",
        "random",
        "target_only",
        "oneshot",
        "bo_like",
        "conflict_aware",
    ),
    rounds: int = 3,
    batch_size: int = 1,
    seeds: tuple[int, ...] = (42, 43, 44, 45, 46),
    backend: str = "extratrees",
) -> pd.DataFrame:
    rows: list[dict[str, Any]] = []
    n = len(task.candidate_ids)
    budget = min(n, rounds * batch_size)
    x = task.features.to_numpy(dtype=float)
    for seed in seeds:
        rng = np.random.default_rng(int(seed))
        for strategy in strategies:
            hidden = np.ones(n, dtype=bool)
            chosen: list[int] = []
            for step in range(budget):
                remaining = np.flatnonzero(hidden)
                action = _first_action(
                    strategy=strategy,
                    remaining=remaining,
                    x=x,
                    y_cheap=task.y_cheap,
                    chosen=chosen,
                    y_revealed=task.y_expensive[np.asarray(chosen, dtype=int)] if chosen else np.empty(0),
                    seed=int(seed) + step,
                    backend=backend,
                    rng=rng,
                    step=step,
                )
                if action not in remaining:
                    raise RuntimeError(f"{strategy} selected a revealed or invalid index")
                chosen.append(int(action))
                hidden[action] = False
            values = task.y_expensive[np.asarray(chosen, dtype=int)]
            hit = first_hit_budget(values, task.hit_threshold, censor_plus_one=True)
            rows.append(
                {
                    "task_id": task.task_id,
                    "intended_edit": task.intended_edit,
                    "joint_condition_shift": task.joint_condition_shift,
                    "qualified": task.qualified,
                    "strategy": strategy,
                    "seed": int(seed),
                    "backend": backend,
                    "backend_class": "engineering_not_tabpfn3",
                    "hit_threshold": task.hit_threshold,
                    "threshold_rule": task.threshold_rule,
                    "first_hit": hit["first_hit"],
                    "hit": hit["hit"],
                    "censored": hit["censored"],
                    "first_hit_censored": hit["reported"],
                    "final_best": float(np.max(values)) if len(values) else float("nan"),
                    "regret": float(np.max(task.y_expensive) - np.max(values)) if len(values) else float("nan"),
                    "n_measured": int(len(values)),
                    "budget": int(budget),
                    "selected": ",".join(task.candidate_ids[i] for i in chosen),
                }
            )
    return pd.DataFrame(rows)


def _first_action(
    *,
    strategy: str,
    remaining: np.ndarray,
    x: np.ndarray,
    y_cheap: np.ndarray,
    chosen: list[int],
    y_revealed: np.ndarray,
    seed: int,
    backend: str,
    rng: np.random.Generator,
    step: int,
) -> int:
    if strategy == "cheap_topk":
        order = remaining[np.argsort(-y_cheap[remaining], kind="stable")]
        return int(order[0])
    if strategy == "random":
        return int(rng.choice(remaining))
    if strategy == "target_only":
        if len(chosen) < 2:
            # Label-free warmup. Must not rank by cheap or expensive labels.
            return int(rng.choice(remaining))
        pred = predict_method(
            source_x=x[:0],
            source_y=y_cheap[:0],
            shot_x=x[np.asarray(chosen, dtype=int)],
            shot_y=y_revealed,
            query_x=x[remaining],
            method="target_only",
            budget=max(2, len(chosen)),
            seed=seed,
            backend=backend,
        )
        return int(remaining[int(np.nanargmax(pred.y_hat))])
    if strategy == "oneshot":
        # Fixed ranking from cheap prior only; no online update.
        order = remaining[np.argsort(-y_cheap[remaining], kind="stable")]
        return int(order[0])
    if strategy in {"bo_like", "conflict_aware"}:
        method = "similarity_only" if strategy == "bo_like" else "full"
        source_mask = np.ones(len(x), dtype=bool)
        if chosen:
            source_mask[np.asarray(chosen, dtype=int)] = False
        pred = predict_method(
            source_x=x[source_mask],
            source_y=y_cheap[source_mask],
            shot_x=x[np.asarray(chosen, dtype=int)] if chosen else x[:0],
            shot_y=y_revealed if chosen else np.empty(0),
            query_x=x[remaining],
            method=method,
            budget=min(len(x), max(8, len(chosen) + 8)),
            seed=seed,
            backend=backend,
        )
        scores = pred.y_hat
        if pred.uncertainty is not None and strategy == "bo_like":
            if pred.uncertainty is None or (np.nanstd(pred.uncertainty) == 0.0 and np.all(np.isfinite(pred.uncertainty))):
                # Do not treat constant tree collapse as calibrated BO uncertainty.
                pass
            else:
                scores = scores + 0.5 * pred.uncertainty
        return int(remaining[int(np.nanargmax(scores))])
    raise ValueError(strategy)


def label_shuffle_first_action(task: AppTask, strategy: str, seed: int) -> int:
    """First action must ignore expensive labels."""

    shuffled = AppTask(
        task_id=task.task_id,
        intended_edit=task.intended_edit,
        joint_condition_shift=task.joint_condition_shift,
        candidate_ids=task.candidate_ids,
        features=task.features,
        y_cheap=task.y_cheap,
        y_expensive=np.random.default_rng(99).permutation(task.y_expensive),
        hit_threshold=task.hit_threshold,
        threshold_rule=task.threshold_rule,
        notes=task.notes,
        qualified=task.qualified,
    )
    table = replay_task(shuffled, strategies=(strategy,), rounds=1, batch_size=1, seeds=(seed,))
    original = replay_task(task, strategies=(strategy,), rounds=1, batch_size=1, seeds=(seed,))
    return int(table.iloc[0]["selected"] == original.iloc[0]["selected"])


def run_application_pilot(output_dir: str | Path | None = None) -> dict[str, Any]:
    destination = Path(output_dir) if output_dir else experiment_path("runs", "application_pilot")
    destination.mkdir(parents=True, exist_ok=True)
    task = load_sousa_16hbe_task()
    table = replay_task(task)
    table.to_csv(destination / "sousa_replay.csv", index=False)
    summary = (
        table.groupby("strategy", as_index=False)
        .agg(
            n_seeds=("seed", "nunique"),
            mean_first_hit_censored=("first_hit_censored", "mean"),
            hit_rate=("hit", "mean"),
            mean_final_best=("final_best", "mean"),
            mean_regret=("regret", "mean"),
        )
        .sort_values("mean_first_hit_censored")
    )
    summary.to_csv(destination / "sousa_summary.csv", index=False)
    a549 = audit_a549_panel()
    (destination / "a549_audit.json").write_text(json.dumps(a549, indent=2) + "\n", encoding="utf-8")
    collisions = feature_collisions(task.features, list(task.features.columns))
    payload = {
        "task": {
            "task_id": task.task_id,
            "intended_edit": task.intended_edit,
            "joint_condition_shift": task.joint_condition_shift,
            "n_candidates": len(task.candidate_ids),
            "hit_threshold": task.hit_threshold,
            "threshold_rule": task.threshold_rule,
            "qualified": task.qualified,
            "notes": task.notes,
            "feature_collisions": collisions,
            "cheap_leak_columns": leak_columns(list(task.features.columns)),
            "backend_class": "engineering_not_tabpfn3",
        },
        "summary": summary.to_dict(orient="records"),
        "a549": {k: v for k, v in a549.items() if k != "zero_table"},
    }
    (destination / "application_manifest.json").write_text(
        json.dumps(payload, indent=2) + "\n", encoding="utf-8"
    )
    return {"output_dir": str(destination), **payload}


def run_application_pilot_r2(output_dir: str | Path | None = None) -> dict[str, Any]:
    destination = Path(output_dir) if output_dir else experiment_path("runs", "application_pilot_r2")
    if destination.resolve() == experiment_path("runs", "application_pilot").resolve():
        raise ValueError("refusing to overwrite Round-1 application_pilot")
    destination.mkdir(parents=True, exist_ok=True)
    task = load_sousa_16hbe_task_v2()
    table = replay_task(task)
    table.to_csv(destination / "sousa_replay.csv", index=False)
    summary = (
        table.groupby("strategy", as_index=False)
        .agg(
            n_seeds=("seed", "nunique"),
            mean_first_hit_censored=("first_hit_censored", "mean"),
            hit_rate=("hit", "mean"),
            mean_final_best=("final_best", "mean"),
            mean_regret=("regret", "mean"),
        )
        .sort_values("mean_first_hit_censored")
    )
    summary.to_csv(destination / "sousa_summary.csv", index=False)
    pairing = pd.DataFrame(list(task.pairing_audit))
    pairing.to_csv(destination / "sousa_pairing_audit.csv", index=False)
    collisions = feature_collisions(task.features, list(task.features.columns))
    payload = {
        "task": {
            "task_id": task.task_id,
            "intended_edit": task.intended_edit,
            "joint_condition_shift": task.joint_condition_shift,
            "n_candidates": len(task.candidate_ids),
            "hit_threshold": task.hit_threshold,
            "threshold_rule": task.threshold_rule,
            "qualified": task.qualified,
            "notes": task.notes,
            "feature_version": task.feature_version,
            "feature_columns": list(task.features.columns),
            "feature_collisions": collisions,
            "cheap_leak_columns": leak_columns(list(task.features.columns)),
            "backend_class": "engineering_not_tabpfn3",
            "n_exact_pair_keys": int((pairing["rule"] == "exact_pair_keys").sum()) if len(pairing) else 0,
            "n_nn_pairs": int((pairing["rule"] == "nearest_feature_nn").sum()) if len(pairing) else 0,
            "n_pairs_with_ties": int((pairing["n_ties"] > 1).sum()) if len(pairing) else 0,
            "target_only_first_round": "random_label_free_not_cheap",
        },
        "summary": summary.to_dict(orient="records"),
        "pairing": pairing.to_dict(orient="records"),
        "round1_dir_preserved": str(experiment_path("runs", "application_pilot")),
    }
    (destination / "application_manifest.json").write_text(
        json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8"
    )
    return {"output_dir": str(destination), **payload}
