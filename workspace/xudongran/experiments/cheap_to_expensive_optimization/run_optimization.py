"""
Main entry point for cheap-to-expensive prime editing optimization experiments (Q_accel).

Usage:
  # Fast demo run (synthetic):
  python run_optimization.py --mode demo --output-dir results/demo

  # Sousa CFTR F508del real campaign:
  python run_optimization.py --mode cftr --output-dir results/cftr

  # PRIDICT2 in vivo mouse liver benchmark:
  python run_optimization.py --mode pridict2 --output-dir results/pridict2
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path
from typing import Dict, List

import yaml

# Ensure local experiment module is in sys.path
SCRIPT_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(SCRIPT_DIR))

from data import (
    CandidatePool,
    create_pridict2_candidate_pool,
    generate_synthetic_pool,
    load_pridict2_paired,
    load_sousa_cftr_paired,
)
from models import ExtraTreesSurrogate, TabPFNInContextSurrogate
from replay import OptimizationHistory, OptimizationReplay
from strategies import (
    NaiveCheapTopKStrategy,
    RandomStrategy,
    RuleHeuristicStrategy,
    UniPEInContextBOStrategy,
    UniPENoCheapBOStrategy,
)
from summarize import summarize_results
from visualize import (
    plot_budget_to_first_hit,
    plot_cumulative_trajectories,
    plot_domain_shift_landscape,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def parse_args():
    parser = argparse.ArgumentParser(description="Cheap-to-Expensive Prime Editing Optimization")
    parser.add_argument(
        "--mode",
        type=str,
        choices=["demo", "cftr", "pridict2"],
        default="cftr",
        help="Dataset / campaign mode to evaluate",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=str(SCRIPT_DIR / "configs" / "default.yaml"),
        help="Path to YAML configuration file",
    )
    parser.add_argument(
        "--surrogate",
        type=str,
        choices=["extratrees", "tabpfn"],
        default=None,
        help="Surrogate model type (defaults to config)",
    )
    parser.add_argument(
        "--budget",
        type=int,
        default=None,
        help="Total expensive cell trial budget",
    )
    parser.add_argument(
        "--rounds",
        type=int,
        default=None,
        help="Number of sequential decision rounds",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=None,
        help="Batch size per round",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Directory to save results, tables, and figures",
    )
    parser.add_argument(
        "--seeds",
        type=str,
        default=None,
        help="Comma-separated random seeds (e.g. '42,123,456')",
    )
    return parser.parse_args()


def load_config(config_path: str) -> dict:
    if os.path.exists(config_path):
        with open(config_path, "r") as f:
            return yaml.safe_load(f)
    return {}


def build_surrogate(surrogate_type: str, seed: int, cfg: dict):
    if surrogate_type == "tabpfn":
        device = cfg.get("surrogate", {}).get("tabpfn_device", "cpu")
        return TabPFNInContextSurrogate(device=device)
    else:
        n_estimators = cfg.get("surrogate", {}).get("n_estimators", 100)
        return ExtraTreesSurrogate(n_estimators=n_estimators, random_state=seed)


def main():
    args = parse_args()
    cfg = load_config(args.config)

    # Resolve arguments against config
    budget = args.budget or cfg.get("optimization", {}).get("total_budget", 16)
    rounds = args.rounds or cfg.get("optimization", {}).get("rounds", 4)
    batch_size = args.batch_size or cfg.get("optimization", {}).get("batch_size", 4)
    surrogate_type = args.surrogate or cfg.get("surrogate", {}).get("model_type", "extratrees")
    
    if args.seeds:
        seeds = [int(s.strip()) for s in args.seeds.split(",")]
    else:
        seeds = cfg.get("seeds", [42, 123, 456, 789, 999])

    if args.output_dir:
        output_dir = args.output_dir
    else:
        output_dir = str(SCRIPT_DIR / "results" / f"{args.mode}_{surrogate_type}")

    os.makedirs(output_dir, exist_ok=True)
    logger.info("=== Starting Q_accel Optimization Experiment ===")
    logger.info("Mode: %s | Surrogate: %s | Budget: %d (%d rounds x %d) | Output: %s",
                args.mode, surrogate_type, budget, rounds, batch_size, output_dir)

    # 1. Load Candidate Pool
    if args.mode == "demo":
        logger.info("Generating synthetic candidate pool...")
        pool = generate_synthetic_pool(n_candidates=64, seed=seeds[0])
    elif args.mode == "cftr":
        logger.info("Loading Sousa et al. CFTR F508del paired pool...")
        pool = load_sousa_cftr_paired()
    elif args.mode == "pridict2":
        logger.info("Loading PRIDICT2 in vivo mouse liver paired dataset...")
        df_paired, feat_cols = load_pridict2_paired()
        pool = create_pridict2_candidate_pool(df_paired, feat_cols, pool_size=64, seed=seeds[0])
    else:
        raise ValueError(f"Unknown mode: {args.mode}")

    logger.info("Pool loaded: %s (%d candidates, hit threshold: %.2f%%)",
                pool.pool_id, pool.n_candidates, pool.hit_threshold)

    # 2. Initialize Strategies
    beta = cfg.get("acquisition", {}).get("beta", 1.5)
    lambda_div = cfg.get("acquisition", {}).get("lambda_div", 0.3)

    strategy_factories = {
        "naive_cheap_topk": lambda s: NaiveCheapTopKStrategy(seed=s),
        "random": lambda s: RandomStrategy(seed=s),
        "rule_heuristic": lambda s: RuleHeuristicStrategy(seed=s),
        "unipe_no_cheap_bo": lambda s: UniPENoCheapBOStrategy(beta=beta, lambda_div=lambda_div, seed=s),
        "unipe_in_context_bo": lambda s: UniPEInContextBOStrategy(beta=beta, lambda_div=lambda_div, seed=s),
    }

    # 3. Run Multi-Round Replay across Seeds
    all_histories: Dict[str, List[OptimizationHistory]] = {strat: [] for strat in strategy_factories}

    for strat_name, factory in strategy_factories.items():
        logger.info("Running strategy: %s across %d seeds...", strat_name, len(seeds))
        for seed in seeds:
            strategy = factory(seed)
            surrogate = build_surrogate(surrogate_type, seed=seed, cfg=cfg)
            replay = OptimizationReplay(
                pool=pool,
                total_budget=budget,
                rounds=rounds,
                batch_size=batch_size,
            )
            history = replay.run(strategy=strategy, surrogate=surrogate, seed=seed)
            all_histories[strat_name].append(history)

    # 4. Summarize Results
    pool_max_y = float(pool.y_expensive.max())
    df_summary = summarize_results(
        all_histories=all_histories,
        pool_max_y=pool_max_y,
        total_budget=budget,
        output_dir=output_dir,
    )

    # 5. Generate Visualizations
    logger.info("Generating publication figures...")
    plot_cumulative_trajectories(
        all_histories=all_histories,
        hit_threshold=pool.hit_threshold,
        total_budget=budget,
        rounds=rounds,
        output_path=os.path.join(output_dir, "Fig_cumulative_best_trajectory.png"),
    )
    plot_budget_to_first_hit(
        all_histories=all_histories,
        total_budget=budget,
        output_path=os.path.join(output_dir, "Fig_budget_to_first_hit.png"),
    )

    # Domain shift landscape plot using first seed selections
    unipe_selected = all_histories["unipe_in_context_bo"][0].selected_indices
    naive_selected = all_histories["naive_cheap_topk"][0].selected_indices
    plot_domain_shift_landscape(
        pool=pool,
        unipe_selected=unipe_selected,
        naive_selected=naive_selected,
        output_path=os.path.join(output_dir, "Fig_domain_shift_landscape.png"),
    )

    # 6. Console Report
    print("\n" + "=" * 80)
    print(f"EXPERIMENT COMPLETED: Mode={args.mode} | Output={output_dir}")
    print("=" * 80)
    print(df_summary[["strategy", "sr_at_b4", "sr_at_b8", "sr_at_b16", "mean_budget_to_hit", "mean_final_best", "mean_regret"]].to_string(index=False))
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
