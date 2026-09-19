"""Source and 64-shot continuation searches for XGBoost."""

from __future__ import annotations

import copy
import time
from typing import Any

import numpy as np
import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.schema import GROUP_ID, ROW_ID
from pipeline.state import UnitLock, UnitState
from sklearn.model_selection import GroupKFold

from .model import atomic_joblib_dump, build_continuation_model, build_source_model


def search_source(config: ExperimentConfig, data: ExperimentData, *, force: bool = False) -> dict[str, Any]:
    output = config.run_root / "models" / "xgboost" / "source_search"
    best_path = output / "best.json"
    signature = stable_hash({"model": config.model("xgboost"), "search": config.search["xgboost"]})
    state = UnitState(config.run_root, "xgboost/source_search")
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
            train = train.iloc[selected]
            train_x = transformer.impute(train)
            validation_x = transformer.impute(validation)
            records: list[dict[str, Any]] = []
            for index, parameters in enumerate(config.search["xgboost"]["candidates"]):
                candidate_root = output / f"candidate_{index:02d}"
                result_path = candidate_root / "result.json"
                prediction_path = candidate_root / "validation_predictions.parquet"
                checkpoint_path = candidate_root / "model.joblib"
                candidate_signature = stable_hash(
                    {"signature": signature, "candidate": index, "parameters": parameters}
                )
                candidate_state = UnitState(
                    config.run_root, f"xgboost/source_search/candidate_{index:02d}"
                )
                if not force and candidate_state.is_complete(
                    candidate_signature,
                    [result_path, prediction_path, checkpoint_path],
                ):
                    records.append(read_json(result_path))
                    continue
                with UnitLock(candidate_state.lock_path):
                    candidate_state.start(candidate_signature)
                    started = time.perf_counter()
                    try:
                        model = build_source_model(
                            parameters,
                            n_jobs=int(config.model("xgboost")["n_jobs"]),
                            seed=int(config.search["source_search_seed"]) + index,
                        )
                        model.fit(train_x, data.labels(train), verbose=False)
                        prediction = model.predict(validation_x)
                        metrics = regression_metrics(data.labels(validation), prediction)
                        record = {
                            "candidate": index,
                            "parameters": parameters,
                            "metrics": metrics,
                            "elapsed_seconds": time.perf_counter() - started,
                        }
                        atomic_joblib_dump(model, checkpoint_path)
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
                                "checkpoint": str(checkpoint_path),
                            },
                            metrics=metrics,
                        )
                        records.append(record)
                    except BaseException as error:
                        candidate_state.fail(error)
                        raise
                state.heartbeat(candidate=index, spearman=record["metrics"]["spearman"])
            best = max(records, key=lambda value: float(value["metrics"]["spearman"]))
            summary = {"signature": signature, "best": best, "candidates": records}
            atomic_json(best_path, summary)
            state.complete(outputs={"best": str(best_path)}, metrics=best["metrics"])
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
    source_model: Any,
    source_parameters: dict[str, Any],
    transformer: SourceFeatureTransformer,
    force: bool = False,
) -> dict[str, Any]:
    output = config.run_root / "models" / "xgboost" / "targets" / cell / f"seed_{seed}" / "search"
    best_path = output / "best.json"
    candidates = config.search["xgboost"]["adaptation_candidates"]
    signature = stable_hash({"cell": cell, "seed": seed, "source": source_parameters, "candidates": candidates})
    state = UnitState(config.run_root, f"xgboost/adaptation_search/{cell}/{seed}")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            if cell == "HepG2":
                selected = _global_candidate(config, candidates)
                summary = {"signature": signature, "best": selected, "source": "global_non_hepg2"}
                atomic_json(best_path, summary)
                state.complete(outputs={"best": str(best_path)}, metrics=selected)
                return summary
            groups = adaptation[GROUP_ID].astype(str).to_numpy()
            splitter = GroupKFold(n_splits=min(4, len(np.unique(groups))))
            split_indices = list(splitter.split(adaptation, groups=groups))
            records: list[dict[str, Any]] = []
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
                    f"xgboost/adaptation_search/{cell}/{seed}/candidate_{candidate_index:02d}",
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
                        for fold, (train_index, validation_index) in enumerate(split_indices):
                            model = build_continuation_model(
                                source_parameters,
                                parameters,
                                n_jobs=int(config.model("xgboost")["n_jobs"]),
                                seed=seed * 1000 + candidate_index * 10 + fold,
                            )
                            model.fit(
                                transformer.impute(adaptation.iloc[train_index]),
                                data.labels(adaptation.iloc[train_index]),
                                xgb_model=source_model.get_booster(),
                                verbose=False,
                            )
                            prediction[validation_index] = model.predict(
                                transformer.impute(adaptation.iloc[validation_index])
                            )
                            candidate_state.heartbeat(fold=fold, folds=len(split_indices))
                        metrics = regression_metrics(data.labels(adaptation), prediction)
                        record = {
                            "candidate": candidate_index,
                            "parameters": parameters,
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


def _global_candidate(config: ExperimentConfig, candidates: list[dict[str, Any]]) -> dict[str, Any]:
    scores: dict[int, list[float]] = {index: [] for index in range(len(candidates))}
    root = config.run_root / "models" / "xgboost" / "targets"
    if root.exists():
        for path in root.glob("*/seed_*/search/best.json"):
            if "HepG2" in path.parts:
                continue
            for record in read_json(path).get("candidates", []):
                score = float(record.get("metrics", {}).get("spearman", float("nan")))
                if np.isfinite(score):
                    scores[int(record["candidate"])].append(score)
    eligible = [(float(np.mean(values)), index) for index, values in scores.items() if values]
    index = max(eligible)[1] if eligible else 0
    return {
        "candidate": index,
        "parameters": copy.deepcopy(candidates[index]),
        "development_scores": scores[index],
    }
