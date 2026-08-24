"""Pure helpers for auditing exact training-input overlap and paired comparisons."""

from __future__ import annotations

import ast
from collections.abc import Iterable

import numpy as np
import pandas as pd
from official_reference.common import LABEL, ROW_ID, OfficialReferenceConfig, load_test_manifest
from official_reference.deepprime import EDITED_COLUMN, FEATURE_COLUMNS, TARGET_COLUMN
from official_reference.oped import reverse_complement
from pipeline.metrics import regression_metrics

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


def load_policy_predictions(config: OfficialReferenceConfig) -> pd.DataFrame:
    """Load the completed seed-specific PolicyContext baseline with strict path checks."""

    root = config.path(config.data["policy_prediction_root"])
    frames: list[pd.DataFrame] = []
    for path in sorted(root.glob("*/seed_*/predictions.parquet")):
        cell = path.parent.parent.name
        seed = int(path.parent.name.removeprefix("seed_"))
        frame = pd.read_parquet(path, columns=[ROW_ID, "prediction"]).rename(
            columns={"prediction": "policy_prediction"}
        )
        frame["cell"] = cell
        frame["seed"] = seed
        frames.append(frame)
    result = pd.concat(frames, ignore_index=True)
    expected = len(config.data["target_cells"]) * len(config.data["split_seeds"])
    if len(frames) != expected:
        raise FileNotFoundError(f"expected {expected} PolicyContext files under {root}, found {len(frames)}")
    if result.duplicated(["cell", "seed", ROW_ID]).any():
        raise ValueError("PolicyContext predictions contain duplicate observation IDs")
    return result


def paired_metrics(
    config: OfficialReferenceConfig,
    predictions: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Compare every clean checkpoint with PolicyContext on identical rows."""

    required = {
        ROW_ID,
        "cell_line",
        "reference",
        "checkpoint_id",
        "prediction",
        "strictly_clean",
        "clean_reason",
    }
    missing = required.difference(predictions.columns)
    if missing:
        raise KeyError(f"comparison predictions are missing columns: {sorted(missing)}")
    clean = predictions.loc[predictions["strictly_clean"]].copy()
    if clean.duplicated(["checkpoint_id", ROW_ID]).any():
        raise ValueError("a checkpoint has duplicate clean predictions for one observation")

    manifest = load_test_manifest(config)
    policy = load_policy_predictions(config)
    joined = manifest.merge(
        clean,
        how="inner",
        left_on=[ROW_ID, "cell"],
        right_on=[ROW_ID, "cell_line"],
        validate="many_to_many",
    ).merge(policy, on=[ROW_ID, "cell", "seed"], how="left", validate="many_to_one")
    if joined["policy_prediction"].isna().any():
        raise ValueError("PolicyContext lacks predictions for clean paired rows")

    rows: list[dict[str, object]] = []
    grouping = ["reference", "checkpoint_id", "cell", "seed"]
    for keys, group in joined.groupby(grouping, sort=True):
        official = regression_metrics(
            group[LABEL].to_numpy(dtype=np.float64),
            group["prediction"].to_numpy(dtype=np.float64),
        )
        policy_metrics = regression_metrics(
            group[LABEL].to_numpy(dtype=np.float64),
            group["policy_prediction"].to_numpy(dtype=np.float64),
        )
        rows.append(
            {
                **dict(zip(grouping, keys)),
                "n": len(group),
                "clean_reason": "+".join(sorted(group["clean_reason"].unique())),
                "official_spearman": official["spearman"],
                "policy_spearman": policy_metrics["spearman"],
                "official_minus_policy": official["spearman"] - policy_metrics["spearman"],
                "official_pearson": official["pearson"],
                "policy_pearson": policy_metrics["pearson"],
                "official_mae": official["mae"],
                "policy_mae": policy_metrics["mae"],
            }
        )
    per_run = pd.DataFrame(rows).sort_values(grouping).reset_index(drop=True)
    per_cell = (
        per_run.groupby(["reference", "checkpoint_id", "cell"], as_index=False)
        .agg(
            seeds=("seed", "nunique"),
            n_mean=("n", "mean"),
            official_spearman=("official_spearman", "mean"),
            policy_spearman=("policy_spearman", "mean"),
            official_minus_policy=("official_minus_policy", "mean"),
            official_pearson=("official_pearson", "mean"),
            policy_pearson=("policy_pearson", "mean"),
            clean_reason=("clean_reason", "first"),
        )
        .sort_values(["reference", "checkpoint_id", "cell"])
        .reset_index(drop=True)
    )
    per_weight = (
        per_cell.groupby(["reference", "checkpoint_id"], as_index=False)
        .agg(
            cells=("cell", "nunique"),
            seeds=("seeds", "min"),
            n_per_run_mean=("n_mean", "mean"),
            official_spearman_macro=("official_spearman", "mean"),
            policy_spearman_macro=("policy_spearman", "mean"),
            official_minus_policy=("official_minus_policy", "mean"),
            official_pearson_macro=("official_pearson", "mean"),
            policy_pearson_macro=("policy_pearson", "mean"),
            clean_reason=("clean_reason", "first"),
        )
        .sort_values(["reference", "checkpoint_id"])
        .reset_index(drop=True)
    )
    return per_run, per_cell, per_weight
