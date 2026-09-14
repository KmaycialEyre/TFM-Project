from __future__ import annotations

import json
import time
from pathlib import Path
from typing import Any, Iterable

import numpy as np
import pandas as pd
import yaml

from .dld1 import assert_no_sealed_cells
from .features import assert_no_forbidden_model_features
from .gitmeta import write_run_record
from .methods import ABLATIONS, predict_method
from .metrics import group_ranking, mae_safe, spearman_safe, transfer_value
from .paths import experiment_path
from .schema import result_row
from .splits import exclude_shared_groups, grouped_nested_split, mask_groups, sample_source_pool
from .synthetic import generate_mechanism_bundle


def load_runner_config(path: str | Path) -> dict[str, Any]:
    return yaml.safe_load(Path(path).read_text(encoding="utf-8"))


def expand_matrix(config: dict[str, Any]) -> list[dict[str, Any]]:
    """Expand a small configured matrix. N-vary and B-vary are separate axes."""

    jobs: list[dict[str, Any]] = []
    seeds = list(config.get("seeds", [42]))
    methods = list(config.get("methods", ["full", "target_only"]))
    selections = list(config.get("selections", ["policy_like"]))
    k_grid = list(config.get("k", [0, 4, 16]))
    n_grid = list(config.get("N", [128]))
    b_grid = list(config.get("B", [32]))
    mode = str(config.get("vary", "paired"))
    if mode == "fixed_N_vary_B":
        pairs = [(n_grid[0], b) for b in b_grid]
    elif mode == "fixed_B_vary_N":
        pairs = [(n, b_grid[0]) for n in n_grid]
    else:
        # Default: zip-like small matrix, not a Cartesian bomb.
        pairs = []
        for n in n_grid:
            for b in b_grid:
                if int(b) <= int(n) + max(k_grid):
                    pairs.append((int(n), int(b)))
                    break
            else:
                pairs.append((int(n), int(b_grid[0])))
        extra_b = [(n_grid[0], int(b)) for b in b_grid]
        pairs = list(dict.fromkeys([*pairs, *extra_b]))

    sources = list(config.get("source_compositions", [{"name": "single", "sources": ["synthetic_source"]}]))
    for seed in seeds:
        for method in methods:
            for selection in selections:
                if method == "target_only" and selection not in {"target_only", "policy_like"}:
                    continue
                for n, b in pairs:
                    for k in k_grid:
                        if method == "target_only" and int(k) == 0:
                            jobs.append(
                                {
                                    "seed": int(seed),
                                    "method": method,
                                    "selection": "target_only",
                                    "N": int(n),
                                    "B": int(b),
                                    "k": 0,
                                    "composition": sources[0],
                                }
                            )
                            continue
                        if int(k) > int(b):
                            continue
                        jobs.append(
                            {
                                "seed": int(seed),
                                "method": method,
                                "selection": "target_only" if method == "target_only" else selection,
                                "N": int(n),
                                "B": int(b),
                                "k": int(k),
                                "composition": sources[0],
                            }
                        )
    return jobs


