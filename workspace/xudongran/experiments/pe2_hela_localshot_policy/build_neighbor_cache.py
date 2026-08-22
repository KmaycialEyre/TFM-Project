"""Build a GPU shard of reusable HeLa-to-HeLa and HeLa-to-HEK caches."""

from __future__ import annotations

import argparse
import gc
import json
import os
import time
from pathlib import Path
from typing import Any

import numpy as np
import torch

from localshot_policy import LocalShotPolicyConfig, policy_signature


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", required=True, type=Path)
    parser.add_argument("--source-scaled", required=True, type=Path)
    parser.add_argument("--device", required=True)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--stop", required=True, type=int)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--query-batch-size", default=64, type=int)
    return parser.parse_args()


def exact_gpu_knn(
    source: np.ndarray,
    queries: np.ndarray,
    *,
    neighbors: int,
    device: str,
    query_batch_size: int,
) -> tuple[np.ndarray, np.ndarray, dict[str, Any]]:
    selected = torch.device(device)
    if selected.type != "cuda" or selected.index not in {0, 1, 2, 3}:
        raise ValueError(f"cache build is restricted to user-authorized GPUs 0-3: {device}")
    source_values = np.asarray(source, dtype=np.float32)
    query_values = np.asarray(queries, dtype=np.float32)
    if source_values.ndim != 2 or query_values.ndim != 2:
        raise ValueError("kNN matrices must be two-dimensional")
    if source_values.shape[1] != query_values.shape[1]:
        raise ValueError("kNN source/query feature widths differ")
    k = min(max(int(neighbors), 1), len(source_values))
    started = time.perf_counter()
    torch.cuda.set_device(selected)
    torch.cuda.reset_peak_memory_stats(selected)
    source_tensor = torch.tensor(source_values, dtype=torch.float32, device=selected)
    source_norm = torch.square(source_tensor).sum(dim=1)
    all_indices: list[np.ndarray] = []
    all_distances: list[np.ndarray] = []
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
        "rows": len(query_values),
        "neighbors": k,
        "elapsed_seconds": time.perf_counter() - started,
        "peak_memory_allocated_bytes": int(torch.cuda.max_memory_allocated(selected)),
        "peak_memory_reserved_bytes": int(torch.cuda.max_memory_reserved(selected)),
    }
    del source_tensor, source_norm
    torch.cuda.empty_cache()
    gc.collect()
    return indices, distances, metrics


def atomic_npz(path: Path, **arrays: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp.npz")
    try:
        np.savez_compressed(temporary, **arrays)
        os.replace(temporary, path)
    finally:
        if temporary.exists():
            temporary.unlink()


def main() -> int:
    args = parse_args()
    config = LocalShotPolicyConfig()
    hela_x = np.load(args.assets_dir / "hela_scaled.npy", mmap_mode="r")
    hela_joint = np.load(args.assets_dir / "hela_joint_scaled.npy", mmap_mode="r")
    source_x = np.load(args.source_scaled, mmap_mode="r")
    source_y = np.load(args.assets_dir / "source_labels.npy", mmap_mode="r")
    if not 0 <= args.start < args.stop <= len(hela_x):
        raise ValueError("invalid HeLa shard boundaries")

    label_mean = float(source_y.mean())
    label_scale = max(float(source_y.std()), 1e-8)
    source_joint = np.concatenate(
        [
            np.asarray(source_x, dtype=np.float32),
            config.label_weight * ((source_y - label_mean) / label_scale)[:, None],
        ],
        axis=1,
    ).astype(np.float32, copy=False)
    shard = slice(args.start, args.stop)

    hela_neighbors, hela_distances, hela_metrics = exact_gpu_knn(
        hela_x,
        hela_x[shard],
        neighbors=config.hela_neighbor_depth,
        device=args.device,
        query_batch_size=args.query_batch_size,
    )
    query_neighbors, query_distances, query_metrics = exact_gpu_knn(
        source_x,
        hela_x[shard],
        neighbors=config.source_neighbor_depth,
        device=args.device,
        query_batch_size=args.query_batch_size,
    )
    joint_neighbors, joint_distances, joint_metrics = exact_gpu_knn(
        source_joint,
        hela_joint[shard],
        neighbors=config.source_neighbor_depth,
        device=args.device,
        query_batch_size=args.query_batch_size,
    )
    del source_joint
    atomic_npz(
        args.output,
        policy_signature=np.asarray(policy_signature(config)),
        start=np.asarray(args.start, dtype=np.int64),
        stop=np.asarray(args.stop, dtype=np.int64),
        hela_neighbors=hela_neighbors,
        hela_squared_distances=hela_distances,
        query_source_neighbors=query_neighbors,
        query_source_squared_distances=query_distances,
        hela_joint_source_neighbors=joint_neighbors,
        hela_joint_source_squared_distances=joint_distances,
    )
    result = {
        "format": "xudongran.pe2_hela_localshot_neighbor_shard.v1",
        "device": args.device,
        "start": args.start,
        "stop": args.stop,
        "policy_signature": policy_signature(config),
        "hela_knn": hela_metrics,
        "query_source_knn": query_metrics,
        "hela_joint_source_knn": joint_metrics,
        "output": str(args.output),
    }
    print(json.dumps(result, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
