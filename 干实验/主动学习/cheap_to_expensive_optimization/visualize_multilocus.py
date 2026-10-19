"""
Publication-ready visualization module for multi-locus prime editing optimization (Q_accel).

Generates:
1. Fig3_cheap_prior_trap.png: Multi-locus discordance, correlation distribution, and cheap trap analysis.
2. Fig4_multilocus_benchmark_curves.png: Success rate, cumulative trajectories, hit distribution, and regret.
3. Fig5_invivo_and_cftr_summary.png: In vivo mouse liver and primary cell clinical rescue benchmarks.
"""

from __future__ import annotations

import os
from typing import Dict, List, Optional

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# Set clean aesthetic styles
plt.style.use("seaborn-v0_8-whitegrid" if "seaborn-v0_8-whitegrid" in plt.style.available else "default")
plt.rcParams.update({
    "font.family": "sans-serif",
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.titleweight": "bold",
    "axes.labelsize": 12,
    "axes.labelweight": "bold",
    "xtick.labelsize": 10,
    "ytick.labelsize": 10,
    "legend.fontsize": 10,
    "figure.titlesize": 15,
    "figure.titleweight": "bold",
    "figure.dpi": 300,
})

STRATEGY_COLORS = {
    "unipe_in_context_bo": "#1f77b4",  # Primary Blue
    "unipe_no_cheap_bo": "#ff7f0e",    # Orange
    "naive_cheap_topk": "#2ca02c",     # Green
    "rule_heuristic": "#9467bd",       # Purple
    "random": "#7f7f7f",               # Gray
}

STRATEGY_LABELS = {
    "unipe_in_context_bo": "UniPE (In-Context BO + Cheap Prior)",
    "unipe_no_cheap_bo": "UniPE (No Cheap Prior, Cold-Start BO)",
    "naive_cheap_topk": "Naive Cheap Top-K (Standard Wet-Lab)",
    "rule_heuristic": "Rule-Based Heuristic",
    "random": "Random Exploration",
}


def plot_cheap_prior_trap(
    df_paired: pd.DataFrame,
    within_locus_spearmans: List[float],
    mismatch_rate: float,
    output_path: str,
    cheap_col: str = "HEK293T_PE2_editing",
    expensive_col: str = "HeLa_PE2_editing",
):
    """
    Fig 3: The 'Cheap Prior Trap' across hundreds of real genomic loci.
    Shows discordance between cheap cell screening and expensive cell realities.
    """
    fig, axes = plt.subplots(1, 3, figsize=(16, 4.8))

    # Panel A: Cheap vs. Expensive efficiency scatter
    ax0 = axes[0]
    sub = df_paired.dropna(subset=[cheap_col, expensive_col]).sample(n=min(len(df_paired), 3000), random_state=42)
    x = sub[cheap_col].to_numpy() * 100.0 if sub[cheap_col].max() <= 1.0 else sub[cheap_col].to_numpy()
    y = sub[expensive_col].to_numpy() * 100.0 if sub[expensive_col].max() <= 1.0 else sub[expensive_col].to_numpy()

    ax0.scatter(x, y, alpha=0.25, s=16, color="#2b5c8f", edgecolors="none")
    max_val = max(np.percentile(x, 99), np.percentile(y, 99)) * 1.05
    ax0.plot([0, max_val], [0, max_val], "r--", alpha=0.7, label="Ideal 1:1 Agreement")
    ax0.set_xlim(0, max_val)
    ax0.set_ylim(0, max_val)
    ax0.set_xlabel("Cheap Cell (HEK293T) Efficiency (%)")
    ax0.set_ylabel("Expensive Cell (HeLa / In Vivo) Efficiency (%)")
    ax0.set_title("A. Efficiency Discordance Landscape")
    ax0.legend(loc="upper left")

    # Panel B: Within-locus Spearman correlation distribution
    ax1 = axes[1]
    sp = [s for s in within_locus_spearmans if not np.isnan(s)]
    median_sp = np.median(sp)
    mean_sp = np.mean(sp)

    n, bins, patches = ax1.hist(sp, bins=25, color="#3b82f6", alpha=0.75, edgecolor="white", density=True)
    ax1.axvline(median_sp, color="red", linestyle="--", linewidth=2, label=f"Median Spearman = {median_sp:.2f}")
    ax1.axvline(mean_sp, color="darkorange", linestyle=":", linewidth=2, label=f"Mean Spearman = {mean_sp:.2f}")
    ax1.set_xlabel("Within-Locus Spearman Correlation (Cheap vs. Expensive)")
    ax1.set_ylabel("Density")
    ax1.set_title(f"B. Within-Locus Correlation (N={len(sp)} Loci)")
    ax1.legend(loc="upper left")

    # Panel C: Discordance Pie & Regret Loss
    ax2 = axes[2]
    categories = ["Top-1 Mismatch\n(Cheap Lead Fails)", "Top-1 Concordant\n(Cheap Lead Matches)"]
    sizes = [mismatch_rate * 100.0, (1.0 - mismatch_rate) * 100.0]
    colors = ["#ef4444", "#10b981"]
    explode = (0.08, 0)

    wedges, texts, autotexts = ax2.pie(
        sizes,
        explode=explode,
        labels=categories,
        autopct="%1.1f%%",
        startangle=140,
        colors=colors,
        textprops={"fontsize": 11, "weight": "bold"},
    )
    for at in autotexts:
        at.set_color("white")
        at.set_fontsize(13)
    ax2.set_title("C. The Cheap Prior Trap (Lead Selection Failure)")

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()


