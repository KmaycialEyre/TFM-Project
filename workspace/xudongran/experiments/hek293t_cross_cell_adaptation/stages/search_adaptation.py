"""Shot-only global PolicyContext hyperparameter search."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.metrics import regression_metrics
from pipeline.schema import GROUP_ID, ROW_ID
from pipeline.state import UnitLock, UnitState
from retrieval.policy_context import PolicyConfig, select_policy_context
from sklearn.model_selection import GroupKFold
from tfm.tabpfn3 import TabPFN3Regressor

from .build_retrieval_cache import prepare_tfm_features


def search_policy(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    root = config.run_root / "policy_search"
    best_path = root / "best.json"
    candidates = config.search["policy_context"]["candidates"]
    policy_base = config.experiment["tfm"]["policy"]
    signature = stable_hash(
        {
            "candidates": candidates,
            "development_cells": policy_base["development_cells"],
            "seed": policy_base["development_seed"],
            "context_budget": config.experiment["tfm"]["context_budget"],
        }
    )
    state = UnitState(config.run_root, "policy/search")
    if not force and state.is_complete(signature, [best_path]):
        return read_json(best_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            data = ExperimentData.load(config)
            transformer, source_x = prepare_tfm_features(config, data, force=False)
            source = data.source()
            source_y = data.labels(source)
            records: list[dict[str, Any]] = []
            seed = int(policy_base["development_seed"])
            for candidate_index, candidate in enumerate(candidates):
                cell_metrics: dict[str, Any] = {}
                for cell in map(str, policy_base["development_cells"]):
                    shots = data.target(cell, seed, "adaptation")
                    groups = shots[GROUP_ID].astype(str).to_numpy()
                    splitter = GroupKFold(n_splits=min(4, len(np.unique(groups))))
                    out_of_fold = np.full(len(shots), np.nan, dtype=np.float32)
                    for fold, (train_index, valid_index) in enumerate(splitter.split(shots, groups=groups)):
                        fold_path = (
                            root
                            / f"candidate_{candidate_index:02d}"
                            / cell
                            / f"fold_{fold}.parquet"
                        )
                        fold_result_path = fold_path.with_suffix(".json")
                        fold_signature = stable_hash(
                            {
                                "signature": signature,
                                "candidate": candidate_index,
                                "cell": cell,
                                "fold": fold,
                                "train_ids": shots.iloc[train_index][ROW_ID].astype(str).tolist(),
                                "valid_ids": shots.iloc[valid_index][ROW_ID].astype(str).tolist(),
                            }
                        )
                        fold_state = UnitState(
                            config.run_root,
                            f"policy/search/candidate_{candidate_index:02d}/{cell}/fold_{fold}",
                        )
                        if not force and fold_state.is_complete(
                            fold_signature, [fold_path, fold_result_path]
                        ):
                            saved = pd.read_parquet(fold_path).set_index(ROW_ID)
                            out_of_fold[valid_index] = saved.loc[
                                shots.iloc[valid_index][ROW_ID].astype(str), "prediction"
                            ].to_numpy()
                            continue
                        with UnitLock(fold_state.lock_path):
                            fold_state.start(fold_signature)
                            try:
                                train_shots = shots.iloc[train_index].reset_index(drop=True)
                                validation = shots.iloc[valid_index].drop(
                                    columns=[config.experiment["data"]["label"]]
                                ).reset_index(drop=True)
                                values = dict(policy_base)
                                values.update(candidate)
                                selection = select_policy_context(
                                    np.asarray(source_x),
                                    source_y,
                                    transformer.transform(validation),
                                    transformer.transform(train_shots),
                                    data.labels(train_shots),
                                    PolicyConfig(
                                        context_budget=int(config.experiment["tfm"]["context_budget"]),
                                        floor_fraction=float(values["floor_fraction"]),
                                        query_fraction=float(values["query_fraction"]),
                                        label_weight=float(values["label_weight"]),
                                        query_representatives=int(values["query_representatives"]),
                                        neighbor_oversample=float(values["neighbor_oversample"]),
                                        source_label_bins=int(values["source_label_bins"]),
                                        random_state=seed * 100 + candidate_index * 10 + fold,
                                        device=str(values["device"]),
                                    ),
                                    cache_path=fold_path.with_suffix(".neighbors.npz"),
                                    force_cache=force,
                                )
                                context = pd.concat(
                                    [
                                        source.iloc[selection.source_indices],
                                        train_shots.iloc[selection.shot_indices],
                                    ],
                                    ignore_index=True,
                                ).sort_values(ROW_ID, kind="stable")
                                model = _tabpfn(config, seed=seed + candidate_index * 10 + fold)
                                model.fit(transformer.transform(context), data.labels(context))
                                try:
                                    prediction = model.predict(transformer.transform(validation))
                                finally:
                                    model.release()
                                result_frame = pd.DataFrame(
                                    {
                                        ROW_ID: shots.iloc[valid_index][ROW_ID].astype(str),
                                        "prediction": prediction,
                                    }
                                )
                                atomic_parquet(result_frame, fold_path)
                                result = {
                                    "signature": fold_signature,
                                    "candidate": candidate_index,
                                    "cell": cell,
                                    "fold": fold,
                                    "train_shots": len(train_shots),
                                    "validation_rows": len(validation),
                                    "context_rows": len(context),
                                    "selector_audit": selection.audit,
                                }
                                atomic_json(fold_result_path, result)
                                fold_state.complete(
                                    outputs={"predictions": str(fold_path), "result": str(fold_result_path)}
                                )
                                out_of_fold[valid_index] = prediction
                            except BaseException as error:
                                fold_state.fail(error)
                                raise
                    cell_metrics[cell] = regression_metrics(data.labels(shots), out_of_fold)
                mean_spearman = float(
                    np.mean([float(metrics["spearman"]) for metrics in cell_metrics.values()])
                )
                record = {
                    "candidate": candidate_index,
                    "parameters": candidate,
                    "cell_metrics": cell_metrics,
                    "mean_cell_spearman": mean_spearman,
                }
                atomic_json(root / f"candidate_{candidate_index:02d}" / "result.json", record)
                records.append(record)
                state.heartbeat(candidate=candidate_index, mean_cell_spearman=mean_spearman)
            best = max(records, key=lambda value: float(value["mean_cell_spearman"]))
            summary = {
                "signature": signature,
                "best": best,
                "candidates": records,
                "elapsed_seconds": time.perf_counter() - started,
                "test_labels_used": False,
                "adaptation_labels_used": True,
            }
            atomic_json(best_path, summary)
            state.complete(outputs={"best": str(best_path)}, metrics=best)
            return summary
        except BaseException as error:
            state.fail(error)
            raise


def _tabpfn(config: ExperimentConfig, *, seed: int) -> TabPFN3Regressor:
    values = config.experiment["tfm"]
    return TabPFN3Regressor(
        model_path=config.path(values["model_path"]),
        device=str(values["device"]),
        n_estimators=int(values["n_estimators_search"]),
        random_state=seed,
        auto_scale_n_estimators=bool(values["auto_scale_n_estimators"]),
        fit_mode=str(values["fit_mode"]),
        memory_saving_mode=values["memory_saving_mode"],
        inference_precision=values["inference_precision"],
    )
