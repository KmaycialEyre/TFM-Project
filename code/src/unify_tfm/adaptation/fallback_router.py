"""Adaptive routing and risk compare fallback router.

Evaluates whether transferring from source pool improves target performance over target-only few-shots.
When negative transfer is detected (V_{s -> t} < 0), it automatically triggers fallback to target-only or blend.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
from sklearn.model_selection import KFold


@dataclass(frozen=True)
class RoutingDecision:
    """Outcome of risk compare router."""

    selected_mode: Literal["source", "target_only", "blend", "calibrated_source"]
    expected_risk: float
    transfer_value: float
    is_fallback_triggered: bool
    diagnostics: dict[str, float]


class FallbackRouter:
    """Cross-validation and risk comparison router for in-context learning."""

    def __init__(self, cv_folds: int = 3, min_shot_k: int = 4):
        self.cv_folds = cv_folds
        self.min_shot_k = min_shot_k

    def route(
        self,
        shot_y: np.ndarray,
        pred_source_on_shot: np.ndarray,
        pred_target_on_shot: np.ndarray | None = None,
        pred_blend_on_shot: np.ndarray | None = None,
    ) -> RoutingDecision:
        """Determines whether to trust source context or fallback to target-only/blend."""
        k = len(shot_y)
        if k < self.min_shot_k or pred_target_on_shot is None:
            # Not enough target shots to reliably evaluate target-only model: route to source or blend
            risk_src = float(np.mean(np.abs(shot_y - pred_source_on_shot)))
            return RoutingDecision(
                selected_mode="source",
                expected_risk=risk_src,
                transfer_value=0.0,
                is_fallback_triggered=False,
                diagnostics={"risk_source": risk_src},
            )

        # Compute empirical risks on observed shots
        risk_src = float(np.mean(np.abs(shot_y - pred_source_on_shot)))
        risk_tgt = float(np.mean(np.abs(shot_y - pred_target_on_shot)))
        risk_blend = (
            float(np.mean(np.abs(shot_y - pred_blend_on_shot)))
            if pred_blend_on_shot is not None
            else float("inf")
        )

        transfer_val = risk_tgt - risk_src
        diagnostics = {
            "risk_source": risk_src,
            "risk_target": risk_tgt,
            "risk_blend": risk_blend,
            "transfer_value": transfer_val,
        }

        # Negative transfer condition: target-only has lower risk than source
        if risk_tgt < risk_src and risk_tgt < risk_blend:
            return RoutingDecision(
                selected_mode="target_only",
                expected_risk=risk_tgt,
                transfer_value=transfer_val,
                is_fallback_triggered=True,
                diagnostics=diagnostics,
            )
        elif risk_blend < risk_src:
            return RoutingDecision(
                selected_mode="blend",
                expected_risk=risk_blend,
                transfer_value=transfer_val,
                is_fallback_triggered=True,
                diagnostics=diagnostics,
            )
        else:
            return RoutingDecision(
                selected_mode="source",
                expected_risk=risk_src,
                transfer_value=transfer_val,
                is_fallback_triggered=False,
                diagnostics=diagnostics,
            )
