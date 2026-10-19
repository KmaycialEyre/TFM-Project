"""
Unit tests for cheap-to-expensive optimization experiment package (Q_accel).
"""

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path
import numpy as np
try:
    import pytest
except ImportError:
    pytest = None

EXPERIMENT_DIR = (REPOSITORY_ROOT / '干实验/主动学习/cheap_to_expensive_optimization')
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


def test_optiprime_multi_locus_pools():
    from data import load_optiprime_libmmr_paired, get_optiprime_locus_pools
    df_opt, feats_opt = load_optiprime_libmmr_paired()
    pools = get_optiprime_locus_pools(df_opt, feats_opt, min_candidates=30, max_loci=3)
    assert len(pools) == 3
    for p in pools:
        assert p.n_candidates >= 30
        assert p.cheap_cell_type == "HEK293T"
        assert p.expensive_cell_type == "HeLa"
        assert not np.isnan(p.y_cheap).any()
        assert not np.isnan(p.y_expensive).any()
        assert p.hit_threshold > 0.0


def test_pridict2_clustered_pools():
    from data import load_pridict2_paired, get_pridict2_clustered_pools
    df_pridict, feats_pridict = load_pridict2_paired()
    pools = get_pridict2_clustered_pools(df_pridict, feats_pridict, n_clusters=5, pool_size=30)
    assert len(pools) == 5
    for p in pools:
        assert p.n_candidates >= 20
        assert p.cheap_cell_type == "HEK293T"
        assert p.expensive_cell_type == "AdV_in_vivo_liver"
        assert not np.isnan(p.y_cheap).any()
        assert not np.isnan(p.y_expensive).any()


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
    print("Running test_optiprime_multi_locus_pools...")
    test_optiprime_multi_locus_pools()
    print("Running test_pridict2_clustered_pools...")
    test_pridict2_clustered_pools()
    print("\nALL 8 UNIT TESTS PASSED SUCCESSFULLY!")

