"""OPED order-3 Transformer training and inference without published weights."""

from __future__ import annotations

import copy
import importlib.util
import random
import sys
from pathlib import Path
from types import ModuleType
from typing import Any

import numpy as np
import pandas as pd
import torch
from scipy.stats import spearmanr
from torch import nn
from torch.utils.data import DataLoader, Dataset

from .base import CapabilityReport, PegRNABaseline, check_capability
from .schema import (
    LABEL_COLUMN,
    PBS_SEQUENCE_COLUMN,
    RTT_SEQUENCE_COLUMN,
    TARGET_47_COLUMN,
)
from .settings import load_baseline_settings

OPED_SEQUENCE_COLUMNS = (TARGET_47_COLUMN, PBS_SEQUENCE_COLUMN, RTT_SEQUENCE_COLUMN)

DEFAULT_ARCHITECTURE: dict[str, Any] = {
    "ntokens": [4, 16, 64],
    "embedding_size": 64,
    "hidden_size": [2048, 2048, 2048],
    "hidden_size_fully": [1024, 2048, 2048, 1024, 1024, 256],
    "output_size": 1,
    "nhead": 64,
    "num_encoder_layers": [1, 1, 1],
    "dropout": 0.1,
    "softmax_bool": False,
    "other_size": 0,
}


class _OPEDDataset(Dataset[tuple[tuple[torch.Tensor, ...], torch.Tensor]]):
    def __init__(
        self,
        encoded: tuple[torch.Tensor, ...],
        labels: torch.Tensor | None = None,
    ) -> None:
        self.encoded = encoded
        self.labels = labels

    def __len__(self) -> int:
        return len(self.encoded[0])

    def __getitem__(self, index: int) -> Any:
        inputs = tuple(value[index] for value in self.encoded)
        if self.labels is None:
            return inputs
        return inputs, self.labels[index]


