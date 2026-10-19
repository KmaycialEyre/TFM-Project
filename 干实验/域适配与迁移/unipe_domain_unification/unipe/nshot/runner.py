from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from ..gitmeta import write_run_record
from ..metrics import mae_safe, spearman_safe
from ..paths import experiment_path
from .backends import BackendUnavailable, Predictor, affine_on_shots, probe_tabpfn
from .episodes import generate_episode
from .interventions import EPS, P1_LABEL_INTERVENTIONS, apply_shot_y, jacobian_columns
from .markers import BINDING_CONDITIONS, apply_binding, sync_permute
from .quota import cross_literature_quota, fixed_total_budget, growing_budget
from .retrieval import assemble, feature_only_source_ids, jaccard, xy_joint_source_ids


def load_round3_config(path: str | Path) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def _predictor(config: dict[str, Any], seed: int) -> Predictor:
    return Predictor(
        backend=str(config.get("backend", "tabpfn3")),
        seed=int(seed),
        allow_tabpfn=bool(config.get("allow_tabpfn", True)),
        tabpfn_device=str(config.get("tabpfn_device", "cpu")),
        n_estimators=int(config.get("n_estimators", 1)),
    )


def freeze_ids(episode, n_source: int) -> np.ndarray:
    return feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=n_source)


def _query_rows(
    *,
    episode,
    quota,
    condition: str,
    pred: np.ndarray,
    baseline: np.ndarray | None,
    extras: dict[str, Any],
) -> list[dict[str, Any]]:
    rows = []
    for i, value in enumerate(np.asarray(pred, dtype=float)):
        dist = float(np.min(np.linalg.norm(episode.query_x[i] - episode.shot_x, axis=1))) if len(episode.shot_x) else float("nan")
        rows.append(
            {
                "episode_id": episode.episode_id,
                "seed": episode.seed,
                "split_role": episode.split_role,
                "mechanism": episode.mechanism,
                "k": quota.k_shots,
                "n_source": quota.n_source,
                "B": quota.total,
                "curve": quota.curve,
                "condition": condition,
                "query_index": i,
                "query_group": int(episode.query_groups[i]),
                "pred": float(value),
                "y_a": float(episode.y_query_a[i]),
                "y_b": float(episode.y_query_b[i]),
                "delta_vs_original": float(value - baseline[i]) if baseline is not None else 0.0,
                "nearest_shot_l2": dist,
                **extras,
            }
        )
    return rows


