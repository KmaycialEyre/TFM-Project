"""Visualization script for calibration scatter plots and shot efficiency curves.

Produces publication-ready PNG figures showing:
  1. Fig_scatter_calibration_comparison.png:
     Side-by-side scatter plots comparing Zero-shot (k=0), Fine-Tuning (k=8),
     and In-Context Policy Calibration (k=8).
  2. Fig_shot_saturation_curve.png:
     Performance curves showing Spearman correlation and MAE scaling from k=0 to 32.
"""

from __future__ import annotations

import argparse
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("visualize")


def plot_scatter_comparison(df_preds: pd.DataFrame, output_path: Path) -> None:
    """Plot side-by-side scatter plots for k=0 vs k=8 (Fine-tuning vs In-Context)."""
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.8), dpi=300)

    # Subplot A: k=0 (Zero-shot)
    df_k0 = df_preds[df_preds["k"] == 0]
    if not df_k0.empty:
        yt = df_k0["y_true"].to_numpy()
        yp = df_k0["pred_in_context"].to_numpy()
        axes[0].scatter(yp, yt, alpha=0.4, color="#4A90E2", edgecolors="none", s=25)
        lims = [min(yt.min(), yp.min()) - 0.05, max(yt.max(), yp.max()) + 0.05]
        axes[0].plot(lims, lims, "k--", alpha=0.7, label="y = x")
        axes[0].set_xlim(lims)
        axes[0].set_ylim(lims)
        axes[0].set_title(
            "(a) Zero-Shot Transfer (k=0)\nSource-Only Context", fontsize=11, fontweight="bold"
        )
        axes[0].set_xlabel("Predicted Efficiency", fontsize=10)
        axes[0].set_ylabel("Measured Efficiency", fontsize=10)
        axes[0].grid(True, linestyle=":", alpha=0.6)
        axes[0].legend(frameon=True, loc="upper left")

    if df_k0.empty:
        axes[0].axis("off")
        axes[0].text(0.5, 0.5, "Zero-shot reference: previous completed run",
                     ha="center", va="center", wrap=True)

    # Subplot B: MLP fine-tuning at an available shot count
    target_k = 8 if 8 in df_preds["k"].values else int(df_preds["k"].max())
    df_k_tune = df_preds[df_preds["k"] == target_k]
    if not df_k_tune.empty:
        yt = df_k_tune["y_true"].to_numpy()
        yp = df_k_tune["pred_mlp"].to_numpy()
        axes[1].scatter(yp, yt, alpha=0.4, color="#E94A4A", edgecolors="none", s=25)
        lims = [min(yt.min(), yp.min()) - 0.05, max(yt.max(), yp.max()) + 0.05]
        axes[1].plot(lims, lims, "k--", alpha=0.7, label="y = x")
        axes[1].set_xlim(lims)
        axes[1].set_ylim(lims)
        axes[1].set_title(
            f"(b) Parametric Fine-Tuning (k={target_k})\nSource-Trained MLP + Target Shots",
            fontsize=11,
            fontweight="bold",
        )
        axes[1].set_xlabel("Predicted Efficiency", fontsize=10)
        axes[1].set_ylabel("Measured Efficiency", fontsize=10)
        axes[1].grid(True, linestyle=":", alpha=0.6)
        axes[1].legend(frameon=True, loc="upper left")

    # Subplot C: k=8 In-Context Calibration
    if not df_k_tune.empty:
        yt = df_k_tune["y_true"].to_numpy()
        yp = df_k_tune["pred_in_context"].to_numpy()
        axes[2].scatter(yp, yt, alpha=0.4, color="#2ECC71", edgecolors="none", s=25)
        lims = [min(yt.min(), yp.min()) - 0.05, max(yt.max(), yp.max()) + 0.05]
        axes[2].plot(lims, lims, "k--", alpha=0.7, label="y = x")
        axes[2].set_xlim(lims)
        axes[2].set_ylim(lims)
        axes[2].set_title(
            f"(c) UniPE In-Context Calibration (k={target_k})\nSource Context + Target Shots",
            fontsize=11,
            fontweight="bold",
        )
        axes[2].set_xlabel("Predicted Efficiency", fontsize=10)
        axes[2].set_ylabel("Measured Efficiency", fontsize=10)
        axes[2].grid(True, linestyle=":", alpha=0.6)
        axes[2].legend(frameon=True, loc="upper left")

    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    logger.info("Saved scatter comparison figure to %s", output_path)


