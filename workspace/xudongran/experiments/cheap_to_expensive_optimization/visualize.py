"""
Visualization module for cheap-to-expensive prime editing optimization (Q_accel).

Generates publication-quality figures:
1. Fig_cumulative_best_trajectory.png: Cumulative best editing efficiency vs. trial budget.
2. Fig_budget_to_first_hit.png: Number of expensive cell trials needed to reach success threshold.
3. Fig_domain_shift_landscape.png: Cheap vs. expensive landscape with selection overlay.
"""

from __future__ import annotations

import os
from typing import Dict, List

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from data import CandidatePool
from metrics import compute_cumulative_best_trajectory
from replay import OptimizationHistory


# Publication aesthetic styling
STRATEGY_COLORS = {
    "unipe_in_context_bo": "#1f77b4",  # Primary Blue
    "unipe_no_cheap_bo": "#ff7f0e",    # Orange (ablation)
    "naive_cheap_topk": "#2ca02c",     # Green
    "rule_heuristic": "#9467bd",       # Purple
    "random": "#7f7f7f",               # Gray
}

STRATEGY_LABELS = {
    "unipe_in_context_bo": "UniPE (Cheap Prior + In-Context BO)",
    "unipe_no_cheap_bo": "Ablation: BO w/o Cheap Prior",
    "naive_cheap_topk": "Naive Cheap Top-K (Wet-lab Heuristic)",
    "rule_heuristic": "Rule-based Biological Heuristic",
    "random": "Random Exploration",
}


def plot_cumulative_trajectories(
    all_histories: Dict[str, List[OptimizationHistory]],
    hit_threshold: float,
    total_budget: int = 16,
    rounds: int = 4,
    output_path: str = "Fig_cumulative_best_trajectory.png",
):
    """Plots mean and std cumulative best curve across rounds for all strategies."""
    fig, ax = plt.subplots(figsize=(8.5, 5.5), dpi=300)

    trials = np.arange(1, total_budget + 1)
    batch_size = total_budget // rounds

    for strat_name, histories in all_histories.items():
        color = STRATEGY_COLORS.get(strat_name, "#333333")
        label = STRATEGY_LABELS.get(strat_name, strat_name)
        mean_curve, std_curve = compute_cumulative_best_trajectory(histories)

        mean_y = mean_curve[:total_budget]
        sem_y = (std_curve / np.sqrt(len(histories)))[:total_budget]

        lw = 2.4 if "in_context" in strat_name else 1.8
        ax.plot(trials, mean_y, label=label, color=color, linewidth=lw, marker="o", markersize=4)
        ax.fill_between(trials, mean_y - sem_y, mean_y + sem_y, color=color, alpha=0.15)

    # Plot hit threshold
    ax.axhline(
        hit_threshold,
        color="#d62728",
        linestyle="--",
        linewidth=1.5,
        label=f"Success Threshold ({hit_threshold:.1f}%)",
    )

    # Vertical lines for round boundaries
    for r in range(1, rounds):
        r_boundary = r * batch_size + 0.5
        ax.axvline(r_boundary, color="gray", linestyle=":", alpha=0.5)
        ax.text(
            r_boundary - batch_size / 2.0,
            ax.get_ylim()[0] if ax.get_ylim()[0] > 0 else 0.5,
            f"Round {r}",
            ha="center",
            va="bottom",
            fontsize=9,
            color="gray",
        )
    ax.text(
        total_budget - batch_size / 2.0,
        ax.get_ylim()[0] if ax.get_ylim()[0] > 0 else 0.5,
        f"Round {rounds}",
        ha="center",
        va="bottom",
        fontsize=9,
        color="gray",
    )

    ax.set_xlabel("Expensive Cell Experimental Trials ($B$)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Cumulative Best Editing Efficiency (%)", fontsize=12, fontweight="bold")
    ax.set_title("Cost-Asymmetric Prime Editing Optimization ($Q_{accel}$)", fontsize=13, fontweight="bold", pad=12)
    ax.set_xticks(trials)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", frameon=True, fontsize=9.5)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    plt.savefig(output_path)
    plt.close()


