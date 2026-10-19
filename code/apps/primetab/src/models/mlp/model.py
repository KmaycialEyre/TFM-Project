"""Unified-input MLP architecture and tensor conversion."""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np
import pandas as pd
import torch
from pipeline.features import SourceFeatureTransformer
from torch import nn


class UnifiedMLP(nn.Module):
    def __init__(
        self,
        input_dim: int,
        *,
        hidden_dims: Sequence[int] = (256, 128, 64),
        dropout: float = 0.1,
    ) -> None:
        super().__init__()
        layers: list[nn.Module] = []
        previous = int(input_dim)
        for width in map(int, hidden_dims):
            layers.extend([nn.Linear(previous, width), nn.GELU(), nn.Dropout(float(dropout))])
            previous = width
        self.encoder = nn.Sequential(*layers)
        self.head = nn.Linear(previous, 1)

    def forward(self, numeric: torch.Tensor) -> torch.Tensor:
        return self.head(self.encoder(numeric.float())).squeeze(1)

    def set_train_scope(self, scope: str) -> None:
        if scope not in {"head", "all"}:
            raise ValueError(f"unsupported MLP train scope: {scope}")
        for parameter in self.parameters():
            parameter.requires_grad = scope == "all"
        for parameter in self.head.parameters():
            parameter.requires_grad = True


def tensors(frame: pd.DataFrame, transformer: SourceFeatureTransformer) -> tuple[torch.Tensor, ...]:
    values = transformer.transform(frame)
    if values.shape[1] != transformer.width:
        raise ValueError("MLP feature width changed")
    return (torch.from_numpy(np.asarray(values, dtype=np.float32)),)
