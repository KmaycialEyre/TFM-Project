"""Transfer Value and Negative Transfer Risk metrics."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class TransferValueReport:
    """Transfer value diagnosis for a specific shot budget k."""

    k_shots: int
    risk_target_only: float
    risk_with_source: float
    transfer_value: float  # V = risk_target_only - risk_with_source
    is_positive_transfer: bool
    status: str


def compute_transfer_value(
    risk_target_only: float,
    risk_with_source: float,
    k_shots: int = 0,
) -> TransferValueReport:
    """Computes V = Risk(target-only) - Risk(with-source).
    
    Positive value indicates beneficial transfer; negative indicates harmful negative transfer.
    """
    if not np.isfinite(risk_target_only) or not np.isfinite(risk_with_source):
        return TransferValueReport(
            k_shots=k_shots,
            risk_target_only=float("nan"),
            risk_with_source=float("nan"),
            transfer_value=float("nan"),
            is_positive_transfer=False,
            status="undefined_nan",
        )

    v = float(risk_target_only - risk_with_source)
    return TransferValueReport(
        k_shots=k_shots,
        risk_target_only=float(risk_target_only),
        risk_with_source=float(risk_with_source),
        transfer_value=v,
        is_positive_transfer=v > 0.0,
        status="ok",
    )


def negative_transfer_risk(
    y_true: np.ndarray,
    y_pred_target_only: np.ndarray,
    y_pred_with_source: np.ndarray,
    loss_metric: str = "mae",
) -> float:
    """Evaluates empirical negative transfer risk on target test data."""
    mask = np.isfinite(y_true) & np.isfinite(y_pred_target_only) & np.isfinite(y_pred_with_source)
    if mask.sum() == 0:
        return float("nan")

    t = y_true[mask]
    p_tgt = y_pred_target_only[mask]
    p_src = y_pred_with_source[mask]

    if loss_metric == "mae":
        risk_tgt = np.mean(np.abs(t - p_tgt))
        risk_src = np.mean(np.abs(t - p_src))
    elif loss_metric == "mse":
        risk_tgt = np.mean((t - p_tgt) ** 2)
        risk_src = np.mean((t - p_src) ** 2)
    else:
        raise ValueError(f"Unsupported loss_metric: {loss_metric}")

    return float(risk_tgt - risk_src)
