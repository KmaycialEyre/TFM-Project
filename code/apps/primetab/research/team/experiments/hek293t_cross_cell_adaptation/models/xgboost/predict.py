"""Target prediction for the continued XGBoost model."""

from __future__ import annotations

import time
from typing import Any

import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState

from .model import load_model


def predict(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    adapted_root = config.run_root / "models" / "xgboost" / "targets" / cell / f"seed_{seed}" / "fine_tune"
    manifest = read_json(adapted_root / "manifest.json")
    output = config.run_root / "predictions" / "xgboost" / cell / f"seed_{seed}.parquet"
    result_path = output.with_suffix(".json")
    signature = stable_hash({"manifest": manifest, "cell": cell, "seed": seed})
    state = UnitState(config.run_root, f"xgboost/predict/{cell}/{seed}")
    if not force and state.is_complete(signature, [output, result_path]):
        return read_json(result_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            test = data.target_unlabeled(cell, seed)
            model = load_model(adapted_root / "model.joblib")
            transformer = SourceFeatureTransformer.load(
                config.run_root / "models" / "xgboost" / "pretrain" / "transformer.npz"
            )
            prediction = model.predict(transformer.impute(test))
            frame = pd.DataFrame({ROW_ID: test[ROW_ID].astype(str), "prediction": prediction})
            atomic_parquet(frame, output)
            result = {
                "model": "xgboost",
                "cell": cell,
                "seed": seed,
                "rows": len(frame),
                "prediction_path": str(output),
                "elapsed_seconds": time.perf_counter() - started,
                "fine_tune_manifest": manifest,
            }
            atomic_json(result_path, result)
            state.complete(outputs={"predictions": str(output), "result": str(result_path)})
            return result
        except BaseException as error:
            state.fail(error)
            raise
