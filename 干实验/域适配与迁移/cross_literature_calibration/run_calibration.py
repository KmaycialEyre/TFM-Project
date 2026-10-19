"""Resumable real-data calibration with cached retrieval and independent pair batching."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
import logging
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import kendalltau, spearmanr

sys.path.insert(0, str((REPOSITORY_ROOT / "code")))

from tfm_pe.experiments.cross_literature_calibration.context_builder import (
    PolicyContextBuilder,
    exact_neighbors,
)
from tfm_pe.experiments.cross_literature_calibration.data import (
    REPO_ROOT,
    load_dataset_bundle,
    probe_order,
    split_target,
)
from tfm_pe.experiments.cross_literature_calibration.models import (
    MLPFineTuneBaseline,
    MockTabPFNSurrogate,
    RidgeAdapterBaseline,
    create_pair_model,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("calibration")
HERE = Path(__file__).resolve().parent


def code_fingerprint():
    engine = HERE.parent / "hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py"
    return hashlib.sha256(
        b"".join(p.read_bytes() for p in [*sorted(HERE.glob("*.py")), engine])
    ).hexdigest()


def save_json(path, value):
    path = Path(path)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False))
    temp.replace(path)


def compute_ece(y_true, y_pred, n_bins=10):
    # Boundary/out-of-range predictions remain in the denominator and edge bins.
    bins = np.clip(
        np.searchsorted(np.linspace(0, 1, n_bins + 1), y_pred, side="right") - 1, 0, n_bins - 1
    )
    return float(
        sum(
            np.mean(bins == i) * abs(np.mean(y_true[bins == i]) - np.mean(y_pred[bins == i]))
            for i in np.unique(bins)
        )
    )


def compute_metrics(y_true, y_pred):
    yt, yp = np.asarray(y_true), np.asarray(y_pred)
    if len(yt) == 0 or len(yt) != len(yp) or not (np.isfinite(yt).all() and np.isfinite(yp).all()):
        raise ValueError("Metrics require all finite, aligned predictions")
    variable = len(yt) >= 3 and np.std(yp) > 1e-8 and np.std(yt) > 1e-8
    slope, intercept = np.polyfit(yp, yt, 1) if variable else (None, None)
    return {
        "spearman": float(spearmanr(yt, yp).statistic) if variable else None,
        "kendall_tau": float(kendalltau(yt, yp).statistic) if variable else None,
        "pearson": float(np.corrcoef(yt, yp)[0, 1]) if variable else None,
        "mae": float(np.mean(abs(yt - yp))),
        "rmse": float(np.sqrt(np.mean((yt - yp) ** 2))),
        "ece": compute_ece(yt, yp),
        "calibration_slope": None if slope is None else float(slope),
        "calibration_intercept": None if intercept is None else float(intercept),
    }


def prepare(config, output, device, dry_run=False, eval_limit=0):
    output.mkdir(parents=True, exist_ok=True)
    effective = {**config, "dry_run": dry_run, "eval_limit": eval_limit}
    signature = hashlib.sha256(json.dumps(effective, sort_keys=True).encode()).hexdigest()
    manifest_path = output / "manifest.json"
    if manifest_path.exists():
        old = json.loads(manifest_path.read_text())
        if old["signature"] != signature:
            raise ValueError(
                "Output directory belongs to a different configuration; use a new output directory"
            )
        if not dry_run:
            stat = Path(old["data"]["data_path"]).stat()
            if (stat.st_size, stat.st_mtime_ns) != (
                old["data"]["data_size"],
                old["data"]["data_mtime_ns"],
            ):
                raise ValueError("Source data changed; prepare a new output directory")
        if (output / "prepared.npz").exists():
            return old
    start = time.perf_counter()
    b = load_dataset_bundle(REPO_ROOT, config, dry_run)
    pool, evaluation = split_target(
        b.loci_target, config["split_seed"], config["calibration_fraction"]
    )
    if eval_limit:
        evaluation = np.sort(
            np.random.RandomState(config["split_seed"] + 1).choice(
                evaluation, min(eval_limit, len(evaluation)), replace=False
            )
        )
    orders = np.array(
        [probe_order(b.loci_target, pool, seed)[: max(config["shots"])] for seed in config["seeds"]]
    )
    if orders.shape != (len(config["seeds"]), max(config["shots"])):
        raise ValueError("Calibration pool lacks enough distinct loci")
    needed = np.unique(np.concatenate((evaluation, orders.ravel())))
    log.info(
        "Preparing source=%d target=%d eval=%d calibration_pool=%d; retrieving %d rows",
        len(b.y_source),
        len(b.y_target),
        len(evaluation),
        len(pool),
        len(needed),
    )
    ranks = np.full((len(b.y_target), config["context_size"]), -1, dtype=np.int32)
    ranks[needed] = exact_neighbors(
        b.X_source, b.X_target[needed], config["context_size"], "cpu" if dry_run else device
    )
    np.savez(
        output / "prepared.tmp.npz",
        xs=b.X_source,
        ys=b.y_source,
        xt=b.X_target,
        yt=b.y_target,
        source_ids=b.source_ids.astype(str),
        target_ids=b.target_ids.astype(str),
        source_loci=b.loci_source.astype(str),
        target_loci=b.loci_target.astype(str),
        evaluation=evaluation,
        pool=pool,
        orders=orders,
        ranks=ranks,
    )
    (output / "prepared.tmp.npz").replace(output / "prepared.npz")
    manifest = {
        "signature": signature,
        "config": effective,
        "data": b.metadata,
        "feature_names": b.feature_names,
        "n_eval": len(evaluation),
        "n_calibration": len(pool),
        "n_source": len(b.y_source),
        "n_target": len(b.y_target),
        "preparation_seconds": time.perf_counter() - start,
        "revision": subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=REPO_ROOT, text=True
        ).strip(),
        "code_hash": code_fingerprint(),
        "source_target_locus_overlap": len(set(b.loci_source) & set(b.loci_target)),
        "eval_calibration_locus_overlap": len(
            set(b.loci_target[pool]) & set(b.loci_target[evaluation])
        ),
    }
    save_json(manifest_path, manifest)
    return manifest


def contexts_for(d, builder, evaluation, probes):
    contexts, labels = [], []
    for row in evaluation:
        ids = builder.source_indices(d["ranks"][row], d["ranks"][probes], len(probes))
        x, y = builder.arrays(ids, d["xt"][probes], d["yt"][probes])
        contexts.append(x)
        labels.append(y)
    return contexts, labels


def compare(a, b):
    a, b = np.asarray(a), np.asarray(b)
    error = float(np.max(abs(a - b)))
    return {"max_abs_error": error, "passed": bool(np.allclose(a, b, atol=2e-3, rtol=5e-3))}


def profile(config, output, device, candidates):
    import torch

    d = dict(np.load(output / "prepared.npz", allow_pickle=False))
    builder = PolicyContextBuilder(d["xs"], d["ys"], context_size=config["context_size"])
    count = min(max(candidates), len(d["evaluation"]))
    rows = d["evaluation"][:count]
    probes = d["orders"][0][:8]
    xs, ys = contexts_for(d, builder, rows, probes)
    queries = d["xt"][rows]
    model = create_pair_model(
        device,
        config["context_size"],
        config["model_path"],
        config["n_estimators"],
        config["model_seed"],
        config.get("inference_precision", "auto"),
    )
    model.predict_pairs(xs[:1], ys[:1], queries[:1])
    records, reference = [], None
    for size in candidates:
        torch.cuda.empty_cache()
        torch.cuda.reset_peak_memory_stats(device)
        start = time.perf_counter()
        predictions, forwards, pre, forward = [], 0, 0.0, 0.0
        try:
            for j in range(0, count, size):
                r = model.predict_pairs(xs[j : j + size], ys[j : j + size], queries[j : j + size])
                predictions.extend(r.predictions)
                forwards += r.model_forward_count
                pre += r.preprocessing_seconds
                forward += r.forward_seconds
            torch.cuda.synchronize(device)
            elapsed = time.perf_counter() - start
            predictions = np.array(predictions)
            if reference is None:
                reference = predictions
            item = {
                "batch_size": size,
                "seconds": elapsed,
                "pairs_per_second": count / elapsed,
                "forward_count": forwards,
                "preprocessing_seconds": pre,
                "forward_seconds": forward,
                "peak_gb": torch.cuda.max_memory_allocated(device) / 2**30,
                "equivalence": compare(reference, predictions),
            }
        except torch.OutOfMemoryError as exc:
            item = {"batch_size": size, "error": str(exc), "equivalence": {"passed": False}}
            torch.cuda.empty_cache()
        records.append(item)
        log.info("PROFILE %s", item)
        save_json(
            output / f"profile_{device.replace(':', '_')}.json",
            {"device": device, "records": records},
        )
    np.save(output / f"profile_reference_{device.replace(chr(58), chr(95))}.npy", reference)
    # Compare the direct pair path to the original sklearn fit/predict API.
    official = create_pair_model(
        device,
        config["context_size"],
        config["model_path"],
        config["n_estimators"],
        config["model_seed"],
        config.get("inference_precision", "auto"),
        fast_numeric=False,
    )
    official.estimator.fit(xs[0], ys[0])
    official.estimator.predict(queries[:1])
    scalar = []
    start = time.perf_counter()
    for j in range(min(4, count)):
        official.estimator.fit(xs[j], ys[j])
        scalar.append(float(official.estimator.predict(queries[j : j + 1])[0]))
    scalar_seconds = time.perf_counter() - start
    official.release()
    scalar_equivalence = compare(reference[: len(scalar)], scalar)
    reversed_result = model.predict_pairs(
        xs[:4][::-1], ys[:4][::-1], queries[:4][::-1]
    ).predictions[::-1]
    order_equivalence = compare(reference[: len(reversed_result)], reversed_result)
    passing = [r for r in records if r["equivalence"]["passed"] and r.get("peak_gb", 100) < 28]
    if not passing or not scalar_equivalence["passed"] or not order_equivalence["passed"]:
        raise RuntimeError(
            f"Batch equivalence failed: scalar={scalar_equivalence}, order={order_equivalence}"
        )
    best = max(passing, key=lambda r: r["pairs_per_second"])
    result = {
        "device": device,
        "n_pairs": count,
        "records": records,
        "precision": config.get("inference_precision", "auto"),
        "n_estimators": config["n_estimators"],
        "selected_batch_size": best["batch_size"],
        "scalar_seconds": scalar_seconds,
        "scalar_pairs_per_second": len(scalar) / scalar_seconds,
        "scalar_equivalence": scalar_equivalence,
        "order_equivalence": order_equivalence,
        "speedup_vs_scalar": best["pairs_per_second"] * scalar_seconds / len(scalar),
    }
    save_json(output / f"profile_{device.replace(':', '_')}.json", result)
    log.info("SELECTED %s", result)
    model.release()
    return result


def infer_policy(model, d, builder, evaluation, probes, batch_size, checkpoint, dry_run=False):
    prediction = np.full(len(evaluation), np.nan, dtype=np.float32)
    if checkpoint.exists():
        prediction = np.load(checkpoint)
        if prediction.shape != (len(evaluation),):
            raise ValueError("Prediction checkpoint has a different evaluation shape")
    todo = np.flatnonzero(~np.isfinite(prediction))
    start = time.perf_counter()
    stats = {
        "pairs": 0,
        "forward_count": 0,
        "preprocessing_seconds": 0.0,
        "forward_seconds": 0.0,
        "assembly_seconds": 0.0,
        "batch_size": batch_size,
        "resumed_pairs": int(np.isfinite(prediction).sum()),
    }
    last_log = time.perf_counter()
    for offset in range(0, len(todo), batch_size):
        positions = todo[offset : offset + batch_size]
        rows = evaluation[positions]
        t = time.perf_counter()
        xs, ys = contexts_for(d, builder, rows, probes)
        stats["assembly_seconds"] += time.perf_counter() - t
        if dry_run:
            pred = []
            for x, y, q in zip(xs, ys, d["xt"][rows]):
                model.fit(x, y)
                pred.append(model.predict(q[None])[0])
        else:
            r = model.predict_pairs(xs, ys, d["xt"][rows])
            pred = r.predictions
            stats["forward_count"] += r.model_forward_count
            stats["preprocessing_seconds"] += r.preprocessing_seconds
            stats["forward_seconds"] += r.forward_seconds
        prediction[positions] = pred
        stats["pairs"] += len(positions)
        # Small atomic prediction checkpoints; completed pairs survive interruption.
        tmp = checkpoint.with_suffix(".tmp.npy")
        np.save(tmp, prediction)
        tmp.replace(checkpoint)
        if time.perf_counter() - last_log > 30:
            log.info(
                "%s %d/%d %.2f pairs/s",
                checkpoint.stem,
                np.isfinite(prediction).sum(),
                len(prediction),
                stats["pairs"] / (time.perf_counter() - start),
            )
            last_log = time.perf_counter()
    stats["seconds"] = time.perf_counter() - start
    return prediction, stats


def run_seed(
    config, output, device, seed, batch_size, dry_run=False, shard_index=None, num_shards=3
):
    import torch

    torch.set_num_threads(2)
    folder = output / f"seed_{seed}"
    if shard_index is not None:
        folder = folder / f"shard_{shard_index}"
    folder.mkdir(parents=True, exist_ok=True)
    code_hash = code_fingerprint()
    manifest = json.loads((output / "manifest.json").read_text())
    if manifest["code_hash"] != code_hash:
        raise ValueError("Code changed after data preparation; create a new run directory")
    runtime = {
        "code_hash": code_hash,
        "config": config,
        "shard_index": shard_index,
        "num_shards": num_shards,
    }
    runtime_path = folder / "runtime.json"
    if runtime_path.exists() and json.loads(runtime_path.read_text()) != runtime:
        raise ValueError("Worker code/config changed; use a new output directory")
    save_json(runtime_path, runtime)
    if (folder / "complete.json").exists():
        log.info("Seed %d already complete", seed)
        return
    d = dict(np.load(output / "prepared.npz", allow_pickle=False))
    rows = d["evaluation"]
    if shard_index is not None:
        rows = np.array_split(rows, num_shards)[shard_index]
    order = d["orders"][config["seeds"].index(seed)]
    model = (
        MockTabPFNSurrogate(config["model_seed"])
        if dry_run
        else create_pair_model(
            device,
            config["context_size"],
            config["model_path"],
            config["n_estimators"],
            config["model_seed"],
            config.get("inference_precision", "auto"),
        )
    )
    builder = PolicyContextBuilder(d["xs"], d["ys"], context_size=config["context_size"])
    ridge, mlp = RidgeAdapterBaseline(seed), MLPFineTuneBaseline(seed)
    ridge.fit_source(d["xs"], d["ys"])
    mlp.fit_source(d["xs"], d["ys"])
    records, timings = [], []
    for k in config["shots"]:
        start = time.perf_counter()
        probes = order[:k]
        xp, yp = d["xt"][probes], d["yt"][probes]
        predictions = {
            "ridge_adapter": ridge.fit_adapter_and_predict(xp, yp, d["xt"][rows]),
            "mlp_finetune": mlp.finetune_and_predict(xp, yp, d["xt"][rows]),
        }
        # k=0 is deterministic and evaluated once using the fixed model seed.
        if k or seed == config["seeds"][0]:
            pred, timing = infer_policy(
                model, d, builder, rows, probes, batch_size, folder / f"policy_k{k}.npy", dry_run
            )
            predictions["in_context_policy" if k else "zero_shot_source"] = pred
            timings.append({"k": k, **timing})
        if k:
            if dry_run:
                m = MockTabPFNSurrogate(seed)
                m.fit(xp, yp)
                target_pred = m.predict(d["xt"][rows])
            else:
                # All queries share these k shots: reuse their preprocessing in query sets.
                old_budget = model.context_budget
                model.context_budget = k
                try:
                    target_pred = np.concatenate(
                        [
                            model.predict_query_sets(
                                [xp], [yp], d["xt"][rows[j : j + 256]][None]
                            ).predictions[0]
                            for j in range(0, len(rows), 256)
                        ]
                    )
                finally:
                    model.context_budget = old_budget
            predictions["target_only"] = target_pred
        frame = pd.DataFrame(
            {
                "eval_index": rows,
                "observation_id": d["target_ids"][rows],
                "target_locus_id": d["target_loci"][rows],
                "y_true": d["yt"][rows],
                "k": k,
                "seed": seed,
                **predictions,
            }
        )
        frame.to_parquet(folder / f"predictions_k{k}.parquet", index=False)
        for method, pred in predictions.items():
            records.append(
                {
                    "method": method,
                    "k": k,
                    "seed": seed,
                    "n_eval": len(rows),
                    **compute_metrics(d["yt"][rows], pred),
                }
            )
        pd.DataFrame(records).to_csv(folder / "metrics.csv", index=False)
        save_json(folder / "timings.json", timings)
        log.info("Seed %d k=%d completed in %.1fs", seed, k, time.perf_counter() - start)
    if not dry_run:
        model.release()
    save_json(
        folder / "complete.json",
        {"seed": seed, "device": device, "shots": config["shots"], "n_eval": len(rows)},
    )


def collect(config, output):
    all_records, sample_frames = [], []
    for seed in config["seeds"]:
        folder = output / f"seed_{seed}"
        folders = (
            [folder]
            if (folder / "complete.json").exists()
            else [folder / f"shard_{i}" for i in range(len(config["gpu"]["devices"]))]
        )
        if not all((f / "complete.json").exists() for f in folders):
            raise RuntimeError(f"Seed {seed} has incomplete workers")
        for k in config["shots"]:
            frame = pd.concat(
                [pd.read_parquet(f / f"predictions_k{k}.parquet") for f in folders],
                ignore_index=True,
            ).sort_values("eval_index")
            expected = np.load(output / "prepared.npz")["evaluation"]
            if not np.array_equal(frame.eval_index.to_numpy(), expected):
                raise ValueError("Shards do not cover the fixed evaluation set exactly once")
            for method in (
                "zero_shot_source",
                "in_context_policy",
                "ridge_adapter",
                "mlp_finetune",
                "target_only",
            ):
                if method in frame:
                    all_records.append(
                        {
                            "method": method,
                            "k": k,
                            "seed": seed,
                            "n_eval": len(frame),
                            **compute_metrics(frame.y_true.to_numpy(), frame[method].to_numpy()),
                        }
                    )
            if seed == config["seeds"][0]:
                sample_frames.append(frame)
    frame = pd.DataFrame(all_records)
    frame.to_csv(output / "calibration_metrics.csv", index=False)
    samples = pd.concat(sample_frames, ignore_index=True)
    samples["pred_in_context"] = samples.get(
        "in_context_policy", pd.Series(np.nan, index=samples.index)
    ).fillna(samples.get("zero_shot_source", pd.Series(np.nan, index=samples.index)))
    samples = samples.rename(columns={"ridge_adapter": "pred_ridge", "mlp_finetune": "pred_mlp"})
    samples.to_parquet(output / "predictions_sample.parquet", index=False)
    from tfm_pe.experiments.cross_literature_calibration.summarize import generate_report

    reports = output / "reports"
    reports.mkdir(exist_ok=True)
    generate_report(frame, reports / "CALIBRATION_REPORT.md", reports / "summary.json")
    from tfm_pe.experiments.cross_literature_calibration.visualize import (
        plot_scatter_comparison,
        plot_shot_saturation_curve,
    )

    plot_scatter_comparison(samples, reports / "Fig_scatter_calibration_comparison.png")
    plot_shot_saturation_curve(frame, reports / "Fig_shot_saturation_curve.png")
    save_json(output / "complete.json", {"seeds": config["seeds"], "records": len(frame)})


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", type=Path, default=HERE / "configs/default.json")
    p.add_argument("--output-dir", type=Path, default=HERE / "results/batched_v2")
    p.add_argument(
        "--stage", choices=["prepare", "profile", "run", "collect", "all"], default="all"
    )
    p.add_argument("--device", default="cuda:3")
    p.add_argument("--seed", type=int)
    p.add_argument("--shard-index", type=int, choices=list(range(7)))
    p.add_argument("--batch-size", type=int, default=8)
    p.add_argument("--candidates", type=int, nargs="+", default=[1, 2, 4, 8, 16])
    p.add_argument("--eval-limit", type=int, default=0)
    p.add_argument("--dry-run", action="store_true")
    a = p.parse_args()
    if os.environ.get("CUDA_VISIBLE_DEVICES"):
        raise ValueError("Unset CUDA_VISIBLE_DEVICES: device arguments use physical GPU indices")
    config = json.loads(a.config.read_text())
    if a.dry_run:
        config = {**config, "shots": [0, 4, 8], "seeds": [42]}
    if a.stage in ("prepare", "all"):
        prepare(config, a.output_dir, a.device, a.dry_run, a.eval_limit)
    if a.stage == "profile":
        profile(config, a.output_dir, a.device, a.candidates)
    if a.stage in ("run", "all"):
        saved = json.loads((a.output_dir / "manifest.json").read_text())["config"]
        if any(saved.get(k) != v for k, v in config.items()):
            raise ValueError("Prepared data/config mismatch")
        for seed in [a.seed] if a.seed is not None else config["seeds"]:
            run_seed(config, a.output_dir, a.device, seed, a.batch_size, a.dry_run, a.shard_index,
                num_shards=len(config["gpu"]["devices"]))
    if a.stage in ("collect", "all"):
        collect(config, a.output_dir)


if __name__ == "__main__":
    main()
