from __future__ import annotations

import json
import math
import warnings
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats
from sklearn.linear_model import Lasso
from sklearn.model_selection import GroupKFold

from utils import resolve_path, stable_hash, write_json

plt.rcParams["font.sans-serif"] = ["Noto Sans CJK SC", "Droid Sans Fallback", "DejaVu Sans"]
plt.rcParams["axes.unicode_minus"] = False

RATE_NAMES = [
    "pe_on",
    "pe_off",
    "syn",
    "u_fen1",
    "rep_u",
    "rep_e",
    "muts_on",
    "muts_off",
    "mmr",
]

SIGNAL_LABELS = {
    "tfm": "TFM",
    "optiprime_efficiency": "OptiPrime总效率",
    "entry_binding": "进入/PBS结合",
    "reverse_transcription": "逆转录合成",
    "early_productive": "进入+合成",
    "repair_choice": "编辑修复优势",
    "mmr_escape": "错配修复逃逸",
    "productive_path": "完整有效路径",
    "tfm_optiprime_mean_rank": "TFM+OptiPrime等权共识",
    "tfm_optiprime_signed_min": "TFM+OptiPrime一致性瓶颈",
    "tfm_mechanism_mean_rank": "TFM+动力学路径共识",
    "three_way_mean_rank": "TFM+OptiPrime+动力学路径",
    "three_way_signed_min": "三方一致性瓶颈",
    "uncertainty_consensus": "不确定性校正双模型共识",
    "learned_sparse_stack": "发现集稀疏正权重组合",
}

PREDEFINED_SIGNALS = [
    "tfm",
    "optiprime_efficiency",
    "entry_binding",
    "reverse_transcription",
    "early_productive",
    "repair_choice",
    "mmr_escape",
    "productive_path",
    "tfm_optiprime_mean_rank",
    "tfm_optiprime_signed_min",
    "tfm_mechanism_mean_rank",
    "three_way_mean_rank",
    "three_way_signed_min",
    "uncertainty_consensus",
]


def _rank_signed(frame: pd.DataFrame, column: str) -> pd.Series:
    return frame.groupby("cell", sort=False)[column].transform(
        lambda values: values.rank(method="average", pct=True) * 2.0 - 1.0
    )


def _same_sign(values: list[np.ndarray]) -> np.ndarray:
    signs = np.column_stack([np.sign(value) for value in values])
    return (signs != 0).all(axis=1) & (signs == signs[:, [0]]).all(axis=1)


def build_pair_signals(config: dict, run_root: Path) -> pd.DataFrame:
    pairs = pd.read_parquet(run_root / "same_locus_pairs.parquet")
    outputs = []
    for path in sorted((run_root / "optiprime_outputs").glob("*.csv")):
        frame = pd.read_csv(path)
        frame["cell"] = path.stem
        outputs.append(frame)
    if not outputs:
        raise FileNotFoundError("OptiPrime outputs are absent")
    predictions = pd.concat(outputs, ignore_index=True)
    required = {"observation_id", "model", "optiprime_pred", *[f"rate_{x}" for x in RATE_NAMES]}
    missing = sorted(required - set(predictions.columns))
    if missing:
        raise ValueError(f"OptiPrime output columns are missing: {missing}")
    if predictions.duplicated(["cell", "observation_id", "model"]).any():
        raise ValueError("duplicate OptiPrime observation/model rows")

    query = predictions.rename(
        columns={
            "optiprime_pred": "first_optiprime_pred",
            **{f"rate_{name}": f"first_rate_{name}" for name in RATE_NAMES},
        }
    )
    donor = predictions.rename(
        columns={
            "observation_id": "donor_observation_id",
            "optiprime_pred": "second_optiprime_pred",
            **{f"rate_{name}": f"second_rate_{name}" for name in RATE_NAMES},
        }
    )
    columns = ["cell", "observation_id", "model", "first_optiprime_pred"] + [
        f"first_rate_{name}" for name in RATE_NAMES
    ]
    model_pairs = pairs.merge(query[columns], on=["cell", "observation_id"], validate="many_to_many")
    columns = ["cell", "donor_observation_id", "model", "second_optiprime_pred"] + [
        f"second_rate_{name}" for name in RATE_NAMES
    ]
    model_pairs = model_pairs.merge(
        donor[columns],
        on=["cell", "donor_observation_id", "model"],
        validate="many_to_one",
    )
    model_pairs["optiprime_delta_model"] = (
        model_pairs.first_optiprime_pred - model_pairs.second_optiprime_pred
    )
    tiny = np.finfo(np.float32).tiny
    for name in RATE_NAMES:
        model_pairs[f"delta_log_rate_{name}_model"] = np.log(
            model_pairs[f"first_rate_{name}"].clip(lower=tiny)
        ) - np.log(model_pairs[f"second_rate_{name}"].clip(lower=tiny))
    aggregations: dict[str, list[str]] = {"optiprime_delta_model": ["mean", "std"]}
    for name in RATE_NAMES:
        aggregations[f"delta_log_rate_{name}_model"] = ["mean", "std"]
    ensemble = model_pairs.groupby("pair_id", sort=False).agg(aggregations)
    ensemble.columns = [f"{column}_{stat}" for column, stat in ensemble.columns]
    ensemble = ensemble.reset_index()
    rename = {
        "optiprime_delta_model_mean": "optiprime_delta",
        "optiprime_delta_model_std": "optiprime_delta_std",
    }
    rename.update(
        {
            f"delta_log_rate_{name}_model_mean": f"delta_log_rate_{name}"
            for name in RATE_NAMES
        }
    )
    rename.update(
        {
            f"delta_log_rate_{name}_model_std": f"delta_log_rate_{name}_std"
            for name in RATE_NAMES
        }
    )
    ensemble = ensemble.rename(columns=rename)
    frame = pairs.merge(ensemble, on="pair_id", validate="one_to_one")
    expected_models = len(config["optiprime"]["weights"])
    if not model_pairs.groupby("pair_id").model.nunique().eq(expected_models).all():
        raise ValueError("some pairs are missing OptiPrime released weights")
    frame["exact_context"] = frame.cell.isin(config["sampling"]["exact_context_cells"])
    return add_signal_columns(frame)


