"""DeepPrime architecture retrained only from random initialization."""

from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from torch import nn
from torch.nn import functional
from torch.utils.data import DataLoader, TensorDataset

from .base import (
    CapabilityReport,
    PegRNABaseline,
    check_capability,
)
from .schema import (
    DEEPPRIME_FEATURES,
    DEEPPRIME_REQUIRED_COLUMNS,
    EDITED_74_COLUMN,
    LABEL_COLUMN,
    TARGET_74_COLUMN,
)


class DeepPrimeNetwork(nn.Module):
    """DeepPrime sequence/numeric fusion architecture."""

    def __init__(
        self,
        hidden_size: int = 128,
        num_layers: int = 1,
        num_features: int = 24,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.sequence_conv_2d = nn.Sequential(
            nn.Conv2d(4, 128, kernel_size=(2, 3), stride=1, padding=(0, 1)),
            nn.BatchNorm2d(128),
            nn.GELU(),
        )
        self.sequence_conv_1d = nn.Sequential(
            nn.Conv1d(128, 108, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(kernel_size=2, stride=2),
            nn.Conv1d(108, 108, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(kernel_size=2, stride=2),
            nn.Conv1d(108, 128, kernel_size=3, stride=1, padding=1),
            nn.BatchNorm1d(128),
            nn.GELU(),
            nn.AvgPool1d(kernel_size=2, stride=2),
        )
        self.sequence_gru = nn.GRU(
            128,
            hidden_size,
            num_layers,
            batch_first=True,
            bidirectional=True,
        )
        self.sequence_projection = nn.Linear(2 * hidden_size, 12, bias=False)
        self.numeric_projection = nn.Sequential(
            nn.Linear(num_features, 96, bias=False),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(96, 64, bias=False),
            nn.ReLU(),
            nn.Dropout(dropout),
            nn.Linear(64, 128, bias=False),
        )
        self.head = nn.Sequential(
            nn.BatchNorm1d(140),
            nn.Dropout(dropout),
            nn.Linear(140, 1, bias=True),
        )

    def forward(self, sequences: torch.Tensor, numeric: torch.Tensor) -> torch.Tensor:
        sequences = torch.squeeze(self.sequence_conv_2d(sequences), 2)
        sequences = self.sequence_conv_1d(sequences)
        sequences, _ = self.sequence_gru(torch.transpose(sequences, 1, 2))
        sequences = self.sequence_projection(sequences[:, -1, :])
        numeric = self.numeric_projection(numeric)
        return functional.softplus(self.head(torch.cat((sequences, numeric), dim=1)))


class DeepPrimeRegressor(PegRNABaseline):
    """Retrain the DeepPrime architecture on a caller-controlled split."""

    name = "deepprime_retrained"
    supports_training = True

    def __init__(self, *, device: str = "cuda:4", random_state: int = 42) -> None:
        self.device = _resolve_device(device)
        self.random_state = int(random_state)
        self.model = DeepPrimeNetwork()
        self.feature_mean: np.ndarray | None = None
        self.feature_std: np.ndarray | None = None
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
            metadata={"device": str(self.device), "selection_metric": "spearman"},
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
        learning_rate: float = 1e-3,
        weight_decay: float = 1e-5,
        patience: int = 8,
    ) -> DeepPrimeRegressor:
        self.preflight(frame, operation="train").require_ready()
        if validation is not None:
            required = (*DEEPPRIME_REQUIRED_COLUMNS,)
            check_capability(
                baseline=self.name,
                operation="validate",
                frame=validation,
                required_columns=required,
            ).require_ready()
        _seed_everything(self.random_state)
        train_numeric = _numeric_matrix(frame)
        self.feature_mean = train_numeric.mean(axis=0, dtype=np.float64).astype(np.float32)
        self.feature_std = train_numeric.std(axis=0, dtype=np.float64).astype(np.float32)
        self.feature_std[self.feature_std < 1e-8] = 1.0
        train_dataset = _dataset(
            frame,
            _resolve_labels(frame, y),
            mean=self.feature_mean,
            std=self.feature_std,
        )
        generator = torch.Generator().manual_seed(self.random_state)
        loader = DataLoader(
            train_dataset,
            batch_size=batch_size,
            shuffle=True,
            generator=generator,
            num_workers=0,
        )
        valid_data = None
        if validation is not None:
            valid_data = (
                _sequence_tensor(validation),
                torch.from_numpy(
                    (_numeric_matrix(validation) - self.feature_mean) / self.feature_std
                ),
                _resolve_labels(validation, validation_y),
            )

        self.model = DeepPrimeNetwork().to(self.device)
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
            total_loss = 0.0
            seen = 0
            for sequences, numeric, labels in loader:
                sequences = sequences.to(self.device)
                numeric = numeric.to(self.device)
                labels = labels.to(self.device)
                optimizer.zero_grad(set_to_none=True)
                predictions = self.model(sequences, numeric).squeeze(1)
                loss = loss_function(predictions, labels)
                loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=5.0)
                optimizer.step()
                count = len(labels)
                total_loss += float(loss.detach().cpu()) * count
                seen += count
            record: dict[str, float | int] = {
                "epoch": epoch,
                "train_mse_log1p": total_loss / max(seen, 1),
            }
            if valid_data is not None:
                valid_sequence, valid_numeric, valid_labels = valid_data
                valid_prediction = self._predict_tensors(
                    valid_sequence,
                    valid_numeric,
                    batch_size=batch_size,
                )
                score = _spearman(valid_labels, valid_prediction)
                record["validation_spearman"] = score
                if score > best_score:
                    best_score = score
                    best_state = copy.deepcopy(self.model.state_dict())
                    epochs_without_improvement = 0
                else:
                    epochs_without_improvement += 1
            self.history.append(record)
            if valid_data is not None and epochs_without_improvement >= int(patience):
                break
        if best_state is not None:
            self.model.load_state_dict(best_state)
        self.model.to("cpu")
        self.is_fitted = True
        return self

    def predict(self, frame: pd.DataFrame, *, batch_size: int = 1024) -> np.ndarray:
        self.preflight(frame, operation="predict").require_ready()
        assert self.feature_mean is not None
        assert self.feature_std is not None
        sequences = _sequence_tensor(frame)
        numeric = torch.from_numpy(
            (_numeric_matrix(frame) - self.feature_mean) / self.feature_std
        )
        log_prediction = self._predict_tensors(sequences, numeric, batch_size=batch_size)
        return np.expm1(log_prediction).clip(min=0.0)

    def _predict_tensors(
        self,
        sequences: torch.Tensor,
        numeric: torch.Tensor,
        *,
        batch_size: int,
    ) -> np.ndarray:
        self.model.to(self.device).eval()
        outputs: list[np.ndarray] = []
        with torch.inference_mode():
            for start in range(0, len(sequences), batch_size):
                stop = min(start + batch_size, len(sequences))
                output = self.model(
                    sequences[start:stop].to(self.device),
                    numeric[start:stop].to(self.device),
                )
                outputs.append(output.squeeze(1).cpu().numpy())
        self.model.to("cpu")
        return np.concatenate(outputs) if outputs else np.empty(0, dtype=np.float32)

    def save(self, path: str | Path) -> None:
        if not self.is_fitted or self.feature_mean is None or self.feature_std is None:
            raise RuntimeError("train the DeepPrime regressor before saving")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "format": "xudongran.deepprime_retrained.v1",
                "state_dict": self.model.state_dict(),
                "feature_names": list(DEEPPRIME_FEATURES),
                "feature_mean": self.feature_mean,
                "feature_std": self.feature_std,
                "history": self.history,
                "random_state": self.random_state,
            },
            path,
        )

    @classmethod
    def load(
        cls,
        path: str | Path,
        *,
        device: str = "cuda:4",
    ) -> DeepPrimeRegressor:
        payload = torch.load(Path(path), map_location="cpu", weights_only=False)
        if payload.get("format") != "xudongran.deepprime_retrained.v1":
            raise ValueError(f"unsupported DeepPrime checkpoint: {path}")
        model = cls(device=device, random_state=int(payload.get("random_state", 42)))
        model.model.load_state_dict(payload["state_dict"])
        model.feature_mean = np.asarray(payload["feature_mean"], dtype=np.float32)
        model.feature_std = np.asarray(payload["feature_std"], dtype=np.float32)
        model.history = list(payload.get("history", []))
        model.is_fitted = True
        return model


