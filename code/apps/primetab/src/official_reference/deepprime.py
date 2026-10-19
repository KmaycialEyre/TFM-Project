"""DeepPrime inference with the authors' exact 24-feature checkpoint contract."""

from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch import nn
from torch.nn import functional

from official_reference.common import (
    ROW_ID,
    SOURCE_ID,
    OfficialReferenceConfig,
    checkpoint_digest,
    join_raw,
    raw_mirror_path,
    run_recoverable_unit,
    unique_test_observations,
)
from pipeline.io import sha256_file

TARGET_COLUMN = (
    "Wide target sequence\n(Target 74bps = 4bp neighboring sequence + 20 bp protospacer "
    "+ 3 bp NGG + 47 bp neighboring sequence)"
)
EDITED_COLUMN = "Edited target sequence\n(Target 74bps = RT-PBS corresponding region and masked by 'x')"
FEATURE_COLUMNS = (
    "PBSlen",
    "RTlen",
    "RT-PBSlen",
    "Edit_pos",
    "Edit_len",
    "RHA_len",
    "type_sub",
    "type_ins",
    "type_del",
    "Tm1",
    "Tm2",
    "Tm2new",
    "Tm3",
    "Tm4",
    "TmD",
    "nGCcnt1",
    "nGCcnt2",
    "nGCcnt3",
    "fGCcont1",
    "fGCcont2",
    "fGCcont3",
    "MFE3",
    "MFE4",
    "DeepSpCas9_score",
)


