"""Pure helpers for auditing exact training-input overlap and paired comparisons."""

from __future__ import annotations

import ast
from collections.abc import Iterable

import numpy as np
import pandas as pd
from official_reference.common import LABEL, ROW_ID, OfficialReferenceConfig, load_test_manifest
from official_reference.deepprime import EDITED_COLUMN, FEATURE_COLUMNS, TARGET_COLUMN
from official_reference.oped import reverse_complement
from official_reference.saved_results import load_policy_predictions, paired_metrics

_HASH_KEYS = ("0123456789abcdef", "fedcba9876543210")


def _canonical_frame(
    frame: pd.DataFrame,
    *,
    text_columns: Iterable[str] = (),
    numeric_columns: Iterable[str] = (),
) -> pd.DataFrame:
    """Normalize cross-file dtypes before computing a two-part row digest."""

    result = frame.copy()
    for column in text_columns:
        result[column] = result[column].fillna("").astype(str).str.strip().str.upper()
    for column in numeric_columns:
        result[column] = pd.to_numeric(result[column], errors="raise").astype(np.float64)
    return result


def row_digest(frame: pd.DataFrame) -> pd.Series:
    """Return a stable 128-bit-equivalent digest for every canonicalized row."""

    if frame.empty:
        return pd.Series(index=frame.index, dtype="string")
    parts = [
        pd.util.hash_pandas_object(frame, index=False, hash_key=key, categorize=False)
        .map(lambda value: f"{int(value):016x}")
        .astype("string")
        for key in _HASH_KEYS
    ]
    return parts[0].str.cat(parts[1], sep="")


def deepprime_input_digest(frame: pd.DataFrame) -> pd.Series:
    """Digest the exact sequence and 24 numeric inputs consumed by DeepPrime."""

    columns = [TARGET_COLUMN, EDITED_COLUMN, *FEATURE_COLUMNS]
    canonical = _canonical_frame(
        frame.loc[:, columns],
        text_columns=(TARGET_COLUMN, EDITED_COLUMN),
        numeric_columns=FEATURE_COLUMNS,
    )
    return row_digest(canonical)


def deepprime_matched_clean_mask(raw: pd.DataFrame) -> pd.Series:
    """Keep author-held-out rows unless their exact input also occurs in training."""

    digest = deepprime_input_digest(raw)
    held_out = raw["Fold"].astype(str).eq("Test")
    training_digest = set(digest.loc[~held_out])
    return held_out & ~digest.isin(training_digest)


def pridict_design_digest(frame: pd.DataFrame) -> pd.Series:
    """Digest the pegRNA identity used to check Library-Diverse fold leakage."""

    canonical = _canonical_frame(
        frame.loc[:, ["spacer", "PBS", "RTT"]],
        text_columns=("spacer", "PBS", "RTT"),
    )
    return row_digest(canonical)


def _parse_span(value: object) -> tuple[int, int]:
    parsed = ast.literal_eval(str(value))
    if not isinstance(parsed, (list, tuple)) or len(parsed) != 2:
        raise ValueError(f"invalid sequence span: {value!r}")
    return int(parsed[0]), int(parsed[1])


def pridict_library1_design_digest(frame: pd.DataFrame) -> pd.Series:
    """Build comparable spacer/PBS/RTT identities from PRIDICT Library 1."""

    spacers = []
    for sequence, span in zip(
        frame["wide_initial_target"], frame["protospacerlocation_only_initial"]
    ):
        start, end = _parse_span(span)
        spacers.append(str(sequence)[start : end + 1])
    comparable = pd.DataFrame(
        {
            "spacer": spacers,
            "PBS": frame["PBS_seq"].to_numpy(),
            "RTT": frame["RT_seq"].to_numpy(),
        },
        index=frame.index,
    )
    return pridict_design_digest(comparable)


def pridict_clinvar_conservative_digest(frame: pd.DataFrame) -> pd.Series:
    """Conservative cross-format identity for the DeepPrime ClinVar pretraining library."""

    correction_type = (
        frame.loc[:, ["type_sub", "type_ins", "type_del"]]
        .apply(pd.to_numeric, errors="raise")
        .idxmax(axis=1)
        .map(
            {
                "type_sub": "Replacement",
                "type_ins": "Insertion",
                "type_del": "Deletion",
            }
        )
    )
    comparable = pd.DataFrame(
        {
            "spacer": frame[TARGET_COLUMN].astype(str).str[4:24],
            "PBS_length": frame["PBSlen"],
            "RTT_length": frame["RTlen"],
            "edit_length": frame["Edit_len"],
            "edit_type": correction_type,
        },
        index=frame.index,
    )
    canonical = _canonical_frame(
        comparable,
        text_columns=("spacer", "edit_type"),
        numeric_columns=("PBS_length", "RTT_length", "edit_length"),
    )
    return row_digest(canonical)


def pridict_diverse_conservative_digest(frame: pd.DataFrame) -> pd.Series:
    comparable = pd.DataFrame(
        {
            "spacer": frame["spacer"],
            "PBS_length": frame["PBSlength"],
            "RTT_length": frame["RTTlength"],
            "edit_length": frame["Correction_Length"],
            "edit_type": frame["Correction_Type"],
        },
        index=frame.index,
    )
    canonical = _canonical_frame(
        comparable,
        text_columns=("spacer", "edit_type"),
        numeric_columns=("PBS_length", "RTT_length", "edit_length"),
    )
    return row_digest(canonical)


def oped_training_input_digest(frame: pd.DataFrame) -> pd.Series:
    """Recreate the three OPED input sequences from the DeepPE author tables."""

    target_column = next(column for column in frame if column.startswith("Wide target sequence"))
    extension_column = "3' extension sequence of pegRNA"
    targets: list[str] = []
    pbs_values: list[str] = []
    rtt_values: list[str] = []
    for target, extension, pbs_length in zip(
        frame[target_column], frame[extension_column], frame["PBS length"]
    ):
        reverse_extension = reverse_complement(str(extension).upper())
        boundary = int(pbs_length)
        targets.append(str(target).upper())
        pbs_values.append(reverse_extension[:boundary])
        rtt_values.append(reverse_extension[boundary:])
    comparable = pd.DataFrame(
        {"target_47": targets, "pbs_model": pbs_values, "rtt_model": rtt_values},
        index=frame.index,
    )
    return row_digest(comparable)


def oped_observation_input_digest(frame: pd.DataFrame) -> pd.Series:
    """Build the same three OPED inputs from the canonical unified table."""

    comparable = pd.DataFrame(
        {
            "target_47": frame["oriented_74nt_window"].astype(str).str.upper().str[:47],
            "pbs_model": frame["pbs"].astype(str).str.upper().map(reverse_complement),
            "rtt_model": frame["rtt"].astype(str).str.upper().map(reverse_complement),
        },
        index=frame.index,
    )
    return row_digest(comparable)