def plot_multilocus_benchmark(
    df_trajectories: pd.DataFrame,
    df_summary: pd.DataFrame,
    df_per_locus: pd.DataFrame,
    output_path: str,
):
    """
    Fig 4: Multi-Locus Benchmark Curves across hundreds of target loci.
    Panels:
    A: Cumulative Best Efficiency vs. Budget
    B: Success Rate @ Budget B (B=2, 4, 8, 12, 16)
    C: Budget to First Hit Distribution (Boxplot)
    D: Cumulative Regret Reduction
    """
    fig, axes = plt.subplots(2, 2, figsize=(14, 11))

    # Panel A: Cumulative Best Efficiency Trajectories
    ax0 = axes[0, 0]
    trials = sorted(df_trajectories["trial_step"].unique())

    for strat, grp in df_trajectories.groupby("strategy"):
        mean_vals = grp.sort_values("trial_step")["mean_best"].values
        std_vals = grp.sort_values("trial_step")["sem_best"].values
        c = STRATEGY_COLORS.get(strat, "#333333")
        label = STRATEGY_LABELS.get(strat, strat)
        ax0.plot(trials, mean_vals, "o-", color=c, label=label, linewidth=2.2, markersize=4)
        ax0.fill_between(trials, mean_vals - std_vals, mean_vals + std_vals, color=c, alpha=0.15)

    ax0.set_xlabel("Expensive Cell Experimental Budget (Trials)")
    ax0.set_ylabel("Macro-Averaged Best Efficiency (%)")
    ax0.set_title("A. Active Optimization Trajectory (Macro-Avg across Loci)")
    ax0.legend(loc="lower right", framealpha=0.9)

    # Panel B: Success Rate @ Budget B
    ax1 = axes[0, 1]
    budgets = [4, 8, 16]
    strat_order = ["unipe_in_context_bo", "unipe_no_cheap_bo", "naive_cheap_topk", "rule_heuristic", "random"]
    bar_width = 0.15
    indices = np.arange(len(budgets))

    for i, strat in enumerate(strat_order):
        row = df_summary[df_summary["strategy"] == strat]
        if row.empty:
            continue
        sr_vals = [
            row["sr_at_b4"].values[0],
            row["sr_at_b8"].values[0],
            row["sr_at_b16"].values[0],
        ]
        offset = (i - 2) * bar_width
        ax1.bar(
            indices + offset,
            sr_vals,
            bar_width,
            label=STRATEGY_LABELS.get(strat, strat),
            color=STRATEGY_COLORS.get(strat, "#333333"),
            edgecolor="white",
        )

    ax1.set_xticks(indices)
    ax1.set_xticklabels([f"Budget B={b}" for b in budgets])
    ax1.set_ylabel("Success Rate (% Loci Reaching Hit)")
    ax1.set_ylim(0, 105)
    ax1.set_title("B. Multi-Locus Success Rate @ Budget B")
    ax1.legend(loc="upper left", framealpha=0.9)

    # Panel C: Budget to First Hit (Boxplot)
    ax2 = axes[1, 0]
    box_data = []
    box_labels = []
    box_colors = []

    for strat in strat_order:
        sub = df_per_locus[df_per_locus["strategy"] == strat]
        hits = sub["budget_to_hit"].dropna().tolist()
        if len(hits) > 0:
            box_data.append(hits)
            short_name = strat.replace("_in_context_bo", " (UniPE)").replace("_no_cheap_bo", " (Cold-Start)").replace("naive_cheap_topk", "Naive Top-K")
            box_labels.append(short_name)
            box_colors.append(STRATEGY_COLORS.get(strat, "#333333"))

    bplot = ax2.boxplot(box_data, tick_labels=box_labels, patch_artist=True, showmeans=True)
    for patch, c in zip(bplot["boxes"], box_colors):
        patch.set_facecolor(c)
        patch.set_alpha(0.7)
    for median in bplot["medians"]:
        median.set_color("black")
        median.set_linewidth(2)

    ax2.set_ylabel("Trials to First Hit (Lower is Better)")
    ax2.set_title("C. Budget-to-First-Hit Distribution across Loci")
    plt.setp(ax2.get_xticklabels(), rotation=20, ha="right")

    # Panel D: Cumulative Regret Curves
    ax3 = axes[1, 1]
    for strat, grp in df_trajectories.groupby("strategy"):
        mean_regret = grp.sort_values("trial_step")["mean_regret"].values
        c = STRATEGY_COLORS.get(strat, "#333333")
        label = STRATEGY_LABELS.get(strat, strat)
        ax3.plot(trials, mean_regret, "s--", color=c, label=label, linewidth=2.0, markersize=4)

    ax3.set_xlabel("Expensive Cell Experimental Budget (Trials)")
    ax3.set_ylabel("Mean Efficiency Regret vs. Pool Optimum (%)")
    ax3.set_title("D. Regret Minimization Curves (Lower is Better)")
    ax3.legend(loc="upper right", framealpha=0.9)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()


