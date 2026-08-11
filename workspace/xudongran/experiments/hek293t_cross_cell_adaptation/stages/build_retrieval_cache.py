"""Build exact random/PolicyContext selections with persistent neighbor caches."""

from __future__ import annotations

import time
from typing import Any

import numpy as np
import pandas as pd
from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, atomic_parquet, read_json, stable_hash
from pipeline.schema import ROW_ID
from pipeline.state import UnitLock, UnitState
from retrieval.policy_context import PolicyConfig, select_policy_context
from retrieval.random_context import select_random_context


def prepare_tfm_features(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    force: bool = False,
) -> tuple[SourceFeatureTransformer, np.ndarray]:
    root = config.run_root / "tfm" / "features"
    transformer_path = root / "transformer.npz"
    matrix_path = root / "source_scaled.npy"
    signature = stable_hash({"feature_contract": data.contract.name, "source_rows": 360809})
    state = UnitState(config.run_root, "tfm/prepare_features")
    if not force and state.is_complete(signature, [transformer_path, matrix_path]):
        return SourceFeatureTransformer.load(transformer_path), np.load(matrix_path, mmap_mode="r")
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            source = data.source()
            transformer = SourceFeatureTransformer.fit(source, data.contract)
            transformer.save(transformer_path)
            matrix = transformer.transform(source)
            temporary = matrix_path.with_name(f".{matrix_path.name}.tmp.npy")
            np.save(temporary, matrix)
            temporary.replace(matrix_path)
            state.complete(
                outputs={"transformer": str(transformer_path), "source_scaled": str(matrix_path)},
                metrics={"rows": len(matrix), "features": matrix.shape[1]},
            )
            return transformer, np.load(matrix_path, mmap_mode="r")
        except BaseException as error:
            state.fail(error)
            raise


def build_context(
    config: ExperimentConfig,
    data: ExperimentData,
    transformer: SourceFeatureTransformer,
    source_x: np.ndarray,
    *,
    method: str,
    cell: str,
    seed: int,
    force: bool = False,
    policy_override: dict[str, Any] | None = None,
) -> dict[str, Any]:
    context_path = config.run_root / "contexts" / method / cell / f"seed_{seed}.parquet"
    audit_path = context_path.with_suffix(".json")
    policy_values = dict(config.experiment["tfm"]["policy"])
    if policy_override:
        policy_values.update(policy_override)
    signature = stable_hash(
        {
            "method": method,
            "cell": cell,
            "seed": seed,
            "context_budget": config.experiment["tfm"]["context_budget"],
            "policy": policy_values if method == "policy" else None,
            "feature_contract": data.contract.name,
        }
    )
    state = UnitState(config.run_root, f"context/{method}/{cell}/{seed}")
    if not force and state.is_complete(signature, [context_path, audit_path]):
        return read_json(audit_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            source = data.source()
            shots = data.target(cell, seed, "adaptation")
            query = data.target_unlabeled(cell, seed)
            context_budget = int(config.experiment["tfm"]["context_budget"])
            if method == "random":
                base_seed = int(config.experiment["tfm"]["random_context_seeds"][0])
                method_seed = int(stable_hash({"base": base_seed, "cell": cell, "seed": seed})[:8], 16)
                selection = select_random_context(
                    source_rows=len(source),
                    shot_rows=len(shots),
                    context_budget=context_budget,
                    random_state=method_seed,
                )
            elif method == "policy":
                selection = select_policy_context(
                    np.asarray(source_x),
                    data.labels(source),
                    transformer.transform(query),
                    transformer.transform(shots),
                    data.labels(shots),
                    PolicyConfig(
                        context_budget=context_budget,
                        floor_fraction=float(policy_values["floor_fraction"]),
                        query_fraction=float(policy_values["query_fraction"]),
                        label_weight=float(policy_values["label_weight"]),
                        query_representatives=int(policy_values["query_representatives"]),
                        neighbor_oversample=float(policy_values["neighbor_oversample"]),
                        source_label_bins=int(policy_values["source_label_bins"]),
                        random_state=seed,
                        device=str(policy_values["device"]),
                    ),
                    cache_path=config.run_root / "retrieval_cache" / "policy" / cell / f"seed_{seed}.npz",
                    force_cache=force,
                )
            else:
                raise ValueError(f"unknown retrieval method: {method}")
            source_rows = source.iloc[selection.source_indices]
            source_manifest = pd.DataFrame(
                {ROW_ID: source_rows[ROW_ID].astype(str), "origin": "hek293t_retrieved"}
            )
            shot_manifest = pd.DataFrame(
                {ROW_ID: shots.iloc[selection.shot_indices][ROW_ID].astype(str), "origin": "target_shot"}
            )
            context = pd.concat([source_manifest, shot_manifest], ignore_index=True)
            context = context.sort_values(ROW_ID, kind="stable").reset_index(drop=True)
            context["context_order"] = np.arange(len(context), dtype=np.int64)
            if len(context) != context_budget or context[ROW_ID].duplicated().any():
                raise RuntimeError("serialized context violates size or uniqueness")
            atomic_parquet(context, context_path)
            audit = {
                "format": "xudongran.tfm_context.v1",
                "signature": signature,
                "method": method,
                "cell": cell,
                "seed": seed,
                "context_rows": len(context),
                "shot_rows": len(shots),
                "source_rows": len(selection.source_indices),
                "candidate_source_rows": len(source),
                "candidate_source_identity": stable_hash(source[ROW_ID].astype(str).tolist()),
                "test_rows": len(query),
                "test_labels_present_during_retrieval": "editing_efficiency_fraction" in query.columns,
                "selector_audit": selection.audit,
                "elapsed_seconds": time.perf_counter() - started,
                "context_path": str(context_path),
            }
            if audit["test_labels_present_during_retrieval"]:
                raise RuntimeError("test labels entered the retrieval frame")
            atomic_json(audit_path, audit)
            state.complete(outputs={"context": str(context_path), "audit": str(audit_path)}, metrics=audit)
            return audit
        except BaseException as error:
            state.fail(error)
            raise


def run(
    config: ExperimentConfig,
    *,
    methods: tuple[str, ...] = ("random", "policy"),
    force: bool = False,
) -> None:
    data = ExperimentData.load(config)
    transformer, source_x = prepare_tfm_features(config, data, force=force)
    policy_best_path = config.run_root / "policy_search" / "best.json"
    policy_override = (
        read_json(policy_best_path)["best"]["parameters"]
        if policy_best_path.is_file()
        else None
    )
    for method in methods:
        for cell in map(str, config.experiment["data"]["target_cells"]):
            for seed in map(int, config.experiment["data"]["split_seeds"]):
                build_context(
                    config,
                    data,
                    transformer,
                    source_x,
                    method=method,
                    cell=cell,
                    seed=seed,
                    force=force,
                    policy_override=policy_override if method == "policy" else None,
                )
