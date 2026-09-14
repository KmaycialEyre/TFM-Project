from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np
from scipy.stats import spearmanr


UNDEFINED_CONSTANT = "undefined_constant"
OK = "ok"
NA = "n_a"
FAILED = "failed"


@dataclass(frozen=True)
class RankingScore:
    value: float
    status: str
    n: int
    n_unique_pred: int
    n_unique_true: int

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _as_float_array(values) -> np.ndarray:
    array = np.asarray(values, dtype=float)
    return array


def spearman_safe(y_true, y_pred) -> RankingScore:
    truth = _as_float_array(y_true)
    pred = _as_float_array(y_pred)
    if truth.shape != pred.shape:
        raise ValueError("y_true and y_pred shape mismatch")
    mask = np.isfinite(truth) & np.isfinite(pred)
    n = int(mask.sum())
    if n < 2:
        return RankingScore(float("nan"), NA, n, 0, 0)
    t = truth[mask]
    p = pred[mask]
    n_unique_true = int(np.unique(t).size)
    n_unique_pred = int(np.unique(p).size)
    if n_unique_true < 2 or n_unique_pred < 2:
        return RankingScore(float("nan"), UNDEFINED_CONSTANT, n, n_unique_pred, n_unique_true)
    rho, _ = spearmanr(t, p)
    if not np.isfinite(rho):
        return RankingScore(float("nan"), UNDEFINED_CONSTANT, n, n_unique_pred, n_unique_true)
    return RankingScore(float(rho), OK, n, n_unique_pred, n_unique_true)


def mae_safe(y_true, y_pred) -> float:
    truth = _as_float_array(y_true)
    pred = _as_float_array(y_pred)
    mask = np.isfinite(truth) & np.isfinite(pred)
    if mask.sum() == 0:
        return float("nan")
    return float(np.mean(np.abs(truth[mask] - pred[mask])))


def group_ranking(
    y_true,
    y_pred,
    groups,
) -> dict[str, Any]:
    truth = _as_float_array(y_true)
    pred = _as_float_array(y_pred)
    group_ids = np.asarray(groups)
    rows: list[dict[str, Any]] = []
    for group in pd_unique(group_ids):
        mask = group_ids == group
        score = spearman_safe(truth[mask], pred[mask])
        rows.append(
            {
                "group": str(group),
                "spearman": score.value,
                "status": score.status,
                "n": score.n,
                "mae": mae_safe(truth[mask], pred[mask]),
            }
        )
    defined = [row for row in rows if row["status"] == OK]
    constant = [row for row in rows if row["status"] == UNDEFINED_CONSTANT]
    values = np.array([row["spearman"] for row in defined], dtype=float)
    return {
        "n_groups": len(rows),
        "n_defined": len(defined),
        "n_constant": len(constant),
        "macro_spearman": float(np.mean(values)) if len(values) else float("nan"),
        "macro_mae": float(np.nanmean(np.asarray([row["mae"] for row in rows], dtype=float)))
        if rows and np.isfinite([row["mae"] for row in rows]).any()
        else float("nan"),
        "groups": rows,
    }


def pd_unique(values: np.ndarray) -> list[Any]:
    seen: list[Any] = []
    for value in values.tolist():
        if value not in seen:
            seen.append(value)
    return seen


def first_hit_budget(
    values: np.ndarray,
    threshold: float,
    *,
    censor_plus_one: bool = True,
) -> dict[str, float]:
    array = _as_float_array(values)
    hits = np.where(np.isfinite(array) & (array >= threshold))[0]
    if len(hits):
        first = int(hits[0] + 1)
        return {
            "first_hit": float(first),
            "hit": 1.0,
            "censored": 0.0,
            "reported": float(first),
        }
    n = int(len(array))
    reported = float(n + 1) if censor_plus_one else float("nan")
    return {
        "first_hit": float("nan"),
        "hit": 0.0,
        "censored": 1.0,
        "reported": reported,
    }


def transfer_value(risk_target_only: float, risk_with_source: float) -> float:
    """V = Risk(target-only) - Risk(with-source). Positive means the source helps."""

    if not np.isfinite(risk_target_only) or not np.isfinite(risk_with_source):
        return float("nan")
    return float(risk_target_only - risk_with_source)
