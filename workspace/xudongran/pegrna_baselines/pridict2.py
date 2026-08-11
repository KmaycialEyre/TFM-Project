"""PRIDICT2-style dual-sequence retraining for the available 74-bp library."""

from __future__ import annotations

import copy
import random
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from torch import nn
from torch.utils.data import DataLoader, TensorDataset

from .base import CapabilityReport, PegRNABaseline, check_capability
from .schema import (
    DEEPPRIME_FEATURES,
    DEEPPRIME_REQUIRED_COLUMNS,
    EDITED_74_COLUMN,
    LABEL_COLUMN,
    TARGET_74_COLUMN,
)


class PRIDICT2LibraryNetwork(nn.Module):
    """Dual recurrent encoders, local/global attention, and numeric feature fusion."""

    def __init__(
        self,
        *,
        embedding_dim: int = 32,
        hidden_dim: int = 96,
        num_layers: int = 2,
        numeric_dim: int = 128,
        dropout: float = 0.15,
    ) -> None:
        super().__init__()
        self.embedding = nn.Embedding(5, embedding_dim, padding_idx=0)
        self.initial_encoder = nn.GRU(
            embedding_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        self.mutated_encoder = nn.GRU(
            embedding_dim,
            hidden_dim,
            num_layers=num_layers,
            batch_first=True,
            bidirectional=True,
            dropout=dropout if num_layers > 1 else 0.0,
        )
        state_dim = 2 * hidden_dim
        self.initial_global_attention = nn.Linear(state_dim, 1)
        self.initial_local_attention = nn.Linear(state_dim, 1)
        self.mutated_global_attention = nn.Linear(state_dim, 1)
        self.mutated_local_attention = nn.Linear(state_dim, 1)
        self.numeric_encoder = nn.Sequential(
            nn.Linear(len(DEEPPRIME_FEATURES), numeric_dim),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(numeric_dim, numeric_dim),
            nn.ReLU(),
        )
        self.decoder = nn.Sequential(
            nn.Linear(4 * state_dim + numeric_dim, 256),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(256, 64),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 1),
        )

    def forward(
        self,
        initial: torch.Tensor,
        mutated: torch.Tensor,
        initial_local_mask: torch.Tensor,
        mutated_local_mask: torch.Tensor,
        numeric: torch.Tensor,
    ) -> torch.Tensor:
        initial_state, _ = self.initial_encoder(self.embedding(initial))
        mutated_state, _ = self.mutated_encoder(self.embedding(mutated))
        global_mask = initial.ne(0)
        vectors = (
            _attend(initial_state, self.initial_global_attention, global_mask),
            _attend(initial_state, self.initial_local_attention, initial_local_mask),
            _attend(mutated_state, self.mutated_global_attention, global_mask),
            _attend(mutated_state, self.mutated_local_attention, mutated_local_mask),
            self.numeric_encoder(numeric),
        )
        return self.decoder(torch.cat(vectors, dim=1)).squeeze(1)


def _attend(
    states: torch.Tensor,
    scorer: nn.Linear,
    mask: torch.Tensor,
) -> torch.Tensor:
    scores = scorer(states).squeeze(-1).masked_fill(~mask, float("-inf"))
    weights = torch.softmax(scores, dim=1)
    return torch.bmm(weights.unsqueeze(1), states).squeeze(1)


