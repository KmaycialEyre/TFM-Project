"""Shared neural training, prediction, profiling, and checkpoint mechanics."""

from __future__ import annotations

import copy
import random
import time
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import torch
from pipeline.checkpoints import (
    atomic_torch_save,
    load_torch_checkpoint,
    random_state,
    restore_random_state,
)
from pipeline.io import read_json
from scipy.stats import spearmanr
from torch import nn
from torch.utils.data import DataLoader, Dataset


def seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def resolve_device(value: str, *, allowed: Sequence[int] | None = None) -> torch.device:
    device = torch.device(value)
    if device.type == "cuda":
        if not torch.cuda.is_available():
            raise RuntimeError(f"CUDA was requested but unavailable: {value}")
        if device.index is None or device.index < 0 or (allowed is not None and device.index not in set(map(int, allowed))):
            raise RuntimeError(f"CUDA device is invalid or outside the configured list: {value}; allowed={allowed}")
    return device


class TensorPackDataset(Dataset[tuple[tuple[torch.Tensor, ...], torch.Tensor]]):
    def __init__(self, tensors: tuple[torch.Tensor, ...], labels: np.ndarray) -> None:
        if not tensors:
            raise ValueError("at least one input tensor is required")
        length = len(tensors[0])
        if any(len(value) != length for value in tensors):
            raise ValueError("input tensors have inconsistent row counts")
        label_tensor = torch.as_tensor(np.asarray(labels, dtype=np.float32).reshape(-1))
        if len(label_tensor) != length:
            raise ValueError("labels do not align with input tensors")
        self.tensors = tensors
        self.labels = label_tensor

    def __len__(self) -> int:
        return len(self.labels)

    def __getitem__(self, index: int) -> tuple[tuple[torch.Tensor, ...], torch.Tensor]:
        return tuple(value[index] for value in self.tensors), self.labels[index]


@dataclass(frozen=True)
class TorchFitConfig:
    epochs: int
    batch_size: int
    learning_rate: float
    weight_decay: float
    patience: int
    seed: int
    device: str
    num_workers: int = 0
    use_amp: bool = False


@dataclass
class TorchFitResult:
    history: list[dict[str, float | int]]
    best_epoch: int
    best_spearman: float
    elapsed_seconds: float
    peak_memory_bytes: int
    resumed_from_epoch: int


