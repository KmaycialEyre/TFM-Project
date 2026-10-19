"""Numerical safeguards for OptiPrime probability outputs."""

from __future__ import annotations

from typing import Any

import numpy as np


def stabilize_probabilities(
    values: np.ndarray,
    tolerance: float,
) -> tuple[np.ndarray, dict[str, Any]]:
    """Clip only floating-point boundary errors and report their exact magnitude."""
    predictions = np.asarray(values)
    if tolerance < 0:
        raise ValueError("probability boundary tolerance must be non-negative")
    if not np.isfinite(predictions).all():
        raise ValueError("OptiPrime efficiency predictions contain non-finite values")

    below = predictions < 0
    above = predictions > 1
    lower_deviation = float(np.max(-predictions[below])) if below.any() else 0.0
    upper_deviation = float(np.max(predictions[above] - 1)) if above.any() else 0.0
    maximum_deviation = max(lower_deviation, upper_deviation)
    report = {
        "minimum_raw_prediction": float(predictions.min()),
        "maximum_raw_prediction": float(predictions.max()),
        "below_zero_count": int(below.sum()),
        "above_one_count": int(above.sum()),
        "maximum_boundary_deviation": maximum_deviation,
        "tolerance": float(tolerance),
        "clipped_count": int((below | above).sum()),
    }
    if maximum_deviation > tolerance:
        raise ValueError(
            "OptiPrime efficiency prediction boundary deviation exceeds tolerance: "
            f"{report}"
        )
    return np.clip(predictions, 0, 1), report
