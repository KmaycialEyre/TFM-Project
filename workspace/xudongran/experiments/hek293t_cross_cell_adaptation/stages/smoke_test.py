"""Real-data, real-device end-to-end smoke tests before the formal run."""

from __future__ import annotations

import copy
import time
from dataclasses import replace
from typing import Any

import numpy as np
import pandas as pd
from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    predict_torch_regressor,
    prune_training_checkpoints,
)
from models.data import ExperimentData
from models.deepprime.model import ADAPTER as DEEPPRIME
from models.mlp.model import tensors as mlp_tensors
from models.mlp.search import build_model as build_mlp
from models.neural_workflow import NeuralAdapter
from models.oped.model import ADAPTER as OPED
from models.pridict2_74bp.model import ADAPTER as PRIDICT
from models.xgboost.model import (
    atomic_joblib_dump,
    build_continuation_model,
    build_source_model,
    load_model,
)
from pipeline.checkpoints import load_torch_checkpoint
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, sha256_file, stable_hash
from pipeline.schema import LABEL, checkpoint_model_identity
from pipeline.splits import prepare_splits
from pipeline.state import UnitLock, UnitState
from retrieval.policy_context import PolicyConfig, select_policy_context
from retrieval.random_context import select_random_context
from tfm.tabpfn3 import TabPFN3Regressor

MLP = NeuralAdapter(name="mlp", build_model=build_mlp, tensors=mlp_tensors)
NEURAL_ADAPTERS = (MLP, OPED, DEEPPRIME, PRIDICT)


def smoke_config(config: ExperimentConfig) -> ExperimentConfig:
    experiment = copy.deepcopy(config.experiment)
    experiment["experiment_id"] = "smoke_v1"
    experiment["runtime"]["run_root"] = (
        "workspace/xudongran/experiments/hek293t_cross_cell_adaptation/runs/smoke_v1"
    )
    return replace(config, experiment=experiment)


def run(config: ExperimentConfig, *, force: bool = False) -> dict[str, Any]:
    selected = smoke_config(config)
    output = selected.run_root / "smoke" / "manifest.json"
    signature = stable_hash(
        {
            "models": selected.models,
            "feature_set": selected.experiment["features"]["set"],
            "tfm": selected.experiment["tfm"],
        }
    )
    state = UnitState(selected.run_root, "smoke/all")
    if not force and state.is_complete(signature, [output]):
        from pipeline.io import read_json

        return read_json(output)
    prepare_splits(selected, force=force)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            data = ExperimentData.load(selected)
            source_train = data.source("source_train").iloc[:256].reset_index(drop=True)
            source_validation = (
                data.source("source_validation").iloc[:32].reset_index(drop=True)
            )
            shots = data.target("A549", 42, "adaptation")
            query = data.target_unlabeled("A549", 42).iloc[:32].reset_index(drop=True)
            if LABEL in query:
                raise RuntimeError("smoke-test query unexpectedly contains labels")
            transformer = SourceFeatureTransformer.fit(source_train, data.contract)
            reports: dict[str, Any] = {}
            reports["xgboost"] = _smoke_xgboost(
                selected,
                data,
                transformer,
                source_train,
                source_validation,
                shots,
                query,
            )
            for adapter in NEURAL_ADAPTERS:
                reports[adapter.name] = _smoke_neural(
                    adapter,
                    selected,
                    data,
                    transformer,
                    source_train,
                    source_validation,
                    shots,
                    query,
                )
                state.heartbeat(model=adapter.name, status="passed")
            reports["tabpfn3_policy"] = _smoke_tfm(selected, data, shots, query)
            manifest = {
                "format": "xudongran.hek293t_cross_cell_smoke.v1",
                "signature": signature,
                "passed": all(report["passed"] for report in reports.values()),
                "reports": reports,
                "elapsed_seconds": time.perf_counter() - started,
                "test_labels_visible_to_predictors": False,
            }
            if not manifest["passed"]:
                raise RuntimeError("one or more smoke-test reports did not pass")
            atomic_json(output, manifest)
            state.complete(outputs={"manifest": str(output)}, metrics={"passed": True})
            return manifest
        except BaseException as error:
            state.fail(error)
            raise


