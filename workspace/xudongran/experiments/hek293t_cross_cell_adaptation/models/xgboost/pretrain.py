"""Full-HEK293T XGBoost pretraining."""

from __future__ import annotations

import time
from typing import Any

from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, read_json, sha256_file, stable_hash
from pipeline.notifications import notify
from pipeline.state import UnitLock, UnitState

from .model import atomic_joblib_dump, build_source_model


def pretrain(config: ExperimentConfig, data: ExperimentData, *, force: bool = False) -> dict[str, Any]:
    root = config.run_root / "models" / "xgboost" / "pretrain"
    checkpoint = root / "model.joblib"
    manifest_path = root / "manifest.json"
    best = read_json(config.run_root / "models" / "xgboost" / "source_search" / "best.json")["best"]
    signature = stable_hash({"best": best, "rows": 360809, "model": config.model("xgboost")})
    state = UnitState(config.run_root, "xgboost/pretrain")
    if not force and state.is_complete(signature, [checkpoint, manifest_path, root / "transformer.npz"]):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        started = time.perf_counter()
        try:
            source = data.source()
            if len(source) != 360_809:
                raise ValueError(
                    f"full HEK293T pretraining requires 360809 rows, found {len(source)}"
                )
            transformer = SourceFeatureTransformer.fit(source, data.contract)
            transformer.save(root / "transformer.npz")
            model = build_source_model(
                best["parameters"],
                n_jobs=int(config.model("xgboost")["n_jobs"]),
                seed=int(config.search["source_search_seed"]),
            )
            model.fit(transformer.impute(source), data.labels(source), verbose=False)
            atomic_joblib_dump(model, checkpoint)
            manifest = {
                "format": "xudongran.xgboost_f1_pretrain.v1",
                "signature": signature,
                "source_rows": len(source),
                "parameters": best["parameters"],
                "checkpoint": str(checkpoint),
                "checkpoint_sha256": sha256_file(checkpoint),
                "elapsed_seconds": time.perf_counter() - started,
            }
            atomic_json(manifest_path, manifest)
            state.complete(outputs={"checkpoint": str(checkpoint), "manifest": str(manifest_path)})
            notify(
                config.run_root,
                "model_pretrain_completed",
                "XGBoost HEK293T预训练完成",
                f"rows={len(source)} validation_spearman={best['metrics']['spearman']:.4f} elapsed={manifest['elapsed_seconds'] / 60:.1f}min checkpoint={checkpoint} sha256={manifest['checkpoint_sha256']}",
                metadata=manifest,
            )
            return manifest
        except BaseException as error:
            state.fail(error)
            notify(config.run_root, "task_failed", "XGBoost预训练失败", f"{type(error).__name__}: {error}; state={state.path}")
            raise