def add_signal_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["tfm"] = result["tfm_delta"]
    result["optiprime_efficiency"] = result["optiprime_delta"]
    result["entry_binding"] = result["delta_log_rate_pe_on"]
    result["reverse_transcription"] = result["delta_log_rate_syn"]
    result["early_productive"] = result.entry_binding + result.reverse_transcription
    result["repair_choice"] = result.delta_log_rate_rep_e - result.delta_log_rate_rep_u
    result["mmr_escape"] = result.delta_log_rate_muts_off - result.delta_log_rate_mmr
    result["productive_path"] = (
        result.early_productive + result.repair_choice + result.mmr_escape
    )
    base = [
        "tfm",
        "optiprime_efficiency",
        "entry_binding",
        "reverse_transcription",
        "repair_choice",
        "mmr_escape",
        "productive_path",
    ]
    for column in base:
        result[f"rank_{column}"] = _rank_signed(result, column)
    result["tfm_optiprime_mean_rank"] = (
        result.rank_tfm + result.rank_optiprime_efficiency
    ) / 2.0
    agree = _same_sign(
        [
            result.rank_tfm.to_numpy(),
            result.rank_optiprime_efficiency.to_numpy(),
        ]
    )
    result["tfm_optiprime_signed_min"] = 0.0
    result.loc[agree, "tfm_optiprime_signed_min"] = (
        np.sign(result.loc[agree, "rank_tfm"])
        * np.minimum(
            result.loc[agree, "rank_tfm"].abs(),
            result.loc[agree, "rank_optiprime_efficiency"].abs(),
        )
    )
    result["tfm_mechanism_mean_rank"] = (
        result.rank_tfm + result.rank_productive_path
    ) / 2.0
    result["three_way_mean_rank"] = (
        result.rank_tfm
        + result.rank_optiprime_efficiency
        + result.rank_productive_path
    ) / 3.0
    agree_three = _same_sign(
        [
            result.rank_tfm.to_numpy(),
            result.rank_optiprime_efficiency.to_numpy(),
            result.rank_productive_path.to_numpy(),
        ]
    )
    result["three_way_signed_min"] = 0.0
    result.loc[agree_three, "three_way_signed_min"] = (
        np.sign(result.loc[agree_three, "rank_tfm"])
        * np.minimum.reduce(
            [
                result.loc[agree_three, "rank_tfm"].abs().to_numpy(),
                result.loc[agree_three, "rank_optiprime_efficiency"].abs().to_numpy(),
                result.loc[agree_three, "rank_productive_path"].abs().to_numpy(),
            ]
        )
    )
    tfm_floor = max(float(result.tfm_delta_std.median()), 1.0e-3)
    opti_floor = max(float(result.optiprime_delta_std.median()), 1.0e-3)
    result["tfm_uncertainty_score"] = result.tfm / (result.tfm_delta_std + tfm_floor)
    result["opti_uncertainty_score"] = result.optiprime_efficiency / (
        result.optiprime_delta_std + opti_floor
    )
    result["uncertainty_consensus"] = (
        _rank_signed(result, "tfm_uncertainty_score")
        + _rank_signed(result, "opti_uncertainty_score")
    ) / 2.0
    return result


