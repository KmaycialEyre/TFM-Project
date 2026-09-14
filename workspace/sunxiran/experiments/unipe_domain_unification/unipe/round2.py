from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

from .dld1 import assert_no_sealed_cells
from .features import assert_no_forbidden_model_features
from .gitmeta import write_run_record
from .methods_v2 import ROUND2_METHODS, predict_method_v2
from .metrics import group_ranking, mae_safe, spearman_safe
from .paths import experiment_path
from .schema import result_row
from .selector import simulate_decision
from .splits import exclude_shared_groups, grouped_nested_split, mask_groups, sample_source_pool
from .synthetic import generate_mechanism_bundle


USEFUL_MECHANISMS = frozenset({"control", "scale_shift"})
CONFLICT_MECHANISMS = frozenset({"local_reversal", "support_gap"})
MIN_GAP_GRID = (0.0, 0.02, 0.05)


def load_round2_config(path: str | Path) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def feasibility(config: dict[str, Any]) -> dict[str, Any]:
    n_groups = int(config.get("n_groups", 200))
    calib_fraction = float(config.get("calib_fraction", 0.4))
    n_calib = max(1, int(round(calib_fraction * n_groups)))
    n_calib = min(n_calib, max(1, n_groups - 1))
    n_test = n_groups - n_calib
    k_grid = [int(k) for k in config.get("k", [4, 16, 64])]
    b = int(config.get("B", [64])[0] if isinstance(config.get("B"), list) else config.get("B", 64))
    feasible = []
    skipped = []
    for k in k_grid:
        if k > n_calib:
            skipped.append({"k": k, "reason": "k_exceeds_calibration_groups", "n_calib": n_calib})
        elif k > b:
            skipped.append({"k": k, "reason": "k_exceeds_budget_B", "B": b})
        else:
            feasible.append(k)
    n_source = int(config.get("n_source", 280))
    n_target = int(config.get("n_target", 400))
    return {
        "n_groups": n_groups,
        "calib_fraction": calib_fraction,
        "n_calib_groups": n_calib,
        "n_test_groups": n_test,
        "n_source": n_source,
        "n_target": n_target,
        "B": b,
        "requested_k": k_grid,
        "feasible_k": feasible,
        "skipped_k": skipped,
        "source_infeasible_when_k_equals_B": bool(b in k_grid or any(k == b for k in k_grid)),
        "note_k_equals_B": (
            "If k=B the protocol still forces all shots into the context, so no source "
            "slots remain. always_source is N/A; source-using methods must fall back."
        ),
        "backend_class": "engineering_not_tabpfn3",
    }


def expand_round2_jobs(
    config: dict[str, Any],
    *,
    seeds: list[int],
    mechanisms: list[str] | None = None,
    methods: list[str] | None = None,
    k_grid: list[int] | None = None,
    strengths: list[float] | None = None,
) -> list[dict[str, Any]]:
    feas = feasibility(config)
    mechanisms = list(mechanisms or config.get("mechanisms", ["control"]))
    methods = list(methods or config.get("methods", list(ROUND2_METHODS)))
    k_grid = list(k_grid or feas["feasible_k"])
    strengths = list(strengths or [float(config.get("strength", 1.0))])
    n = int(config.get("N", [200])[0] if isinstance(config.get("N"), list) else config.get("N", 200))
    b = int(feas["B"])
    jobs = []
    for mechanism in mechanisms:
        for strength in strengths:
            for seed in seeds:
                for method in methods:
                    for k in k_grid:
                        jobs.append(
                            {
                                "mechanism": mechanism,
                                "strength": float(strength),
                                "seed": int(seed),
                                "method": method,
                                "k": int(k),
                                "N": n,
                                "B": b,
                            }
                        )
    return jobs


