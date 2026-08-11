from __future__ import annotations

import numpy as np
import torch
from models.base import (
    TorchFitConfig,
    fit_torch_regressor,
    predict_torch_regressor,
    prune_training_checkpoints,
)
from models.mlp.model import UnifiedMLP
from pipeline.checkpoints import load_torch_checkpoint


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
