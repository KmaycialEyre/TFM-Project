"""Model wrappers for In-Context Calibration and comparative baselines.

Wraps TabPFN3 (via tfm_interfaces or fallback surrogate), linear calibration
adapters, and few-shot fine-tuning baselines.
"""

from __future__ import annotations

import logging
import sys
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor

logger = logging.getLogger(__name__)

EXPERIMENTS_DIR = Path(__file__).resolve().parents[1]
TFM_INTERFACES_DIR = EXPERIMENTS_DIR / "tfm_interfaces"
if str(TFM_INTERFACES_DIR) not in sys.path:
    sys.path.insert(0, str(TFM_INTERFACES_DIR))


class MockTabPFNSurrogate:
    """CPU surrogate for testing and dry-runs when TabPFN3 weights are absent."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.regressor = Ridge(alpha=1.0, random_state=seed)

    def fit(self, X: np.ndarray, y: np.ndarray) -> None:
        self.regressor.fit(X, y)

    def predict(self, X: np.ndarray) -> np.ndarray:
        return self.regressor.predict(X)


class TabPFNCalibrationModel:
    """In-context calibration regressor using TabPFN3."""

    def __init__(self, device: str = "cuda:0", seed: int = 42, use_surrogate: bool = False) -> None:
        self.device = device
        self.seed = seed
        self.use_surrogate = use_surrogate
        self._model = None
        self._init_backend()

    def _init_backend(self) -> None:
        if self.use_surrogate:
            self._model = MockTabPFNSurrogate(seed=self.seed)
            return

        try:
            from tfm_interfaces import create_tfm

            self._model = create_tfm("tabpfn3", task="regression", device=self.device)
            logger.info("Initialized real TabPFN3 backend on %s", self.device)
        except Exception as exc:
            logger.warning("Failed to initialize TabPFN3 (%s). Using CPU surrogate.", exc)
            self._model = MockTabPFNSurrogate(seed=self.seed)

    def predict_in_context(
        self,
        X_context: np.ndarray,
        y_context: np.ndarray,
        X_query: np.ndarray,
    ) -> np.ndarray:
        """Fit on in-context prompt table and infer query outcomes."""
        self._model.fit(X_context, y_context)
        preds = self._model.predict(X_query)
        return np.asarray(preds, dtype=float)


class RidgeAdapterBaseline:
    """Parametric calibration baseline: fits base on source, fits affine adapter on probes."""

    def __init__(self, seed: int = 42) -> None:
        self.base_model = Ridge(alpha=1.0, random_state=seed)
        self.adapter = Ridge(alpha=0.1, random_state=seed)
        self._fitted_base = False

    def fit_source(self, X_source: np.ndarray, y_source: np.ndarray) -> None:
        self.base_model.fit(X_source, y_source)
        self._fitted_base = True

    def fit_adapter_and_predict(
        self,
        X_probes: np.ndarray | None,
        y_probes: np.ndarray | None,
        X_query: np.ndarray,
    ) -> np.ndarray:
        base_query_preds = self.base_model.predict(X_query)
        if X_probes is None or len(X_probes) == 0:
            return base_query_preds

        base_probe_preds = self.base_model.predict(X_probes).reshape(-1, 1)
        self.adapter.fit(base_probe_preds, y_probes)
        calibrated = self.adapter.predict(base_query_preds.reshape(-1, 1))
        return np.asarray(calibrated, dtype=float)


class MLPFineTuneBaseline:
    """Few-shot fine-tuning baseline: pretrains MLP on source, fine-tunes on probes."""

    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.mlp = MLPRegressor(
            hidden_layer_sizes=(64, 32),
            max_iter=100,
            random_state=seed,
            warm_start=True,
        )

    def fit_source(self, X_source: np.ndarray, y_source: np.ndarray) -> None:
        self.mlp.fit(X_source, y_source)

    def finetune_and_predict(
        self,
        X_probes: np.ndarray | None,
        y_probes: np.ndarray | None,
        X_query: np.ndarray,
    ) -> np.ndarray:
        if X_probes is not None and len(X_probes) >= 2:
            # Fine-tune a few iterations on small probe set
            self.mlp.max_iter += 20
            self.mlp.fit(X_probes, y_probes)
        return self.mlp.predict(X_query)
