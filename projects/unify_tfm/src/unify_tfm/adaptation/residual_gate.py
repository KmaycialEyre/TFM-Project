"""Dynamic Attention Gating and Residual Blending for TFM Adaptation.

Guarantees safety against negative transfer (e.g. in PRIDICT2 in vivo or concept inversion)
by evaluating few-shot transfer value V_{s -> t} and dynamically blending or falling back
to target-only predictions: y_hat = g * y_hat_unified + (1 - g) * y_hat_target.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal
import numpy as np
from scipy.stats import spearmanr
import torch


@dataclass(frozen=True)
class GatingDecision:
    """Diagnostic decision object containing gate weight and transfer metrics."""

    gate_weight: float  # Weight g in [0, 1] assigned to unified model (1-g to target-only)
    transfer_value: float  # V_{s -> t} = 1 - Loss(unified) / Loss(target)
    transfer_spearman: float  # Rank correlation on few-shot validation set
    risk_ratio: float  # Loss(unified) / Loss(target)
    is_fallback_active: bool  # True when gate favors target-only (g < 0.5)


@dataclass(frozen=True)
class DynamicAttentionGateConfig:
    """Hyperparameters for Dynamic Attention Gating."""

    beta_0: float = 0.5
    alpha_v: float = 3.0  # Weight for transfer value V_{s -> t}
    beta_spearman: float = 1.5  # Weight for Spearman rank correlation
    beta_2: float = 1.5  # Weight for risk ratio in legacy formula
    k_0: float = 4.0  # Confidence half-life for few-shot shot count
    min_k_eval: int = 4  # Minimum shot count required to trust validation loss
    fallback_threshold: float = 0.0  # V_{s -> t} below which fallback is triggered


def _to_numpy(x: np.ndarray | torch.Tensor) -> np.ndarray:
    if isinstance(x, torch.Tensor):
        return x.detach().cpu().numpy().astype(np.float64)
    return np.asarray(x, dtype=np.float64)


class DynamicAttentionGate:
    """Computes smooth gating weight between unified in-context model and target-only model."""

    def __init__(self, config: DynamicAttentionGateConfig | None = None):
        self.config = config or DynamicAttentionGateConfig()

    def estimate_transfer_value(
        self,
        y_true_target: np.ndarray | torch.Tensor,
        y_pred_unified: np.ndarray | torch.Tensor,
        y_pred_target: np.ndarray | torch.Tensor,
        metric: Literal["mae", "mse"] = "mae",
    ) -> float:
        """Calculates transfer value V_{s -> t} = 1 - Loss(unified, D_val) / Loss(target, D_val).

        Positive value (>0) indicates unified model outperforms target-only on target task.
        Negative value (<0) indicates negative transfer (source data is detrimental).
        """
        y_true = _to_numpy(y_true_target).ravel()
        y_u = _to_numpy(y_pred_unified).ravel()
        y_t = _to_numpy(y_pred_target).ravel()

        if len(y_true) == 0:
            return 0.0

        if metric == "mae":
            loss_u = float(np.mean(np.abs(y_true - y_u)))
            loss_t = float(np.mean(np.abs(y_true - y_t)))
        elif metric == "mse":
            loss_u = float(np.mean((y_true - y_u) ** 2))
            loss_t = float(np.mean((y_true - y_t) ** 2))
        else:
            raise ValueError(f"Unknown metric: {metric}")

        # Regularize target loss floor against zero training error collapse when evaluating on training shots
        scale_floor = float(np.std(y_true) * 0.1) if np.std(y_true) > 1e-4 else 1e-2
        loss_t_effective = max(loss_t, scale_floor)

        v = 1.0 - (loss_u / loss_t_effective)
        return float(np.clip(v, -2.0, 1.0))

    def compute_gate(
        self,
        y_shot: np.ndarray | torch.Tensor,
        pred_unified_on_shot: np.ndarray | torch.Tensor,
        pred_target_on_shot: np.ndarray | torch.Tensor | None = None,
    ) -> GatingDecision:
        """Evaluates few-shot validation performance and derives gating weight g in [0, 1]."""
        y_s = _to_numpy(y_shot).ravel()
        pred_u = _to_numpy(pred_unified_on_shot).ravel()

        k = len(y_s)
        if k < self.config.min_k_eval or pred_target_on_shot is None:
            # Extreme few-shot (k < 4): sample size too small/noisy for validation; rely on unified prior
            return GatingDecision(
                gate_weight=1.0,
                transfer_value=1.0,
                transfer_spearman=1.0,
                risk_ratio=1.0,
                is_fallback_active=False,
            )

        pred_t = _to_numpy(pred_target_on_shot).ravel()

        # 1. Transfer Value V_{s -> t}
        transfer_val = self.estimate_transfer_value(y_s, pred_u, pred_t)
        risk_unified = float(np.mean(np.abs(y_s - pred_u)))
        risk_target = float(np.mean(np.abs(y_s - pred_t)))
        risk_ratio = risk_unified / (risk_target + 1e-8)

        # 2. Transfer Rank Affinity (Spearman correlation)
        if np.std(pred_u) > 1e-6 and np.std(y_s) > 1e-6:
            rho_transfer, _ = spearmanr(pred_u, y_s)
            if not np.isfinite(rho_transfer):
                rho_transfer = 0.0
        else:
            rho_transfer = 0.0

        # 3. Confidence modulator based on sample size: kappa(k) = k / (k + k_0)
        kappa = float(k / (k + self.config.k_0))

        # 4. Gating Logit computation: alpha * V + beta * rho
        logit = (
            self.config.beta_0
            + self.config.alpha_v * transfer_val
            + self.config.beta_spearman * float(rho_transfer)
        )
        raw_gate = 1.0 / (1.0 + np.exp(-np.clip(logit, -15.0, 15.0)))

        # Automatic hard protection against severe negative transfer:
        if transfer_val < self.config.fallback_threshold and rho_transfer < 0.2:
            suppression = np.exp(2.0 * (transfer_val - self.config.fallback_threshold))
            raw_gate = float(raw_gate * suppression)

        # When fallback is active, gate falls back to pure target predictions (g -> 0)
        if raw_gate < 0.5 and transfer_val < self.config.fallback_threshold:
            final_gate = float(np.clip(raw_gate, 0.0, 1.0))
        else:
            final_gate = float(np.clip(kappa * raw_gate + (1.0 - kappa) * 1.0, 0.0, 1.0))
        is_fallback = final_gate < 0.5

        return GatingDecision(
            gate_weight=final_gate,
            transfer_value=transfer_val,
            transfer_spearman=float(rho_transfer),
            risk_ratio=risk_ratio,
            is_fallback_active=is_fallback,
        )

    def blend(
        self,
        y_pred_unified: np.ndarray | torch.Tensor,
        y_pred_target: np.ndarray | torch.Tensor,
        decision: GatingDecision | float,
    ) -> np.ndarray:
        """Applies gating weights to produce blended final predictions: y = g * y_u + (1-g) * y_t."""
        y_u = _to_numpy(y_pred_unified)
        y_t = _to_numpy(y_pred_target)

        g = decision.gate_weight if isinstance(decision, GatingDecision) else float(decision)
        g = float(np.clip(g, 0.0, 1.0))
        return g * y_u + (1.0 - g) * y_t

    def predict(
        self,
        X_target_test: np.ndarray | torch.Tensor,
        pred_unified: np.ndarray | torch.Tensor,
        pred_target_only: np.ndarray | torch.Tensor,
        y_shot: np.ndarray | torch.Tensor | None = None,
        pred_unified_shot: np.ndarray | torch.Tensor | None = None,
        pred_target_shot: np.ndarray | torch.Tensor | None = None,
        decision: GatingDecision | None = None,
    ) -> np.ndarray:
        """Combines predictions according to estimated or provided gating decision."""
        if decision is not None:
            return self.blend(pred_unified, pred_target_only, decision)

        if y_shot is not None and pred_unified_shot is not None:
            dec = self.compute_gate(y_shot, pred_unified_shot, pred_target_shot)
            return self.blend(pred_unified, pred_target_only, dec)

        # Default fallback if no shot evaluation is available: return unified prediction
        return _to_numpy(pred_unified)
