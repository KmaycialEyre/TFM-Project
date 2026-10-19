"""Real TabPFN independent context-pair batching and controlled calibration baselines."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import copy
import sys
from pathlib import Path

import numpy as np
from sklearn.linear_model import Ridge
from sklearn.neural_network import MLPRegressor

ROOT = REPOSITORY_ROOT
for path in (ROOT / 'code/src', ROOT / "code/src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


class MockTabPFNSurrogate:
    """Explicit synthetic smoke-test backend only."""

    def __init__(self, seed=42):
        self.regressor = Ridge(alpha=1.0, random_state=seed)

    def fit(self, X, y):
        self.regressor.fit(X, y)

    def predict(self, X):
        return self.regressor.predict(X)


def create_pair_model(
    device, context_size, model_path, n_estimators=8, seed=42, precision="auto", fast_numeric=True
):
    """Reuse the existing v6 pair engine; adapt device placement for this experiment."""
    import torch
    from tfm_pe.experiments.hek293t_cross_cell_adaptation.tfm.tabpfn3_batch import (
        TabPFN3ContextBatchRegressor,
    )
    from tabpfn import TabPFNRegressor

    if device not in tuple(f"cuda:{i}" for i in range(8)):
        raise ValueError("Only physical GPUs 0 through 7 are authorized")
    torch.cuda.set_device(device)
    if not Path(model_path).is_file():
        raise FileNotFoundError(model_path)

    # Its old experiment constructor restricts devices to 4-7. A narrow adapter
    # initializes the same estimator without changing that experiment's contract.
    class CalibrationPairModel(TabPFN3ContextBatchRegressor):
        def __init__(self):
            self.context_budget = context_size
            self.model_path = Path(model_path)
            self.estimator = TabPFNRegressor(
                model_path=model_path,
                device=device,
                n_estimators=n_estimators,
                auto_scale_n_estimators=False,
                random_state=seed,
                show_progress_bar=False,
                fit_mode="fit_with_cache",
                memory_saving_mode=False,
                inference_precision=torch.float32 if precision == "float32" else precision,
                keep_cache_on_device=True,
                n_preprocessing_jobs=1,
            )

    model = CalibrationPairModel()
    model.estimator.pair_save_peak_memory_factor = None
    if fast_numeric:
        from tfm_pe.experiments.cross_literature_calibration.numeric_clean import enable_numeric_cleaning

        enable_numeric_cleaning(model.estimator)
    return model


class TabPFNCalibrationModel:
    """Compatibility API, with explicit surrogate opt-in and no automatic fallback."""

    def __init__(self, device="cuda:3", seed=42, use_surrogate=False):
        if use_surrogate:
            self._model = MockTabPFNSurrogate(seed)
        else:
            from tfm_pe.tfm_interfaces import create_tfm

            self._model = create_tfm("tabpfn3", task="regression", device=device, random_state=seed)

    def predict_in_context(self, X_context, y_context, X_query):
        self._model.fit(X_context, y_context)
        return np.asarray(self._model.predict(X_query), dtype=float)


class RidgeAdapterBaseline:
    def __init__(self, seed=42):
        self.base_model = Ridge(alpha=1.0, random_state=seed)

    def fit_source(self, X_source, y_source):
        self.base_model.fit(X_source, y_source)

    def fit_adapter_and_predict(self, X_probes, y_probes, X_query):
        pred = self.base_model.predict(X_query)
        if X_probes is None or len(X_probes) == 0:
            return pred
        adapter = Ridge(alpha=0.1)
        adapter.fit(self.base_model.predict(X_probes).reshape(-1, 1), y_probes)
        return adapter.predict(pred.reshape(-1, 1))


class MLPFineTuneBaseline:
    def __init__(self, seed=42):
        self.mlp = MLPRegressor(
            hidden_layer_sizes=(64, 32),
            max_iter=100,
            random_state=seed,
            warm_start=True,
            early_stopping=False,
        )

    def fit_source(self, X_source, y_source):
        self.mlp.fit(X_source, y_source)
        self.source_state = copy.deepcopy(self.mlp)

    def finetune_and_predict(self, X_probes, y_probes, X_query):
        model = copy.deepcopy(self.source_state)
        if X_probes is not None and len(X_probes) >= 2:
            model.max_iter = 20
            model.fit(X_probes, y_probes)
        return model.predict(X_query)
