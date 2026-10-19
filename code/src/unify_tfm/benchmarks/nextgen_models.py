"""Next-Generation Unify Model Wrappers for Tabular Foundation Models.

Implements scikit-learn compatible wrappers for:
- TabPFNWithOTAlignment (Mechanism 1: Sinkhorn-Knopp Manifold Filtering)
- TabPFNWithSoftPrompt (Mechanism 2: Continuous Soft Domain Prompting)
- TabPFNWithResidualGate (Mechanism 3: Dynamic Attention Gating & Residual Blend)
- TabPFNNextGenUnify (Unified combination of Mechanisms 1, 2, and 3)
- TargetOnlyModel (Target few-shot baseline)
"""

from __future__ import annotations

from typing import Literal
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

from .baselines import BaseTabularModel
from ..adaptation.ot_alignment import OptimalTransportContextSelector
from ..adaptation.soft_domain_prompt import ContinuousSoftPrompt, inject_soft_domain_prompt
from ..adaptation.residual_gate import DynamicAttentionGate, DynamicAttentionGateConfig
from ..adaptation.prior_regularized_attention import regularize_few_shot_predictions


def _create_base_regressor(device: str = "cpu", random_state: int = 42) -> ExtraTreesRegressor | object:
    """Creates TabPFNRegressor if available; falls back to ExtraTreesRegressor."""
    try:
        from tabpfn import TabPFNRegressor
        return TabPFNRegressor(device=device)
    except Exception:
        return ExtraTreesRegressor(n_estimators=100, random_state=random_state)


class TargetOnlyModel(BaseTabularModel):
    """Target-only baseline fitting strictly on few-shot target examples."""

    def __init__(self, device: str = "cpu"):
        self.device = device
        self.model = None
        self.mean_y = 0.0

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TargetOnlyModel":
        if len(X_train) == 0:
            self.model = None
            self.mean_y = 0.0
            return self

        self.mean_y = float(np.mean(y_train))
        if len(X_train) == 1:
            # Single sample cannot train trees/tabpfn robustly
            self.model = None
            return self

        self.model = _create_base_regressor(device=self.device)
        try:
            self.model.fit(X_train, y_train)
        except Exception:
            self.model = ExtraTreesRegressor(n_estimators=50, random_state=42)
            self.model.fit(X_train, y_train)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model is None:
            return np.full(len(X_test), self.mean_y, dtype=np.float32)
        try:
            return np.asarray(self.model.predict(X_test), dtype=np.float32)
        except Exception:
            return np.full(len(X_test), self.mean_y, dtype=np.float32)