def _run_one(job: dict[str, Any], config: dict[str, Any], output_dir: str, min_gap: float) -> dict[str, Any]:
    started = time.perf_counter()
    bundle = generate_mechanism_bundle(
        mechanism=str(job["mechanism"]),
        seed=int(job["seed"]),
        n_source=int(config.get("n_source", 280)),
        n_target=int(config.get("n_target", 400)),
        n_groups=int(config.get("n_groups", 200)),
        strength=float(job["strength"]),
    )
    feature_columns = list(bundle.feature_columns)
    assert_no_forbidden_model_features(feature_columns)
    assert_no_sealed_cells(bundle.source, context="round2 source")
    assert_no_sealed_cells(bundle.target, context="round2 target")
    source = exclude_shared_groups(bundle.source, bundle.target, group_col="target_locus_id", protocol="Q_rank")
    pool = sample_source_pool(source, int(job["N"]), seed=int(job["seed"]), label_col="editing_efficiency_fraction")
    split = grouped_nested_split(
        bundle.target,
        group_col="target_locus_id",
        seed=int(job["seed"]),
        calib_fraction=float(config.get("calib_fraction", 0.4)),
        max_k=max(1, int(job["k"])),
        k_grid=(0, int(job["k"])),
        protocol="Q_rank",
    )
    if int(job["k"]) not in split.nested_k_groups:
        return result_row(
            run_id=_run_id(job, "infeasible"),
            question="Q_rank",
            source_domains=["synthetic_source"],
            target_domain=f"synthetic:{job['mechanism']}",
            n_pool=int(len(pool)),
            budget=int(job["B"]),
            k=int(job["k"]),
            selection="policy_like",
            method=str(job["method"]),
            backend=str(config.get("backend", "extratrees")),
            backend_class="engineering_not_tabpfn3",
            seed=int(job["seed"]),
            n_eval=0,
            n_tasks=0,
            spearman=float("nan"),
            spearman_status="n_a",
            mae=float("nan"),
            n_constant_groups=0,
            transfer_value_mae=float("nan"),
            transfer_value_neg_spearman=float("nan"),
            elapsed_s=time.perf_counter() - started,
            synthetic=True,
            output_dir=output_dir,
            extra={"status": "infeasible_k_exceeds_calibration_groups", "split_role": job.get("split_role")},
        )
    shot_groups = split.nested_k_groups[int(job["k"])]
    shots = bundle.target.loc[mask_groups(bundle.target, "target_locus_id", shot_groups)]
    queries = bundle.target.loc[mask_groups(bundle.target, "target_locus_id", split.test_groups)]
    if int(job["k"]) > 0:
        shots = shots.groupby("target_locus_id", sort=False).head(1)
    prediction = predict_method_v2(
        source_x=pool[feature_columns].to_numpy(dtype=float),
        source_y=pool["editing_efficiency_fraction"].to_numpy(dtype=float),
        shot_x=shots[feature_columns].to_numpy(dtype=float),
        shot_y=shots["editing_efficiency_fraction"].to_numpy(dtype=float),
        query_x=queries[feature_columns].to_numpy(dtype=float),
        method=str(job["method"]),
        budget=int(job["B"]),
        seed=int(job["seed"]),
        backend=str(config.get("backend", "extratrees")),
        mix_weight=float(config.get("mix_weight", 0.5)),
        min_gap=float(min_gap),
        shot_groups=shots["target_locus_id"].astype(str).to_numpy(),
    )
    y_true = queries["editing_efficiency_fraction"].to_numpy(dtype=float)
    overall = spearman_safe(y_true, prediction.y_hat)
    grouped = group_ranking(y_true, prediction.y_hat, queries["target_locus_id"].astype(str))
    mae = mae_safe(y_true, prediction.y_hat)
    return result_row(
        run_id=_run_id(job),
        question="Q_rank",
        source_domains=["synthetic_source"],
        target_domain=f"synthetic:{job['mechanism']}",
        n_pool=int(len(pool)),
        budget=int(job["B"]),
        k=int(job["k"]),
        selection="policy_like",
        method=str(job["method"]),
        backend=str(config.get("backend", "extratrees")),
        backend_class="engineering_not_tabpfn3",
        seed=int(job["seed"]),
        n_eval=int(len(queries)),
        n_tasks=int(queries["target_locus_id"].nunique()),
        spearman=overall.value,
        spearman_status=overall.status,
        mae=mae,
        n_constant_groups=int(grouped["n_constant"]),
        transfer_value_mae=float("nan"),
        transfer_value_neg_spearman=float("nan"),
        elapsed_s=time.perf_counter() - started,
        synthetic=True,
        output_dir=output_dir,
        extra={
            "split_role": job.get("split_role"),
            "mechanism": job["mechanism"],
            "strength": job["strength"],
            "useful_source": job["mechanism"] in USEFUL_MECHANISMS,
            "conflict_source": job["mechanism"] in CONFLICT_MECHANISMS,
            "reliability": prediction.reliability.as_dict() if prediction.reliability else None,
            "method_audit": prediction.audit,
            "grouped": {key: grouped[key] for key in ("n_groups", "n_defined", "n_constant", "macro_spearman")},
            "min_gap_used": float(min_gap),
        },
    )


