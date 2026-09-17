"""Fresh-checkpoint target adaptation for the MLP."""

from __future__ import annotations

from typing import Any

from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    prune_training_checkpoints,
    selected_batch_size,
)
from models.data import ExperimentData
from pipeline.checkpoints import load_torch_checkpoint
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.io import atomic_json, read_json, stable_hash
from pipeline.schema import checkpoint_model_identity
from pipeline.state import UnitLock, UnitState

from .model import tensors
from .search import build_model, search_adaptation


def fine_tune(
    config: ExperimentConfig,
    data: ExperimentData,
    *,
    cell: str,
    seed: int,
    force: bool = False,
) -> dict[str, Any]:
    source_root = config.run_root / "models" / "mlp" / "pretrain"
    source_state = load_torch_checkpoint(source_root / "best.pt")
    transformer = SourceFeatureTransformer.load(source_root / "transformer.npz")
    search = search_adaptation(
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
    root = config.run_root / "models" / "mlp" / "targets" / cell / f"seed_{seed}" / "fine_tune"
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
    state = UnitState(config.run_root, f"mlp/fine_tune/{cell}/{seed}")
    if not force and state.is_complete(signature, [manifest_path, history_path, root / "best.pt"]):
        return read_json(manifest_path)
    with UnitLock(state.lock_path):
        state.start(signature)
        try:
            adaptation = data.target(cell, seed, "adaptation")
            model = build_model(config, data.contract.encoded_width)
            model.load_state_dict(source_state["model_state"])
            initial_state = {name: value.clone() for name, value in model.state_dict().items()}
            if any(
                not initial_state[name].equal(source_state["model_state"][name])
                for name in initial_state
            ):
                raise RuntimeError("fine-tune model did not initialize from the source checkpoint")
            model.set_train_scope(str(parameters["train_scope"]))
            batch_key = "fine_tune_batch_size_hepg2" if cell == "HepG2" else "fine_tune_batch_size"
            batch_size = selected_batch_size(
                config.run_root,
                "mlp",
                "fine_tune_hepg2" if cell == "HepG2" else "fine_tune",
                int(config.model("mlp")[batch_key]),
            )
            result = fit_torch_regressor(
                model,
                tensors(adaptation, transformer),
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
                    device=str(config.model("mlp")["device"]),
                ),
                checkpoint_dir=root,
                checkpoint_metadata={
                    **checkpoint_model_identity("mlp", data.contract),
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
