"""Source and target adaptation searches for the MLP."""

from __future__ import annotations

import copy
from typing import Any

import numpy as np
import pandas as pd
from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    median_best_epoch,
    predict_torch_regressor,
    prune_training_checkpoints,
    selected_batch_size,
)
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.schema import GROUP_ID, ROW_ID, checkpoint_model_identity
from pipeline.state import UnitLock, UnitState
from sklearn.model_selection import GroupKFold

from .model import UnifiedMLP, tensors


def build_model(config: ExperimentConfig, input_dim: int) -> UnifiedMLP:
    spec = config.model("mlp")
    return UnifiedMLP(input_dim, hidden_dims=spec["hidden_dims"], dropout=spec["dropout"])


def search_source(
    config: ExperimentConfig, data: ExperimentData, *, force: bool = False
) -> dict[str, Any]:
    output = config.run_root / "models" / "mlp" / "source_search"
    best_path = output / "best.json"
    signature = stable_hash({"model": config.model("mlp"), "search": config.search["mlp"]})
    state = UnitState(config.run_root, "mlp/source_search")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            train = data.source("source_train")
            validation = data.source("source_validation")
            transformer = SourceFeatureTransformer.fit(train, data.contract)
            rng = np.random.default_rng(int(config.search["source_search_seed"]))
            cap = min(int(config.search["source_subset_rows"]), len(train))
            selected = np.sort(rng.choice(len(train), size=cap, replace=False))
            train = train.iloc[selected].reset_index(drop=True)
            train_x = tensors(train, transformer)
            validation_x = tensors(validation, transformer)
            candidates: list[dict[str, Any]] = []
            model_spec = config.model("mlp")
            search_spec = config.search["mlp"]
            train_batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "pretrain",
                int(model_spec["pretrain_batch_size"]),
            )
            predict_batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "predict",
                int(model_spec["predict_batch_size"]),
            )
            for index, parameters in enumerate(search_spec["candidates"]):
                candidate_dir = output / f"candidate_{index:02d}"
                result_path = candidate_dir / "result.json"
                prediction_path = candidate_dir / "validation_predictions.parquet"
                candidate_signature = stable_hash(
                    {"signature": signature, "candidate": index, "parameters": parameters}
                )
                candidate_state = UnitState(
                    config.run_root, f"mlp/source_search/candidate_{index:02d}"
                )
                if not force and candidate_state.is_complete(
                    candidate_signature,
                    [result_path, prediction_path, candidate_dir / "best.pt"],
                ):
                    candidates.append(read_json(result_path))
                    continue
                metadata = {
                    **checkpoint_model_identity("mlp", data.contract),
                    "phase": "source_search",
                    "candidate": index,
                    "parameters": parameters,
                    "signature": candidate_signature,
                }
                with UnitLock(candidate_state.lock_path):
                    candidate_state.start(candidate_signature)
                    try:
                        model = build_model(config, data.contract.encoded_width)
                        result = fit_torch_regressor(
                            model,
                            train_x,
                            data.labels(train),
                            validation_tensors=validation_x,
                            validation_y=data.labels(validation),
                            fit=TorchFitConfig(
                                epochs=int(search_spec["search_epochs"]),
                                batch_size=train_batch_size,
                                learning_rate=float(parameters["learning_rate"]),
                                weight_decay=float(parameters["weight_decay"]),
                                patience=int(search_spec["patience"]),
                                seed=int(config.search["source_search_seed"]) + index,
                                device=str(model_spec["device"]),
                            ),
                            checkpoint_dir=candidate_dir,
                            checkpoint_metadata=metadata,
                            resume=not force,
                            heartbeat=lambda candidate_state=candidate_state, **progress: (
                                candidate_state.heartbeat(**progress)
                            ),
                        )
                        prediction = predict_torch_regressor(
                            model,
                            validation_x,
                            batch_size=predict_batch_size,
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
                            "batch_size": train_batch_size,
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
                            metrics={"spearman": result.best_spearman},
                        )
                        prune_training_checkpoints(candidate_dir, keep_best=True)
                        candidates.append(record)
                    except BaseException as error:
                        candidate_state.fail(error)
                        raise
                state.heartbeat(candidate=index, total=len(search_spec["candidates"]))
            best = max(candidates, key=lambda value: value["validation_spearman"])
            summary = {"signature": signature, "best": best, "candidates": candidates}
            atomic_json(best_path, summary)
            state.complete(outputs={"best": str(best_path)}, metrics=best)
            return summary
        except BaseException as error:
            state.fail(error)
            raise