class PRIDICT2LibraryRegressor(PegRNABaseline):
    """Retrain PRIDICT2's model pattern on DeepPrime's 74-bp row representation.

    This adapter is deliberately named as a 74-bp library variant: native
    PRIDICT2 design requires at least 100 bases on both sides of the edit, which
    the current supplementary table does not contain.
    """

    name = "pridict2_74bp_retrained"
    supports_training = True

    def __init__(
        self,
        *,
        device: str = "cuda:5",
        random_state: int = 42,
        architecture: dict[str, Any] | None = None,
    ) -> None:
        self.device = _resolve_device(device)
        self.random_state = int(random_state)
        self.architecture = {
            "embedding_dim": 32,
            "hidden_dim": 96,
            "num_layers": 2,
            "numeric_dim": 128,
            "dropout": 0.15,
        }
        if architecture:
            self.architecture.update(architecture)
        self.model = PRIDICT2LibraryNetwork(**self.architecture)
        self.feature_mean: np.ndarray | None = None
        self.feature_std: np.ndarray | None = None
        self.label_mean: float | None = None
        self.label_std: float | None = None
        self.history: list[dict[str, float | int]] = []
        self.is_fitted = False

    def preflight(self, frame: pd.DataFrame, *, operation: str = "predict") -> CapabilityReport:
        required = (*DEEPPRIME_REQUIRED_COLUMNS,)
        if operation == "train":
            required = (*required, LABEL_COLUMN)
        return check_capability(
            baseline=self.name,
            operation=operation,
            frame=frame,
            required_columns=required,
            reasons=("model has not been trained or loaded",)
            if operation == "predict" and not self.is_fitted
            else (),
            warnings=(
                "74-bp input adaptation; report separately from native PRIDICT2",
            ),
            metadata={
                "device": str(self.device),
                "native_pridict2": False,
                "uses_published_weights": False,
            },
        )

    def fit(
        self,
        frame: pd.DataFrame,
        y: Any | None = None,
        *,
        validation: pd.DataFrame | None = None,
        validation_y: Any | None = None,
        epochs: int = 50,
        batch_size: int = 256,
        learning_rate: float = 3e-4,
        weight_decay: float = 1e-4,
        patience: int = 8,
    ) -> PRIDICT2LibraryRegressor:
        self.preflight(frame, operation="train").require_ready()
        if validation is not None:
            check_capability(
                baseline=self.name,
                operation="validate",
                frame=validation,
                required_columns=DEEPPRIME_REQUIRED_COLUMNS,
            ).require_ready()
        _seed_everything(self.random_state)
        numeric = _numeric(frame)
        labels = _labels(frame, y)
        self.feature_mean = numeric.mean(axis=0, dtype=np.float64).astype(np.float32)
        self.feature_std = numeric.std(axis=0, dtype=np.float64).astype(np.float32)
        self.feature_std[self.feature_std < 1e-8] = 1.0
        self.label_mean = float(labels.mean())
        self.label_std = max(float(labels.std()), 1e-8)
        tensors = _library_tensors(frame, self.feature_mean, self.feature_std)
        dataset = TensorDataset(
            *tensors,
            torch.from_numpy(((labels - self.label_mean) / self.label_std).astype(np.float32)),
        )
        loader = DataLoader(
            dataset,
            batch_size=int(batch_size),
            shuffle=True,
            generator=torch.Generator().manual_seed(self.random_state),
            num_workers=0,
        )
        valid_tensors = None
        valid_labels = None
        if validation is not None:
            valid_tensors = _library_tensors(validation, self.feature_mean, self.feature_std)
            valid_labels = _labels(validation, validation_y)

        self.model = PRIDICT2LibraryNetwork(**self.architecture).to(self.device)
        optimizer = torch.optim.AdamW(
            self.model.parameters(),
            lr=float(learning_rate),
            weight_decay=float(weight_decay),
        )
        loss_function = nn.MSELoss()
        best_state: dict[str, torch.Tensor] | None = None
        best_score = -np.inf
        epochs_without_improvement = 0
        self.history = []
        for epoch in range(1, int(epochs) + 1):
            self.model.train()
            loss_sum = 0.0
            seen = 0
            for batch in loader:
                *inputs, batch_labels = batch
                inputs = [value.to(self.device) for value in inputs]
                batch_labels = batch_labels.to(self.device)
                optimizer.zero_grad(set_to_none=True)
                prediction = self.model(*inputs)
                loss = loss_function(prediction, batch_labels)
                loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=5.0)
                optimizer.step()
                loss_sum += float(loss.detach().cpu()) * len(batch_labels)
                seen += len(batch_labels)
            record: dict[str, float | int] = {
                "epoch": epoch,
                "train_mse_standardized": loss_sum / max(seen, 1),
            }
            if valid_tensors is not None and valid_labels is not None:
                prediction = self._predict_tensors(valid_tensors, batch_size=batch_size)
                score = _spearman(valid_labels, prediction)
                record["validation_spearman"] = score
                if score > best_score:
                    best_score = score
                    best_state = copy.deepcopy(self.model.state_dict())
                    epochs_without_improvement = 0
                else:
                    epochs_without_improvement += 1
            self.history.append(record)
            if valid_tensors is not None and epochs_without_improvement >= int(patience):
                break
        if best_state is not None:
            self.model.load_state_dict(best_state)
        self.model.to("cpu")
        self.is_fitted = True
        return self

    def predict(self, frame: pd.DataFrame, *, batch_size: int = 1024) -> np.ndarray:
        self.preflight(frame).require_ready()
        assert self.feature_mean is not None and self.feature_std is not None
        return self._predict_tensors(
            _library_tensors(frame, self.feature_mean, self.feature_std),
            batch_size=batch_size,
        )

    def _predict_tensors(
        self,
        tensors: tuple[torch.Tensor, ...],
        *,
        batch_size: int,
    ) -> np.ndarray:
        assert self.label_mean is not None and self.label_std is not None
        self.model.to(self.device).eval()
        loader = DataLoader(
            TensorDataset(*tensors),
            batch_size=int(batch_size),
            shuffle=False,
            num_workers=0,
        )
        outputs: list[np.ndarray] = []
        with torch.inference_mode():
            for batch in loader:
                prediction = self.model(*[value.to(self.device) for value in batch])
                outputs.append(prediction.cpu().numpy())
        self.model.to("cpu")
        standardized = np.concatenate(outputs) if outputs else np.empty(0, dtype=np.float32)
        return standardized * self.label_std + self.label_mean

    def save(self, path: str | Path) -> None:
        if not self.is_fitted:
            raise RuntimeError("train the PRIDICT2 74-bp model before saving")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "format": "xudongran.pridict2_74bp_retrained.v1",
                "state_dict": self.model.state_dict(),
                "architecture": self.architecture,
                "feature_mean": self.feature_mean,
                "feature_std": self.feature_std,
                "label_mean": self.label_mean,
                "label_std": self.label_std,
                "history": self.history,
                "random_state": self.random_state,
                "uses_published_weights": False,
            },
            path,
        )

    @classmethod
    def load(
        cls,
        path: str | Path,
        *,
        device: str = "cuda:5",
    ) -> PRIDICT2LibraryRegressor:
        payload = torch.load(Path(path), map_location="cpu", weights_only=False)
        if payload.get("format") != "xudongran.pridict2_74bp_retrained.v1":
            raise ValueError(f"unsupported PRIDICT2 74-bp checkpoint: {path}")
        model = cls(
            device=device,
            random_state=int(payload.get("random_state", 42)),
            architecture=payload["architecture"],
        )
        model.model.load_state_dict(payload["state_dict"])
        model.feature_mean = np.asarray(payload["feature_mean"], dtype=np.float32)
        model.feature_std = np.asarray(payload["feature_std"], dtype=np.float32)
        model.label_mean = float(payload["label_mean"])
        model.label_std = float(payload["label_std"])
        model.history = list(payload.get("history", []))
        model.is_fitted = True
        return model


