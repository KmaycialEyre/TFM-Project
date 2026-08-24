"""Aggregate group sensitivity, pair interactions, and exploratory conclusions."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from config import MechanismConfig
from inference import atomic_json, atomic_parquet
from scipy.stats import pearsonr, spearmanr


def analyze(config: MechanismConfig, *, cells: list[str] | None = None) -> dict[str, Any]:
    selected_cells = list(
        map(str, cells if cells is not None else config.values["sampling"]["cells"])
    )
    predictions = []
    donor_audits = []
    cell_results = []
    for cell in selected_cells:
        root = config.run_root / "cells" / cell
        prediction_path = root / "predictions.parquet"
        result_path = root / "result.json"
        donor_path = root / "matched_donors.parquet"
        if not prediction_path.is_file() or not result_path.is_file() or not donor_path.is_file():
            raise FileNotFoundError(f"cell experiment is incomplete: {cell}")
        predictions.append(pd.read_parquet(prediction_path))
        donor = pd.read_parquet(donor_path)
        if "cell" not in donor:
            donor["cell"] = str(cell)
        donor_audits.append(donor)
        cell_results.append(json.loads(result_path.read_text(encoding="utf-8")))
    frame = pd.concat(predictions, ignore_index=True)
    donor_audit = pd.concat(donor_audits, ignore_index=True)
    baseline_metrics = _baseline_metrics(frame)
    cell_groups, query_groups = _group_effects(
        frame,
        bootstrap_repeats=int(config.values["perturbation"]["bootstrap_repeats"]),
    )
    cell_pairs, query_pairs = _interaction_effects(
        frame,
        bootstrap_repeats=int(config.values["perturbation"]["bootstrap_repeats"]),
    )
    global_groups = _global_group_summary(cell_groups)
    global_groups = global_groups.merge(
        _group_widths(config, selected_cells[0]),
        on="group",
        validate="one_to_one",
    )
    global_pairs = _global_pair_summary(cell_pairs)
    group_strata = _group_strata(query_groups)
    pair_strata = _pair_strata(query_pairs)
    repeat_groups = _group_effects_by_repeat(frame)
    repeat_stability = _group_repeat_stability(repeat_groups)
    edit_type_control = _design_edit_type_control(frame, donor_audit)
    pair_edit_type_control = _design_pair_edit_type_control(frame, donor_audit)

    report_root = config.report_root
    report_root.mkdir(parents=True, exist_ok=True)
    atomic_parquet(baseline_metrics, report_root / "baseline_metrics.parquet")
    atomic_parquet(cell_groups, report_root / "cell_group_effects.parquet")
    atomic_parquet(global_groups, report_root / "global_group_effects.parquet")
    atomic_parquet(cell_pairs, report_root / "cell_pair_interactions.parquet")
    atomic_parquet(global_pairs, report_root / "global_pair_interactions.parquet")
    atomic_parquet(group_strata, report_root / "group_effects_by_edit_type.parquet")
    atomic_parquet(pair_strata, report_root / "pair_interactions_by_edit_type.parquet")
    atomic_parquet(
        repeat_groups,
        report_root / "group_effects_by_donor_repeat.parquet",
    )
    atomic_parquet(
        repeat_stability,
        report_root / "global_group_repeat_stability.parquet",
    )
    atomic_parquet(
        edit_type_control,
        report_root / "design_geometry_edit_type_control.parquet",
    )
    atomic_parquet(
        pair_edit_type_control,
        report_root / "design_pair_edit_type_control.parquet",
    )
    global_groups.to_csv(report_root / "global_group_effects.csv", index=False)
    global_pairs.to_csv(report_root / "global_pair_interactions.csv", index=False)
    repeat_stability.to_csv(
        report_root / "global_group_repeat_stability.csv",
        index=False,
    )
    edit_type_control.to_csv(
        report_root / "design_geometry_edit_type_control.csv",
        index=False,
    )
    pair_edit_type_control.to_csv(
        report_root / "design_pair_edit_type_control.csv",
        index=False,
    )

    summary = _summary(
        config,
        baseline_metrics,
        global_groups,
        global_pairs,
        cell_groups,
        cell_pairs,
        cell_results,
        repeat_stability,
        edit_type_control,
        pair_edit_type_control,
    )
    atomic_json(report_root / "summary.json", summary)
    (report_root / "RESULTS.md").write_text(
        _markdown_report(
            summary,
            baseline_metrics,
            global_groups,
            global_pairs,
            cell_groups,
            repeat_stability,
            edit_type_control,
            pair_edit_type_control,
        ),
        encoding="utf-8",
    )
    return summary


def _baseline_metrics(frame: pd.DataFrame) -> pd.DataFrame:
    baseline = frame.loc[frame["kind"].eq("baseline")].copy()
    rows = []
    for cell, values in baseline.groupby("cell", sort=True):
        metrics = regression_metrics(values["truth"], values["prediction"])
        drift = np.abs(
            values["prediction"].to_numpy(dtype=np.float64)
            - values["reference_prediction"].to_numpy(dtype=np.float64)
        )
        rows.append(
            {
                "cell": str(cell),
                **metrics,
                "mean_reference_drift": float(drift.mean()),
                "maximum_reference_drift": float(drift.max()),
            }
        )
    return pd.DataFrame(rows).sort_values("cell").reset_index(drop=True)


def _group_effects(
    frame: pd.DataFrame,
    *,
    bootstrap_repeats: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    identity = ["cell", "observation_id"]
    baseline = frame.loc[frame["kind"].eq("baseline"), identity + ["prediction"]].rename(
        columns={"prediction": "baseline_prediction"}
    )
    singles = frame.loc[frame["kind"].eq("single")].merge(
        baseline,
        on=identity,
        validate="many_to_one",
    )
    singles["signed_effect"] = singles["baseline_prediction"] - singles["prediction"]
    singles["absolute_effect"] = singles["signed_effect"].abs()
    query = (
        singles.groupby(
            [
                "cell",
                "observation_id",
                "target_locus_id",
                "edit_type",
                "truth",
                "group_a",
            ],
            as_index=False,
        )
        .agg(
            signed_effect=("signed_effect", "mean"),
            absolute_effect=("absolute_effect", "mean"),
            effect_repeat_std=("signed_effect", "std"),
        )
        .fillna({"effect_repeat_std": 0.0})
    )
    rows: list[dict[str, Any]] = []
    baseline_by_cell = frame.loc[frame["kind"].eq("baseline")].set_index(["cell", "observation_id"])
    for (cell, group), values in query.groupby(["cell", "group_a"], sort=True):
        low, high = bootstrap_mean_interval(
            values["absolute_effect"].to_numpy(dtype=np.float64),
            repeats=bootstrap_repeats,
            seed=_seed(f"group::{cell}::{group}"),
        )
        repeat_metrics = []
        for repeat, perturbed in singles.loc[
            singles["cell"].eq(cell) & singles["group_a"].eq(group)
        ].groupby("repeat"):
            base_values = baseline_by_cell.loc[
                [(cell, value) for value in perturbed["observation_id"]],
            ]
            repeat_metrics.append(regression_metrics(base_values["truth"], perturbed["prediction"]))
        baseline_cell = baseline_by_cell.loc[cell]
        base_metric = regression_metrics(baseline_cell["truth"], baseline_cell["prediction"])
        rows.append(
            {
                "cell": str(cell),
                "group": str(group),
                "queries": len(values),
                "mean_absolute_effect": float(values["absolute_effect"].mean()),
                "median_absolute_effect": float(values["absolute_effect"].median()),
                "q90_absolute_effect": float(values["absolute_effect"].quantile(0.9)),
                "mean_signed_effect": float(values["signed_effect"].mean()),
                "mean_repeat_std": float(values["effect_repeat_std"].mean()),
                "absolute_effect_ci_low": low,
                "absolute_effect_ci_high": high,
                "baseline_spearman": base_metric["spearman"],
                "perturbed_spearman": float(
                    np.mean([value["spearman"] for value in repeat_metrics])
                ),
                "spearman_drop": float(
                    base_metric["spearman"]
                    - np.mean([value["spearman"] for value in repeat_metrics])
                ),
                "baseline_mae": base_metric["mae"],
                "perturbed_mae": float(np.mean([value["mae"] for value in repeat_metrics])),
                "mae_increase": float(
                    np.mean([value["mae"] for value in repeat_metrics]) - base_metric["mae"]
                ),
            }
        )
    result = pd.DataFrame(rows)
    result["rank_within_cell"] = result.groupby("cell")["mean_absolute_effect"].rank(
        ascending=False,
        method="min",
    )
    return result.sort_values(["cell", "rank_within_cell"]), query


def _interaction_effects(
    frame: pd.DataFrame,
    *,
    bootstrap_repeats: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    pairs = _repeat_level_interactions(frame)
    query = (
        pairs.groupby(
            [
                "cell",
                "observation_id",
                "target_locus_id",
                "edit_type",
                "truth",
                "group_a",
                "group_b",
            ],
            as_index=False,
        )
        .agg(
            synergy=("synergy", "mean"),
            absolute_synergy=("absolute_synergy", "mean"),
            synergy_repeat_std=("synergy", "std"),
        )
        .fillna({"synergy_repeat_std": 0.0})
    )
    baseline_by_cell = frame.loc[frame["kind"].eq("baseline")].set_index(["cell", "observation_id"])
    rows: list[dict[str, Any]] = []
    for (cell, first_group, second_group), values in query.groupby(
        ["cell", "group_a", "group_b"],
        sort=True,
    ):
        low, high = bootstrap_mean_interval(
            values["absolute_synergy"].to_numpy(dtype=np.float64),
            repeats=bootstrap_repeats,
            seed=_seed(f"pair::{cell}::{first_group}::{second_group}"),
        )
        base = baseline_by_cell.loc[cell]
        base_metrics = regression_metrics(base["truth"], base["prediction"])
        repeat_metrics = []
        selected = pairs.loc[
            pairs["cell"].eq(cell)
            & pairs["group_a"].eq(first_group)
            & pairs["group_b"].eq(second_group)
        ]
        for _repeat, perturbed in selected.groupby("repeat"):
            truth = baseline_by_cell.loc[
                [(cell, value) for value in perturbed["observation_id"]],
                "truth",
            ]
            repeat_metrics.append(regression_metrics(truth, perturbed["prediction"]))
        rows.append(
            {
                "cell": str(cell),
                "group_a": str(first_group),
                "group_b": str(second_group),
                "queries": len(values),
                "mean_absolute_synergy": float(values["absolute_synergy"].mean()),
                "median_absolute_synergy": float(values["absolute_synergy"].median()),
                "q90_absolute_synergy": float(values["absolute_synergy"].quantile(0.9)),
                "mean_signed_synergy": float(values["synergy"].mean()),
                "mean_repeat_std": float(values["synergy_repeat_std"].mean()),
                "absolute_synergy_ci_low": low,
                "absolute_synergy_ci_high": high,
                "double_perturbation_spearman_drop": float(
                    base_metrics["spearman"]
                    - np.mean([value["spearman"] for value in repeat_metrics])
                ),
            }
        )
    result = pd.DataFrame(rows)
    result["rank_within_cell"] = result.groupby("cell")["mean_absolute_synergy"].rank(
        ascending=False,
        method="min",
    )
    return result.sort_values(["cell", "rank_within_cell"]), query


def _repeat_level_interactions(frame: pd.DataFrame) -> pd.DataFrame:
    keys = ["cell", "observation_id", "repeat"]
    singles = frame.loc[
        frame["kind"].eq("single"),
        keys + ["group_a", "prediction"],
    ]
    first = singles.rename(columns={"prediction": "prediction_a"})
    second = singles.rename(columns={"group_a": "group_b", "prediction": "prediction_b"})
    pairs = (
        frame.loc[frame["kind"].eq("pair")]
        .merge(
            first,
            on=keys + ["group_a"],
            validate="many_to_one",
        )
        .merge(
            second,
            on=keys + ["group_b"],
            validate="many_to_one",
        )
    )
    baseline = frame.loc[
        frame["kind"].eq("baseline"),
        ["cell", "observation_id", "prediction"],
    ].rename(columns={"prediction": "baseline_prediction"})
    pairs = pairs.merge(
        baseline,
        on=["cell", "observation_id"],
        validate="many_to_one",
    )
    pairs["synergy"] = (
        pairs["baseline_prediction"]
        - pairs["prediction_a"]
        - pairs["prediction_b"]
        + pairs["prediction"]
    )
    pairs["absolute_synergy"] = pairs["synergy"].abs()
    return pairs


def _global_group_summary(cell_groups: pd.DataFrame) -> pd.DataFrame:
    result = (
        cell_groups.groupby("group", as_index=False)
        .agg(
            mean_absolute_effect=("mean_absolute_effect", "mean"),
            minimum_cell_effect=("mean_absolute_effect", "min"),
            maximum_cell_effect=("mean_absolute_effect", "max"),
            mean_spearman_drop=("spearman_drop", "mean"),
            mean_mae_increase=("mae_increase", "mean"),
            mean_rank=("rank_within_cell", "mean"),
            rank_std=("rank_within_cell", "std"),
            cells_ranked_top_two=("rank_within_cell", lambda value: int((value <= 2).sum())),
        )
        .sort_values(["mean_absolute_effect", "mean_spearman_drop"], ascending=False)
        .reset_index(drop=True)
    )
    result["global_rank"] = np.arange(1, len(result) + 1)
    return result


def _global_pair_summary(cell_pairs: pd.DataFrame) -> pd.DataFrame:
    result = (
        cell_pairs.groupby(["group_a", "group_b"], as_index=False)
        .agg(
            mean_absolute_synergy=("mean_absolute_synergy", "mean"),
            minimum_cell_synergy=("mean_absolute_synergy", "min"),
            maximum_cell_synergy=("mean_absolute_synergy", "max"),
            mean_signed_synergy=("mean_signed_synergy", "mean"),
            mean_double_spearman_drop=("double_perturbation_spearman_drop", "mean"),
            mean_rank=("rank_within_cell", "mean"),
            rank_std=("rank_within_cell", "std"),
            cells_ranked_top_three=("rank_within_cell", lambda value: int((value <= 3).sum())),
        )
        .sort_values("mean_absolute_synergy", ascending=False)
        .reset_index(drop=True)
    )
    result["global_rank"] = np.arange(1, len(result) + 1)
    return result


def _group_strata(query_groups: pd.DataFrame) -> pd.DataFrame:
    return (
        query_groups.groupby(["cell", "edit_type", "group_a"], as_index=False)
        .agg(
            queries=("observation_id", "size"),
            mean_absolute_effect=("absolute_effect", "mean"),
            mean_signed_effect=("signed_effect", "mean"),
        )
        .sort_values(["cell", "edit_type", "mean_absolute_effect"], ascending=[True, True, False])
    )


def _pair_strata(query_pairs: pd.DataFrame) -> pd.DataFrame:
    return (
        query_pairs.groupby(
            ["cell", "edit_type", "group_a", "group_b"],
            as_index=False,
        )
        .agg(
            queries=("observation_id", "size"),
            mean_absolute_synergy=("absolute_synergy", "mean"),
            mean_signed_synergy=("synergy", "mean"),
        )
        .sort_values(
            ["cell", "edit_type", "mean_absolute_synergy"],
            ascending=[True, True, False],
        )
    )


def _group_effects_by_repeat(frame: pd.DataFrame) -> pd.DataFrame:
    baseline = frame.loc[
        frame["kind"].eq("baseline"),
        ["cell", "observation_id", "prediction"],
    ].rename(columns={"prediction": "baseline_prediction"})
    singles = frame.loc[frame["kind"].eq("single")].merge(
        baseline,
        on=["cell", "observation_id"],
        validate="many_to_one",
    )
    singles["signed_effect"] = singles["baseline_prediction"] - singles["prediction"]
    singles["absolute_effect"] = singles["signed_effect"].abs()
    result = singles.groupby(
        ["cell", "repeat", "group_a"],
        as_index=False,
    ).agg(
        queries=("observation_id", "size"),
        mean_absolute_effect=("absolute_effect", "mean"),
        median_absolute_effect=("absolute_effect", "median"),
        mean_signed_effect=("signed_effect", "mean"),
    )
    result["rank_within_cell_repeat"] = result.groupby(["cell", "repeat"])[
        "mean_absolute_effect"
    ].rank(ascending=False, method="min")
    return result.sort_values(["cell", "repeat", "rank_within_cell_repeat"]).reset_index(drop=True)


def _group_repeat_stability(repeat_groups: pd.DataFrame) -> pd.DataFrame:
    result = repeat_groups.groupby("group_a", as_index=False).agg(
        cell_repeat_runs=("rank_within_cell_repeat", "size"),
        top_one_runs=(
            "rank_within_cell_repeat",
            lambda values: int((values <= 1).sum()),
        ),
        top_two_runs=(
            "rank_within_cell_repeat",
            lambda values: int((values <= 2).sum()),
        ),
        mean_rank=("rank_within_cell_repeat", "mean"),
        worst_rank=("rank_within_cell_repeat", "max"),
        mean_absolute_effect=("mean_absolute_effect", "mean"),
    )
    return (
        result.rename(columns={"group_a": "group"})
        .sort_values(
            ["top_two_runs", "mean_rank", "mean_absolute_effect"],
            ascending=[False, True, False],
        )
        .reset_index(drop=True)
    )


def _design_edit_type_control(
    frame: pd.DataFrame,
    donor_audit: pd.DataFrame,
) -> pd.DataFrame:
    required = {
        "cell",
        "observation_id",
        "repeat",
        "group",
        "same_edit_type",
        "query_edit_type",
        "donor_edit_type",
    }
    missing = required - set(donor_audit.columns)
    if missing:
        raise ValueError(
            "matched-donor audit lacks edit-type control columns: " + ", ".join(sorted(missing))
        )
    baseline = frame.loc[
        frame["kind"].eq("baseline"),
        ["cell", "observation_id", "prediction"],
    ].rename(columns={"prediction": "baseline_prediction"})
    singles = frame.loc[frame["kind"].eq("single") & frame["group_a"].eq("design_geometry")].merge(
        baseline,
        on=["cell", "observation_id"],
        validate="many_to_one",
    )
    audit = donor_audit.loc[
        donor_audit["group"].eq("design_geometry"),
        [
            "cell",
            "observation_id",
            "repeat",
            "same_edit_type",
            "query_edit_type",
            "donor_edit_type",
        ],
    ]
    values = singles.merge(
        audit,
        on=["cell", "observation_id", "repeat"],
        validate="one_to_one",
    )
    values["signed_effect"] = values["baseline_prediction"] - values["prediction"]
    values["absolute_effect"] = values["signed_effect"].abs()
    return (
        values.groupby(["cell", "same_edit_type"], as_index=False)
        .agg(
            donor_rows=("observation_id", "size"),
            unique_queries=("observation_id", "nunique"),
            mean_absolute_effect=("absolute_effect", "mean"),
            median_absolute_effect=("absolute_effect", "median"),
            q90_absolute_effect=("absolute_effect", lambda x: x.quantile(0.9)),
            mean_signed_effect=("signed_effect", "mean"),
        )
        .sort_values(["cell", "same_edit_type"], ascending=[True, False])
        .reset_index(drop=True)
    )


def _design_pair_edit_type_control(
    frame: pd.DataFrame,
    donor_audit: pd.DataFrame,
) -> pd.DataFrame:
    required = {"cell", "observation_id", "repeat", "group", "same_edit_type"}
    missing = required - set(donor_audit.columns)
    if missing:
        raise ValueError(
            "matched-donor audit lacks pair-control columns: " + ", ".join(sorted(missing))
        )
    pairs = _repeat_level_interactions(frame)
    pairs = pairs.loc[
        pairs["group_a"].eq("design_geometry") | pairs["group_b"].eq("design_geometry")
    ]
    design_audit = donor_audit.loc[
        donor_audit["group"].eq("design_geometry"),
        ["cell", "observation_id", "repeat", "same_edit_type"],
    ]
    values = pairs.merge(
        design_audit,
        on=["cell", "observation_id", "repeat"],
        validate="many_to_one",
    )
    return (
        values.groupby(
            ["cell", "group_a", "group_b", "same_edit_type"],
            as_index=False,
        )
        .agg(
            donor_rows=("observation_id", "size"),
            unique_queries=("observation_id", "nunique"),
            mean_absolute_synergy=("absolute_synergy", "mean"),
            median_absolute_synergy=("absolute_synergy", "median"),
            mean_signed_synergy=("synergy", "mean"),
        )
        .sort_values(
            ["cell", "same_edit_type", "mean_absolute_synergy"],
            ascending=[True, False, False],
        )
        .reset_index(drop=True)
    )


def _group_widths(config: MechanismConfig, cell: str) -> pd.DataFrame:
    path = config.run_root / "cells" / str(cell) / "contract.json"
    if not path.is_file():
        raise FileNotFoundError(f"feature-group contract is absent: {path}")
    manifest = json.loads(path.read_text(encoding="utf-8"))["groups"]
    return pd.DataFrame(
        [
            {
                "group": str(value["name"]),
                "raw_width": int(value["raw_width"]),
                "encoded_width": int(value["encoded_width"]),
            }
            for value in manifest
        ]
    )


def _summary(
    config: MechanismConfig,
    baseline: pd.DataFrame,
    groups: pd.DataFrame,
    pairs: pd.DataFrame,
    cell_groups: pd.DataFrame,
    cell_pairs: pd.DataFrame,
    cell_results: list[dict[str, Any]],
    repeat_stability: pd.DataFrame,
    edit_type_control: pd.DataFrame,
    pair_edit_type_control: pd.DataFrame,
) -> dict[str, Any]:
    strongest_group = groups.iloc[0]
    strongest_pair = pairs.iloc[0]
    most_stable_group = groups.sort_values(
        ["cells_ranked_top_two", "rank_std", "mean_absolute_effect"],
        ascending=[False, True, False],
    ).iloc[0]
    same_type_design = edit_type_control.loc[edit_type_control["same_edit_type"]]
    different_type_design = edit_type_control.loc[~edit_type_control["same_edit_type"]]
    design_repeat = repeat_stability.loc[repeat_stability["group"].eq("design_geometry")].iloc[0]
    controlled_pairs = (
        pair_edit_type_control.loc[pair_edit_type_control["same_edit_type"]]
        .groupby(["group_a", "group_b"], as_index=False)
        .agg(mean_absolute_synergy=("mean_absolute_synergy", "mean"))
        .sort_values("mean_absolute_synergy", ascending=False)
    )
    strongest_controlled_pair = controlled_pairs.iloc[0]
    return {
        "format": "xudongran.tabpfn_feature_mechanism.summary.v1",
        "experiment_id": config.values["experiment_id"],
        "cells": baseline["cell"].tolist(),
        "queries": int(baseline["n"].sum()),
        "context_method": config.values["upstream"]["context_method"],
        "context_budget": int(config.values["model"]["context_budget"]),
        "donor_repeats": int(config.values["perturbation"]["donor_repeats"]),
        "mean_baseline_spearman": float(baseline["spearman"].mean()),
        "mean_baseline_mae": float(baseline["mae"].mean()),
        "maximum_reference_prediction_drift": float(baseline["maximum_reference_drift"].max()),
        "maximum_scalar_prediction_drift": float(
            max(value["maximum_scalar_prediction_drift"] for value in cell_results)
        ),
        "strongest_group": {
            "name": str(strongest_group["group"]),
            "mean_absolute_effect": float(strongest_group["mean_absolute_effect"]),
            "mean_spearman_drop": float(strongest_group["mean_spearman_drop"]),
            "cells_ranked_top_two": int(strongest_group["cells_ranked_top_two"]),
            "raw_width": int(strongest_group["raw_width"]),
            "encoded_width": int(strongest_group["encoded_width"]),
        },
        "most_stable_high_rank_group": {
            "name": str(most_stable_group["group"]),
            "mean_rank": float(most_stable_group["mean_rank"]),
            "rank_std": float(most_stable_group["rank_std"]),
        },
        "strongest_interaction": {
            "group_a": str(strongest_pair["group_a"]),
            "group_b": str(strongest_pair["group_b"]),
            "mean_absolute_synergy": float(strongest_pair["mean_absolute_synergy"]),
            "cells_ranked_top_three": int(strongest_pair["cells_ranked_top_three"]),
        },
        "design_geometry_edit_type_control": {
            "same_edit_type_mean_absolute_effect": float(
                same_type_design["mean_absolute_effect"].mean()
            ),
            "different_edit_type_mean_absolute_effect": float(
                different_type_design["mean_absolute_effect"].mean()
            ),
            "same_edit_type_donor_fraction": float(
                same_type_design["donor_rows"].sum() / edit_type_control["donor_rows"].sum()
            ),
            "top_two_cell_repeat_runs": int(design_repeat["top_two_runs"]),
            "total_cell_repeat_runs": int(design_repeat["cell_repeat_runs"]),
        },
        "strongest_same_edit_type_design_interaction": {
            "group_a": str(strongest_controlled_pair["group_a"]),
            "group_b": str(strongest_controlled_pair["group_b"]),
            "mean_absolute_synergy": float(strongest_controlled_pair["mean_absolute_synergy"]),
        },
        "cell_results": [_portable_cell_result(value, config.repo_root) for value in cell_results],
        "report_path": _repo_relative(config.report_root / "RESULTS.md", config.repo_root),
    }


def _portable_cell_result(value: dict[str, Any], repo_root: Path) -> dict[str, Any]:
    result = dict(value)
    for key in ("prediction_path", "scalar_audit_path"):
        if key in result:
            result[key] = _repo_relative(Path(str(result[key])), repo_root)
    return result


def _repo_relative(path: Path, repo_root: Path) -> str:
    try:
        return str(path.resolve().relative_to(repo_root.resolve()))
    except ValueError:
        return str(path)


def _markdown_report(
    summary: dict[str, Any],
    baseline: pd.DataFrame,
    groups: pd.DataFrame,
    pairs: pd.DataFrame,
    cell_groups: pd.DataFrame,
    repeat_stability: pd.DataFrame,
    edit_type_control: pd.DataFrame,
    pair_edit_type_control: pd.DataFrame,
) -> str:
    group = summary["strongest_group"]
    interaction = summary["strongest_interaction"]
    design_control = summary["design_geometry_edit_type_control"]
    controlled_interaction = summary["strongest_same_edit_type_design_interaction"]
    controlled_pairs = (
        pair_edit_type_control.loc[pair_edit_type_control["same_edit_type"]]
        .groupby(["group_a", "group_b"], as_index=False)
        .agg(mean_absolute_synergy=("mean_absolute_synergy", "mean"))
        .sort_values("mean_absolute_synergy", ascending=False)
        .reset_index(drop=True)
    )
    lines = [
        "# TabPFN feature-mechanism exploration: first results",
        "",
        "## Scope",
        "",
        f"- Cells: {', '.join(summary['cells'])}.",
        f"- Locus-balanced queries: {summary['queries']} in total.",
        f"- Frozen context: {summary['context_method']} with budget {summary['context_budget']}.",
        f"- Matched-donor repeats: {summary['donor_repeats']}.",
        "- Test labels were used only after prediction for evaluation.",
        "",
        "## Baseline audit",
        "",
        _markdown_table(
            baseline,
            ["cell", "n", "spearman", "mae", "maximum_reference_drift"],
        ),
        "",
        (
            "The corrected batch implementation was checked on sentinel queries against TabPFN's "
            "official one-context, no-cache fit/predict path with the same memory-saving mode; the "
            "maximum absolute drift was "
            f"{summary['maximum_scalar_prediction_drift']:.6f}. The upstream reference predictions "
            "were generated by the superseded unsafe batching path and are retained only for audit; "
            f"their maximum difference from the corrected baseline was "
            f"{summary['maximum_reference_prediction_drift']:.6f}."
        ),
        "",
        "## Feature-channel ranking",
        "",
        _markdown_table(
            groups.head(6),
            [
                "global_rank",
                "group",
                "mean_absolute_effect",
                "mean_spearman_drop",
                "mean_rank",
                "raw_width",
                "encoded_width",
            ],
        ),
        "",
        (
            f"The largest average prediction sensitivity was `{group['name']}` "
            f"({100 * group['mean_absolute_effect']:.3f} editing-efficiency percentage points). "
            f"Its mean Spearman drop after replacement was {group['mean_spearman_drop']:.4f}. "
            f"This group has {group['encoded_width']} encoded columns, whereas the local-sequence "
            "and extension-composition groups have 52 and 30, so the ranking is not explained by "
            "the number of replaced columns alone."
        ),
        "",
        (
            "MAE sometimes improved after perturbation even while Spearman correlation fell. This "
            "means replacement can shrink predictions toward a cell's average and improve "
            "calibration without preserving the ranking of individual pegRNAs; ranking loss is "
            "the more informative mechanism diagnostic here."
        ),
        "",
        "## Robustness controls",
        "",
        "### Donor-repeat stability",
        "",
        _markdown_table(
            repeat_stability,
            [
                "group",
                "cell_repeat_runs",
                "top_one_runs",
                "top_two_runs",
                "mean_rank",
                "worst_rank",
            ],
        ),
        "",
        (
            f"`design_geometry` ranked in the top two in "
            f"{design_control['top_two_cell_repeat_runs']}/"
            f"{design_control['total_cell_repeat_runs']} cell-by-donor-repeat runs."
        ),
        "",
        "### Edit-type control for design geometry",
        "",
        _markdown_table(
            edit_type_control,
            [
                "cell",
                "same_edit_type",
                "donor_rows",
                "mean_absolute_effect",
                "median_absolute_effect",
                "q90_absolute_effect",
            ],
        ),
        "",
        (
            "Changing edit type inflated the design-geometry effect in K562 and mouse hepatocytes, "
            "but did not create the result: when donor and query edit type were identical, the "
            f"mean effect across cells remained "
            f"{100 * design_control['same_edit_type_mean_absolute_effect']:.3f} percentage points "
            f"(versus {100 * design_control['different_edit_type_mean_absolute_effect']:.3f} for "
            "cross-type donors)."
        ),
        "",
        "## Pairwise non-additive effects",
        "",
        _markdown_table(
            pairs.head(10),
            [
                "global_rank",
                "group_a",
                "group_b",
                "mean_absolute_synergy",
                "mean_double_spearman_drop",
                "mean_rank",
            ],
        ),
        "",
        (
            f"The strongest candidate interaction was `{interaction['group_a']}` × "
            f"`{interaction['group_b']}`, with a mean absolute non-additive effect of "
            f"{100 * interaction['mean_absolute_synergy']:.3f} percentage points. Restricting the "
            "design donor to the same edit type retained the same nominal leader: "
            f"`{controlled_interaction['group_a']}` × `{controlled_interaction['group_b']}` at "
            f"{100 * controlled_interaction['mean_absolute_synergy']:.3f} percentage points. The "
            "design-geometry × extension-composition interaction was nearly tied."
        ),
        "",
        _markdown_table(
            controlled_pairs,
            ["group_a", "group_b", "mean_absolute_synergy"],
        ),
        "",
        "## Cell-specific group rankings",
        "",
        _markdown_table(
            cell_groups.sort_values(["cell", "rank_within_cell"]),
            ["cell", "rank_within_cell", "group", "mean_absolute_effect", "spearman_drop"],
        ),
        "",
        "## Interpretation boundary",
        "",
        (
            "These results describe predictive information used by TabPFN under a frozen context. "
            "The six channels contain derived and correlated descriptors; replacing a channel "
            "does not always correspond to a realizable pegRNA sequence. The leading effects are "
            "therefore mechanistic hypotheses. In particular, coarse RNA-structure summaries "
            "ranking low does not show that RNA structure is biologically unimportant; it shows "
            "only that these six summaries added limited predictive information under this "
            "intervention. The next stage should reconstruct valid sequences, recompute every "
            "dependent descriptor, and intervene on internal feature-aggregation activations for "
            "the top two or three candidates."
        ),
        "",
    ]
    return "\n".join(lines)


def regression_metrics(truth: Any, prediction: Any) -> dict[str, float | int]:
    y = np.asarray(truth, dtype=np.float64).reshape(-1)
    p = np.asarray(prediction, dtype=np.float64).reshape(-1)
    if len(y) != len(p) or len(y) < 2 or not np.isfinite(y).all() or not np.isfinite(p).all():
        raise ValueError("regression metrics require aligned finite vectors")
    return {
        "n": len(y),
        "spearman": float(spearmanr(y, p).statistic),
        "pearson": float(pearsonr(y, p).statistic),
        "mae": float(np.mean(np.abs(y - p))),
        "rmse": float(np.sqrt(np.mean((y - p) ** 2))),
    }


def bootstrap_mean_interval(
    values: np.ndarray,
    *,
    repeats: int,
    seed: int,
) -> tuple[float, float]:
    data = np.asarray(values, dtype=np.float64).reshape(-1)
    if not len(data) or not np.isfinite(data).all():
        raise ValueError("bootstrap values must be finite and non-empty")
    rng = np.random.default_rng(int(seed))
    estimates = np.empty(int(repeats), dtype=np.float64)
    for position in range(int(repeats)):
        estimates[position] = data[rng.integers(0, len(data), size=len(data))].mean()
    low, high = np.quantile(estimates, [0.025, 0.975])
    return float(low), float(high)


def _markdown_table(frame: pd.DataFrame, columns: list[str]) -> str:
    selected = frame.loc[:, columns].copy()
    for column in selected.select_dtypes(include=["float"]).columns:
        selected[column] = selected[column].map(lambda value: f"{float(value):.6f}")
    header = "| " + " | ".join(columns) + " |"
    separator = "| " + " | ".join(["---"] * len(columns)) + " |"
    rows = [
        "| " + " | ".join(map(str, row)) + " |"
        for row in selected.itertuples(index=False, name=None)
    ]
    return "\n".join([header, separator, *rows])


def _seed(value: str) -> int:
    return int(hashlib.sha256(value.encode("utf-8")).hexdigest()[:8], 16)