class OfficialDeepPrimeNetwork(nn.Module):
    """Published GeneInteractionModel, kept local so imports cannot resolve another repo's src."""

    def __init__(self) -> None:
        super().__init__()
        self.c1 = nn.Sequential(
            nn.Conv2d(4, 128, kernel_size=(2, 3), stride=1, padding=(0, 1)),
            nn.BatchNorm2d(128),
            nn.GELU(),
        )
        self.c2 = nn.Sequential(
            nn.Conv1d(128, 108, 3, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(2, 2),
            nn.Conv1d(108, 108, 3, padding=1),
            nn.BatchNorm1d(108),
            nn.GELU(),
            nn.AvgPool1d(2, 2),
            nn.Conv1d(108, 128, 3, padding=1),
            nn.BatchNorm1d(128),
            nn.GELU(),
            nn.AvgPool1d(2, 2),
        )
        self.r = nn.GRU(128, 128, 1, batch_first=True, bidirectional=True)
        self.s = nn.Linear(256, 12, bias=False)
        self.d = nn.Sequential(
            nn.Linear(24, 96, bias=False),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(96, 64, bias=False),
            nn.ReLU(),
            nn.Dropout(0.1),
            nn.Linear(64, 128, bias=False),
        )
        self.head = nn.Sequential(nn.BatchNorm1d(140), nn.Dropout(0.1), nn.Linear(140, 1))

    def forward(self, sequence: torch.Tensor, features: torch.Tensor) -> torch.Tensor:
        encoded = torch.squeeze(self.c1(sequence), 2)
        encoded = self.c2(encoded)
        encoded, _ = self.r(torch.transpose(encoded, 1, 2))
        encoded = self.s(encoded[:, -1, :])
        numeric = self.d(features)
        return functional.softplus(self.head(torch.cat((encoded, numeric), dim=1)))


def encode_sequences(frame: pd.DataFrame) -> np.ndarray:
    """Vectorized equivalent of the official seq_concat(...).permute(0,3,1,2)."""

    channels = []
    bases = np.asarray(list("ACGT"), dtype="U1")
    for column in (TARGET_COLUMN, EDITED_COLUMN):
        values = frame[column].astype(str).str.upper()
        if not values.str.len().eq(74).all():
            raise ValueError(f"DeepPrime {column!r} must contain 74-character sequences")
        matrix = np.asarray([list(value) for value in values], dtype="U1")
        channels.append((matrix[..., None] == bases).astype(np.float32))
    stacked = np.stack(channels, axis=1)
    return np.transpose(2.0 * stacked - 1.0, (0, 3, 1, 2))


def normalized_features(frame: pd.DataFrame, weights_root: Path) -> np.ndarray:
    values = frame.loc[:, FEATURE_COLUMNS].apply(pd.to_numeric, errors="raise")
    mean = pd.read_csv(weights_root / "DeepPrime_base" / "mean.csv", header=None, index_col=0).squeeze()
    std = pd.read_csv(weights_root / "DeepPrime_base" / "std.csv", header=None, index_col=0).squeeze()
    mean = mean.reindex(FEATURE_COLUMNS)
    std = std.reindex(FEATURE_COLUMNS)
    if mean.isna().any() or std.isna().any() or (std == 0).any():
        raise ValueError("DeepPrime normalization files do not match the 24-feature contract")
    result = (values.to_numpy(dtype=np.float32) - mean.to_numpy(dtype=np.float32)) / std.to_numpy(
        dtype=np.float32
    )
    if not np.isfinite(result).all():
        raise ValueError("DeepPrime normalized inputs contain non-finite values")
    return result.astype(np.float32, copy=False)


def predict(
    frame: pd.DataFrame,
    model_dir: Path,
    weights_root: Path,
    *,
    device: torch.device,
    batch_size: int,
) -> np.ndarray:
    sequence = torch.from_numpy(encode_sequences(frame))
    features = torch.from_numpy(normalized_features(frame, weights_root))
    checkpoints = sorted(model_dir.glob("*.pt"))
    if not checkpoints:
        raise FileNotFoundError(f"no DeepPrime checkpoints in {model_dir}")
    ensemble = np.zeros(len(frame), dtype=np.float64)
    for checkpoint in checkpoints:
        model = OfficialDeepPrimeNetwork().to(device)
        state = torch.load(checkpoint, map_location=device, weights_only=True)
        model.load_state_dict(state, strict=True)
        model.eval()
        parts: list[np.ndarray] = []
        with torch.inference_mode():
            for start in range(0, len(frame), batch_size):
                end = min(start + batch_size, len(frame))
                raw = model(sequence[start:end].to(device), features[start:end].to(device))
                parts.append(torch.expm1(raw).squeeze(1).cpu().numpy())
        ensemble += np.concatenate(parts).astype(np.float64)
        del model, state
    prediction = ensemble / len(checkpoints) / 100.0
    if not np.isfinite(prediction).all():
        raise ValueError("DeepPrime predictions contain non-finite values")
    return prediction.astype(np.float32)


def run(config: OfficialReferenceConfig, *, limit: int | None = None) -> Path:
    spec = config.sources["deepprime"]
    observations = unique_test_observations(config, limit=limit)
    observations["source_sheet"] = observations["source_sheet"].astype(str)
    weights_root = config.path(spec["weights_root"])
    output_root = config.output_root if limit is None else config.output_root.parent / "official_reference_smoke"
    outputs: list[pd.DataFrame] = []
    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    batch_size = int(config.runtime["deepprime_batch_size"])
    variants = {
        "base": {
            "model": "deepprime_official_base",
            "tier": "zero_shot_HEK293T_PE2",
            "mode": "direct_official_checkpoint_ensemble",
        },
        "matched": {
            "model": "deepprime_official_matched",
            "tier": "matched_condition_possible_training_overlap",
            "mode": "direct_official_checkpoint_ensemble",
        },
    }
    for variant, metadata in variants.items():
        for sheet, raw_filename in spec["raw_sheet_files"].items():
            selected = observations.loc[observations["source_sheet"].eq(str(sheet))].copy()
            if selected.empty:
                continue
            raw = pd.read_parquet(raw_mirror_path(config, raw_filename))
            merged = join_raw(selected, raw)
            directory_name = (
                spec["base_model_dir"] if variant == "base" else spec["matched_model_dirs"][str(sheet)]
            )
            model_dir = weights_root / directory_name
            checkpoints = sorted(model_dir.glob("*.pt"))
            output = output_root / "cache" / "deepprime" / variant / f"sheet_{sheet}.parquet"
            signature = {
                "runner_sha256": sha256_file(__file__),
                "config_sha256": sha256_file(config.config_path),
                "variant": variant,
                "sheet": str(sheet),
                "checkpoint_digest": checkpoint_digest(checkpoints),
                "observation_ids": list(merged[ROW_ID]),
            }

            def compute(merged: pd.DataFrame = merged, model_dir: Path = model_dir) -> pd.DataFrame:
                prediction = predict(
                    merged,
                    model_dir,
                    weights_root,
                    device=device,
                    batch_size=batch_size,
                )
                return pd.DataFrame(
                    {
                        ROW_ID: merged[ROW_ID].to_numpy(),
                        SOURCE_ID: merged[SOURCE_ID].to_numpy(),
                        "cell_line": merged["cell_line"].to_numpy(),
                        "source_sheet": str(sheet),
                        "model": metadata["model"],
                        "prediction": prediction,
                        "prediction_mode": metadata["mode"],
                        "evaluation_tier": metadata["tier"],
                    }
                )

            if limit is None:
                outputs.append(
                    run_recoverable_unit(
                        config, f"deepprime/{variant}/sheet_{sheet}", signature, output, compute
                    )
                )
            else:
                frame = compute()
                output.parent.mkdir(parents=True, exist_ok=True)
                frame.to_parquet(output, index=False)
                outputs.append(frame)
    combined = pd.concat(outputs, ignore_index=True)
    combined_path = output_root / "cache" / "deepprime" / "predictions.parquet"
    combined_path.parent.mkdir(parents=True, exist_ok=True)
    combined.to_parquet(combined_path, index=False)
    return combined_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    print(run(OfficialReferenceConfig.load(args.config), limit=args.limit))


if __name__ == "__main__":
    main()