def _spearman(x: np.ndarray, y: np.ndarray) -> float:
    if len(x) < 3 or np.unique(x).size < 2 or np.unique(y).size < 2:
        return float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        return float(stats.spearmanr(x, y).statistic)


def _metric(frame: pd.DataFrame, signal: str) -> dict[str, float | int]:
    values = frame[[signal, "observed_delta"]].replace([np.inf, -np.inf], np.nan).dropna()
    total = len(values)
    values = values.loc[values[signal].abs().gt(1.0e-12)]
    if values.empty:
        return {
            "n": total,
            "decided_n": 0,
            "coverage": 0.0,
            "spearman": float("nan"),
            "direction_accuracy": float("nan"),
            "mean_directional_uplift": float("nan"),
        }
    comparable = values.observed_delta.ne(0)
    accuracy = np.mean(
        np.sign(values.loc[comparable, signal])
        == np.sign(values.loc[comparable, "observed_delta"])
    )
    uplift = np.mean(np.sign(values[signal]) * values.observed_delta)
    return {
        "n": total,
        "decided_n": len(values),
        "coverage": len(values) / total if total else float("nan"),
        "spearman": _spearman(
            values[signal].to_numpy(float), values.observed_delta.to_numpy(float)
        ),
        "direction_accuracy": float(accuracy),
        "mean_directional_uplift": float(uplift),
    }


def _cluster_bootstrap(
    frame: pd.DataFrame,
    signal: str,
    repeats: int,
    seed_key: str,
) -> tuple[float, float, float, float]:
    decided = frame.loc[frame[signal].abs().gt(1.0e-12)].copy()
    clusters = decided.target_locus_id.unique()
    if len(clusters) < 2 or repeats <= 0:
        return (float("nan"),) * 4
    cluster_codes, _ = pd.factorize(decided.target_locus_id, sort=True)
    rows_by_cluster = [np.flatnonzero(cluster_codes == index) for index in range(len(clusters))]
    signal_values = decided[signal].to_numpy(float)
    observed_values = decided.observed_delta.to_numpy(float)
    rng = np.random.default_rng(int(stable_hash(seed_key)[:8], 16))
    correlations, accuracies = [], []
    for _ in range(repeats):
        sampled = rng.integers(0, len(clusters), size=len(clusters))
        indices = np.concatenate([rows_by_cluster[index] for index in sampled])
        x = signal_values[indices]
        y = observed_values[indices]
        correlation = _spearman(x, y)
        if np.isfinite(correlation):
            correlations.append(correlation)
        comparable = y != 0
        if comparable.any():
            accuracies.append(float(np.mean(np.sign(x[comparable]) == np.sign(y[comparable]))))
    if len(correlations) < 20 or len(accuracies) < 20:
        return (float("nan"),) * 4
    return (
        *np.quantile(correlations, [0.025, 0.975]).astype(float),
        *np.quantile(accuracies, [0.025, 0.975]).astype(float),
    )


def _paired_bootstrap_difference(
    frame: pd.DataFrame,
    first: str,
    second: str,
    repeats: int,
) -> dict[str, float]:
    values = frame.loc[
        frame[first].abs().gt(1.0e-12) & frame[second].abs().gt(1.0e-12)
    ].copy()
    x_first = values[first].to_numpy(float)
    x_second = values[second].to_numpy(float)
    observed = values.observed_delta.to_numpy(float)
    cluster_codes, clusters = pd.factorize(values.target_locus_id, sort=True)
    rows_by_cluster = [np.flatnonzero(cluster_codes == index) for index in range(len(clusters))]
    rng = np.random.default_rng(int(stable_hash("paired", first, second)[:8], 16))
    rho_differences, accuracy_differences = [], []
    for _ in range(repeats):
        sampled = rng.integers(0, len(clusters), size=len(clusters))
        indices = np.concatenate([rows_by_cluster[index] for index in sampled])
        y = observed[indices]
        rho_differences.append(
            _spearman(x_first[indices], y) - _spearman(x_second[indices], y)
        )
        comparable = y != 0
        accuracy_differences.append(
            float(
                np.mean(np.sign(x_first[indices][comparable]) == np.sign(y[comparable]))
                - np.mean(np.sign(x_second[indices][comparable]) == np.sign(y[comparable]))
            )
        )
    rho_array = np.asarray(rho_differences)
    accuracy_array = np.asarray(accuracy_differences)
    return {
        "common_pairs": len(values),
        "spearman_difference": _spearman(x_first, observed) - _spearman(x_second, observed),
        "spearman_difference_ci_low": float(np.quantile(rho_array, 0.025)),
        "spearman_difference_ci_high": float(np.quantile(rho_array, 0.975)),
        "probability_spearman_difference_positive": float(np.mean(rho_array > 0)),
        "direction_accuracy_difference_ci_low": float(np.quantile(accuracy_array, 0.025)),
        "direction_accuracy_difference_ci_high": float(np.quantile(accuracy_array, 0.975)),
    }