def _sequence_tensor(frame: pd.DataFrame) -> torch.Tensor:
    missing = [column for column in (TARGET_74_COLUMN, EDITED_74_COLUMN) if column not in frame]
    if missing:
        raise ValueError(f"missing DeepPrime sequence columns: {missing}")
    sequences = np.zeros((len(frame), 2, 74, 4), dtype=np.float32)
    nucleotide_index = {"A": 0, "C": 1, "G": 2, "T": 3}
    for row_index, columns in enumerate(
        zip(frame[TARGET_74_COLUMN], frame[EDITED_74_COLUMN])
    ):
        for sequence_index, sequence in enumerate(columns):
            text = str(sequence).upper()
            if len(text) != 74:
                raise ValueError(f"DeepPrime sequences must have length 74, found {len(text)}")
            for position, nucleotide in enumerate(text):
                if nucleotide in nucleotide_index:
                    sequences[row_index, sequence_index, position, nucleotide_index[nucleotide]] = 1.0
                elif nucleotide not in {"N", "X", "."}:
                    raise ValueError(f"invalid nucleotide {nucleotide!r} in DeepPrime sequence")
    sequences = 2.0 * sequences - 1.0
    return torch.from_numpy(sequences).permute(0, 3, 1, 2).contiguous()


def _numeric_matrix(frame: pd.DataFrame) -> np.ndarray:
    missing = [column for column in DEEPPRIME_FEATURES if column not in frame]
    if missing:
        raise ValueError(f"missing DeepPrime features: {missing}")
    values = frame.loc[:, DEEPPRIME_FEATURES].to_numpy(dtype=np.float32)
    if not np.isfinite(values).all():
        raise ValueError("DeepPrime numeric features contain NaN or infinity")
    return values