def search_adaptation(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    source_state: dict[str, Any],
    transformer: SourceFeatureTransformer,
    force: bool = False,
) -> dict[str, Any]:
    output = config.run_root / "models" / "mlp" / "targets" / cell / f"seed_{seed}" / "search"
    best_path = output / "best.json"
    candidates_spec = config.search["mlp"]["adaptation_candidates"]
    signature = stable_hash(
        {
            "cell": cell,
            "seed": seed,
            "source": source_state["metadata"],
            "candidates": candidates_spec,
        }
    )
    state = UnitState(config.run_root, f"mlp/adaptation_search/{cell}/{seed}")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            if cell == "HepG2":
                selected = _global_candidate(config, "mlp", candidates_spec)
                summary = {"signature": signature, "best": selected, "source": "global_non_hepg2"}
                atomic_json(best_path, summary)
                state.complete(outputs={"best": str(best_path)}, metrics=selected)
                return summary
            groups = adaptation[GROUP_ID].astype(str).to_numpy()
            folds = min(4, len(np.unique(groups)))
            splitter = GroupKFold(n_splits=folds)
            split_indices = list(splitter.split(adaptation, groups=groups))
            records: list[dict[str, Any]] = []
            model_spec = config.model("mlp")
            fine_tune_batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "fine_tune",
                int(model_spec["fine_tune_batch_size"]),
            )
            predict_batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "predict",
                int(model_spec["predict_batch_size"]),
            )
            for candidate_index, parameters in enumerate(candidates_spec):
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
                    f"mlp/adaptation_search/{cell}/{seed}/candidate_{candidate_index:02d}",
                )
                if not force and candidate_state.is_complete(
                    candidate_signature, [result_path, prediction_path]
                ):
                    records.append(read_json(result_path))
                    continue
                with UnitLock(candidate_state.lock_path):
                    candidate_state.start(candidate_signature)
                    try:
                        prediction = np.full(len(adaptation), np.nan, dtype=np.float32)
                        fold_records: list[dict[str, Any]] = []
                        for fold, (train_index, valid_index) in enumerate(split_indices):
                            model = build_model(config, data.contract.encoded_width)
                            model.load_state_dict(source_state["model_state"])
                            model.set_train_scope(str(parameters["train_scope"]))
                            result = fit_torch_regressor(
                                model,
                                tensors(adaptation.iloc[train_index], transformer),
                                data.labels(adaptation.iloc[train_index]),
                                validation_tensors=tensors(
                                    adaptation.iloc[valid_index], transformer
                                ),
                                validation_y=data.labels(adaptation.iloc[valid_index]),
                                fit=TorchFitConfig(
                                    epochs=int(parameters["max_epochs"]),
                                    batch_size=int(fine_tune_batch_size),
                                    learning_rate=float(parameters["learning_rate"]),
                                    weight_decay=float(parameters["weight_decay"]),
                                    patience=int(parameters["patience"]),
                                    seed=seed * 1000 + candidate_index * 10 + fold,
                                    device=str(model_spec["device"]),
                                ),
                                checkpoint_dir=candidate_root / f"fold_{fold}",
                                checkpoint_metadata={
                                    **checkpoint_model_identity("mlp", data.contract),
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
                                tensors(adaptation.iloc[valid_index], transformer),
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
                        for fold in range(len(split_indices)):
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


def _global_candidate(
    config: ExperimentConfig, model_name: str, candidates: list[dict[str, Any]]
) -> dict[str, Any]:
    root = config.run_root / "models" / model_name / "targets"
    scores: dict[int, list[float]] = {index: [] for index in range(len(candidates))}
    best_epochs: dict[int, list[int]] = {index: [] for index in range(len(candidates))}
    if root.exists():
        for path in root.glob("*/seed_*/search/best.json"):
            if "HepG2" in path.parts:
                continue
            value = read_json(path)
            for record in value.get("candidates", []):
                score = float(record.get("metrics", {}).get("spearman", float("nan")))
                if np.isfinite(score):
                    scores[int(record["candidate"])].append(score)
                if "selected_epochs" in record:
                    best_epochs[int(record["candidate"])].append(int(record["selected_epochs"]))
    eligible = [(float(np.mean(values)), index) for index, values in scores.items() if values]
    selected_index = max(eligible)[1] if eligible else 0
    if not best_epochs[selected_index]:
        raise RuntimeError(
            f"no development-cell best epochs are available for {model_name} candidate "
            f"{selected_index}"
        )
    return {
        "candidate": selected_index,
        "parameters": copy.deepcopy(candidates[selected_index]),
        "selected_epochs": median_best_epoch(
            best_epochs[selected_index],
            max_epochs=int(candidates[selected_index]["max_epochs"]),
        ),
        "development_scores": scores[selected_index],
        "development_best_epochs": best_epochs[selected_index],
    }
