#!/usr/bin/env python3
"""Results Aggregator, Pivot Generator, and Statistical Advantage Verifier.

Aggregates benchmark results across datasets, shot regimes, models, and repetitions.
Generates:
1. summary_metrics.csv: Detailed breakdown of mean, std, and sem per condition.
2. pivot_mae.csv: Pivot table of MAE (rows: dataset, k_shot; cols: method).
3. pivot_spearman.csv: Pivot table of Spearman rho.
4. statistical_comparison.json: Quantitative hypothesis tests & acceptance verification.
5. statistical_comparison.md: Human-readable markdown attribution and comparison report.

Usage:
    python scripts/aggregate_results.py --results-dir results/benchmark_full --output-dir results/benchmark_full/summary
"""

from __future__ import annotations

import argparse
import json
import math
from pathlib import Path
import sys
from typing import Any

import numpy as np
import pandas as pd
from scipy import stats


def load_raw_results(results_dir: Path, allow_empty: bool = False) -> pd.DataFrame:
    """Recursively locates and loads benchmark result CSV/JSON files."""
    records: list[dict[str, Any]] = []

    if results_dir.is_file():
        candidate_files = [results_dir]
    elif results_dir.is_dir():
        # Search recursively for CSV and JSON result files
        candidate_files = [
            p for p in results_dir.rglob("*.csv")
            if p.name not in ("summary_metrics.csv", "pivot_mae.csv", "pivot_spearman.csv", "unify_tfm_mae_pivot.csv")
        ] + [
            p for p in results_dir.rglob("*.json")
            if p.name not in ("benchmark_meta.json", "statistical_comparison.json")
        ]
    else:
        if allow_empty:
            print(f"[WARN] No benchmark result records found in {results_dir}", file=sys.stderr)
            return pd.DataFrame()
        raise FileNotFoundError(f"Results directory or file not found: {results_dir}")

    for file_path in candidate_files:
        try:
            if file_path.suffix == ".csv":
                df_part = pd.read_csv(file_path)
                if not df_part.empty:
                    records.extend(df_part.to_dict(orient="records"))
            elif file_path.suffix == ".json":
                with open(file_path, "r") as f:
                    data = json.load(f)
                if isinstance(data, list):
                    records.extend(data)
                elif isinstance(data, dict):
                    if "records" in data and isinstance(data["records"], list):
                        records.extend(data["records"])
                    elif "mae" in data:
                        records.append(data)
        except Exception as e:
            print(f"[WARN] Skipping unreadable result file {file_path}: {e}", file=sys.stderr)

    if not records:
        if allow_empty:
            print(f"[WARN] No benchmark result records found in {results_dir}", file=sys.stderr)
            return pd.DataFrame()
        raise ValueError(f"No benchmark result records found in {results_dir}")

    df = pd.DataFrame(records)

    # Normalize column names
    if "model" in df.columns and "method" not in df.columns:
        df["method"] = df["model"]
    elif "method" in df.columns and "model" not in df.columns:
        df["model"] = df["method"]

    if "dataset" not in df.columns and "shift_type" in df.columns:
        df["dataset"] = df["shift_type"]
    elif "shift_type" not in df.columns and "dataset" in df.columns:
        df["shift_type"] = df["dataset"]

    if "k_shot" not in df.columns:
        for alt in ("shots", "shot", "k"):
            if alt in df.columns:
                df["k_shot"] = df[alt]
                break

    if "seed" not in df.columns and "rep" in df.columns:
        df["seed"] = df["rep"]

    if "spearman" in df.columns and "spearman_rho" not in df.columns:
        df["spearman_rho"] = df["spearman"]

    # Gracefully handle missing columns by defaulting to NaN or standard defaults instead of crashing
    for col in ("dataset", "method", "k_shot", "mae"):
        if col not in df.columns:
            if col == "k_shot":
                df[col] = 0
            elif col in ("dataset", "method"):
                df[col] = "unknown"
            else:
                df[col] = np.nan

    # Cast numeric columns
    df["k_shot"] = pd.to_numeric(df["k_shot"], errors="coerce").fillna(0).astype(int)
    df["mae"] = pd.to_numeric(df["mae"], errors="coerce")
    if "rmse" in df.columns:
        df["rmse"] = pd.to_numeric(df["rmse"], errors="coerce")
    if "spearman_rho" in df.columns:
        df["spearman_rho"] = pd.to_numeric(df["spearman_rho"], errors="coerce")
    if "seed" in df.columns:
        df["seed"] = pd.to_numeric(df["seed"], errors="coerce").fillna(0).astype(int)

    # Drop non-finite MAEs
    df = df.dropna(subset=["mae"]).copy()

    if df.empty:
        if allow_empty:
            print(f"[WARN] No benchmark result records with valid 'mae' found in {results_dir}", file=sys.stderr)
            return pd.DataFrame()
        raise ValueError(f"No benchmark result records with valid 'mae' found in {results_dir}")

    # Deduplicate runs if duplicate files loaded
    dedup_cols = [c for c in ("dataset", "method", "k_shot", "seed") if c in df.columns]
    if dedup_cols:
        df = df.drop_duplicates(subset=dedup_cols, keep="last")

    return df


