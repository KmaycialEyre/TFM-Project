from __future__ import annotations

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

from .protocol import Protocol


class ForestSurrogate:
    """Mean and tree-wise standard deviation. Fits only on revealed labels."""

    def __init__(self, protocol: Protocol) -> None:
        self.protocol = protocol
        self._model: ExtraTreesRegressor | None = None
        self._mean = 0.0
        self._std = 1.0
        self.fitted_ids: frozenset[str] = frozenset()

    def fit(self, X: np.ndarray, y: np.ndarray, ids: np.ndarray) -> None:
        self.fitted_ids = frozenset(str(item) for item in ids)
        if len(y) == 0:
            self._model = None
            self._mean = 0.0
            self._std = 1.0
            return
        self._mean = float(np.mean(y))
        self._std = float(np.std(y)) if len(y) > 1 else 1.0
        if len(y) < 4:
            self._model = None
            return
        model = ExtraTreesRegressor(
            n_estimators=self.protocol.n_estimators,
            min_samples_leaf=self.protocol.min_samples_leaf,
            bootstrap=True,
            random_state=self.protocol.random_state,
            n_jobs=1,
        )
        model.fit(X, y)
        self._model = model

    def predict(self, X: np.ndarray, ids: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        overlap = self.fitted_ids.intersection(str(item) for item in ids)
        if overlap:
            raise ValueError(f"surrogate saw query ids that are already in context: {sorted(overlap)[:8]}")
        if self._model is None:
            mean = np.full(len(X), self._mean, dtype=float)
            std = np.full(len(X), max(self._std, 1e-3), dtype=float)
            return mean, std
        tree_preds = np.stack([tree.predict(X) for tree in self._model.estimators_], axis=0)
        mean = tree_preds.mean(axis=0)
        std = tree_preds.std(axis=0)
        return mean.astype(float), np.maximum(std.astype(float), 1e-6)