def _smoke_neural(
    adapter: NeuralAdapter,
    config: ExperimentConfig,
    data: ExperimentData,
    transformer: SourceFeatureTransformer,
    source_train: pd.DataFrame,
    source_validation: pd.DataFrame,
    shots: pd.DataFrame,
    query: pd.DataFrame,
) -> dict[str, Any]:
    name = adapter.name
    root = config.run_root / "smoke" / name
    device = str(config.model(name)["device"])
    metadata = {
        **checkpoint_model_identity(name, data.contract),
        "phase": "smoke_source",
        "rows": len(source_train),
    }
    model = adapter.build_model(config, data.contract.encoded_width)
    first = fit_torch_regressor(
        model,
        adapter.tensors(source_train, transformer),
        data.labels(source_train),
        validation_tensors=adapter.tensors(source_validation, transformer),
        validation_y=data.labels(source_validation),
        fit=TorchFitConfig(
            epochs=1,
            batch_size=8,
            learning_rate=1e-4,
            weight_decay=0.0,
            patience=2,
            seed=901,
            device=device,
        ),
        checkpoint_dir=root / "source",
        checkpoint_metadata=metadata,
        resume=False,
    )
    del first
    resumed_model = adapter.build_model(config, data.contract.encoded_width)
    resumed = fit_torch_regressor(
        resumed_model,
        adapter.tensors(source_train, transformer),
        data.labels(source_train),
        validation_tensors=adapter.tensors(source_validation, transformer),
        validation_y=data.labels(source_validation),
        fit=TorchFitConfig(
            epochs=2,
            batch_size=8,
            learning_rate=1e-4,
            weight_decay=0.0,
            patience=2,
            seed=901,
            device=device,
        ),
        checkpoint_dir=root / "source",
        checkpoint_metadata=metadata,
        resume=True,
    )
    if resumed.resumed_from_epoch != 1:
        raise RuntimeError(f"{name} did not resume from epoch 1")
    source_payload = load_torch_checkpoint(root / "source" / "best.pt")
    source_sha = sha256_file(root / "source" / "best.pt")
    reloaded = adapter.build_model(config, data.contract.encoded_width)
    reloaded.load_state_dict(source_payload["model_state"])
    validation_tensors = adapter.tensors(source_validation, transformer)
    before = predict_torch_regressor(
        resumed_model,
        validation_tensors,
        batch_size=16,
        device=device,
    )
    after = predict_torch_regressor(
        reloaded,
        validation_tensors,
        batch_size=16,
        device=device,
    )
    if not np.allclose(before, after, rtol=1e-5, atol=1e-6):
        raise RuntimeError(f"{name} predictions changed after checkpoint reload")

    adapted = adapter.build_model(config, data.contract.encoded_width)
    adapted.load_state_dict(source_payload["model_state"])
    if any(
        not value.equal(source_payload["model_state"][key])
        for key, value in adapted.state_dict().items()
    ):
        raise RuntimeError(f"{name} adaptation did not start from source weights")
    adapted.set_train_scope("head")
    fine_metadata = {
        **checkpoint_model_identity(name, data.contract),
        "phase": "smoke_fine_tune",
        "source_metadata": source_payload["metadata"],
    }
    fit_torch_regressor(
        adapted,
        adapter.tensors(shots, transformer),
        data.labels(shots),
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(
            epochs=1,
            batch_size=4,
            learning_rate=1e-5,
            weight_decay=0.0,
            patience=1,
            seed=902,
            device=device,
        ),
        checkpoint_dir=root / "adapted",
        checkpoint_metadata=fine_metadata,
        resume=False,
    )
    if sha256_file(root / "source" / "best.pt") != source_sha:
        raise RuntimeError(f"{name} fine-tuning mutated the source checkpoint")
    adapted_payload = load_torch_checkpoint(root / "adapted" / "best.pt")
    final_model = adapter.build_model(config, data.contract.encoded_width)
    final_model.load_state_dict(adapted_payload["model_state"])
    prediction = predict_torch_regressor(
        final_model,
        adapter.tensors(query, transformer),
        batch_size=16,
        device=device,
    )
    if prediction.shape != (len(query),) or not np.isfinite(prediction).all():
        raise RuntimeError(f"{name} smoke prediction is invalid")
    prune_training_checkpoints(root / "source", keep_best=True)
    prune_training_checkpoints(root / "adapted", keep_best=True)
    return {
        "passed": True,
        "device": device,
        "source_rows": len(source_train),
        "shots": len(shots),
        "query_rows": len(query),
        "resumed_from_epoch": resumed.resumed_from_epoch,
        "peak_memory_bytes": resumed.peak_memory_bytes,
        "source_checkpoint_sha256": source_sha,
    }


