"""
Evaluation metrics for cheap-to-expensive prime editing active optimization (Q_accel).

Main Metrics:
1. Budget-to-First-Hit: Number of expensive cell trials needed to reach efficiency >= threshold.
2. Success Rate @ Budget B: Proportion of runs that reach >= threshold within budget B.
3. Cumulative Best Trajectory: Mean and std of best observed efficiency vs trial number.
4. Regret / Gap Closed: Distance to the true global optimum in the candidate pool.
"""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import numpy as np

from replay import OptimizationHistory


def compute_budget_to_first_hit(history: OptimizationHistory) -> Optional[int]:
    """Returns trial number (1-indexed) of first hit, or None if no hit."""
    return history.budget_to_first_hit


def compute_success_rate_at_budget(
    histories: List[OptimizationHistory],
    budget: int,
) -> float:
    """Computes the fraction of runs that achieved at least one hit within budget trials."""
    if not histories:
        return 0.0
    hits = 0
    for h in histories:
        first_hit = h.budget_to_first_hit
        if first_hit is not None and first_hit <= budget:
            hits += 1
    return float(hits / len(histories))


def compute_cumulative_best_trajectory(
    histories: List[OptimizationHistory],
) -> Tuple[np.ndarray, np.ndarray]:
    """
    Computes mean and standard error of cumulative best efficiency curve across runs.
    
    Returns:
        mean_curve: (total_budget,)
        std_curve: (total_budget,)
    """
    if not histories:
        return np.array([]), np.array([])

    max_len = max(len(h.cumulative_best_y) for h in histories)
    arr = np.zeros((len(histories), max_len))
    
    for i, h in enumerate(histories):
        vals = h.cumulative_best_y
        arr[i, :len(vals)] = vals
        if len(vals) < max_len:
            arr[i, len(vals):] = vals[-1] if vals else 0.0

    mean_curve = np.mean(arr, axis=0)
    std_curve = np.std(arr, axis=0)
    return mean_curve, std_curve


def compute_regret(history: OptimizationHistory, pool_max_y: float) -> float:
    """Computes final simple regret: max possible efficiency minus best achieved."""
    return float(pool_max_y - history.final_best_y)


def summarize_strategy_runs(
    histories: List[OptimizationHistory],
    pool_max_y: float,
    total_budget: int = 16,
) -> Dict[str, float]:
    """Computes aggregate summary metrics for a strategy across multiple seeds."""
    if not histories:
        return {}

    bth_list = []
    final_bests = []
    regrets = []

    for h in histories:
        bth = h.budget_to_first_hit
        # If never hit, penalize with (total_budget + 2)
        bth_penalized = bth if bth is not None else (total_budget + 2)
        bth_list.append(bth_penalized)
        final_bests.append(h.final_best_y)
        regrets.append(compute_regret(h, pool_max_y))

    return {
        "strategy": histories[0].strategy_name,
        "n_seeds": len(histories),
        "success_rate": compute_success_rate_at_budget(histories, total_budget),
        "mean_budget_to_hit": float(np.mean(bth_list)),
        "std_budget_to_hit": float(np.std(bth_list)),
        "mean_final_best": float(np.mean(final_bests)),
        "std_final_best": float(np.std(final_bests)),
        "mean_regret": float(np.mean(regrets)),
        "std_regret": float(np.std(regrets)),
    }
