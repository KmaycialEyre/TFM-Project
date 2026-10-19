from __future__ import annotations

from typing import Any

import numpy as np

from .backends import FittedBackend, fit_backend
from .methods import MethodPrediction
from .metrics import mae_safe
from .reliability import (
    affine_calibration,
    apply_affine,
    reliability_from_shots,
    reliability_from_shots_v2,
)
from .selection import select_context
from .selector import select_by_shot_cv


ROUND2_METHODS = (
    "always_source",
    "always_target",
    "fixed_blend",
    "reliability_v1",
    "reliability_v2",
    "risk_compare",
)


def _fit_or_none(name: str, x: np.ndarray, y: np.ndarray, seed: int) -> FittedBackend | None:
    if len(x) == 0:
        return None
    return fit_backend(name, x, y, seed=seed, allow_tabpfn=False)


def predict_method_v2(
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
    mix_weight: float = 0.5,
    min_gap: float = 0.0,
    shot_groups: np.ndarray | None = None,
) -> MethodPrediction:
    """Round-2 methods. Does not change ``predict_method`` (v1).

    Weight polarity is source-weight: y = w * source_like + (1-w) * target_like.
    target-only is N/A for k<2. Uncertainty is set only when mean and std come
    from the same fitted model.
    """

    method = str(method)
    if method not in ROUND2_METHODS:
        raise ValueError(f"unknown round2 method {method}; expected one of {ROUND2_METHODS}")

    k = int(len(shot_y))
    if method == "always_target" and k < 2:
        return MethodPrediction(
            y_hat=np.full(len(query_x), np.nan),
            uncertainty=None,
            method=method,
            backend=backend,
            backend_class="engineering_not_tabpfn3",
            selection=None,
            reliability=None,
            target_only_available=False,
            audit={
                "status": "n_a",
                "reason": "k_lt_2_target_only_unavailable",
                "uncertainty_status": "unavailable",
                "method_version": "v2",
            },
        )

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
        method="policy_like" if method != "always_target" else "target_only",
        seed=seed,
    )
    src_idx = selected.source_index
    source_only = _fit_or_none(backend, pool_x[src_idx], pool_y[src_idx], seed) if len(src_idx) else None
    target_only = _fit_or_none(backend, shot_x, shot_y, seed + 1) if k >= 2 else None

    shot_pred_source = (
        source_only.predict(shot_x) if source_only is not None and k else np.full(k, np.nan)
    )
    query_pred_source = (
        source_only.predict(query_x) if source_only is not None else np.full(len(query_x), np.nan)
    )
    query_pred_target = (
        target_only.predict(query_x) if target_only is not None else np.full(len(query_x), np.nan)
    )

    slope, intercept = 1.0, 0.0
    if k >= 2 and np.isfinite(shot_pred_source).sum() >= 2:
        slope, intercept = affine_calibration(shot_pred_source, shot_y)
    calibrated = apply_affine(query_pred_source, slope, intercept)
    blend = mix_weight * calibrated + (1.0 - mix_weight) * np.where(
        np.isfinite(query_pred_target), query_pred_target, calibrated
    )

    rel_fn = reliability_from_shots_v2 if method == "reliability_v2" else reliability_from_shots
    report = rel_fn(
        source_x=pool_x[src_idx] if len(src_idx) else pool_x[:0],
        shot_x=shot_x,
        shot_y=shot_y,
        shot_pred_source=shot_pred_source,
        query_x=query_x,
        n_source=int(len(src_idx)),
    )

    decision = None
    uncertainty = None
    uncertainty_source = "unavailable"
    fallback = method

    no_source = source_only is None or not np.isfinite(query_pred_source).any()

    if method == "always_source":
        if no_source:
            y_hat = np.full(len(query_x), np.nan)
            fallback = "n_a_no_source_in_budget"
            uncertainty = None
            uncertainty_source = "unavailable"
        else:
            y_hat = query_pred_source
            fallback = "always_source"
            _, uncertainty = source_only.predict_with_uncertainty(query_x)
            uncertainty_source = "source_only"
    elif method == "always_target":
        y_hat = query_pred_target
        fallback = "always_target"
        if target_only is not None:
            _, uncertainty = target_only.predict_with_uncertainty(query_x)
            uncertainty_source = "target_only"
    elif method == "fixed_blend":
        if no_source and target_only is not None:
            y_hat = query_pred_target
            fallback = "no_source_budget_use_target"
        elif k >= 2:
            y_hat = blend
            fallback = "fixed_blend"
        else:
            y_hat = query_pred_source
            fallback = "source_only_insufficient_target"
        uncertainty = None
        uncertainty_source = "unavailable"
    elif method in {"reliability_v1", "reliability_v2"}:
        if no_source and target_only is not None:
            y_hat, fallback = query_pred_target, "no_source_budget_use_target"
        else:
            y_hat, fallback = _blend_from_reliability(
                report=report,
                k=k,
                query_pred_source=query_pred_source,
                query_pred_target=query_pred_target,
                calibrated=calibrated,
                shot_y=shot_y,
            )
        uncertainty = None
        uncertainty_source = "unavailable"
    else:
        decision = select_by_shot_cv(
            shot_x=shot_x,
            shot_y=shot_y,
            shot_pred_source=shot_pred_source,
            shot_groups=shot_groups,
            backend=backend,
            seed=seed,
            mix_weight=mix_weight,
            min_gap=min_gap,
        )
        candidates = {
            "source": query_pred_source,
            "affine_source": calibrated,
            "target": query_pred_target,
            "fixed_blend": blend,
        }
        if no_source and target_only is not None:
            y_hat = query_pred_target
            fallback = "no_source_budget_use_target"
            uncertainty = None
            uncertainty_source = "target_only"
            _, uncertainty = target_only.predict_with_uncertainty(query_x)
            uncertainty_source = "target_only"
        elif decision.status != "ok":
            # Unstable CV: do not pretend source is safe, but keep a defined prediction.
            if k >= 2 and np.isfinite(query_pred_target).any():
                y_hat = query_pred_target if no_source else blend
                fallback = "uncertain_target" if no_source else "uncertain_fixed_blend"
            else:
                y_hat = query_pred_source
                fallback = "uncertain_source"
            uncertainty = None
            uncertainty_source = "unavailable"
        else:
            y_hat = candidates[decision.name]
            fallback = f"risk_compare:{decision.name}"
            if decision.name == "source" and source_only is not None:
                _, uncertainty = source_only.predict_with_uncertainty(query_x)
                uncertainty_source = "source_only"
            elif decision.name == "target" and target_only is not None:
                _, uncertainty = target_only.predict_with_uncertainty(query_x)
                uncertainty_source = "target_only"
            else:
                uncertainty = None
                uncertainty_source = "unavailable"

    audit: dict[str, Any] = {
        "fallback": fallback,
        "affine_slope": slope,
        "affine_intercept": intercept,
        "shot_source_mae": mae_safe(shot_y, shot_pred_source) if k else float("nan"),
        "budget": int(budget),
        "k": k,
        "N_pool": int(len(pool_x)),
        "source_selected": int(len(src_idx)),
        "includes_all_target_shots": selected.includes_all_target_shots,
        "uncertainty_status": uncertainty_source,
        "method_version": "v2",
        "mix_weight": float(mix_weight),
        "min_gap": float(min_gap),
        "candidates": {
            "source": True,
            "affine_source": True,
            "target": bool(target_only is not None),
            "fixed_blend": bool(k >= 2),
        },
    }
    if decision is not None:
        audit["selector"] = decision.as_dict()

    return MethodPrediction(
        y_hat=np.asarray(y_hat, dtype=float),
        uncertainty=uncertainty,
        method=method,
        backend=backend,
        backend_class="engineering_not_tabpfn3",
        selection=selected,
        reliability=report,
        target_only_available=target_only is not None,
        audit=audit,
    )


def _blend_from_reliability(*, report, k, query_pred_source, query_pred_target, calibrated, shot_y):
    """Source-weight polarity at every k: w * source_like + (1-w) * target_like."""

    w = float(report.weight)
    if k == 0:
        return query_pred_source, "source_only_k0"
    if k == 1:
        target_like = np.full(len(query_pred_source), float(shot_y[0]))
        return w * query_pred_source + (1.0 - w) * target_like, "k1_source_weight"
    if report.fallback == "target_only" and np.isfinite(query_pred_target).any():
        return query_pred_target, "target_only"
    tgt = np.where(np.isfinite(query_pred_target), query_pred_target, calibrated)
    return w * calibrated + (1.0 - w) * tgt, "calibrated_blend"
