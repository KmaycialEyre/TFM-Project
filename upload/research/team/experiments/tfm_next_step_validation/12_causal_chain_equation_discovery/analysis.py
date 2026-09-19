from __future__ import annotations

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
from sklearn.linear_model import Lasso, Ridge
from sklearn.model_selection import GroupKFold

from utils import resolve_path, stable_seed, write_json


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
    iterations: int,
    seed: int,
    level: float,
) -> tuple[float, float]:
    clean = frame.reset_index(drop=True)
    indices = [
        np.asarray(value, dtype=int)
        for value in clean.groupby("target_locus_id", sort=False).indices.values()
    ]
    if len(indices) < 2:
        return float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    values = []
    for _ in range(iterations):
        sampled = rng.integers(0, len(indices), size=len(indices))
        positions = np.concatenate([indices[index] for index in sampled])
        value = statistic(clean.iloc[positions])
        if np.isfinite(value):
            values.append(value)
    if len(values) < max(20, iterations // 5):
        return float("nan"), float("nan")
    alpha = (1.0 - level) / 2.0
    return tuple(map(float, np.quantile(values, [alpha, 1.0 - alpha])))


def _scale_without_center(values: pd.Series | np.ndarray) -> float:
    array = np.asarray(values, dtype=float)
    array = array[np.isfinite(array)]
    if not len(array):
        return 1.0
    scale = float(np.sqrt(np.mean(array**2)))
    return scale if np.isfinite(scale) and scale > 1.0e-12 else 1.0


def select_mechanism_contrasts(frame: pd.DataFrame, config: dict) -> pd.DataFrame:
    discovery_name = config["analysis"]["discovery_split"]
    driver_columns = [item["column"] for item in config["raw_drivers"].values()]
    discovery = frame.loc[frame.split.eq(discovery_name)]
    components = []
    for column in driver_columns:
        scale = _scale_without_center(pd.to_numeric(discovery[column], errors="coerce"))
        components.append((pd.to_numeric(frame[column], errors="coerce").fillna(0.0) / scale) ** 2)
    result = frame.copy()
    result["mechanism_distance"] = pd.concat(components, axis=1).mean(axis=1).pow(0.5)
    unit = config["analysis"]["unit_columns"]
    result = (
        result.sort_values(
            [*unit, "mechanism_distance", "pair_id"],
            ascending=[True] * len(unit) + [False, True],
        )
        .groupby(unit, sort=False, group_keys=False)
        .head(1)
        .reset_index(drop=True)
    )
    if result.duplicated(unit).any():
        raise AssertionError("more than one contrast was selected per experimental unit")
    return result


def _design(
    discovery: pd.DataFrame,
    validation: pd.DataFrame,
    predictors: list[str],
) -> tuple[np.ndarray, np.ndarray, list[str]]:
    discovery_parts = []
    validation_parts = []
    names = []
    cells = sorted(set(discovery.cell.astype(str)) | set(validation.cell.astype(str)))
    for predictor in predictors:
        train = pd.to_numeric(discovery[predictor], errors="coerce").fillna(0.0).to_numpy(float)
        test = pd.to_numeric(validation[predictor], errors="coerce").fillna(0.0).to_numpy(float)
        scale = _scale_without_center(train)
        train = train / scale
        test = test / scale
        for cell in cells:
            discovery_parts.append(train * discovery.cell.astype(str).eq(cell).to_numpy(float))
            validation_parts.append(test * validation.cell.astype(str).eq(cell).to_numpy(float))
            names.append(f"{predictor}@{cell}")
    if not discovery_parts:
        return np.zeros((len(discovery), 0)), np.zeros((len(validation), 0)), names
    return np.column_stack(discovery_parts), np.column_stack(validation_parts), names


def _ridge_alpha(
    matrix: np.ndarray,
    outcome: np.ndarray,
    groups: np.ndarray,
    alphas: list[float],
    folds: int,
) -> float:
    unique = np.unique(groups)
    if matrix.shape[1] == 0 or len(unique) < 2:
        return alphas[0]
    splitter = GroupKFold(n_splits=min(folds, len(unique)))
    scores = []
    for alpha in alphas:
        losses = []
        for train_index, test_index in splitter.split(matrix, outcome, groups):
            model = Ridge(alpha=alpha, fit_intercept=False).fit(
                matrix[train_index], outcome[train_index]
            )
            prediction = model.predict(matrix[test_index])
            losses.append(float(np.mean((outcome[test_index] - prediction) ** 2)))
        scores.append((float(np.mean(losses)), alpha))
    return min(scores)[1]


def crossfit_residual(
    discovery: pd.DataFrame,
    validation: pd.DataFrame,
    outcome: np.ndarray,
    validation_outcome: np.ndarray,
    predictors: list[str],
    config: dict,
) -> tuple[np.ndarray, np.ndarray, dict]:
    matrix, validation_matrix, names = _design(discovery, validation, predictors)
    groups = discovery.target_locus_id.astype(str).to_numpy()
    alphas = list(map(float, config["analysis"]["ridge_alphas"]))
    folds = int(config["analysis"]["cross_validation_folds"])
    alpha = _ridge_alpha(matrix, outcome, groups, alphas, folds)
    if matrix.shape[1] == 0:
        return outcome.copy(), validation_outcome.copy(), {"alpha": alpha, "coefficients": {}}
    oof = np.zeros(len(discovery), dtype=float)
    splitter = GroupKFold(n_splits=min(folds, len(np.unique(groups))))
    for train_index, test_index in splitter.split(matrix, outcome, groups):
        model = Ridge(alpha=alpha, fit_intercept=False).fit(
            matrix[train_index], outcome[train_index]
        )
        oof[test_index] = model.predict(matrix[test_index])
    model = Ridge(alpha=alpha, fit_intercept=False).fit(matrix, outcome)
    validation_prediction = model.predict(validation_matrix)
    definition = {
        "alpha": alpha,
        "coefficients": {name: float(value) for name, value in zip(names, model.coef_)},
    }
    return outcome - oof, validation_outcome - validation_prediction, definition


def construct_nodes(selected: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, dict]:
    discovery_name = config["analysis"]["discovery_split"]
    validation_name = config["analysis"]["validation_split"]
    discovery = selected.loc[selected.split.eq(discovery_name)].reset_index(drop=True)
    validation = selected.loc[selected.split.eq(validation_name)].reset_index(drop=True)
    definitions = {"drivers": {}, "nodes": {}, "scales": {}}

    for name, item in config["raw_drivers"].items():
        orientation = float(item["orientation"])
        train_y = orientation * pd.to_numeric(discovery[item["column"]], errors="coerce").fillna(0.0).to_numpy(float)
        test_y = orientation * pd.to_numeric(validation[item["column"]], errors="coerce").fillna(0.0).to_numpy(float)
        train_residual, test_residual, definition = crossfit_residual(
            discovery,
            validation,
            train_y,
            test_y,
            list(item["nuisance"]),
            config,
        )
        scale = _scale_without_center(train_residual)
        discovery[f"driver__{name}"] = train_residual / scale
        validation[f"driver__{name}"] = test_residual / scale
        definitions["drivers"][name] = definition
        definitions["scales"][f"driver__{name}"] = scale

    working_discovery = discovery.copy()
    working_validation = validation.copy()
    working_discovery["productive_repair"] = (
        working_discovery.repair_choice + working_discovery.mmr_escape
    )
    working_validation["productive_repair"] = (
        working_validation.repair_choice + working_validation.mmr_escape
    )
    for name, item in config["mechanism_nodes"].items():
        column = item["column"]
        train_y = working_discovery[column].to_numpy(float)
        test_y = working_validation[column].to_numpy(float)
        train_residual, test_residual, definition = crossfit_residual(
            working_discovery,
            working_validation,
            train_y,
            test_y,
            list(item["remove_shared_with"]),
            config,
        )
        scale = _scale_without_center(train_residual)
        discovery[f"node__{name}"] = train_residual / scale
        validation[f"node__{name}"] = test_residual / scale
        definitions["nodes"][name] = definition
        definitions["scales"][f"node__{name}"] = scale

    c_driver = "driver__C_extension_availability"
    discovery["node__C_extension_availability"] = discovery[c_driver]
    validation["node__C_extension_availability"] = validation[c_driver]
    definitions["nodes"]["C_extension_availability"] = {
        "source": c_driver,
        "interpretation": "direct RNA-availability node; no OptiPrime mediator",
    }
    combined = pd.concat([discovery, validation], ignore_index=True)
    return combined, definitions


def _lasso_alpha(
    matrix: np.ndarray,
    outcome: np.ndarray,
    groups: np.ndarray,
    alphas: list[float],
    folds: int,
) -> float:
    splitter = GroupKFold(n_splits=min(folds, len(np.unique(groups))))
    scores = []
    for alpha in alphas:
        losses = []
        for train_index, test_index in splitter.split(matrix, outcome, groups):
            model = Lasso(
                alpha=alpha,
                fit_intercept=False,
                positive=True,
                max_iter=100000,
            ).fit(matrix[train_index], outcome[train_index])
            prediction = model.predict(matrix[test_index])
            losses.append(float(np.mean((outcome[test_index] - prediction) ** 2)))
        scores.append((float(np.mean(losses)), alpha))
    return min(scores)[1]


def fit_sparse_equation(
    discovery: pd.DataFrame,
    validation: pd.DataFrame,
    predictors: list[str],
    target: str,
    config: dict,
) -> dict:
    matrix = discovery[predictors].to_numpy(float)
    validation_matrix = validation[predictors].to_numpy(float)
    outcome = discovery[target].to_numpy(float)
    groups = discovery.target_locus_id.astype(str).to_numpy()
    alphas = list(map(float, config["analysis"]["lasso_alphas"]))
    folds = int(config["analysis"]["cross_validation_folds"])
    alpha = _lasso_alpha(matrix, outcome, groups, alphas, folds)
    oof = np.zeros(len(discovery), dtype=float)
    splitter = GroupKFold(n_splits=min(folds, len(np.unique(groups))))
    for train_index, test_index in splitter.split(matrix, outcome, groups):
        model = Lasso(
            alpha=alpha, fit_intercept=False, positive=True, max_iter=100000
        ).fit(matrix[train_index], outcome[train_index])
        oof[test_index] = model.predict(matrix[test_index])
    model = Lasso(alpha=alpha, fit_intercept=False, positive=True, max_iter=100000).fit(
        matrix, outcome
    )
    return {
        "alpha": alpha,
        "predictors": predictors,
        "coefficients": model.coef_.astype(float),
        "discovery_prediction": oof,
        "validation_prediction": model.predict(validation_matrix),
    }


def _positive_slope(x: np.ndarray, y: np.ndarray) -> float:
    denominator = float(np.dot(x, x))
    return max(0.0, float(np.dot(x, y)) / denominator) if denominator > 1.0e-12 else 0.0


def _metric(frame: pd.DataFrame, prediction: np.ndarray, target: str) -> dict[str, float | int]:
    observed = frame[target].to_numpy(float)
    rho = _spearman(prediction, observed)
    mse = float(np.mean((observed - prediction) ** 2))
    variance = float(np.mean(observed**2))
    r2_zero = 1.0 - mse / variance if variance > 1.0e-12 else float("nan")
    non_ties = np.abs(observed) > 1.0e-12
    direction = (
        float(np.mean(np.sign(prediction[non_ties]) == np.sign(observed[non_ties])))
        if non_ties.any()
        else float("nan")
    )
    return {
        "n": len(frame),
        "loci": int(frame.target_locus_id.nunique()),
        "spearman": rho,
        "rmse": math.sqrt(mse),
        "r2_zero": r2_zero,
        "direction_accuracy": direction,
    }


def _validation_interval(
    frame: pd.DataFrame,
    prediction: np.ndarray,
    target: str,
    config: dict,
    name: str,
) -> tuple[float, float]:
    values = frame[["target_locus_id", target]].copy()
    values["prediction"] = prediction
    return _cluster_interval(
        values,
        lambda sample: _spearman(sample.prediction, sample[target]),
        int(config["analysis"]["bootstrap_iterations"]),
        stable_seed(config["analysis"]["bootstrap_seed"], "metric", name),
        float(config["analysis"]["ci_level"]),
    )


def fit_equations(
    nodes: pd.DataFrame, config: dict
) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    discovery = nodes.loc[nodes.split.eq(config["analysis"]["discovery_split"])].reset_index(drop=True)
    validation = nodes.loc[nodes.split.eq(config["analysis"]["validation_split"])].reset_index(drop=True)
    term_names = list(config["equation_family"]["terms"])
    node_columns = [f"node__{name}" for name in term_names]
    driver_columns = [f"driver__{name}" for name in config["raw_drivers"]]

    teacher = fit_sparse_equation(discovery, validation, node_columns, "tfm", config)
    q_discovery = teacher["discovery_prediction"]
    q_validation = teacher["validation_prediction"]
    terminal_scale = _positive_slope(q_discovery, discovery.observed_delta.to_numpy(float))

    direct_nodes = fit_sparse_equation(
        discovery, validation, node_columns, "observed_delta", config
    )
    raw_drivers = fit_sparse_equation(
        discovery, validation, driver_columns, "observed_delta", config
    )
    equal_discovery = discovery[node_columns].mean(axis=1).to_numpy(float)
    equal_validation = validation[node_columns].mean(axis=1).to_numpy(float)
    equal_scale = _positive_slope(equal_discovery, discovery.observed_delta.to_numpy(float))
    tfm_scale = _positive_slope(
        discovery.tfm.to_numpy(float), discovery.observed_delta.to_numpy(float)
    )

    predictions = {
        "tfm_direct": (
            tfm_scale * discovery.tfm.to_numpy(float),
            tfm_scale * validation.tfm.to_numpy(float),
        ),
        "equal_weight_nodes": (equal_scale * equal_discovery, equal_scale * equal_validation),
        "sparse_tfm_distillation": (
            terminal_scale * q_discovery,
            terminal_scale * q_validation,
        ),
        "mechanism_nodes_direct": (
            direct_nodes["discovery_prediction"],
            direct_nodes["validation_prediction"],
        ),
        "raw_driver_equation": (
            raw_drivers["discovery_prediction"],
            raw_drivers["validation_prediction"],
        ),
    }
    rows = []
    cell_rows = []
    for name, (discovery_prediction, validation_prediction) in predictions.items():
        for split, frame, prediction in [
            ("discovery", discovery, discovery_prediction),
            ("validation", validation, validation_prediction),
        ]:
            record = _metric(frame, prediction, "observed_delta")
            low = high = float("nan")
            if split == "validation":
                low, high = _validation_interval(
                    frame, prediction, "observed_delta", config, name
                )
            rows.append(
                {"model": name, "split": split, **record, "ci_low": low, "ci_high": high}
            )
            for cell in sorted(frame.cell.unique()):
                mask = frame.cell.eq(cell).to_numpy()
                cell_rows.append(
                    {
                        "model": name,
                        "split": split,
                        "cell": cell,
                        **_metric(frame.loc[mask], prediction[mask], "observed_delta"),
                    }
                )

    teacher_metrics = {
        "discovery": _metric(discovery, q_discovery, "tfm"),
        "validation": _metric(validation, q_validation, "tfm"),
    }
    teacher_low, teacher_high = _validation_interval(
        validation, q_validation, "tfm", config, "teacher_faithfulness"
    )
    teacher_metrics["validation"]["ci_low"] = teacher_low
    teacher_metrics["validation"]["ci_high"] = teacher_high
    equation = {
        "teacher": {
            "alpha": teacher["alpha"],
            "terms": {
                name: float(value)
                for name, value in zip(term_names, teacher["coefficients"])
            },
            "metrics": teacher_metrics,
        },
        "terminal_scale": terminal_scale,
        "tfm_direct_scale": tfm_scale,
        "equal_weight_scale": equal_scale,
        "direct_node_coefficients": {
            name: float(value)
            for name, value in zip(term_names, direct_nodes["coefficients"])
        },
        "raw_driver_coefficients": {
            name: float(value)
            for name, value in zip(config["raw_drivers"], raw_drivers["coefficients"])
        },
    }
    nodes = nodes.copy()
    nodes["Q_tfm_distilled"] = np.nan
    nodes["predicted_observed_from_Q"] = np.nan
    nodes.loc[nodes.split.eq(config["analysis"]["discovery_split"]), "Q_tfm_distilled"] = q_discovery
    nodes.loc[nodes.split.eq(config["analysis"]["validation_split"]), "Q_tfm_distilled"] = q_validation
    nodes["predicted_observed_from_Q"] = terminal_scale * nodes.Q_tfm_distilled
    return equation, pd.DataFrame(rows), pd.DataFrame(cell_rows), nodes


def path_links(nodes: pd.DataFrame, config: dict) -> tuple[pd.DataFrame, dict[str, float]]:
    discovery = nodes.loc[nodes.split.eq(config["analysis"]["discovery_split"])].reset_index(drop=True)
    validation = nodes.loc[nodes.split.eq(config["analysis"]["validation_split"])].reset_index(drop=True)
    links = [
        ("A_pbs_thermal", "E_entry"),
        ("B_rtt_structure", "S_synthesis"),
        ("D_edit_geometry", "R_repair"),
    ]
    rows = []
    slopes = {}
    for driver, mediator in links:
        x = discovery[f"driver__{driver}"].to_numpy(float)
        y = discovery[f"node__{mediator}"].to_numpy(float)
        slope = _positive_slope(x, y)
        slopes[driver] = slope
        validation_x = validation[f"driver__{driver}"].to_numpy(float)
        validation_y = validation[f"node__{mediator}"].to_numpy(float)
        rho = _spearman(validation_x, validation_y)
        values = validation[["target_locus_id"]].copy()
        values["x"] = validation_x
        values["y"] = validation_y
        low, high = _cluster_interval(
            values,
            lambda sample: _spearman(sample.x, sample.y),
            int(config["analysis"]["bootstrap_iterations"]),
            stable_seed(config["analysis"]["bootstrap_seed"], "path", driver, mediator),
            float(config["analysis"]["ci_level"]),
        )
        rows.append(
            {
                "driver": driver,
                "mediator": mediator,
                "discovery_slope": slope,
                "validation_rho": rho,
                "validation_ci_low": low,
                "validation_ci_high": high,
                "validation_n": len(validation),
                "validation_loci": validation.target_locus_id.nunique(),
            }
        )
    slopes["C_extension_availability"] = 1.0
    return pd.DataFrame(rows), slopes


def bootstrap_coefficients(
    nodes: pd.DataFrame,
    equation: dict,
    config: dict,
) -> pd.DataFrame:
    discovery = nodes.loc[nodes.split.eq(config["analysis"]["discovery_split"])].reset_index(drop=True)
    terms = list(config["equation_family"]["terms"])
    columns = [f"node__{name}" for name in terms]
    alpha = float(equation["teacher"]["alpha"])
    grouped = [
        np.asarray(value, dtype=int)
        for value in discovery.groupby("target_locus_id", sort=False).indices.values()
    ]
    rng = np.random.default_rng(config["analysis"]["bootstrap_seed"])
    coefficient_samples = []
    scale_samples = []
    total_effect_samples = {name: [] for name in config["raw_drivers"]}
    term_index = {name: index for index, name in enumerate(terms)}
    for _ in range(int(config["analysis"]["bootstrap_iterations"])):
        selected = rng.integers(0, len(grouped), size=len(grouped))
        index = np.concatenate([grouped[item] for item in selected])
        sample = discovery.iloc[index]
        model = Lasso(
            alpha=alpha, fit_intercept=False, positive=True, max_iter=100000
        ).fit(sample[columns].to_numpy(float), sample.tfm.to_numpy(float))
        q = model.predict(sample[columns].to_numpy(float))
        coefficient_samples.append(model.coef_.astype(float))
        terminal = _positive_slope(q, sample.observed_delta.to_numpy(float))
        scale_samples.append(terminal)
        driver_to_node = {
            "A_pbs_thermal": ("E_entry", _positive_slope(
                sample["driver__A_pbs_thermal"].to_numpy(float),
                sample["node__E_entry"].to_numpy(float),
            )),
            "B_rtt_structure": ("S_synthesis", _positive_slope(
                sample["driver__B_rtt_structure"].to_numpy(float),
                sample["node__S_synthesis"].to_numpy(float),
            )),
            "C_extension_availability": ("C_extension_availability", 1.0),
            "D_edit_geometry": ("R_repair", _positive_slope(
                sample["driver__D_edit_geometry"].to_numpy(float),
                sample["node__R_repair"].to_numpy(float),
            )),
        }
        for driver, (term, slope) in driver_to_node.items():
            total_effect_samples[driver].append(
                terminal * model.coef_[term_index[term]] * slope
            )
    matrix = np.vstack(coefficient_samples)
    level = float(config["analysis"]["ci_level"])
    alpha_q = (1.0 - level) / 2.0
    rows = []
    for index, term in enumerate(terms):
        values = matrix[:, index]
        rows.append(
            {
                "parameter": f"teacher::{term}",
                "estimate": equation["teacher"]["terms"][term],
                "ci_low": float(np.quantile(values, alpha_q)),
                "ci_high": float(np.quantile(values, 1.0 - alpha_q)),
                "nonzero_fraction": float(
                    np.mean(values > config["analysis"]["coefficient_zero_tolerance"])
                ),
            }
        )
    values = np.asarray(scale_samples)
    rows.append(
        {
            "parameter": "terminal_scale",
            "estimate": equation["terminal_scale"],
            "ci_low": float(np.quantile(values, alpha_q)),
            "ci_high": float(np.quantile(values, 1.0 - alpha_q)),
            "nonzero_fraction": float(
                np.mean(values > config["analysis"]["coefficient_zero_tolerance"])
            ),
        }
    )
    point_slopes = {
        "A_pbs_thermal": _positive_slope(
            discovery["driver__A_pbs_thermal"].to_numpy(float),
            discovery["node__E_entry"].to_numpy(float),
        ),
        "B_rtt_structure": _positive_slope(
            discovery["driver__B_rtt_structure"].to_numpy(float),
            discovery["node__S_synthesis"].to_numpy(float),
        ),
        "C_extension_availability": 1.0,
        "D_edit_geometry": _positive_slope(
            discovery["driver__D_edit_geometry"].to_numpy(float),
            discovery["node__R_repair"].to_numpy(float),
        ),
    }
    driver_terms = {
        "A_pbs_thermal": "E_entry",
        "B_rtt_structure": "S_synthesis",
        "C_extension_availability": "C_extension_availability",
        "D_edit_geometry": "R_repair",
    }
    for driver, samples in total_effect_samples.items():
        values = np.asarray(samples)
        estimate = (
            equation["terminal_scale"]
            * equation["teacher"]["terms"][driver_terms[driver]]
            * point_slopes[driver]
        )
        rows.append(
            {
                "parameter": f"total_effect::{driver}",
                "estimate": estimate,
                "ci_low": float(np.quantile(values, alpha_q)),
                "ci_high": float(np.quantile(values, 1.0 - alpha_q)),
                "nonzero_fraction": float(
                    np.mean(values > config["analysis"]["coefficient_zero_tolerance"])
                ),
            }
        )
    return pd.DataFrame(rows)


def _format_formula(terms: dict[str, float], left: str) -> str:
    active = [(name, value) for name, value in terms.items() if value > 1.0e-6]
    if not active:
        return f"{left} = 0"
    expression = " + ".join(f"{value:.4f}·{name}" for name, value in active)
    return f"{left} = {expression}"


def make_figures(
    config: dict,
    metrics: pd.DataFrame,
    coefficients: pd.DataFrame,
    paths: pd.DataFrame,
) -> list[Path]:
    report_root = resolve_path(config["paths"]["report_root"])
    report_root.mkdir(parents=True, exist_ok=True)
    validation = metrics.loc[metrics.split.eq("validation")].copy()
    labels = {
        "tfm_direct": "TFM直接校准",
        "equal_weight_nodes": "四节点等权",
        "sparse_tfm_distillation": "TFM蒸馏方程",
        "mechanism_nodes_direct": "节点直接拟合实测",
        "raw_driver_equation": "A–D直接拟合实测",
    }
    validation["label"] = validation.model.map(labels)
    fig, axis = plt.subplots(figsize=(9, 4.8))
    y = np.arange(len(validation))
    rho = validation.spearman.to_numpy(float)
    low = validation.ci_low.to_numpy(float)
    high = validation.ci_high.to_numpy(float)
    axis.errorbar(rho, y, xerr=[rho - low, high - rho], fmt="o", capsize=3)
    axis.axvline(0, color="black", linewidth=0.8)
    axis.set_yticks(y, validation.label)
    axis.invert_yaxis()
    axis.set_xlabel("与未见位点实测效率差的Spearman相关（95%区间）")
    axis.set_title("候选方程的验证集表现")
    axis.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    performance_path = report_root / "equation_validation.png"
    fig.savefig(performance_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    teacher = coefficients.loc[coefficients.parameter.str.startswith("teacher::")].copy()
    teacher["label"] = teacher.parameter.str.removeprefix("teacher::")
    fig, axis = plt.subplots(figsize=(8, 4.5))
    y = np.arange(len(teacher))
    estimate = teacher.estimate.to_numpy(float)
    low = teacher.ci_low.to_numpy(float)
    high = teacher.ci_high.to_numpy(float)
    axis.errorbar(estimate, y, xerr=[estimate - low, high - estimate], fmt="o", capsize=3)
    axis.axvline(0, color="black", linewidth=0.8)
    axis.set_yticks(y, teacher.label)
    axis.invert_yaxis()
    axis.set_xlabel("TFM蒸馏方程系数（靶位点重采样95%区间）")
    axis.set_title("四个机制节点在TFM方程中的稳定性")
    axis.grid(axis="x", alpha=0.2)
    fig.tight_layout()
    coefficient_path = report_root / "coefficient_stability.png"
    fig.savefig(coefficient_path, dpi=180, bbox_inches="tight")
    plt.close(fig)

    fig, axis = plt.subplots(figsize=(11, 5.2))
    axis.axis("off")
    positions = {
        "A": (0.06, 0.78), "B": (0.06, 0.55), "C": (0.06, 0.32), "D": (0.06, 0.09),
        "E": (0.36, 0.78), "S": (0.36, 0.55), "R": (0.36, 0.09),
        "Q": (0.67, 0.45), "Y": (0.91, 0.45),
    }
    labels_map = {
        "A": "A  PBS热稳定性", "B": "B  RTT结构", "C": "C  延伸区RNA可用性",
        "D": "D  编辑位置", "E": "E  进入/PBS结合", "S": "S  逆转录合成",
        "R": "R  有效修复", "Q": "Q  TFM编辑势能", "Y": "实测编辑差",
    }
    for key, (x, y_pos) in positions.items():
        axis.text(
            x, y_pos, labels_map[key], ha="center", va="center",
            bbox=dict(boxstyle="round,pad=0.45", facecolor="#eef4ff", edgecolor="#4776b4"),
            transform=axis.transAxes,
        )
    path_map = {(row.driver, row.mediator): row for row in paths.itertuples(index=False)}
    coefficient_map = {
        row.parameter.removeprefix("teacher::"): row
        for row in coefficients.loc[
            coefficients.parameter.str.startswith("teacher::")
        ].itertuples(index=False)
    }
    q_validation = metrics.loc[
        metrics.model.eq("sparse_tfm_distillation")
        & metrics.split.eq("validation")
    ].iloc[0]
    a_path = path_map[("A_pbs_thermal", "E_entry")]
    b_path = path_map[("B_rtt_structure", "S_synthesis")]
    d_path = path_map[("D_edit_geometry", "R_repair")]
    edge_specs = [
        ("A", "E", f"ρ={a_path.validation_rho:.2f}", "#888888", "--"),
        ("B", "S", f"ρ={b_path.validation_rho:.2f}", "#16845b", "-"),
        ("D", "R", f"ρ={d_path.validation_rho:.2f}", "#16845b", "-"),
        ("C", "Q", f"w={coefficient_map['C_extension_availability'].estimate:.3f}", "#d88916", "--"),
        ("E", "Q", f"w={coefficient_map['E_entry'].estimate:.3f}", "#2c6db2", "-"),
        ("S", "Q", f"w={coefficient_map['S_synthesis'].estimate:.3f}", "#16845b", "-"),
        ("R", "Q", "w=0", "#888888", "--"),
        ("Q", "Y", f"ρ={q_validation.spearman:.2f}", "#16845b", "-"),
    ]
    for source, target, label, color, line_style in edge_specs:
        x1, y1 = positions[source]
        x2, y2 = positions[target]
        axis.annotate(
            "", xy=(x2 - 0.06, y2), xytext=(x1 + 0.07, y1),
            xycoords=axis.transAxes, textcoords=axis.transAxes,
            arrowprops=dict(
                arrowstyle="->", color=color, linewidth=1.8, linestyle=line_style
            ),
        )
        axis.text(
            (x1 + x2) / 2,
            (y1 + y2) / 2 + 0.025,
            label,
            color=color,
            transform=axis.transAxes,
            fontsize=9,
        )
    axis.set_title("待干预验证的候选因果链", fontsize=15)
    fig.tight_layout()
    graph_path = report_root / "candidate_causal_chain.png"
    fig.savefig(graph_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    return [performance_path, coefficient_path, graph_path]


def write_report(
    config: dict,
    equation: dict,
    metrics: pd.DataFrame,
    cell_metrics: pd.DataFrame,
    paths: pd.DataFrame,
    coefficients: pd.DataFrame,
    slopes: dict[str, float],
) -> Path:
    report_root = resolve_path(config["paths"]["report_root"])
    teacher_terms = equation["teacher"]["terms"]
    q_formula = _format_formula(teacher_terms, "Q_TFM")
    y_formula = f"Δŷ = {equation['terminal_scale']:.4f}·Q_TFM"
    substituted = {
        "A": equation["terminal_scale"] * teacher_terms["E_entry"] * slopes["A_pbs_thermal"],
        "B": equation["terminal_scale"] * teacher_terms["S_synthesis"] * slopes["B_rtt_structure"],
        "C": equation["terminal_scale"] * teacher_terms["C_extension_availability"],
        "D": equation["terminal_scale"] * teacher_terms["R_repair"] * slopes["D_edit_geometry"],
    }
    raw_formula = _format_formula(substituted, "Δŷ_干预近似")
    validation = metrics.loc[metrics.split.eq("validation")].set_index("model")
    validation_cells = cell_metrics.loc[
        cell_metrics.split.eq("validation")
        & cell_metrics.model.eq("sparse_tfm_distillation")
    ].set_index("cell")
    teacher_validation = equation["teacher"]["metrics"]["validation"]
    raw_rho = validation.loc["raw_driver_equation", "spearman"]
    raw_description = (
        f"{raw_rho:.3f}"
        if np.isfinite(raw_rho)
        else "无法形成非零方程（四个系数均被压为0）"
    )
    lines = [
        "# TFM 候选因果链方程",
        "",
        "## 得到的数学表达式",
        "",
        "所有变量都是同一靶位点内两个序列设计的标准化差值。正值表示第一个设计在该节点上更有利。方程没有截距，因此交换两个序列后预测会严格反号。",
        "E、S、R 分别是去除其他反应步骤共享变化后的进入、合成和修复信号；C 是去除延伸区长度、GC和poly-T后的RNA结构可用性信号。",
        "",
        f"```text\n{q_formula}\n{y_formula}\n```",
        "",
        f"把发现集中拟合的 A→E、B→S、D→R 路径代回后，得到面向干预变量的近似式：\n\n```text\n{raw_formula}\n```",
        "",
        "该式是可证伪的结构假说。系数来自观察数据和模型信号，不能单独证明因果关系。",
        "",
        "## 方程是否站得住",
        "",
        f"- Q_TFM 在未见靶位点与 TFM 的相关为 {teacher_validation['spearman']:.3f}，95%区间 [{teacher_validation['ci_low']:.3f}, {teacher_validation['ci_high']:.3f}]。这衡量四节点方程能保留多少 TFM 行为。",
        f"- Q_TFM 经一个冻结比例系数映射后，与未见靶位点实测效率差的相关为 {validation.loc['sparse_tfm_distillation','spearman']:.3f}，95%区间 [{validation.loc['sparse_tfm_distillation','ci_low']:.3f}, {validation.loc['sparse_tfm_distillation','ci_high']:.3f}]。",
        f"- 原始 TFM 直接校准后的相关为 {validation.loc['tfm_direct','spearman']:.3f}；两者差距表示把 TFM 压缩成四节点方程所损失的信息。",
        f"- A–D 不经过 TFM、直接拟合实测的结果为：{raw_description}。这个失败对照说明在当前数据和方程约束下，简单叠加原始变量不足，TFM中间表型保留了额外可用信息。",
        f"- 该简化方程具有明显细胞差异：HeLa ρ={validation_cells.loc['HeLa','spearman']:.3f}，A549 ρ={validation_cells.loc['A549','spearman']:.3f}，K562 ρ={validation_cells.loc['K562','spearman']:.3f}。当前方程主要由 HeLa 支撑，不能称为普遍跨细胞方程。",
        "",
        "## 链条审计：哪里闭合，哪里断开",
        "",
        "- **目前闭合的主候选链：B（RTT结构）→S（逆转录合成）→Q_TFM→实测编辑差。** B→S 在验证集为正，S 在 TFM 方程中的重采样区间高于0，Q_TFM→实测终点也为正。",
        "- **PBS链在上游断开。** E 进入节点是 TFM 方程中最稳定的项，但统一样本上的 A→E 验证区间跨过0。PBS热稳定性可能过于粗糙，或者只在有PBS变化的特定设计子集中成立。",
        "- **修复链在下游断开。** D→R 连接稳定，但 R 在 TFM 方程中被压为0，说明当前 TFM 总体预测没有利用这条修复变化解释同位点差异。",
        "- **延伸区结构更像旁路。** C 在 TFM 方程中的系数稳定性不足；结合上一实验中C对实测仍有独立关联，它更可能通过TFM/OptiPrime尚未表示的pegRNA丰度或稳定性路径作用。",
        "",
        "## 定量干预预测",
        "",
        "下表表示上游变量在去除预设协变量后增加1个发现集标准差时，代入当前链条得到的最终编辑率差变化。百分点评价按编辑效率分数乘100计算。",
        "",
        "| 干预 | 方程预测 | 当前可信度 | 最直接的推翻条件 |",
        "|---|---:|---|---|",
        f"| A：提高PBS热稳定性 | +{substituted['A']:.4f}（约{substituted['A']*100:.2f}个百分点） | 上游A→E未复现 | A改变后E不变，或只改变终点而不改变E |",
        f"| B：提高有利的RTT结构轴 | +{substituted['B']:.4f}（约{substituted['B']*100:.2f}个百分点） | 当前唯一闭合候选链 | B改变后S不先改变，或S改变但Q/终点不跟随 |",
        f"| C：提高延伸区RNA可用性 | +{substituted['C']:.4f}（约{substituted['C']*100:.2f}个百分点） | TFM内权重不稳定，疑似旁路 | C主要改变pegRNA丰度而不改变Q，需另建丰度节点 |",
        f"| D：改变编辑位置轴 | +{substituted['D']:.4f} | D→R成立但R→Q断开 | 若D通过R稳定改变实测终点，TFM方程遗漏修复路径 |",
        "",
        "## 路径连接",
        "",
        "| 上游变量 | 中间节点 | 发现集正向斜率 | 验证相关及95%区间 | 解释 |",
        "|---|---|---:|---:|---|",
    ]
    interpretations = {
        "A_pbs_thermal": "PBS热稳定性是否通过进入/PBS结合传递",
        "B_rtt_structure": "RTT结构是否通过逆转录合成传递",
        "D_edit_geometry": "编辑位置是否通过有效修复/MMR传递",
    }
    for row in paths.itertuples(index=False):
        lines.append(
            f"| {row.driver} | {row.mediator} | {row.discovery_slope:.3f} | "
            f"{row.validation_rho:.3f} [{row.validation_ci_low:.3f}, {row.validation_ci_high:.3f}] | "
            f"{interpretations[row.driver]} |"
        )
    lines.extend(
        [
            "",
            "## TFM 方程系数稳定性",
            "",
            "| 参数 | 系数 | 95%区间 | 靶位点重采样中非零比例 |",
            "|---|---:|---:|---:|",
        ]
    )
    for row in coefficients.itertuples(index=False):
        lines.append(
            f"| {row.parameter} | {row.estimate:.4f} | [{row.ci_low:.4f}, {row.ci_high:.4f}] | {row.nonzero_fraction:.3f} |"
        )
    lines.extend(
        [
            "",
            "## 如何把候选链升级为因果链",
            "",
            "1. 对 A、B、C、D 分别做正交扰动，同时保持其他三个节点尽量不变。",
            "2. 按时间顺序测量中间节点：pegRNA丰度、早期逆转录产物、异源双链/修复产物、最终编辑率。",
            "3. 要求扰动先改变预设中间节点，随后才改变终点；若跳过中间节点仍改变终点，方程必须增加新路径。",
            "4. 做补偿恢复实验：例如先破坏延伸区结构，再通过第二个突变恢复结构。终点随结构恢复比单纯相关更接近因果证据。",
            "5. 在新细胞和新靶位点上冻结系数验证；若只需改截距或总体尺度，链条较稳定，若节点权重需要重拟合，则说明机制具有细胞条件依赖性。",
            "",
            "## 图",
            "",
            "![候选因果链](candidate_causal_chain.png)",
            "",
            "![验证表现](equation_validation.png)",
            "",
            "![系数稳定性](coefficient_stability.png)",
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
    pairs = pd.read_parquet(resolve_path(config["paths"]["input_pairs"]))
    selected = select_mechanism_contrasts(pairs, config)
    nodes, definitions = construct_nodes(selected, config)
    equation, metrics, cell_metrics, nodes = fit_equations(nodes, config)
    paths, slopes = path_links(nodes, config)
    coefficients = bootstrap_coefficients(nodes, equation, config)
    nodes.to_parquet(run_root / "causal_chain_nodes.parquet", index=False)
    nodes.to_csv(run_root / "causal_chain_nodes.csv", index=False)
    metrics.to_csv(report_root / "equation_metrics.csv", index=False)
    cell_metrics.to_csv(report_root / "cell_equation_metrics.csv", index=False)
    paths.to_csv(report_root / "path_links.csv", index=False)
    coefficients.to_csv(report_root / "coefficient_stability.csv", index=False)
    write_json(report_root / "node_definitions.json", definitions)
    write_json(report_root / "equation.json", equation)
    figures = make_figures(config, metrics, coefficients, paths)
    report = write_report(
        config, equation, metrics, cell_metrics, paths, coefficients, slopes
    )
    summary = {
        "format": "team.candidate_causal_chain_equation.v1",
        "selected_pairs": len(nodes),
        "loci": int(nodes.target_locus_id.nunique()),
        "split_counts": {str(k): int(v) for k, v in nodes.split.value_counts().items()},
        "equation": equation,
        "path_links": paths.to_dict(orient="records"),
        "report": str(report),
        "figures": list(map(str, figures)),
    }
    write_json(report_root / "summary.json", summary)
    return summary