def run_p1(config: dict[str, Any], destination: Path, *, seeds: list[int], role: str) -> pd.DataFrame:
    predictor = _predictor(config, seed=0)
    rows: list[dict[str, Any]] = []
    retrieval_checks: list[dict[str, Any]] = []
    print(f"P1 {role} seeds={seeds}", flush=True)
    for mechanism in config.get("p1_mechanisms", ["scale"]):
        for seed in seeds:
            for k in config.get("k", [4, 16]):
                for curve in config.get("curves", ["growing"]):
                    quota = (
                        growing_budget(n_source=int(config["n_source"]), k=int(k))
                        if curve == "growing"
                        else fixed_total_budget(total=int(config["fixed_B"]), k=int(k))
                    )
                    episode = generate_episode(
                        mechanism=mechanism,
                        seed=seed,
                        split_role=role,
                        n_source=max(quota.n_source, int(config["n_source"])),
                        n_shot=int(k),
                        n_query=int(config.get("n_query", 8)),
                    )
                    # Use exactly quota.n_source rows from the generated source bank.
                    episode_source_x = episode.source_x[: quota.n_source]
                    episode_source_y = episode.source_y[: quota.n_source]
                    ids = feature_only_source_ids(
                        episode_source_x, episode.query_x, episode.shot_x, n_source=quota.n_source
                    )
                    ids_after_y = feature_only_source_ids(
                        episode_source_x, episode.query_x, episode.shot_x, n_source=quota.n_source
                    )
                    if not np.array_equal(ids, ids_after_y):
                        raise RuntimeError("feature-only retrieval changed without X change")
                    y_retr_alt = apply_shot_y(
                        "permute_shot_y",
                        episode.shot_y,
                        shot_x=episode.shot_x,
                        source_x=episode_source_x,
                        source_y=episode_source_y,
                        seed=seed,
                    ).y
                    joint_a = xy_joint_source_ids(
                        episode_source_x, episode_source_y, episode.shot_x, episode.shot_y, episode.query_x, n_source=quota.n_source
                    )
                    joint_b = xy_joint_source_ids(
                        episode_source_x, episode_source_y, episode.shot_x, y_retr_alt, episode.query_x, n_source=quota.n_source
                    )
                    retrieval_checks.append(
                        {
                            "episode_id": episode.episode_id,
                            "curve": curve,
                            "k": int(k),
                            "feature_only_ids_stable": True,
                            "xy_joint_jaccard_after_shot_y_permute": jaccard(joint_a, joint_b),
                        }
                    )
                    original_ctx = assemble(
                        episode_source_x, episode_source_y, episode.shot_x, episode.shot_y, ids, method="feature_only"
                    )
                    original_pred = predictor.fit_predict(
                        original_ctx.x, original_ctx.y, episode.query_x, cache_parts=(episode.episode_id, "original")
                    )
                    rows.extend(
                        _query_rows(
                            episode=episode,
                            quota=quota,
                            condition="original",
                            pred=original_pred,
                            baseline=original_pred,
                            extras={"path": "predictor", "backend": predictor.identity.name},
                        )
                    )
                    for name in P1_LABEL_INTERVENTIONS:
                        if name == "original":
                            continue
                        intervened = apply_shot_y(
                            name,
                            episode.shot_y,
                            shot_x=episode.shot_x,
                            source_x=episode_source_x,
                            source_y=episode_source_y,
                            seed=seed,
                            predictor=predictor,
                        )
                        ctx = assemble(
                            episode_source_x, episode_source_y, episode.shot_x, intervened.y, ids, method="feature_only"
                        )
                        pred = predictor.fit_predict(
                            ctx.x, ctx.y, episode.query_x, cache_parts=(episode.episode_id, name)
                        )
                        rows.extend(
                            _query_rows(
                                episode=episode,
                                quota=quota,
                                condition=name,
                                pred=pred,
                                baseline=original_pred,
                                extras={"path": "predictor", "backend": predictor.identity.name},
                            )
                        )
                    if int(k) >= 2:
                        tgt = predictor.fit_predict(
                            episode.shot_x, episode.shot_y, episode.query_x, cache_parts=(episode.episode_id, "target_only")
                        )
                    else:
                        tgt = np.full(len(episode.query_x), np.nan)
                    src = predictor.fit_predict(
                        episode_source_x, episode_source_y, episode.query_x, cache_parts=(episode.episode_id, "source_only")
                    )
                    rows.extend(
                        _query_rows(episode=episode, quota=quota, condition="source_only", pred=src, baseline=original_pred, extras={"path": "reference", "backend": predictor.identity.name})
                    )
                    rows.extend(
                        _query_rows(episode=episode, quota=quota, condition="target_only", pred=tgt, baseline=original_pred, extras={"path": "reference", "backend": predictor.identity.name})
                    )
                    print(f"  p1 {episode.episode_id} {curve}", flush=True)
                    if config.get("compute_jacobian", True) and int(k) <= 4:
                        jac = jacobian_columns(
                            predictor, original_ctx.x, original_ctx.y, episode.query_x, n_source=quota.n_source, seed=seed
                        )
                        np.save(destination / f"jacobian_{episode.episode_id.replace('|', '_')}_{curve}.npy", jac)
    table = pd.DataFrame(rows)
    table.to_csv(destination / f"p1_queries_{role}.csv", index=False)
    pd.DataFrame(retrieval_checks).to_csv(destination / f"p1_retrieval_{role}.csv", index=False)
    return table