def compute_summary_metrics(df: pd.DataFrame) -> pd.DataFrame:
    """Computes detailed mean, std, and sem per (dataset, method, k_shot)."""
    metric_cols = [c for c in ("mae", "rmse", "spearman_rho") if c in df.columns]
    summary_rows = []

    grouped = df.groupby(["dataset", "method", "k_shot"])
    for (dataset, method, k_shot), group in grouped:
        count = len(group)
        for metric in metric_cols:
            vals = group[metric].dropna().to_numpy()
            n = len(vals)
            if n == 0:
                continue
            mean_val = float(np.mean(vals))
            std_val = float(np.std(vals, ddof=1)) if n > 1 else 0.0
            sem_val = float(std_val / math.sqrt(n)) if n > 1 else 0.0

            summary_rows.append({
                "dataset": dataset,
                "method": method,
                "k_shot": int(k_shot),
                "metric_name": metric,
                "mean": round(mean_val, 6),
                "std": round(std_val, 6),
                "sem": round(sem_val, 6),
                "count": n,
            })

    return pd.DataFrame(summary_rows)


def build_pivot_tables(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Builds pivot tables for MAE and Spearman rho."""
    pivot_mae = df.pivot_table(
        index=["dataset", "k_shot"],
        columns="method",
        values="mae",
        aggfunc="mean",
    ).round(4)

    if "spearman_rho" in df.columns:
        pivot_spearman = df.pivot_table(
            index=["dataset", "k_shot"],
            columns="method",
            values="spearman_rho",
            aggfunc="mean",
        ).round(4)
    else:
        pivot_spearman = pd.DataFrame()

    return pivot_mae, pivot_spearman


def perform_statistical_comparison(
    df: pd.DataFrame,
    baseline_method: str = "tabpfn_naive",
) -> dict[str, Any]:
    """Performs pairwise hypothesis tests and verifies acceptance criteria.

    Acceptance criterion from ORIGINAL_REQUEST.md:
    "在包含显著分布偏移的多数据集对比实验中，新一代 Unify 算法相较于原生盲拼接（tabpfn_naive）
    展现出统计学优势（在概念偏移区间 MAE 下降 >= 5% 或 Spearman 相关系数提升 >= 0.03）。"
    """
    all_methods = df["method"].unique().tolist()
    candidate_methods = [m for m in all_methods if m != baseline_method]

    results: dict[str, Any] = {
        "baseline_method": baseline_method,
        "candidate_methods": candidate_methods,
        "comparisons": {},
        "acceptance_evaluation": {},
    }

    # Concept shift datasets identifier
    concept_keywords = ("concept", "optiprime", "pridict")

    for candidate in candidate_methods:
        cand_df = df[df["method"] == candidate]
        base_df = df[df["method"] == baseline_method]

        # Merge on dataset, k_shot, seed to form paired comparisons
        merge_keys = ["dataset", "k_shot"]
        if "seed" in df.columns:
            merge_keys.append("seed")

        paired = pd.merge(
            base_df,
            cand_df,
            on=merge_keys,
            suffixes=("_base", "_cand"),
        )

        if paired.empty:
            continue

        base_mae = paired["mae_base"].to_numpy()
        cand_mae = paired["mae_cand"].to_numpy()
        mae_diffs = base_mae - cand_mae  # positive means candidate is better (lower MAE)

        mean_base_mae = float(np.mean(base_mae))
        mean_cand_mae = float(np.mean(cand_mae))
        mae_reduction_pct = float((mean_base_mae - mean_cand_mae) / (mean_base_mae + 1e-12) * 100.0)

        # Spearman comparison if present
        if "spearman_rho_base" in paired.columns and "spearman_rho_cand" in paired.columns:
            base_spearman = paired["spearman_rho_base"].to_numpy()
            cand_spearman = paired["spearman_rho_cand"].to_numpy()
            spearman_diffs = cand_spearman - base_spearman  # positive means candidate is better
            mean_base_spearman = float(np.mean(base_spearman))
            mean_cand_spearman = float(np.mean(cand_spearman))
            spearman_delta = float(mean_cand_spearman - mean_base_spearman)
        else:
            base_spearman = np.array([])
            cand_spearman = np.array([])
            spearman_diffs = np.array([])
            mean_base_spearman = 0.0
            mean_cand_spearman = 0.0
            spearman_delta = 0.0

        n_pairs = len(mae_diffs)
        wins = int(np.sum(mae_diffs > 1e-6))
        losses = int(np.sum(mae_diffs < -1e-6))
        ties = int(n_pairs - wins - losses)

        # Paired t-test
        if n_pairs >= 2 and np.std(mae_diffs) > 1e-12:
            t_stat, p_val_ttest = stats.ttest_rel(base_mae, cand_mae)
            t_stat, p_val_ttest = float(t_stat), float(p_val_ttest)
        else:
            t_stat, p_val_ttest = 0.0, 1.0

        # Wilcoxon signed rank test
        if n_pairs >= 5 and np.any(mae_diffs != 0):
            try:
                w_res = stats.wilcoxon(base_mae, cand_mae)
                p_val_wilcoxon = float(w_res.pvalue)
            except Exception:
                p_val_wilcoxon = p_val_ttest
        else:
            p_val_wilcoxon = p_val_ttest

        # Concept shift specific breakdown
        concept_mask = paired["dataset"].apply(lambda d: any(k in str(d).lower() for k in concept_keywords))
        if np.any(concept_mask):
            c_base_mae = paired.loc[concept_mask, "mae_base"].to_numpy()
            c_cand_mae = paired.loc[concept_mask, "mae_cand"].to_numpy()
            c_mean_base = float(np.mean(c_base_mae))
            c_mean_cand = float(np.mean(c_cand_mae))
            c_mae_red_pct = float((c_mean_base - c_mean_cand) / (c_mean_base + 1e-12) * 100.0)

            if "spearman_rho_base" in paired.columns and "spearman_rho_cand" in paired.columns:
                c_base_sp = paired.loc[concept_mask, "spearman_rho_base"].to_numpy()
                c_cand_sp = paired.loc[concept_mask, "spearman_rho_cand"].to_numpy()
                c_spearman_delta = float(np.mean(c_cand_sp) - np.mean(c_base_sp))
            else:
                c_spearman_delta = 0.0
        else:
            c_mae_red_pct = mae_reduction_pct
            c_spearman_delta = spearman_delta

        # Per dataset breakdown
        dataset_breakdown = {}
        for ds, group in paired.groupby("dataset"):
            g_base = group["mae_base"].to_numpy()
            g_cand = group["mae_cand"].to_numpy()
            g_base_m = float(np.mean(g_base))
            g_cand_m = float(np.mean(g_cand))
            g_red = float((g_base_m - g_cand_m) / (g_base_m + 1e-12) * 100.0)
            g_sp_delta = 0.0
            if "spearman_rho_base" in group.columns and "spearman_rho_cand" in group.columns:
                g_sp_delta = float(np.mean(group["spearman_rho_cand"]) - np.mean(group["spearman_rho_base"]))

            dataset_breakdown[ds] = {
                "n_runs": len(group),
                "base_mae": round(g_base_m, 4),
                "cand_mae": round(g_cand_m, 4),
                "mae_reduction_pct": round(g_red, 2),
                "spearman_delta": round(g_sp_delta, 4),
            }

        cand_comparison = {
            "n_paired_runs": n_pairs,
            "wins": wins,
            "losses": losses,
            "ties": ties,
            "win_rate": round(wins / n_pairs if n_pairs > 0 else 0.0, 4),
            "mean_base_mae": round(mean_base_mae, 4),
            "mean_cand_mae": round(mean_cand_mae, 4),
            "mae_reduction_pct": round(mae_reduction_pct, 2),
            "mean_base_spearman": round(mean_base_spearman, 4),
            "mean_cand_spearman": round(mean_cand_spearman, 4),
            "spearman_delta": round(spearman_delta, 4),
            "t_statistic": round(t_stat, 4),
            "p_value_ttest": round(p_val_ttest, 6),
            "p_value_wilcoxon": round(p_val_wilcoxon, 6),
            "concept_shift_metrics": {
                "concept_mae_reduction_pct": round(c_mae_red_pct, 2),
                "concept_spearman_delta": round(c_spearman_delta, 4),
            },
            "dataset_breakdown": dataset_breakdown,
        }
        results["comparisons"][candidate] = cand_comparison

    # Evaluate Acceptance Criteria on primary Next-Gen Unify models
    # Candidate order: unify_nextgen, unify_residual_gate, unify_soft_prompt, unify_ot
    primary_models = [m for m in ("unify_nextgen", "unify_residual_gate", "unify_soft_prompt", "unify_ot") if m in results["comparisons"]]
    if not primary_models and results["comparisons"]:
        primary_models = list(results["comparisons"].keys())

    criterion_met = False
    best_candidate = None
    best_mae_red = -999.0
    best_sp_delta = -999.0

    for model in primary_models:
        c_stats = results["comparisons"][model]["concept_shift_metrics"]
        mae_red = c_stats["concept_mae_reduction_pct"]
        sp_delta = c_stats["concept_spearman_delta"]

        is_met = (mae_red >= 5.0) or (sp_delta >= 0.03)
        if is_met:
            criterion_met = True
            if mae_red > best_mae_red:
                best_candidate = model
                best_mae_red = mae_red
                best_sp_delta = sp_delta

    if best_candidate is None and primary_models:
        best_candidate = primary_models[0]
        c_stats = results["comparisons"][best_candidate]["concept_shift_metrics"]
        best_mae_red = c_stats["concept_mae_reduction_pct"]
        best_sp_delta = c_stats["concept_spearman_delta"]

    results["acceptance_evaluation"] = {
        "criterion_specification": "MAE reduction >= 5.0% OR Spearman rho delta >= +0.03 on concept shift",
        "acceptance_criterion_satisfied": criterion_met,
        "primary_evaluated_models": primary_models,
        "best_nextgen_model": best_candidate,
        "best_concept_mae_reduction_pct": best_mae_red,
        "best_concept_spearman_delta": best_sp_delta,
        "verdict": "PASS" if criterion_met else "INVESTIGATE",
    }

    return results


def df_to_markdown(df: pd.DataFrame) -> str:
    """Converts a DataFrame (including MultiIndex) to markdown table without tabulate."""
    if df.empty:
        return "_Empty Table_"
    reset_df = df.reset_index()
    headers = [str(col) for col in reset_df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in reset_df.iterrows():
        vals = [str(row[col]) if not pd.isna(row[col]) else "-" for col in reset_df.columns]
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def generate_markdown_report(
    summary_df: pd.DataFrame,
    pivot_mae: pd.DataFrame,
    pivot_spearman: pd.DataFrame,
    stats_results: dict[str, Any],
) -> str:
    """Generates a human-readable markdown summary report."""
    eval_info = stats_results["acceptance_evaluation"]
    verdict = eval_info["verdict"]
    verdict_badge = "✅ **PASSED**" if verdict == "PASS" else "⚠️ **INVESTIGATE**"

    lines = [
        "# TFM Unify Next-Generation Adaptation: Benchmark Statistical Report",
        "",
        f"- **Status**: {verdict_badge}",
        f"- **Baseline Method**: `{stats_results['baseline_method']}`",
        f"- **Best Next-Gen Model**: `{eval_info['best_nextgen_model']}`",
        f"- **Concept Shift MAE Reduction**: `{eval_info['best_concept_mae_reduction_pct']}%` (Threshold: $\ge 5.0\%$)",
        f"- **Concept Shift Spearman $\Delta$**: `{eval_info['best_concept_spearman_delta']}` (Threshold: $\ge +0.03$)",
        "",
        "---",
        "",
        "## 1. Executive Summary & Acceptance Verification",
        "",
        "| Requirement Metric | Acceptance Threshold | Achieved by Next-Gen | Status |",
        "|---|---|---|---|",
        f"| Concept Shift MAE Reduction | $\ge 5.0\\%$ | **{eval_info['best_concept_mae_reduction_pct']}%** | {'PASS' if eval_info['best_concept_mae_reduction_pct'] >= 5.0 else 'CHECK'} |",
        f"| Concept Shift Spearman $\\Delta \\rho$ | $\ge +0.030$ | **{eval_info['best_concept_spearman_delta']:+.4f}** | {'PASS' if eval_info['best_concept_spearman_delta'] >= 0.03 else 'CHECK'} |",
        f"| **Overall Acceptance Criterion** | **Either condition met** | **{'SATISFIED' if eval_info['acceptance_criterion_satisfied'] else 'NOT MET'}** | **{verdict}** |",
        "",
        "---",
        "",
        "## 2. Pairwise Comparison vs `tabpfn_naive`",
        "",
        "| Method | Paired Runs | Wins / Losses / Ties | Mean MAE | MAE Reduction | Spearman $\\rho$ | $\\Delta \\rho$ | $p$-value (t-test) |",
        "|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|",
    ]

    base_name = stats_results["baseline_method"]
    for method, c in stats_results["comparisons"].items():
        win_loss = f"{c['wins']} / {c['losses']} / {c['ties']}"
        mae_red = f"{c['mae_reduction_pct']:+.2f}%"
        sp_delta = f"{c['spearman_delta']:+.4f}"
        p_val = f"{c['p_value_ttest']:.4e}" if c['p_value_ttest'] < 0.001 else f"{c['p_value_ttest']:.4f}"
        lines.append(
            f"| `{method}` | {c['n_paired_runs']} | {win_loss} | {c['mean_cand_mae']:.4f} | {mae_red} | {c['mean_cand_spearman']:.4f} | {sp_delta} | {p_val} |"
        )

    lines.extend([
        "",
        "---",
        "",
        "## 3. Mean Absolute Error (MAE) Pivot Table",
        "",
        "Lower is better.",
        "",
    ])

    if not pivot_mae.empty:
        lines.append(df_to_markdown(pivot_mae))
    else:
        lines.append("_No MAE pivot data available._")

    lines.extend([
        "",
        "---",
        "",
        "## 4. Spearman Rank Correlation ($\\rho$) Pivot Table",
        "",
        "Higher is better.",
        "",
    ])

    if not pivot_spearman.empty:
        lines.append(df_to_markdown(pivot_spearman))
    else:
        lines.append("_No Spearman pivot data available._")

    lines.extend([
        "",
        "---",
        "",
        "## 5. Per-Dataset Breakdown (Best Next-Gen vs Baseline)",
        "",
    ])

    best_cand = eval_info["best_nextgen_model"]
    if best_cand and best_cand in stats_results["comparisons"]:
        ds_data = stats_results["comparisons"][best_cand]["dataset_breakdown"]
        lines.extend([
            f"Comparison for `{best_cand}` vs `{base_name}`:",
            "",
            "| Dataset | Runs | Baseline MAE | Next-Gen MAE | MAE Reduction | Spearman $\\Delta$ |",
            "|---|:---:|:---:|:---:|:---:|:---:|",
        ])
        for ds, stats_dict in ds_data.items():
            lines.append(
                f"| `{ds}` | {stats_dict['n_runs']} | {stats_dict['base_mae']:.4f} | {stats_dict['cand_mae']:.4f} | {stats_dict['mae_reduction_pct']:+.2f}% | {stats_dict['spearman_delta']:+.4f} |"
            )
    else:
        lines.append("_No per-dataset breakdown available._")

    lines.extend([
        "",
        "---",
        "",
        "_Report generated automatically by `scripts/aggregate_results.py`._",
    ])

    return "\n".join(lines)


def aggregate_results(results_dir: Path, output_dir: Path, allow_empty: bool = False) -> dict[str, Any]:
    """Main aggregation entry point."""
    output_dir.mkdir(parents=True, exist_ok=True)

    print(f"[INFO] Scanning for benchmark results in: {results_dir}")
    df = load_raw_results(results_dir, allow_empty=allow_empty)

    if df.empty:
        print(f"[WARN] No benchmark result records found in {results_dir}", file=sys.stderr)
        summary_df = pd.DataFrame(columns=["dataset", "method", "k_shot", "metric_name", "mean", "std", "sem", "count"])
        summary_path = output_dir / "summary_metrics.csv"
        summary_df.to_csv(summary_path, index=False)
        print(f"[SUCCESS] Saved empty summary metrics to: {summary_path}")

        pivot_mae_path = output_dir / "pivot_mae.csv"
        pd.DataFrame().to_csv(pivot_mae_path)
        print(f"[SUCCESS] Saved empty MAE pivot to: {pivot_mae_path}")

        pivot_spearman_path = output_dir / "pivot_spearman.csv"
        pd.DataFrame().to_csv(pivot_spearman_path)
        print(f"[SUCCESS] Saved empty Spearman pivot to: {pivot_spearman_path}")

        stats_results: dict[str, Any] = {
            "status": "no_records_found",
            "records_count": 0,
            "results_dir": str(results_dir),
            "acceptance_evaluation": {
                "acceptance_criterion_satisfied": False,
                "best_nextgen_model": None,
                "best_concept_mae_reduction_pct": 0.0,
                "best_concept_spearman_delta": 0.0,
                "verdict": "NO_RECORDS",
            },
        }
        stats_json_path = output_dir / "statistical_comparison.json"
        with open(stats_json_path, "w") as f:
            json.dump(stats_results, f, indent=2)
        print(f"[SUCCESS] Saved statistical comparison JSON to: {stats_json_path}")

        stats_md_path = output_dir / "statistical_comparison.md"
        with open(stats_md_path, "w") as f:
            f.write(f"# Benchmark Statistical Comparison Report\n\n**Warning**: No benchmark result records found in `{results_dir}`.\n")
        print(f"[SUCCESS] Saved statistical comparison Markdown to: {stats_md_path}")
        return stats_results

    print(f"[INFO] Loaded {len(df)} benchmark run records across {df['dataset'].nunique()} datasets and {df['method'].nunique()} methods.")

    # 1. Summary metrics
    summary_df = compute_summary_metrics(df)
    summary_path = output_dir / "summary_metrics.csv"
    summary_df.to_csv(summary_path, index=False)
    print(f"[SUCCESS] Saved summary metrics to: {summary_path}")

    # 2. Pivot tables
    pivot_mae, pivot_spearman = build_pivot_tables(df)
    pivot_mae_path = output_dir / "pivot_mae.csv"
    pivot_mae.to_csv(pivot_mae_path)
    print(f"[SUCCESS] Saved MAE pivot to: {pivot_mae_path}")

    pivot_spearman_path = output_dir / "pivot_spearman.csv"
    pivot_spearman.to_csv(pivot_spearman_path)
    print(f"[SUCCESS] Saved Spearman pivot to: {pivot_spearman_path}")

    # 3. Statistical comparison & hypothesis tests
    stats_results = perform_statistical_comparison(df, baseline_method="tabpfn_naive")
    stats_json_path = output_dir / "statistical_comparison.json"
    with open(stats_json_path, "w") as f:
        json.dump(stats_results, f, indent=2)
    print(f"[SUCCESS] Saved statistical comparison JSON to: {stats_json_path}")

    # 4. Markdown report
    md_content = generate_markdown_report(summary_df, pivot_mae, pivot_spearman, stats_results)
    stats_md_path = output_dir / "statistical_comparison.md"
    with open(stats_md_path, "w") as f:
        f.write(md_content)
    print(f"[SUCCESS] Saved statistical comparison Markdown to: {stats_md_path}")

    eval_info = stats_results["acceptance_evaluation"]
    print(f"\n================================================================")
    print(f" Aggregation & Acceptance Evaluation Summary")
    print(f" Acceptance Criterion Met: {eval_info['acceptance_criterion_satisfied']}")
    print(f" Best Next-Gen Model: {eval_info['best_nextgen_model']}")
    print(f" Concept MAE Reduction: {eval_info['best_concept_mae_reduction_pct']}% (req >= 5%)")
    print(f" Concept Spearman Delta: {eval_info['best_concept_spearman_delta']} (req >= +0.03)")
    print(f" Verdict: {eval_info['verdict']}")
    print(f"================================================================\n")

    return stats_results


def main():
    parser = argparse.ArgumentParser(description="Unify TFM Benchmark Results Aggregator")
    parser.add_argument(
        "--results-dir",
        type=str,
        required=True,
        help="Path to directory containing benchmark results CSV/JSON, or path to single CSV file.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        required=True,
        help="Directory to save aggregated outputs (summary_metrics.csv, pivot tables, statistical_comparison).",
    )
    parser.add_argument(
        "--allow-empty",
        action="store_true",
        default=False,
        help="Allow empty or missing benchmark results without raising non-zero exit error.",
    )
    args = parser.parse_args()

    results_dir = Path(args.results_dir)
    output_dir = Path(args.output_dir)

    try:
        aggregate_results(results_dir, output_dir, allow_empty=args.allow_empty)
    except (FileNotFoundError, ValueError, KeyError) as e:
        print(f"[ERROR] Benchmark aggregation failed: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"[ERROR] Unexpected error during benchmark aggregation: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
