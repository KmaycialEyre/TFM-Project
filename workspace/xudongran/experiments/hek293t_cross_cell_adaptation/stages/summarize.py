"""Final-label-only evaluation, per-cell summaries, and Bark metrics."""

from __future__ import annotations

import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.notifications import notify
from pipeline.schema import GROUP_ID, ROW_ID
from pipeline.state import UnitLock, UnitState


def prediction_path(config: ExperimentConfig, model: str, cell: str, seed: int) -> Path:
    if model.startswith("tabpfn3_"):
        return config.run_root / "predictions" / model / cell / f"seed_{seed}" / "predictions.parquet"
    return config.run_root / "predictions" / model / cell / f"seed_{seed}.parquet"


def enabled_models(config: ExperimentConfig) -> list[str]:
    conventional = [name for name, spec in config.models.items() if bool(spec.get("enabled", False))]
    per_query = config.experiment["tfm"].get("per_query", {})
    per_query_budget = int(
        per_query.get("context_budget", config.experiment["tfm"]["context_budget"])
    )
    per_query_model = f"tabpfn3_policy_per_query_ctx{per_query_budget}"
    policy_model = (
        per_query_model
        if bool(per_query.get("enabled", False))
        and bool(per_query.get("replace_shared_policy", False))
        else "tabpfn3_policy"
    )
    models = [*conventional, "tabpfn3_random", policy_model]
    if bool(per_query.get("enabled", False)) and not bool(
        per_query.get("replace_shared_policy", False)
    ):
        models.append(per_query_model)
    return models


