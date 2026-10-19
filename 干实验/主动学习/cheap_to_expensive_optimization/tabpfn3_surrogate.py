"""Strict TabPFN3 backend for the full OptiPrime replay."""

from unify_tfm.inference.tabpfn import default_weights

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

import numpy as np

ROOT = REPOSITORY_ROOT
sys.path.insert(0, str(ROOT / "code/src"))
from tfm_pe.experiments.cross_literature_calibration.models import create_pair_model
from models import BaseSurrogate

DEFAULT_WEIGHTS = default_weights()


class TabPFN3Surrogate(BaseSurrogate):
    """Shared query-set inference; uncertainty is central 80% interval half-width."""

    def __init__(self, device="cuda:0", model_path=DEFAULT_WEIGHTS, n_estimators=1):
        if device not in [f"cuda:{i}" for i in range(4)]:
            raise ValueError("This run is restricted to physical GPUs 0, 1, 2, 3")
        self.model = create_pair_model(
            device, 1, model_path, n_estimators=n_estimators, seed=42, precision="float32"
        )
        self.model.estimator.pair_collect_uncertainty = True
        self.seed = 42
        self.context_x = None
        self.context_y = None
        self.audit = []

    def fit(self, X_context, y_context, domain_indicators=None):
        x, y = np.asarray(X_context, dtype=np.float32), np.asarray(y_context, dtype=np.float32)
        domains = np.ones(len(x)) if domain_indicators is None else np.asarray(domain_indicators)
        assert x.ndim == 2 and y.shape == (len(x),) and len(x) > 0
        assert domains.shape == (len(x),) and np.isin(domains, [0, 1]).all()
        assert np.isfinite(x).all() and np.isfinite(y).all()
        self.context_x = np.column_stack([x, domains]).astype(np.float32)
        self.context_y = y.copy()
        self.model.context_budget = len(x)
        self.audit.append(
            {"cheap_rows": int((domains == 0).sum()), "target_rows": int((domains == 1).sum())}
        )
        return self

    def predict(self, X_query):
        if self.context_x is None:
            raise RuntimeError("fit must be called before prediction")
        query = np.asarray(X_query, dtype=np.float32)
        augmented = np.column_stack([query, np.ones(len(query))]).astype(np.float32)
        result = self.model.predict_query_sets(
            [self.context_x], [self.context_y], augmented[None], model_seeds=[self.seed]
        )
        mean = result.predictions[0]
        width = result.uncertainty_half_widths[0]
        assert np.isfinite(mean).all() and np.isfinite(width).all() and (width >= 0).all()
        return mean, width

    def release(self):
        self.model.release()