def _library_tensors(
    frame: pd.DataFrame,
    mean: np.ndarray,
    std: np.ndarray,
) -> tuple[torch.Tensor, ...]:
    initial = np.zeros((len(frame), 74), dtype=np.int64)
    mutated = np.zeros((len(frame), 74), dtype=np.int64)
    initial_local = np.zeros((len(frame), 74), dtype=bool)
    mutated_local = np.zeros((len(frame), 74), dtype=bool)
    token = {"A": 1, "C": 2, "G": 3, "T": 4}
    for row_index, (wide, masked) in enumerate(
        zip(frame[TARGET_74_COLUMN], frame[EDITED_74_COLUMN])
    ):
        wide = str(wide).upper()
        masked = str(masked).upper()
        if len(wide) != 74 or len(masked) != 74:
            raise ValueError("PRIDICT2 74-bp adaptation requires two aligned 74-base strings")
        edited_full = "".join(
            reference if edited in {"X", "N", "."} else edited
            for reference, edited in zip(wide, masked)
        )
        try:
            initial[row_index] = [token[value] for value in wide]
            mutated[row_index] = [token[value] for value in edited_full]
        except KeyError as exc:
            raise ValueError(f"invalid DNA character in PRIDICT2 input: {exc.args[0]!r}") from exc
        initial_local[row_index, 4:24] = True
        mutated_local[row_index] = np.asarray(
            [value not in {"X", "N", "."} for value in masked],
            dtype=bool,
        )
    numeric = (_numeric(frame) - mean) / std
    return (
        torch.from_numpy(initial),
        torch.from_numpy(mutated),
        torch.from_numpy(initial_local),
        torch.from_numpy(mutated_local),
        torch.from_numpy(numeric),
    )


def _numeric(frame: pd.DataFrame) -> np.ndarray:
    values = frame.loc[:, DEEPPRIME_FEATURES].to_numpy(dtype=np.float32)
    if not np.isfinite(values).all():
        raise ValueError("PRIDICT2 numeric features contain NaN or infinity")
    return values


def _labels(frame: pd.DataFrame, y: Any | None) -> np.ndarray:
    values = frame[LABEL_COLUMN].to_numpy(dtype=np.float64) if y is None else np.asarray(y, dtype=np.float64)
    values = values.reshape(-1)
    if len(values) != len(frame) or not np.isfinite(values).all():
        raise ValueError("invalid PRIDICT2 efficiency labels")
    return values


def _spearman(labels: np.ndarray, predictions: np.ndarray) -> float:
    value = spearmanr(labels, predictions).statistic
    return float(value) if np.isfinite(value) else float("-inf")


def _seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _resolve_device(value: str) -> torch.device:
    device = torch.device(value)
    if device.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError(f"CUDA was requested ({value}) but is unavailable")
    if (
        device.type == "cuda"
        and device.index is not None
        and device.index >= torch.cuda.device_count()
    ):
        raise RuntimeError(
            f"CUDA device {device.index} is unavailable; found {torch.cuda.device_count()} devices"
        )
    return device
