"""Frozen column contracts and unified-input sequence adapters."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml

ROW_ID = "observation_id"
GROUP_ID = "target_locus_id"
CELL = "cell_line"
LABEL = "editing_efficiency_fraction"
WINDOW = "oriented_74nt_window"
PBS = "pbs"
RTT = "rtt"
RTT_ORIGINAL = "rtt_original"
EXTENSION = "extension"
SEQUENCE_COLUMNS = (WINDOW, PBS, RTT, RTT_ORIGINAL, EXTENSION)
DNA = frozenset("ACGT")
CATEGORICAL_DNA_WIDTHS = {
    "pam_before": 3,
    "pam_after": 3,
    "base_before_edit": 1,
    "base_after_edit": 1,
    "base_before_nick": 1,
    "base_after_nick": 1,
}


@dataclass(frozen=True)
class FeatureContract:
    name: str
    columns: tuple[str, ...]

    @classmethod
    def from_registry(cls, path: str | Path, name: str) -> FeatureContract:
        with Path(path).open("r", encoding="utf-8") as handle:
            registry = yaml.safe_load(handle)
        sets = registry["feature_sets"]

        def resolve(selected: str) -> list[str]:
            spec = sets[selected]
            inherited = resolve(spec["inherits"]) if spec.get("inherits") else []
            return [*inherited, *map(str, spec["features"])]

        columns = tuple(resolve(name))
        if len(columns) != len(set(columns)):
            raise ValueError(f"feature registry {name} contains duplicate columns")
        expected = int(sets[name]["expected_width"])
        if len(columns) != expected:
            raise ValueError(f"feature width mismatch for {name}: {len(columns)} != {expected}")
        never = set(map(str, registry.get("never_features", [])))
        forbidden = never & set(columns)
        if forbidden:
            raise ValueError(f"forbidden lineage/label columns entered {name}: {sorted(forbidden)}")
        return cls(name=name, columns=columns)

    @property
    def encoded_columns(self) -> tuple[str, ...]:
        output: list[str] = []
        for column in self.columns:
            width = CATEGORICAL_DNA_WIDTHS.get(column)
            if width is None:
                output.append(column)
                continue
            output.extend(
                f"{column}__position_{position}__{base}"
                for position in range(width)
                for base in "ACGT"
            )
        return tuple(output)

    @property
    def encoded_width(self) -> int:
        return len(self.encoded_columns)


def require_columns(frame: pd.DataFrame, columns: tuple[str, ...] | list[str]) -> None:
    missing = [column for column in columns if column not in frame]
    if missing:
        raise ValueError(f"table is missing required columns: {missing}")


def validate_sequences(frame: pd.DataFrame) -> None:
    require_columns(frame, list(SEQUENCE_COLUMNS))
    if not frame[WINDOW].astype("string").str.len().eq(74).all():
        raise ValueError("oriented_74nt_window must contain exactly 74 bases per row")
    for column in SEQUENCE_COLUMNS:
        values = frame[column].astype("string")
        if values.isna().any() or values.str.len().lt(1).any():
            raise ValueError(f"{column} contains a missing or empty sequence")
        invalid = values.map(lambda value: bool(set(str(value).upper()) - DNA))
        if invalid.any():
            raise ValueError(f"{column} contains characters outside A/C/G/T")


def oped_columns(frame: pd.DataFrame) -> pd.DataFrame:
    """Return OPED's target/PBS/RTT contract from unified canonical sequences."""

    validate_sequences(frame)
    return pd.DataFrame(
        {
            "target_sequence_47": frame[WINDOW].astype(str).str.upper().str[:47],
            "pbs_sequence": frame[PBS].astype(str).str.upper(),
            "rtt_sequence": frame[RTT].astype(str).str.upper(),
        },
        index=frame.index,
    )


def deepprime_two_channel_sequences(frame: pd.DataFrame) -> np.ndarray:
    """Build the documented F1-adapted two-channel 74-bp representation.

    Channel zero is the oriented genomic target. Channel one is the canonical
    pegRNA extension (RTT+PBS), right-padded with unknown tokens. The original
    DeepPrime masked/aligned channel is unavailable in unified v1.1, so this
    representation is intentionally identified as an adapted input.
    """

    validate_sequences(frame)
    result = np.empty((len(frame), 2), dtype="U74")
    for position, (window, extension) in enumerate(zip(frame[WINDOW], frame[EXTENSION])):
        target = str(window).upper()
        second = str(extension).upper()
        if len(second) > 74:
            raise ValueError(f"extension exceeds 74 bases at local row {position}")
        result[position, 0] = target
        result[position, 1] = second + "N" * (74 - len(second))
    return result


def pridict_two_channel_sequences(frame: pd.DataFrame) -> np.ndarray:
    """Build original and reconstructed edited 74-bp inputs for PRIDICT2-74bp-F1."""

    validate_sequences(frame)
    result = np.empty((len(frame), 2), dtype="U74")
    nick_index = 21  # 4-bp flank + 17 bases within the 20-bp protospacer.
    for position, (window, rtt, original_rtt) in enumerate(
        zip(frame[WINDOW], frame[RTT], frame[RTT_ORIGINAL])
    ):
        original = str(window).upper()
        edited_segment = reverse_complement(str(rtt).upper())
        original_segment_length = len(str(original_rtt))
        edited = (
            original[:nick_index]
            + edited_segment
            + original[nick_index + original_segment_length :]
        )
        edited = (edited + "N" * 74)[:74]
        result[position, 0] = original
        result[position, 1] = edited
    return result


def reverse_complement(sequence: str) -> str:
    return sequence.translate(str.maketrans("ACGT", "TGCA"))[::-1]


def checkpoint_model_identity(name: str, contract: FeatureContract) -> dict[str, Any]:
    numeric_width = 0 if name == "oped" else contract.encoded_width
    return {
        "model_name": name,
        "feature_contract": contract.name,
        "raw_feature_width": len(contract.columns),
        "numeric_input_width": numeric_width,
        "categorical_encoding": "fixed_position_dna_one_hot",
        "output_width": 1,
        "adapted_unified_input": name in {"deepprime", "pridict2_74bp"},
    }
