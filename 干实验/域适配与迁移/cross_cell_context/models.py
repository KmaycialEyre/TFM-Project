"""Prediction models and metrics copied into the xudongran experiment scope."""

from __future__ import annotations

import gc
from collections.abc import Mapping
from typing import Any

import numpy as np
from tfm_pe.modules.tfm_backends import create_model_factory
from scipy.stats import spearmanr
from sklearn.compose import TransformedTargetRegressor
from sklearn.ensemble import RandomForestRegressor
from sklearn.impute import SimpleImputer
from sklearn.linear_model import ElasticNet
from sklearn.metrics import mean_absolute_error
from sklearn.neural_network import MLPRegressor
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from xgboost import XGBRegressor


def score_regression(y_true: np.ndarray, prediction: np.ndarray) -> dict[str, float]:
    prediction = np.asarray(prediction, dtype=float).reshape(-1)
    y_true = np.asarray(y_true, dtype=float).reshape(-1)
    if prediction.shape != y_true.shape or not np.isfinite(prediction).all():
        raise ValueError("prediction is non-finite or misaligned")
    correlation = float(spearmanr(y_true, prediction).statistic)
    return {
        "spearman": correlation,
        "mse": float(np.mean(np.square(y_true - prediction))),
        "mae": float(mean_absolute_error(y_true, prediction)),
    }


def tabpfn_factory(
    backend_spec: Mapping[str, Any],
    *,
    device: str,
):
    spec = {**backend_spec, "kwargs": dict(backend_spec.get("kwargs", {}))}
    spec["kwargs"]["device"] = device
    return create_model_factory(spec)


def tabpfn_predict(
    factory,
    X_context: np.ndarray,
    y_context: np.ndarray,
    X_query: np.ndarray,
) -> np.ndarray:
    model = factory("regression")
    model.fit(X_context, y_context)
    prediction = np.asarray(model.predict(X_query), dtype=float).reshape(-1)
    del model
    release_accelerator_memory()
    return prediction


def release_accelerator_memory() -> None:
    """Release dead estimators and cached CUDA blocks between search candidates."""

    gc.collect()
    try:
        import torch

        torch.cuda.empty_cache()
    except (ImportError, RuntimeError):
        pass


def conventional_models() -> dict[str, Any]:
    """Wangheyi's fixed smoke baselines, kept local to this experiment."""

    return {
        "ElasticNet": make_pipeline(
            SimpleImputer(strategy="median"),
            StandardScaler(),
            ElasticNet(alpha=0.01, l1_ratio=0.1, max_iter=20_000, random_state=42),
        ),
        "RandomForest": make_pipeline(
            SimpleImputer(strategy="median"),
            RandomForestRegressor(
                n_estimators=160,
                min_samples_leaf=2,
                max_features=0.8,
                n_jobs=-1,
                random_state=42,
            ),
        ),
        "XGBoost": make_pipeline(
            SimpleImputer(strategy="median"),
            XGBRegressor(
                n_estimators=260,
                max_depth=6,
                learning_rate=0.05,
                subsample=0.8,
                colsample_bytree=0.9,
                objective="reg:squarederror",
                tree_method="hist",
                n_jobs=8,
                random_state=42,
            ),
        ),
        "SmallMLP": TransformedTargetRegressor(
            regressor=make_pipeline(
                SimpleImputer(strategy="median"),
                StandardScaler(),
                MLPRegressor(
                    hidden_layer_sizes=(96, 48),
                    early_stopping=True,
                    validation_fraction=0.15,
                    max_iter=250,
                    batch_size=128,
                    random_state=42,
                ),
            ),
            transformer=StandardScaler(),
        ),
    }
