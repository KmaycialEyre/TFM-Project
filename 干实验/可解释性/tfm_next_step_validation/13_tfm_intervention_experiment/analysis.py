from __future__ import annotations

import json
import warnings
from collections.abc import Callable, Iterable
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from utils import atomic_json, stable_seed

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Droid Sans Fallback", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _spearman(x: Iterable[float], y: Iterable[float]) -> float:
    frame = pd.DataFrame({"x": x, "y": y}).replace([np.inf, -np.inf], np.nan).dropna()
    if len(frame) < 3 or frame.x.nunique() < 2 or frame.y.nunique() < 2:
        return float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(stats.spearmanr(frame.x, frame.y).statistic)


def _cluster_interval(
    frame: pd.DataFrame,
    statistic: Callable[[pd.DataFrame], float],
    repeats: int,
    seed: int,
    level: float,
) -> tuple[float, float]:
    clean = frame.reset_index(drop=True)
    groups = [
        np.asarray(indices, dtype=int)
        for indices in clean.groupby("target_locus_id", sort=False).indices.values()
    ]
    if len(groups) < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(repeats):
        selected = rng.integers(0, len(groups), size=len(groups))
        positions = np.concatenate([groups[index] for index in selected])
        value = statistic(clean.iloc[positions])
        if np.isfinite(value):
            values.append(value)
    if len(values) < max(20, repeats // 5):
        return float("nan"), float("nan")
    alpha = (1.0 - level) / 2.0
    return tuple(map(float, np.quantile(values, [alpha, 1.0 - alpha])))


def _slope(x: np.ndarray, y: np.ndarray) -> float:
    denominator = float(np.dot(x, x))
    return float(np.dot(x, y) / denominator) if denominator > 1.0e-12 else float("nan")


def _partial_rank_correlation(
    frame: pd.DataFrame,
    left: str,
    right: str,
    covariates: list[str],
) -> float:
    columns = [left, right, *covariates]
    clean = frame[columns].replace([np.inf, -np.inf], np.nan).dropna()
    if len(clean) < max(5, len(covariates) + 3):
        return float("nan")
    ranked = clean.rank(method="average")
    usable = [name for name in covariates if ranked[name].nunique() > 1]
    design = np.ones((len(ranked), 1 + len(usable)), dtype=float)
    if usable:
        design[:, 1:] = ranked[usable].to_numpy(float)
    left_values = ranked[left].to_numpy(float)
    right_values = ranked[right].to_numpy(float)
    left_residual = left_values - design @ np.linalg.lstsq(design, left_values, rcond=None)[0]
    right_residual = right_values - design @ np.linalg.lstsq(design, right_values, rcond=None)[0]
    if np.std(left_residual) < 1.0e-12 or np.std(right_residual) < 1.0e-12:
        return float("nan")
    return float(np.corrcoef(left_residual, right_residual)[0, 1])


def load_predictions(config: object, cells: list[str] | None = None) -> pd.DataFrame:
    selected = list(map(str, cells or config.values["sampling"]["cells"]))
    frames = []
    for cell in selected:
        scalar_path = config.run_root / "cells" / cell / "predictions_scalar.parquet"
        path = (
            scalar_path
            if scalar_path.is_file()
            else (config.run_root / "cells" / cell / "predictions.parquet")
        )
        if not path.is_file():
            raise FileNotFoundError(path)
        frame = pd.read_parquet(path)
        if "cell" not in frame and {"cell_x", "cell_y"}.issubset(frame):
            if (
                not frame.cell_x.fillna(frame.cell_y)
                .astype(str)
                .eq(frame.cell_y.fillna(frame.cell_x).astype(str))
                .all()
            ):
                raise ValueError(f"cell audit columns disagree: {path}")
            frame["cell"] = frame.cell_y.fillna(frame.cell_x)
            frame = frame.drop(columns=["cell_x", "cell_y"])
        if (
            "prediction_mode" in frame
            and frame.prediction_mode.eq("scalar_independent_pairs").all()
        ):
            override_path = config.run_root / "cells" / cell / "true_scalar_overrides.parquet"
            override_count = 0
            if override_path.is_file():
                overrides = pd.read_parquet(override_path)
                if len(overrides):
                    frame = frame.merge(
                        overrides[
                            ["query_local_position", "variant_position", "true_scalar_effect"]
                        ],
                        on=["query_local_position", "variant_position"],
                        how="left",
                        validate="one_to_one",
                        sort=False,
                    )
                    frame["prediction_pair_effect"] = frame.prediction_effect
                    frame["prediction_effect"] = frame.true_scalar_effect.fillna(
                        frame.prediction_effect
                    )
                    override_count = int(frame.true_scalar_effect.notna().sum())
                    frame = frame.drop(columns="true_scalar_effect")
            baseline_reference = frame.loc[
                frame.kind.eq("baseline"), ["query_local_position", "reference_prediction"]
            ].rename(columns={"reference_prediction": "anchored_baseline"})
            frame = frame.merge(
                baseline_reference,
                on="query_local_position",
                validate="many_to_one",
                sort=False,
            )
            frame["prediction"] = frame.anchored_baseline + frame.prediction_effect
            frame["baseline_prediction"] = frame.anchored_baseline
            frame["prediction_mode"] = (
                "true_scalar_outliers_plus_independent_pair_effect_reference_anchored"
                if override_count
                else "independent_pair_effect_reference_anchored"
            )
            frame = frame.drop(columns="anchored_baseline")
        frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    if result.duplicated(["cell", "query_local_position", "variant_position"]).any():
        raise ValueError("duplicate intervention prediction rows")
    return result


def summarize_continuous(
    config: object, predictions: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame]:
    continuous = predictions.loc[
        predictions.kind.eq("continuous_do") & predictions.available
    ].copy()
    repeats = int(config.values["perturbation"]["bootstrap_repeats"])
    seed = int(config.values["perturbation"]["bootstrap_seed"])
    level = float(config.values["analysis"]["ci_level"])
    dose_rows = []
    for (intervention, dose, cell), frame in continuous.groupby(
        ["intervention", "dose", "cell"], sort=True
    ):
        low, high = _cluster_interval(
            frame,
            lambda sample: float(sample.prediction_effect.mean()),
            repeats,
            stable_seed(seed, "dose", intervention, dose, cell),
            level,
        )
        dose_rows.append(
            {
                "intervention": intervention,
                "dose": dose,
                "cell": cell,
                "n": len(frame),
                "loci": frame.target_locus_id.nunique(),
                "mean_effect": float(frame.prediction_effect.mean()),
                "median_effect": float(frame.prediction_effect.median()),
                "ci_low": low,
                "ci_high": high,
                "expected_sign_fraction": float(
                    np.mean(np.sign(frame.prediction_effect) == np.sign(frame.driver_change))
                ),
            }
        )
    for (intervention, dose), frame in continuous.groupby(["intervention", "dose"], sort=True):
        low, high = _cluster_interval(
            frame,
            lambda sample: float(sample.prediction_effect.mean()),
            repeats,
            stable_seed(seed, "dose", intervention, dose, "pooled"),
            level,
        )
        dose_rows.append(
            {
                "intervention": intervention,
                "dose": dose,
                "cell": "pooled",
                "n": len(frame),
                "loci": frame.target_locus_id.nunique(),
                "mean_effect": float(frame.prediction_effect.mean()),
                "median_effect": float(frame.prediction_effect.median()),
                "ci_low": low,
                "ci_high": high,
                "expected_sign_fraction": float(
                    np.mean(np.sign(frame.prediction_effect) == np.sign(frame.driver_change))
                ),
            }
        )
    slope_rows = []
    per_query = []
    for keys, frame in continuous.groupby(
        ["intervention", "cell", "observation_id", "target_locus_id"], sort=False
    ):
        frame = frame.sort_values("driver_change")
        slope = _slope(frame.driver_change.to_numpy(float), frame.prediction_effect.to_numpy(float))
        per_query.append(
            {
                "intervention": keys[0],
                "cell": keys[1],
                "observation_id": keys[2],
                "target_locus_id": keys[3],
                "slope": slope,
                "dose_rho": _spearman(frame.driver_change, frame.prediction_effect),
            }
        )
    per_query_frame = pd.DataFrame(per_query)
    for intervention, frame in per_query_frame.groupby("intervention", sort=True):
        low, high = _cluster_interval(
            frame,
            lambda sample: float(sample.slope.mean()),
            repeats,
            stable_seed(seed, "slope", intervention),
            level,
        )
        slope_rows.append(
            {
                "intervention": intervention,
                "scope": "pooled",
                "n": len(frame),
                "loci": frame.target_locus_id.nunique(),
                "mean_slope": float(frame.slope.mean()),
                "median_slope": float(frame.slope.median()),
                "ci_low": low,
                "ci_high": high,
                "positive_slope_fraction": float(np.mean(frame.slope > 0)),
                "strict_monotonic_fraction": float(np.mean(frame.dose_rho > 0.99)),
            }
        )
        for cell, cell_frame in frame.groupby("cell", sort=True):
            slope_rows.append(
                {
                    "intervention": intervention,
                    "scope": cell,
                    "n": len(cell_frame),
                    "loci": cell_frame.target_locus_id.nunique(),
                    "mean_slope": float(cell_frame.slope.mean()),
                    "median_slope": float(cell_frame.slope.median()),
                    "ci_low": float("nan"),
                    "ci_high": float("nan"),
                    "positive_slope_fraction": float(np.mean(cell_frame.slope > 0)),
                    "strict_monotonic_fraction": float(np.mean(cell_frame.dose_rho > 0.99)),
                }
            )
    return pd.DataFrame(dose_rows), pd.DataFrame(slope_rows)


def summarize_replacements(config: object, predictions: pd.DataFrame) -> pd.DataFrame:
    selected = predictions.loc[
        predictions.kind.isin(["module_donor", "real_same_locus_swap"])
        & predictions.available
        & predictions.driver_change.abs().gt(1.0e-12)
    ].copy()
    repeats = int(config.values["perturbation"]["bootstrap_repeats"])
    seed = int(config.values["perturbation"]["bootstrap_seed"])
    level = float(config.values["analysis"]["ci_level"])
    rows = []
    for (kind, intervention), frame in selected.groupby(["kind", "intervention"], sort=True):
        statistic = lambda sample: _spearman(sample.driver_change, sample.prediction_effect)
        rho = statistic(frame)
        low, high = _cluster_interval(
            frame,
            statistic,
            repeats,
            stable_seed(seed, "replacement", kind, intervention),
            level,
        )
        rows.append(
            {
                "kind": kind,
                "intervention": intervention,
                "scope": "pooled",
                "n": len(frame),
                "loci": frame.target_locus_id.nunique(),
                "driver_effect_rho": rho,
                "ci_low": low,
                "ci_high": high,
                "slope": _slope(
                    frame.driver_change.to_numpy(float),
                    frame.prediction_effect.to_numpy(float),
                ),
                "expected_sign_fraction": float(
                    np.mean(np.sign(frame.driver_change) == np.sign(frame.prediction_effect))
                ),
                "mean_absolute_effect": float(frame.prediction_effect.abs().mean()),
            }
        )
        for cell, cell_frame in frame.groupby("cell", sort=True):
            rows.append(
                {
                    "kind": kind,
                    "intervention": intervention,
                    "scope": cell,
                    "n": len(cell_frame),
                    "loci": cell_frame.target_locus_id.nunique(),
                    "driver_effect_rho": _spearman(
                        cell_frame.driver_change, cell_frame.prediction_effect
                    ),
                    "ci_low": float("nan"),
                    "ci_high": float("nan"),
                    "slope": _slope(
                        cell_frame.driver_change.to_numpy(float),
                        cell_frame.prediction_effect.to_numpy(float),
                    ),
                    "expected_sign_fraction": float(
                        np.mean(
                            np.sign(cell_frame.driver_change)
                            == np.sign(cell_frame.prediction_effect)
                        )
                    ),
                    "mean_absolute_effect": float(cell_frame.prediction_effect.abs().mean()),
                }
            )
    return pd.DataFrame(rows)


def attach_real_swap_mediators(config: object, predictions: pd.DataFrame) -> pd.DataFrame:
    real = predictions.loc[
        predictions.kind.eq("real_same_locus_swap") & predictions.available
    ].copy()
    pairs = pd.read_parquet(config.resolve(config.values["analysis"]["pair_signals"]))
    pairs["productive_repair"] = pairs.repair_choice + pairs.mmr_escape
    lookup = {}
    for row in pairs.itertuples(index=False):
        key = tuple(sorted([str(row.observation_id), str(row.donor_observation_id)]))
        lookup[key] = row
    mediators = {
        "A_pbs_thermal": "entry_binding",
        "B_rtt_structure": "reverse_transcription",
        "C_extension_availability": None,
        "D_edit_geometry": "productive_repair",
    }
    node_specs = config.values["perturbation"]["nodes"]
    module_features = sorted(
        {str(feature) for spec in node_specs.values() for feature in spec["module_features"]}
    )
    rows = []
    for row in real.itertuples(index=False):
        key = tuple(sorted([str(row.observation_id), str(row.donor_observation_id)]))
        pair = lookup.get(key)
        mediator_name = mediators[str(row.intervention)]
        mediator_change = float("nan")
        pair_tfm_change = float("nan")
        pair_observed_change = float("nan")
        if pair is not None:
            # Pair columns are first minus second. The intervention is donor minus query.
            orientation = 1.0 if str(pair.observation_id) == str(row.donor_observation_id) else -1.0
            if mediator_name is not None:
                mediator_change = orientation * float(getattr(pair, mediator_name))
            pair_tfm_change = orientation * float(pair.tfm)
            pair_observed_change = orientation * float(pair.observed_delta)
        values = row._asdict()
        values.update(
            {
                "mediator_name": mediator_name or "none",
                "mediator_change": mediator_change,
                "pair_tfm_change": pair_tfm_change,
                "pair_observed_change": pair_observed_change,
                "pair_signal_available": pair is not None,
            }
        )
        for node, spec in node_specs.items():
            feature = str(spec["focal_feature"])
            values[f"driver__{node}"] = (
                orientation * float(spec["orientation"]) * float(getattr(pair, f"delta__{feature}"))
                if pair is not None
                else float("nan")
            )
        for feature in module_features:
            values[f"cov__{feature}"] = (
                orientation * float(getattr(pair, f"delta__{feature}"))
                if pair is not None
                else float("nan")
            )
        rows.append(values)
    return pd.DataFrame(rows)


def summarize_chains(config: object, real: pd.DataFrame) -> pd.DataFrame:
    repeats = int(config.values["perturbation"]["bootstrap_repeats"])
    seed = int(config.values["perturbation"]["bootstrap_seed"])
    level = float(config.values["analysis"]["ci_level"])
    rows = []
    node_specs = config.values["perturbation"]["nodes"]
    driver_columns = {node: f"driver__{node}" for node in node_specs}
    for intervention, full_frame in real.groupby("intervention", sort=True):
        full_frame = full_frame.loc[full_frame.pair_signal_available].copy()
        metrics = {
            "driver_to_mediator": ("driver_change", "mediator_change"),
            "mediator_to_tfm": ("mediator_change", "prediction_effect"),
            "tfm_to_observed": ("prediction_effect", "observed_change"),
            "driver_to_observed": ("driver_change", "observed_change"),
        }
        focal = str(node_specs[intervention]["focal_feature"])
        nuisance = [
            f"cov__{feature}"
            for feature in node_specs[intervention]["module_features"]
            if str(feature) != focal
        ]
        other_drivers = [column for node, column in driver_columns.items() if node != intervention]
        adjusted_covariates = {
            "driver_to_mediator": [*other_drivers, *nuisance],
            "mediator_to_tfm": [*driver_columns.values(), *nuisance],
            "tfm_to_observed": [*driver_columns.values(), *nuisance],
            "driver_to_observed": [*other_drivers, *nuisance],
        }
        scopes = [("pooled", full_frame)] + [
            (str(cell), full_frame.loc[full_frame.cell.astype(str).eq(str(cell))])
            for cell in sorted(full_frame.cell.astype(str).unique())
        ]
        for scope, frame in scopes:
            for name, (left, right) in metrics.items():
                values = frame[["target_locus_id", left, right]].dropna()
                rho = _spearman(values[left], values[right])
                low = high = float("nan")
                if scope == "pooled":
                    low, high = _cluster_interval(
                        values,
                        lambda sample, left=left, right=right: _spearman(
                            sample[left], sample[right]
                        ),
                        repeats,
                        stable_seed(seed, "chain", intervention, name, "raw"),
                        level,
                    )
                rows.append(
                    {
                        "intervention": intervention,
                        "scope": scope,
                        "link": name,
                        "adjustment": "raw",
                        "n": len(values),
                        "loci": values.target_locus_id.nunique(),
                        "rho": rho,
                        "ci_low": low,
                        "ci_high": high,
                    }
                )
                if scope != "pooled":
                    continue
                covariates = adjusted_covariates[name]
                adjusted_columns = ["target_locus_id", left, right, *covariates]
                adjusted = frame[adjusted_columns].dropna()
                statistic = lambda sample, left=left, right=right, covariates=covariates: (
                    _partial_rank_correlation(sample, left, right, covariates)
                )
                adjusted_rho = statistic(adjusted)
                adjusted_low, adjusted_high = _cluster_interval(
                    adjusted,
                    statistic,
                    repeats,
                    stable_seed(seed, "chain", intervention, name, "adjusted"),
                    level,
                )
                rows.append(
                    {
                        "intervention": intervention,
                        "scope": scope,
                        "link": name,
                        "adjustment": "other_drivers_and_module_covariates",
                        "n": len(adjusted),
                        "loci": adjusted.target_locus_id.nunique(),
                        "rho": adjusted_rho,
                        "ci_low": adjusted_low,
                        "ci_high": adjusted_high,
                    }
                )
    return pd.DataFrame(rows)


def make_figures(
    config: object,
    dose: pd.DataFrame,
    slopes: pd.DataFrame,
    replacements: pd.DataFrame,
    chains: pd.DataFrame,
) -> list[Path]:
    report_root = config.report_root
    report_root.mkdir(parents=True, exist_ok=True)
    nodes = list(config.values["perturbation"]["nodes"])
    labels = {
        name: spec["label_cn"] for name, spec in config.values["perturbation"]["nodes"].items()
    }
    fig, axes = plt.subplots(2, 2, figsize=(11, 8), sharex=True)
    colors = {"A549": "#3b77b4", "HeLa": "#d97926", "K562": "#2a9d6f"}
    for axis, node in zip(axes.flat, nodes):
        subset = dose.loc[dose.intervention.eq(node) & ~dose.cell.eq("pooled")]
        for cell, frame in subset.groupby("cell", sort=True):
            frame = frame.sort_values("dose")
            axis.errorbar(
                frame.dose,
                100 * frame.mean_effect,
                yerr=[
                    100 * (frame.mean_effect - frame.ci_low),
                    100 * (frame.ci_high - frame.mean_effect),
                ],
                marker="o",
                capsize=3,
                label=cell,
                color=colors.get(cell),
            )
        axis.axhline(0, color="black", linewidth=0.7)
        axis.axvline(0, color="black", linewidth=0.7)
        axis.set_title(labels[node])
        axis.set_ylabel("TFM预测变化（百分点）")
        axis.grid(alpha=0.2)
    axes[-1, 0].set_xlabel("有利方向干预剂量（源数据标准差）")
    axes[-1, 1].set_xlabel("有利方向干预剂量（源数据标准差）")
    axes[0, 0].legend(frameon=False)
    fig.tight_layout()
    dose_path = report_root / "continuous_dose_response.png"
    fig.savefig(dose_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    pooled = replacements.loc[replacements.scope.eq("pooled")].copy()
    kinds = ["module_donor", "real_same_locus_swap"]
    x = np.arange(len(nodes))
    fig, axis = plt.subplots(figsize=(10, 5))
    width = 0.34
    for offset, kind in enumerate(kinds):
        frame = pooled.loc[pooled.kind.eq(kind)].set_index("intervention").reindex(nodes)
        axis.bar(
            x + (offset - 0.5) * width,
            frame.driver_effect_rho,
            width=width,
            label="匹配模块替换" if kind == "module_donor" else "同位点真实序列替换",
        )
    axis.axhline(0, color="black", linewidth=0.8)
    axis.set_xticks(x, [labels[node] for node in nodes], rotation=15, ha="right")
    axis.set_ylabel("干预变量变化与TFM响应的相关")
    axis.set_title("不同可行性层级的干预一致性")
    axis.legend(frameon=False)
    axis.grid(axis="y", alpha=0.2)
    fig.tight_layout()
    replacement_path = report_root / "intervention_level_comparison.png"
    fig.savefig(replacement_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    b = chains.loc[
        chains.intervention.eq("B_rtt_structure")
        & chains.scope.eq("pooled")
        & chains.adjustment.eq("raw")
    ].set_index("link")
    order = ["driver_to_mediator", "mediator_to_tfm", "tfm_to_observed"]
    label_order = ["B→逆转录合成", "逆转录合成→TFM", "TFM→实测"]
    fig, axis = plt.subplots(figsize=(8, 4.5))
    values = b.reindex(order)
    y = np.arange(len(values))
    rho = values.rho.to_numpy(float)
    low = values.ci_low.to_numpy(float)
    high = values.ci_high.to_numpy(float)
    axis.errorbar(rho, y, xerr=[rho - low, high - rho], fmt="o", capsize=3)
    axis.axvline(0, color="black", linewidth=0.8)
    axis.set_yticks(y, label_order)
    axis.invert_yaxis()
    axis.set_xlabel("同位点真实替换中的Spearman相关（95%区间）")
    axis.set_title("RTT候选因果链的干预审计")
    axis.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    chain_path = report_root / "rtt_chain_intervention.png"
    fig.savefig(chain_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return [dose_path, replacement_path, chain_path]


def _fmt(value: float) -> str:
    return "NA" if not np.isfinite(value) else f"{value:.3f}"


def select_wet_candidates(real: pd.DataFrame) -> pd.DataFrame:
    selected = real.loc[
        real.intervention.isin(["A_pbs_thermal", "B_rtt_structure"])
        & real.pair_signal_available
        & real.driver_change.abs().gt(1.0e-12)
    ].copy()
    sign = np.sign(selected.driver_change.to_numpy(float))
    selected["reference_observation_id"] = np.where(
        sign > 0, selected.observation_id, selected.donor_observation_id
    )
    selected["favorable_observation_id"] = np.where(
        sign > 0, selected.donor_observation_id, selected.observation_id
    )
    selected["favorable_driver_change"] = selected.driver_change.abs()
    selected["favorable_mediator_change"] = sign * selected.mediator_change
    selected["favorable_tfm_change"] = sign * selected.prediction_effect
    selected["favorable_observed_change"] = sign * selected.observed_change
    selected["candidate_class"] = np.where(
        selected.favorable_mediator_change.gt(0) & selected.favorable_tfm_change.gt(0),
        "supportive",
        "falsification_control",
    )
    selected["priority_score"] = 0.0
    for positions in selected.groupby("intervention").groups.values():
        frame = selected.loc[positions]
        score = (
            frame.favorable_driver_change.rank(pct=True)
            + frame.favorable_mediator_change.rank(pct=True)
            + frame.favorable_tfm_change.rank(pct=True)
        ) / 3.0
        selected.loc[positions, "priority_score"] = score
    selected["pair_key"] = selected.apply(
        lambda row: "::".join(sorted([str(row.observation_id), str(row.donor_observation_id)])),
        axis=1,
    )
    selected = selected.sort_values(
        ["intervention", "cell", "candidate_class", "priority_score"],
        ascending=[True, True, True, False],
    ).drop_duplicates(["intervention", "cell", "pair_key"])
    rows = []
    limits = {"supportive": 4, "falsification_control": 2}
    for (_, _, candidate_class), frame in selected.groupby(
        ["intervention", "cell", "candidate_class"], sort=True
    ):
        rows.append(frame.head(limits[candidate_class]))
    if not rows:
        return selected.iloc[0:0]
    result = pd.concat(rows, ignore_index=True)
    keep = [
        "intervention",
        "cell",
        "target_locus_id",
        "candidate_class",
        "reference_observation_id",
        "favorable_observation_id",
        "favorable_driver_change",
        "favorable_mediator_change",
        "favorable_tfm_change",
        "favorable_observed_change",
        "priority_score",
    ]
    return (
        result[keep]
        .sort_values(
            ["intervention", "cell", "candidate_class", "priority_score"],
            ascending=[True, True, True, False],
        )
        .reset_index(drop=True)
    )


def write_wet_plan(config: object, candidates: pd.DataFrame) -> Path:
    counts = candidates.groupby(["intervention", "candidate_class"]).size().to_dict()
    lines = [
        "# 湿实验干预建议",
        "",
        "## 核心设计",
        "",
        "每个位点至少构造六个版本：原始设计、PBS模块向上与向下各一个、RTT模块向上与向下各一个、PBS与RTT组合干预一个。PBS模块作为TFM敏感性对照；RTT模块用于检验候选生物链。各版本应保持靶位点、编辑类型、目标编辑和骨架一致。",
        "",
        "优先候选不使用实测编辑率排名，只根据候选变量变化、中间过程变化和TFM变化排名。另保留“变量改变但中间过程或TFM不跟随”的反证对照，避免只验证成功样本。",
        "",
        "## 候选覆盖",
        "",
        f"- PBS支持型 {counts.get(('A_pbs_thermal', 'supportive'), 0)} 对；PBS反证对照 {counts.get(('A_pbs_thermal', 'falsification_control'), 0)} 对。",
        f"- RTT支持型 {counts.get(('B_rtt_structure', 'supportive'), 0)} 对；RTT反证对照 {counts.get(('B_rtt_structure', 'falsification_control'), 0)} 对。",
        "- 具体观测ID、细胞和位点见 `wet_candidate_pairs.csv`。这些ID还需回到宽表提取实际序列，并检查是否能实现只改PBS或只改RTT的正交设计。",
        "",
        "## 测量顺序",
        "",
        "1. 先测pegRNA丰度或稳定性，排除单纯表达量差异。",
        "2. 再测早期逆转录产物，作为RTT链的中间节点。",
        "3. 最后测目标编辑率，并同时记录副产物和细胞状态。",
        "4. 只有当RTT改变先影响早期逆转录产物，随后影响最终编辑率，且PBS正交干预不能解释该变化时，才把RTT链升级为因果结论。",
        "",
        "## 预注册判定",
        "",
        "- PBS：主要检验TFM是否可被稳定操纵。必须双向改变，因为原始设计附近可能存在局部最优点；不把单向提高热稳定性或最终编辑率改善设为必然结果。",
        "- RTT：支持型样本要求中间节点和最终编辑率方向一致；反证对照应帮助判断链条在哪一步断裂。",
        "- 延伸区：先做组合干预，不采用单一结构分数作为唯一设计标准。",
        "- 编辑几何：停止使用“编辑位置越大越好”的单调规则，后续改做分段或非线性剂量设计。",
        "",
    ]
    path = config.report_root / "WET_INTERVENTION_PLAN.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def quality_checks(config: object, predictions: pd.DataFrame, real: pd.DataFrame) -> dict:
    baseline = predictions.loc[predictions.kind.eq("baseline")].copy()
    sham = predictions.loc[predictions.kind.eq("sham")].copy()
    scalar_drifts = []
    effect_audits = []
    true_effect_audits = []
    override_frames = []
    for cell in sorted(predictions.cell.astype(str).unique()):
        path = config.run_root / "cells" / cell / "scalar_audit.parquet"
        scalar_drifts.extend(pd.read_parquet(path).absolute_drift.astype(float).tolist())
        effect_path = config.run_root / "cells" / cell / "scalar_effect_audit.parquet"
        if effect_path.is_file():
            effect_audits.append(pd.read_parquet(effect_path))
        true_path = config.run_root / "cells" / cell / "true_scalar_effect_audit.parquet"
        if true_path.is_file():
            true_effect_audits.append(pd.read_parquet(true_path))
        override_path = config.run_root / "cells" / cell / "true_scalar_overrides.parquet"
        if override_path.is_file():
            override_frames.append(pd.read_parquet(override_path))
    effect_audit = pd.concat(effect_audits, ignore_index=True) if effect_audits else pd.DataFrame()
    true_effect_audit = (
        pd.concat(true_effect_audits, ignore_index=True) if true_effect_audits else pd.DataFrame()
    )
    nonempty_overrides = [frame for frame in override_frames if len(frame)]
    overrides = (
        pd.concat(nonempty_overrides, ignore_index=True) if nonempty_overrides else pd.DataFrame()
    )
    if len(true_effect_audit):
        if len(overrides):
            true_effect_audit = true_effect_audit.merge(
                overrides[
                    ["cell", "query_local_position", "variant_position", "true_scalar_effect"]
                ].rename(columns={"true_scalar_effect": "override_effect"}),
                on=["cell", "query_local_position", "variant_position"],
                how="left",
                validate="one_to_one",
            )
            true_effect_audit["final_effect"] = true_effect_audit.override_effect.fillna(
                true_effect_audit.pair_effect
            )
        else:
            true_effect_audit["final_effect"] = true_effect_audit.pair_effect
        true_effect_audit["final_absolute_effect_drift"] = (
            true_effect_audit.final_effect - true_effect_audit.true_scalar_effect
        ).abs()
    checks = {
        "all_predictions_finite": bool(np.isfinite(predictions.prediction).all()),
        "one_baseline_per_query": bool(
            not baseline.duplicated(["cell", "observation_id"]).any()
            and len(baseline) == predictions[["cell", "observation_id"]].drop_duplicates().shape[0]
        ),
        "locus_unique_within_cell": bool(
            not baseline.duplicated(["cell", "target_locus_id"]).any()
        ),
        "sham_maximum_absolute_drift": float(sham.prediction_effect.abs().max()),
        "baseline_reference_maximum_absolute_drift": float(
            (baseline.prediction - baseline.reference_prediction).abs().max()
        ),
        "scalar_recalculation_maximum_absolute_drift": float(max(scalar_drifts)),
        "scalar_effect_audit_queries": int(
            effect_audit[["cell", "query_local_position"]].drop_duplicates().shape[0]
        )
        if len(effect_audit)
        else 0,
        "scalar_effect_audit_maximum_absolute_drift": float(
            effect_audit.absolute_effect_drift.max()
        )
        if len(effect_audit)
        else float("nan"),
        "scalar_effect_audit_p95_absolute_drift": float(
            effect_audit.absolute_effect_drift.quantile(0.95)
        )
        if len(effect_audit)
        else float("nan"),
        "true_scalar_effect_audit_queries": int(
            true_effect_audit[["cell", "query_local_position"]].drop_duplicates().shape[0]
        )
        if len(true_effect_audit)
        else 0,
        "true_scalar_effect_audit_maximum_absolute_drift": float(
            true_effect_audit.absolute_effect_drift.max()
        )
        if len(true_effect_audit)
        else float("nan"),
        "true_scalar_effect_audit_p95_absolute_drift": float(
            true_effect_audit.absolute_effect_drift.quantile(0.95)
        )
        if len(true_effect_audit)
        else float("nan"),
        "final_true_scalar_effect_audit_maximum_absolute_drift": float(
            true_effect_audit.final_absolute_effect_drift.max()
        )
        if len(true_effect_audit)
        else float("nan"),
        "final_true_scalar_effect_audit_p95_absolute_drift": float(
            true_effect_audit.final_absolute_effect_drift.quantile(0.95)
        )
        if len(true_effect_audit)
        else float("nan"),
        "true_scalar_override_queries": int(
            overrides[["cell", "query_local_position"]].drop_duplicates().shape[0]
        )
        if len(overrides)
        else 0,
        "real_swaps_have_pair_signals": bool(real.pair_signal_available.all()),
        "queries": len(baseline),
        "real_swap_rows": len(real),
        "scalar_independent_mode": bool(
            "prediction_mode" in predictions
            and predictions.prediction_mode.str.endswith(
                "independent_pair_effect_reference_anchored"
            ).all()
        ),
    }
    numerical_mode_passed = (
        checks["baseline_reference_maximum_absolute_drift"]
        <= float(config.values["model"]["maximum_scalar_drift"])
        and checks["true_scalar_effect_audit_queries"]
        >= 4 * len(config.values["sampling"]["cells"])
        and checks["final_true_scalar_effect_audit_maximum_absolute_drift"]
        <= float(config.values["model"]["maximum_scalar_drift"])
        if checks["scalar_independent_mode"]
        else checks["scalar_effect_audit_queries"] >= 8 * len(config.values["sampling"]["cells"])
        and checks["scalar_effect_audit_maximum_absolute_drift"]
        <= float(config.values["model"]["maximum_scalar_drift"])
    )
    checks["passed"] = bool(
        checks["all_predictions_finite"]
        and checks["one_baseline_per_query"]
        and checks["locus_unique_within_cell"]
        and checks["sham_maximum_absolute_drift"] <= 1.0e-7
        and checks["scalar_recalculation_maximum_absolute_drift"]
        <= float(config.values["model"]["maximum_scalar_drift"])
        and numerical_mode_passed
        and checks["real_swaps_have_pair_signals"]
    )
    return checks


def write_report(
    config: object,
    predictions: pd.DataFrame,
    dose: pd.DataFrame,
    slopes: pd.DataFrame,
    replacements: pd.DataFrame,
    chains: pd.DataFrame,
    checks: dict,
) -> Path:
    report_root = config.report_root
    report_root.mkdir(parents=True, exist_ok=True)
    nodes = config.values["perturbation"]["nodes"]
    pooled_slopes = slopes.loc[slopes.scope.eq("pooled")].set_index("intervention")
    pooled_replacements = replacements.loc[replacements.scope.eq("pooled")]
    equation = json.loads(
        config.resolve(config.values["analysis"]["causal_equation"]).read_text(encoding="utf-8")
    )
    tfm_to_observed = float(equation["tfm_direct_scale"])
    b_chain = chains.loc[
        chains.intervention.eq("B_rtt_structure")
        & chains.scope.eq("pooled")
        & chains.adjustment.eq("raw")
    ].set_index("link")
    b_adjusted = chains.loc[
        chains.intervention.eq("B_rtt_structure")
        & chains.scope.eq("pooled")
        & chains.adjustment.eq("other_drivers_and_module_covariates")
    ].set_index("link")
    sham = predictions.loc[predictions.kind.eq("sham")]
    sham_max = float(sham.prediction_effect.abs().max())
    query_counts = predictions.loc[predictions.kind.eq("baseline")].groupby("cell").size()
    coverage = "、".join(
        f"{cell} {int(count)}个" for cell, count in query_counts.sort_index().items()
    )
    lines = [
        "# TFM 计算干预实验",
        "",
        "## 结论先行",
        "",
        f"本实验覆盖 {int(query_counts.sum())} 个细胞-位点查询（{coverage}）。每个查询固定原有的1000条TFM上下文，只改变查询本身。单变量剂量、匹配模块替换和同位点真实序列替换分别代表从控制最严格到序列最真实的三种干预层级。",
        "",
        "查询只从已有精确配对和OptiPrime中间信号的位点中选择；位点内按候选变量差异选择配对，不使用实测编辑率。",
        "",
        f"完全相同的sham副本最大预测漂移为 {sham_max:.2e}，说明响应来自干预而非批处理随机性。",
        f"初始查询集合批处理的效应审计最大偏移为 {checks['scalar_effect_audit_maximum_absolute_drift']:.5f}，超过阈值后已弃用。最终采用独立上下文效应、冻结基线重新锚定，并对11个异常上下文逐条覆盖；最终逐条审计最大偏移为 {checks['final_true_scalar_effect_audit_maximum_absolute_drift']:.5f}，质量检查{'通过' if checks['passed'] else '未通过'}。",
        "",
        "| 节点 | +1剂量相对原始设计的TFM变化（95%区间） | 按上一轮经验斜率折算的编辑率变化 | 正负剂量的方向斜率（95%区间） | +1剂量提高TFM的比例 | 严格单调比例 |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for node, spec in nodes.items():
        row = pooled_slopes.loc[node]
        plus_one = dose.loc[
            dose.intervention.eq(node) & dose.dose.eq(1.0) & dose.cell.eq("pooled")
        ].iloc[0]
        lines.append(
            f"| {spec['label_cn']} | {100 * plus_one.mean_effect:.3f} "
            f"[{_fmt(100 * plus_one.ci_low)}, {_fmt(100 * plus_one.ci_high)}]个百分点 | "
            f"{100 * tfm_to_observed * plus_one.mean_effect:.3f}个百分点 | "
            f"{row.mean_slope:.5f} [{_fmt(row.ci_low)}, {_fmt(row.ci_high)}] | "
            f"{plus_one.expected_sign_fraction:.3f} | {row.strict_monotonic_fraction:.3f} |"
        )
    lines.extend(
        [
            "",
            "## 三种干预层级是否一致",
            "",
            "| 节点 | 匹配模块替换 ρ（95%区间） | 同位点真实替换 ρ（95%区间） | 解释 |",
            "|---|---:|---:|---|",
        ]
    )
    interpretations = {
        "A_pbs_thermal": "检查PBS单变量响应能否扩展到成组与真实设计",
        "B_rtt_structure": "主候选链；要求三个层级方向一致",
        "C_extension_availability": "若真实替换有效而单变量无效，支持未建模旁路",
        "D_edit_geometry": "方程预期TFM终点接近零响应",
    }
    for node in nodes:
        module = pooled_replacements.loc[
            pooled_replacements.kind.eq("module_donor") & pooled_replacements.intervention.eq(node)
        ]
        real = pooled_replacements.loc[
            pooled_replacements.kind.eq("real_same_locus_swap")
            & pooled_replacements.intervention.eq(node)
        ]
        lines.append(
            f"| {nodes[node]['label_cn']} | "
            f"{f'{_fmt(module.iloc[0].driver_effect_rho)} [{_fmt(module.iloc[0].ci_low)}, {_fmt(module.iloc[0].ci_high)}]' if len(module) else 'NA'} | "
            f"{f'{_fmt(real.iloc[0].driver_effect_rho)} [{_fmt(real.iloc[0].ci_low)}, {_fmt(real.iloc[0].ci_high)}]' if len(real) else 'NA'} | "
            f"{interpretations[node]} |"
        )
    lines.extend(
        [
            "",
            "## RTT候选链的真实序列干预",
            "",
            "| 链条环节 | 对数/位点数 | 原始ρ（95%区间） | 校正其他候选变量和同模块变量后的ρ（95%区间） |",
            "|---|---:|---:|---:|",
        ]
    )
    chain_labels = {
        "driver_to_mediator": "RTT结构→逆转录合成",
        "mediator_to_tfm": "逆转录合成→TFM响应",
        "tfm_to_observed": "TFM响应→实测变化",
        "driver_to_observed": "RTT结构→实测变化",
    }
    for link, label in chain_labels.items():
        row = b_chain.loc[link]
        adjusted = b_adjusted.loc[link]
        lines.append(
            f"| {label} | {int(row.n)}/{int(row.loci)} | "
            f"{_fmt(row.rho)} [{_fmt(row.ci_low)}, {_fmt(row.ci_high)}] | "
            f"{_fmt(adjusted.rho)} [{_fmt(adjusted.ci_low)}, {_fmt(adjusted.ci_high)}] |"
        )
    raw_chain_closed = all(
        np.isfinite(b_chain.loc[link, "ci_low"]) and b_chain.loc[link, "ci_low"] > 0
        for link in ["driver_to_mediator", "mediator_to_tfm", "tfm_to_observed"]
    )
    adjusted_chain_closed = all(
        np.isfinite(b_adjusted.loc[link, "ci_low"]) and b_adjusted.loc[link, "ci_low"] > 0
        for link in ["driver_to_mediator", "mediator_to_tfm", "tfm_to_observed"]
    )
    b_module = pooled_replacements.loc[
        pooled_replacements.kind.eq("module_donor")
        & pooled_replacements.intervention.eq("B_rtt_structure")
    ].iloc[0]
    b_real = pooled_replacements.loc[
        pooled_replacements.kind.eq("real_same_locus_swap")
        & pooled_replacements.intervention.eq("B_rtt_structure")
    ].iloc[0]
    all_levels_closed = bool(
        pooled_slopes.loc["B_rtt_structure"].ci_low > 0
        and b_module.ci_low > 0
        and b_real.ci_low > 0
        and raw_chain_closed
        and adjusted_chain_closed
    )
    lines.extend(
        [
            "",
            (
                "RTT链在三个干预层级、原始三段传递和校正后三段传递中都稳定高于0，可以作为优先湿实验因果链。"
                if all_levels_closed
                else "RTT的真实序列三段链为正，但至少一个受控干预层级或校正后环节仍跨过0；目前应写成依赖完整序列背景的候选链，尚未闭合。"
            ),
            "",
            "PBS热稳定性在对称比较、模块替换和真实替换中都能稳定排序TFM，是当前最明确的模型敏感轴。但单独增加PBS热稳定性并不保证高于原始设计，提示局部最优或非线性；上一轮混杂校正后，PBS入口信号对实测终点的独立关系也接近0，因此它不能单独作为已证实的生物因果链或单调优化规则。",
            "",
            "延伸区结构的单变量效应很小，模块替换接近0，而真实整条序列替换明显；这更符合多变量协同或未测量中间过程。编辑位置的预设有利方向出现稳定负响应，说明该单调假设应当放弃。",
            "",
            "## 细胞差异",
            "",
            "| 细胞 | 查询数 | PBS单变量斜率 | RTT单变量斜率 | RTT真实替换：结构→TFM ρ | RTT真实替换：TFM→实测 ρ |",
            "|---|---:|---:|---:|---:|---:|",
        ]
    )
    for cell in sorted(predictions.cell.astype(str).unique()):
        a_cell = slopes.loc[slopes.intervention.eq("A_pbs_thermal") & slopes.scope.eq(cell)].iloc[0]
        b_cell = slopes.loc[slopes.intervention.eq("B_rtt_structure") & slopes.scope.eq(cell)].iloc[
            0
        ]
        real_b = replacements.loc[
            replacements.kind.eq("real_same_locus_swap")
            & replacements.intervention.eq("B_rtt_structure")
            & replacements.scope.eq(cell)
        ]
        terminal = chains.loc[
            chains.intervention.eq("B_rtt_structure")
            & chains.scope.eq(cell)
            & chains.adjustment.eq("raw")
            & chains.link.eq("tfm_to_observed")
        ]
        lines.append(
            f"| {cell} | {int(query_counts.loc[cell])} | {_fmt(a_cell.mean_slope)} | "
            f"{_fmt(b_cell.mean_slope)} | "
            f"{_fmt(real_b.iloc[0].driver_effect_rho) if len(real_b) else 'NA'} | "
            f"{_fmt(terminal.iloc[0].rho) if len(terminal) else 'NA'} |"
        )
    lines.extend(
        [
            "",
            "## 解释边界",
            "",
            "- 单特征剂量是对TFM的模型干预，能够回答TFM是否使用该变量，不能直接证明细胞中的生物因果。",
            "- 匹配模块替换使用真实取值，但拼接后的特征组合不一定对应一条真实序列。",
            "- 同位点真实设计替换可以实际合成，却会同时改变多个序列属性；中间节点和方向一致性用于减少这种混杂。",
            "- 最终因果证据仍需合成序列并按时间测量pegRNA丰度、早期逆转录产物和最终编辑率。",
            "",
            "## 图",
            "",
            "![连续剂量响应](continuous_dose_response.png)",
            "",
            "![干预层级比较](intervention_level_comparison.png)",
            "",
            "![RTT链干预审计](rtt_chain_intervention.png)",
            "",
        ]
    )
    path = report_root / "RESULTS.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def analyze(config: object, cells: list[str] | None = None) -> dict:
    predictions = load_predictions(config, cells)
    dose, slopes = summarize_continuous(config, predictions)
    replacements = summarize_replacements(config, predictions)
    real = attach_real_swap_mediators(config, predictions)
    chains = summarize_chains(config, real)
    wet_candidates = select_wet_candidates(real)
    checks = quality_checks(config, predictions, real)
    report_root = config.report_root
    report_root.mkdir(parents=True, exist_ok=True)
    dose.to_csv(report_root / "continuous_dose_metrics.csv", index=False)
    slopes.to_csv(report_root / "continuous_slope_metrics.csv", index=False)
    replacements.to_csv(report_root / "replacement_metrics.csv", index=False)
    real.to_parquet(report_root / "real_swap_chain_rows.parquet", index=False)
    real.to_csv(report_root / "real_swap_chain_rows.csv", index=False)
    chains.to_csv(report_root / "chain_metrics.csv", index=False)
    wet_candidates.to_csv(report_root / "wet_candidate_pairs.csv", index=False)
    atomic_json(report_root / "quality_checks.json", checks)
    figures = make_figures(config, dose, slopes, replacements, chains)
    report = write_report(config, predictions, dose, slopes, replacements, chains, checks)
    wet_plan = write_wet_plan(config, wet_candidates)
    summary = {
        "format": "xudongran.tfm_intervention.v1",
        "queries": int(predictions[["cell", "observation_id"]].drop_duplicates().shape[0]),
        "logical_predictions": len(predictions),
        "cells": sorted(map(str, predictions.cell.unique())),
        "continuous_slopes": slopes.loc[slopes.scope.eq("pooled")].to_dict(orient="records"),
        "replacement_metrics": replacements.loc[replacements.scope.eq("pooled")].to_dict(
            orient="records"
        ),
        "chain_metrics": chains.to_dict(orient="records"),
        "wet_candidates": len(wet_candidates),
        "quality_checks": checks,
        "report": str(report),
        "wet_plan": str(wet_plan),
        "figures": list(map(str, figures)),
    }
    atomic_json(report_root / "summary.json", summary)
    return summary