def _smoke_xgboost(
    config: ExperimentConfig,
    data: ExperimentData,
    transformer: SourceFeatureTransformer,
    source_train: pd.DataFrame,
    source_validation: pd.DataFrame,
    shots: pd.DataFrame,
    query: pd.DataFrame,
) -> dict[str, Any]:
    root = config.run_root / "smoke" / "xgboost"
    parameters = {
        "n_estimators": 3,
        "max_depth": 3,
        "learning_rate": 0.05,
        "subsample": 1.0,
        "colsample_bytree": 1.0,
    }
    source = build_source_model(parameters, n_jobs=4, seed=903)
    source.fit(transformer.impute(source_train), data.labels(source_train), verbose=False)
    checkpoint = root / "source.joblib"
    atomic_joblib_dump(source, checkpoint)
    reloaded = load_model(checkpoint)
    before = source.predict(transformer.impute(source_validation))
    after = reloaded.predict(transformer.impute(source_validation))
    if not np.array_equal(before, after):
        raise RuntimeError("XGBoost predictions changed after checkpoint reload")
    adaptation = {"additional_trees": 2, "learning_rate": 0.01, "max_depth": 2}
    continued = build_continuation_model(parameters, adaptation, n_jobs=4, seed=904)
    continued.fit(
        transformer.impute(shots),
        data.labels(shots),
        xgb_model=reloaded.get_booster(),
        verbose=False,
    )
    expected = reloaded.get_booster().num_boosted_rounds() + adaptation["additional_trees"]
    if continued.get_booster().num_boosted_rounds() != expected:
        raise RuntimeError("XGBoost smoke continuation did not add the expected trees")
    adapted_checkpoint = root / "adapted.joblib"
    atomic_joblib_dump(continued, adapted_checkpoint)
    prediction = load_model(adapted_checkpoint).predict(transformer.impute(query))
    if prediction.shape != (len(query),) or not np.isfinite(prediction).all():
        raise RuntimeError("XGBoost smoke prediction is invalid")
    return {
        "passed": True,
        "device": "cpu",
        "source_rows": len(source_train),
        "shots": len(shots),
        "query_rows": len(query),
        "source_rounds": reloaded.get_booster().num_boosted_rounds(),
        "final_rounds": continued.get_booster().num_boosted_rounds(),
        "source_checkpoint_sha256": sha256_file(checkpoint),
    }


def _smoke_tfm(
    config: ExperimentConfig,
    data: ExperimentData,
    shots: pd.DataFrame,
    query: pd.DataFrame,
) -> dict[str, Any]:
    source = data.source()
    transformer = SourceFeatureTransformer.fit(source, data.contract)
    source_x = transformer.transform(source)
    random_selection = select_random_context(
        source_rows=len(source),
        shot_rows=len(shots),
        context_budget=8023,
        random_state=905,
    )
    policy_values = config.experiment["tfm"]["policy"]
    policy_selection = select_policy_context(
        source_x,
        data.labels(source),
        transformer.transform(query),
        transformer.transform(shots),
        data.labels(shots),
        PolicyConfig(
            context_budget=8023,
            floor_fraction=float(policy_values["floor_fraction"]),
            query_fraction=float(policy_values["query_fraction"]),
            label_weight=float(policy_values["label_weight"]),
            query_representatives=min(16, len(query)),
            neighbor_oversample=float(policy_values["neighbor_oversample"]),
            source_label_bins=int(policy_values["source_label_bins"]),
            random_state=905,
            device=str(policy_values["device"]),
        ),
        cache_path=config.run_root / "smoke" / "tabpfn3_policy" / "neighbors.npz",
    )
    if len(random_selection.source_indices) != len(policy_selection.source_indices):
        raise RuntimeError("TFM smoke methods do not share the same source budget")
    context = pd.concat(
        [source.iloc[policy_selection.source_indices], shots], ignore_index=True
    )
    if len(context) != 8023:
        raise RuntimeError("TFM smoke context does not contain 8023 rows")
    tfm_values = config.experiment["tfm"]
    model = TabPFN3Regressor(
        model_path=config.path(tfm_values["model_path"]),
        device=str(tfm_values["device"]),
        n_estimators=1,
        random_state=905,
        auto_scale_n_estimators=False,
        fit_mode=str(tfm_values["fit_mode"]),
        memory_saving_mode=tfm_values["memory_saving_mode"],
        inference_precision=tfm_values["inference_precision"],
    )
    model.fit(transformer.transform(context), data.labels(context))
    try:
        prediction = model.predict(transformer.transform(query.iloc[:16]))
    finally:
        model.release()
    if prediction.shape != (16,) or not np.isfinite(prediction).all():
        raise RuntimeError("TabPFN smoke prediction is invalid")
    return {
        "passed": True,
        "device": str(tfm_values["device"]),
        "context_rows": len(context),
        "source_rows": len(policy_selection.source_indices),
        "shot_rows": len(shots),
        "query_rows": len(prediction),
        "test_labels_used": False,
    }