def plot_shot_saturation_curve(df_metrics: pd.DataFrame, output_path: Path) -> None:
    """Plot Spearman correlation and MAE scaling from k=0 to 32."""
    fig, ax1 = plt.subplots(figsize=(8, 5), dpi=300)

    # Filter for in_context_policy (and zero_shot_source for k=0)
    df_plot = df_metrics[
        df_metrics["method"].isin(["zero_shot_source", "in_context_policy"])
    ].copy()
    grouped = df_plot.groupby("k").agg({"spearman": ["mean", "std"], "mae": ["mean", "std"]})

    shots = grouped.index.to_numpy()
    sp_mean = grouped[("spearman", "mean")].to_numpy()
    sp_std = grouped[("spearman", "std")].fillna(0).to_numpy()
    mae_mean = grouped[("mae", "mean")].to_numpy()
    mae_std = grouped[("mae", "std")].fillna(0).to_numpy()

    color_sp = "#2B5B84"
    color_mae = "#D9534F"

    ax1.set_xlabel("Number of Target Calibration Shots (k)", fontsize=11, fontweight="bold")
    ax1.set_ylabel("Spearman Rank Correlation (ρ)", color=color_sp, fontsize=11, fontweight="bold")
    line1 = ax1.plot(shots, sp_mean, "o-", color=color_sp, linewidth=2.2, label="Spearman ρ (Ours)")
    ax1.fill_between(shots, sp_mean - sp_std, sp_mean + sp_std, color=color_sp, alpha=0.15)
    ax1.tick_params(axis="y", labelcolor=color_sp)
    ax1.grid(True, linestyle=":", alpha=0.6)

    ax2 = ax1.twinx()
    ax2.set_ylabel("Mean Absolute Error (MAE)", color=color_mae, fontsize=11, fontweight="bold")
    line2 = ax2.plot(
        shots, mae_mean, "s--", color=color_mae, linewidth=2.0, label="MAE (Calibration Error)"
    )
    ax2.fill_between(shots, mae_mean - mae_std, mae_mean + mae_std, color=color_mae, alpha=0.15)
    ax2.tick_params(axis="y", labelcolor=color_mae)

    # Combined legend
    lines = line1 + line2
    labels = [l.get_label() for l in lines]
    ax1.legend(lines, labels, loc="center right", frameon=True)

    plt.title(
        "Cross-Literature Calibration: Performance Across Shot Counts",
        fontsize=12,
        fontweight="bold",
        pad=12,
    )
    plt.tight_layout()
    fig.savefig(output_path, dpi=300)
    plt.close(fig)
    logger.info("Saved saturation curve figure to %s", output_path)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--results-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument(
        "--output-dir", type=Path, default=Path(__file__).parent / "reports/figures"
    )
    args = parser.parse_args()

    args.output_dir.mkdir(parents=True, exist_ok=True)

    metrics_csv = args.results_dir / "calibration_metrics.csv"
    preds_parquet = args.results_dir / "predictions_sample.parquet"

    if metrics_csv.exists():
        df_metrics = pd.read_csv(metrics_csv)
        plot_shot_saturation_curve(df_metrics, args.output_dir / "Fig_shot_saturation_curve.png")

    if preds_parquet.exists():
        df_preds = pd.read_parquet(preds_parquet)
        plot_scatter_comparison(
            df_preds, args.output_dir / "Fig_scatter_calibration_comparison.png"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
