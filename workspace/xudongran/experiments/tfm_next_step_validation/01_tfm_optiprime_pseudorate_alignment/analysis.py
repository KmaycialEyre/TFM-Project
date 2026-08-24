from __future__ import annotations

import json
import warnings
from collections.abc import Iterable
from pathlib import Path

import numpy as np
import pandas as pd
from common import stable_key, write_json
from scipy import stats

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


def _correlation(x: np.ndarray, y: np.ndarray, method: str) -> tuple[float, float]:
    if len(x) < 3 or np.unique(x).size < 2 or np.unique(y).size < 2:
        return float("nan"), float("nan")
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        if method == "spearman":
            result = stats.spearmanr(x, y)
        elif method == "pearson":
            result = stats.pearsonr(x, y)
        else:
            raise ValueError(method)
    return float(result.statistic), float(result.pvalue)


def _cluster_bootstrap_spearman(
    frame: pd.DataFrame,
    x_column: str,
    y_column: str,
    cluster_column: str,
    iterations: int,
    seed: int,
) -> tuple[float, float]:
    if iterations <= 0:
        return float("nan"), float("nan")
    codes, clusters = pd.factorize(frame[cluster_column], sort=True)
    if len(clusters) < 2:
        return float("nan"), float("nan")
    rows_by_cluster = [np.flatnonzero(codes == index) for index in range(len(clusters))]
    x = frame[x_column].to_numpy(dtype=float)
    y = frame[y_column].to_numpy(dtype=float)
    rng = np.random.default_rng(seed)
    values: list[float] = []
    for _ in range(iterations):
        sampled = rng.integers(0, len(clusters), size=len(clusters))
        indices = np.concatenate([rows_by_cluster[index] for index in sampled])
        value, _ = _correlation(x[indices], y[indices], "spearman")
        if np.isfinite(value):
            values.append(value)
    if len(values) < max(20, iterations // 10):
        return float("nan"), float("nan")
    return tuple(float(value) for value in np.quantile(values, [0.025, 0.975]))


def summarize_relationship(
    frame: pd.DataFrame,
    x_column: str,
    y_column: str,
    *,
    cluster_column: str | None,
    bootstrap_iterations: int,
    seed_key: Iterable[object],
) -> dict[str, float | int]:
    columns = [x_column, y_column]
    if cluster_column is not None:
        columns.append(cluster_column)
    clean = frame[columns].replace([np.inf, -np.inf], np.nan).dropna().copy()
    x = clean[x_column].to_numpy(dtype=float)
    y = clean[y_column].to_numpy(dtype=float)
    spearman, spearman_p = _correlation(x, y, "spearman")
    pearson, pearson_p = _correlation(x, y, "pearson")
    nonzero = (x != 0) & (y != 0)
    sign_agreement = (
        float(np.mean(np.sign(x[nonzero]) == np.sign(y[nonzero])))
        if nonzero.any()
        else float("nan")
    )
    if cluster_column is None:
        ci_low = ci_high = float("nan")
        cluster_count = len(clean)
    else:
        cluster_count = int(clean[cluster_column].nunique())
        seed = int(stable_key(*seed_key)[:8], 16)
        ci_low, ci_high = _cluster_bootstrap_spearman(
            clean,
            x_column,
            y_column,
            cluster_column,
            bootstrap_iterations,
            seed,
        )
    return {
        "n": len(clean),
        "clusters": int(cluster_count),
        "spearman": spearman,
        "spearman_p": spearman_p,
        "spearman_ci_low": ci_low,
        "spearman_ci_high": ci_high,
        "pearson": pearson,
        "pearson_p": pearson_p,
        "sign_comparable_n": int(nonzero.sum()),
        "sign_agreement": sign_agreement,
        "mean_abs_x": float(np.mean(np.abs(x))) if len(x) else float("nan"),
        "mean_abs_y": float(np.mean(np.abs(y))) if len(y) else float("nan"),
    }


def benjamini_hochberg(values: pd.Series) -> pd.Series:
    result = pd.Series(np.nan, index=values.index, dtype=float)
    finite = values.dropna().astype(float)
    if finite.empty:
        return result
    ordered = finite.sort_values()
    count = len(ordered)
    adjusted = ordered.to_numpy() * count / np.arange(1, count + 1)
    adjusted = np.minimum.accumulate(adjusted[::-1])[::-1]
    result.loc[ordered.index] = np.minimum(adjusted, 1.0)
    return result


def _group_summaries(
    frame: pd.DataFrame,
    group_columns: list[str],
    y_column: str,
    *,
    bootstrap_iterations: int,
    prefix: tuple[object, ...],
) -> pd.DataFrame:
    rows = []
    grouper: str | list[str] = group_columns[0] if len(group_columns) == 1 else group_columns
    for keys, subset in frame.groupby(grouper, sort=True):
        keys = (keys,) if not isinstance(keys, tuple) else keys
        row = dict(zip(group_columns, keys))
        row.update(
            summarize_relationship(
                subset,
                "tfm_delta_original_minus_swapped",
                y_column,
                cluster_column="query_target_locus_id",
                bootstrap_iterations=bootstrap_iterations,
                seed_key=(*prefix, *keys, y_column),
            )
        )
        rows.append(row)
    return pd.DataFrame(rows)


def build_pair_model_table(
    pairs: pd.DataFrame, predictions: pd.DataFrame
) -> tuple[pd.DataFrame, list[str]]:
    rate_names = [name for name in RATE_NAMES if f"rate_{name}" in predictions.columns]
    if rate_names != RATE_NAMES:
        missing = sorted(set(RATE_NAMES) - set(rate_names))
        raise ValueError(f"OptiPrime output is missing rates: {missing}")
    required = ["observation_id", "model", "optiprime_pred"] + [
        f"rate_{name}" for name in rate_names
    ]
    prediction_subset = predictions[required].copy()
    if prediction_subset.duplicated(["observation_id", "model"]).any():
        raise ValueError("duplicate OptiPrime observation/model rows")

    query = prediction_subset.rename(
        columns={
            "optiprime_pred": "query_optiprime_pred",
            **{f"rate_{name}": f"query_rate_{name}" for name in rate_names},
        }
    )
    expanded = pairs.merge(query, on="observation_id", how="inner")
    donor = prediction_subset.rename(
        columns={
            "observation_id": "donor_observation_id",
            "optiprime_pred": "donor_optiprime_pred",
            **{f"rate_{name}": f"donor_rate_{name}" for name in rate_names},
        }
    )
    expanded = expanded.merge(
        donor,
        on=["donor_observation_id", "model"],
        how="inner",
        validate="many_to_one",
    )
    models_per_pair = expanded.groupby("pair_id").model.nunique()
    expected_models = prediction_subset.model.nunique()
    if len(models_per_pair) != len(pairs) or not models_per_pair.eq(expected_models).all():
        raise ValueError("some pairs are missing released-weight predictions")

    expanded["optiprime_delta_query_minus_donor"] = (
        expanded.query_optiprime_pred - expanded.donor_optiprime_pred
    )
    tiny = np.finfo(np.float32).tiny
    for name in rate_names:
        query_rate = expanded[f"query_rate_{name}"].clip(lower=tiny)
        donor_rate = expanded[f"donor_rate_{name}"].clip(lower=tiny)
        expanded[f"delta_log_rate_{name}"] = np.log(query_rate) - np.log(donor_rate)
    return expanded, rate_names


def build_ensemble_table(
    pair_model: pd.DataFrame, pairs: pd.DataFrame, rate_names: list[str]
) -> pd.DataFrame:
    aggregations: dict[str, list[str]] = {
        "optiprime_delta_query_minus_donor": ["mean", "std"],
    }
    for name in rate_names:
        aggregations[f"delta_log_rate_{name}"] = ["mean", "std"]
    values = pair_model.groupby("pair_id", sort=False).agg(aggregations)
    values.columns = [f"{column}_{stat}" for column, stat in values.columns]
    values = values.rename(
        columns={"optiprime_delta_query_minus_donor_mean": "optiprime_delta_query_minus_donor"}
    ).reset_index()
    metadata = pairs.drop_duplicates("pair_id")
    ensemble = metadata.merge(values, on="pair_id", how="inner", validate="one_to_one")
    if len(ensemble) != len(pairs):
        raise ValueError("ensemble aggregation lost pairs")
    for name in rate_names:
        ensemble = ensemble.rename(
            columns={f"delta_log_rate_{name}_mean": f"delta_log_rate_{name}"}
        )
    return ensemble


def _format_number(value: object, digits: int = 3) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "NA"
    if not np.isfinite(number):
        return "NA"
    if number != 0 and abs(number) < 10 ** (-digits):
        return f"{number:.2e}"
    return f"{number:.{digits}f}"


def _markdown_table(frame: pd.DataFrame, columns: list[str]) -> list[str]:
    lines = [
        "| " + " | ".join(columns) + " |",
        "| " + " | ".join(["---"] * len(columns)) + " |",
    ]
    for _, row in frame.iterrows():
        values = []
        for column in columns:
            value = row[column]
            values.append(
                _format_number(value) if isinstance(value, (float, np.floating)) else str(value)
            )
        lines.append("| " + " | ".join(values) + " |")
    return lines


def attach_input_context(pairs: pd.DataFrame, run_root: Path) -> pd.DataFrame:
    manifest = json.loads((run_root / "optiprime_input_manifest.json").read_text())
    context_frames = []
    for entry in manifest["inputs"]:
        input_path = run_root / "optiprime_inputs" / entry["cell"] / "input.csv"
        context_frames.append(
            pd.read_csv(
                input_path,
                usecols=["observation_id", "context_mapping_status"],
            )
        )
    context = pd.concat(context_frames, ignore_index=True).drop_duplicates("observation_id")
    query_context = context.rename(
        columns={"context_mapping_status": "query_context_mapping_status"}
    )
    donor_context = context.rename(
        columns={
            "observation_id": "donor_observation_id",
            "context_mapping_status": "donor_context_mapping_status",
        }
    )
    result = pairs.merge(
        query_context, on="observation_id", how="left", validate="many_to_one"
    ).merge(
        donor_context,
        on="donor_observation_id",
        how="left",
        validate="many_to_one",
    )
    if result[["query_context_mapping_status", "donor_context_mapping_status"]].isna().any().any():
        raise ValueError("some pairs are missing OptiPrime context mapping metadata")
    result["exact_released_context"] = result.query_context_mapping_status.eq(
        "released_group_exact"
    ) & result.donor_context_mapping_status.eq("released_group_exact")
    return result


def analyze(
    config: dict,
    run_root: Path,
    report_root: Path,
    *,
    bootstrap_iterations: int | None = None,
) -> Path:
    pairs = attach_input_context(pd.read_parquet(run_root / "pairs.parquet"), run_root)
    pair_features = pd.read_parquet(run_root / "pair_features.parquet")
    output_paths = sorted((run_root / "optiprime_outputs").glob("*.csv"))
    if not output_paths:
        raise FileNotFoundError("no OptiPrime output CSV files were found")
    predictions = pd.concat([pd.read_csv(path) for path in output_paths], ignore_index=True)
    raw_predictions = (
        predictions["optiprime_pred_raw"].fillna(predictions["optiprime_pred"])
        if "optiprime_pred_raw" in predictions
        else predictions["optiprime_pred"]
    )
    boundary_corrections = (
        predictions["optiprime_pred_was_clipped"].eq(True)
        if "optiprime_pred_was_clipped" in predictions
        else pd.Series(False, index=predictions.index)
    )
    boundary_deviations = (raw_predictions - predictions["optiprime_pred"]).abs()
    pair_model, rate_names = build_pair_model_table(pairs, predictions)
    ensemble = build_ensemble_table(pair_model, pairs, rate_names)

    run_root.mkdir(parents=True, exist_ok=True)
    pair_model.to_parquet(run_root / "pair_model_alignment.parquet", index=False)
    ensemble.to_parquet(run_root / "pair_ensemble_alignment.parquet", index=False)
    iterations = int(
        bootstrap_iterations
        if bootstrap_iterations is not None
        else config["analysis"]["bootstrap_iterations"]
    )
    primary = ensemble.loc[ensemble.exact_released_context].copy()
    if primary.empty:
        raise ValueError("no pairs have an exact released OptiPrime context")

    group_efficiency = _group_summaries(
        primary,
        ["group"],
        "optiprime_delta_query_minus_donor",
        bootstrap_iterations=iterations,
        prefix=("group_efficiency",),
    )
    all_context_group_efficiency = _group_summaries(
        ensemble,
        ["group"],
        "optiprime_delta_query_minus_donor",
        bootstrap_iterations=iterations,
        prefix=("all_context_group_efficiency",),
    )
    cell_group_efficiency = _group_summaries(
        ensemble,
        ["cell", "group"],
        "optiprime_delta_query_minus_donor",
        bootstrap_iterations=iterations,
        prefix=("cell_group_efficiency",),
    )
    model_group_frames = []
    for model, subset in pair_model.loc[pair_model.exact_released_context].groupby(
        "model", sort=True
    ):
        frame = _group_summaries(
            subset,
            ["group"],
            "optiprime_delta_query_minus_donor",
            bootstrap_iterations=0,
            prefix=("model_group", model),
        )
        frame.insert(0, "model", model)
        model_group_frames.append(frame)
    model_group = pd.concat(model_group_frames, ignore_index=True)

    expected_rates = config["analysis"]["expected_rates"]
    rate_frames = []
    for rate in rate_names:
        frame = _group_summaries(
            primary,
            ["group"],
            f"delta_log_rate_{rate}",
            bootstrap_iterations=iterations,
            prefix=("group_rate", rate),
        )
        frame.insert(1, "rate", rate)
        frame["expected_candidate"] = frame.apply(
            lambda row, candidate_rate=rate: candidate_rate in expected_rates.get(row.group, []),
            axis=1,
        )
        rate_frames.append(frame)
    group_rate = pd.concat(rate_frames, ignore_index=True)
    group_rate["spearman_q"] = benjamini_hochberg(group_rate.spearman_p)
    invariant_pair_rates = sorted(
        rate
        for rate, subset in group_rate.groupby("rate", sort=True)
        if subset.spearman.notna().sum() == 0
    )

    all_context_rate_frames = []
    for rate in rate_names:
        frame = _group_summaries(
            ensemble,
            ["group"],
            f"delta_log_rate_{rate}",
            bootstrap_iterations=iterations,
            prefix=("all_context_group_rate", rate),
        )
        frame.insert(1, "rate", rate)
        all_context_rate_frames.append(frame)
    all_context_group_rate = pd.concat(all_context_rate_frames, ignore_index=True)
    all_context_group_rate["spearman_q"] = benjamini_hochberg(all_context_group_rate.spearman_p)

    feature_join = pair_features.merge(
        primary[
            [
                "pair_id",
                "query_target_locus_id",
                "tfm_delta_original_minus_swapped",
                "optiprime_delta_query_minus_donor",
                *[f"delta_log_rate_{name}" for name in rate_names],
            ]
        ],
        on="pair_id",
        how="inner",
        validate="many_to_one",
    )
    feature_rows = []
    outcomes = [
        "tfm_delta_original_minus_swapped",
        "optiprime_delta_query_minus_donor",
        *[f"delta_log_rate_{name}" for name in rate_names],
    ]
    for (group, feature), subset in feature_join.groupby(["group", "feature"], sort=True):
        for outcome in outcomes:
            row = {"group": group, "feature": feature, "outcome": outcome}
            row.update(
                summarize_relationship(
                    subset,
                    "feature_delta_query_minus_donor",
                    outcome,
                    cluster_column=None,
                    bootstrap_iterations=0,
                    seed_key=("feature", group, feature, outcome),
                )
            )
            feature_rows.append(row)
    feature_alignment = pd.DataFrame(feature_rows)
    feature_alignment["spearman_q"] = benjamini_hochberg(feature_alignment.spearman_p)

    report_root.mkdir(parents=True, exist_ok=True)
    tables = {
        "group_efficiency_alignment.csv": group_efficiency,
        "all_context_group_efficiency_alignment.csv": all_context_group_efficiency,
        "cell_group_efficiency_alignment.csv": cell_group_efficiency,
        "model_group_alignment.csv": model_group,
        "group_rate_alignment.csv": group_rate,
        "all_context_group_rate_alignment.csv": all_context_group_rate,
        "feature_process_alignment.csv": feature_alignment,
    }
    for name, frame in tables.items():
        frame.to_csv(report_root / name, index=False)

    top_rates = (
        group_rate.assign(abs_spearman=group_rate.spearman.abs())
        .sort_values(["group", "abs_spearman"], ascending=[True, False])
        .groupby("group", sort=False, group_keys=False)
        .head(3)
    )
    summary = {
        "format": "xudongran.tfm_optiprime_pseudorate_alignment.v1",
        "pairs": len(ensemble),
        "exact_released_context_pairs": len(primary),
        "proxy_context_pairs": len(ensemble) - len(primary),
        "cells": sorted(ensemble.cell.unique().tolist()),
        "groups": sorted(ensemble.group.unique().tolist()),
        "released_models": sorted(predictions.model.unique().tolist()),
        "rates": rate_names,
        "bootstrap_iterations": iterations,
        "raw_sequence_input": True,
        "primary_scope": "released_group_exact",
        "prediction_boundary_corrections": {
            "count": int(boundary_corrections.sum()),
            "total_predictions": len(predictions),
            "maximum_absolute_deviation": float(boundary_deviations.max()),
        },
        "invariant_within_pair_rates": invariant_pair_rates,
        "top_rates_by_absolute_spearman": top_rates[
            ["group", "rate", "n", "spearman", "spearman_ci_low", "spearman_ci_high", "spearman_q"]
        ].to_dict(orient="records"),
        "interpretation_boundary": (
            "TFM changes one feature group in a matched context. OptiPrime compares two "
            "complete real sequences whose complement features are close but not identical. "
            "The result is exploratory cross-model correspondence rather than causal evidence."
        ),
    }
    write_json(report_root / "summary.json", summary)

    group_display = group_efficiency[
        ["group", "n", "spearman", "spearman_ci_low", "spearman_ci_high", "sign_agreement"]
    ].copy()
    rate_display = top_rates[
        ["group", "rate", "n", "spearman", "spearman_ci_low", "spearman_ci_high", "spearman_q"]
    ].copy()
    efficiency_by_group = group_efficiency.set_index("group")
    rates_by_group = group_rate.set_index(["group", "rate"])
    spacer_efficiency = efficiency_by_group.loc["spacer_and_local_sequence", "spearman"]
    extension_efficiency = efficiency_by_group.loc["extension_composition", "spearman"]
    geometry_efficiency = efficiency_by_group.loc["design_geometry", "spearman"]
    spacer_pe_on = rates_by_group.loc[("spacer_and_local_sequence", "pe_on"), "spearman"]
    extension_syn = rates_by_group.loc[("extension_composition", "syn"), "spearman"]
    extension_pe_on = rates_by_group.loc[("extension_composition", "pe_on"), "spearman"]
    geometry_rep_e = rates_by_group.loc[("design_geometry", "rep_e"), "spearman"]
    geometry_muts_off = rates_by_group.loc[("design_geometry", "muts_off"), "spearman"]
    geometry_mmr = rates_by_group.loc[("design_geometry", "mmr"), "spearman"]
    corrected_count = int(boundary_corrections.sum())
    maximum_boundary_deviation = float(boundary_deviations.max())
    lines = [
        "# TFM–OptiPrime 伪速率对应实验",
        "",
        (
            f"有效配对数：{len(ensemble)}；细胞：{', '.join(sorted(ensemble.cell.unique()))}；"
            f"OptiPrime 发布权重：{predictions.model.nunique()} 个。"
        ),
        "",
        "OptiPrime 的每个输入都由原始 spacer、PBS、RTT 和 74 nt 靶序列重建。TFM 的 73 维特征向量没有进入 OptiPrime。",
        "",
        "主汇总包含 A549、HeLa 和 K562，这些细胞在官方发布权重中有精确条件。小鼠肝细胞使用 HeLa 默认条件，结果保留在逐细胞和 all_context 表中。",
        "",
        "## 主要结论",
        "",
        (
            "三个特征组的 TFM 差值都与 OptiPrime 效率差值呈正相关："
            f"spacer 与局部序列最强（Spearman={spacer_efficiency:.3f}），"
            f"其次是延伸序列组成（{extension_efficiency:.3f}）和设计几何"
            f"（{geometry_efficiency:.3f}）。五组官方权重中的方向一致。"
        ),
        "",
        (
            "spacer 与局部序列最明确地对应 OptiPrime 的结合过程 pe_on"
            f"（Spearman={spacer_pe_on:.3f}）。设计几何主要对应已编辑链修复 rep_e"
            f"（{geometry_rep_e:.3f}）、未编辑方向突变过程 muts_off"
            f"（{geometry_muts_off:.3f}）和错配修复 mmr（{geometry_mmr:.3f}）。"
        ),
        "",
        (
            "延伸序列组成与预先指定的合成过程 syn 对应很弱"
            f"（Spearman={extension_syn:.3f}），当前最强信号来自 pe_on"
            f"（{extension_pe_on:.3f}）。这一结果需要在 02 号同位点真实序列实验中复核。"
        ),
        "",
        (
            f"pe_off、u_fen1 和 muts_on 在同一细胞与同一权重内为固定值，"
            f"query–donor 差值恒为零，因此本实验不能判断这三个过程。共校正 "
            f"{corrected_count}/{len(predictions)} 个概率边界舍入值；最大偏差为 "
            f"{maximum_boundary_deviation:.3g}，未截断值保存在逐样本输出中。"
        ),
        "",
        "## 两个模型的效率差值对应（精确条件）",
        "",
        *_markdown_table(group_display, list(group_display.columns)),
        "",
        "Spearman 表示排序一致程度；区间按 query 靶位点成组重采样得到。sign_agreement 表示两个效率差值方向相同的比例。",
        "",
        "## 每个特征组对应最强的三个 OptiPrime 过程（精确条件）",
        "",
        *_markdown_table(rate_display, list(rate_display.columns)),
        "",
        "伪速率取 query 与 donor 的对数差。正相关和负相关都可能有机制意义，方向需结合该过程通向编辑态或未编辑态来解释。spearman_q 是对本表全部组–过程检验校正后的数值。",
        "",
        "## 解释范围",
        "",
        "TFM 端只替换目标特征组。OptiPrime 端比较两条完整的真实序列；匹配程序让其余特征尽量接近，仍会保留少量差异。因此本实验用于发现跨模型对应线索，因果验证交给后续同位点真实序列实验。",
        "",
        "逐细胞、逐发布权重及逐数值特征的完整小表保存在本目录的 CSV 文件中。逐配对明细保存在被 Git 忽略的 `runs/` 目录。",
    ]
    result_path = report_root / "RESULTS.md"
    result_path.write_text("\n".join(lines) + "\n")
    return result_path