class TabPFNWithOTAlignment(BaseTabularModel):
    """TabPFN augmented with Optimal Transport Sinkhorn manifold alignment."""

    def __init__(
        self,
        device: str = "cpu",
        budget: int = 64,
        epsilon: float = 0.1,
        metric: Literal["sqeuclidean", "euclidean", "cosine"] = "sqeuclidean",
    ):
        self.device = device
        self.budget = budget
        self.epsilon = epsilon
        self.metric = metric
        self.model = None

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TabPFNWithOTAlignment":
        self.model = _create_base_regressor(device=self.device)
        try:
            self.model.fit(X_train, y_train)
        except Exception:
            self.model = ExtraTreesRegressor(n_estimators=100, random_state=42)
            self.model.fit(X_train, y_train)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model is not fitted")
        return np.asarray(self.model.predict(X_test), dtype=np.float32)

    def predict_in_context(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_shot: np.ndarray,
        y_shot: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Aligns source context using Sinkhorn optimal transport and predicts on queries."""
        X_ref = np.vstack([X_shot, X_query]) if len(X_shot) > 0 else X_query
        selector = OptimalTransportContextSelector(
            budget=min(self.budget, len(X_source)),
            epsilon=self.epsilon,
            metric=self.metric,
        )
        selection = selector.select(X_source, X_ref)
        X_src_selected = X_source[selection.indices]
        y_src_selected = y_source[selection.indices]

        X_train = np.vstack([X_src_selected, X_shot]) if len(X_shot) > 0 else X_src_selected
        y_train = np.concatenate([y_src_selected, y_shot]) if len(X_shot) > 0 else y_src_selected

        self.fit(X_train, y_train)
        return self.predict(X_query)


class TabPFNWithSoftPrompt(BaseTabularModel):
    """TabPFN augmented with Continuous Soft Domain Prompting and Adaptive Scaling."""

    def __init__(
        self,
        device: str = "cpu",
        tau_w: float = 1.0,
        epsilon: float = 0.1,
        divergence_metric: Literal["wasserstein", "mmd"] = "wasserstein",
    ):
        self.device = device
        self.tau_w = tau_w
        self.epsilon = epsilon
        self.divergence_metric = divergence_metric
        self.model = None

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TabPFNWithSoftPrompt":
        self.model = _create_base_regressor(device=self.device)
        try:
            self.model.fit(X_train, y_train)
        except Exception:
            self.model = ExtraTreesRegressor(n_estimators=100, random_state=42)
            self.model.fit(X_train, y_train)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model is not fitted")
        return np.asarray(self.model.predict(X_test), dtype=np.float32)

    def predict_in_context(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_shot: np.ndarray,
        y_shot: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Applies continuous soft domain prompting and predicts on query points."""
        prompter = ContinuousSoftPrompt(
            epsilon=self.epsilon,
            tau_w=self.tau_w,
            divergence_metric=self.divergence_metric,
        )
        frame = prompter.fit_transform(X_source, X_shot, X_query)

        X_train = np.vstack([frame.X_source, frame.X_shot]) if len(X_shot) > 0 else frame.X_source
        y_train = np.concatenate([y_source, y_shot]) if len(X_shot) > 0 else y_source

        self.fit(X_train, y_train)
        return self.predict(frame.X_query)


class TabPFNWithResidualGate(BaseTabularModel):
    """TabPFN combining unified in-context transfer with dynamic validation loss gating."""

    def __init__(
        self,
        device: str = "cpu",
        min_k_eval: int = 4,
        config: DynamicAttentionGateConfig | None = None,
    ):
        self.device = device
        self.min_k_eval = min_k_eval
        self.gate = DynamicAttentionGate(config=config)
        self.model_unified = None
        self.model_target = None

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TabPFNWithResidualGate":
        self.model_unified = _create_base_regressor(device=self.device)
        try:
            self.model_unified.fit(X_train, y_train)
        except Exception:
            self.model_unified = ExtraTreesRegressor(n_estimators=100, random_state=42)
            self.model_unified.fit(X_train, y_train)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model_unified is None:
            raise RuntimeError("Model is not fitted")
        return np.asarray(self.model_unified.predict(X_test), dtype=np.float32)

    def predict_in_context(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_shot: np.ndarray,
        y_shot: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Derives dynamic gate and blends unified model with target-only model."""
        k = len(X_shot)

        # 1. Fit unified model on source + shots with scale normalization for k <= 2
        y_src_train = y_source
        if 1 <= k <= 2 and len(y_shot) > 0 and len(y_source) > 0:
            src_mean = float(np.nanmean(y_source))
            src_std = float(np.nanstd(y_source))
            tgt_mean = float(np.nanmean(y_shot))
            tgt_std = float(np.nanstd(y_shot)) if k > 1 else 0.0

            if src_std > 1e-6 and tgt_std > 1e-6:
                y_src_train = (y_source - src_mean) / src_std * tgt_std + tgt_mean
            elif abs(src_mean) > 1e-6 and (abs(tgt_mean / src_mean) > 10.0 or abs(tgt_mean / src_mean) < 0.1):
                scale_ratio = tgt_mean / src_mean
                y_src_train = y_source * scale_ratio
            elif not np.isclose(src_mean, tgt_mean, atol=1e-3) and abs(src_mean) > 1e-6:
                y_src_train = y_source - src_mean + tgt_mean

        X_train = np.vstack([X_source, X_shot]) if k > 0 else X_source
        y_train = np.concatenate([y_src_train, y_shot]) if k > 0 else y_src_train
        self.fit(X_train, y_train)
        pred_unified = self.predict(X_query)

        if k < self.min_k_eval or k == 0:
            # Extreme few-shot: apply prior regularization anchored to target shots if available
            anchor_y = y_shot if (k > 0 and len(y_shot) > 0) else y_source
            return regularize_few_shot_predictions(
                y_pred_in_context=pred_unified,
                source_y=anchor_y,
                k_shots=k,
                target_y=y_shot if k > 0 else None,
            )

        # 2. Fit target-only model on target shots
        tgt_model = TargetOnlyModel(device=self.device).fit(X_shot, y_shot)
        pred_target = tgt_model.predict(X_query)

        # 3. Evaluate few-shot validation predictions
        pred_unified_shot = self.predict(X_shot)
        pred_target_shot = tgt_model.predict(X_shot)

        # 4. Deriving gate decision and residual blending
        decision = self.gate.compute_gate(y_shot, pred_unified_shot, pred_target_shot)
        return self.gate.blend(pred_unified, pred_target, decision)


class TabPFNNextGenUnify(BaseTabularModel):
    """Full Next-Generation Unify Architecture.

    Combines:
    1. Optimal Transport (Sinkhorn) Manifold Filtering
    2. Continuous Soft Domain Prompting & Adaptive Divergence Scaling
    3. Dynamic Attention Gating & Residual Blending
    """

    def __init__(
        self,
        device: str = "cpu",
        budget: int = 64,
        tau_w: float = 1.0,
        epsilon: float = 0.1,
        min_k_eval: int = 4,
    ):
        self.device = device
        self.budget = budget
        self.tau_w = tau_w
        self.epsilon = epsilon
        self.min_k_eval = min_k_eval
        self.gate = DynamicAttentionGate()
        self.model = None

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TabPFNNextGenUnify":
        self.model = _create_base_regressor(device=self.device)
        try:
            self.model.fit(X_train, y_train)
        except Exception:
            self.model = ExtraTreesRegressor(n_estimators=100, random_state=42)
            self.model.fit(X_train, y_train)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model is None:
            raise RuntimeError("Model is not fitted")
        return np.asarray(self.model.predict(X_test), dtype=np.float32)

    def predict_in_context(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_shot: np.ndarray,
        y_shot: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Executes full Next-Gen Unify pipeline: OT select -> Soft prompt -> Dynamic gate."""
        k = len(X_shot)

        # 1. Optimal Transport Manifold Selection
        ot_budget = min(self.budget, len(X_source))
        X_ref = np.vstack([X_shot, X_query]) if k > 0 else X_query
        selector = OptimalTransportContextSelector(budget=ot_budget, epsilon=self.epsilon)
        selection = selector.select(X_source, X_ref)
        X_src_selected = X_source[selection.indices]
        y_src_selected = y_source[selection.indices]

        # 2. Continuous Soft Domain Prompting
        prompter = ContinuousSoftPrompt(epsilon=self.epsilon, tau_w=self.tau_w)
        frame = prompter.fit_transform(X_src_selected, X_shot, X_query)

        # 3. In-context unified model fitting and prediction with scale normalization for k <= 2
        y_src_train = y_src_selected
        if 1 <= k <= 2 and len(y_shot) > 0 and len(y_src_selected) > 0:
            src_mean = float(np.nanmean(y_src_selected))
            src_std = float(np.nanstd(y_src_selected))
            tgt_mean = float(np.nanmean(y_shot))
            tgt_std = float(np.nanstd(y_shot)) if k > 1 else 0.0

            if src_std > 1e-6 and tgt_std > 1e-6:
                y_src_train = (y_src_selected - src_mean) / src_std * tgt_std + tgt_mean
            elif abs(src_mean) > 1e-6 and (abs(tgt_mean / src_mean) > 10.0 or abs(tgt_mean / src_mean) < 0.1):
                scale_ratio = tgt_mean / src_mean
                y_src_train = y_src_selected * scale_ratio
            elif not np.isclose(src_mean, tgt_mean, atol=1e-3) and abs(src_mean) > 1e-6:
                y_src_train = y_src_selected - src_mean + tgt_mean

        X_train = np.vstack([frame.X_source, frame.X_shot]) if k > 0 else frame.X_source
        y_train = np.concatenate([y_src_train, y_shot]) if k > 0 else y_src_train
        self.fit(X_train, y_train)
        pred_unified = self.predict(frame.X_query)

        # 4. Dynamic Attention Gating / Residual Fallback
        if k >= self.min_k_eval:
            tgt_model = TargetOnlyModel(device=self.device).fit(X_shot, y_shot)
            pred_target = tgt_model.predict(X_query)

            pred_unified_shot = self.predict(frame.X_shot)
            pred_target_shot = tgt_model.predict(X_shot)

            decision = self.gate.compute_gate(y_shot, pred_unified_shot, pred_target_shot)
            return self.gate.blend(pred_unified, pred_target, decision)
        else:
            anchor_y = y_shot if (k > 0 and len(y_shot) > 0) else y_source
            return regularize_few_shot_predictions(
                y_pred_in_context=pred_unified,
                source_y=anchor_y,
                k_shots=k,
                target_y=y_shot if k > 0 else None,
            )