def run_p2(config: dict[str, Any], destination: Path, *, seeds: list[int], role: str) -> pd.DataFrame:
    predictor = _predictor(config, seed=0)
    rows: list[dict[str, Any]] = []
    print(f"P2 {role} seeds={seeds}", flush=True)
    for mechanism in config.get("p2_mechanisms", ["none", "scale", "local_reversal"]):
        for seed in seeds:
            for k in config.get("k", [4, 16]):
                quota = growing_budget(n_source=int(config["n_source"]), k=int(k))
                episode = generate_episode(
                    mechanism=mechanism,
                    seed=seed,
                    split_role=role,
                    n_source=quota.n_source,
                    n_shot=int(k),
                    n_query=int(config.get("n_query", 8)),
                )
                ids = freeze_ids(episode, quota.n_source)
                print(f"  p2 {episode.episode_id}", flush=True)
                ctx = assemble(episode.source_x, episode.source_y, episode.shot_x, episode.shot_y, ids, method="feature_only")
                for condition in BINDING_CONDITIONS:
                    marked = apply_binding(
                        condition, ctx.x, episode.query_x, n_source=quota.n_source, n_shot=quota.k_shots, seed=seed
                    )
                    pred = predictor.fit_predict(
                        marked.context_x,
                        ctx.y,
                        marked.query_x,
                        cache_parts=(episode.episode_id, condition),
                        categorical_index=marked.categorical_index,
                    )
                    rows.extend(
                        _query_rows(
                            episode=episode,
                            quota=quota,
                            condition=condition,
                            pred=pred,
                            baseline=None,
                            extras={"path": "binding", "backend": predictor.identity.name, "notes": marked.notes},
                        )
                    )
                    if condition == "correct_binding" and config.get("order_control", True) and role == "eval":
                        x_s, y_s, m_s = sync_permute(marked.context_x, ctx.y, marked.context_marker, seed=seed)
                        pred_s = predictor.fit_predict(x_s, y_s, marked.query_x, cache_parts=(episode.episode_id, "shuffled"))
                        rows.extend(
                            _query_rows(
                                episode=episode,
                                quota=quota,
                                condition="correct_binding_shuffled",
                                pred=pred_s,
                                baseline=pred,
                                extras={"path": "order_control", "backend": predictor.identity.name},
                            )
                        )
                src_pred_shot = predictor.fit_predict(
                    episode.source_x, episode.source_y, episode.shot_x, cache_parts=(episode.episode_id, "cal_src_shot")
                )
                src_pred_query = predictor.fit_predict(
                    episode.source_x, episode.source_y, episode.query_x, cache_parts=(episode.episode_id, "cal_src_q")
                )
                cal = affine_on_shots(src_pred_shot, episode.shot_y, src_pred_query)
                rows.extend(
                    _query_rows(
                        episode=episode,
                        quota=quota,
                        condition="explicit_calibration",
                        pred=cal,
                        baseline=None,
                        extras={"path": "explicit_affine", "backend": predictor.identity.name},
                    )
                )
                if int(k) >= 2:
                    tgt = predictor.fit_predict(episode.shot_x, episode.shot_y, episode.query_x, cache_parts=(episode.episode_id, "p2_target"))
                    rows.extend(
                        _query_rows(episode=episode, quota=quota, condition="target_only", pred=tgt, baseline=None, extras={"path": "reference", "backend": predictor.identity.name})
                    )
    table = pd.DataFrame(rows)
    table.to_csv(destination / f"p2_queries_{role}.csv", index=False)
    return table


def summarize_p2(table: pd.DataFrame) -> pd.DataFrame:
    rows = []
    if table.empty:
        return pd.DataFrame()
    keys = ["split_role", "mechanism", "k", "condition"]
    for key, part in table.groupby(keys, dropna=False):
        record = dict(zip(keys, key, strict=False))
        record["n"] = int(len(part))
        record["mae_b"] = mae_safe(part["y_b"], part["pred"])
        record["mae_a"] = mae_safe(part["y_a"], part["pred"])
        record["spearman_b"] = spearman_safe(part["y_b"], part["pred"]).value
        record["spearman_a"] = spearman_safe(part["y_a"], part["pred"]).value
        rows.append(record)
    return pd.DataFrame(rows)


