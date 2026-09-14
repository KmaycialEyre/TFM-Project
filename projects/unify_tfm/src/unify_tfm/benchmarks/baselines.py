"""Baseline model adapters for tabular distribution shifts."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor, GradientBoostingRegressor

from ..adaptation.domain_markers import inject_discrete_domain_markers
from ..diagnostics.whyshift import estimate_density_ratios


class BaseTabularModel(ABC):
    """Abstract interface for tabular transfer models."""

    @abstractmethod
    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "BaseTabularModel":
        pass

    @abstractmethod
    def predict(self, X_test: np.ndarray) -> np.ndarray:
        pass


class ImportanceWeightedGBDT(BaseTabularModel):
    """Tree baseline with Density Ratio Importance Weighting (IW) for covariate shift."""

    def __init__(self, n_estimators: int = 100, random_state: int = 42):
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.model = GradientBoostingRegressor(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
        )

    def fit_with_shift(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_target: np.ndarray,
    ) -> "ImportanceWeightedGBDT":
        """Fits GBDT on source data reweighted by target density ratio."""
        weights = estimate_density_ratios(X_source, X_target, random_state=self.random_state)
        weights /= np.mean(weights)
        self.model.fit(X_source, y_source, sample_weight=weights)
        return self

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "ImportanceWeightedGBDT":
        self.model.fit(X_train, y_train, sample_weight=sample_weight)
        return self

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        return self.model.predict(X_test)


class TabPFNWithMarkers(BaseTabularModel):
    """TabPFN surrogate wrapper incorporating query-relative domain markers."""

    def __init__(self, device: str = "cuda:0", model_path=None, n_estimators: int = 8,
                 backend: str = "resident", random_state: int = 42):
        self.device = device
        self.model = None
        self.model_path = model_path
        self.n_estimators = n_estimators
        self.backend = backend
        self.random_state = random_state
        self._context = None

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "TabPFNWithMarkers":
        if sample_weight is not None:
            raise ValueError("TabPFN context inference does not support sample_weight")
        if self.model is None:
            from ..inference.tabpfn import TabPFNEngine
            self.model = TabPFNEngine(self.device, self.model_path, self.n_estimators,
                                     self.backend, self.random_state)
        self._context = (np.asarray(X_train, dtype=np.float32).copy(),
                         np.asarray(y_train, dtype=np.float32).copy())
        return self

    def predict_in_context_with_markers(
        self,
        X_source: np.ndarray,
        y_source: np.ndarray,
        X_shot: np.ndarray,
        y_shot: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Injects relative domain markers and performs in-context inference."""
        frame = inject_discrete_domain_markers(X_source, X_shot, X_query)
        X_train = np.vstack([frame.X_source, frame.X_shot])
        y_train = np.concatenate([y_source, y_shot])

        self.fit(X_train, y_train)
        return self.predict(frame.X_query)

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        if self.model is None or self._context is None:
            raise RuntimeError("Model is not fitted")
        mean, _ = self.model.predict_context(*self._context, X_test, seed=self.random_state)
        return mean


class LLMTabularSurrogate(BaseTabularModel):
    """Interface adapter for LLM-based tabular models (e.g., TabLLM / AnyPredict)."""

    def __init__(self, prompt_template: str | None = None):
        self.prompt_template = prompt_template or "Table row: {features}, Target: {label}"
        self.fitted_rows: list[tuple[np.ndarray, float]] = []

    def fit(self, X_train: np.ndarray, y_train: np.ndarray, sample_weight: np.ndarray | None = None) -> "LLMTabularSurrogate":
        self.fitted_rows = [(X_train[i], float(y_train[i])) for i in range(len(X_train))]
        return self

    def serialize_prompt(self, X_query: np.ndarray) -> list[str]:
        """Serializes tabular rows into LLM context prompts."""
        prompts = []
        for x in X_query:
            context_str = "; ".join([f"f{j}={x[j]:.3f}" for j in range(len(x))])
            prompts.append(context_str)
        return prompts

    def predict(self, X_test: np.ndarray) -> np.ndarray:
        # Standard k-NN baseline proxy for prompt retrieval prediction if LLM weights not loaded
        if not self.fitted_rows:
            return np.zeros(len(X_test))
        X_train = np.array([r[0] for r in self.fitted_rows])
        y_train = np.array([r[1] for r in self.fitted_rows])
        dists = np.linalg.norm(X_test[:, None, :] - X_train[None, :, :], axis=2)
        nearest = np.argmin(dists, axis=1)
        return y_train[nearest]
