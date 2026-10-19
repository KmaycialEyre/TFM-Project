from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path

import numpy as np
import torch
import yaml
from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    median_best_epoch,
    predict_torch_regressor,
    prune_training_checkpoints,
)
from models.mlp.model import UnifiedMLP
from pipeline.checkpoints import load_torch_checkpoint

EXPERIMENT_ROOT = (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation')


def test_torch_checkpoint_resumes_optimizer_and_epoch(tmp_path) -> None:
    rng = np.random.default_rng(1)
    x = torch.from_numpy(rng.normal(size=(32, 4)).astype(np.float32))
    y = rng.normal(size=32).astype(np.float32)
    metadata = {"model": "test", "signature": "fixed"}
    first = UnifiedMLP(4, hidden_dims=(8,), dropout=0)
    fit_torch_regressor(
        first,
        (x,),
        y,
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(1, 8, 1e-3, 0, 1, 1, "cpu"),
        checkpoint_dir=tmp_path,
        checkpoint_metadata=metadata,
    )
    second = UnifiedMLP(4, hidden_dims=(8,), dropout=0)
    result = fit_torch_regressor(
        second,
        (x,),
        y,
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(2, 8, 1e-3, 0, 2, 1, "cpu"),
        checkpoint_dir=tmp_path,
        checkpoint_metadata=metadata,
    )
    assert result.resumed_from_epoch == 1
    payload = load_torch_checkpoint(tmp_path / "last.pt")
    assert payload["epoch"] == 2
    assert "optimizer_state" in payload
    assert "random_state" in payload


def test_zero_learning_rate_keeps_source_parameters(tmp_path) -> None:
    rng = np.random.default_rng(2)
    x = torch.from_numpy(rng.normal(size=(16, 3)).astype(np.float32))
    y = rng.normal(size=16).astype(np.float32)
    model = UnifiedMLP(3, hidden_dims=(6,), dropout=0)
    before = {name: value.clone() for name, value in model.state_dict().items()}
    fit_torch_regressor(
        model,
        (x,),
        y,
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(1, 4, 0.0, 0.0, 1, 2, "cpu"),
        checkpoint_dir=tmp_path,
        checkpoint_metadata={"model": "zero_lr"},
    )
    assert all(torch.equal(before[name], value) for name, value in model.state_dict().items())


def test_checkpoint_pruning_keeps_only_published_best(tmp_path) -> None:
    (tmp_path / "last.pt").write_bytes(b"resume")
    (tmp_path / "best.pt").write_bytes(b"published")
    removed = prune_training_checkpoints(tmp_path, keep_best=True)
    assert removed == [str(tmp_path / "last.pt")]
    assert not (tmp_path / "last.pt").exists()
    assert (tmp_path / "best.pt").read_bytes() == b"published"


def test_validation_prediction_preserves_training_mode_and_device(tmp_path) -> None:
    rng = np.random.default_rng(9)
    x = torch.from_numpy(rng.normal(size=(32, 4)).astype(np.float32))
    y = rng.normal(size=32).astype(np.float32)
    model = UnifiedMLP(4, hidden_dims=(8,), dropout=0)
    model.train()
    predict_torch_regressor(model, (x,), batch_size=8, device="cpu")
    assert model.training
    assert next(model.parameters()).device.type == "cpu"
    result = fit_torch_regressor(
        model,
        (x,),
        y,
        validation_tensors=(x[:16],),
        validation_y=y[:16],
        fit=TorchFitConfig(2, 8, 1e-3, 0, 2, 9, "cpu"),
        checkpoint_dir=tmp_path / "validated",
        checkpoint_metadata={"model": "validated"},
    )
    assert len(result.history) == 2


def test_validation_early_stopping_runs_patience_after_epoch_one_best(tmp_path) -> None:
    rng = np.random.default_rng(10)
    x = torch.from_numpy(rng.normal(size=(32, 4)).astype(np.float32))
    model = UnifiedMLP(4, hidden_dims=(8,), dropout=0)
    with torch.inference_mode():
        fixed_prediction = model(x).numpy().reshape(-1)
    y = fixed_prediction + rng.normal(scale=0.01, size=len(x)).astype(np.float32)
    result = fit_torch_regressor(
        model,
        (x,),
        y,
        validation_tensors=(x,),
        validation_y=y,
        fit=TorchFitConfig(
            epochs=10,
            batch_size=8,
            learning_rate=0.0,
            weight_decay=0.0,
            patience=2,
            seed=10,
            device="cpu",
        ),
        checkpoint_dir=tmp_path / "early_stop",
        checkpoint_metadata={"model": "early_stop"},
    )
    assert result.best_epoch == 1
    assert [record["epoch"] for record in result.history] == [1, 2, 3]
    assert load_torch_checkpoint(tmp_path / 'early_stop/last.pt')["epoch"] == 3


def test_incompatible_resume_is_quarantined_and_restarted(tmp_path) -> None:
    rng = np.random.default_rng(11)
    x = torch.from_numpy(rng.normal(size=(16, 3)).astype(np.float32))
    y = rng.normal(size=16).astype(np.float32)
    checkpoint_dir = tmp_path / "metadata_change"
    fit_torch_regressor(
        UnifiedMLP(3, hidden_dims=(6,), dropout=0),
        (x,),
        y,
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(1, 4, 1e-3, 0.0, 1, 11, "cpu"),
        checkpoint_dir=checkpoint_dir,
        checkpoint_metadata={"protocol": "old"},
    )
    result = fit_torch_regressor(
        UnifiedMLP(3, hidden_dims=(6,), dropout=0),
        (x,),
        y,
        validation_tensors=None,
        validation_y=None,
        fit=TorchFitConfig(2, 4, 1e-3, 0.0, 2, 11, "cpu"),
        checkpoint_dir=checkpoint_dir,
        checkpoint_metadata={"protocol": "new"},
    )
    assert result.resumed_from_epoch == 0
    quarantine = checkpoint_dir / "incompatible_checkpoints"
    assert len(list(quarantine.glob("last.*.pt"))) == 1
    assert len(list(quarantine.glob("best.*.pt"))) == 1
    assert load_torch_checkpoint(checkpoint_dir / "last.pt")["metadata"] == {"protocol": "new"}


def test_validation_fold_epochs_use_rounded_median() -> None:
    assert median_best_epoch([7, 11, 13, 40], max_epochs=200) == 12
    assert median_best_epoch([250, 250, 250], max_epochs=200) == 200


def test_neural_adaptation_search_has_high_cap_and_early_stopping() -> None:
    config = yaml.safe_load((EXPERIMENT_ROOT / 'configs/search_spaces.yaml').read_text())
    for model_name in ("mlp", "oped", "deepprime", "pridict2_74bp"):
        assert int(config["search"][model_name]["final_max_epochs"]) >= 100
        for candidate in config["search"][model_name]["adaptation_candidates"]:
            assert int(candidate["max_epochs"]) >= 100
            assert 1 < int(candidate["patience"]) < int(candidate["max_epochs"])
            assert "epochs" not in candidate
