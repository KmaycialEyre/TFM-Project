"""Dynamic Attention Gating and Residual Blending."""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np
from scipy.stats import spearmanr


@dataclass(frozen=True)
class GatingDecision:
    gate_weight: float  # Weight g in [0, 1] assigned to unified model (1-g to target-only)
    transfer_spearman: float
    risk_ratio: float
    is_fallback_active: bool


@dataclass(frozen=True)
class DynamicAttentionGateConfig:
    beta_0: float = 1.0
    beta_1: float = 2.0
    beta_2: float = 1.5
    k_0: float = 4.0
    min_k_eval: int = 4


class DynamicAttentionGate:
    """Computes smooth gating weight between unified in-context model and target-only model."""

    def __init__(self, config: DynamicAttentionGateConfig | None = None):
        self.config = config or DynamicAttentionGateConfig()

    def compute_gate(
        self,
        y_shot: np.ndarray,
        pred_unified_on_shot: np.ndarray,
        pred_target_on_shot: np.ndarray | None = None,
    ) -> GatingDecision:
        k = len(y_shot)
        if k < self.config.min_k_eval or pred_target_on_shot is None:
            # Extreme few-shot (k < 4): shot sample size too noisy for gating; rely on unified model
            return GatingDecision(
                gate_weight=1.0,
                transfer_spearman=1.0,
                risk_ratio=1.0,
                is_fallback_active=False,
            )

        # 1. Transfer Rank Affinity
        if np.std(pred_unified_on_shot) > 1e-6 and np.std(y_shot) > 1e-6:
            rho_transfer, _ = spearmanr(pred_unified_on_shot, y_shot)
            if not np.isfinite(rho_transfer):
                rho_transfer = 0.0
        else:
            rho_transfer = 0.0

        # 2. Empirical Risk Ratio
        risk_unified = float(np.mean(np.abs(y_shot - pred_unified_on_shot)))
        risk_target = float(np.mean(np.abs(y_shot - pred_target_on_shot)))
        risk_ratio = risk_unified / (risk_target + 1e-8)

        # 3. Few-shot confidence modulator kappa(k)
        kappa = float(k / (k + self.config.k_0))

        # Logit computation
        logit = self.config.beta_0 + self.config.beta_1 * float(rho_transfer) - self.config.beta_2 * risk_ratio
        raw_gate = 1.0 / (1.0 + np.exp(-np.clip(logit, -10.0, 10.0)))

        # Modulated gate weight: g = kappa * raw_gate + (1 - kappa) * 1.0
        final_gate = float(np.clip(kappa * raw_gate + (1.0 - kappa) * 1.0, 0.0, 1.0))
        is_fallback = final_gate < 0.5

        return GatingDecision(
            gate_weight=final_gate,
            transfer_spearman=float(rho_transfer),
            risk_ratio=risk_ratio,
            is_fallback_active=is_fallback,
        )

    def blend(
        self,
        y_pred_unified: np.ndarray,
        y_pred_target: np.ndarray,
        decision: GatingDecision,
    ) -> np.ndarray:
        """Applies gating weights to produce blended final predictions."""
        g = decision.gate_weight
        return g * y_pred_unified + (1.0 - g) * y_pred_target