def _resolve_labels(frame: pd.DataFrame, y: Any | None) -> np.ndarray:
    values = frame[LABEL_COLUMN].to_numpy(dtype=np.float32) if y is None else np.asarray(y, dtype=np.float32)
    values = values.reshape(-1)
    if len(values) != len(frame):
        raise ValueError(f"label rows differ from frame rows: {len(values)} != {len(frame)}")
    if not np.isfinite(values).all() or (values < 0).any():
        raise ValueError("DeepPrime efficiency labels must be finite and non-negative")
    return values


def _dataset(
    frame: pd.DataFrame,
    labels: np.ndarray,
    *,
    mean: np.ndarray,
    std: np.ndarray,
) -> TensorDataset:
    numeric = (_numeric_matrix(frame) - mean) / std
    return TensorDataset(
        _sequence_tensor(frame),
        torch.from_numpy(numeric),
        torch.from_numpy(np.log1p(labels).astype(np.float32)),
    )


def _spearman(labels: np.ndarray, log_predictions: np.ndarray) -> float:
    if len(labels) < 2:
        return float("-inf")
    value = spearmanr(labels, np.expm1(log_predictions)).statistic
    return float(value) if np.isfinite(value) else float("-inf")


def _seed_everything(seed: int) -> None:
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


def _resolve_device(value: str) -> torch.device:
    requested = torch.device(value)
    if requested.type == "cuda" and not torch.cuda.is_available():
        raise RuntimeError(f"CUDA was requested ({value}) but is unavailable")
    if (
        requested.type == "cuda"
        and requested.index is not None
        and requested.index >= torch.cuda.device_count()
    ):
        raise RuntimeError(
            f"CUDA device {requested.index} is unavailable; found {torch.cuda.device_count()} devices"
        )
    return requested


def checkpoint_summary(path: str | Path) -> dict[str, Any]:
    """Read lightweight metadata from a retrained checkpoint."""
    payload = torch.load(Path(path), map_location="cpu", weights_only=False)
    return {
        "format": payload.get("format"),
        "feature_names": payload.get("feature_names"),
        "history": payload.get("history", []),
        "random_state": payload.get("random_state"),
    }


def write_history(model: DeepPrimeRegressor, path: str | Path) -> None:
    Path(path).write_text(
        json.dumps(model.history, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
