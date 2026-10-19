from __future__ import annotations

import argparse
import gc
import hashlib
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch

from pipeline.features import SourceFeatureTransformer
from tfm.tabpfn3_batch import PairBatchPrediction, TabPFN3ContextBatchRegressor


BASELINE_NAME = "tabpfn3_knn_per_query_ctx1000"
CODE_COMMIT = "38b4a580ca16e150984060bfc1061147819e2e4d"


class AuthorizedGpuContextBatchRegressor(TabPFN3ContextBatchRegressor):
    """Use the audited context-batch implementation on user-authorized GPUs 0-3."""

    def __init__(
        self,
        *,
        model_path: str | Path,
        device: str,
        n_estimators: int,
        random_state: int,
        context_budget: int,
    ) -> None:
        selected = torch.device(device)
        if selected.type != "cuda" or selected.index not in {0, 1, 2, 3}:
            raise ValueError(f"this run is restricted to physical GPUs 0-3, found {device}")
        self.model_path = Path(model_path)
        self.context_budget = int(context_budget)
        if not self.model_path.is_file():
            raise FileNotFoundError(self.model_path)
        from tabpfn import TabPFNRegressor

        self.estimator = TabPFNRegressor(
            model_path=self.model_path,
            device=device,
            n_estimators=int(n_estimators),
            auto_scale_n_estimators=False,
            random_state=int(random_state),
            show_progress_bar=False,
            fit_mode="fit_with_cache",
            memory_saving_mode="auto",
            inference_precision="auto",
            keep_cache_on_device=True,
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-task-row", required=True, type=int)
    parser.add_argument("--device", required=True)
    parser.add_argument("--generation-dir", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--source-scaled", required=True, type=Path)
    parser.add_argument("--source-manifest", required=True, type=Path)
    parser.add_argument("--wide-table", required=True, type=Path)
    parser.add_argument("--transformer", required=True, type=Path)
    parser.add_argument("--model-path", required=True, type=Path)
    parser.add_argument("--neighbors", default=1000, type=int)
    parser.add_argument("--knn-query-batch-size", default=512, type=int)
    parser.add_argument("--pair-batch-size", default=56, type=int)
    parser.add_argument("--model-seed", default=42, type=int)
    parser.add_argument("--limit-candidates", default=0, type=int)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_source_labels(source_manifest: Path, wide_table: Path) -> tuple[np.ndarray, np.ndarray]:
    manifest = pd.read_parquet(source_manifest, columns=["observation_id"])
    if manifest["observation_id"].isna().any() or manifest["observation_id"].duplicated().any():
        raise ValueError("source manifest observation IDs must be unique and non-null")
    wide = pd.read_parquet(
        wide_table,
        columns=["observation_id", "editing_efficiency_fraction"],
    )
    if wide["observation_id"].isna().any() or wide["observation_id"].duplicated().any():
        raise ValueError("wide-table observation IDs must be unique and non-null")
    labels = wide.set_index("observation_id").loc[
        manifest["observation_id"], "editing_efficiency_fraction"
    ].to_numpy(dtype=np.float32)
    if not np.isfinite(labels).all() or ((labels < 0) | (labels > 1)).any():
        raise ValueError("source labels must be finite efficiency fractions in [0, 1]")
    return manifest["observation_id"].astype(str).to_numpy(), labels


def exact_gpu_knn(
    source: np.ndarray,
    queries: np.ndarray,
    *,
    neighbors: int,
    device: str,
    query_batch_size: int,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    selected = torch.device(device)
    source_values = np.asarray(source, dtype=np.float32)
    query_values = np.asarray(queries, dtype=np.float32)
    if source_values.ndim != 2 or query_values.ndim != 2:
        raise ValueError("kNN matrices must be two-dimensional")
    if source_values.shape[1] != query_values.shape[1]:
        raise ValueError("kNN source/query feature widths differ")
    if not np.isfinite(query_values).all():
        raise ValueError("kNN query matrix contains non-finite values")
    k = min(max(int(neighbors), 1), len(source_values))
    started = time.perf_counter()
    source_tensor = torch.tensor(source_values, dtype=torch.float32, device=selected)
    source_norm = torch.square(source_tensor).sum(dim=1)
    all_indices: list[np.ndarray] = []
    all_distances: list[np.ndarray] = []
    torch.cuda.reset_peak_memory_stats(selected)
    with torch.inference_mode():
        for start in range(0, len(query_values), int(query_batch_size)):
            query = torch.as_tensor(
                query_values[start : start + int(query_batch_size)],
                dtype=torch.float32,
                device=selected,
            )
            distance = (
                torch.square(query).sum(dim=1, keepdim=True)
                + source_norm.unsqueeze(0)
                - 2.0 * query @ source_tensor.T
            ).clamp_min_(0.0)
            values, indices = torch.topk(
                distance,
                k=k,
                dim=1,
                largest=False,
                sorted=True,
            )
            all_indices.append(indices.cpu().numpy().astype(np.int32, copy=False))
            all_distances.append(values.cpu().numpy().astype(np.float32, copy=False))
    torch.cuda.synchronize(selected)
    indices = np.concatenate(all_indices, axis=0)
    distances = np.concatenate(all_distances, axis=0)
    for row in range(len(indices)):
        order = np.lexsort((indices[row], distances[row]))
        indices[row] = indices[row, order]
        distances[row] = distances[row, order]
    metrics = {
        "elapsed_seconds": time.perf_counter() - started,
        "peak_memory_allocated_bytes": int(torch.cuda.max_memory_allocated(selected)),
        "peak_memory_reserved_bytes": int(torch.cuda.max_memory_reserved(selected)),
        "query_batch_size": int(query_batch_size),
    }
    del source_tensor, source_norm
    torch.cuda.empty_cache()
    gc.collect()
    return indices, distances, metrics


def predict_with_oom_backoff(
    model: AuthorizedGpuContextBatchRegressor,
    source_x: np.ndarray,
    source_y: np.ndarray,
    source_order_rank: np.ndarray,
    neighbor_indices: np.ndarray,
    queries: np.ndarray,
    *,
    model_seed: int,
    batch_limit: int,
    device: str,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    predictions: list[np.ndarray] = []
    context_indices = np.empty_like(neighbor_indices, dtype=np.int32)
    preprocessing_seconds = 0.0
    forward_seconds = 0.0
    model_forward_count = 0
    actual_batch_sizes: list[int] = []
    cursor = 0
    current_limit = min(max(1, int(batch_limit)), len(queries))
    selected = torch.device(device)
    torch.cuda.reset_peak_memory_stats(selected)
    started = time.perf_counter()
    while cursor < len(queries):
        size = min(current_limit, len(queries) - cursor)
        indices_batch = neighbor_indices[cursor : cursor + size]
        contexts: list[np.ndarray] = []
        labels: list[np.ndarray] = []
        for offset, indices in enumerate(indices_batch):
            order = np.argsort(source_order_rank[indices], kind="stable")
            ordered_indices = indices[order]
            context_indices[cursor + offset] = ordered_indices
            contexts.append(np.asarray(source_x[ordered_indices], dtype=np.float32))
            labels.append(np.asarray(source_y[ordered_indices], dtype=np.float32))
        try:
            result: PairBatchPrediction = model.predict_pairs(
                contexts,
                labels,
                queries[cursor : cursor + size],
                model_seeds=[int(model_seed)] * size,
            )
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            gc.collect()
            if size == 1:
                raise
            current_limit = max(1, size // 2)
            continue
        predictions.append(result.predictions)
        preprocessing_seconds += float(result.preprocessing_seconds)
        forward_seconds += float(result.forward_seconds)
        model_forward_count += int(result.model_forward_count)
        actual_batch_sizes.append(size)
        cursor += size
    torch.cuda.synchronize(selected)
    metrics = {
        "elapsed_seconds": time.perf_counter() - started,
        "preprocessing_seconds": preprocessing_seconds,
        "forward_seconds": forward_seconds,
        "model_forward_count": model_forward_count,
        "actual_batch_sizes": actual_batch_sizes,
        "final_batch_limit": current_limit,
        "peak_memory_allocated_bytes": int(torch.cuda.max_memory_allocated(selected)),
        "peak_memory_reserved_bytes": int(torch.cuda.max_memory_reserved(selected)),
        "tabpfn_version": result.tabpfn_version,
    }
    return np.concatenate(predictions), context_indices, metrics


def add_source_task_row(frame: pd.DataFrame, source_task_row: int) -> pd.DataFrame:
    result = frame.copy()
    if "source_task_row" in result:
        result = result.drop(columns=["source_task_row"])
    result.insert(0, "source_task_row", int(source_task_row))
    return result


def main() -> int:
    args = parse_args()
    if args.neighbors != 1000:
        raise ValueError("the requested baseline is frozen at k=1000")
    if args.output_dir.exists() and any(args.output_dir.iterdir()):
        raise FileExistsError(f"refusing to overwrite non-empty output: {args.output_dir}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    started = time.perf_counter()

    candidates = pd.read_parquet(args.generation_dir / "candidates.parquet")
    features = pd.read_parquet(args.generation_dir / "features.parquet")
    requests = pd.read_parquet(args.generation_dir / "requests.parquet")
    primers = pd.read_parquet(args.generation_dir / "primers.parquet")
    errors = pd.read_parquet(args.generation_dir / "errors.parquet")
    if len(requests) != 1 or requests.iloc[0]["status"] != "ok" or len(errors):
        raise RuntimeError("generation output is not a clean single-task result")
    if candidates["design_id"].isna().any() or candidates["design_id"].duplicated().any():
        raise RuntimeError("candidate design IDs must be unique and non-null")
    if features["design_id"].isna().any() or features["design_id"].duplicated().any():
        raise RuntimeError("feature design IDs must be unique and non-null")
    if set(candidates["design_id"]) != set(features["design_id"]):
        raise RuntimeError("candidate and feature design IDs differ")
    if int(args.limit_candidates) > 0:
        selected_ids = features["design_id"].head(int(args.limit_candidates)).astype(str)
        features = features.loc[features["design_id"].astype(str).isin(selected_ids)].copy()
        candidates = candidates.loc[candidates["design_id"].astype(str).isin(selected_ids)].copy()

    transformer = SourceFeatureTransformer.load(args.transformer)
    query_x = transformer.transform(features)
    source_x = np.load(args.source_scaled, mmap_mode="r")
    source_ids, source_y = load_source_labels(args.source_manifest, args.wide_table)
    if source_x.shape != (len(source_y), query_x.shape[1]):
        raise RuntimeError(
            f"source/query shape mismatch: {source_x.shape}, {query_x.shape}, {source_y.shape}"
        )
    source_lexical_order = np.argsort(source_ids, kind="stable")
    source_order_rank = np.empty(len(source_ids), dtype=np.int64)
    source_order_rank[source_lexical_order] = np.arange(len(source_ids), dtype=np.int64)

    neighbor_indices, neighbor_distances, knn_metrics = exact_gpu_knn(
        source_x,
        query_x,
        neighbors=args.neighbors,
        device=args.device,
        query_batch_size=args.knn_query_batch_size,
    )
    model = AuthorizedGpuContextBatchRegressor(
        model_path=args.model_path,
        device=args.device,
        n_estimators=1,
        random_state=args.model_seed,
        context_budget=args.neighbors,
    )
    try:
        predictions, context_indices, inference_metrics = predict_with_oom_backoff(
            model,
            source_x,
            source_y,
            source_order_rank,
            neighbor_indices,
            query_x,
            model_seed=args.model_seed,
            batch_limit=args.pair_batch_size,
            device=args.device,
        )
    finally:
        model.release()
    if len(predictions) != len(features) or not np.isfinite(predictions).all():
        raise RuntimeError("TabPFN predictions are missing or non-finite")

    score_frame = pd.DataFrame(
        {
            "design_id": features["design_id"].astype(str),
            "predicted_efficiency": predictions.astype(np.float64),
            "knn_nearest_squared_distance": neighbor_distances[:, 0],
            "knn_kth_squared_distance": neighbor_distances[:, -1],
        }
    )
    ranked = candidates.merge(score_frame, on="design_id", how="left", validate="one_to_one")
    ranked = ranked.sort_values(
        ["predicted_efficiency", "design_id"],
        ascending=[False, True],
        kind="mergesort",
    ).reset_index(drop=True)
    ranked.insert(0, "source_task_row", int(args.source_task_row))
    ranked.insert(1, "baseline", BASELINE_NAME)
    ranked["rank"] = np.arange(1, len(ranked) + 1, dtype=np.int64)
    ranked["candidate_count"] = len(ranked)

    np.savez_compressed(
        args.output_dir / "knn_neighbors.npz",
        design_id=features["design_id"].astype(str).to_numpy(dtype="U"),
        neighbor_indices=neighbor_indices,
        neighbor_squared_distances=neighbor_distances,
        context_indices_rowid_order=context_indices,
    )
    ranked.to_parquet(args.output_dir / "ranked_candidates.parquet", index=False)
    ranked.head(10).to_csv(args.output_dir / "top10_candidates.csv", index=False)
    add_source_task_row(requests, args.source_task_row).to_parquet(
        args.output_dir / "requests.parquet", index=False
    )
    add_source_task_row(primers, args.source_task_row).to_parquet(
        args.output_dir / "primers.parquet", index=False
    )

    manifest = {
        "format": "xudongran.tabpfn3_knn_per_query_generator_ranker.v1",
        "baseline": BASELINE_NAME,
        "source_task_row": int(args.source_task_row),
        "device": args.device,
        "code_commit": CODE_COMMIT,
        "candidate_rows": len(candidates),
        "source_rows": len(source_y),
        "context_rows_per_query": int(args.neighbors),
        "retrieval": {
            "metric": "squared_euclidean_on_source_standardized_f1_sequence_v1",
            "query_batch_size": int(args.knn_query_batch_size),
            **knn_metrics,
        },
        "tabpfn": {
            "model_path": str(args.model_path),
            "n_estimators": 1,
            "model_seed": int(args.model_seed),
            "requested_pair_batch_size": int(args.pair_batch_size),
            **inference_metrics,
        },
        "source_files": {
            "generation_dir": str(args.generation_dir),
            "source_scaled": str(args.source_scaled),
            "source_manifest": str(args.source_manifest),
            "wide_table": str(args.wide_table),
            "transformer": str(args.transformer),
        },
        "checksums": {
            "generation_candidates_sha256": sha256(args.generation_dir / "candidates.parquet"),
            "generation_features_sha256": sha256(args.generation_dir / "features.parquet"),
            "source_manifest_sha256": sha256(args.source_manifest),
            "transformer_sha256": sha256(args.transformer),
            "model_sha256": sha256(args.model_path),
        },
        "score_range": {
            "minimum": float(np.min(predictions)),
            "maximum": float(np.max(predictions)),
        },
        "total_elapsed_seconds": time.perf_counter() - started,
        "pid": os.getpid(),
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
