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


def pretrain(
    config: ExperimentConfig, data: ExperimentData, *, force: bool = False
) -> dict[str, Any]:
    root = config.run_root / "models" / "mlp" / "pretrain"
    manifest_path = root / "manifest.json"
    history_path = root / "history.json"
    search_result = read_json(config.run_root / "models" / "mlp" / "source_search" / "best.json")
    best = search_result["best"]
    search_spec = config.search["mlp"]
    max_epochs = int(search_spec["final_max_epochs"])
    patience = int(search_spec["patience"])
    protocol = "source_group_validation_early_stopping_v1"
    signature = stable_hash(
        {
            "best": best,
            "model": config.model("mlp"),
            "rows": 360809,
            "protocol": protocol,
            "max_epochs": max_epochs,
            "patience": patience,
        }
    )
    state = UnitState(config.run_root, "mlp/pretrain")
    if not force and state.is_complete(
        signature, [manifest_path, history_path, root / "best.pt", root / "transformer.npz"]
    ):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            train = data.source("source_train")
            validation = data.source("source_validation")
            source_rows = len(train) + len(validation)
            if source_rows != 360_809:
                raise ValueError(
                    f"HEK293T train/validation split requires 360809 rows, found {source_rows}"
                )
            if not len(validation):
                raise ValueError("HEK293T validation split is empty")
            transformer = SourceFeatureTransformer.fit(train, data.contract)
            transformer.save(root / "transformer.npz")
            model = build_model(config, data.contract.encoded_width)
            batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "pretrain",
                int(config.model("mlp")["pretrain_batch_size"]),
            )
            result = fit_torch_regressor(
                model,
                tensors(train, transformer),
                data.labels(train),
                validation_tensors=tensors(validation, transformer),
                validation_y=data.labels(validation),
                fit=TorchFitConfig(
                    epochs=max_epochs,
                    batch_size=batch_size,
                    learning_rate=float(best["parameters"]["learning_rate"]),
                    weight_decay=float(best["parameters"]["weight_decay"]),
                    patience=patience,
                    seed=int(config.search["source_search_seed"]),
                    device=str(config.model("mlp")["device"]),
                ),
                checkpoint_dir=root,
                checkpoint_metadata={
                    **checkpoint_model_identity("mlp", data.contract),
                    "phase": "source_train_validation_pretrain",
                    "protocol": protocol,
                    "parameters": best["parameters"],
                    "max_epochs": max_epochs,
                    "patience": patience,
                    "source_train_rows": len(train),
                    "source_validation_rows": len(validation),
                    "signature": signature,
                },
                resume=not force,
                heartbeat=state.heartbeat,
            )
            epochs_ran = int(result.history[-1]["epoch"])
            atomic_json(
                history_path,
                {
                    "protocol": protocol,
                    "max_epochs": max_epochs,
                    "patience": patience,
                    "best_epoch": result.best_epoch,
                    "best_validation_spearman": result.best_spearman,
                    "history": result.history,
                },
            )
            manifest = {
                "format": "xudongran.mlp_f1_pretrain.v2",
                "signature": signature,
                "protocol": protocol,
                "source_rows": source_rows,
                "source_train_rows": len(train),
                "source_validation_rows": len(validation),
                "max_epochs": max_epochs,
                "patience": patience,
                "epochs": epochs_ran,
                "epochs_ran": epochs_ran,
                "best_epoch": result.best_epoch,
                "stopped_early": epochs_ran < max_epochs,
                "stop_reason": "patience" if epochs_ran < max_epochs else "max_epochs",
                "parameters": best["parameters"],
                "search_validation_spearman": best["validation_spearman"],
                "source_validation_spearman": result.best_spearman,
                "batch_size": batch_size,
                "elapsed_seconds": time.perf_counter() - started,
                "peak_memory_bytes": result.peak_memory_bytes,
                "checkpoint": str(root / "best.pt"),
                "checkpoint_sha256": sha256_file(root / "best.pt"),
                "transformer": str(root / "transformer.npz"),
                "history": str(history_path),
            }
            atomic_json(manifest_path, manifest)
            state.complete(
                outputs={
                    "manifest": str(manifest_path),
                    "checkpoint": manifest["checkpoint"],
                    "history": str(history_path),
                },
                metrics={
                    "validation_spearman": result.best_spearman,
                    "best_epoch": result.best_epoch,
                    "epochs_ran": epochs_ran,
                },
            )
            prune_training_checkpoints(root, keep_best=True)
            notify(
                config.run_root,
                "model_pretrain_completed",
                "MLP HEK293T预训练完成",
                f"train_rows={len(train)} validation_rows={len(validation)} validation_spearman={result.best_spearman:.4f} best_epoch={result.best_epoch} epochs_ran={epochs_ran}/{max_epochs} patience={patience} stop_reason={manifest['stop_reason']} elapsed={manifest['elapsed_seconds'] / 3600:.2f}h checkpoint={root / 'best.pt'} sha256={manifest['checkpoint_sha256']}",
                metadata=manifest,
            )
            return manifest
        except BaseException as error:
            state.fail(error)
            notify(
                config.run_root,
                "task_failed",
                "MLP预训练失败",
                f"{type(error).__name__}: {error}; state={state.path}",
            )
            raise