def summarize(
    config: ExperimentConfig,
    *,
    allow_partial: bool = False,
    send_final_bark: bool = False,
    force: bool = False,
) -> dict[str, Any]:
    models = enabled_models(config)
    cells = list(map(str, config.experiment["data"]["target_cells"]))
    seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    existing = {
        (model, cell, seed): prediction_path(config, model, cell, seed)
        for model in models
        for cell in cells
        for seed in seeds
    }
    missing = [str(path) for path in existing.values() if not path.is_file()]
    if missing and not allow_partial:
        raise FileNotFoundError(
            f"cannot create final summary; {len(missing)} prediction files are missing, first={missing[:3]}"
        )
    signature = stable_hash(
        {
            "models": models,
            "cells": cells,
            "seeds": seeds,
            "available": sorted(str(path) for path in existing.values() if path.is_file()),
        }
    )
    suffix = "partial" if missing else "final"
    root = config.run_root / "results"
    summary_path = root / f"summary_{suffix}.json"
    state = UnitState(config.run_root, f"summarize/{suffix}")
    if not force and state.is_complete(signature, [summary_path]):
        return read_json(summary_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            data = ExperimentData.load(config)
            source_loci = set(data.source()[GROUP_ID].astype(str))
            rows: list[dict[str, Any]] = []
            for (model, cell, seed), path in existing.items():
                if not path.is_file():
                    continue
                truth = data.target(cell, seed, "test")
                prediction = pd.read_parquet(path)
                if prediction[ROW_ID].duplicated().any():
                    raise RuntimeError(f"duplicate prediction IDs: {path}")
                indexed = prediction.set_index(ROW_ID)
                expected = truth[ROW_ID].astype(str)
                if set(indexed.index.astype(str)) != set(expected):
                    raise RuntimeError(f"prediction IDs differ from frozen test split: {path}")
                values = indexed.loc[expected, "prediction"].to_numpy(dtype=np.float64)
                metrics = regression_metrics(data.labels(truth), values)
                row = {"model": model, "cell": cell, "seed": seed, **metrics}
                for label, mask in (
                    ("seen_in_hek293t", truth[GROUP_ID].astype(str).isin(source_loci).to_numpy()),
                    ("unseen_in_hek293t", ~truth[GROUP_ID].astype(str).isin(source_loci).to_numpy()),
                ):
                    if int(mask.sum()) >= 2:
                        subset = regression_metrics(data.labels(truth)[mask], values[mask])
                        for key, value in subset.items():
                            row[f"{label}_{key}"] = value
                rows.append(row)
            per_run = pd.DataFrame(rows).sort_values(["model", "cell", "seed"])
            atomic_parquet(per_run, root / f"per_run_metrics_{suffix}.parquet")
            per_cell = (
                per_run.groupby(["model", "cell"], as_index=False)[["spearman", "pearson", "mae", "rmse"]]
                .mean()
            )
            per_cell_counts = per_run.groupby(["model", "cell"]).size()
            per_cell_spread = per_run.groupby(["model", "cell"])[
                ["spearman", "pearson", "mae", "rmse"]
            ].std()
            indexed_per_cell = per_cell.set_index(["model", "cell"])
            indexed_per_cell["seed_count"] = per_cell_counts
            for metric in ("spearman", "pearson", "mae", "rmse"):
                standard_deviation = per_cell_spread[metric]
                indexed_per_cell[f"{metric}_std"] = standard_deviation
                indexed_per_cell[f"{metric}_ci95"] = (
                    1.96 * standard_deviation / np.sqrt(per_cell_counts)
                )
            per_cell = indexed_per_cell.reset_index()
            atomic_parquet(per_cell, root / f"per_cell_metrics_{suffix}.parquet")
            primary = per_cell.loc[~per_cell.cell.eq("HepG2")]
            ranking = (
                primary.groupby("model", as_index=False)[["spearman", "pearson", "mae", "rmse"]]
                .mean()
                .sort_values("spearman", ascending=False)
            )
            atomic_parquet(ranking, root / f"ranking_{suffix}.parquet")
            hepg2 = per_cell.loc[per_cell.cell.eq("HepG2")].set_index("model")
            failed_units = []
            for path in (config.run_root / "states").glob("*.json"):
                value = read_json(path)
                if value.get("status") == "failed":
                    failed_units.append(value.get("unit_id", path.stem))
            experiment_state_path = config.run_root / "runtime" / "experiment.json"
            experiment_state = (
                read_json(experiment_state_path) if experiment_state_path.is_file() else {}
            )
            total_elapsed = (
                time.time() - float(experiment_state["started_at_unix"])
                if "started_at_unix" in experiment_state
                else None
            )
            summary = {
                "format": "xudongran.hek293t_cross_cell_results.v1",
                "complete": not missing,
                "available_runs": len(per_run),
                "expected_runs": len(existing),
                "missing_runs": len(missing),
                "failed_units": failed_units,
                "total_elapsed_seconds": total_elapsed,
                "missing_preview": missing[:20],
                "ranking": ranking.to_dict(orient="records"),
                "hepg2": hepg2.reset_index().to_dict(orient="records"),
                "elapsed_seconds": time.perf_counter() - started,
                "per_run_path": str(root / f"per_run_metrics_{suffix}.parquet"),
                "per_cell_path": str(root / f"per_cell_metrics_{suffix}.parquet"),
                "ranking_path": str(root / f"ranking_{suffix}.parquet"),
            }
            atomic_json(summary_path, summary)
            state.complete(outputs={"summary": str(summary_path)}, metrics={"available": len(per_run), "missing": len(missing)})
            if send_final_bark and not missing:
                lines = [
                    f"{row.model}: Spearman={row.spearman:.4f}, Pearson={row.pearson:.4f}, MAE={row.mae:.4f}, RMSE={row.rmse:.4f}"
                    for row in ranking.itertuples()
                ]
                notify(
                    config.run_root,
                    "experiment_completed",
                    "HEK293T跨细胞实验完成",
                    f"runs={len(per_run)}/{len(existing)}; failed_units={len(failed_units)}; elapsed_hours={(total_elapsed or 0) / 3600:.2f}; "
                    + " | ".join(lines)
                    + f"; report={summary_path}",
                    metadata=summary,
                )
            return summary
        except BaseException as error:
            state.fail(error)
            raise
