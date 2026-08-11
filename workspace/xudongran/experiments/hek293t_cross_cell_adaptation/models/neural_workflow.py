"""Reusable orchestration for sequence/neural baselines with model-local adapters."""

from __future__ import annotations

import copy
import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import torch
from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    median_best_epoch,
    predict_torch_regressor,
    profile_predict_batches,
    profile_train_batches,
    prune_training_checkpoints,
    selected_batch_size,
)
from models.data import ExperimentData
from pipeline.checkpoints import load_torch_checkpoint
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, sha256_file, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.notifications import notify
from pipeline.schema import GROUP_ID, ROW_ID, checkpoint_model_identity
from pipeline.state import UnitLock, UnitState
from sklearn.model_selection import GroupKFold
from torch import nn


@dataclass(frozen=True)
class NeuralAdapter:
    name: str
    build_model: Callable[[ExperimentConfig, int], nn.Module]
    tensors: Callable[[pd.DataFrame, SourceFeatureTransformer], tuple[torch.Tensor, ...]]


def source_search(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    output = config.run_root / "models" / name / "source_search"
    best_path = output / "best.json"
    signature = stable_hash({"model": config.model(name), "search": config.search[name]})
    state = UnitState(config.run_root, f"{name}/source_search")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            train = data.source("source_train")
            validation = data.source("source_validation")
            transformer = SourceFeatureTransformer.fit(train, data.contract)
            search_spec = config.search[name]
            rng = np.random.default_rng(int(config.search["source_search_seed"]))
            cap = min(
                int(search_spec.get("source_subset_rows", config.search["source_subset_rows"])),
                len(train),
            )
            train = train.iloc[
                np.sort(rng.choice(len(train), size=cap, replace=False))
            ].reset_index(drop=True)
            train_tensors = adapter.tensors(train, transformer)
            validation_tensors = adapter.tensors(validation, transformer)
            model_spec = config.model(name)
            batch_size = selected_batch_size(
                config.run_root, name, "pretrain", int(model_spec["pretrain_batch_size"])
            )
            records: list[dict[str, Any]] = []
            for index, parameters in enumerate(search_spec["candidates"]):
                candidate_dir = output / f"candidate_{index:02d}"
                result_path = candidate_dir / "result.json"
                prediction_path = candidate_dir / "validation_predictions.parquet"
                candidate_signature = stable_hash(
                    {"signature": signature, "candidate": index, "parameters": parameters}
                )
                candidate_state = UnitState(
                    config.run_root, f"{name}/source_search/candidate_{index:02d}"
                )
                if not force and candidate_state.is_complete(
                    candidate_signature,
                    [result_path, prediction_path, candidate_dir / "best.pt"],
                ):
                    record = read_json(result_path)
                    records.append(record)
                    continue
                with UnitLock(candidate_state.lock_path):
                    candidate_state.start(candidate_signature)
                    model = adapter.build_model(config, data.contract.encoded_width)
                    try:
                        result = fit_torch_regressor(
                            model,
                            train_tensors,
                            data.labels(train),
                            validation_tensors=validation_tensors,
                            validation_y=data.labels(validation),
                            fit=TorchFitConfig(
                                epochs=int(search_spec["search_epochs"]),
                                batch_size=batch_size,
                                learning_rate=float(parameters["learning_rate"]),
                                weight_decay=float(parameters["weight_decay"]),
                                patience=int(search_spec["patience"]),
                                seed=int(config.search["source_search_seed"]) + index,
                                device=str(model_spec["device"]),
                            ),
                            checkpoint_dir=candidate_dir,
                            checkpoint_metadata={
                                **checkpoint_model_identity(name, data.contract),
                                "phase": "source_search",
                                "candidate": index,
                                "parameters": parameters,
                                "signature": candidate_signature,
                            },
                            resume=not force,
                            heartbeat=lambda candidate_state=candidate_state, **progress: (
                                candidate_state.heartbeat(**progress)
                            ),
                        )
                        prediction = predict_torch_regressor(
                            model,
                            validation_tensors,
                            batch_size=selected_batch_size(
                                config.run_root,
                                name,
                                "predict",
                                int(model_spec["predict_batch_size"]),
                            ),
                            device=str(model_spec["device"]),
                        )
                        record = {
                            "candidate": index,
                            "parameters": parameters,
                            "best_epoch": result.best_epoch,
                            "epochs_ran": len(result.history),
                            "history": result.history,
                            "validation_spearman": result.best_spearman,
                            "elapsed_seconds": result.elapsed_seconds,
                            "peak_memory_bytes": result.peak_memory_bytes,
                            "batch_size": batch_size,
                        }
                        atomic_parquet(
                            pd.DataFrame(
                                {
                                    ROW_ID: validation[ROW_ID].astype(str),
                                    "prediction": prediction,
                                }
                            ),
                            prediction_path,
                        )
                        atomic_json(result_path, record)
                        candidate_state.complete(
                            outputs={
                                "result": str(result_path),
                                "predictions": str(prediction_path),
                                "checkpoint": str(candidate_dir / "best.pt"),
                            },
                            metrics=record,
                        )
                        prune_training_checkpoints(candidate_dir, keep_best=True)
                        records.append(record)
                    except BaseException as error:
                        candidate_state.fail(error)
                        raise
                state.heartbeat(candidate=index, total=len(search_spec["candidates"]))
            best = max(records, key=lambda value: float(value["validation_spearman"]))
            summary = {"signature": signature, "best": best, "candidates": records}
            atomic_json(best_path, summary)
            state.complete(outputs={"best": str(best_path)}, metrics=best)
            return summary
        except BaseException as error:
            state.fail(error)
            raise


def source_pretrain(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    root = config.run_root / "models" / name / "pretrain"
    manifest_path = root / "manifest.json"
    history_path = root / "history.json"
    best = read_json(config.run_root / "models" / name / "source_search" / "best.json")["best"]
    search_spec = config.search[name]
    max_epochs = int(search_spec["final_max_epochs"])
    patience = int(search_spec["patience"])
    protocol = "source_group_validation_early_stopping_v1"
    signature = stable_hash(
        {
            "best": best,
            "model": config.model(name),
            "rows": 360809,
            "protocol": protocol,
            "max_epochs": max_epochs,
            "patience": patience,
        }
    )
    state = UnitState(config.run_root, f"{name}/pretrain")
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
            model_spec = config.model(name)
            batch_size = selected_batch_size(
                config.run_root, name, "pretrain", int(model_spec["pretrain_batch_size"])
            )
            model = adapter.build_model(config, data.contract.encoded_width)
            result = fit_torch_regressor(
                model,
                adapter.tensors(train, transformer),
                data.labels(train),
                validation_tensors=adapter.tensors(validation, transformer),
                validation_y=data.labels(validation),
                fit=TorchFitConfig(
                    epochs=max_epochs,
                    batch_size=batch_size,
                    learning_rate=float(best["parameters"]["learning_rate"]),
                    weight_decay=float(best["parameters"]["weight_decay"]),
                    patience=patience,
                    seed=int(config.search["source_search_seed"]),
                    device=str(model_spec["device"]),
                ),
                checkpoint_dir=root,
                checkpoint_metadata={
                    **checkpoint_model_identity(name, data.contract),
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
                "format": f"xudongran.{name}_f1_pretrain.v2",
                "signature": signature,
                "protocol": protocol,
                "source_rows": source_rows,
                "source_train_rows": len(train),
                "source_validation_rows": len(validation),
                "parameters": best["parameters"],
                "search_validation_spearman": best["validation_spearman"],
                "source_validation_spearman": result.best_spearman,
                "max_epochs": max_epochs,
                "patience": patience,
                "epochs": epochs_ran,
                "epochs_ran": epochs_ran,
                "best_epoch": result.best_epoch,
                "stopped_early": epochs_ran < max_epochs,
                "stop_reason": "patience" if epochs_ran < max_epochs else "max_epochs",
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
                f"{name} HEK293T预训练完成",
                f"train_rows={len(train)} validation_rows={len(validation)} validation_spearman={result.best_spearman:.4f} best_epoch={result.best_epoch} epochs_ran={epochs_ran}/{max_epochs} patience={patience} stop_reason={manifest['stop_reason']} batch={batch_size} elapsed={manifest['elapsed_seconds'] / 3600:.2f}h checkpoint={root / 'best.pt'} sha256={manifest['checkpoint_sha256']}",
                metadata=manifest,
            )
            return manifest
        except BaseException as error:
            state.fail(error)
            notify(
                config.run_root,
                "task_failed",
                f"{name}预训练失败",
                f"{type(error).__name__}: {error}; state={state.path}",
            )
            raise


def adaptation_search(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    source_state: dict[str, Any],
    transformer: SourceFeatureTransformer,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    output = config.run_root / "models" / name / "targets" / cell / f"seed_{seed}" / "search"
    best_path = output / "best.json"
    candidates = config.search[name]["adaptation_candidates"]
    signature = stable_hash(
        {"cell": cell, "seed": seed, "source": source_state["metadata"], "candidates": candidates}
    )
    state = UnitState(config.run_root, f"{name}/adaptation_search/{cell}/{seed}")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            if cell == "HepG2":
                selected = global_adaptation_candidate(config, name, candidates)
                summary = {"signature": signature, "best": selected, "source": "global_non_hepg2"}
                atomic_json(best_path, summary)
                state.complete(outputs={"best": str(best_path)}, metrics=selected)
                return summary
            groups = adaptation[GROUP_ID].astype(str).to_numpy()
            splitter = GroupKFold(n_splits=min(4, len(np.unique(groups))))
            folds = list(splitter.split(adaptation, groups=groups))
            records: list[dict[str, Any]] = []
            model_spec = config.model(name)
            fine_tune_batch_size = selected_batch_size(
                config.run_root,
                name,
                "fine_tune",
                int(model_spec["fine_tune_batch_size"]),
            )
            predict_batch_size = selected_batch_size(
                config.run_root,
                name,
                "predict",
                int(model_spec["predict_batch_size"]),
            )
            for candidate_index, parameters in enumerate(candidates):
                candidate_root = output / f"candidate_{candidate_index:02d}"
                result_path = candidate_root / "result.json"
                prediction_path = candidate_root / "out_of_fold_predictions.parquet"
                candidate_signature = stable_hash(
                    {
                        "signature": signature,
                        "candidate": candidate_index,
                        "parameters": parameters,
                    }
                )
                candidate_state = UnitState(
                    config.run_root,
                    f"{name}/adaptation_search/{cell}/{seed}/candidate_{candidate_index:02d}",
                )
                if not force and candidate_state.is_complete(
                    candidate_signature, [result_path, prediction_path]
                ):
                    record = read_json(result_path)
                    records.append(record)
                    continue
                with UnitLock(candidate_state.lock_path):
                    candidate_state.start(candidate_signature)
                    try:
                        prediction = np.full(len(adaptation), np.nan, dtype=np.float32)
                        fold_records: list[dict[str, Any]] = []
                        for fold, (train_index, valid_index) in enumerate(folds):
                            model = adapter.build_model(config, data.contract.encoded_width)
                            model.load_state_dict(source_state["model_state"])
                            model.set_train_scope(str(parameters["train_scope"]))
                            result = fit_torch_regressor(
                                model,
                                adapter.tensors(adaptation.iloc[train_index], transformer),
                                data.labels(adaptation.iloc[train_index]),
                                validation_tensors=adapter.tensors(
                                    adaptation.iloc[valid_index], transformer
                                ),
                                validation_y=data.labels(adaptation.iloc[valid_index]),
                                fit=TorchFitConfig(
                                    epochs=int(parameters["max_epochs"]),
                                    batch_size=fine_tune_batch_size,
                                    learning_rate=float(parameters["learning_rate"]),
                                    weight_decay=float(parameters["weight_decay"]),
                                    patience=int(parameters["patience"]),
                                    seed=seed * 1000 + candidate_index * 10 + fold,
                                    device=str(model_spec["device"]),
                                ),
                                checkpoint_dir=candidate_root / f"fold_{fold}",
                                checkpoint_metadata={
                                    **checkpoint_model_identity(name, data.contract),
                                    "phase": "adaptation_search",
                                    "cell": cell,
                                    "seed": seed,
                                    "candidate": candidate_index,
                                    "fold": fold,
                                    "parameters": parameters,
                                    "signature": candidate_signature,
                                },
                                resume=not force,
                                heartbeat=lambda fold=fold, candidate_state=candidate_state, **progress: (
                                    candidate_state.heartbeat(fold=fold, **progress)
                                ),
                            )
                            fold_records.append(
                                {
                                    "fold": fold,
                                    "best_epoch": result.best_epoch,
                                    "epochs_ran": len(result.history),
                                    "validation_spearman": result.best_spearman,
                                    "history": result.history,
                                    "stop_reason": (
                                        "patience"
                                        if len(result.history) < int(parameters["max_epochs"])
                                        else "max_epochs"
                                    ),
                                }
                            )
                            prediction[valid_index] = predict_torch_regressor(
                                model,
                                adapter.tensors(adaptation.iloc[valid_index], transformer),
                                batch_size=predict_batch_size,
                                device=str(model_spec["device"]),
                            )
                        metrics = regression_metrics(data.labels(adaptation), prediction)
                        record = {
                            "candidate": candidate_index,
                            "parameters": parameters,
                            "selected_epochs": median_best_epoch(
                                [int(value["best_epoch"]) for value in fold_records],
                                max_epochs=int(parameters["max_epochs"]),
                            ),
                            "folds": fold_records,
                            "metrics": metrics,
                        }
                        atomic_parquet(
                            pd.DataFrame(
                                {
                                    ROW_ID: adaptation[ROW_ID].astype(str),
                                    "prediction": prediction,
                                }
                            ),
                            prediction_path,
                        )
                        atomic_json(result_path, record)
                        candidate_state.complete(
                            outputs={
                                "result": str(result_path),
                                "predictions": str(prediction_path),
                            },
                            metrics=metrics,
                        )
                        for fold in range(len(folds)):
                            prune_training_checkpoints(
                                candidate_root / f"fold_{fold}", keep_best=False
                            )
                        records.append(record)
                    except BaseException as error:
                        candidate_state.fail(error)
                        raise
                state.heartbeat(candidate=candidate_index, spearman=record["metrics"]["spearman"])
            best = max(records, key=lambda value: float(value["metrics"]["spearman"]))
            summary = {"signature": signature, "best": best, "candidates": records}
            atomic_json(best_path, summary)
            state.complete(outputs={"best": str(best_path)}, metrics=best["metrics"])
            return summary
        except BaseException as error:
            state.fail(error)
            raise


def target_fine_tune(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    source_root = config.run_root / "models" / name / "pretrain"
    source_state = load_torch_checkpoint(source_root / "best.pt")
    transformer = SourceFeatureTransformer.load(source_root / "transformer.npz")
    search = adaptation_search(
        adapter,
        config,
        data,
        cell=cell,
        seed=seed,
        source_state=source_state,
        transformer=transformer,
        force=force,
    )
    parameters = search["best"]["parameters"]
    selected_epochs = int(search["best"]["selected_epochs"])
    root = config.run_root / "models" / name / "targets" / cell / f"seed_{seed}" / "fine_tune"
    manifest_path = root / "manifest.json"
    history_path = root / "history.json"
    signature = stable_hash(
        {
            "source": source_state["metadata"],
            "cell": cell,
            "seed": seed,
            "candidate": search["best"]["candidate"],
            "parameters": parameters,
            "selected_epochs": selected_epochs,
        }
    )
    state = UnitState(config.run_root, f"{name}/fine_tune/{cell}/{seed}")
    if not force and state.is_complete(signature, [manifest_path, history_path, root / "best.pt"]):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            model = adapter.build_model(config, data.contract.encoded_width)
            model.load_state_dict(source_state["model_state"])
            for key, value in model.state_dict().items():
                if not value.equal(source_state["model_state"][key]):
                    raise RuntimeError("fine-tune initialization differs from source checkpoint")
            model.set_train_scope(str(parameters["train_scope"]))
            model_spec = config.model(name)
            batch_key = "fine_tune_batch_size_hepg2" if cell == "HepG2" else "fine_tune_batch_size"
            batch_size = selected_batch_size(
                config.run_root,
                name,
                "fine_tune_hepg2" if cell == "HepG2" else "fine_tune",
                int(model_spec[batch_key]),
            )
            result = fit_torch_regressor(
                model,
                adapter.tensors(adaptation, transformer),
                data.labels(adaptation),
                validation_tensors=None,
                validation_y=None,
                fit=TorchFitConfig(
                    epochs=selected_epochs,
                    batch_size=batch_size,
                    learning_rate=float(parameters["learning_rate"]),
                    weight_decay=float(parameters["weight_decay"]),
                    patience=selected_epochs,
                    seed=seed,
                    device=str(model_spec["device"]),
                ),
                checkpoint_dir=root,
                checkpoint_metadata={
                    **checkpoint_model_identity(name, data.contract),
                    "phase": "target_fine_tune",
                    "cell": cell,
                    "seed": seed,
                    "parameters": parameters,
                    "selected_epochs": selected_epochs,
                    "source_checkpoint_metadata": source_state["metadata"],
                    "signature": signature,
                },
                resume=not force,
                heartbeat=state.heartbeat,
            )
            atomic_json(
                history_path,
                {"selected_epochs": selected_epochs, "history": result.history},
            )
            manifest = {
                "model": name,
                "cell": cell,
                "seed": seed,
                "shots": len(adaptation),
                "parameters": parameters,
                "selected_epochs": selected_epochs,
                "epochs_ran": len(result.history),
                "batch_size": batch_size,
                "history": str(history_path),
                "source_checkpoint": str(source_root / "best.pt"),
                "adapted_checkpoint": str(root / "best.pt"),
                "resumed_from_epoch": result.resumed_from_epoch,
            }
            atomic_json(manifest_path, manifest)
            state.complete(
                outputs={
                    "manifest": str(manifest_path),
                    "checkpoint": manifest["adapted_checkpoint"],
                    "history": str(history_path),
                }
            )
            prune_training_checkpoints(root, keep_best=True)
            return manifest
        except BaseException as error:
            state.fail(error)
            raise


def target_predict(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    adapted_root = (
        config.run_root / "models" / name / "targets" / cell / f"seed_{seed}" / "fine_tune"
    )
    manifest = read_json(adapted_root / "manifest.json")
    checkpoint = load_torch_checkpoint(adapted_root / "best.pt")
    output = config.run_root / "predictions" / name / cell / f"seed_{seed}.parquet"
    result_path = output.with_suffix(".json")
    signature = stable_hash({"checkpoint": checkpoint["metadata"], "cell": cell, "seed": seed})
    state = UnitState(config.run_root, f"{name}/predict/{cell}/{seed}")
    if not force and state.is_complete(signature, [output, result_path]):
        return read_json(result_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            test = data.target_unlabeled(cell, seed)
            transformer = SourceFeatureTransformer.load(
                config.run_root / "models" / name / "pretrain" / "transformer.npz"
            )
            model = adapter.build_model(config, data.contract.encoded_width)
            model.load_state_dict(checkpoint["model_state"])
            model_spec = config.model(name)
            batch_size = selected_batch_size(
                config.run_root, name, "predict", int(model_spec["predict_batch_size"])
            )
            prediction = predict_torch_regressor(
                model,
                adapter.tensors(test, transformer),
                batch_size=batch_size,
                device=str(model_spec["device"]),
            )
            frame = pd.DataFrame({ROW_ID: test[ROW_ID].astype(str), "prediction": prediction})
            atomic_parquet(frame, output)
            result = {
                "model": name,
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


def batch_profile(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    force: bool = False,
) -> dict[str, Any]:
    name = adapter.name
    output = config.run_root / "profiles" / name / "batch_profile.json"
    spec = config.model(name)
    signature = stable_hash({"model": spec, "rows": 16384})
    state = UnitState(config.run_root, f"{name}/profile")
    if not force and state.is_complete(signature, [output]):
        return read_json(output)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            source = data.source("source_train").iloc[:16384].reset_index(drop=True)
            transformer = SourceFeatureTransformer.fit(source, data.contract)
            packed = adapter.tensors(source, transformer)
            pretrain_results = profile_train_batches(
                lambda: adapter.build_model(config, data.contract.encoded_width),
                packed,
                data.labels(source),
                candidates=spec["pretrain_batch_candidates"],
                device=str(spec["device"]),
            )
            fine_tune_results = profile_train_batches(
                lambda: adapter.build_model(config, data.contract.encoded_width),
                tuple(value[:64] for value in packed),
                data.labels(source)[:64],
                candidates=spec["fine_tune_batch_candidates"],
                device=str(spec["device"]),
            )
            hepg2_results = profile_train_batches(
                lambda: adapter.build_model(config, data.contract.encoded_width),
                tuple(value[:12] for value in packed),
                data.labels(source)[:12],
                candidates=spec["fine_tune_batch_candidates_hepg2"],
                device=str(spec["device"]),
            )
            prediction_results = profile_predict_batches(
                lambda: adapter.build_model(config, data.contract.encoded_width),
                packed,
                candidates=spec["predict_batch_candidates"],
                device=str(spec["device"]),
            )
            device_index = int(str(spec["device"]).split(":", 1)[1])
            capacity = int(torch.cuda.get_device_properties(device_index).total_memory)
            selected = {
                "pretrain": _select_batch(pretrain_results, capacity, name, "pretrain"),
                "fine_tune": _select_batch(fine_tune_results, capacity, name, "fine_tune"),
                "fine_tune_hepg2": _select_batch(hepg2_results, capacity, name, "fine_tune_hepg2"),
                "predict": _select_batch(prediction_results, capacity, name, "predict"),
            }
            result = {
                "signature": signature,
                "device": spec["device"],
                "capacity_bytes": capacity,
                "candidates": {
                    "pretrain": pretrain_results,
                    "fine_tune": fine_tune_results,
                    "fine_tune_hepg2": hepg2_results,
                    "predict": prediction_results,
                },
                "selected": selected,
            }
            atomic_json(output, result)
            state.complete(outputs={"profile": str(output)}, metrics=result["selected"])
            return result
        except BaseException as error:
            state.fail(error)
            raise


def _select_batch(results: list[dict[str, Any]], capacity: int, model_name: str, phase: str) -> int:
    successful = [
        value
        for value in results
        if value["success"] and int(value["peak_memory_bytes"]) <= int(0.85 * capacity)
    ]
    if not successful:
        raise RuntimeError(f"no {model_name}/{phase} batch candidate met the 85% memory limit")
    best_throughput = max(float(value["rows_per_second"]) for value in successful)
    efficient = [
        value for value in successful if float(value["rows_per_second"]) >= 0.95 * best_throughput
    ]
    return int(max(efficient, key=lambda value: int(value["batch_size"]))["batch_size"])


def run_all_targets(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    force: bool = False,
) -> None:
    cells = list(map(str, config.experiment["data"]["target_cells"]))
    cells = [cell for cell in cells if cell != "HepG2"] + ["HepG2"]
    seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    completed = 0
    for cell in cells:
        for seed in seeds:
            try:
                target_fine_tune(adapter, config, data, cell=cell, seed=seed, force=force)
                target_predict(adapter, config, data, cell=cell, seed=seed, force=force)
                completed += 1
            except BaseException as error:
                notify(
                    config.run_root,
                    "task_failed",
                    f"{adapter.name}目标测试失败",
                    f"cell={cell} seed={seed} {type(error).__name__}: {error}",
                )
                raise
    notify(
        config.run_root,
        "model_test_completed",
        f"{adapter.name}全部目标预测完成",
        f"completed={completed}/{len(cells) * len(seeds)} predictions={config.run_root / 'predictions' / adapter.name}",
    )


def global_adaptation_candidate(
    config: ExperimentConfig,
    model_name: str,
    candidates: list[dict[str, Any]],
) -> dict[str, Any]:
    scores: dict[int, list[float]] = {index: [] for index in range(len(candidates))}
    best_epochs: dict[int, list[int]] = {index: [] for index in range(len(candidates))}
    root = config.run_root / "models" / model_name / "targets"
    if root.exists():
        for path in root.glob("*/seed_*/search/best.json"):
            if "HepG2" in path.parts:
                continue
            for record in read_json(path).get("candidates", []):
                score = float(record.get("metrics", {}).get("spearman", float("nan")))
                if np.isfinite(score):
                    scores[int(record["candidate"])].append(score)
                if "selected_epochs" in record:
                    best_epochs[int(record["candidate"])].append(int(record["selected_epochs"]))
    eligible = [(float(np.mean(values)), index) for index, values in scores.items() if values]
    index = max(eligible)[1] if eligible else 0
    if not best_epochs[index]:
        raise RuntimeError(
            f"no development-cell best epochs are available for {model_name} candidate {index}"
        )
    return {
        "candidate": index,
        "parameters": copy.deepcopy(candidates[index]),
        "selected_epochs": median_best_epoch(
            best_epochs[index], max_epochs=int(candidates[index]["max_epochs"])
        ),
        "development_scores": scores[index],
        "development_best_epochs": best_epochs[index],
    }