def _fit_sparse_stack(config: dict, frame: pd.DataFrame) -> tuple[pd.Series, pd.DataFrame, dict]:
    inputs = [
        "rank_tfm",
        "rank_optiprime_efficiency",
        "rank_entry_binding",
        "rank_reverse_transcription",
        "rank_repair_choice",
        "rank_mmr_escape",
    ]
    train = frame.loc[
        frame.exact_context & frame.screening_selected & frame.split.eq("discovery")
    ].copy()
    train["target_rank"] = train.groupby("cell").observed_delta.transform(
        lambda values: values.rank(method="average", pct=True) * 2.0 - 1.0
    )
    x = train[inputs].to_numpy(float)
    y = train.target_rank.to_numpy(float)
    groups = train.target_locus_id.to_numpy()
    folds = min(int(config["analysis"]["cross_validation_folds"]), len(np.unique(groups)))
    splitter = GroupKFold(n_splits=folds)
    rows = []
    for alpha in map(float, config["analysis"]["lasso_alphas"]):
        scores = []
        nonzero = []
        for train_index, test_index in splitter.split(x, y, groups):
            model = Lasso(alpha=alpha, positive=True, fit_intercept=False, max_iter=20000)
            model.fit(x[train_index], y[train_index])
            scores.append(_spearman(model.predict(x[test_index]), y[test_index]))
            nonzero.append(int(np.count_nonzero(model.coef_)))
        rows.append(
            {
                "alpha": alpha,
                "mean_cv_spearman": float(np.nanmean(scores)),
                "std_cv_spearman": float(np.nanstd(scores, ddof=1)),
                "mean_nonzero_coefficients": float(np.mean(nonzero)),
            }
        )
    cv = pd.DataFrame(rows).sort_values(
        ["mean_cv_spearman", "alpha"], ascending=[False, False]
    )
    selected_alpha = float(cv.iloc[0].alpha)
    model = Lasso(alpha=selected_alpha, positive=True, fit_intercept=False, max_iter=20000)
    model.fit(x, y)
    coefficients = pd.Series(model.coef_, index=inputs, name="coefficient")
    signal = pd.Series(model.predict(frame[inputs].to_numpy(float)), index=frame.index)
    metadata = {
        "selected_alpha": selected_alpha,
        "training_pairs": len(train),
        "training_loci": int(train.target_locus_id.nunique()),
        "coefficients": {key: float(value) for key, value in coefficients.items()},
    }
    return signal, cv, metadata


def _evaluate_scopes(config: dict, frame: pd.DataFrame, signals: list[str]) -> pd.DataFrame:
    scopes = {
        "discovery_screening_exact": frame.loc[
            frame.exact_context & frame.screening_selected & frame.split.eq("discovery")
        ],
        "validation_screening_exact": frame.loc[
            frame.exact_context & frame.screening_selected & frame.split.eq("validation")
        ],
        "full_screening_exact": frame.loc[frame.exact_context & frame.screening_selected],
        "mouse_screening_proxy": frame.loc[~frame.exact_context & frame.screening_selected],
    }
    bootstrap_repeats = int(config["analysis"]["bootstrap_iterations"])
    rows = []
    for scope, subset in scopes.items():
        for signal in signals:
            row: dict[str, Any] = {"scope": scope, "signal": signal, **_metric(subset, signal)}
            if scope in {"discovery_screening_exact", "validation_screening_exact"}:
                low, high, acc_low, acc_high = _cluster_bootstrap(
                    subset, signal, bootstrap_repeats, f"{scope}/{signal}"
                )
                row.update(
                    {
                        "spearman_ci_low": low,
                        "spearman_ci_high": high,
                        "direction_accuracy_ci_low": acc_low,
                        "direction_accuracy_ci_high": acc_high,
                    }
                )
            rows.append(row)
    return pd.DataFrame(rows)


def _top_fraction_metrics(config: dict, frame: pd.DataFrame, signals: list[str]) -> pd.DataFrame:
    subset = frame.loc[
        frame.exact_context & frame.screening_selected & frame.split.eq("validation")
    ]
    rows = []
    for signal in signals:
        decided = subset.loc[subset[signal].abs().gt(1.0e-12)].copy()
        decided = decided.sort_values(signal, key=lambda values: values.abs(), ascending=False)
        for fraction in map(float, config["analysis"]["top_fractions"]):
            count = min(len(decided), max(1, int(math.ceil(fraction * len(subset)))))
            selected = decided.head(count)
            rows.append(
                {
                    "signal": signal,
                    "requested_fraction": fraction,
                    "selected_n": len(selected),
                    "coverage_of_validation": len(selected) / len(subset),
                    **_metric(selected, signal),
                }
            )
    return pd.DataFrame(rows)


