"""PRIDICT2-style dual-sequence attention adapted to F1 numeric inputs."""

from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from models.neural_workflow import NeuralAdapter
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.schema import pridict_two_channel_sequences
from torch import nn


def _attend(states: torch.Tensor, scorer: nn.Linear, mask: torch.Tensor) -> torch.Tensor:
    scores = scorer(states).squeeze(-1).masked_fill(~mask, float("-inf"))
    weights = torch.softmax(scores, dim=1)
    return torch.bmm(weights.unsqueeze(1), states).squeeze(1)


class PRIDICT274F1Network(nn.Module):
    def __init__(
        self,
        *,
        num_features: int,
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
            nn.Linear(int(num_features), numeric_dim),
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
        initial = initial.long()
        mutated = mutated.long()
        initial_state, _ = self.initial_encoder(self.embedding(initial))
        mutated_state, _ = self.mutated_encoder(self.embedding(mutated))
        vectors = (
            _attend(initial_state, self.initial_global_attention, initial.ne(0)),
            _attend(initial_state, self.initial_local_attention, initial_local_mask.bool()),
            _attend(mutated_state, self.mutated_global_attention, mutated.ne(0)),
            _attend(mutated_state, self.mutated_local_attention, mutated_local_mask.bool()),
            self.numeric_encoder(numeric.float()),
        )
        return self.decoder(torch.cat(vectors, dim=1)).squeeze(1)

    def set_train_scope(self, scope: str) -> None:
        if scope not in {"head", "all"}:
            raise ValueError(f"unsupported PRIDICT2 train scope: {scope}")
        for parameter in self.parameters():
            parameter.requires_grad = scope == "all"
        for parameter in self.decoder.parameters():
            parameter.requires_grad = True


def build_model(config: ExperimentConfig, input_dim: int) -> PRIDICT274F1Network:
    architecture = config.model("pridict2_74bp")["architecture"]
    return PRIDICT274F1Network(num_features=input_dim, **architecture)


def tensors(
    frame: pd.DataFrame, transformer: SourceFeatureTransformer
) -> tuple[torch.Tensor, ...]:
    sequence_pairs = pridict_two_channel_sequences(frame)
    mapping = {"A": 1, "C": 2, "G": 3, "T": 4, "N": 0}
    initial = np.zeros((len(frame), 74), dtype=np.uint8)
    mutated = np.zeros((len(frame), 74), dtype=np.uint8)
    for row in range(len(frame)):
        initial[row] = [mapping[value] for value in sequence_pairs[row, 0]]
        mutated[row] = [mapping[value] for value in sequence_pairs[row, 1]]
    initial_local = np.zeros((len(frame), 74), dtype=bool)
    initial_local[:, 4:24] = True
    mutated_local = (initial != mutated) & (mutated != 0)
    no_edit = ~mutated_local.any(axis=1)
    mutated_local[no_edit, 4:24] = True
    return (
        torch.from_numpy(initial),
        torch.from_numpy(mutated),
        torch.from_numpy(initial_local),
        torch.from_numpy(mutated_local),
        torch.from_numpy(transformer.transform(frame)),
    )


ADAPTER = NeuralAdapter(name="pridict2_74bp", build_model=build_model, tensors=tensors)
