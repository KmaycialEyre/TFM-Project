#!/usr/bin/env python3
"""Run Unify TFM distribution shift benchmarks across models and shot regimes.

Usage:
    python 干实验/域适配与迁移/unify-tfm/run_benchmark.py --output results/unify_tfm/
"""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import os
from pathlib import Path
import sys
import time

# Disable telemetry to avoid PostHog network timeouts offline
os.environ["TABPFN_DISABLE_TELEMETRY"] = "1"

import numpy as np
import pandas as pd

# Add src to sys.path for direct execution
_REPO_ROOT = REPOSITORY_ROOT
_SRC_DIR = Path(__file__).resolve().parent / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

from unify_tfm.adaptation.bfqc import BalancedFloorQueryCoverConfig, select_balanced_floor_query_cover
from unify_tfm.adaptation.domain_markers import inject_discrete_domain_markers, inject_continuous_domain_shift
from unify_tfm.adaptation.fallback_router import FallbackRouter
from unify_tfm.adaptation.prior_regularized_attention import regularize_few_shot_predictions
from unify_tfm.benchmarks import (
    ImportanceWeightedGBDT,
    LLMTabularSurrogate,
    TabPFNWithMarkers,
    TargetOnlyModel,
    TabPFNWithOTAlignment,
    TabPFNWithSoftPrompt,
    TabPFNWithResidualGate,
    TabPFNNextGenUnify,
)
from unify_tfm.diagnostics.whyshift import decompose_distribution_shift
from unify_tfm.diagnostics.transfer_value import compute_transfer_value
from unify_tfm.data.tableshift_loader import load_dataset

DEFAULT_METHODS = [
    "tabpfn_naive",
    "tabpfn_markers",
    "target_only",
    "unify_ot",
    "unify_soft_prompt",
    "unify_residual_gate",
    "unify_nextgen",
]