def plot_invivo_and_cftr_summary(
    pridict2_trajectories: pd.DataFrame,
    cftr_summary: pd.DataFrame,
    output_path: str,
):
    """
    Fig 5: In Vivo Mouse Liver Delivery & Primary Human Airway CFTR Clinical Rescue.
    """
    fig, axes = plt.subplots(1, 2, figsize=(14, 5.2))

    # Panel A: PRIDICT2 In Vivo Mouse Liver AdV Multi-Pool Trajectory
    ax0 = axes[0]
    trials = sorted(pridict2_trajectories["trial_step"].unique())
    for strat, grp in pridict2_trajectories.groupby("strategy"):
        mean_vals = grp.sort_values("trial_step")["mean_best"].values
        c = STRATEGY_COLORS.get(strat, "#333333")
        label = STRATEGY_LABELS.get(strat, strat)
        ax0.plot(trials, mean_vals, "o-", color=c, label=label, linewidth=2.2, markersize=4)

    ax0.set_xlabel("In Vivo Mouse Liver Test Budget (Trials)")
    ax0.set_ylabel("Macro-Averaged In Vivo Efficiency (%)")
    ax0.set_title("A. PRIDICT2 In Vivo Mouse Liver Benchmark (100 Pools)")
    ax0.legend(loc="lower right", framealpha=0.9)

    # Panel B: Sousa et al. CFTR F508del Primary Human Airway Cells
    ax1 = axes[1]
    strat_order = ["unipe_in_context_bo", "unipe_no_cheap_bo", "naive_cheap_topk", "rule_heuristic", "random"]
    x_pos = np.arange(len(strat_order))
    hit_trials = []
    final_effs = []

    for strat in strat_order:
        row = cftr_summary[cftr_summary["strategy"] == strat]
        if not row.empty:
            hit_trials.append(row["mean_budget_to_hit"].values[0])
            final_effs.append(row["mean_final_best"].values[0])
        else:
            hit_trials.append(16)
            final_effs.append(0)

    # Dual axis: Trials to Hit and Final Efficiency
    ax1_twin = ax1.twinx()
    bars = ax1.bar(x_pos - 0.18, hit_trials, width=0.35, color="#3b82f6", alpha=0.8, label="Trials to Hit (Left)")
    lines = ax1_twin.bar(x_pos + 0.18, final_effs, width=0.35, color="#10b981", alpha=0.8, label="Final Best Eff (%) (Right)")

    short_labels = [s.replace("_in_context_bo", " UniPE").replace("_no_cheap_bo", " Cold-Start").replace("naive_cheap_topk", "Naive Top-K") for s in strat_order]
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels(short_labels, rotation=20, ha="right")
    ax1.set_ylabel("Trials to Hit Global Optimum (Lower is Better)")
    ax1_twin.set_ylabel("Final Achieved Editing Efficiency (%)")
    ax1.set_title("B. Sousa CFTR F508del Primary Patient Cell Rescue")

    # Combine legends
    ax1.legend(loc="upper left")
    ax1_twin.legend(loc="upper right")

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    plt.savefig(output_path, dpi=300, bbox_inches="tight")
    plt.close()
