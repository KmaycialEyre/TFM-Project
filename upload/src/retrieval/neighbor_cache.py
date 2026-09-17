"""Exact chunked GPU kNN used by PolicyContext."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Self

import numpy as np
import torch


class ExactGpuKnnIndex:
    """Keep a read-only exact-kNN source matrix resident on one GPU."""

    def __init__(self, source: np.ndarray, *, device: str) -> None:
        source_values = np.asarray(source, dtype=np.float32)
        if source_values.ndim != 2 or len(source_values) == 0:
            raise ValueError("kNN source matrix must be finite and non-empty")
        if not np.isfinite(source_values).all():
            raise ValueError("kNN source matrix contains non-finite values")
        selected_device = torch.device(device)
        if selected_device.type != "cuda" or selected_device.index is None or selected_device.index < 0:
            raise ValueError(
                f"PolicyContext kNN requires an explicit visible CUDA device, found {device}"
            )
        self.device = selected_device
        self.rows = int(source_values.shape[0])
        self.features = int(source_values.shape[1])
        # ``source_values`` is commonly a read-only mmap.  Constructing the CUDA
        # tensor directly avoids retaining non-writable NumPy storage.
        self.source = torch.tensor(
            source_values,
            dtype=torch.float32,
            device=selected_device,
        )
        self.source_norm = torch.square(self.source).sum(dim=1)
        self.closed = False

    def query(
        self,
        queries: np.ndarray,
        *,
        neighbors: int,
        query_batch_size: int = 64,
    ) -> tuple[np.ndarray, np.ndarray]:
        if self.closed:
            raise RuntimeError("cannot query a closed GPU kNN index")
        query_values = np.asarray(queries, dtype=np.float32)
        if query_values.ndim != 2 or query_values.shape[1] != self.features:
            raise ValueError("source and query feature widths differ")
        if not np.isfinite(query_values).all():
            raise ValueError("kNN query matrix contains non-finite values")
        k = min(max(int(neighbors), 1), self.rows)
        all_indices: list[np.ndarray] = []
        all_distances: list[np.ndarray] = []
        with torch.inference_mode():
            for start in range(0, len(query_values), int(query_batch_size)):
                query = torch.as_tensor(
                    query_values[start : start + int(query_batch_size)],
                    dtype=torch.float32,
                    device=self.device,
                )
                distance = (
                    torch.square(query).sum(dim=1, keepdim=True)
                    + self.source_norm.unsqueeze(0)
                    - 2.0 * query @ self.source.T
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
        indices = np.concatenate(all_indices, axis=0)
        distances = np.concatenate(all_distances, axis=0)
        # CUDA top-k does not promise an index order for exact distance ties.
        for row in range(len(indices)):
            order = np.lexsort((indices[row], distances[row]))
            indices[row] = indices[row, order]
            distances[row] = distances[row, order]
        return indices, distances

    def close(self) -> None:
        if self.closed:
            return
        self.closed = True
        del self.source, self.source_norm
        torch.cuda.empty_cache()

    def __enter__(self) -> Self:
        return self

    def __exit__(self, *_args: object) -> None:
        self.close()


def exact_gpu_knn(
    source: np.ndarray,
    queries: np.ndarray,
    *,
    neighbors: int,
    device: str,
    query_batch_size: int = 64,
) -> tuple[np.ndarray, np.ndarray]:
    with ExactGpuKnnIndex(source, device=device) as index:
        return index.query(
            queries,
            neighbors=neighbors,
            query_batch_size=query_batch_size,
        )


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
