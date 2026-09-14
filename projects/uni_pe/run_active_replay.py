#!/usr/bin/env python3
"""Run Uni PE In-Silico Active Bayesian Optimization Replay & Plate Generation.

Usage:
    python projects/uni_pe/run_active_replay.py --output results/uni_pe/
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

# Add src to sys.path for direct execution
_REPO_ROOT = Path(__file__).resolve().parents[2]
_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from uni_pe.biophysics.prior_conflict import compute_prior_conflict_score, predict_trap_probability
from uni_pe.biophysics.ric import evaluate_rank_inversion_condition
from uni_pe.active_bo.acquisition import mechanism_conditioned_acquisition
from uni_pe.active_bo.surrogates import ExtraTreesSurrogate
from uni_pe.toolkit.candidate_generator import generate_pegRNA_candidates
from uni_pe.toolkit.plate_exporter import export_96well_plate


def simulate_locus_pool(
    locus_idx: int,
    n_candidates: int = 48,
    trap_prob_bias: float = 0.5,
    seed: int = 42,
) -> dict:
    """Simulates a candidate pegRNA pool at a target genomic locus.
    
    Models:
    - HEK293T (Cell A, MMR-deficient): efficiency driven primarily by RT length & PBS Tm.
    - HeLa/16HBE (Cell B, MMR-proficient): efficiency penalized by heteroduplex mismatch repair.
    - In trap-prone loci, the cheap champion in Cell A collapses in Cell B.
    """
    rng = np.random.default_rng(seed + locus_idx * 77)

    # 10 synthetic feature dimensions (PBS Tm, RTT length, flap GC, secondary structure, etc.)
    X_pool = rng.normal(0.0, 1.0, size=(n_candidates, 10)).astype(np.float32)

    # MMR burden proxy lambda (higher for certain mismatch types and longer RTTs)
    lambda_estimates = rng.uniform(0.1, 2.5, size=n_candidates).astype(np.float32)
    # Production commitment ratio r
    r_estimates = rng.uniform(1.0, 6.0, size=n_candidates).astype(np.float32)

    # Efficiency in Cell A (HEK293T, MMR-deficient)
    eta_A = 20.0 + 15.0 * X_pool[:, 0] + 10.0 * X_pool[:, 1] + rng.normal(0, 1.0, n_candidates)
    eta_A = np.clip(eta_A, 1.0, 95.0)

    # Is this locus trap-prone?
    is_trap = rng.random() < trap_prob_bias

    # Efficiency in Cell B (HeLa/16HBE, MMR-proficient)
    if is_trap:
        # Severe MMR penalty: high lambda severely dampens efficiency
        eta_B = eta_A - 25.0 * lambda_estimates + 10.0 * X_pool[:, 2] + rng.normal(0, 1.0, n_candidates)
    else:
        # Mild linear correlation with Cell A
        eta_B = 0.8 * eta_A + 5.0 * X_pool[:, 2] + rng.normal(0, 1.0, n_candidates)
    eta_B = np.clip(eta_B, 0.5, 95.0)

    cheap_champ_idx = int(np.argmax(eta_A))
    target_opt_idx = int(np.argmax(eta_B))

    candidate_ids = [f"pegRNA_L{locus_idx:02d}_{i:02d}" for i in range(n_candidates)]

    return {
        "locus_id": f"Locus_{locus_idx:03d}",
        "X_pool": X_pool,
        "eta_A": eta_A,
        "eta_B": eta_B,
        "lambda_estimates": lambda_estimates,
        "r_estimates": r_estimates,
        "cheap_champ_idx": cheap_champ_idx,
        "target_opt_idx": target_opt_idx,
        "is_trap": is_trap,
        "candidate_ids": candidate_ids,
    }


def run_single_replay(
    pool_data: dict,
    strategy: str,
    batch_size: int = 4,
    max_rounds: int = 5,
    p_trap: float = 0.0,
) -> dict:
    """Simulates active learning optimization across rounds for one strategy."""
    X_pool = pool_data["X_pool"]
    y_true = pool_data["eta_B"]  # Ground truth wet-lab outcome in target cell B
    eta_A = pool_data["eta_A"]
    n_cands = len(y_true)

    # Initial batch (Round 0): Seeded by top-scoring candidates in cheap cell A
    order_A = np.argsort(-eta_A)
    observed_indices = list(order_A[:batch_size])
    observed_values = [float(y_true[i]) for i in observed_indices]
    best_value = max(observed_values)

    trajectories = [
        {"round": 0, "best_efficiency": best_value, "newly_observed": observed_indices}
    ]

    surrogate = ExtraTreesSurrogate(n_estimators=50)

    for r in range(1, max_rounds):
        unobserved = [i for i in range(n_cands) if i not in observed_indices]
        if not unobserved:
            break

        # Fit surrogate on currently observed cell B data
        surrogate.fit(X_pool[observed_indices], np.array(observed_values))
        preds = surrogate.predict_with_uncertainty(X_pool[unobserved])

        if strategy == "cheap_greedy":
            # Naive baseline: stubbornly picks next highest from Cell A
            unobserved_scores = eta_A[unobserved]
        elif strategy == "standard_ucb":
            # Standard UCB: mean + 2 * sigma without biophysics
            unobserved_scores = preds.mean + 2.0 * preds.uncertainty
        elif strategy == "random":
            unobserved_scores = np.random.rand(len(unobserved))
        elif strategy == "uni_pe_mechanism":
            # Mechanism-conditioned acquisition
            dists = np.min(
                np.linalg.norm(X_pool[unobserved, None, :] - X_pool[observed_indices][None, :, :], axis=2),
                axis=1,
            )
            diversity_bonus = dists / (np.max(dists) + 1e-8)
            cheap_probs = eta_A[unobserved] / np.sum(eta_A[unobserved])
            gap = preds.mean - y_true[pool_data["cheap_champ_idx"]]
            is_champ = np.array([idx == pool_data["cheap_champ_idx"] for idx in unobserved])

            unobserved_scores = mechanism_conditioned_acquisition(
                mu=preds.mean,
                sigma=preds.uncertainty,
                diversity_bonus=diversity_bonus,
                cheap_prior_probs=cheap_probs,
                surrogate_gap=gap,
                is_cheap_champion=is_champ,
                cheap_champion_observed_count=1,
                p_trap=p_trap,
            )
        else:
            raise ValueError(f"Unknown strategy: {strategy}")

        # Pick top batch_size
        top_k_rel = np.argsort(-unobserved_scores)[: min(batch_size, len(unobserved))]
        chosen = [unobserved[i] for i in top_k_rel]

        for idx in chosen:
            observed_indices.append(idx)
            val = float(y_true[idx])
            observed_values.append(val)
            if val > best_value:
                best_value = val

        trajectories.append(
            {"round": r, "best_efficiency": best_value, "newly_observed": chosen}
        )

    # Evaluation metrics
    max_possible = float(np.max(y_true))
    cheap_champ_val = float(y_true[pool_data["cheap_champ_idx"]])
    final_best = best_value
    regret = max_possible - final_best

    # Did it escape the cheap prior trap (exceed cheap champ)?
    escape_round = -1
    for t in trajectories:
        if t["best_efficiency"] > cheap_champ_val + 1.0:
            escape_round = t["round"]
            break

    return {
        "final_best": final_best,
        "max_possible": max_possible,
        "regret": regret,
        "escape_round": escape_round,
        "trajectories": trajectories,
    }


def run_active_replay_suite(
    output_dir: Path,
    n_loci: int = 10,
    batch_size: int = 4,
    max_rounds: int = 5,
    strategies: list[str] | None = None,
) -> pd.DataFrame:
    """Runs the multi-locus active BO replay benchmark."""
    strategies = strategies or ["cheap_greedy", "standard_ucb", "random", "uni_pe_mechanism"]
    output_dir.mkdir(parents=True, exist_ok=True)

    print("================================================================")
    print(" Starting Uni PE Biophysics-Grounded Active BO Replay Suite")
    print(f" Number of Loci: {n_loci}")
    print(f" Batch Size per Round: {batch_size}")
    print(f" Maximum BO Rounds: {max_rounds}")
    print(f" Evaluated Strategies: {strategies}")
    print(f" Output Directory: {output_dir}")
    print("================================================================\n")

    summary_records: list[dict] = []
    ric_records: list[dict] = []

    for l_idx in range(n_loci):
        pool = simulate_locus_pool(locus_idx=l_idx, n_candidates=48)

        # 1. Compute Biophysical Indicators: RIC & PCS
        champ_idx = pool["cheap_champ_idx"]
        opt_idx = pool["target_opt_idx"]

        ric_decision = evaluate_rank_inversion_condition(
            design_i_id=pool["candidate_ids"][champ_idx],
            design_j_id=pool["candidate_ids"][opt_idx],
            lambda_i=pool["lambda_estimates"][champ_idx],
            lambda_j=pool["lambda_estimates"][opt_idx],
            r_i=pool["r_estimates"][champ_idx],
            r_j=pool["r_estimates"][opt_idx],
            eta_A_i=pool["eta_A"][champ_idx],
            eta_A_j=pool["eta_A"][opt_idx],
        )

        pcs, pcs_comps = compute_prior_conflict_score(
            eta_B_surrogate=pool["eta_B"] + np.random.normal(0, 2.0, len(pool["eta_B"])),
            lambda_estimates=pool["lambda_estimates"],
            cheap_champion_idx=champ_idx,
            is_phi_risk=pool["is_trap"],
        )
        p_trap = predict_trap_probability(pcs_score=pcs)

        ric_records.append({
            "locus_id": pool["locus_id"],
            "is_trap_ground_truth": pool["is_trap"],
            "ric_is_inverted": ric_decision.is_rank_inverted,
            "ric_margin": ric_decision.ric_margin,
            "pcs_score": pcs,
            "p_trap": p_trap,
        })

        # 2. Run Replays across strategies
        for strat in strategies:
            res = run_single_replay(
                pool_data=pool,
                strategy=strat,
                batch_size=batch_size,
                max_rounds=max_rounds,
                p_trap=p_trap,
            )

            record = {
                "locus_id": pool["locus_id"],
                "strategy": strat,
                "is_trap": pool["is_trap"],
                "p_trap": p_trap,
                "ric_inverted": ric_decision.is_rank_inverted,
                "final_best": res["final_best"],
                "max_possible": res["max_possible"],
                "regret": res["regret"],
                "escape_round": res["escape_round"],
            }
            summary_records.append(record)

        print(f"  [Locus {pool['locus_id']}] Trap={pool['is_trap']} | P(Trap)={p_trap:.3f} | RIC_Inverted={ric_decision.is_rank_inverted}")

    df_summary = pd.DataFrame(summary_records)
    summary_path = output_dir / "uni_pe_replay_summary.csv"
    df_summary.to_csv(summary_path, index=False)
    print(f"\n[SUCCESS] Replay summary saved to: {summary_path}")

    # Aggregated Performance Table
    pivot_perf = df_summary.pivot_table(
        index=["strategy"],
        values=["final_best", "regret", "escape_round"],
        aggfunc="mean",
    )
    pivot_path = output_dir / "uni_pe_performance_pivot.csv"
    pivot_perf.to_csv(pivot_path)
    print(f"[SUCCESS] Performance aggregation pivot saved to: {pivot_path}")

    # 3. Generate Demonstration 96-Well Plate Layout for Wet-Lab Execution
    demo_dna = "ATGCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG"
    demo_cands = generate_pegRNA_candidates(
        target_dna=demo_dna,
        nick_pos=25,
        edit_seq="G",
        pbs_len_range=(11, 15),
        rtt_len_range=(12, 17),
        target_locus_id="CFTR_ex10_demo",
    )
    plate = export_96well_plate(demo_cands, plate_id="UNI_PE_PLATE_01")
    plate_df = plate.to_dataframe()
    plate_path = output_dir / "plate_layout_round1.csv"
    plate_df.to_csv(plate_path, index=False)
    print(f"[SUCCESS] Wet-lab 96-well plate order sheet saved to: {plate_path}")

    # Meta
    meta = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "n_loci": n_loci,
        "batch_size": batch_size,
        "max_rounds": max_rounds,
        "strategies": strategies,
    }
    with open(output_dir / "uni_pe_meta.json", "w") as f:
        json.dump(meta, f, indent=2)

    return df_summary


def main():
    parser = argparse.ArgumentParser(description="Uni PE Active BO Replay Suite")
    parser.add_argument("--output", type=str, default="results/uni_pe", help="Output directory")
    parser.add_argument("--n-loci", type=int, default=10, help="Number of simulated loci")
    parser.add_argument("--batch-size", type=int, default=4, help="Batch size per round")
    parser.add_argument("--rounds", type=int, default=5, help="Maximum rounds")
    parser.add_argument("--strategies", nargs="+", default=["cheap_greedy", "standard_ucb", "random", "uni_pe_mechanism"])
    args = parser.parse_args()

    out_dir = Path(args.output)
    run_active_replay_suite(
        output_dir=out_dir,
        n_loci=args.n_loci,
        batch_size=args.batch_size,
        max_rounds=args.rounds,
        strategies=args.strategies,
    )


if __name__ == "__main__":
    main()
