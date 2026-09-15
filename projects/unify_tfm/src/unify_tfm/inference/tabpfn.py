"""A GPU-resident TabPFN engine with independent preprocessing per context.

The resident backend reuses the monorepo's audited direct forward with exactly
one context and all its queries. No fitted transforms cross context boundaries.
The public backend is available as the numerical reference and portable fallback
selected explicitly by the caller.
"""
from __future__ import annotations

import os
import sys
from importlib.metadata import version
from pathlib import Path

import numpy as np


def default_weights() -> Path:
    configured = os.environ.get('TFM_TABPFN_WEIGHTS')
    if configured:
        return Path(configured)
    cache = os.environ.get('TABPFN_MODEL_CACHE_DIR', '/home/z/Projects/TabPFN/weights')
    return Path(cache) / 'tabpfn-v3-regressor-v3_default.ckpt'


def constant_feature_prediction(X, y, query_count):
    """An explicit observed-only empirical predictor when no feature varies.

    TabPFN removes every constant input column and cannot process this context.
    No relation between candidate features and outcomes can be learned here.
    The interval is the empirical 10th--90th percentile of observed outcomes.
    """
    if not np.all(X == X[:1]):
        return None
    low, high = np.quantile(y, [.1, .9])
    return (np.full(query_count, float(np.mean(y, dtype=np.float64))),
            np.full(query_count, float((high - low) / 2)))


class TabPFNEngine:
    def __init__(self, device='cuda:0', model_path=None, n_estimators=8,
                 backend='resident', seed=42):
        import torch
        from tabpfn import TabPFNRegressor

        if backend not in {'resident', 'public'}:
            raise ValueError(f'Unknown backend: {backend}')
        if device not in {'cuda:0', 'cuda:1', 'cuda:2'}:
            raise ValueError('Use an authorized GPU: cuda:0, cuda:1 or cuda:2')
        if not torch.cuda.is_available():
            raise RuntimeError('CUDA is required for these experiments')
        visible = os.environ.get('CUDA_VISIBLE_DEVICES')
        if visible is not None and any(x.strip() not in {'0', '1', '2'} for x in visible.split(',')):
            raise ValueError('CUDA_VISIBLE_DEVICES must be a subset of physical GPUs 0,1,2')
        model_path = Path(model_path or default_weights()).resolve()
        if not model_path.is_file():
            raise FileNotFoundError(f'TabPFN weights missing: {model_path}')
        torch.cuda.set_device(device)
        torch.set_num_threads(4)
        self.device, self.backend = device, backend
        self.last_prediction_kind = 'unfitted'
        self.model = TabPFNRegressor(
            model_path=model_path, device=device, n_estimators=n_estimators,
            auto_scale_n_estimators=False, random_state=seed, fit_mode='fit_preprocessors',
            inference_precision=torch.float32, memory_saving_mode=False,
            n_preprocessing_jobs=1, show_progress_bar=False,
        )
        self.forward = None
        if backend == 'resident':
            if version('tabpfn') != '8.2.0':
                raise RuntimeError('Resident backend audited with tabpfn==8.2.0; use --backend public')
            root = Path(__file__).resolve().parents[5]
            legacy = root / 'workspace/xudongran'
            if not legacy.is_dir():
                raise RuntimeError('Resident backend requires this monorepo; use --backend public')
            sys.path.insert(0, str(legacy))
            from experiments.hek293t_cross_cell_adaptation.tfm.tabpfn3_batch import (
                _predict_regression_context_group_direct,
            )
            from experiments.cross_literature_calibration.numeric_clean import enable_numeric_cleaning
            enable_numeric_cleaning(self.model)
            self.model.pair_collect_uncertainty = True
            self.model.pair_save_peak_memory_factor = None
            self.forward = _predict_regression_context_group_direct

    def predict_context(self, X, y, queries, seed=42):
        X = np.asarray(X, dtype=np.float32)
        y = np.asarray(y, dtype=np.float32).reshape(-1)
        queries = np.asarray(queries, dtype=np.float32)
        if X.ndim != 2 or queries.ndim != 2 or X.shape[1] != queries.shape[1]:
            raise ValueError('Context and query feature widths must match')
        if len(X) != len(y) or len(y) == 0:
            raise ValueError('Nonempty, aligned context is required')
        if not all(np.isfinite(v).all() for v in (X, y, queries)):
            raise ValueError('Inference requires finite numeric data')
        if len(queries) == 0:
            self.last_prediction_kind = 'empty_query'
            return np.empty(0), np.empty(0)
        if np.unique(y).size == 1:
            self.last_prediction_kind = 'constant_observed_target'
            return np.full(len(queries), float(y[0])), np.zeros(len(queries))
        constant = constant_feature_prediction(X, y, len(queries))
        if constant is not None:
            self.last_prediction_kind = 'constant_features_observed_empirical'
            return constant
        self.last_prediction_kind = f'tabpfn_{self.backend}'
        if self.backend == 'public':
            self.model.random_state = seed
            self.model.fit(X, y)
            output = self.model.predict(queries, output_type='main', quantiles=[.1, .9])
            mean = np.asarray(output['mean'])
            width = (np.asarray(output['quantiles'][1]) - np.asarray(output['quantiles'][0])) / 2
        else:
            result, _, _, _ = self.forward(
                self.model, contexts=[X], targets=[y], queries=queries[None], seeds=[seed],
            )
            mean = result[0]
            width = self.model.pair_uncertainty_half_widths[0].copy()
        if not np.isfinite(mean).all() or not np.isfinite(width).all() or (width < 0).any():
            raise FloatingPointError('Invalid TabPFN prediction distribution')
        return mean, width


def with_domain(X, target: bool):
    return np.column_stack([X, np.full(len(X), int(target))]).astype(np.float32)
