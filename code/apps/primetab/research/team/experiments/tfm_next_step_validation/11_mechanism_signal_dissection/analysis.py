from __future__ import annotations

import hashlib
import math
import warnings
from pathlib import Path
from typing import Callable, Iterable

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import Ridge
from sklearn.model_selection import GroupKFold

from utils import resolve_path, write_json


plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Droid Sans Fallback", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False


def _seed(base: int, *parts: object) -> int:
    digest = hashlib.sha256("\x1f".join(map(str, parts)).encode()).hexdigest()
    return (base + int(digest[:8], 16)) % (2**32 - 1)


def _spearman(x: Iterable[float], y: Iterable[float]) -> tuple[float, float]:
    values = pd.DataFrame({"x": x, "y": y}).replace([np.inf, -np.inf], np.nan).dropna()
    if len(values) < 3 or values.x.nunique() < 2 or values.y.nunique() < 2:
        return float("nan"), float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        result = stats.spearmanr(values.x, values.y)
    return float(result.statistic), float(result.pvalue)


def _cluster_interval(
    frame: pd.DataFrame,
    statistic: Callable[[pd.DataFrame], float],
    iterations: int,
    seed: int,
    level: float,
) -> tuple[float, float]:
    # Reuse positional index arrays. Repeated pd.concat calls dominate runtime for
    # locus-level bootstraps and are unnecessary because iloc preserves repeated
    # rows when a locus is sampled more than once.
    group_indices = [
        np.asarray(indices, dtype=int)
        for indices in frame.reset_index(drop=True).groupby("target_locus_id", sort=False).indices.values()
    ]
    if len(group_indices) < 2:
        return float("nan"), float("nan")
    clean = frame.reset_index(drop=True)
    rng = np.random.default_rng(seed)
    estimates = []
    for _ in range(iterations):
        sampled = rng.integers(0, len(group_indices), size=len(group_indices))
        positions = np.concatenate([group_indices[index] for index in sampled])
        boot = clean.iloc[positions]
        value = statistic(boot)
        if np.isfinite(value):
            estimates.append(value)
    if len(estimates) < max(20, iterations // 5):
        return float("nan"), float("nan")
    alpha = (1.0 - level) / 2.0
    return tuple(map(float, np.quantile(estimates, [alpha, 1.0 - alpha])))


def select_maximum_contrast(
    frame: pd.DataFrame,
    feature_column: str,
    unit_columns: list[str],
) -> pd.DataFrame:
    valid = frame.replace([np.inf, -np.inf], np.nan).dropna(subset=[feature_column]).copy()
    valid = valid.loc[valid[feature_column].abs().gt(1.0e-12)]
    if valid.empty:
        return valid
    valid["_contrast_size"] = valid[feature_column].abs()
    selected = (
        valid.sort_values(
            [*unit_columns, "_contrast_size", "pair_id"],
            ascending=[True] * len(unit_columns) + [False, True],
        )
        .groupby(unit_columns, sort=False, group_keys=False)
        .head(1)
        .drop(columns="_contrast_size")
    )
    if selected.duplicated(unit_columns).any():
        raise AssertionError("feature contrast selection produced duplicate experimental units")
    return selected.reset_index(drop=True)


def _all_features(config: dict) -> list[str]:
    features: set[str] = set()
    for hypothesis in config["hypotheses"]:
        features.add(hypothesis["primary_feature"])
        features.update(hypothesis["module_features"])
        features.update(hypothesis["nuisance_features"])
    return sorted(features)


def build_feature_deltas(config: dict) -> pd.DataFrame:
    paths = config["paths"]
    pairs = pd.read_parquet(resolve_path(paths["pair_signals"]))
    if config["analysis"].get("exact_context_only", True):
        pairs = pairs.loc[pairs.exact_context].copy()
    features = _all_features(config)
    wide = pd.read_parquet(
        resolve_path(paths["wide_table"]), columns=["observation_id", *features]
    )
    if wide.observation_id.duplicated().any():
        duplicates = int(wide.observation_id.duplicated().sum())
        raise ValueError(f"wide table contains {duplicates} duplicate observation IDs")
    first = wide.rename(columns={feature: f"first__{feature}" for feature in features})
    second = wide.rename(
        columns={
            "observation_id": "donor_observation_id",
            **{feature: f"second__{feature}" for feature in features},
        }
    )
    result = pairs.merge(first, on="observation_id", how="left", validate="many_to_one")
    result = result.merge(second, on="donor_observation_id", how="left", validate="many_to_one")
    for feature in features:
        left = pd.to_numeric(result[f"first__{feature}"], errors="coerce")
        right = pd.to_numeric(result[f"second__{feature}"], errors="coerce")
        result[f"delta__{feature}"] = left - right
    keep_raw = [column for column in result if not column.startswith(("first__", "second__"))]
    result = result[keep_raw]
    run_root = resolve_path(paths["run_root"])
    run_root.mkdir(parents=True, exist_ok=True)
    result.to_parquet(run_root / "pair_feature_deltas.parquet", index=False)
    result.to_csv(run_root / "pair_feature_deltas.csv", index=False)
    return result


def _correlation_record(
    frame: pd.DataFrame,
    x: str,
    y: str,
    iterations: int,
    seed: int,
    level: float,
    with_interval: bool,
) -> dict[str, float | int]:
    values = frame[["target_locus_id", x, y]].replace([np.inf, -np.inf], np.nan).dropna()
    rho, pvalue = _spearman(values[x], values[y])
    low = high = float("nan")
    if with_interval and len(values) >= 3:
        low, high = _cluster_interval(
            values,
            lambda sample: _spearman(sample[x], sample[y])[0],
            iterations,
            seed,
            level,
        )
    return {
        "n": int(len(values)),
        "loci": int(values.target_locus_id.nunique()),
        "rho": rho,
        "pvalue": pvalue,
        "ci_low": low,
        "ci_high": high,
    }


def marginal_associations(config: dict, contrasts: pd.DataFrame) -> pd.DataFrame:
    analysis = config["analysis"]
    processes = config["processes"]
    rows = []
    for hypothesis in config["hypotheses"]:
        feature = hypothesis["primary_feature"]
        feature_column = f"delta__{feature}"
        selected = select_maximum_contrast(contrasts, feature_column, analysis["unit_columns"])
        outcomes = list(
            dict.fromkeys(
                [
                    processes[hypothesis["intended_process"]],
                    *[processes[name] for name in hypothesis["competing_processes"]],
                    "observed_delta",
                    "tfm",
                ]
            )
        )
        for split in ["discovery", "validation"]:
            split_frame = selected.loc[selected.split.eq(split)]
            scopes = [("pooled", split_frame)] + [
                (cell, split_frame.loc[split_frame.cell.eq(cell)])
                for cell in sorted(split_frame.cell.unique())
            ]
            for scope, scope_frame in scopes:
                for outcome in outcomes:
                    record = _correlation_record(
                        scope_frame,
                        feature_column,
                        outcome,
                        int(analysis["bootstrap_iterations"]),
                        _seed(analysis["bootstrap_seed"], hypothesis["id"], split, scope, outcome),
                        float(analysis["ci_level"]),
                        with_interval=scope == "pooled",
                    )
                    rows.append(
                        {
                            "hypothesis": hypothesis["id"],
                            "label_cn": hypothesis["label_cn"],
                            "feature": feature,
                            "intended_process": hypothesis["intended_process"],
                            "split": split,
                            "scope": scope,
                            "outcome": outcome,
                            **record,
                        }
                    )
    return pd.DataFrame(rows)


def process_specificity(config: dict, contrasts: pd.DataFrame) -> pd.DataFrame:
    analysis = config["analysis"]
    processes = config["processes"]
    rows = []
    for hypothesis in config["hypotheses"]:
        feature_column = f"delta__{hypothesis['primary_feature']}"
        selected = select_maximum_contrast(contrasts, feature_column, analysis["unit_columns"])
        target = processes[hypothesis["intended_process"]]
        competitors = [processes[name] for name in hypothesis["competing_processes"]]

        def statistic(frame: pd.DataFrame) -> float:
            intended = abs(_spearman(frame[feature_column], frame[target])[0])
            alternatives = [abs(_spearman(frame[feature_column], frame[column])[0]) for column in competitors]
            alternatives = [value for value in alternatives if np.isfinite(value)]
            return intended - max(alternatives) if alternatives and np.isfinite(intended) else float("nan")

        for split in ["discovery", "validation"]:
            frame = selected.loc[selected.split.eq(split)].dropna(subset=[feature_column, target])
            point = statistic(frame)
            low, high = _cluster_interval(
                frame[["target_locus_id", feature_column, target, *competitors]].dropna(
                    subset=[feature_column, target]
                ),
                statistic,
                int(analysis["bootstrap_iterations"]),
                _seed(analysis["bootstrap_seed"], hypothesis["id"], split, "specificity"),
                float(analysis["ci_level"]),
            )
            rows.append(
                {
                    "hypothesis": hypothesis["id"],
                    "split": split,
                    "n": len(frame),
                    "loci": frame.target_locus_id.nunique(),
                    "specificity_margin": point,
                    "ci_low": low,
                    "ci_high": high,
                }
            )
    return pd.DataFrame(rows)


def matched_sensitivity(config: dict, contrasts: pd.DataFrame) -> pd.DataFrame:
    """Post-validation audit using exact nuisance-matched natural contrasts."""
    analysis = config["analysis"]
    processes = config["processes"]
    matching = config.get("posthoc_matched_sensitivity", {})
    rows = []
    for hypothesis in config["hypotheses"]:
        matched_features = list(matching.get(hypothesis["id"], []))
        if not matched_features:
            continue
        feature_column = f"delta__{hypothesis['primary_feature']}"
        mask = np.ones(len(contrasts), dtype=bool)
        for feature in matched_features:
            values = pd.to_numeric(contrasts[f"delta__{feature}"], errors="coerce")
            mask &= np.isclose(values, 0.0, atol=1.0e-9, equal_nan=False)
        selected = select_maximum_contrast(
            contrasts.loc[mask], feature_column, analysis["unit_columns"]
        )
        intended = processes[hypothesis["intended_process"]]
        for split in ["discovery", "validation"]:
            frame = selected.loc[selected.split.eq(split)]
            for outcome in [intended, "observed_delta", "tfm"]:
                record = _correlation_record(
                    frame,
                    feature_column,
                    outcome,
                    int(analysis["bootstrap_iterations"]),
                    _seed(analysis["bootstrap_seed"], hypothesis["id"], "matched", split, outcome),
                    float(analysis["ci_level"]),
                    with_interval=False,
                )
                rows.append(
                    {
                        "hypothesis": hypothesis["id"],
                        "split": split,
                        "matched_features": ";".join(matched_features),
                        "outcome": outcome,
                        "cell_counts": ";".join(
                            f"{cell}:{count}" for cell, count in frame.cell.value_counts().items()
                        ),
                        **record,
                    }
                )
    return pd.DataFrame(rows)


def _make_design(
    train: pd.DataFrame,
    validation: pd.DataFrame,
    predictors: list[str],
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    train_parts = []
    validation_parts = []
    names = []
    for column in predictors:
        train_values = pd.to_numeric(train[column], errors="coerce").replace([np.inf, -np.inf], np.nan)
        validation_values = pd.to_numeric(validation[column], errors="coerce").replace(
            [np.inf, -np.inf], np.nan
        )
        median = float(train_values.median()) if train_values.notna().any() else 0.0
        train_values = train_values.fillna(median).to_numpy(dtype=float)
        validation_values = validation_values.fillna(median).to_numpy(dtype=float)
        mean = float(train_values.mean())
        scale = float(train_values.std())
        if not np.isfinite(scale) or scale < 1.0e-12:
            scale = 1.0
        train_parts.append((train_values - mean) / scale)
        validation_parts.append((validation_values - mean) / scale)
        names.append(column)
    cells = sorted(set(train.cell.astype(str)) | set(validation.cell.astype(str)))
    for cell in cells[1:]:
        train_parts.append(train.cell.astype(str).eq(cell).to_numpy(dtype=float))
        validation_parts.append(validation.cell.astype(str).eq(cell).to_numpy(dtype=float))
        names.append(f"cell={cell}")
    if not train_parts:
        return np.zeros((len(train), 0)), np.zeros((len(validation), 0)), names
    return np.column_stack(train_parts), np.column_stack(validation_parts), names


def _best_alpha(
    matrix: np.ndarray,
    outcome: np.ndarray,
    groups: np.ndarray,
    alphas: list[float],
    folds: int,
) -> float:
    unique = np.unique(groups)
    if len(unique) < 2 or matrix.shape[1] == 0:
        return float(alphas[0])
    splitter = GroupKFold(n_splits=min(folds, len(unique)))
    losses = []
    for alpha in alphas:
        fold_losses = []
        for train_index, test_index in splitter.split(matrix, outcome, groups):
            model = Ridge(alpha=float(alpha)).fit(matrix[train_index], outcome[train_index])
            prediction = model.predict(matrix[test_index])
            fold_losses.append(float(np.mean((outcome[test_index] - prediction) ** 2)))
        losses.append((float(np.mean(fold_losses)), float(alpha)))
    return min(losses)[1]


def crossfit_residuals(
    discovery: pd.DataFrame,
    validation: pd.DataFrame,
    outcome: str,
    predictors: list[str],
    alphas: list[float],
    folds: int,
) -> tuple[np.ndarray, np.ndarray, float]:
    matrix, validation_matrix, _ = _make_design(discovery, validation, predictors)
    y = pd.to_numeric(discovery[outcome], errors="coerce").to_numpy(dtype=float)
    validation_y = pd.to_numeric(validation[outcome], errors="coerce").to_numpy(dtype=float)
    groups = discovery.target_locus_id.astype(str).to_numpy()
    alpha = _best_alpha(matrix, y, groups, alphas, folds)
    if matrix.shape[1] == 0:
        center = float(np.mean(y))
        return y - center, validation_y - center, alpha
    unique = np.unique(groups)
    oof = np.zeros(len(discovery), dtype=float)
    if len(unique) >= 2:
        splitter = GroupKFold(n_splits=min(folds, len(unique)))
        for train_index, test_index in splitter.split(matrix, y, groups):
            model = Ridge(alpha=alpha).fit(matrix[train_index], y[train_index])
            oof[test_index] = model.predict(matrix[test_index])
    else:
        oof[:] = float(np.mean(y))
    model = Ridge(alpha=alpha).fit(matrix, y)
    validation_prediction = model.predict(validation_matrix)
    return y - oof, validation_y - validation_prediction, alpha


def _residual_metric(
    frame: pd.DataFrame,
    x: np.ndarray,
    y: np.ndarray,
    iterations: int,
    seed: int,
    level: float,
) -> dict[str, float | int]:
    values = frame[["target_locus_id"]].copy()
    values["x"] = x
    values["y"] = y
    return _correlation_record(values, "x", "y", iterations, seed, level, True)


def conditional_associations(config: dict, contrasts: pd.DataFrame) -> pd.DataFrame:
    analysis = config["analysis"]
    processes = config["processes"]
    alphas = list(map(float, analysis["ridge_alphas"]))
    folds = int(analysis["cross_validation_folds"])
    rows = []
    for hypothesis in config["hypotheses"]:
        feature_column = f"delta__{hypothesis['primary_feature']}"
        nuisance = [f"delta__{feature}" for feature in hypothesis["nuisance_features"]]
        intended = processes[hypothesis["intended_process"]]
        competitors = [processes[name] for name in hypothesis["competing_processes"]]
        selected = select_maximum_contrast(contrasts, feature_column, analysis["unit_columns"])
        required = [feature_column, intended, "observed_delta"]
        selected = selected.dropna(subset=required).reset_index(drop=True)
        discovery = selected.loc[selected.split.eq("discovery")].reset_index(drop=True)
        validation = selected.loc[selected.split.eq("validation")].reset_index(drop=True)
        if discovery.empty or validation.empty:
            continue
        x_d, x_v, alpha_x = crossfit_residuals(
            discovery, validation, feature_column, nuisance, alphas, folds
        )
        process_d, process_v, alpha_process = crossfit_residuals(
            discovery, validation, intended, nuisance, alphas, folds
        )
        unique_d, unique_v, alpha_unique = crossfit_residuals(
            discovery, validation, intended, [*nuisance, *competitors], alphas, folds
        )
        observed_d, observed_v, alpha_observed = crossfit_residuals(
            discovery, validation, "observed_delta", nuisance, alphas, folds
        )
        postprocess_d, postprocess_v, alpha_postprocess = crossfit_residuals(
            discovery, validation, "observed_delta", [*nuisance, intended], alphas, folds
        )
        metrics = {
            "nuisance_adjusted_feature_process": (x_d, process_d, x_v, process_v),
            "stage_specific_feature_process": (x_d, unique_d, x_v, unique_v),
            "nuisance_adjusted_feature_observed": (x_d, observed_d, x_v, observed_v),
            "feature_observed_after_process": (x_d, postprocess_d, x_v, postprocess_v),
            "nuisance_adjusted_process_observed": (
                process_d,
                observed_d,
                process_v,
                observed_v,
            ),
        }
        for metric, arrays in metrics.items():
            for split, frame, x, y in [
                ("discovery", discovery, arrays[0], arrays[1]),
                ("validation", validation, arrays[2], arrays[3]),
            ]:
                record = _residual_metric(
                    frame,
                    x,
                    y,
                    int(analysis["bootstrap_iterations"]),
                    _seed(analysis["bootstrap_seed"], hypothesis["id"], metric, split),
                    float(analysis["ci_level"]),
                )
                rows.append(
                    {
                        "hypothesis": hypothesis["id"],
                        "label_cn": hypothesis["label_cn"],
                        "split": split,
                        "metric": metric,
                        **record,
                        "alpha_feature": alpha_x,
                        "alpha_process": alpha_process,
                        "alpha_stage_specific": alpha_unique,
                        "alpha_observed": alpha_observed,
                        "alpha_observed_after_process": alpha_postprocess,
                    }
                )
    return pd.DataFrame(rows)


def _module_selection(
    contrasts: pd.DataFrame,
    features: list[str],
    unit_columns: list[str],
) -> tuple[pd.DataFrame, list[str], dict[str, float]]:
    columns = [f"delta__{feature}" for feature in features]
    discovery = contrasts.loc[contrasts.split.eq("discovery")]
    scales = {}
    components = []
    for column in columns:
        values = pd.to_numeric(discovery[column], errors="coerce")
        q25, q75 = values.quantile([0.25, 0.75])
        scale = float(q75 - q25)
        if not np.isfinite(scale) or scale < 1.0e-12:
            scale = float(values.std())
        if not np.isfinite(scale) or scale < 1.0e-12:
            scale = 1.0
        scales[column] = scale
        components.append((pd.to_numeric(contrasts[column], errors="coerce") / scale) ** 2)
    distance = pd.concat(components, axis=1).mean(axis=1, skipna=True).pow(0.5)
    frame = contrasts.copy()
    frame["module_distance"] = distance
    selected = select_maximum_contrast(frame, "module_distance", unit_columns)
    return selected, columns, scales


def module_scores(config: dict, contrasts: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    analysis = config["analysis"]
    processes = config["processes"]
    alphas = list(map(float, analysis["ridge_alphas"]))
    folds = int(analysis["cross_validation_folds"])
    metric_rows = []
    coefficient_rows = []
    for hypothesis in config["hypotheses"]:
        selected, columns, _ = _module_selection(
            contrasts, hypothesis["module_features"], analysis["unit_columns"]
        )
        intended = processes[hypothesis["intended_process"]]
        competitors = [processes[name] for name in hypothesis["competing_processes"]]
        selected = selected.dropna(subset=[intended]).reset_index(drop=True)
        discovery = selected.loc[selected.split.eq("discovery")].reset_index(drop=True)
        validation = selected.loc[selected.split.eq("validation")].reset_index(drop=True)
        if discovery.empty or validation.empty:
            continue
        matrix, validation_matrix, names = _make_design(discovery, validation, columns)
        y = discovery[intended].to_numpy(dtype=float)
        groups = discovery.target_locus_id.astype(str).to_numpy()
        alpha = _best_alpha(matrix, y, groups, alphas, folds)
        unique = np.unique(groups)
        discovery_score = np.zeros(len(discovery), dtype=float)
        if len(unique) >= 2:
            splitter = GroupKFold(n_splits=min(folds, len(unique)))
            for train_index, test_index in splitter.split(matrix, y, groups):
                model = Ridge(alpha=alpha).fit(matrix[train_index], y[train_index])
                discovery_score[test_index] = model.predict(matrix[test_index])
        else:
            discovery_score[:] = float(np.mean(y))
        model = Ridge(alpha=alpha).fit(matrix, y)
        validation_score = model.predict(validation_matrix)
        for name, coefficient in zip(names, model.coef_):
            coefficient_rows.append(
                {
                    "hypothesis": hypothesis["id"],
                    "feature": name.removeprefix("delta__"),
                    "coefficient": float(coefficient),
                    "alpha": alpha,
                }
            )
        for split, frame, score in [
            ("discovery", discovery, discovery_score),
            ("validation", validation, validation_score),
        ]:
            scored = frame[["target_locus_id", intended, *competitors, "observed_delta", "tfm"]].copy()
            scored["module_score"] = score
            for outcome in [intended, *competitors, "observed_delta", "tfm"]:
                record = _correlation_record(
                    scored,
                    "module_score",
                    outcome,
                    int(analysis["bootstrap_iterations"]),
                    _seed(analysis["bootstrap_seed"], hypothesis["id"], "module", split, outcome),
                    float(analysis["ci_level"]),
                    True,
                )
                metric_rows.append(
                    {
                        "hypothesis": hypothesis["id"],
                        "split": split,
                        "outcome": outcome,
                        "alpha": alpha,
                        **record,
                    }
                )
    return pd.DataFrame(metric_rows), pd.DataFrame(coefficient_rows)


def _expected_sign(hypothesis: dict) -> int:
    return 1 if hypothesis["expected_direction"] == "positive" else -1


def classify_hypotheses(
    config: dict,
    marginal: pd.DataFrame,
    conditional: pd.DataFrame,
) -> pd.DataFrame:
    processes = config["processes"]
    analysis = config["analysis"]
    rows = []
    for hypothesis in config["hypotheses"]:
        expected = _expected_sign(hypothesis)
        intended = processes[hypothesis["intended_process"]]
        primary = marginal.loc[
            marginal.hypothesis.eq(hypothesis["id"])
            & marginal.scope.eq("pooled")
            & marginal.outcome.eq(intended)
        ].set_index("split")
        observed = marginal.loc[
            marginal.hypothesis.eq(hypothesis["id"])
            & marginal.scope.eq("pooled")
            & marginal.outcome.eq("observed_delta")
        ].set_index("split")
        cell = marginal.loc[
            marginal.hypothesis.eq(hypothesis["id"])
            & marginal.split.eq("validation")
            & marginal.scope.ne("pooled")
            & marginal.outcome.eq(intended)
        ]
        cond = conditional.loc[
            conditional.hypothesis.eq(hypothesis["id"])
            & conditional.split.eq("validation")
        ].set_index("metric")
        validation = primary.loc["validation"]
        enough = (
            validation["n"] >= int(analysis["minimum_validation_contrasts"])
            and validation["loci"] >= int(analysis["minimum_validation_loci"])
        )
        sign_replicated = (
            expected * primary.loc["discovery", "rho"] > 0
            and expected * validation["rho"] > 0
        )
        process_ci = expected * validation["ci_low"] > 0 if expected > 0 else expected * validation["ci_high"] > 0
        adjusted = cond.loc["nuisance_adjusted_feature_process"]
        adjusted_ci = expected * adjusted["ci_low"] > 0 if expected > 0 else expected * adjusted["ci_high"] > 0
        stage = cond.loc["stage_specific_feature_process"]
        stage_ci = expected * stage["ci_low"] > 0 if expected > 0 else expected * stage["ci_high"] > 0
        observed_replication = expected * observed.loc["validation", "rho"] > 0
        adjusted_observed = cond.loc["nuisance_adjusted_feature_observed"]
        adjusted_observed_ci = (
            expected * adjusted_observed["ci_low"] > 0
            if expected > 0
            else expected * adjusted_observed["ci_high"] > 0
        )
        process_observed = cond.loc["nuisance_adjusted_process_observed"]
        process_observed_ci = process_observed["ci_low"] > 0
        cells_same = int((expected * cell.rho > 0).sum())
        process_mapping = bool(enough and sign_replicated and process_ci)
        conditional_mapping = bool(process_mapping and adjusted_ci)
        stage_specific = bool(conditional_mapping and stage_ci)
        biological = bool(
            conditional_mapping
            and observed_replication
            and cells_same >= int(analysis["minimum_cells_same_direction"])
        )
        if not enough:
            verdict = "样本不足"
        elif stage_specific and biological:
            verdict = "稳定且步骤特异的生物学线索"
        elif conditional_mapping and biological:
            verdict = "稳定的通路线索，步骤特异性不足"
        elif conditional_mapping:
            verdict = "仅支持模型内部机制映射"
        elif process_mapping:
            verdict = "主要由协变量解释"
        else:
            verdict = "未复现"
        if not enough:
            interpretation = "正交数据不足，优先补实验"
        elif conditional_mapping and stage_specific and adjusted_observed_ci:
            interpretation = "步骤特异映射和独立实测效应均支持"
        elif conditional_mapping and stage_specific and process_observed_ci:
            interpretation = "步骤链条支持，特征到实测的直接证据偏弱"
        elif conditional_mapping and stage_specific and observed_replication:
            interpretation = "模型步骤映射稳定；实测效应与协变量不可分"
        elif (not conditional_mapping) and adjusted_observed_ci:
            interpretation = "存在模型未表示的实测机制线索"
        elif conditional_mapping:
            interpretation = "仅支持模型内部机制映射"
        else:
            interpretation = "预设机制未复现"
        rows.append(
            {
                "hypothesis": hypothesis["id"],
                "label_cn": hypothesis["label_cn"],
                "validation_n": int(validation["n"]),
                "validation_loci": int(validation["loci"]),
                "marginal_process_rho": validation["rho"],
                "marginal_process_ci_low": validation["ci_low"],
                "marginal_process_ci_high": validation["ci_high"],
                "adjusted_process_rho": adjusted["rho"],
                "adjusted_process_ci_low": adjusted["ci_low"],
                "adjusted_process_ci_high": adjusted["ci_high"],
                "stage_specific_rho": stage["rho"],
                "stage_specific_ci_low": stage["ci_low"],
                "stage_specific_ci_high": stage["ci_high"],
                "observed_rho": observed.loc["validation", "rho"],
                "adjusted_observed_rho": adjusted_observed["rho"],
                "adjusted_observed_ci_low": adjusted_observed["ci_low"],
                "adjusted_observed_ci_high": adjusted_observed["ci_high"],
                "process_observed_rho": process_observed["rho"],
                "process_observed_ci_low": process_observed["ci_low"],
                "process_observed_ci_high": process_observed["ci_high"],
                "adjusted_observed_support": bool(adjusted_observed_ci),
                "process_observed_support": bool(process_observed_ci),
                "cells_same_direction": cells_same,
                "process_mapping": process_mapping,
                "conditional_mapping": conditional_mapping,
                "stage_specific_mapping": stage_specific,
                "biological_clue": biological,
                "verdict": verdict,
                "posthoc_mechanism_interpretation": interpretation,
            }
        )
    return pd.DataFrame(rows)


def _fmt(value: float) -> str:
    return "NA" if not np.isfinite(value) else f"{value:.3f}"


def make_figures(
    config: dict,
    marginal: pd.DataFrame,
    conditional: pd.DataFrame,
    verdicts: pd.DataFrame,
) -> list[Path]:
    report_root = resolve_path(config["paths"]["report_root"])
    report_root.mkdir(parents=True, exist_ok=True)
    label_map = {item["id"]: item["label_cn"] for item in config["hypotheses"]}

    metric_order = [
        "marginal",
        "nuisance_adjusted_feature_process",
        "stage_specific_feature_process",
        "nuisance_adjusted_feature_observed",
    ]
    metric_labels = ["原始→过程", "去除长度/组成", "去除其他过程", "去除协变量→实测"]
    fig, axes = plt.subplots(2, 2, figsize=(12, 8), sharex=True)
    for axis, hypothesis in zip(axes.flat, config["hypotheses"]):
        intended = config["processes"][hypothesis["intended_process"]]
        raw = marginal.loc[
            marginal.hypothesis.eq(hypothesis["id"])
            & marginal.split.eq("validation")
            & marginal.scope.eq("pooled")
            & marginal.outcome.eq(intended)
        ].iloc[0]
        values = [(raw.rho, raw.ci_low, raw.ci_high)]
        for metric in metric_order[1:]:
            row = conditional.loc[
                conditional.hypothesis.eq(hypothesis["id"])
                & conditional.split.eq("validation")
                & conditional.metric.eq(metric)
            ].iloc[0]
            values.append((row.rho, row.ci_low, row.ci_high))
        y = np.arange(len(values))
        rho = np.asarray([item[0] for item in values])
        low = np.asarray([item[1] for item in values])
        high = np.asarray([item[2] for item in values])
        axis.errorbar(rho, y, xerr=[rho - low, high - rho], fmt="o", capsize=3)
        axis.axvline(0, color="black", linewidth=0.8, alpha=0.5)
        axis.set_yticks(y, metric_labels)
        axis.invert_yaxis()
        axis.set_title(label_map[hypothesis["id"]])
        axis.grid(axis="x", alpha=0.2)
    fig.supxlabel("Spearman相关系数（按靶位点重采样的95%区间）")
    fig.tight_layout()
    evidence_path = report_root / "mechanism_evidence.png"
    fig.savefig(evidence_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    intended_rows = []
    for hypothesis in config["hypotheses"]:
        intended = config["processes"][hypothesis["intended_process"]]
        subset = marginal.loc[
            marginal.hypothesis.eq(hypothesis["id"])
            & marginal.split.eq("validation")
            & marginal.scope.ne("pooled")
            & marginal.outcome.eq(intended)
        ].copy()
        subset["label_cn"] = hypothesis["label_cn"]
        intended_rows.append(subset)
    cells = pd.concat(intended_rows, ignore_index=True)
    pivot = cells.pivot(index="label_cn", columns="scope", values="rho")
    fig, axis = plt.subplots(figsize=(8, 4.5))
    image = axis.imshow(pivot.to_numpy(), cmap="coolwarm", vmin=-1, vmax=1, aspect="auto")
    axis.set_xticks(np.arange(len(pivot.columns)), pivot.columns)
    axis.set_yticks(np.arange(len(pivot.index)), pivot.index)
    for i in range(len(pivot.index)):
        for j in range(len(pivot.columns)):
            value = pivot.iloc[i, j]
            axis.text(j, i, _fmt(value), ha="center", va="center", fontsize=9)
    axis.set_title("验证集：各细胞中的特征→目标过程关联")
    fig.colorbar(image, ax=axis, label="Spearman相关系数")
    fig.tight_layout()
    cell_path = report_root / "cell_heterogeneity.png"
    fig.savefig(cell_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return [evidence_path, cell_path]


def write_report(
    config: dict,
    marginal: pd.DataFrame,
    conditional: pd.DataFrame,
    specificity: pd.DataFrame,
    module_metrics: pd.DataFrame,
    module_coefficients: pd.DataFrame,
    matched: pd.DataFrame,
    verdicts: pd.DataFrame,
) -> Path:
    report_root = resolve_path(config["paths"]["report_root"])
    report_root.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 机制信号拆解结果",
        "",
        "## 结论先行",
        "",
        "本实验的目标是寻找可检验的机制路径。所有比较均发生在同一细胞、同一靶位点、同一条件和同一编辑类型内；验证集按靶位点完全隔离。OptiPrime 的速率是模型内部的反应步骤信号，因此单独出现高相关只说明模型如何路由输入。只有在去除长度/组成等共同变化后仍然成立，并且与实测编辑率同向复现，才被标记为生物学线索。",
        "",
        "| 假说 | 验证对数/位点数 | 原始特征→过程 | 去除长度/组成 | 去除其他过程 | 去协变量后→实测 | 机制审计结论 |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in verdicts.itertuples(index=False):
        lines.append(
            f"| {row.label_cn} | {row.validation_n}/{row.validation_loci} | "
            f"{_fmt(row.marginal_process_rho)} [{_fmt(row.marginal_process_ci_low)}, {_fmt(row.marginal_process_ci_high)}] | "
            f"{_fmt(row.adjusted_process_rho)} [{_fmt(row.adjusted_process_ci_low)}, {_fmt(row.adjusted_process_ci_high)}] | "
            f"{_fmt(row.stage_specific_rho)} [{_fmt(row.stage_specific_ci_low)}, {_fmt(row.stage_specific_ci_high)}] | "
            f"{_fmt(row.adjusted_observed_rho)} [{_fmt(row.adjusted_observed_ci_low)}, {_fmt(row.adjusted_observed_ci_high)}] | {row.posthoc_mechanism_interpretation} |"
        )
    lines.extend(["", "## 每条假说告诉了我们什么", ""])
    processes = config["processes"]
    for hypothesis in config["hypotheses"]:
        verdict = verdicts.loc[verdicts.hypothesis.eq(hypothesis["id"])].iloc[0]
        specific = specificity.loc[
            specificity.hypothesis.eq(hypothesis["id"])
            & specificity.split.eq("validation")
        ].iloc[0]
        intended = processes[hypothesis["intended_process"]]
        module = module_metrics.loc[
            module_metrics.hypothesis.eq(hypothesis["id"])
            & module_metrics.split.eq("validation")
            & module_metrics.outcome.eq(intended)
        ].iloc[0]
        coefs = module_coefficients.loc[
            module_coefficients.hypothesis.eq(hypothesis["id"])
            & ~module_coefficients.feature.str.startswith("cell=")
        ].copy()
        coefs["magnitude"] = coefs.coefficient.abs()
        top = coefs.sort_values("magnitude", ascending=False).head(3)
        terms = "、".join(f"{r.feature}({_fmt(r.coefficient)})" for r in top.itertuples())
        lines.extend(
            [
                f"### {hypothesis['label_cn']}",
                "",
                f"- 冻结规则的判定：{verdict.verdict}。验证后机制审计：{verdict.posthoc_mechanism_interpretation}。",
                f"- 目标过程相对竞争过程的特异性余量为 {_fmt(specific.specificity_margin)}，95%区间 [{_fmt(specific.ci_low)}, {_fmt(specific.ci_high)}]。正值表示更偏向预先指定的反应步骤。",
                f"- 由该模块特征组合得到的过程轴，在验证集与目标过程的相关系数为 {_fmt(module.rho)}。组合中绝对权重最大的项是：{terms}。",
                f"- 可证伪湿实验：{hypothesis['wet_test']}",
                "",
            ]
        )
    lines.extend(
        [
            "## 严格自然匹配揭示的可识别性缺口",
            "",
            "这是验证结束后增加的敏感性审计，不改变上面的冻结判定。它只保留协变量完全相同的自然序列对，用来检查现有数据能否真正拆开相关变量。",
            "",
            "| 假说 | 完全匹配的变量 | 发现集对数/位点 | 验证集对数/位点 | 验证细胞分布 | 验证特征→过程 | 验证特征→实测 |",
            "|---|---|---:|---:|---|---:|---:|",
        ]
    )
    for hypothesis in config["hypotheses"]:
        subset = matched.loc[matched.hypothesis.eq(hypothesis["id"])]
        intended = processes[hypothesis["intended_process"]]
        discovery = subset.loc[
            subset.split.eq("discovery") & subset.outcome.eq(intended)
        ].iloc[0]
        validation = subset.loc[
            subset.split.eq("validation") & subset.outcome.eq(intended)
        ].iloc[0]
        observed = subset.loc[
            subset.split.eq("validation") & subset.outcome.eq("observed_delta")
        ].iloc[0]
        lines.append(
            f"| {hypothesis['label_cn']} | {validation.matched_features} | "
            f"{discovery.n}/{discovery.loci} | {validation.n}/{validation.loci} | "
            f"{validation.cell_counts or '-'} | {_fmt(validation.rho)} | {_fmt(observed.rho)} |"
        )
    lines.extend(
        [
            "",
            "PBS 线没有任何“PBS长度和GC完全相同、熔解温度仍变化”的自然序列对。因此当前数据能确认一个 PBS 设计轴，却无法把长度、GC和最近邻碱基排列造成的热稳定性彼此拆开。RTT、整段延伸区和编辑几何也只有个位数严格匹配对，不能承担定论。这个缺口直接定义了下一轮湿实验的正交设计。",
            "",
        ]
    )
    lines.extend(
        [
            "## 信号运算中最有解释力的部分",
            "",
            "1. **同位点差值**：消除了位点本身、细胞和实验条件的大量背景差异。",
            "2. **协变量残差**：从候选特征和目标过程两边同时去除长度、GC比例等共同变化，用来判断一个信号是否只是代理变量。",
            "3. **步骤特异残差**：从目标速率中去除其他反应步骤能够解释的部分。它回答“这个变量更像是在影响哪一步”，比把所有速率直接相加更适合机制分析。",
            "4. **发现集拟合、验证集冻结**：模块权重和残差公式只在发现集学习，再原样用于未见靶位点。",
            "",
            "## 重要限制",
            "",
            "- OptiPrime 的 `pe_on` 模型输入本身包含 PBS 熔解温度、PBS长度和GC数；`syn` 模型输入包含细胞类型、RTT长度、碱基计数和RTT折叠能量。因此特征到速率的强关联部分来自模型结构，不能单独作为生物机制证据。",
            "- 条件残差分析只能降低已记录协变量的混杂，仍不能替代正交设计的扰动实验。",
            "- 修复/MMR路径的同位点几何变化可能很少；如果判为样本不足，应作为新实验设计目标，而不是据此否定机制。",
            "- 当前跨细胞结论只覆盖 A549、HeLa 和 K562 的精确 OptiPrime 条件。",
            "",
            "## 图",
            "",
            "![机制证据](mechanism_evidence.png)",
            "",
            "![细胞异质性](cell_heterogeneity.png)",
            "",
        ]
    )
    path = report_root / "RESULTS.md"
    path.write_text("\n".join(lines), encoding="utf-8")
    return path


def run_analysis(config: dict) -> dict:
    run_root = resolve_path(config["paths"]["run_root"])
    report_root = resolve_path(config["paths"]["report_root"])
    run_root.mkdir(parents=True, exist_ok=True)
    report_root.mkdir(parents=True, exist_ok=True)
    contrasts = build_feature_deltas(config)
    marginal = marginal_associations(config, contrasts)
    specificity = process_specificity(config, contrasts)
    matched = matched_sensitivity(config, contrasts)
    conditional = conditional_associations(config, contrasts)
    module_metrics, module_coefficients = module_scores(config, contrasts)
    verdicts = classify_hypotheses(config, marginal, conditional)
    tables = {
        "marginal_associations": marginal,
        "process_specificity": specificity,
        "matched_sensitivity": matched,
        "conditional_associations": conditional,
        "module_score_metrics": module_metrics,
        "module_coefficients": module_coefficients,
        "hypothesis_verdicts": verdicts,
    }
    for name, frame in tables.items():
        frame.to_csv(report_root / f"{name}.csv", index=False)
    figures = make_figures(config, marginal, conditional, verdicts)
    report = write_report(
        config,
        marginal,
        conditional,
        specificity,
        module_metrics,
        module_coefficients,
        matched,
        verdicts,
    )
    summary = {
        "format": "team.mechanism_signal_dissection.v1",
        "pairs": len(contrasts),
        "loci": int(contrasts.target_locus_id.nunique()),
        "cells": sorted(map(str, contrasts.cell.unique())),
        "split_counts": {str(k): int(v) for k, v in contrasts.split.value_counts().items()},
        "verdicts": verdicts.to_dict(orient="records"),
        "report": str(report),
        "figures": list(map(str, figures)),
    }
    write_json(report_root / "summary.json", summary)
    return summary
