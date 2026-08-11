"""XGBoost construction and atomic serialization."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import joblib
from xgboost import XGBRegressor


def build_source_model(parameters: dict[str, Any], *, n_jobs: int, seed: int) -> XGBRegressor:
    return XGBRegressor(
        **parameters,
        objective="reg:squarederror",
        tree_method="hist",
        device="cpu",
        n_jobs=int(n_jobs),
        random_state=int(seed),
    )


def build_continuation_model(
    source_parameters: dict[str, Any],
    adaptation_parameters: dict[str, Any],
    *,
    n_jobs: int,
    seed: int,
) -> XGBRegressor:
    values = dict(source_parameters)
    values.update(
        n_estimators=int(adaptation_parameters["additional_trees"]),
        learning_rate=float(adaptation_parameters["learning_rate"]),
        max_depth=int(adaptation_parameters["max_depth"]),
    )
    return build_source_model(values, n_jobs=n_jobs, seed=seed)


def atomic_joblib_dump(value: Any, path: str | Path) -> None:
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_name(f".{destination.name}.{os.getpid()}.tmp")
    try:
        joblib.dump(value, temporary, compress=3)
        os.replace(temporary, destination)
    finally:
        if temporary.exists():
            temporary.unlink()


def load_model(path: str | Path) -> XGBRegressor:
    value = joblib.load(Path(path))
    if not isinstance(value, XGBRegressor):
        raise TypeError(f"checkpoint is not an XGBRegressor: {path}")
    return value
