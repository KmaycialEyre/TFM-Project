"""DeepPrime core architecture adapted to the unified F1 input contract."""

from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from models.neural_workflow import NeuralAdapter
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.schema import deepprime_two_channel_sequences
from torch import nn
from torch.nn import functional


class DeepPrimeF1Network(nn.Module):
    """Official convolution/biGRU/fusion skeleton with encoded F1 inputs."""

    def __init__(
        self,
        *,
        num_features: int,
        hidden_size: int = 128,
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        self.sequence_conv_2d = nn.Sequential(
            nn.Conv2d(4, 128, kernel_size=(2, 3), stride=1, padding=(0, 1)),
            nn.BatchNorm2d(128),
            nn.GELU(),
        )
        self.sequence_conv_1d = nn.Sequential(
            nn.Conv1d(128, 108, kernel_size=3, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(2),
            nn.Conv1d(108, 108, kernel_size=3, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(2),
            nn.Conv1d(108, 128, kernel_size=3, padding=1),
            nn.BatchNorm1d(128),
            nn.GELU(),
            nn.AvgPool1d(2),
        )
        self.sequence_gru = nn.GRU(128, hidden_size, batch_first=True, bidirectional=True)
        self.sequence_projection = nn.Linear(2 * hidden_size, 12, bias=False)
        self.numeric_projection = nn.Sequential(
            nn.Linear(int(num_features), 96, bias=False),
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
            nn.Linear(140, 1),
        )
        self._freeze_batch_norm = False

    def forward(self, sequence_tokens: torch.Tensor, numeric: torch.Tensor) -> torch.Tensor:
        tokens = sequence_tokens.long()
        one_hot = functional.one_hot(tokens, num_classes=5)[..., 1:].float()
        sequence = (2.0 * one_hot - 1.0).permute(0, 3, 1, 2).contiguous()
        sequence = torch.squeeze(self.sequence_conv_2d(sequence), 2)
        sequence = self.sequence_conv_1d(sequence)
        sequence, _ = self.sequence_gru(sequence.transpose(1, 2))
        sequence = self.sequence_projection(sequence[:, -1, :])
        numeric_value = self.numeric_projection(numeric.float())
        return functional.softplus(self.head(torch.cat((sequence, numeric_value), dim=1))).squeeze(1)

    def set_train_scope(self, scope: str) -> None:
        if scope not in {"head", "all"}:
            raise ValueError(f"unsupported DeepPrime train scope: {scope}")
        for parameter in self.parameters():
            parameter.requires_grad = scope == "all"
        for parameter in self.head.parameters():
            parameter.requires_grad = True
        self._freeze_batch_norm = True

    def train(self, mode: bool = True) -> DeepPrimeF1Network:
        super().train(mode)
        if mode and self._freeze_batch_norm:
            for module in self.modules():
                if isinstance(module, (nn.BatchNorm1d, nn.BatchNorm2d)):
                    module.eval()
        return self


def build_model(config: ExperimentConfig, input_dim: int) -> DeepPrimeF1Network:
    spec = config.model("deepprime")
    return DeepPrimeF1Network(
        num_features=input_dim,
        hidden_size=int(spec["hidden_size"]),
        dropout=float(spec["dropout"]),
    )


def tensors(
    frame: pd.DataFrame, transformer: SourceFeatureTransformer
) -> tuple[torch.Tensor, ...]:
    sequences = deepprime_two_channel_sequences(frame)
    mapping = {"A": 1, "C": 2, "G": 3, "T": 4, "N": 0}
    encoded = np.zeros((len(frame), 2, 74), dtype=np.uint8)
    for row in range(len(frame)):
        for channel in range(2):
            encoded[row, channel] = [mapping[value] for value in sequences[row, channel]]
    numeric = transformer.transform(frame)
    return torch.from_numpy(encoded), torch.from_numpy(numeric)


ADAPTER = NeuralAdapter(name="deepprime", build_model=build_model, tensors=tensors)