def run_synthetic_pilot(config_path: str | Path, output_dir: str | Path | None = None) -> dict[str, Any]:
    config = load_runner_config(config_path)
    destination = Path(output_dir) if output_dir else experiment_path("runs", str(config.get("run_name", "pilot")))
    destination.mkdir(parents=True, exist_ok=True)
    write_run_record(destination / "run_record.json", {"config": str(config_path)})
    jobs = expand_matrix(config)
    rows: list[dict[str, Any]] = []
    mechanism = str(config.get("mechanism", "control"))
    feature_columns = None
    for job in jobs:
        bundle = generate_mechanism_bundle(
            mechanism=mechanism,
            seed=int(config.get("data_seed", 7)),
            n_source=int(config.get("n_source", 240)),
            n_target=int(config.get("n_target", 180)),
            n_groups=int(config.get("n_groups", 80)),
            strength=float(config.get("strength", 1.0)),
        )
        feature_columns = list(bundle.feature_columns)
        assert_no_forbidden_model_features(feature_columns)
        assert_no_sealed_cells(bundle.source, context="synthetic source")
        assert_no_sealed_cells(bundle.target, context="synthetic target")
        row = _run_one(
            source=bundle.source,
            target=bundle.target,
            feature_columns=feature_columns,
            job=job,
            question="Q_rank",
            protocol="Q_rank",
            synthetic=True,
            target_domain=f"synthetic:{mechanism}",
            source_domains=[str(job["composition"]["name"])],
            backend=str(config.get("backend", "extratrees")),
            output_dir=str(destination),
        )
        rows.append(row)
    table = pd.DataFrame(rows)
    table_path = destination / "results.csv"
    table.to_csv(table_path, index=False)
    (destination / "results.json").write_text(
        json.dumps(rows, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (destination / "jobs.json").write_text(json.dumps(jobs, indent=2) + "\n", encoding="utf-8")
    return {
        "output_dir": str(destination),
        "n_jobs": len(jobs),
        "results_csv": str(table_path),
        "synthetic": True,
        "backend_class": "engineering_not_tabpfn3",
        "mechanism": mechanism,
    }


def _run_one(
    *,
    source: pd.DataFrame,
    target: pd.DataFrame,
    feature_columns: list[str],
    job: dict[str, Any],
    question: str,
    protocol: str,
    synthetic: bool,
    target_domain: str,
    source_domains: list[str],
    backend: str,
    output_dir: str,
) -> dict[str, Any]:
    started = time.perf_counter()
    source = exclude_shared_groups(source, target, group_col="target_locus_id", protocol=protocol)
    pool = sample_source_pool(
        source,
        int(job["N"]),
        seed=int(job["seed"]),
        label_col="editing_efficiency_fraction",
        balanced=job["selection"] == "balanced",
    )
    split = grouped_nested_split(
        target,
        group_col="target_locus_id",
        seed=int(job["seed"]),
        max_k=max(1, int(job["k"])),
        k_grid=(0, int(job["k"])) if job["k"] else (0,),
        protocol=protocol,
    )
    if int(job["k"]) > 0 and int(job["k"]) not in split.nested_k_groups:
        return result_row(
            run_id=f"{target_domain}|m={job['method']}|N={job['N']}|B={job['B']}|k={job['k']}|s={job['seed']}|infeasible",
            question=question,
            source_domains=source_domains,
            target_domain=target_domain,
            n_pool=int(len(source)),
            budget=int(job["B"]),
            k=int(job["k"]),
            selection=str(job["selection"]),
            method=str(job["method"]),
            backend=backend,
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
            synthetic=synthetic,
            output_dir=output_dir,
            extra={
                "status": "infeasible_k_exceeds_calibration_groups",
                "n_calib_groups": len(split.calib_groups),
            },
        )
    shot_groups = split.nested_k_groups.get(int(job["k"]), tuple())
    shots = target.loc[mask_groups(target, "target_locus_id", shot_groups)]
    queries = target.loc[mask_groups(target, "target_locus_id", split.test_groups)]
    if int(job["k"]) > 0:
        # One labeled row per selected group keeps nested k comparable.
        shots = shots.groupby("target_locus_id", sort=False).head(1)

    prediction = predict_method(
        source_x=pool[feature_columns].to_numpy(dtype=float),
        source_y=pool["editing_efficiency_fraction"].to_numpy(dtype=float),
        shot_x=shots[feature_columns].to_numpy(dtype=float),
        shot_y=shots["editing_efficiency_fraction"].to_numpy(dtype=float),
        query_x=queries[feature_columns].to_numpy(dtype=float),
        method=str(job["method"]),
        budget=int(job["B"]),
        seed=int(job["seed"]),
        backend=backend,
        source_pool_n=None,
    )
    y_true = queries["editing_efficiency_fraction"].to_numpy(dtype=float)
    overall = spearman_safe(y_true, prediction.y_hat)
    grouped = group_ranking(y_true, prediction.y_hat, queries["target_locus_id"].astype(str))
    mae = mae_safe(y_true, prediction.y_hat)

    target_only_mae = float("nan")
    target_only_neg_rho = float("nan")
    if job["method"] != "target_only" and int(job["k"]) >= 2:
        baseline = predict_method(
            source_x=pool[feature_columns].to_numpy(dtype=float),
            source_y=pool["editing_efficiency_fraction"].to_numpy(dtype=float),
            shot_x=shots[feature_columns].to_numpy(dtype=float),
            shot_y=shots["editing_efficiency_fraction"].to_numpy(dtype=float),
            query_x=queries[feature_columns].to_numpy(dtype=float),
            method="target_only",
            budget=int(job["B"]),
            seed=int(job["seed"]),
            backend=backend,
        )
        target_only_mae = mae_safe(y_true, baseline.y_hat)
        base_rho = spearman_safe(y_true, baseline.y_hat)
        target_only_neg_rho = -base_rho.value if base_rho.status == "ok" else float("nan")

    elapsed = time.perf_counter() - started
    run_id = (
        f"{target_domain}|m={job['method']}|N={job['N']}|B={job['B']}|k={job['k']}|s={job['seed']}"
    )
    extra = {
        "reliability": prediction.reliability.as_dict() if prediction.reliability else None,
        "method_audit": prediction.audit,
        "selection_audit": prediction.selection.audit if prediction.selection else None,
        "grouped": {k: grouped[k] for k in ("n_groups", "n_defined", "n_constant", "macro_spearman")},
    }
    return result_row(
        run_id=run_id,
        question=question,
        source_domains=source_domains,
        target_domain=target_domain,
        n_pool=int(len(pool)),
        budget=int(job["B"]),
        k=int(job["k"]),
        selection=str(job["selection"]),
        method=str(job["method"]),
        backend=backend,
        backend_class=prediction.backend_class,
        seed=int(job["seed"]),
        n_eval=int(len(queries)),
        n_tasks=int(queries["target_locus_id"].nunique()),
        spearman=overall.value,
        spearman_status=overall.status,
        mae=mae,
        n_constant_groups=int(grouped["n_constant"]),
        transfer_value_mae=transfer_value(target_only_mae, mae),
        transfer_value_neg_spearman=transfer_value(
            target_only_neg_rho,
            -overall.value if overall.status == "ok" else float("nan"),
        ),
        elapsed_s=elapsed,
        synthetic=synthetic,
        output_dir=output_dir,
        extra=extra,
    )


def estimate_resources(config_path: str | Path) -> dict[str, Any]:
    config = load_runner_config(config_path)
    jobs = expand_matrix(config)
    seconds_each = float(config.get("seconds_per_job_estimate", 0.4))
    return {
        "n_jobs": len(jobs),
        "estimated_seconds": seconds_each * len(jobs),
        "cartesian_avoided": True,
        "vary": config.get("vary", "paired"),
        "methods": config.get("methods"),
        "N": config.get("N"),
        "B": config.get("B"),
        "k": config.get("k"),
        "note": "N-vary and B-vary must be interpreted separately; old 1000 vs 8023 is not a pure retrieval ablation.",
    }


def available_methods() -> Iterable[str]:
    return ABLATIONS