def _group_pathway_metrics(config: dict, frame: pd.DataFrame) -> pd.DataFrame:
    groups = list(map(str, config["sampling"]["groups"]))
    pathways = [
        "entry_binding",
        "reverse_transcription",
        "early_productive",
        "repair_choice",
        "mmr_escape",
        "productive_path",
        "optiprime_efficiency",
        "tfm",
    ]
    rows = []
    for split in ["discovery", "validation"]:
        for group in groups:
            subset = frame.loc[
                frame.exact_context
                & frame.split.eq(split)
                & frame[f"selected_{group}"]
                & frame.dominant_group.eq(group)
                & frame[f"specificity_{group}"].ge(0.6)
            ]
            for signal in pathways:
                rows.append(
                    {
                        "split": split,
                        "group": group,
                        "signal": signal,
                        **_metric(subset, signal),
                    }
                )
    return pd.DataFrame(rows)


def _cell_metrics(frame: pd.DataFrame, signals: list[str]) -> pd.DataFrame:
    subset = frame.loc[
        frame.exact_context & frame.screening_selected & frame.split.eq("validation")
    ]
    rows = []
    for cell, values in subset.groupby("cell", sort=True):
        for signal in signals:
            rows.append({"cell": cell, "signal": signal, **_metric(values, signal)})
    return pd.DataFrame(rows)


def _legacy_metrics(config: dict) -> pd.DataFrame:
    root = resolve_path(config["paths"]["legacy_alignment_run"])
    path = root / "pair_ensemble_alignment.parquet"
    if not path.is_file():
        return pd.DataFrame()
    legacy = pd.read_parquet(path)
    truth = pd.read_parquet(
        resolve_path(config["paths"]["wide_table"]),
        columns=["observation_id", "editing_efficiency_fraction"],
    ).drop_duplicates("observation_id").set_index("observation_id").editing_efficiency_fraction
    legacy = legacy.rename(
        columns={
            "tfm_delta_original_minus_swapped": "tfm_delta",
            "optiprime_delta_query_minus_donor": "optiprime_delta",
        }
    )
    legacy["observed_delta"] = (
        legacy.observation_id.map(truth) - legacy.donor_observation_id.map(truth)
    )
    legacy["tfm_delta_std"] = 0.0
    legacy["optiprime_delta_std"] = legacy.optiprime_delta_query_minus_donor_std
    legacy["target_locus_id"] = legacy.query_target_locus_id
    legacy = add_signal_columns(legacy)
    legacy = legacy.loc[legacy.exact_released_context]
    rows = []
    for group, subset in legacy.groupby("group", sort=True):
        for signal in PREDEFINED_SIGNALS:
            rows.append({"group": group, "signal": signal, **_metric(subset, signal)})
    return pd.DataFrame(rows)


def _plot_signal_performance(metrics: pd.DataFrame, report_root: Path) -> None:
    values = metrics.loc[metrics.scope.eq("validation_screening_exact")].sort_values("spearman")
    labels = [
        SIGNAL_LABELS.get(row.signal, row.signal)
        + (f"（覆盖{row.coverage:.0%}）" if row.coverage < 0.95 else "")
        for _, row in values.iterrows()
    ]
    fig, ax = plt.subplots(figsize=(9, 7))
    colors = ["#2b8cbe" if value >= 0 else "#d95f0e" for value in values.spearman]
    ax.barh(labels, values.spearman, color=colors)
    ax.axvline(0, color="black", linewidth=0.8)
    ax.set_xlabel("验证集 Spearman 相关（仅统计信号作出判断的配对）")
    ax.set_title("同位点真实序列：信号对实测效率差的解释能力")
    fig.tight_layout()
    fig.savefig(report_root / "signal_performance.png", dpi=180)
    plt.close(fig)


def _plot_coverage_accuracy(top: pd.DataFrame, report_root: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 6))
    selected = [
        "tfm",
        "optiprime_efficiency",
        "tfm_optiprime_mean_rank",
        "tfm_optiprime_signed_min",
        "three_way_mean_rank",
        "three_way_signed_min",
        "learned_sparse_stack",
    ]
    for signal in selected:
        values = top.loc[top.signal.eq(signal)].sort_values("coverage_of_validation")
        if values.empty:
            continue
        ax.plot(
            values.coverage_of_validation,
            values.direction_accuracy,
            marker="o",
            label=SIGNAL_LABELS.get(signal, signal),
        )
    ax.set_xlabel("验证集覆盖率")
    ax.set_ylabel("方向正确率")
    ax.set_ylim(0.45, 1.0)
    ax.legend(fontsize=8)
    ax.set_title("只选择高置信配对时的覆盖率—正确率")
    fig.tight_layout()
    fig.savefig(report_root / "coverage_direction_accuracy.png", dpi=180)
    plt.close(fig)


