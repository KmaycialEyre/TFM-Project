"""
Surrogate models for cheap-to-expensive active prime editing optimization (Q_accel).

Provides:
1. ExtraTreesSurrogate: Fast CPU ensemble with predictive variance for local dry-runs / tests.
2. TabPFNInContextSurrogate: In-context Transformer conditioning on cheap prior and expensive shots.
"""

from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from typing import List, Optional, Tuple

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor

logger = logging.getLogger(__name__)


class BaseSurrogate(ABC):
    """Abstract surrogate interface for active learning / BO."""

    @abstractmethod
    def fit(
        self,
        X_context: np.ndarray,
        y_context: np.ndarray,
        domain_indicators: Optional[np.ndarray] = None,
    ) -> "BaseSurrogate":
        """
        Fit surrogate on current in-context data.
        
        Args:
            X_context: (N_context, D) feature matrix
            y_context: (N_context,) observed efficiencies
            domain_indicators: (N_context,) 0 for cheap cell, 1 for expensive cell
        """
        pass

    @abstractmethod
    def predict(self, X_query: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        """
        Predict mean and uncertainty for query candidates in the EXPENSIVE cell.
        
        Args:
            X_query: (N_query, D) feature matrix
            
        Returns:
            mean: (N_query,) predicted efficiency
            std: (N_query,) predicted uncertainty (standard deviation)
        """
        pass


class ExtraTreesSurrogate(BaseSurrogate):
    """
    Ensemble surrogate using ExtraTreesRegressor.
    
    Predicts posterior mean and tree-ensemble standard deviation.
    Supports multi-domain conditioning via domain indicator column (0=cheap, 1=expensive).
    """

    def __init__(self, n_estimators: int = 100, random_state: int = 42):
        self.n_estimators = n_estimators
        self.random_state = random_state
        self.model: Optional[ExtraTreesRegressor] = None

    def fit(
        self,
        X_context: np.ndarray,
        y_context: np.ndarray,
        domain_indicators: Optional[np.ndarray] = None,
    ) -> "ExtraTreesSurrogate":
        if len(X_context) == 0:
            raise ValueError("Cannot fit surrogate on empty context.")

        if domain_indicators is None:
            # Assume all context is from the target domain if not specified
            domain_indicators = np.ones((len(X_context), 1))
        else:
            domain_indicators = np.asarray(domain_indicators).reshape(-1, 1)

        # Augment features with domain indicator
        X_augmented = np.hstack([X_context, domain_indicators])

        # Sample weights: give higher weight to expensive cell real trials
        sample_weights = np.where(domain_indicators.ravel() == 1.0, 2.5, 1.0)

        self.model = ExtraTreesRegressor(
            n_estimators=self.n_estimators,
            random_state=self.random_state,
            max_features="sqrt",
            min_samples_leaf=1,
            n_jobs=-1,
        )
        self.model.fit(X_augmented, y_context, sample_weight=sample_weights)
        return self

    def predict(self, X_query: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self.model is None:
            raise RuntimeError("Surrogate model has not been fitted.")

        # Query is always in the expensive cell (domain indicator = 1.0)
        target_domain = np.ones((len(X_query), 1))
        X_augmented = np.hstack([X_query, target_domain])

        # Compute individual tree predictions for uncertainty estimation
        all_tree_preds = np.array([tree.predict(X_augmented) for tree in self.model.estimators_])
        mean = np.mean(all_tree_preds, axis=0)
        std = np.std(all_tree_preds, axis=0)
        std = np.maximum(std, 1e-4)
        return mean, std


class TabPFNInContextSurrogate(BaseSurrogate):
    """
    In-context surrogate using TabPFN.
    
    Places cheap cell measurements into the initial context prefix, followed by
    sequential expensive cell trials. TabPFN performs in-context domain conditioning
    without updating model weights.
    """

    def __init__(self, device: str = "cpu", model_path: Optional[str] = None):
        self.device = device
        self.model_path = model_path
        self._tabpfn_model = None
        self._fallback = None
        self._init_tabpfn()

    def _init_tabpfn(self):
        try:
            from tabpfn import TabPFNRegressor
            self._tabpfn_model = TabPFNRegressor(device=self.device)
            logger.info("Successfully initialized TabPFNRegressor on device: %s", self.device)
        except Exception as e:
            logger.warning(
                "TabPFN not available (%s). Using ExtraTreesSurrogate fallback.", e
            )
            self._fallback = ExtraTreesSurrogate()

    def fit(
        self,
        X_context: np.ndarray,
        y_context: np.ndarray,
        domain_indicators: Optional[np.ndarray] = None,
    ) -> "TabPFNInContextSurrogate":
        if self._fallback is not None or self._tabpfn_model is None:
            if self._fallback is None:
                self._fallback = ExtraTreesSurrogate()
            self._fallback.fit(X_context, y_context, domain_indicators)
            return self

        if domain_indicators is None:
            domain_indicators = np.ones((len(X_context), 1))
        else:
            domain_indicators = np.asarray(domain_indicators).reshape(-1, 1)

        X_augmented = np.hstack([X_context, domain_indicators])
        self._tabpfn_model.fit(X_augmented, y_context)
        return self

    def predict(self, X_query: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
        if self._fallback is not None or self._tabpfn_model is None:
            return self._fallback.predict(X_query)

        target_domain = np.ones((len(X_query), 1))
        X_augmented = np.hstack([X_query, target_domain])

        # TabPFN prediction
        mean = self._tabpfn_model.predict(X_augmented)
        # TabPFN predictive standard deviation (or quantiles if supported)
        try:
            # If tabpfn exposes quantiles / std
            preds_dist = self._tabpfn_model.predict(X_augmented, return_std=True)
            if isinstance(preds_dist, tuple):
                mean, std = preds_dist
            else:
                std = np.full_like(mean, 0.1)
        except Exception:
            std = np.full_like(mean, 0.1)

        return mean, std
