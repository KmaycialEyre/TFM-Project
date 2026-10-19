"""XGBoost continuation from the immutable HEK293T booster."""

from __future__ import annotations

from typing import Any

from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.state import UnitLock, UnitState

from .model import atomic_joblib_dump, build_continuation_model, load_model
from .search import search_adaptation


def fine_tune(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    source_root = config.run_root / "models" / "xgboost" / "pretrain"
    source_manifest = read_json(source_root / "manifest.json")
    source_model = load_model(source_root / "model.joblib")
    transformer = SourceFeatureTransformer.load(source_root / "transformer.npz")
    search = search_adaptation(
        config,
        data,
        cell=cell,
        seed=seed,
        source_model=source_model,
        source_parameters=source_manifest["parameters"],
        transformer=transformer,
        force=force,
    )
    parameters = search["best"]["parameters"]
    root = config.run_root / "models" / "xgboost" / "targets" / cell / f"seed_{seed}" / "fine_tune"
    checkpoint = root / "model.joblib"
    manifest_path = root / "manifest.json"
    signature = stable_hash({"source": source_manifest["checkpoint_sha256"], "cell": cell, "seed": seed, "parameters": parameters})
    state = UnitState(config.run_root, f"xgboost/fine_tune/{cell}/{seed}")
    if not force and state.is_complete(signature, [checkpoint, manifest_path]):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            model = build_continuation_model(
                source_manifest["parameters"],
                parameters,
                n_jobs=int(config.model("xgboost")["n_jobs"]),
                seed=seed,
            )
            source_rounds = int(source_model.get_booster().num_boosted_rounds())
            model.fit(
                transformer.impute(adaptation),
                data.labels(adaptation),
                xgb_model=source_model.get_booster(),
                verbose=False,
            )
            final_rounds = int(model.get_booster().num_boosted_rounds())
            expected = source_rounds + int(parameters["additional_trees"])
            if final_rounds != expected:
                raise RuntimeError(f"XGBoost continuation rounds mismatch: {final_rounds} != {expected}")
            atomic_joblib_dump(model, checkpoint)
            manifest = {
                "model": "xgboost",
                "cell": cell,
                "seed": seed,
                "shots": len(adaptation),
                "parameters": parameters,
                "source_rounds": source_rounds,
                "final_rounds": final_rounds,
                "source_checkpoint": str(source_root / "model.joblib"),
                "adapted_checkpoint": str(checkpoint),
            }
            atomic_json(manifest_path, manifest)
            state.complete(outputs={"checkpoint": str(checkpoint), "manifest": str(manifest_path)})
            return manifest
        except BaseException as error:
            state.fail(error)
            raise
