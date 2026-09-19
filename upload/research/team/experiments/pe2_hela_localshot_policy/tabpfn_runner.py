"""Authorized high-throughput TabPFN3 runner for independent contexts."""

from __future__ import annotations

import gc
import sys
import time
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

import numpy as np
import torch

EXPERIMENTS_ROOT = Path(__file__).resolve().parents[1]
CROSS_CELL_ROOT = EXPERIMENTS_ROOT / "hek293t_cross_cell_adaptation"
if str(CROSS_CELL_ROOT) not in sys.path:
    sys.path.insert(0, str(CROSS_CELL_ROOT))

from tfm.tabpfn3_batch import (  # noqa: E402
    PairBatchPrediction,
    TabPFN3ContextBatchRegressor,
)


class AuthorizedGpuContextBatchRegressor(TabPFN3ContextBatchRegressor):
    """Use the audited independent-context implementation on GPUs 0-3."""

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
            raise ValueError(f"run is restricted to user-authorized GPUs 0-3: {device}")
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


ContextBuilder = Callable[[int], tuple[np.ndarray, np.ndarray, dict[str, Any]]]


def predict_items_with_oom_backoff(
    model: AuthorizedGpuContextBatchRegressor,
    *,
    item_indices: Sequence[int] | np.ndarray,
    query_features: np.ndarray,
    build_context: ContextBuilder,
    model_seed: int,
    batch_limit: int,
    device: str,
    progress_callback: Callable[[int, int], None] | None = None,
) -> tuple[np.ndarray, list[dict[str, Any]], dict[str, Any]]:
    items = np.asarray(item_indices, dtype=np.int64).reshape(-1)
    queries = np.asarray(query_features, dtype=np.float32)
    if len(items) == 0:
        raise ValueError("at least one item is required")
    if queries.ndim != 2:
        raise ValueError("query feature matrix must be two-dimensional")
    predictions = np.empty(len(items), dtype=np.float32)
    audits: list[dict[str, Any]] = []
    preprocessing_seconds = 0.0
    forward_seconds = 0.0
    model_forward_count = 0
    actual_batch_sizes: list[int] = []
    cursor = 0
    current_limit = min(max(1, int(batch_limit)), len(items))
    selected_device = torch.device(device)
    torch.cuda.set_device(selected_device)
    torch.cuda.reset_peak_memory_stats(selected_device)
    started = time.perf_counter()
    last_result: PairBatchPrediction | None = None
    while cursor < len(items):
        size = min(current_limit, len(items) - cursor)
        batch_items = items[cursor : cursor + size]
        contexts: list[np.ndarray] = []
        labels: list[np.ndarray] = []
        pending_audits: list[dict[str, Any]] = []
        for item in batch_items:
            context_x, context_y, audit = build_context(int(item))
            contexts.append(context_x)
            labels.append(context_y)
            pending_audits.append(audit)
        try:
            result = model.predict_pairs(
                contexts,
                labels,
                queries[batch_items],
                model_seeds=[int(model_seed)] * size,
            )
        except torch.cuda.OutOfMemoryError:
            del contexts, labels, pending_audits
            torch.cuda.empty_cache()
            gc.collect()
            if size == 1:
                raise
            current_limit = max(1, size // 2)
            continue
        predictions[cursor : cursor + size] = result.predictions
        audits.extend(pending_audits)
        preprocessing_seconds += float(result.preprocessing_seconds)
        forward_seconds += float(result.forward_seconds)
        model_forward_count += int(result.model_forward_count)
        actual_batch_sizes.append(size)
        cursor += size
        last_result = result
        if progress_callback is not None:
            progress_callback(cursor, len(items))
    torch.cuda.synchronize(selected_device)
    if last_result is None or not np.isfinite(predictions).all():
        raise RuntimeError("TabPFN prediction batch did not complete cleanly")
    metrics = {
        "elapsed_seconds": time.perf_counter() - started,
        "preprocessing_seconds": preprocessing_seconds,
        "forward_seconds": forward_seconds,
        "model_forward_count": model_forward_count,
        "actual_batch_sizes": actual_batch_sizes,
        "final_batch_limit": current_limit,
        "peak_memory_allocated_bytes": int(
            torch.cuda.max_memory_allocated(selected_device)
        ),
        "peak_memory_reserved_bytes": int(torch.cuda.max_memory_reserved(selected_device)),
        "tabpfn_version": last_result.tabpfn_version,
    }
    return predictions, audits, metrics