def plot_budget_to_first_hit(
    all_histories: Dict[str, List[OptimizationHistory]],
    total_budget: int = 16,
    output_path: str = "Fig_budget_to_first_hit.png",
):
    """Bar chart comparing the mean number of expensive trials to achieve first hit."""
    fig, ax = plt.subplots(figsize=(7.5, 5), dpi=300)

    strategies = list(all_histories.keys())
    labels = [STRATEGY_LABELS.get(s, s) for s in strategies]
    colors = [STRATEGY_COLORS.get(s, "#333333") for s in strategies]

    means = []
    sems = []

    for strat in strategies:
        histories = all_histories[strat]
        bth = [h.budget_to_first_hit if h.budget_to_first_hit is not None else (total_budget + 2) for h in histories]
        means.append(np.mean(bth))
        sems.append(np.std(bth) / np.sqrt(len(bth)))

    y_pos = np.arange(len(strategies))
    bars = ax.barh(y_pos, means, xerr=sems, color=colors, alpha=0.85, capsize=4, edgecolor="black", height=0.6)

    ax.axvline(total_budget, color="red", linestyle="--", alpha=0.7, label=f"Max Budget ({total_budget})")
    ax.set_yticks(y_pos)
    ax.set_yticklabels(labels, fontsize=10)
    ax.invert_yaxis()  # top-down
    ax.set_xlabel("Trials to First Success (Lower is Better)", fontsize=11, fontweight="bold")
    ax.set_title("Budget-to-First-Hit in Expensive Target Cells", fontsize=12, fontweight="bold", pad=10)
    ax.grid(True, axis="x", linestyle="--", alpha=0.4)
    ax.legend(loc="lower right", fontsize=9.5)

    # Value annotations on bars
    for bar, m in zip(bars, means):
        txt = f"{m:.1f}" if m <= total_budget else f">{total_budget}"
        ax.text(bar.get_width() + 0.3, bar.get_y() + bar.get_height() / 2.0, txt, va="center", fontsize=9)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    plt.savefig(output_path)
    plt.close()


def plot_domain_shift_landscape(
    pool: CandidatePool,
    unipe_selected: List[int],
    naive_selected: List[int],
    output_path: str = "Fig_domain_shift_landscape.png",
):
    """
    Scatter plot showing Cheap Cell vs. Expensive Cell efficiency landscape.
    Overlays candidates chosen by UniPE vs Naive Cheap Top-K.
    """
    fig, ax = plt.subplots(figsize=(7.5, 6), dpi=300)

    x_cheap = pool.y_cheap
    y_exp = pool.y_expensive

    # Background candidates
    ax.scatter(
        x_cheap, y_exp,
        color="lightgray", edgecolors="gray", s=45, alpha=0.6,
        label="Unselected Pool", zorder=1
    )

    # Naive selected
    ax.scatter(
        x_cheap[naive_selected], y_exp[naive_selected],
        color=STRATEGY_COLORS["naive_cheap_topk"],
        s=80, marker="^", label="Naive Cheap Top-K Selections", zorder=3
    )

    # UniPE selected
    ax.scatter(
        x_cheap[unipe_selected], y_exp[unipe_selected],
        color=STRATEGY_COLORS["unipe_in_context_bo"],
        s=90, marker="*", label="UniPE In-Context BO Selections", zorder=4
    )

    # Hit threshold line
    ax.axhline(
        pool.hit_threshold, color="#d62728", linestyle="--", linewidth=1.5,
        label=f"Success Threshold ({pool.hit_threshold:.1f}%)"
    )

    ax.set_xlabel(f"Cheap Cell Efficiency ({pool.cheap_cell_type}) [%]", fontsize=11, fontweight="bold")
    ax.set_ylabel(f"Expensive Cell Efficiency ({pool.expensive_cell_type}) [%]", fontsize=11, fontweight="bold")
    ax.set_title("Cross-Cell Efficiency Landscape & Active Selection", fontsize=12, fontweight="bold", pad=10)
    ax.grid(True, linestyle="--", alpha=0.4)
    ax.legend(loc="upper left", frameon=True, fontsize=9)

    plt.tight_layout()
    os.makedirs(os.path.dirname(output_path) or ".", exist_ok=True)
    plt.savefig(output_path)
    plt.close()
