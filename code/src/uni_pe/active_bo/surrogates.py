"""Active learning surrogate models providing predictions with uncertainty estimates."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor


@dataclass(frozen=True)
class PredictionWithUncertainty:
    """Surrogate predictions with mean and epistemic uncertainty (std)."""

    mean: np.ndarray
    uncertainty: np.ndarray
    extra_metadata: dict[str, Any]


class BaseSurrogateModel(ABC):
    """Abstract base class for active learning surrogate models."""

    @abstractmethod
    def fit(self, X: np.ndarray, y: np.ndarray) -> "BaseSurrogateModel":
        pass

    @abstractmethod
    def predict_with_uncertainty(self, X: np.ndarray) -> PredictionWithUncertainty:
        pass


class ExtraTreesSurrogate(BaseSurrogateModel):
    """Fast tree ensemble surrogate computing mean and tree-variance uncertainty."""

    def __init__(self, n_estimators: int = 100, random_state: int = 42):
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.model = ExtraTreesRegressor(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
            n_jobs=-1,
        )

    def fit(self, X: np.ndarray, y: np.ndarray) -> "ExtraTreesSurrogate":
        self.model.fit(X, y)
        return self

    def predict_with_uncertainty(self, X: np.ndarray) -> PredictionWithUncertainty:
        # Collect predictions from each individual estimator
        predictions = np.array([tree.predict(X) for tree in self.model.estimators_])
        mean = np.mean(predictions, axis=0)
        std = np.std(predictions, axis=0)
        return PredictionWithUncertainty(
            mean=mean,
            uncertainty=std,
            extra_metadata={"n_trees": self.n_estimators},
        )