def generate_benchmark_data(
    n_source: int = 500,
    n_target_pool: int = 200,
    n_features: int = 10,
    shift_type: str = "mixed",
    seed: int = 42,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Generates synthetic multi-source distribution shift tabular data.

    Simulates:
    - Covariate shift: source has P(X) ~ N(0, 1), target has P(X) ~ N(1, 1.5).
    - Concept shift: target function includes non-linear interaction and sign inversion on key feature.
    """
    rng = np.random.default_rng(seed)

    # Source features & targets
    X_source = rng.normal(0.0, 1.0, size=(n_source, n_features)).astype(np.float32)
    # y = 3.0 * x0 - 2.0 * x1 + 1.5 * x2 + noise
    y_source = (3.0 * X_source[:, 0] - 2.0 * X_source[:, 1] + 1.5 * X_source[:, 2] + rng.normal(0, 0.2, n_source)).astype(np.float32)

    # Target features
    if shift_type in ("covariate_only", "mixed"):
        X_target = rng.normal(1.2, 1.3, size=(n_target_pool, n_features)).astype(np.float32)
    else:
        X_target = rng.normal(0.0, 1.0, size=(n_target_pool, n_features)).astype(np.float32)

    # Target labels
    if shift_type in ("concept_only", "mixed"):
        # Concept shift: coefficient of x0 inverts (Cheap Prior Trap analogy), plus scale shift
        y_target = (-2.5 * X_target[:, 0] - 2.0 * X_target[:, 1] + 1.5 * X_target[:, 2] + 5.0 + rng.normal(0, 0.2, n_target_pool)).astype(np.float32)
    else:
        y_target = (3.0 * X_target[:, 0] - 2.0 * X_target[:, 1] + 1.5 * X_target[:, 2] + rng.normal(0, 0.2, n_target_pool)).astype(np.float32)

    return X_source, y_source, X_target, y_target


def evaluate_model(
    model_name: str,
    X_source: np.ndarray,
    y_source: np.ndarray,
    X_shot: np.ndarray,
    y_shot: np.ndarray,
    X_test: np.ndarray,
    y_test: np.ndarray,
    k_shot: int,
    device: str = "cpu",
) -> dict[str, float]:
    """Evaluates a single model under a specific shot budget k."""
    start_time = time.time()

    if model_name == "iw_gbdt":
        model = ImportanceWeightedGBDT(n_estimators=50)
        if k_shot >= 2:
            model.fit_with_shift(X_source, y_source, X_shot)
        else:
            model.fit(X_source, y_source)
        preds = model.predict(X_test)

    elif model_name == "llm_surrogate":
        model = LLMTabularSurrogate()
        # Fit on combined or shots
        if k_shot >= 2:
            model.fit(X_shot, y_shot)
        else:
            model.fit(X_source[:50], y_source[:50])
        preds = model.predict(X_test)

    elif model_name == "tabpfn_naive":
        # Native TabPFN without domain markers (blind concatenation)
        model = TabPFNWithMarkers(device=device)
        X_train = np.vstack([X_source[:100], X_shot]) if k_shot > 0 else X_source[:100]
        y_train = np.concatenate([y_source[:100], y_shot]) if k_shot > 0 else y_source[:100]
        model.fit(X_train, y_train)
        preds = model.predict(X_test)

    elif model_name == "tabpfn_markers":
        # TabPFN with discrete domain indicators
        model = TabPFNWithMarkers(device=device)
        preds = model.predict_in_context_with_markers(
            X_source=X_source[:100],
            y_source=y_source[:100],
            X_shot=X_shot,
            y_shot=y_shot,
            X_query=X_test,
        )

    elif model_name == "target_only":
        # Target few-shot baseline
        model = TargetOnlyModel(device=device)
        model.fit(X_shot, y_shot)
        preds = model.predict(X_test)

    elif model_name in ("unify_ot", "tabpfn_ot"):
        # OT Manifold Alignment
        model = TabPFNWithOTAlignment(device=device, budget=min(64, len(X_source)))
        preds = model.predict_in_context(X_source, y_source, X_shot, y_shot, X_test)

    elif model_name in ("unify_soft_prompt", "tabpfn_soft_prompt"):
        # Continuous Soft Domain Prompting
        model = TabPFNWithSoftPrompt(device=device, tau_w=1.0)
        preds = model.predict_in_context(X_source, y_source, X_shot, y_shot, X_test)

    elif model_name in ("unify_residual_gate", "tabpfn_residual_gate"):
        # Dynamic Attention Gating & Residual Blend
        model = TabPFNWithResidualGate(device=device, min_k_eval=4)
        preds = model.predict_in_context(X_source, y_source, X_shot, y_shot, X_test)

    elif model_name in ("unify_nextgen", "unify_next_gen", "tabpfn_nextgen"):
        # Next-Gen Unify combining OT + Soft Prompt + Residual Gate
        model = TabPFNNextGenUnify(device=device, budget=min(64, len(X_source)), tau_w=1.0)
        preds = model.predict_in_context(X_source, y_source, X_shot, y_shot, X_test)

    elif model_name == "unify_tfm":
        # Legacy Unify TFM: BFQC context selection + relative domain markers + prior regularized attention
        bfqc_budget = min(64, len(X_source))
        if len(X_source) > bfqc_budget:
            cfg = BalancedFloorQueryCoverConfig(budget=bfqc_budget, floor_fraction=0.5)
            selection = select_balanced_floor_query_cover(X_source, y_source, X_test, cfg)
            X_src_selected = X_source[selection.indices]
            y_src_selected = y_source[selection.indices]
        else:
            X_src_selected, y_src_selected = X_source, y_source

        model = TabPFNWithMarkers(device=device)
        raw_preds = model.predict_in_context_with_markers(
            X_source=X_src_selected,
            y_source=y_src_selected,
            X_shot=X_shot,
            y_shot=y_shot,
            X_query=X_test,
        )

        # Apply extreme few-shot prior regularization for k <= 2
        anchor_y = y_shot if (k_shot > 0 and len(y_shot) > 0) else y_source
        preds = regularize_few_shot_predictions(
            y_pred_in_context=raw_preds,
            source_y=anchor_y,
            k_shots=k_shot,
            target_y=y_shot if k_shot > 0 else None,
        )
    else:
        raise ValueError(f"Unknown model_name: {model_name}")

    elapsed = time.time() - start_time
    mae = float(np.mean(np.abs(y_test - preds)))
    rmse = float(np.sqrt(np.mean((y_test - preds) ** 2)))

    # Spearman correlation
    if np.std(preds) > 1e-6 and np.std(y_test) > 1e-6:
        corr = float(np.corrcoef(preds, y_test)[0, 1])
    else:
        corr = 0.0

    return {
        "mae": mae,
        "rmse": rmse,
        "spearman_rho": corr,
        "runtime_sec": elapsed,
    }


def run_benchmark(
    output_dir: Path,
    shift_types: list[str] | None = None,
    shot_regimes: list[int] | None = None,
    models: list[str] | None = None,
    n_reps: int = 3,
    datasets: list[str] | None = None,
    seeds: list[int] | None = None,
    device: str = "cpu",
) -> pd.DataFrame:
    """Executes the full benchmark evaluation matrix across shifts or real/synthetic datasets."""
    shot_regimes = shot_regimes or [1, 2, 4, 8, 16, 32]
    models = models or DEFAULT_METHODS

    output_dir.mkdir(parents=True, exist_ok=True)
    records: list[dict] = []

    if datasets:
        seed_list = seeds if seeds is not None else [42 + r * 100 for r in range(n_reps)]
        print(f"================================================================")
        print(f" Starting Unify TFM Distribution Shift Benchmark Suite (Datasets)")
        print(f" Datasets: {datasets}")
        print(f" Shot Regimes: {shot_regimes}")
        print(f" Models: {models}")
        print(f" Seeds: {seed_list}")
        print(f" Device: {device}")
        print(f" Output Directory: {output_dir}")
        print(f"================================================================\n")

        for dataset_name in datasets:
            print(f"\n>>> Running Benchmark Dataset: [{dataset_name}]")
            for rep_idx, seed in enumerate(seed_list):
                for k in shot_regimes:
                    try:
                        split = load_dataset(dataset_name, k_shot=k, seed=seed)
                        X_src = split.X_source
                        y_src = split.y_source
                        X_shot = split.X_target_train
                        y_shot = split.y_target_train
                        X_test = split.X_target_test
                        y_test = split.y_target_test
                    except Exception as e:
                        print(f"  [ERROR] Failed to load dataset {dataset_name} (k={k}, seed={seed}): {e}")
                        continue

                    for model_name in models:
                        try:
                            metrics = evaluate_model(
                                model_name=model_name,
                                X_source=X_src,
                                y_source=y_src,
                                X_shot=X_shot,
                                y_shot=y_shot,
                                X_test=X_test,
                                y_test=y_test,
                                k_shot=k,
                                device=device,
                            )
                        except Exception as e:
                            print(f"  [ERROR] Model {model_name} failed on {dataset_name} (k={k}, seed={seed}): {e}")
                            continue

                        record = {
                            "dataset": dataset_name,
                            "shift_type": dataset_name,
                            "seed": seed,
                            "rep": rep_idx,
                            "k_shot": k,
                            "model": model_name,
                            "method": model_name,
                            **metrics,
                        }
                        records.append(record)

                    k_records = [r for r in records if r.get("dataset") == dataset_name and r["k_shot"] == k and r.get("seed") == seed]
                    if k_records:
                        best_k = min(k_records, key=lambda x: x["mae"])
                        print(f"  [Dataset: {dataset_name:20s} | Seed {seed:3d} | k={k:2d}] Best Model: {best_k['model']:14s} | MAE: {best_k['mae']:.4f}")
    else:
        shift_types = shift_types or ["covariate_only", "concept_only", "mixed"]
        print(f"================================================================")
        print(f" Starting Unify TFM Distribution Shift Benchmark Suite")
        print(f" Shifts: {shift_types}")
        print(f" Shot Regimes: {shot_regimes}")
        print(f" Models: {models}")
        print(f" Repetitions: {n_reps}")
        print(f" Device: {device}")
        print(f" Output Directory: {output_dir}")
        print(f"================================================================\n")

        for shift in shift_types:
            print(f"\n>>> Running Shift Condition: [{shift.upper()}]")
            for rep in range(n_reps):
                X_src, y_src, X_tgt, y_tgt = generate_benchmark_data(
                    shift_type=shift,
                    seed=42 + rep * 100,
                )

                # Hold out test set
                n_test = 80
                X_test, y_test = X_tgt[:n_test], y_tgt[:n_test]
                X_tgt_pool, y_tgt_pool = X_tgt[n_test:], y_tgt[n_test:]

                # Run shift decomposition diagnostic
                dummy_model = ImportanceWeightedGBDT(n_estimators=20).fit(X_src, y_src)
                decomp = decompose_distribution_shift(
                    X_src, y_src, X_test, y_test, dummy_model.predict
                )

                for k in shot_regimes:
                    # Subsample k target shots
                    X_shot = X_tgt_pool[:k]
                    y_shot = y_tgt_pool[:k]

                    for model_name in models:
                        metrics = evaluate_model(
                            model_name=model_name,
                            X_source=X_src,
                            y_source=y_src,
                            X_shot=X_shot,
                            y_shot=y_shot,
                            X_test=X_test,
                            y_test=y_test,
                            k_shot=k,
                            device=device,
                        )

                        record = {
                            "dataset": shift,
                            "shift_type": shift,
                            "rep": rep,
                            "seed": 42 + rep * 100,
                            "k_shot": k,
                            "model": model_name,
                            "method": model_name,
                            "delta_covariate": decomp.delta_covariate,
                            "delta_concept": decomp.delta_concept,
                            **metrics,
                        }
                        records.append(record)

                    # Progress summary for this shot
                    k_records = [r for r in records if r["shift_type"] == shift and r["k_shot"] == k and r["rep"] == rep]
                    best_k = min(k_records, key=lambda x: x["mae"])
                    print(f"  [Shift: {shift:14s} | Rep {rep+1}/{n_reps} | k={k:2d}] Best Model: {best_k['model']:14s} | MAE: {best_k['mae']:.4f}")

    df = pd.DataFrame(records)

    # Compute transfer values relative to target-only baseline where applicable
    summary_path = output_dir / "unify_tfm_benchmark_results.csv"
    df.to_csv(summary_path, index=False)
    print(f"\n[SUCCESS] Raw results saved to: {summary_path}")

    # Generate aggregate pivot table
    group_col = "dataset" if "dataset" in df.columns else "shift_type"
    pivot_mae = df.pivot_table(
        index=[group_col, "k_shot"],
        columns="model",
        values="mae",
        aggfunc=["mean", "std"],
    )
    pivot_path = output_dir / "unify_tfm_mae_pivot.csv"
    pivot_mae.to_csv(pivot_path)
    print(f"[SUCCESS] MAE aggregation pivot saved to: {pivot_path}")

    # Save metadata
    meta = {
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "shift_types": shift_types if not datasets else None,
        "datasets": datasets,
        "shot_regimes": shot_regimes,
        "models": models,
        "total_runs": len(df),
    }
    with open(output_dir / "benchmark_meta.json", "w") as f:
        json.dump(meta, f, indent=2)

    return df


def main():
    parser = argparse.ArgumentParser(description="Unify TFM Benchmark Runner")
    parser.add_argument("--output", type=str, default="results/unify_tfm", help="Output directory")
    parser.add_argument("--shifts", nargs="+", default=["covariate_only", "concept_only", "mixed"], help="Shift types to evaluate")
    parser.add_argument(
        "--dataset", "--datasets",
        dest="datasets",
        nargs="+",
        default=None,
        help="Dataset names (e.g. optiprime_libmmr, pridict2, tableshift_acsincome, tableshift_heloc, synthetic_concept, synthetic_covariate)",
    )
    parser.add_argument(
        "--shots", "--k-shot", "--k-shots",
        dest="shots",
        nargs="+",
        type=int,
        default=[1, 2, 4, 8, 16],
        help="Few-shot regimes (k)",
    )
    parser.add_argument(
        "--methods", "--models",
        dest="methods",
        nargs="+",
        default=DEFAULT_METHODS,
        help="Adaptation methods / models to evaluate",
    )
    parser.add_argument("--reps", type=int, default=2, help="Number of repetitions per condition")
    parser.add_argument(
        "--seed", "--seeds",
        dest="seeds",
        nargs="+",
        type=int,
        default=None,
        help="Random seeds for evaluation",
    )
    parser.add_argument("--device", type=str, default="cpu", help="Device (cpu or cuda)")
    parser.add_argument("--quick", action="store_true", help="Run fast dry-run for smoke testing")
    args = parser.parse_args()

    out_dir = Path(args.output)

    if args.quick:
        # Fast smoke configuration: 1 shot, 1 rep, 2 models
        shifts = ["covariate_only"] if args.datasets is None else None
        datasets = [args.datasets[0]] if args.datasets else None
        shots = [args.shots[0]] if args.shots else [4]
        methods = [m for m in ["tabpfn_naive", "unify_nextgen"] if m in args.methods] or args.methods[:2]
        reps = 1
        seeds = [args.seeds[0]] if args.seeds else [42]
    else:
        shifts = args.shifts
        datasets = args.datasets
        shots = args.shots
        methods = args.methods
        reps = args.reps
        seeds = args.seeds

    run_benchmark(
        output_dir=out_dir,
        shift_types=shifts,
        shot_regimes=shots,
        models=methods,
        n_reps=reps,
        datasets=datasets,
        seeds=seeds,
        device=args.device,
    )


if __name__ == "__main__":
    main()