def _plot_group_heatmap(group_metrics: pd.DataFrame, report_root: Path) -> None:
    values = group_metrics.loc[group_metrics.split.eq("validation")].pivot(
        index="group", columns="signal", values="spearman"
    )
    fig, ax = plt.subplots(figsize=(10, 5))
    image = ax.imshow(values.to_numpy(float), vmin=-0.5, vmax=0.5, cmap="coolwarm")
    ax.set_xticks(range(len(values.columns)), [SIGNAL_LABELS.get(x, x) for x in values.columns], rotation=45, ha="right")
    ax.set_yticks(range(len(values.index)), values.index)
    for row in range(len(values.index)):
        for column in range(len(values.columns)):
            value = values.iloc[row, column]
            ax.text(column, row, "NA" if not np.isfinite(value) else f"{value:.2f}", ha="center", va="center", fontsize=8)
    fig.colorbar(image, ax=ax, label="Spearman")
    ax.set_title("特征组配对与动力学信号的验证集对应")
    fig.tight_layout()
    fig.savefig(report_root / "group_pathway_heatmap.png", dpi=180)
    plt.close(fig)


def _fmt(value: Any, digits: int = 3) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "NA"
    return "NA" if not np.isfinite(number) else f"{number:.{digits}f}"


def analyze(config: dict, run_root: Path, report_root: Path) -> Path:
    frame = build_pair_signals(config, run_root)
    sparse_signal, sparse_cv, sparse_metadata = _fit_sparse_stack(config, frame)
    frame["learned_sparse_stack"] = sparse_signal
    signals = [*PREDEFINED_SIGNALS, "learned_sparse_stack"]
    metrics = _evaluate_scopes(config, frame, signals)
    top = _top_fraction_metrics(config, frame, signals)
    group_metrics = _group_pathway_metrics(config, frame)
    cell_metrics = _cell_metrics(frame, signals)
    legacy = _legacy_metrics(config)

    discovery = metrics.loc[metrics.scope.eq("discovery_screening_exact")].copy()
    discovery["selection_score"] = discovery.spearman * np.sqrt(discovery.coverage)
    selected = discovery.sort_values(
        ["selection_score", "direction_accuracy", "signal"], ascending=[False, False, True]
    ).iloc[0]
    selected_signal = str(selected.signal)
    validation = metrics.loc[
        metrics.scope.eq("validation_screening_exact") & metrics.signal.eq(selected_signal)
    ].iloc[0]
    baselines = metrics.loc[
        metrics.scope.eq("validation_screening_exact")
        & metrics.signal.isin(["tfm", "optiprime_efficiency"])
    ]
    validation_frame = frame.loc[
        frame.exact_context & frame.screening_selected & frame.split.eq("validation")
    ]
    paired_tfm = _paired_bootstrap_difference(
        validation_frame,
        selected_signal,
        "tfm",
        int(config["analysis"]["bootstrap_iterations"]),
    )
    high_confidence = {}
    for signal in ["tfm_optiprime_signed_min", "three_way_signed_min"]:
        row = metrics.loc[
            metrics.scope.eq("validation_screening_exact") & metrics.signal.eq(signal)
        ].iloc[0]
        high_confidence[signal] = {
            "n": int(row.n),
            "decided_n": int(row.decided_n),
            "coverage": float(row.coverage),
            "spearman": float(row.spearman),
            "spearman_ci": [float(row.spearman_ci_low), float(row.spearman_ci_high)],
            "direction_accuracy": float(row.direction_accuracy),
            "direction_accuracy_ci": [
                float(row.direction_accuracy_ci_low),
                float(row.direction_accuracy_ci_high),
            ],
            "mean_directional_uplift": float(row.mean_directional_uplift),
        }

    report_root.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(run_root / "pair_signals.parquet", index=False)
    metrics.to_csv(report_root / "signal_metrics.csv", index=False)
    top.to_csv(report_root / "coverage_direction_accuracy.csv", index=False)
    group_metrics.to_csv(report_root / "group_pathway_metrics.csv", index=False)
    cell_metrics.to_csv(report_root / "cell_signal_metrics.csv", index=False)
    sparse_cv.to_csv(report_root / "sparse_stack_cv.csv", index=False)
    if not legacy.empty:
        legacy.to_csv(report_root / "legacy_cross_locus_metrics.csv", index=False)
    _plot_signal_performance(metrics, report_root)
    _plot_coverage_accuracy(top, report_root)
    _plot_group_heatmap(group_metrics, report_root)

    validation_count = int(
        frame.loc[
            frame.exact_context & frame.screening_selected & frame.split.eq("validation")
        ].shape[0]
    )
    summary = {
        "format": "team.interpretable_signal_discovery.v1",
        "pairs": len(frame),
        "unique_loci": int(frame.target_locus_id.nunique()),
        "exact_context_pairs": int(frame.exact_context.sum()),
        "validation_screening_pairs": validation_count,
        "cell_locus_units": int(frame[["cell", "target_locus_id"]].drop_duplicates().shape[0]),
        "selected_on_discovery": {
            "signal": selected_signal,
            "label": SIGNAL_LABELS.get(selected_signal, selected_signal),
            "selection_score": float(selected.selection_score),
            "discovery_spearman": float(selected.spearman),
            "discovery_coverage": float(selected.coverage),
        },
        "heldout_validation": {
            "spearman": float(validation.spearman),
            "spearman_ci": [
                float(validation.spearman_ci_low),
                float(validation.spearman_ci_high),
            ],
            "direction_accuracy": float(validation.direction_accuracy),
            "direction_accuracy_ci": [
                float(validation.direction_accuracy_ci_low),
                float(validation.direction_accuracy_ci_high),
            ],
            "coverage": float(validation.coverage),
        },
        "sparse_stack": sparse_metadata,
        "selected_vs_tfm_paired_bootstrap": paired_tfm,
        "high_confidence_filters": high_confidence,
        "interpretation_boundary": (
            "Retrospective same-locus validation. TFM pair differences use common held-out "
            "seeds, but OptiPrime training overlap may remain; prospective wet-lab data are required."
        ),
    }
    write_json(report_root / "summary.json", summary)

    baseline_lines = []
    for _, row in baselines.iterrows():
        baseline_lines.append(
            f"- {SIGNAL_LABELS[row.signal]}：Spearman={_fmt(row.spearman)}，"
            f"方向正确率={_fmt(row.direction_accuracy)}。"
        )
    coefficient_lines = [
        f"- {name.replace('rank_', '')}: {_fmt(value)}"
        for name, value in sparse_metadata["coefficients"].items()
    ]
    filter_lines = [
        f"- {SIGNAL_LABELS[signal]}：覆盖率={_fmt(values['coverage'])}，"
        f"方向正确率={_fmt(values['direction_accuracy'])} "
        f"（{_fmt(values['direction_accuracy_ci'][0])}–{_fmt(values['direction_accuracy_ci'][1])}），"
        f"Spearman={_fmt(values['spearman'])} "
        f"（{_fmt(values['spearman_ci'][0])}–{_fmt(values['spearman_ci'][1])}）。"
        for signal, values in high_confidence.items()
    ]

    def signal_row(signal: str) -> pd.Series:
        return metrics.loc[
            metrics.scope.eq("validation_screening_exact") & metrics.signal.eq(signal)
        ].iloc[0]

    def cell_row(cell: str, signal: str) -> pd.Series:
        return cell_metrics.loc[
            cell_metrics.cell.eq(cell) & cell_metrics.signal.eq(signal)
        ].iloc[0]

    def group_row(split: str, group: str, signal: str) -> pd.Series:
        return group_metrics.loc[
            group_metrics.split.eq(split)
            & group_metrics.group.eq(group)
            & group_metrics.signal.eq(signal)
        ].iloc[0]

    entry = signal_row("entry_binding")
    early = signal_row("early_productive")
    productive = signal_row("productive_path")
    thermo_entry_discovery = group_row("discovery", "thermodynamics", "entry_binding")
    thermo_entry_validation = group_row("validation", "thermodynamics", "entry_binding")
    extension_syn_discovery = group_row(
        "discovery", "extension_composition", "reverse_transcription"
    )
    extension_syn_validation = group_row(
        "validation", "extension_composition", "reverse_transcription"
    )
    spacer_entry_discovery = group_row(
        "discovery", "spacer_and_local_sequence", "entry_binding"
    )
    spacer_entry_validation = group_row(
        "validation", "spacer_and_local_sequence", "entry_binding"
    )
    geometry_repair_discovery = group_row("discovery", "design_geometry", "repair_choice")
    geometry_repair_validation = group_row("validation", "design_geometry", "repair_choice")
    cell_lines = [
        (
            f"- {cell}：TFM={_fmt(cell_row(cell, 'tfm').spearman)}；"
            f"OptiPrime 总效率={_fmt(cell_row(cell, 'optiprime_efficiency').spearman)}；"
            f"进入/PBS 结合={_fmt(cell_row(cell, 'entry_binding').spearman)}。"
        )
        for cell in config["sampling"]["exact_context_cells"]
    ]
    lines = [
        "# 可解释信号发现：同位点真实序列验证",
        "",
        f"共构建 {len(frame)} 个真实序列配对，覆盖 {frame.target_locus_id.nunique()} 个唯一靶位点"
        f"和 {summary['cell_locus_units']} 个细胞—位点组合；"
        f"主验证集包含 {validation_count} 个精确 OptiPrime 细胞条件下的配对，且与发现集按位点完全隔离。",
        "",
        "## 冻结后主结果",
        "",
        f"发现集按预先规定的 Spearman×√覆盖率选择出“{SIGNAL_LABELS.get(selected_signal, selected_signal)}”。"
        f"它在未参与选择的同位点验证集中 Spearman={_fmt(validation.spearman)} "
        f"（95% 区间 {_fmt(validation.spearman_ci_low)}–{_fmt(validation.spearman_ci_high)}），"
        f"方向正确率={_fmt(validation.direction_accuracy)} "
        f"（{_fmt(validation.direction_accuracy_ci_low)}–{_fmt(validation.direction_accuracy_ci_high)}），"
        f"覆盖率={_fmt(validation.coverage)}。",
        "",
        "单模型基线：",
        "",
        *baseline_lines,
        "",
        (
            f"冻结组合相对 TFM 的 Spearman 差为 {_fmt(paired_tfm['spearman_difference'])}；"
            f"配对重采样区间为 {_fmt(paired_tfm['spearman_difference_ci_low'])}–"
            f"{_fmt(paired_tfm['spearman_difference_ci_high'])}。"
            "该区间若跨过 0，表示当前数据不足以证明组合优于 TFM。"
        ),
        "",
        "把 OptiPrime 用作方向一致性过滤器时：",
        "",
        *filter_lines,
        "",
        "## 稀疏组合",
        "",
        f"稀疏正权重模型只在发现集拟合，选择的惩罚强度为 {sparse_metadata['selected_alpha']}；"
        "各输入权重如下（零表示该信号未被保留）：",
        "",
        *coefficient_lines,
        "",
        "## 动力学信号的正结果与负结果",
        "",
        (
            "单独的过程信号中，进入/PBS 结合的验证相关为 "
            f"{_fmt(entry.spearman)}；再加逆转录合成得到 {_fmt(early.spearman)}；"
            f"继续加入修复方向和错配修复逃逸后为 {_fmt(productive.spearman)}。"
            "复杂度增加没有带来持续增益。"
        ),
        "",
        (
            "在目标特征占主要差异且特征纯度至少为 0.6 的严格配对中，"
            f"热力学特征→进入/PBS 结合在发现集为 {_fmt(thermo_entry_discovery.spearman)} "
            f"（n={int(thermo_entry_discovery.n)}），验证集为 {_fmt(thermo_entry_validation.spearman)} "
            f"（n={int(thermo_entry_validation.n)}）。这是目前最稳定的过程线索。"
        ),
        "",
        (
            f"延伸组成→逆转录合成在发现/验证集为 {_fmt(extension_syn_discovery.spearman)}/"
            f"{_fmt(extension_syn_validation.spearman)}；spacer 与局部序列→进入/PBS 结合为 "
            f"{_fmt(spacer_entry_discovery.spearman)}/{_fmt(spacer_entry_validation.spearman)}；"
            f"设计几何→修复方向为 {_fmt(geometry_repair_discovery.spearman)}/"
            f"{_fmt(geometry_repair_validation.spearman)}。后三项未稳定复现，而且严格配对样本较少。"
        ),
        "",
        "逐细胞的验证相关：",
        "",
        *cell_lines,
        "",
        "K562 的 OptiPrime 总效率和进入信号接近零或为负，因此不能把 A549、HeLa 中的动力学对应外推到所有细胞。",
        "",
        "## 如何阅读",
        "",
        "`signal_metrics.csv` 给出全部预定义信号在发现集、验证集和小鼠代理条件中的结果；"
        "`coverage_direction_accuracy.csv` 检查只取高置信配对时，正确率提高是否以大量降低覆盖率为代价；"
        "`group_pathway_metrics.csv` 检查不同特征组更接近进入、合成、修复方向还是错配修复逃逸。",
        "方向正确率只在实测差值非零的配对中计算；覆盖率仍以全部验证配对为分母。",
        "",
        "## 结论边界",
        "",
        "本实验解决了跨位点 donor 和混合特征向量两个主要问题，并用未见位点验证限制事后挑选。"
        "它仍使用历史数据；OptiPrime 公开模型与这些数据可能存在训练重叠。最稳定的信号应冻结后用于新的同位点湿实验，"
        "再判断它是否具有前瞻解释力。",
    ]
    result_path = report_root / "RESULTS.md"
    result_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return result_path