def fit_torch_regressor(
    model: nn.Module,
    train_tensors: tuple[torch.Tensor, ...],
    train_y: np.ndarray,
    *,
    validation_tensors: tuple[torch.Tensor, ...] | None,
    validation_y: np.ndarray | None,
    fit: TorchFitConfig,
    checkpoint_dir: str | Path,
    checkpoint_metadata: dict[str, Any],
    resume: bool = True,
    heartbeat: Callable[..., None] | None = None,
) -> TorchFitResult:
    device = resolve_device(fit.device)
    seed_everything(fit.seed)
    output = Path(checkpoint_dir)
    output.mkdir(parents=True, exist_ok=True)
    last_path = output / "last.pt"
    best_path = output / "best.pt"
    model.to(device)
    optimizer = torch.optim.AdamW(
        [parameter for parameter in model.parameters() if parameter.requires_grad],
        lr=float(fit.learning_rate),
        weight_decay=float(fit.weight_decay),
    )
    generator = torch.Generator().manual_seed(fit.seed)
    start_epoch = 1
    resumed_from = 0
    history: list[dict[str, float | int]] = []
    best_epoch = 0
    best_score = float("-inf")
    best_state: dict[str, torch.Tensor] | None = None
    stale_epochs = 0
    if resume and last_path.is_file():
        payload = load_torch_checkpoint(last_path)
        if payload.get("metadata") != checkpoint_metadata:
            quarantine = output / "incompatible_checkpoints"
            quarantine.mkdir(parents=True, exist_ok=True)
            token = str(time.time_ns())
            last_path.replace(quarantine / f"last.{token}.pt")
            if best_path.is_file():
                best_path.replace(quarantine / f"best.{token}.pt")
        else:
            model.load_state_dict(payload["model_state"])
            optimizer.load_state_dict(payload["optimizer_state"])
            history = list(payload.get("history", []))
            best_epoch = int(payload.get("best_epoch", 0))
            best_score = float(payload.get("best_spearman", float("-inf")))
            best_state = payload.get("best_state")
            stale_epochs = int(payload.get("stale_epochs", 0))
            resumed_from = int(payload["epoch"])
            start_epoch = resumed_from + 1
            if "random_state" in payload:
                restore_random_state(payload["random_state"])
            if "loader_generator_state" in payload:
                generator.set_state(payload["loader_generator_state"])

    loader = DataLoader(
        TensorPackDataset(train_tensors, train_y),
        batch_size=int(fit.batch_size),
        shuffle=True,
        generator=generator,
        num_workers=int(fit.num_workers),
        pin_memory=device.type == "cuda",
        persistent_workers=bool(fit.num_workers),
    )
    loss_function = nn.MSELoss()
    started = time.perf_counter()
    if device.type == "cuda":
        torch.cuda.reset_peak_memory_stats(device)
    for epoch in range(start_epoch, int(fit.epochs) + 1):
        model.train()
        total_loss = 0.0
        seen = 0
        for inputs, labels in loader:
            batch_inputs = tuple(value.to(device, non_blocking=True) for value in inputs)
            labels = labels.to(device, non_blocking=True)
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast(
                device_type=device.type,
                dtype=torch.float16,
                enabled=bool(fit.use_amp and device.type == "cuda"),
            ):
                prediction = model(*batch_inputs).reshape(-1)
                loss = loss_function(prediction, labels)
            if not torch.isfinite(loss):
                raise FloatingPointError(f"non-finite training loss at epoch {epoch}")
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), max_norm=5.0)
            optimizer.step()
            total_loss += float(loss.detach().cpu()) * len(labels)
            seen += len(labels)
        record: dict[str, float | int] = {
            "epoch": epoch,
            "train_mse": total_loss / max(seen, 1),
        }
        score = float("nan")
        if validation_tensors is not None and validation_y is not None:
            prediction = predict_torch_regressor(
                model,
                validation_tensors,
                batch_size=max(int(fit.batch_size), 1),
                device=str(device),
            )
            score = _safe_spearman(validation_y, prediction)
            record["validation_spearman"] = score
            improved = score > best_score
        else:
            improved = True
            score = -float(record["train_mse"])
        if improved:
            best_score = score
            best_epoch = epoch
            best_state = copy.deepcopy(model.state_dict())
            stale_epochs = 0
            atomic_torch_save(
                {
                    "format": "xudongran.adapted_torch_regressor.v1",
                    "metadata": checkpoint_metadata,
                    "model_state": best_state,
                    "epoch": epoch,
                    "best_epoch": best_epoch,
                    "best_spearman": best_score,
                    "history": [*history, record],
                },
                best_path,
            )
        else:
            stale_epochs += 1
        history.append(record)
        atomic_torch_save(
            {
                "format": "xudongran.adapted_torch_training_state.v1",
                "metadata": checkpoint_metadata,
                "model_state": model.state_dict(),
                "optimizer_state": optimizer.state_dict(),
                "epoch": epoch,
                "best_epoch": best_epoch,
                "best_spearman": best_score,
                "best_state": best_state,
                "stale_epochs": stale_epochs,
                "history": history,
                "random_state": random_state(),
                "loader_generator_state": generator.get_state(),
            },
            last_path,
        )
        if heartbeat is not None:
            heartbeat(
                epoch=epoch,
                epochs=fit.epochs,
                train_mse=record["train_mse"],
                validation_spearman=score,
            )
        if validation_tensors is not None and stale_epochs >= int(fit.patience):
            break
    if best_state is None:
        raise RuntimeError("training produced no checkpoint")
    model.load_state_dict(best_state)
    model.to("cpu")
    peak = torch.cuda.max_memory_allocated(device) if device.type == "cuda" else 0
    return TorchFitResult(
        history=history,
        best_epoch=best_epoch,
        best_spearman=best_score,
        elapsed_seconds=time.perf_counter() - started,
        peak_memory_bytes=int(peak),
        resumed_from_epoch=resumed_from,
    )


def predict_torch_regressor(
    model: nn.Module,
    tensors: tuple[torch.Tensor, ...],
    *,
    batch_size: int,
    device: str,
) -> np.ndarray:
    selected = resolve_device(device)
    if not tensors:
        raise ValueError("prediction requires input tensors")
    count = len(tensors[0])
    if any(len(value) != count for value in tensors):
        raise ValueError("prediction tensors are misaligned")
    original_device = next(model.parameters()).device
    was_training = model.training
    model.to(selected).eval()
    outputs: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, count, int(batch_size)):
            stop = min(start + int(batch_size), count)
            inputs = tuple(value[start:stop].to(selected, non_blocking=True) for value in tensors)
            output = model(*inputs).reshape(-1)
            outputs.append(output.float().cpu().numpy())
    model.to(original_device)
    model.train(was_training)
    prediction = np.concatenate(outputs) if outputs else np.empty(0, dtype=np.float32)
    if not np.isfinite(prediction).all():
        raise FloatingPointError("model produced non-finite predictions")
    return prediction


