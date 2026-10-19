"""Chunk-safe target prediction for the MLP."""

from __future__ import annotations

import time
from typing import Any

import pandas as pd
from models.base import predict_torch_regressor, selected_batch_size
from models.data import ExperimentData
from pipeline.checkpoints import load_torch_checkpoint
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState

from .model import tensors
from .search import build_model


def predict(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    adapted_root = config.run_root / "models" / "mlp" / "targets" / cell / f"seed_{seed}" / "fine_tune"
    manifest = read_json(adapted_root / "manifest.json")
    checkpoint = load_torch_checkpoint(adapted_root / "best.pt")
    output = config.run_root / "predictions" / "mlp" / cell / f"seed_{seed}.parquet"
    result_path = output.with_suffix(".json")
    signature = stable_hash({"checkpoint": checkpoint["metadata"], "cell": cell, "seed": seed})
    state = UnitState(config.run_root, f"mlp/predict/{cell}/{seed}")
    if not force and state.is_complete(signature, [output, result_path]):
        return read_json(result_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            test = data.target_unlabeled(cell, seed)
            transformer = SourceFeatureTransformer.load(
                config.run_root / "models" / "mlp" / "pretrain" / "transformer.npz"
            )
            model = build_model(config, data.contract.encoded_width)
            model.load_state_dict(checkpoint["model_state"])
            batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "predict",
                int(config.model("mlp")["predict_batch_size"]),
            )
            prediction = predict_torch_regressor(
                model,
                tensors(test, transformer),
                batch_size=batch_size,
                device=str(config.model("mlp")["device"]),
            )
            frame = pd.DataFrame({ROW_ID: test[ROW_ID].astype(str), "prediction": prediction})
            atomic_parquet(frame, output)
            result = {
                "model": "mlp",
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
