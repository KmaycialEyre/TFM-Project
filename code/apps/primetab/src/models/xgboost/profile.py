"""Record CPU/thread configuration; tree models have no neural batch size."""

from __future__ import annotations

from typing import Any

from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.state import UnitLock, UnitState


def profile(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    output = config.run_root / "profiles" / "xgboost" / "batch_profile.json"
    spec = config.model("xgboost")
    signature = stable_hash(spec)
    state = UnitState(config.run_root, "xgboost/profile")
    if not force and state.is_complete(signature, [output]):
        return read_json(output)
    with UnitLock(state.lock_path):
        state.start(signature)
        result = {
            "signature": signature,
            "device": "cpu",
            "n_jobs": int(spec["n_jobs"]),
            "selected": {"pretrain": None, "fine_tune": None, "predict": int(spec["predict_batch_size"])},
            "note": "XGBoost hist training does not expose a neural mini-batch size",
        }
        atomic_json(output, result)
        state.complete(outputs={"profile": str(output)}, metrics={"n_jobs": result["n_jobs"]})
        return result
