"""Compatibility loader and batched inference for the published OPED checkpoint."""

from __future__ import annotations

import argparse
import itertools
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn

from official_reference.common import (
    ROW_ID,
    SOURCE_ID,
    OfficialReferenceConfig,
    run_recoverable_unit,
    unique_test_observations,
)
from pipeline.io import sha256_file, stable_hash

FC_WIDTHS = (1024, 2048, 2048, 1024, 1024, 256)


def reverse_complement(sequence: str) -> str:
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def encode_order3(
    frame: pd.DataFrame,
    *,
    target_length: int = 47,
    pbs_max_length: int = 17,
    rtt_max_length: int = 50,
) -> tuple[torch.Tensor, ...]:
    """Encode target/PBS/RT at nucleotide, dinucleotide and trinucleotide order."""

    target = frame["oriented_74nt_window"].astype(str).str.upper().str[:target_length].tolist()
    pbs = [reverse_complement(value) for value in frame["pbs"].astype(str).str.upper()]
    rtt = [reverse_complement(value) for value in frame["rtt"].astype(str).str.upper()]
    groups = (target, pbs, rtt)
    maxima = (target_length, pbs_max_length, rtt_max_length)
    output: list[torch.Tensor] = []
    for order in (1, 2, 3):
        vocabulary = {
            "".join(token): index + 1
            for index, token in enumerate(itertools.product("ACGT", repeat=order))
        }
        for values, maximum in zip(groups, maxima):
            matrix = np.zeros((len(frame), maximum - order + 1), dtype=np.int64)
            for row, sequence in enumerate(values):
                invalid = set(sequence) - set("ACGT")
                if invalid:
                    raise ValueError(f"OPED input contains non-DNA characters: {sorted(invalid)}")
                if len(sequence) > maximum:
                    raise ValueError(f"OPED sequence length {len(sequence)} exceeds configured maximum {maximum}")
                encoded = sequence
                if len(encoded) < order:
                    encoded += encoded[-1] * (order - len(encoded))
                for position in range(len(encoded) - order + 1):
                    matrix[row, position] = vocabulary[encoded[position : position + order]]
            output.append(torch.from_numpy(matrix))
    return tuple(output)


def load_official_model(repo: Path, checkpoint: Path, device: torch.device) -> nn.Module:
    """Move the old full-object pickle into a fresh modern-PyTorch module graph."""

    import torch.nn.modules.linear as linear

    linear._LinearWithBias = nn.Linear  # compatibility name used by the PyTorch 1.x pickle
    if str(repo) not in sys.path:
        sys.path.insert(0, str(repo))
    from pegRNA_PredictingCodes import train_model

    sys.modules["train_model"] = train_model
    legacy = torch.load(checkpoint, map_location="cpu", weights_only=False)
    state = legacy.state_dict()
    del legacy
    model = train_model.TransformerEncoderDecoderModelOrder3(
        ntokens=[4, 16, 64],
        embedding_size=64,
        hidden_size=[2048, 2048, 2048],
        hidden_size_fully=None,
        output_size=1,
        nhead=64,
        num_encoder_layers=[1, 1, 1],
        dropout=0.1,
        softmax_bool=False,
        other_size=0,
    )
    layers: list[nn.Module] = []
    previous = 3 * 3 * 64
    for width in FC_WIDTHS:
        layers.extend([nn.Linear(previous, width), nn.ReLU(), nn.Dropout(0.1)])
        previous = width
    layers.append(nn.Linear(previous, 1))
    model.fully_connected_layers = nn.Sequential(*layers)
    model.load_state_dict(state, strict=True)
    model.to(device).eval()
    return model


def predict(
    model: nn.Module,
    frame: pd.DataFrame,
    config: OfficialReferenceConfig,
    device: torch.device,
) -> np.ndarray:
    spec = config.sources["oped"]
    encoded = encode_order3(
        frame,
        target_length=int(spec["target_length"]),
        pbs_max_length=int(spec["pbs_max_length"]),
        rtt_max_length=int(spec["rtt_max_length"]),
    )
    batch_size = int(config.runtime["oped_batch_size"])
    parts: list[np.ndarray] = []
    with torch.inference_mode():
        for start in range(0, len(frame), batch_size):
            end = min(start + batch_size, len(frame))
            batch = tuple(value[start:end].to(device) for value in encoded)
            raw, _ = model(batch)
            parts.append(raw.squeeze(1).cpu().numpy())
    prediction = np.concatenate(parts).astype(np.float64) / 100.0
    if not np.isfinite(prediction).all():
        raise ValueError("OPED predictions contain non-finite values")
    return prediction.astype(np.float32)


def run(config: OfficialReferenceConfig, *, limit: int | None = None) -> Path:
    spec = config.sources["oped"]
    checkpoint = config.path(spec["checkpoint"])
    if sha256_file(checkpoint) != spec["checkpoint_sha256"]:
        raise ValueError("OPED checkpoint checksum changed")
    columns = [ROW_ID, SOURCE_ID, "source_sheet", "cell_line", "oriented_74nt_window", "pbs", "rtt"]
    observations = unique_test_observations(config, limit=limit)
    wide_sequences = pd.read_parquet(config.path(config.data["wide_table"]), columns=columns)
    observations = observations.drop(columns=[column for column in columns[4:] if column in observations])
    observations = observations.merge(wide_sequences, on=[ROW_ID, SOURCE_ID, "source_sheet", "cell_line"])
    output_root = config.output_root if limit is None else config.output_root.parent / "official_reference_smoke"
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    model = load_official_model(config.path(spec["repo"]), checkpoint, device)
    checkpoint_rows = int(config.runtime["oped_checkpoint_rows"])
    chunks: list[pd.DataFrame] = []
    for chunk_index, start in enumerate(range(0, len(observations), checkpoint_rows)):
        selected = observations.iloc[start : start + checkpoint_rows].copy()
        output = output_root / "cache" / "oped" / "chunks" / f"chunk_{chunk_index:05d}.parquet"
        signature = {
            "runner_sha256": sha256_file(__file__),
            "config_sha256": sha256_file(config.config_path),
            "checkpoint_sha256": spec["checkpoint_sha256"],
            "row_digest": stable_hash(list(selected[ROW_ID])),
        }

        def compute(selected: pd.DataFrame = selected) -> pd.DataFrame:
            prediction = predict(model, selected, config, device)
            return pd.DataFrame(
                {
                    ROW_ID: selected[ROW_ID].to_numpy(),
                    SOURCE_ID: selected[SOURCE_ID].to_numpy(),
                    "cell_line": selected["cell_line"].to_numpy(),
                    "source_sheet": selected["source_sheet"].astype(str).to_numpy(),
                    "model": "oped_official",
                    "prediction": prediction,
                    "prediction_mode": "direct_legacy_checkpoint_compatibility_graph",
                    "evaluation_tier": "external_pretrained_unknown_training_overlap",
                }
            )

        if limit is None:
            chunks.append(
                run_recoverable_unit(config, f"oped/chunk_{chunk_index:05d}", signature, output, compute)
            )
        else:
            frame = compute()
            output.parent.mkdir(parents=True, exist_ok=True)
            frame.to_parquet(output, index=False)
            chunks.append(frame)
    combined = pd.concat(chunks, ignore_index=True)
    path = output_root / "cache" / "oped" / "predictions.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(path, index=False)
    return path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    print(run(OfficialReferenceConfig.load(args.config), limit=args.limit))


if __name__ == "__main__":
    main()