class OPEDRegressor(PegRNABaseline):
    """Train the published OPED architecture from random initialization."""

    name = "oped_retrained"
    supports_training = True

    def __init__(
        self,
        *,
        device: str = "cuda:5",
        config_path: str | Path | None = None,
        random_state: int = 42,
        architecture: dict[str, Any] | None = None,
        max_target_length: int = 47,
        max_pbs_length: int = 17,
        max_rtt_length: int = 50,
    ) -> None:
        self.settings = load_baseline_settings("oped", config_path)
        self.device = _resolve_device(device)
        self.random_state = int(random_state)
        self.architecture = copy.deepcopy(DEFAULT_ARCHITECTURE)
        if architecture:
            self.architecture.update(architecture)
        self.max_lengths = {
            TARGET_47_COLUMN: int(max_target_length),
            PBS_SEQUENCE_COLUMN: int(max_pbs_length),
            RTT_SEQUENCE_COLUMN: int(max_rtt_length),
        }
        self.model: nn.Module | None = None
        self.history: list[dict[str, float | int]] = []

    def _source_file(self) -> Path:
        return self.settings.source_path("training_source")

    def preflight(self, frame: pd.DataFrame, *, operation: str = "predict") -> CapabilityReport:
        required = OPED_SEQUENCE_COLUMNS
        if operation == "train":
            required = (*required, LABEL_COLUMN)
        reasons: list[str] = []
        if operation == "predict" and self.model is None:
            reasons.append("model has not been trained or loaded")
        length_errors = _length_errors(frame, self.max_lengths)
        reasons.extend(length_errors)
        return check_capability(
            baseline=self.name,
            operation=operation,
            frame=frame,
            required_columns=required,
            resources=(self.settings.source_dir, self._source_file()),
            reasons=tuple(reasons),
            metadata={
                "device": str(self.device),
                "max_lengths": self.max_lengths,
                "source_commit": self.settings.values.get("commit"),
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
        batch_size: int = 64,
        learning_rate: float = 1e-4,
        weight_decay: float = 1e-5,
        patience: int = 8,
    ) -> OPEDRegressor:
        self.preflight(frame, operation="train").require_ready()
        if validation is not None:
            check_capability(
                baseline=self.name,
                operation="validate",
                frame=validation,
                required_columns=OPED_SEQUENCE_COLUMNS,
                reasons=tuple(_length_errors(validation, self.max_lengths)),
            ).require_ready()
        _seed_everything(self.random_state)
        train_encoded = encode_oped(frame, max_lengths=self.max_lengths)
        train_labels = torch.from_numpy(_labels(frame, y).astype(np.float32))
        loader = DataLoader(
            _OPEDDataset(train_encoded, train_labels),
            batch_size=int(batch_size),
            shuffle=True,
            generator=torch.Generator().manual_seed(self.random_state),
            num_workers=0,
        )
        valid_encoded = None
        valid_labels = None
        if validation is not None:
            valid_encoded = encode_oped(validation, max_lengths=self.max_lengths)
            valid_labels = _labels(validation, validation_y)

        model_class = _load_training_module(self.settings).TransformerEncoderDecoderModelOrder3
        self.model = model_class(**self.architecture).to(self.device)
        optimizer = torch.optim.Adam(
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
            for inputs, labels in loader:
                batch_inputs = tuple(value.to(self.device) for value in inputs)
                labels = labels.to(self.device)
                optimizer.zero_grad(set_to_none=True)
                output, _ = self.model(batch_inputs)
                loss = loss_function(output.squeeze(1), labels)
                loss.backward()
                nn.utils.clip_grad_norm_(self.model.parameters(), max_norm=5.0)
                optimizer.step()
                loss_sum += float(loss.detach().cpu()) * len(labels)
                seen += len(labels)
            record: dict[str, float | int] = {
                "epoch": epoch,
                "train_mse": loss_sum / max(seen, 1),
            }
            if valid_encoded is not None and valid_labels is not None:
                prediction = self._predict_encoded(valid_encoded, batch_size=batch_size)
                score = _spearman(valid_labels, prediction)
                record["validation_spearman"] = score
                if score > best_score:
                    best_score = score
                    best_state = copy.deepcopy(self.model.state_dict())
                    epochs_without_improvement = 0
                else:
                    epochs_without_improvement += 1
            self.history.append(record)
            if valid_encoded is not None and epochs_without_improvement >= int(patience):
                break
        if best_state is not None:
            self.model.load_state_dict(best_state)
        self.model.to("cpu")
        return self

    def predict(self, frame: pd.DataFrame, *, batch_size: int = 256) -> np.ndarray:
        self.preflight(frame).require_ready()
        return self._predict_encoded(
            encode_oped(frame, max_lengths=self.max_lengths),
            batch_size=batch_size,
        )

    def _predict_encoded(
        self,
        encoded: tuple[torch.Tensor, ...],
        *,
        batch_size: int,
    ) -> np.ndarray:
        assert self.model is not None
        self.model.to(self.device).eval()
        loader = DataLoader(
            _OPEDDataset(encoded),
            batch_size=int(batch_size),
            shuffle=False,
            num_workers=0,
        )
        outputs: list[np.ndarray] = []
        with torch.inference_mode():
            for inputs in loader:
                batch_inputs = tuple(value.to(self.device) for value in inputs)
                output, _ = self.model(batch_inputs)
                outputs.append(output.squeeze(1).cpu().numpy())
        self.model.to("cpu")
        return np.concatenate(outputs) if outputs else np.empty(0, dtype=np.float32)

    def save(self, path: str | Path) -> None:
        if self.model is None:
            raise RuntimeError("train the OPED model before saving")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        torch.save(
            {
                "format": "xudongran.oped_retrained.v1",
                "state_dict": self.model.state_dict(),
                "architecture": self.architecture,
                "max_lengths": self.max_lengths,
                "history": self.history,
                "random_state": self.random_state,
                "source_commit": self.settings.values.get("commit"),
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
        config_path: str | Path | None = None,
    ) -> OPEDRegressor:
        payload = torch.load(Path(path), map_location="cpu", weights_only=False)
        if payload.get("format") != "xudongran.oped_retrained.v1":
            raise ValueError(f"unsupported OPED checkpoint: {path}")
        lengths = payload["max_lengths"]
        instance = cls(
            device=device,
            config_path=config_path,
            random_state=int(payload.get("random_state", 42)),
            architecture=payload["architecture"],
            max_target_length=int(lengths[TARGET_47_COLUMN]),
            max_pbs_length=int(lengths[PBS_SEQUENCE_COLUMN]),
            max_rtt_length=int(lengths[RTT_SEQUENCE_COLUMN]),
        )
        model_class = _load_training_module(instance.settings).TransformerEncoderDecoderModelOrder3
        instance.model = model_class(**instance.architecture)
        instance.model.load_state_dict(payload["state_dict"])
        instance.history = list(payload.get("history", []))
        return instance


def encode_oped(
    frame: pd.DataFrame,
    *,
    max_lengths: dict[str, int],
) -> tuple[torch.Tensor, ...]:
    """Encode 1-, 2-, and 3-mer tensors in the exact OPED input order."""

    missing = [column for column in OPED_SEQUENCE_COLUMNS if column not in frame]
    if missing:
        raise ValueError(f"OPED sequence columns are missing: {missing}")
    encoded_by_order: list[torch.Tensor] = []
    sequence_groups = (
        [str(value).upper() for value in frame[TARGET_47_COLUMN]],
        [_reverse_complement(str(value).upper()) for value in frame[PBS_SEQUENCE_COLUMN]],
        [_reverse_complement(str(value).upper()) for value in frame[RTT_SEQUENCE_COLUMN]],
    )
    group_columns = (TARGET_47_COLUMN, PBS_SEQUENCE_COLUMN, RTT_SEQUENCE_COLUMN)
    alphabet = "ACGT"
    for order in (1, 2, 3):
        vocabulary = {
            token: index + 1
            for index, token in enumerate(_tokens(alphabet, order))
        }
        for column, sequences in zip(group_columns, sequence_groups):
            max_length = max_lengths[column] - order + 1
            if max_length < 1:
                raise ValueError(f"{column} maximum length is too short for order {order}")
            matrix = np.zeros((len(frame), max_length), dtype=np.int64)
            for row_index, sequence in enumerate(sequences):
                _validate_dna(sequence, column)
                if len(sequence) > max_lengths[column]:
                    raise ValueError(
                        f"{column} length {len(sequence)} exceeds configured maximum {max_lengths[column]}"
                    )
                encoded_sequence = sequence
                if len(encoded_sequence) < order:
                    # Some DeepPrime rows use 1-2 nt PBS/RTT. Edge padding keeps
                    # every order branch finite while preserving the observed base.
                    encoded_sequence += encoded_sequence[-1] * (order - len(encoded_sequence))
                kmers = [
                    encoded_sequence[i : i + order]
                    for i in range(len(encoded_sequence) - order + 1)
                ]
                for position, kmer in enumerate(kmers):
                    matrix[row_index, position] = vocabulary[kmer]
            encoded_by_order.append(torch.from_numpy(matrix))
    return tuple(encoded_by_order)


def _load_training_module(settings: Any) -> ModuleType:
    source_file = settings.source_path("training_source")
    module_name = "_xudongran_oped_train_model"
    if module_name in sys.modules:
        return sys.modules[module_name]
    source_root = settings.source_dir
    code_dir = source_file.parent
    for path in (str(source_root), str(code_dir)):
        if path not in sys.path:
            sys.path.insert(0, path)
    spec = importlib.util.spec_from_file_location(module_name, source_file)
    if spec is None or spec.loader is None:
        raise ImportError(f"could not load OPED training source: {source_file}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def _tokens(alphabet: str, length: int) -> list[str]:
    values = [""]
    for _ in range(length):
        values = [prefix + nucleotide for prefix in values for nucleotide in alphabet]
    return values


def _reverse_complement(sequence: str) -> str:
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def _validate_dna(sequence: str, column: str) -> None:
    invalid = set(sequence) - set("ACGT")
    if invalid:
        raise ValueError(f"{column} contains invalid DNA characters: {sorted(invalid)}")


def _length_errors(frame: pd.DataFrame, max_lengths: dict[str, int]) -> list[str]:
    errors: list[str] = []
    for column, maximum in max_lengths.items():
        if column not in frame:
            continue
        lengths = frame[column].astype(str).str.len()
        count = int(lengths.gt(maximum).sum())
        if count:
            errors.append(f"{count} rows in {column} exceed the configured maximum {maximum}")
    return errors


def _labels(frame: pd.DataFrame, y: Any | None) -> np.ndarray:
    values = frame[LABEL_COLUMN].to_numpy(dtype=np.float64) if y is None else np.asarray(y, dtype=np.float64)
    values = values.reshape(-1)
    if len(values) != len(frame):
        raise ValueError(f"label rows differ from frame rows: {len(values)} != {len(frame)}")
    if not np.isfinite(values).all():
        raise ValueError("OPED labels contain NaN or infinity")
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
