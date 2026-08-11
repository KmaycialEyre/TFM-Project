"""Exact chunked GPU kNN used by PolicyContext."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import numpy as np
import torch


def exact_gpu_knn(
    source: np.ndarray,
    queries: np.ndarray,
    *,
    neighbors: int,
    device: str,
    query_batch_size: int = 64,
) -> tuple[np.ndarray, np.ndarray]:
    source_values = np.asarray(source, dtype=np.float32)
    query_values = np.asarray(queries, dtype=np.float32)
    if source_values.ndim != 2 or query_values.ndim != 2:
        raise ValueError("kNN matrices must be two-dimensional")
    if source_values.shape[1] != query_values.shape[1]:
        raise ValueError("source and query feature widths differ")
    if not np.isfinite(source_values).all() or not np.isfinite(query_values).all():
        raise ValueError("kNN matrices contain non-finite values")
    k = min(max(int(neighbors), 1), len(source_values))
    selected_device = torch.device(device)
    if selected_device.type != "cuda" or selected_device.index not in {4, 5}:
        raise ValueError(f"PolicyContext kNN must use physical GPU 4 or 5, found {device}")
    source_tensor = torch.from_numpy(source_values).to(selected_device)
    source_norm = torch.square(source_tensor).sum(dim=1)
    all_indices: list[np.ndarray] = []
    all_distances: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, len(query_values), int(query_batch_size)):
            query = torch.from_numpy(query_values[start : start + int(query_batch_size)]).to(
                selected_device
            )
            distance = (
                torch.square(query).sum(dim=1, keepdim=True)
                + source_norm.unsqueeze(0)
                - 2.0 * query @ source_tensor.T
            ).clamp_min_(0.0)
            values, indices = torch.topk(distance, k=k, dim=1, largest=False, sorted=True)
            all_indices.append(indices.cpu().numpy().astype(np.int32, copy=False))
            all_distances.append(values.cpu().numpy().astype(np.float32, copy=False))
    del source_tensor, source_norm
    torch.cuda.empty_cache()
    indices = np.concatenate(all_indices, axis=0)
    distances = np.concatenate(all_distances, axis=0)
    for row in range(len(indices)):
        order = np.lexsort((indices[row], distances[row]))
        indices[row] = indices[row, order]
        distances[row] = distances[row, order]
    return indices, distances


def atomic_npz(path: str | Path, **arrays: Any) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp.npz")
    try:
        np.savez_compressed(temporary, **arrays)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()
