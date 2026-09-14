from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from .backends import FittedBackend, fit_backend
from .metrics import mae_safe
from .reliability import (
    ReliabilityReport,
    affine_calibration,
    apply_affine,
    reliability_from_shots,
)
from .selection import SelectedContext, select_context


ABLATIONS = (
    "target_only",
    "similarity_only",
    "source_count_only",
    "scale_calibration",
    "conflict_info",
    "full",
)


@dataclass
class MethodPrediction:
    y_hat: np.ndarray
    uncertainty: np.ndarray | None
    method: str
    backend: str
    backend_class: str
    selection: SelectedContext | None
    reliability: ReliabilityReport | None
    target_only_available: bool
    audit: dict[str, Any] = field(default_factory=dict)


def _fit_or_none(name: str, x: np.ndarray, y: np.ndarray, seed: int) -> FittedBackend | None:
    if len(x) == 0:
        return None
    return fit_backend(name, x, y, seed=seed, allow_tabpfn=False)


def predict_method(
    *,
    source_x: np.ndarray,
    source_y: np.ndarray,
    shot_x: np.ndarray,
    shot_y: np.ndarray,
    query_x: np.ndarray,
    method: str,
    budget: int,
    seed: int,
    backend: str = "extratrees",
    source_pool_n: int | None = None,
) -> MethodPrediction:
    method = str(method)
    if method not in ABLATIONS:
        raise ValueError(f"unknown method {method}; expected one of {ABLATIONS}")

    k = int(len(shot_y))
    if method == "target_only" and k == 0:
        return MethodPrediction(
            y_hat=np.full(len(query_x), np.nan),
            uncertainty=None,
            method=method,
            backend=backend,
            backend_class="engineering_not_tabpfn3",
            selection=None,
            reliability=None,
            target_only_available=False,
            audit={"status": "n_a", "reason": "k=0_target_only_unavailable"},
        )

    selection_name = {
        "target_only": "target_only",
        "similarity_only": "policy_like",
        "source_count_only": "random",
        "scale_calibration": "random",
        "conflict_info": "policy_like",
        "full": "conflict_aware",
    }[method]

    pool_x, pool_y = source_x, source_y
    if source_pool_n is not None and source_pool_n < len(source_x):
        rng = np.random.default_rng(int(seed) + 17)
        take = rng.choice(len(source_x), size=int(source_pool_n), replace=False)
        take.sort()
        pool_x, pool_y = source_x[take], source_y[take]

    selected = select_context(
        pool_x,
        pool_y,
        shot_x,
        query_x,
        budget=int(budget),
        method=selection_name,
        seed=seed,
    )
    ctx_x = np.concatenate([pool_x[selected.source_index], shot_x], axis=0) if k else pool_x[selected.source_index]
    ctx_y = np.concatenate([pool_y[selected.source_index], shot_y], axis=0) if k else pool_y[selected.source_index]

    source_only = _fit_or_none(backend, pool_x[selected.source_index], pool_y[selected.source_index], seed) if len(selected.source_index) else None
    target_only = _fit_or_none(backend, shot_x, shot_y, seed + 1) if k >= 2 else None
    mixed = _fit_or_none(backend, ctx_x, ctx_y, seed + 2) if len(ctx_x) else None

    shot_pred_source = (
        source_only.predict(shot_x) if source_only is not None and k else np.full(k, np.nan)
    )
    query_pred_source = (
        source_only.predict(query_x) if source_only is not None else np.full(len(query_x), np.nan)
    )
    query_pred_target = (
        target_only.predict(query_x) if target_only is not None else np.full(len(query_x), np.nan)
    )
    query_pred_mixed = mixed.predict(query_x) if mixed is not None else query_pred_source

    report = reliability_from_shots(
        source_x=pool_x[selected.source_index] if len(selected.source_index) else pool_x[:0],
        shot_x=shot_x,
        shot_y=shot_y,
        shot_pred_source=shot_pred_source,
        query_x=query_x,
        n_source=int(len(selected.source_index)),
    )

    slope, intercept = 1.0, 0.0
    if method in {"scale_calibration", "full"} and k >= 2 and np.isfinite(shot_pred_source).sum() >= 2:
        slope, intercept = affine_calibration(shot_pred_source, shot_y)
    calibrated = apply_affine(query_pred_source, slope, intercept)

    if method == "target_only":
        y_hat = query_pred_target
        fallback = "target_only"
    elif method == "similarity_only":
        y_hat = query_pred_mixed
        fallback = "mixed_context"
    elif method == "source_count_only":
        y_hat = query_pred_mixed
        fallback = "random_source_plus_shots"
    elif method == "scale_calibration":
        y_hat = calibrated if k >= 2 else query_pred_mixed
        fallback = "affine_on_source"
    elif method == "conflict_info":
        if report.fallback == "target_only" and target_only is not None:
            y_hat = query_pred_target
            fallback = "target_only"
        elif k == 0:
            y_hat = query_pred_source
            fallback = report.fallback
        else:
            y_hat = report.weight * query_pred_mixed + (1.0 - report.weight) * np.where(
                np.isfinite(query_pred_target), query_pred_target, query_pred_mixed
            )
            fallback = "blend_no_affine"
    else:  # full
        if k == 0:
            y_hat = query_pred_source
            fallback = "source_only_k0"
        elif k == 1:
            y_hat = (1.0 - report.weight) * query_pred_source + report.weight * float(shot_y[0])
            fallback = "k1_shrink"
        elif report.fallback == "target_only" and target_only is not None:
            y_hat = query_pred_target
            fallback = "target_only"
        else:
            tgt = np.where(np.isfinite(query_pred_target), query_pred_target, calibrated)
            y_hat = report.weight * calibrated + (1.0 - report.weight) * tgt
            fallback = "calibrated_blend"

    uncertainty = None
    if mixed is not None:
        _, uncertainty = mixed.predict_with_uncertainty(query_x)

    return MethodPrediction(
        y_hat=np.asarray(y_hat, dtype=float),
        uncertainty=uncertainty,
        method=method,
        backend=backend,
        backend_class="engineering_not_tabpfn3",
        selection=selected,
        reliability=report,
        target_only_available=target_only is not None,
        audit={
            "fallback": fallback,
            "affine_slope": slope,
            "affine_intercept": intercept,
            "shot_source_mae": mae_safe(shot_y, shot_pred_source) if k else float("nan"),
            "budget": int(budget),
            "k": k,
            "N_pool": int(len(pool_x)),
            "source_selected": int(len(selected.source_index)),
            "includes_all_target_shots": selected.includes_all_target_shots,
        },
    )
