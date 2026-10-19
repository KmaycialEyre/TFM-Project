"""Static capability and one-forward-pass audit for every enabled model."""

from __future__ import annotations

import time
from typing import Any

import torch
from models.data import ExperimentData
from models.deepprime.model import build_model as build_deepprime
from models.deepprime.model import tensors as deepprime_tensors
from models.mlp.model import UnifiedMLP
from models.mlp.model import tensors as mlp_tensors
from models.oped.model import build_model as build_oped
from models.oped.model import tensors as oped_tensors
from models.pridict2_74bp.model import build_model as build_pridict
from models.pridict2_74bp.model import tensors as pridict_tensors
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.state import UnitLock, UnitState


def run(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    output = config.run_root / "audit" / "models.json"
    signature = stable_hash({"models": config.models, "features": config.experiment["features"]})
    state = UnitState(config.run_root, "audit_models")
    if not force and state.is_complete(signature, [output]):
        return read_json(output)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            data = ExperimentData.load(config)
            sample = data.source("source_train").iloc[:8].reset_index(drop=True)
            transformer = SourceFeatureTransformer.fit(
                data.source("source_train").iloc[:4096], data.contract
            )
            builders = {
                "mlp": (
                    lambda: UnifiedMLP(
                        data.contract.encoded_width,
                        hidden_dims=config.model("mlp")["hidden_dims"],
                        dropout=config.model("mlp")["dropout"],
                    ),
                    mlp_tensors,
                ),
                "oped": (lambda: build_oped(config, data.contract.encoded_width), oped_tensors),
                "deepprime": (
                    lambda: build_deepprime(config, data.contract.encoded_width),
                    deepprime_tensors,
                ),
                "pridict2_74bp": (
                    lambda: build_pridict(config, data.contract.encoded_width),
                    pridict_tensors,
                ),
            }
            reports: dict[str, Any] = {}
            for name, spec in config.models.items():
                started = time.perf_counter()
                if not spec.get("enabled", False):
                    reports[name] = {"enabled": False, "status": "skipped", "reason": spec.get("reason")}
                    continue
                if name == "xgboost":
                    reports[name] = {
                        "enabled": True,
                        "status": "ready",
                        "implementation": "open_source_xgboost_with_explicit_booster_continuation",
                        "raw_feature_width": len(data.contract.columns),
                        "numeric_input_width": data.contract.encoded_width,
                        "output_width": 1,
                    }
                    continue
                model_factory, tensor_factory = builders[name]
                model = model_factory().eval()
                packed = tensor_factory(sample, transformer)
                with torch.inference_mode():
                    prediction = model(*packed).reshape(-1)
                if prediction.shape != (len(sample),) or not torch.isfinite(prediction).all():
                    raise RuntimeError(f"{name} failed finite scalar forward audit")
                reports[name] = {
                    "enabled": True,
                    "status": "ready",
                    "raw_feature_width": len(data.contract.columns),
                    "numeric_input_width": 0 if name == "oped" else data.contract.encoded_width,
                    "output_width": 1,
                    "input_tensor_shapes": [list(value.shape) for value in packed],
                    "parameter_count": sum(parameter.numel() for parameter in model.parameters()),
                    "adapted_unified_input": name in {"deepprime", "pridict2_74bp"},
                    "elapsed_seconds": time.perf_counter() - started,
                }
            report = {
                "signature": signature,
                "feature_contract": data.contract.name,
                "raw_feature_width": len(data.contract.columns),
                "encoded_feature_width": data.contract.encoded_width,
                "categorical_encoding": "fixed_position_dna_one_hot",
                "models": reports,
            }
            atomic_json(output, report)
            state.complete(outputs={"audit": str(output)}, metrics={"ready": sum(v["status"] == "ready" for v in reports.values())})
            return report
        except BaseException as error:
            state.fail(error)
            raise
