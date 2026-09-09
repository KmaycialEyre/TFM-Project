"""Main evaluation script for cross-literature in-context calibration.

Evaluates zero-shot transfer, in-context policy calibration, target-only baselines,
and parametric fine-tuning across shot counts k in [0, 32] and multiple random seeds.
"""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr
from sklearn.metrics import mean_absolute_error, mean_squared_error

from context_builder import PolicyContextBuilder
from data import load_dataset_bundle, sample_probes
from models import (
    MLPFineTuneBaseline,
    RidgeAdapterBaseline,
    TabPFNCalibrationModel,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("run_calibration")


def compute_ece(y_true: np.ndarray, y_pred: np.ndarray, n_bins: int = 10) -> float:
    """Compute Expected Calibration Error for regression outcomes."""
    bins = np.linspace(0.0, 1.0, n_bins + 1)
    ece = 0.0
    n = len(y_true)
    for i in range(n_bins):
        bin_mask = (y_pred >= bins[i]) & (y_pred < bins[i + 1])
        if np.sum(bin_mask) > 0:
            bin_acc = np.mean(y_true[bin_mask])
            bin_conf = np.mean(y_pred[bin_mask])
            ece += (np.sum(bin_mask) / n) * np.abs(bin_acc - bin_conf)
    return float(ece)


def compute_metrics(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    """Compute all evaluation, ranking, and calibration metrics."""
    # Sanitize NaNs
    valid = np.isfinite(y_true) & np.isfinite(y_pred)
    yt = y_true[valid]
    yp = y_pred[valid]

    if len(yt) < 3 or np.std(yp) < 1e-8:
        return {
            "spearman": 0.0,
            "kendall_tau": 0.0,
            "pearson": 0.0,
            "mae": float(mean_absolute_error(yt, yp)) if len(yt) > 0 else 1.0,
            "rmse": float(np.sqrt(mean_squared_error(yt, yp))) if len(yt) > 0 else 1.0,
            "ece": 1.0,
            "calibration_slope": 0.0,
            "calibration_intercept": 0.0,
        }

    sp = float(spearmanr(yt, yp).statistic)
    kt = float(kendalltau(yt, yp).statistic)
    pr = float(np.corrcoef(yt, yp)[0, 1])
    mae = float(mean_absolute_error(yt, yp))
    rmse = float(np.sqrt(mean_squared_error(yt, yp)))
    ece = compute_ece(yt, yp)

    # Linear fit of y_true on y_pred
    poly = np.polyfit(yp, yt, deg=1)
    slope = float(poly[0])
    intercept = float(poly[1])

    return {
        "spearman": sp,
        "kendall_tau": kt,
        "pearson": pr,
        "mae": mae,
        "rmse": rmse,
        "ece": ece,
        "calibration_slope": slope,
        "calibration_intercept": intercept,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Cross-literature calibration runner")
    parser.add_argument("--config", type=Path, default=Path(__file__).parent / "configs/default.json")
    parser.add_argument("--output-dir", type=Path, default=Path(__file__).parent / "results")
    parser.add_argument("--device", type=str, default="cuda:0")
    parser.add_argument("--dry-run", action="store_true", help="Run fast synthetic smoke test")
    parser.add_argument("--shots", type=int, nargs="*", default=None)
    parser.add_argument("--seeds", type=int, nargs="*", default=None)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)

    with open(args.config, encoding="utf-8") as f:
        config = json.load(f)

    shots = args.shots if args.shots is not None else config["shots"]
    seeds = args.seeds if args.seeds is not None else config["seeds"]
    if args.dry_run:
        shots = [0, 4, 8]
        seeds = [42]

    repo_root = Path(__file__).resolve().parents[3]
    bundle = load_dataset_bundle(repo_root=repo_root, config=config, dry_run=args.dry_run)

    logger.info("Loaded Source: %s (%d rows)", bundle.source_name, len(bundle.y_source))
    logger.info("Loaded Target: %s (%d rows)", bundle.target_name, len(bundle.y_target))

    context_builder = PolicyContextBuilder(
        X_source=bundle.X_source,
        y_source=bundle.y_source,
        loci_source=bundle.loci_source,
        context_size=config.get("context_size", 1000),
    )

    tabpfn_model = TabPFNCalibrationModel(
        device=args.device,
        seed=42,
        use_surrogate=args.dry_run or args.device.startswith("cpu"),
    )

    records: list[dict] = []
    predictions_cache: list[dict] = []

    for seed in seeds:
        logger.info("=== Running Seed %d ===", seed)
        ridge_base = RidgeAdapterBaseline(seed=seed)
        ridge_base.fit_source(bundle.X_source, bundle.y_source)

        mlp_base = MLPFineTuneBaseline(seed=seed)
        mlp_base.fit_source(bundle.X_source, bundle.y_source)

        for k in shots:
            logger.info("Processing Shot count k=%d", k)
            probe_idx, eval_idx = sample_probes(bundle.y_target, bundle.loci_target, k=k, seed=seed)

            X_probes = bundle.X_target[probe_idx] if len(probe_idx) > 0 else None
            y_probes = bundle.y_target[probe_idx] if len(probe_idx) > 0 else None

            X_eval = bundle.X_target[eval_idx]
            y_eval = bundle.y_target[eval_idx]

            # 1. In-Context Policy / Zero-Shot
            method_name = "zero_shot_source" if k == 0 else "in_context_policy"
            preds_ic = []
            # Predict for evaluation queries
            for i, q_idx in enumerate(eval_idx):
                x_query = bundle.X_target[q_idx]
                q_locus = str(bundle.loci_target[q_idx])
                X_ctx, y_ctx = context_builder.assemble_context(
                    x_query=x_query,
                    query_locus=q_locus,
                    X_probes=X_probes,
                    y_probes=y_probes,
                )
                pred = tabpfn_model.predict_in_context(X_ctx, y_ctx, x_query.reshape(1, -1))[0]
                preds_ic.append(pred)
            preds_ic = np.array(preds_ic)
            m_ic = compute_metrics(y_eval, preds_ic)
            records.append({"method": method_name, "k": k, "seed": seed, "n_eval": len(y_eval), **m_ic})

            # 2. Ridge Adapter
            preds_ridge = ridge_base.fit_adapter_and_predict(X_probes, y_probes, X_eval)
            m_ridge = compute_metrics(y_eval, preds_ridge)
            records.append({"method": "ridge_adapter", "k": k, "seed": seed, "n_eval": len(y_eval), **m_ridge})

            # 3. MLP Fine-tune
            preds_mlp = mlp_base.finetune_and_predict(X_probes, y_probes, X_eval)
            m_mlp = compute_metrics(y_eval, preds_mlp)
            records.append({"method": "mlp_finetune", "k": k, "seed": seed, "n_eval": len(y_eval), **m_mlp})

            # Cache predictions for visualizer (seed 42)
            if seed == 42:
                for idx_local, eval_i in enumerate(eval_idx):
                    predictions_cache.append({
                        "k": k,
                        "eval_index": int(eval_i),
                        "y_true": float(y_eval[idx_local]),
                        "pred_in_context": float(preds_ic[idx_local]),
                        "pred_ridge": float(preds_ridge[idx_local]),
                        "pred_mlp": float(preds_mlp[idx_local]),
                    })

    # Save summary dataframe
    df_metrics = pd.DataFrame(records)
    csv_path = args.output_dir / "calibration_metrics.csv"
    df_metrics.to_csv(csv_path, index=False)
    logger.info("Saved calibration metrics to %s", csv_path)

    # Save predictions cache
    df_preds = pd.DataFrame(predictions_cache)
    preds_path = args.output_dir / "predictions_sample.parquet"
    df_preds.to_parquet(preds_path, index=False)
    logger.info("Saved sample predictions to %s", preds_path)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