def _run_id(job: dict[str, Any], suffix: str | None = None) -> str:
    base = (
        f"{job['mechanism']}|m={job['method']}|k={job['k']}|s={job['seed']}|"
        f"str={job['strength']}|role={job.get('split_role', 'na')}"
    )
    return f"{base}|{suffix}" if suffix else base


def run_job_list(
    jobs: list[dict[str, Any]],
    config: dict[str, Any],
    destination: Path,
    *,
    min_gap: float,
) -> pd.DataFrame:
    rows = []
    for i, job in enumerate(jobs):
        row = _run_one(job, config, str(destination), min_gap)
        rows.append(row)
        if (i + 1) % 20 == 0 or i + 1 == len(jobs):
            print(f"  {destination.name}: {i + 1}/{len(jobs)}", flush=True)
    table = pd.DataFrame(rows)
    return table


def _metric_frame(table: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for rec in table.to_dict(orient="records"):
        extra = rec.get("extra") or {}
        if isinstance(extra, str):
            extra = json.loads(extra)
        audit = extra.get("method_audit") or {}
        selector = audit.get("selector") or {}
        rows.append(
            {
                "method": rec.get("method"),
                "seed": rec.get("seed"),
                "k": rec.get("k"),
                "spearman": rec.get("spearman"),
                "mae": rec.get("mae"),
                "mechanism": extra.get("mechanism"),
                "strength": extra.get("strength"),
                "split_role": extra.get("split_role"),
                "useful_source": extra.get("useful_source"),
                "conflict_source": extra.get("conflict_source"),
                "selected": selector.get("name"),
                "selector_status": selector.get("status"),
                "selector_risks": selector.get("risks"),
                "fallback": audit.get("fallback"),
            }
        )
    return pd.DataFrame(rows)


def two_d_scores(frame: pd.DataFrame) -> dict[str, Any]:
    """Retention / suppression versus always-source and always-target."""

    if frame.empty:
        return {}
    out: dict[str, Any] = {}
    for method, part in frame.groupby("method"):
        useful = part[part["useful_source"] == True]  # noqa: E712
        conflict = part[part["conflict_source"] == True]  # noqa: E712
        source = frame[frame["method"] == "always_source"]
        target = frame[frame["method"] == "always_target"]
        merged_u = useful.merge(
            source[["seed", "k", "mechanism", "strength", "mae", "spearman"]],
            on=["seed", "k", "mechanism", "strength"],
            how="left",
            suffixes=("", "_src"),
        )
        merged_c = conflict.merge(
            target[["seed", "k", "mechanism", "strength", "mae", "spearman"]],
            on=["seed", "k", "mechanism", "strength"],
            how="left",
            suffixes=("", "_tgt"),
        )
        loss_vs_source = (merged_u["mae"] - merged_u["mae_src"]).to_numpy(dtype=float)
        loss_vs_target = (merged_c["mae"] - merged_c["mae_tgt"]).to_numpy(dtype=float)
        finite_u = np.isfinite(loss_vs_source)
        finite_c = np.isfinite(loss_vs_target)
        out[str(method)] = {
            "n_useful": int(len(merged_u)),
            "n_useful_finite": int(finite_u.sum()),
            "n_conflict": int(len(merged_c)),
            "n_conflict_finite": int(finite_c.sum()),
            "retention_rate": float(np.mean(loss_vs_source[finite_u] <= 0.02)) if finite_u.any() else float("nan"),
            "mean_mae_loss_vs_always_source_on_useful": float(np.nanmean(loss_vs_source))
            if finite_u.any()
            else float("nan"),
            "suppression_rate": float(np.mean(loss_vs_target[finite_c] <= 0.02)) if finite_c.any() else float("nan"),
            "mean_mae_loss_vs_always_target_on_conflict": float(np.nanmean(loss_vs_target))
            if finite_c.any()
            else float("nan"),
            "mean_spearman_useful": float(np.nanmean(useful["spearman"].to_numpy(dtype=float)))
            if len(useful)
            else float("nan"),
            "mean_spearman_conflict": float(np.nanmean(conflict["spearman"].to_numpy(dtype=float)))
            if len(conflict)
            else float("nan"),
            "note": "Rates use only jobs where both the method and the baseline produced finite MAE.",
        }
    return out


def choose_min_gap(dev_table: pd.DataFrame) -> dict[str, Any]:
    """Pick min_gap on development seeds only, using stored shot-CV risks."""

    metrics = _metric_frame(dev_table)
    risk_jobs = metrics[metrics["method"] == "risk_compare"]
    scored = []
    for gap in MIN_GAP_GRID:
        replay_rows = []
        for rec in risk_jobs.to_dict(orient="records"):
            risks = rec.get("selector_risks") or {}
            decision = simulate_decision(risks, min_gap=float(gap))
            replay_rows.append({**rec, "selected_replay": decision.name, "status_replay": decision.status})
        replay = pd.DataFrame(replay_rows)
        # Cannot reconstruct query MAE from risks alone. Use dest risk_compare
        # jobs already scored at the run min_gap, and prefer the gap whose
        # uncertain rate is moderate while dest 2D score of the actual method
        # is computed below from the run itself.
        uncertain = float((replay["status_replay"] == "uncertain").mean()) if len(replay) else 1.0
        scored.append({"min_gap": float(gap), "uncertain_rate_on_dev": uncertain, "n": int(len(replay))})
    # Primary selection uses actual dest query 2D scores from the run
    # (min_gap used during dest = 0.0). We then choose the smallest gap
    # whose uncertain rate is at least 0.10 if dest risk_compare already
    # over-keeps source, else 0.0. This is recorded, not hidden.
    two_d = two_d_scores(metrics)
    rc = two_d.get("risk_compare", {})
    keep_loss = rc.get("mean_mae_loss_vs_always_source_on_useful", 0.0) or 0.0
    conflict_loss = rc.get("mean_mae_loss_vs_always_target_on_conflict", 0.0) or 0.0
    chosen = 0.0
    if conflict_loss > 0.02 and keep_loss <= 0.02:
        chosen = 0.02
    if conflict_loss > 0.05:
        chosen = 0.05
    return {
        "grid": scored,
        "chosen_min_gap": float(chosen),
        "dev_two_d": two_d,
        "rule": (
            "Development seeds only. Start at 0.0; raise to 0.02 if conflict loss>0.02 "
            "while useful source is retained; raise to 0.05 if conflict loss>0.05. "
            "Never chosen on evaluation seeds."
        ),
    }


def attach_baseline_values(table: pd.DataFrame) -> pd.DataFrame:
    metrics = _metric_frame(table)
    source = metrics[metrics["method"] == "always_source"][
        ["seed", "k", "mechanism", "strength", "mae", "spearman"]
    ].rename(columns={"mae": "always_source_mae", "spearman": "always_source_spearman"})
    target = metrics[metrics["method"] == "always_target"][
        ["seed", "k", "mechanism", "strength", "mae", "spearman"]
    ].rename(columns={"mae": "always_target_mae", "spearman": "always_target_spearman"})
    keys = ["seed", "k", "mechanism", "strength"]
    merged = metrics.merge(source, on=keys, how="left").merge(target, on=keys, how="left")
    merged["mae_loss_vs_source"] = merged["mae"] - merged["always_source_mae"]
    merged["mae_loss_vs_target"] = merged["mae"] - merged["always_target_mae"]
    merged["V_mae_vs_target"] = merged["always_target_mae"] - merged["mae"]
    return merged


def run_round2_mechanisms(
    config_path: str | Path,
    output_dir: str | Path | None = None,
    *,
    include_strength_sweep: bool = True,
) -> dict[str, Any]:
    config = load_round2_config(config_path)
    destination = Path(output_dir) if output_dir else experiment_path("runs", "round2_mechanisms")
    if destination.resolve() == experiment_path("runs", "mechanism_stress_v2").resolve():
        raise ValueError("refusing to overwrite Round-1 mechanism_stress_v2")
    destination.mkdir(parents=True, exist_ok=True)
    feas = feasibility(config)
    (destination / "feasibility.json").write_text(json.dumps(feas, indent=2) + "\n", encoding="utf-8")
    write_run_record(
        destination / "run_record.json",
        {"task": "round2_r2_seed_split_mechanisms", "feasibility": feas},
    )
    if not feas["feasible_k"]:
        raise RuntimeError(f"no feasible k: {feas}")

    dev_seeds = [int(s) for s in config.get("dev_seeds", [0, 1, 2])]
    eval_seeds = [int(s) for s in config.get("eval_seeds", [3, 4, 5])]
    overlap = set(dev_seeds) & set(eval_seeds)
    if overlap:
        raise ValueError(f"dev/eval seed overlap: {overlap}")

    dev_jobs = expand_round2_jobs(config, seeds=dev_seeds)
    for job in dev_jobs:
        job["split_role"] = "dev"
    print(f"R2 dev jobs: {len(dev_jobs)} k={feas['feasible_k']}", flush=True)
    dev_table = run_job_list(dev_jobs, config, destination, min_gap=0.0)
    dev_table.to_csv(destination / "dev_results.csv", index=False)
    choice = choose_min_gap(dev_table)
    (destination / "min_gap_selection.json").write_text(json.dumps(choice, indent=2) + "\n", encoding="utf-8")
    chosen_gap = float(choice["chosen_min_gap"])

    eval_jobs = expand_round2_jobs(config, seeds=eval_seeds)
    for job in eval_jobs:
        job["split_role"] = "eval"
    print(f"R2 eval jobs: {len(eval_jobs)} min_gap={chosen_gap}", flush=True)
    eval_table = run_job_list(eval_jobs, config, destination, min_gap=chosen_gap)
    eval_table.to_csv(destination / "eval_results.csv", index=False)

    sweep_table = pd.DataFrame()
    if include_strength_sweep:
        sweep_cfg = config.get("strength_sweep") or {}
        sweep_jobs = expand_round2_jobs(
            config,
            seeds=[int(s) for s in sweep_cfg.get("seeds", eval_seeds)],
            mechanisms=list(sweep_cfg.get("mechanisms", ["local_reversal", "support_gap"])),
            methods=list(sweep_cfg.get("methods", ["always_source", "always_target", "reliability_v2", "risk_compare"])),
            k_grid=[int(k) for k in sweep_cfg.get("k", [4, 16]) if int(k) in feas["feasible_k"]],
            strengths=[float(s) for s in sweep_cfg.get("strengths", [0.5, 2.0])],
        )
        for job in sweep_jobs:
            job["split_role"] = "strength_eval"
        print(f"R2 strength-sweep jobs: {len(sweep_jobs)}", flush=True)
        if sweep_jobs:
            sweep_table = run_job_list(sweep_jobs, config, destination, min_gap=chosen_gap)
            sweep_table.to_csv(destination / "strength_sweep_results.csv", index=False)

    combined = pd.concat([dev_table, eval_table] + ([sweep_table] if len(sweep_table) else []), ignore_index=True)
    combined.to_csv(destination / "results.csv", index=False)
    scored = attach_baseline_values(combined)
    scored.to_csv(destination / "scored.csv", index=False)
    payload = {
        "output_dir": str(destination),
        "feasibility": feas,
        "dev_seeds": dev_seeds,
        "eval_seeds": eval_seeds,
        "n_dev_jobs": int(len(dev_jobs)),
        "n_eval_jobs": int(len(eval_jobs)),
        "n_sweep_jobs": int(len(sweep_table)),
        "min_gap_selection": choice,
        "dev_two_d": two_d_scores(_metric_frame(dev_table)),
        "eval_two_d": two_d_scores(_metric_frame(eval_table)),
        "eval_two_d_k4_16": two_d_scores(_metric_frame(eval_table[eval_table["k"].isin([4, 16])])),
        "backend_class": "engineering_not_tabpfn3",
        "not_biological_evidence": True,
        "round1_dirs_preserved": [
            str(experiment_path("runs", "mechanism_stress")),
            str(experiment_path("runs", "mechanism_stress_v2")),
        ],
    }
    (destination / "summary.json").write_text(json.dumps(payload, indent=2, default=_jsonable) + "\n", encoding="utf-8")
    return payload


def _jsonable(value: Any) -> Any:
    if isinstance(value, (np.floating, np.integer)):
        return value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, Path):
        return str(value)
    raise TypeError(type(value))