def run_round3_nshot(config_path: str | Path, output_dir: str | Path | None = None) -> dict[str, Any]:
    config = load_round3_config(config_path)
    destination = Path(output_dir) if output_dir else experiment_path("runs", str(config.get("run_name", "round3_nshot")))
    if "round2" in destination.name or destination.name in {"application_pilot", "mechanism_stress_v2"}:
        raise ValueError("refusing to write into a previous-round directory")
    destination.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()
    probe = probe_tabpfn(device=str(config.get("tabpfn_device", "cpu")), allow_download=False)
    (destination / "backend_probe.json").write_text(json.dumps(probe, indent=2) + "\n", encoding="utf-8")
    if config.get("backend") in {"tabpfn", "tabpfn3"} and not probe.get("available"):
        payload = {
            "output_dir": str(destination),
            "tfm_question_answered": False,
            "apparatus_complete": False,
            "backend_probe": probe,
            "error": "TFM backend unavailable; refusing to fill official tables with ExtraTrees",
        }
        (destination / "summary.json").write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        return payload

    quotas = {
        "cross_literature": [cross_literature_quota(k).as_dict() for k in (0, 4, 16, 64)],
        "growing": [growing_budget(n_source=int(config["n_source"]), k=k).as_dict() for k in config.get("k", [4, 16])],
        "fixed_B": [fixed_total_budget(total=int(config["fixed_B"]), k=k).as_dict() for k in config.get("k", [4, 16])],
    }
    (destination / "quotas.json").write_text(json.dumps(quotas, indent=2) + "\n", encoding="utf-8")
    write_run_record(
        destination / "run_record.json",
        {"task": "round3_nshot_domain_binding", "config": config, "backend_probe": probe},
    )
    dev_seeds = [int(s) for s in config.get("dev_seeds", [10, 11, 12])]
    eval_seeds = [int(s) for s in config.get("eval_seeds", [20, 21, 22])]
    if set(dev_seeds) & set(eval_seeds):
        raise ValueError("dev/eval seed overlap")
    p1_dev = run_p1(config, destination, seeds=dev_seeds, role="dev")
    p1_eval = run_p1(config, destination, seeds=eval_seeds, role="eval")
    p2_dev = run_p2(config, destination, seeds=dev_seeds, role="dev")
    p2_eval = run_p2(config, destination, seeds=eval_seeds, role="eval")
    p2_summary = pd.concat([summarize_p2(p2_dev), summarize_p2(p2_eval)], ignore_index=True)
    p2_summary.to_csv(destination / "p2_summary.csv", index=False)
    p1_all = pd.concat([p1_dev, p1_eval], ignore_index=True)
    p1_all.to_csv(destination / "p1_queries.csv", index=False)
    p2_all = pd.concat([p2_dev, p2_eval], ignore_index=True)
    p2_all.to_csv(destination / "p2_queries.csv", index=False)
    payload = {
        "output_dir": str(destination),
        "tfm_question_answered": probe.get("available") and str(config.get("backend")).startswith("tabpfn"),
        "apparatus_complete": True,
        "backend_probe": probe,
        "quotas": quotas,
        "n_p1_query_rows": int(len(p1_all)),
        "n_p2_query_rows": int(len(p2_all)),
        "elapsed_s": time.perf_counter() - started,
        "dev_seeds": dev_seeds,
        "eval_seeds": eval_seeds,
        "decision_criteria": {
            "sensitive_abs_delta": 0.01,
            "jacobian_col_median": 0.05,
            "query_swap_closer_to_A": True,
            "correct_better_than_blind_and_random": True,
            "none_damage_mae": 0.02,
        },
    }
    (destination / "summary.json").write_text(json.dumps(payload, indent=2, default=str) + "\n", encoding="utf-8")
    return payload


def run_apparatus_only(output_dir: str | Path) -> dict[str, Any]:
    """Ridge-only path used by unit tests. Never labeled as TabPFN."""

    config = {
        "backend": "ridge",
        "allow_tabpfn": False,
        "n_source": 16,
        "n_query": 6,
        "fixed_B": 20,
        "k": [4],
        "curves": ["growing"],
        "p1_mechanisms": ["scale"],
        "p2_mechanisms": ["scale"],
        "dev_seeds": [10],
        "eval_seeds": [20],
        "compute_jacobian": False,
        "order_control": False,
        "n_estimators": 1,
    }
    destination = Path(output_dir)
    destination.mkdir(parents=True, exist_ok=True)
    p1 = run_p1(config, destination, seeds=[20], role="eval")
    p2 = run_p2(config, destination, seeds=[20], role="eval")
    return {"p1": int(len(p1)), "p2": int(len(p2)), "backend": "ridge"}
