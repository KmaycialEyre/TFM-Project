"""Official OPED order-3 encoder/decoder architecture copied into experiment scope."""

from __future__ import annotations

import itertools
import math

import numpy as np
import pandas as pd
import torch
from models.neural_workflow import NeuralAdapter
from pipeline.config import ExperimentConfig
from pipeline.features import SourceFeatureTransformer
from pipeline.schema import oped_columns, reverse_complement
from torch import nn
from torch.nn import functional


class PositionalEncoding(nn.Module):
    def __init__(self, dimension: int, dropout: float, max_length: int = 128) -> None:
        super().__init__()
        self.dropout = nn.Dropout(dropout)
        encoding = torch.zeros(max_length, dimension)
        position = torch.arange(max_length, dtype=torch.float32).unsqueeze(1)
        divisor = torch.exp(
            torch.arange(0, dimension, 2, dtype=torch.float32)
            * (-math.log(10_000.0) / dimension)
        )
        encoding[:, 0::2] = torch.sin(position * divisor)
        encoding[:, 1::2] = torch.cos(position * divisor)
        self.register_buffer("encoding", encoding.unsqueeze(1))

    def forward(self, value: torch.Tensor) -> torch.Tensor:
        return self.dropout(value + self.encoding[: value.size(0)])


class OPEDOrder3Network(nn.Module):
    """The OPED TransformerEncoderDecoderModelOrder3 computation graph."""

    def __init__(
        self,
        *,
        ntokens: list[int],
        embedding_size: int,
        hidden_size: list[int],
        hidden_size_fully: list[int],
        output_size: int,
        nhead: int,
        num_encoder_layers: list[int],
        dropout: float,
        softmax_bool: bool,
        other_size: int,
    ) -> None:
        super().__init__()
        if list(ntokens) != [4, 16, 64]:
            raise ValueError("OPED order-3 token sizes must be [4, 16, 64]")
        self.ntokens = list(map(int, ntokens))
        self.embedding_size = int(embedding_size)
        self.softmax_bool = bool(softmax_bool)
        self.embeddings = nn.ModuleList(
            [nn.Embedding(size + 1, embedding_size, padding_idx=0) for size in self.ntokens]
        )
        self.position = PositionalEncoding(embedding_size, dropout)
        self.encoder_decoders = nn.ModuleList()
        self.attention = nn.ModuleList()
        for _order in range(3):
            for group in range(3):
                if group == 0:
                    layer = nn.TransformerEncoderLayer(
                        d_model=embedding_size,
                        nhead=nhead,
                        dim_feedforward=hidden_size[group],
                        dropout=dropout,
                    )
                    module: nn.Module = nn.TransformerEncoder(
                        layer,
                        num_layers=num_encoder_layers[group],
                        norm=nn.LayerNorm(embedding_size),
                    )
                else:
                    layer = nn.TransformerDecoderLayer(
                        d_model=embedding_size,
                        nhead=nhead,
                        dim_feedforward=hidden_size[group],
                        dropout=dropout,
                    )
                    module = nn.TransformerDecoder(
                        layer,
                        num_layers=num_encoder_layers[group],
                        norm=nn.LayerNorm(embedding_size),
                    )
                self.encoder_decoders.append(module)
                self.attention.append(nn.Linear(embedding_size, 1))
        widths = list(map(int, hidden_size_fully))
        # The public OPED implementation uses the first five entries when the
        # list is longer than four; preserve that behavior for provenance.
        used_widths = widths[:5] if len(widths) > 4 else widths
        input_width = 3 * len(self.ntokens) * embedding_size + int(other_size)
        layers: list[nn.Module] = []
        previous = input_width
        for width in used_widths:
            layers.extend([nn.Linear(previous, width), nn.ReLU(), nn.Dropout(dropout)])
            previous = width
        layers.append(nn.Linear(previous, int(output_size)))
        self.fully_connected_layers = nn.Sequential(*layers)
        for parameter in self.parameters():
            if parameter.dim() > 1:
                nn.init.xavier_uniform_(parameter)

    def forward(self, *encoded: torch.Tensor) -> torch.Tensor:
        if len(encoded) != 9:
            raise ValueError(f"OPED expects nine order/group tensors, found {len(encoded)}")
        memories: list[torch.Tensor] = []
        for order in range(3):
            target_memory: torch.Tensor | None = None
            target_mask: torch.Tensor | None = None
            for group in range(3):
                index = order * 3 + group
                tokens = encoded[index].long()
                mask = tokens.eq(0)
                sequence = self.embeddings[order](tokens.T) * math.sqrt(self.embedding_size)
                sequence = self.position(sequence)
                if group == 0:
                    values = self.encoder_decoders[index](
                        src=sequence,
                        mask=None,
                        src_key_padding_mask=mask,
                    )
                    target_memory = values
                    target_mask = mask
                else:
                    assert target_memory is not None and target_mask is not None
                    values = self.encoder_decoders[index](
                        tgt=sequence,
                        memory=target_memory,
                        tgt_key_padding_mask=mask,
                        memory_key_padding_mask=target_mask,
                    )
                scores = self.attention[index](values).squeeze(-1)
                scores = scores.masked_fill(mask.T, float("-inf"))
                weights = functional.softmax(scores, dim=0)
                pooled = weights.unsqueeze(-1).permute(1, 2, 0).bmm(
                    values.permute(1, 0, 2)
                ).squeeze(1)
                memories.append(pooled)
        output = self.fully_connected_layers(torch.cat(memories, dim=1)).squeeze(1)
        if self.softmax_bool:
            output = functional.softmax(output, dim=-1)
        return output

    def set_train_scope(self, scope: str) -> None:
        if scope not in {"head", "all"}:
            raise ValueError(f"unsupported OPED train scope: {scope}")
        for parameter in self.parameters():
            parameter.requires_grad = scope == "all"
        for parameter in self.fully_connected_layers.parameters():
            parameter.requires_grad = True


def build_model(config: ExperimentConfig, input_dim: int) -> OPEDOrder3Network:
    del input_dim  # OPED is sequence-only in the published architecture.
    return OPEDOrder3Network(**config.model("oped")["architecture"])


def tensors(
    frame: pd.DataFrame, transformer: SourceFeatureTransformer
) -> tuple[torch.Tensor, ...]:
    del transformer
    sequences = oped_columns(frame)
    groups = (
        sequences["target_sequence_47"].astype(str).str.upper().tolist(),
        [reverse_complement(value) for value in sequences["pbs_sequence"].astype(str).str.upper()],
        [reverse_complement(value) for value in sequences["rtt_sequence"].astype(str).str.upper()],
    )
    maxima = (47, 17, 50)
    output: list[torch.Tensor] = []
    for order in (1, 2, 3):
        vocabulary = {
            "".join(token): index + 1
            for index, token in enumerate(itertools.product("ACGT", repeat=order))
        }
        for values, maximum in zip(groups, maxima):
            matrix = np.zeros((len(frame), maximum - order + 1), dtype=np.uint8)
            for row, sequence in enumerate(values):
                encoded = sequence
                if len(encoded) < order:
                    encoded += encoded[-1] * (order - len(encoded))
                for position in range(len(encoded) - order + 1):
                    matrix[row, position] = vocabulary[encoded[position : position + order]]
            output.append(torch.from_numpy(matrix))
    return tuple(output)


ADAPTER = NeuralAdapter(name="oped", build_model=build_model, tensors=tensors)
