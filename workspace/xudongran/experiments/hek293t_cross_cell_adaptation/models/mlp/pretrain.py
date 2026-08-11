"""Final full-HEK293T MLP pretraining."""

from __future__ import annotations

import time
from typing import Any

from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    prune_training_checkpoints,
    selected_batch_size,
)
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, read_json, sha256_file, stable_hash
from pipeline.notifications import notify
from pipeline.schema import checkpoint_model_identity
from pipeline.state import UnitLock, UnitState

from .model import tensors
from .search import build_model


def pretrain(config: ExperimentConfig, data: ExperimentData, *, force: bool = False) -> dict[str, Any]:
    root = config.run_root / "models" / "mlp" / "pretrain"
    manifest_path = root / "manifest.json"
    search_result = read_json(config.run_root / "models" / "mlp" / "source_search" / "best.json")
    best = search_result["best"]
    signature = stable_hash({"best": best, "model": config.model("mlp"), "rows": 360809})
    state = UnitState(config.run_root, "mlp/pretrain")
    if not force and state.is_complete(signature, [manifest_path, root / "best.pt", root / "transformer.npz"]):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            source = data.source()
            if len(source) != 360_809:
                raise ValueError(f"full HEK293T pretraining requires 360809 rows, found {len(source)}")
            transformer = SourceFeatureTransformer.fit(source, data.contract)
            transformer.save(root / "transformer.npz")
            model = build_model(config, data.contract.encoded_width)
            epochs = max(1, int(best["best_epoch"]))
            batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "pretrain",
                int(config.model("mlp")["pretrain_batch_size"]),
            )
            result = fit_torch_regressor(
                model,
                tensors(source, transformer),
                data.labels(source),
                validation_tensors=None,
                validation_y=None,
                fit=TorchFitConfig(
                    epochs=epochs,
                    batch_size=batch_size,
                    learning_rate=float(best["parameters"]["learning_rate"]),
                    weight_decay=float(best["parameters"]["weight_decay"]),
                    patience=epochs,
                    seed=int(config.search["source_search_seed"]),
                    device=str(config.model("mlp")["device"]),
                ),
                checkpoint_dir=root,
                checkpoint_metadata={
                    **checkpoint_model_identity("mlp", data.contract),
                    "phase": "full_source_pretrain",
                    "parameters": best["parameters"],
                    "epochs": epochs,
                    "source_rows": len(source),
                    "signature": signature,
                },
                resume=not force,
                heartbeat=state.heartbeat,
            )
            manifest = {
                "format": "xudongran.mlp_f1_pretrain.v1",
                "signature": signature,
                "source_rows": len(source),
                "epochs": epochs,
                "parameters": best["parameters"],
                "source_validation_spearman": best["validation_spearman"],
                "batch_size": batch_size,
                "elapsed_seconds": time.perf_counter() - started,
                "peak_memory_bytes": result.peak_memory_bytes,
                "checkpoint": str(root / "best.pt"),
                "checkpoint_sha256": sha256_file(root / "best.pt"),
                "transformer": str(root / "transformer.npz"),
            }
            atomic_json(manifest_path, manifest)
            state.complete(outputs={"manifest": str(manifest_path), "checkpoint": manifest["checkpoint"]})
            prune_training_checkpoints(root, keep_best=True)
            notify(
                config.run_root,
                "model_pretrain_completed",
                "MLP HEK293T预训练完成",
                f"rows={len(source)} validation_spearman={best['validation_spearman']:.4f} epochs={epochs} elapsed={manifest['elapsed_seconds'] / 3600:.2f}h checkpoint={root / 'best.pt'} sha256={manifest['checkpoint_sha256']}",
                metadata=manifest,
            )
            return manifest
        except BaseException as error:
            state.fail(error)
            notify(config.run_root, "task_failed", "MLP预训练失败", f"{type(error).__name__}: {error}; state={state.path}")
            raise