def profile_train_batches(
    model_factory: Callable[[], nn.Module],
    tensors: tuple[torch.Tensor, ...],
    labels: np.ndarray,
    *,
    candidates: Sequence[int],
    device: str,
    steps: int = 20,
) -> list[dict[str, Any]]:
    selected = resolve_device(device)
    results: list[dict[str, Any]] = []
    for batch_size in map(int, candidates):
        torch.cuda.empty_cache()
        model = model_factory().to(selected).train()
        torch.cuda.reset_peak_memory_stats(selected.index)
        optimizer = torch.optim.AdamW(model.parameters(), lr=1e-4)
        started = time.perf_counter()
        completed = 0
        error: str | None = None
        try:
            for step in range(steps):
                start = (step * batch_size) % max(len(labels) - batch_size + 1, 1)
                stop = min(start + batch_size, len(labels))
                inputs = tuple(value[start:stop].to(selected) for value in tensors)
                target = torch.as_tensor(labels[start:stop], dtype=torch.float32, device=selected)
                optimizer.zero_grad(set_to_none=True)
                loss = nn.functional.mse_loss(model(*inputs).reshape(-1), target)
                loss.backward()
                optimizer.step()
                completed += len(target)
            torch.cuda.synchronize(selected.index)
        except torch.cuda.OutOfMemoryError as exc:
            error = f"OutOfMemoryError: {exc}"
        elapsed = time.perf_counter() - started
        results.append(
            {
                "batch_size": batch_size,
                "success": error is None,
                "error": error,
                "elapsed_seconds": elapsed,
                "rows_per_second": completed / max(elapsed, 1e-9),
                "peak_memory_bytes": int(torch.cuda.max_memory_allocated(selected.index)),
            }
        )
        del model, optimizer
        torch.cuda.empty_cache()
        if error is not None:
            break
    return results


def profile_predict_batches(
    model_factory: Callable[[], nn.Module],
    tensors: tuple[torch.Tensor, ...],
    *,
    candidates: Sequence[int],
    device: str,
) -> list[dict[str, Any]]:
    selected = resolve_device(device)
    results: list[dict[str, Any]] = []
    for batch_size in map(int, candidates):
        torch.cuda.empty_cache()
        model = model_factory().to(selected).eval()
        torch.cuda.reset_peak_memory_stats(selected.index)
        started = time.perf_counter()
        completed = 0
        error: str | None = None
        try:
            with torch.inference_mode():
                for start in range(0, len(tensors[0]), batch_size):
                    stop = min(start + batch_size, len(tensors[0]))
                    inputs = tuple(value[start:stop].to(selected) for value in tensors)
                    prediction = model(*inputs).reshape(-1)
                    if not torch.isfinite(prediction).all():
                        raise FloatingPointError("non-finite prediction during batch profile")
                    completed += len(prediction)
            torch.cuda.synchronize(selected.index)
        except torch.cuda.OutOfMemoryError as exc:
            error = f"OutOfMemoryError: {exc}"
        elapsed = time.perf_counter() - started
        results.append(
            {
                "batch_size": batch_size,
                "success": error is None,
                "error": error,
                "elapsed_seconds": elapsed,
                "rows_per_second": completed / max(elapsed, 1e-9),
                "peak_memory_bytes": int(torch.cuda.max_memory_allocated(selected.index)),
            }
        )
        del model
        torch.cuda.empty_cache()
        if error is not None:
            break
    return results


def selected_batch_size(run_root: str | Path, model_name: str, phase: str, fallback: int) -> int:
    path = Path(run_root) / "profiles" / model_name / "batch_profile.json"
    if not path.is_file():
        return int(fallback)
    value = read_json(path)
    selected = value.get("selected", {}).get(phase)
    return int(fallback if selected is None else selected)


def median_best_epoch(best_epochs: Sequence[int], *, max_epochs: int) -> int:
    """Choose a robust full-data epoch count from validation-fold optima."""

    values = np.asarray(list(best_epochs), dtype=np.int64)
    if values.size == 0:
        raise ValueError("at least one validation-fold best epoch is required")
    if np.any(values < 1):
        raise ValueError(f"best epochs must be positive, found {values.tolist()}")
    if int(max_epochs) < 1:
        raise ValueError(f"max_epochs must be positive, found {max_epochs}")
    rounded_median = int(np.floor(float(np.median(values)) + 0.5))
    return min(rounded_median, int(max_epochs))


def prune_training_checkpoints(
    checkpoint_dir: str | Path,
    *,
    keep_best: bool,
) -> list[str]:
    """Remove derived resume files only after validated outputs are published."""

    root = Path(checkpoint_dir)
    names = ["last.pt"] if keep_best else ["last.pt", "best.pt"]
    removed: list[str] = []
    for name in names:
        path = root / name
        if path.is_file():
            path.unlink()
            removed.append(str(path))
    return removed


def _safe_spearman(y_true: np.ndarray, prediction: np.ndarray) -> float:
    if len(y_true) < 2:
        return float("-inf")
    value = spearmanr(np.asarray(y_true).reshape(-1), np.asarray(prediction).reshape(-1)).statistic
    return float(value) if np.isfinite(value) else float("-inf")
