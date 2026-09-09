"""
Unit tests for cheap-to-expensive optimization experiment package (Q_accel).
"""

import sys
from pathlib import Path
import numpy as np
try:
    import pytest
except ImportError:
    pytest = None

EXPERIMENT_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT_DIR))

from data import generate_synthetic_pool, load_sousa_cftr_paired
from models import ExtraTreesSurrogate
from replay import OptimizationReplay
from strategies import (
    NaiveCheapTopKStrategy,
    RandomStrategy,
    RuleHeuristicStrategy,
    UniPEInContextBOStrategy,
    UniPENoCheapBOStrategy,
)
from metrics import (
    compute_budget_to_first_hit,
    compute_cumulative_best_trajectory,
    compute_regret,
    compute_success_rate_at_budget,
    summarize_strategy_runs,
)


def test_synthetic_pool_generation():
    pool = generate_synthetic_pool(n_candidates=32, d_features=8, seed=42)
    assert pool.n_candidates == 32
    assert pool.features.shape == (32, 8)
    assert len(pool.y_cheap) == 32
    assert len(pool.y_expensive) == 32
    assert not np.isnan(pool.y_cheap).any()
    assert not np.isnan(pool.y_expensive).any()
    assert pool.hit_threshold > 0.0


def test_sousa_cftr_paired_loading():
    pool = load_sousa_cftr_paired()
    assert pool.n_candidates == 64
    assert pool.intended_edit == "CFTR_F508del_CTT_insertion"
    assert pool.cheap_cell_type == "HEK293T"
    assert pool.expensive_cell_type == "Primary_CF_Airway"
    assert pool.y_expensive.min() > 0.0
    assert pool.y_expensive.max() > 20.0
    assert pool.hit_threshold > 10.0


def test_surrogate_multi_domain_conditioning():
    surr = ExtraTreesSurrogate(n_estimators=20, random_state=42)
    X = np.random.randn(20, 4)
    y = np.random.uniform(5, 25, 20)
    domains = np.array([0] * 10 + [1] * 10)  # 10 cheap, 10 expensive

    surr.fit(X, y, domain_indicators=domains)
    X_query = np.random.randn(5, 4)
    mean, std = surr.predict(X_query)

    assert mean.shape == (5,)
    assert std.shape == (5,)
    assert (std > 0).all()


def test_anti_leakage_and_monotonicity():
    pool = generate_synthetic_pool(n_candidates=32, seed=42)
    replay = OptimizationReplay(pool=pool, total_budget=16, rounds=4, batch_size=4)
    strat = UniPEInContextBOStrategy(seed=42)
    surr = ExtraTreesSurrogate(n_estimators=20, random_state=42)

    history = replay.run(strat, surrogate=surr, seed=42)

    # 1. Check correct number of trials
    assert len(history.selected_indices) == 16
    assert len(history.revealed_y) == 16
    assert len(history.cumulative_best_y) == 16

    # 2. Check no candidate selected more than once (no replacement)
    assert len(set(history.selected_indices)) == 16

    # 3. Check cumulative best is strictly non-decreasing
    for i in range(1, len(history.cumulative_best_y)):
        assert history.cumulative_best_y[i] >= history.cumulative_best_y[i - 1] - 1e-6


def test_all_strategies_run_cleanly():
    pool = generate_synthetic_pool(n_candidates=32, seed=42)
    replay = OptimizationReplay(pool=pool, total_budget=8, rounds=2, batch_size=4)
    
    strategies = [
        NaiveCheapTopKStrategy(seed=42),
        RandomStrategy(seed=42),
        RuleHeuristicStrategy(seed=42),
        UniPENoCheapBOStrategy(seed=42),
        UniPEInContextBOStrategy(seed=42),
    ]

    for strat in strategies:
        surr = ExtraTreesSurrogate(n_estimators=10, random_state=42)
        history = replay.run(strat, surrogate=surr, seed=42)
        assert len(history.selected_indices) == 8
        assert history.final_best_y >= 0.0


def test_metrics_calculation():
    pool = generate_synthetic_pool(n_candidates=32, seed=42)
    replay = OptimizationReplay(pool=pool, total_budget=8, rounds=2, batch_size=4)
    strat = UniPEInContextBOStrategy(seed=42)
    surr = ExtraTreesSurrogate(n_estimators=10, random_state=42)

    history = replay.run(strat, surrogate=surr, seed=42)
    
    bth = compute_budget_to_first_hit(history)
    assert bth is None or (1 <= bth <= 8)

    sr = compute_success_rate_at_budget([history], budget=8)
    assert sr in [0.0, 1.0]

    regret = compute_regret(history, pool_max_y=float(pool.y_expensive.max()))
    assert regret >= -1e-6

    summary = summarize_strategy_runs([history], pool_max_y=float(pool.y_expensive.max()), total_budget=8)
    assert "mean_budget_to_hit" in summary
    assert "mean_final_best" in summary
    assert "mean_regret" in summary


if __name__ == "__main__":
    print("Running test_synthetic_pool_generation...")
    test_synthetic_pool_generation()
    print("Running test_sousa_cftr_paired_loading...")
    test_sousa_cftr_paired_loading()
    print("Running test_surrogate_multi_domain_conditioning...")
    test_surrogate_multi_domain_conditioning()
    print("Running test_anti_leakage_and_monotonicity...")
    test_anti_leakage_and_monotonicity()
    print("Running test_all_strategies_run_cleanly...")
    test_all_strategies_run_cleanly()
    print("Running test_metrics_calculation...")
    test_metrics_calculation()
    print("\nALL 6 UNIT TESTS PASSED SUCCESSFULLY!")
