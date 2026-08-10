#!/usr/bin/env python3
"""Fit required conventional baselines on training cells and score only HeLa."""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
import pandas as pd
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

from tfm_pe.data.split_policy import SplitPolicy

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data/processed/deepprime_s2_pe2max"
OUTPUT = ROOT / "reports/smoke/baselines_HeLa.json"

FEATURES = [
    "PBS_length",
    "RTT_length",
    "extension_length",
    "edit_position",
    "edit_length",
    "right_homology_arm_length",
    "edit_type_substitution",
    "edit_type_insertion",
    "edit_type_deletion",
    "Tm1",
    "Tm2",
    "Tm2new",
    "Tm3",
    "Tm4",
    "TmD",
    "GC_count_PBS",
    "GC_count_RTT",
    "GC_count_extension",
    "GC_fraction_PBS_percent",
    "GC_fraction_RTT_percent",
    "GC_fraction_extension_percent",
    "MFE_extension",
    "MFE_spacer",
    "DeepSpCas9_score",
]


def models() -> dict:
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


def main() -> int:
    policy = SplitPolicy.from_yaml(ROOT / "configs/splits.yaml")
    train = pd.read_parquet(DATA_DIR / "train_HEK293T_A549.parquet")
    validation = pd.read_parquet(DATA_DIR / "cross_cell_validation_HeLa.parquet")
    policy.assert_fit_frame(train, purpose="conventional baseline smoke fit")
    if set(validation["cell_line"]) != {policy.validation_cell}:
        raise ValueError("Smoke validation data are not exclusively HeLa")
    if any(name in FEATURES for name in ("cell_line", "source_dataset_id", "upstream_fold")):
        raise ValueError("Forbidden lineage or cell feature entered the baseline feature set")

    X_train = train[FEATURES]
    y_train = train["editing_efficiency"].to_numpy()
    X_validation = validation[FEATURES]
    y_validation = validation["editing_efficiency"].to_numpy()

    results = {}
    for name, estimator in models().items():
        fit_start = time.perf_counter()
        estimator.fit(X_train, y_train)
        fit_seconds = time.perf_counter() - fit_start
        predict_start = time.perf_counter()
        prediction = np.asarray(estimator.predict(X_validation))
        predict_seconds = time.perf_counter() - predict_start
        if not np.isfinite(prediction).all():
            raise ValueError(f"{name} produced non-finite predictions")
        results[name] = {
            "spearman_HeLa": float(spearmanr(y_validation, prediction).statistic),
            "mae_HeLa": float(mean_absolute_error(y_validation, prediction)),
            "fit_seconds": round(fit_seconds, 4),
            "predict_seconds": round(predict_seconds, 4),
        }
        print(name, results[name])

    report = {
        "status": "PASS",
        "purpose": "smoke test only; no hyperparameter search",
        "training_cells": list(policy.train_cells),
        "validation_cell": policy.validation_cell,
        "sealed_test_opened": False,
        "rows": {"train": len(train), "HeLa": len(validation)},
        "features": FEATURES,
        "results": results,
    }
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

