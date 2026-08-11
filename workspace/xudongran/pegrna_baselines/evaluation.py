"""Fair cross-cell tables for retraining published pegRNA model families."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

from .schema import (
    LABEL_COLUMN,
    add_extension_sequence_columns,
    load_deepprime_sheet,
    load_deepprime_sheets,
    read_table,
    write_table,
)

QUERY_SHEET = 18
SOURCE_SHEETS = (3, 4, 5, 6, 7, 8, 9, 13, 14, 15, 16, 17, 19)


@dataclass(frozen=True)
class RetrainingTables:
    tuning_train: pd.DataFrame
    tuning_validation: pd.DataFrame
    final_train: pd.DataFrame
    query: pd.DataFrame
    candidate_source: pd.DataFrame
    calibration: pd.DataFrame


def prepare_cross_cell_retraining_tables(
    workbook: str | Path,
    output_dir: str | Path,
    *,
    context_budget: int = 8023,
    candidate_source_cap: int = 20_000,
    hela_calibration_fraction: float = 0.2,
    calibration_validation_fraction: float = 0.5,
    random_state: int = 42,
) -> RetrainingTables:
    """Create train/validation/query tables without using query labels for selection."""

    source_all = load_deepprime_sheets(workbook, SOURCE_SHEETS)
    hela = load_deepprime_sheet(workbook, QUERY_SHEET)
    source_all = add_extension_sequence_columns(source_all)
    hela = add_extension_sequence_columns(hela)
    if "DLD1" in set(pd.concat([source_all, hela])["cell_line"]):
        raise RuntimeError("sealed DLD1 data entered the retraining tables")
    candidate = _stratified_source_cap(
        source_all,
        cap=int(candidate_source_cap),
        random_state=int(random_state),
    )
    calibration, query = _group_split(
        hela,
        train_fraction=float(hela_calibration_fraction),
        random_state=int(random_state),
    )
    calibration_train, calibration_validation = _group_split(
        calibration,
        train_fraction=1.0 - float(calibration_validation_fraction),
        random_state=int(random_state) + 1,
    )
    if set(calibration["target_locus_id"]) & set(query["target_locus_id"]):
        raise RuntimeError("HeLa calibration and query target loci overlap")

    tuning_source_budget = int(context_budget) - len(calibration_train)
    final_source_budget = int(context_budget) - len(calibration)
    if min(tuning_source_budget, final_source_budget) < 1:
        raise ValueError("HeLa calibration rows exhaust the context budget")
    tuning_source = candidate.iloc[
        _stratified_context_indices(
            candidate,
            tuning_source_budget,
            random_state=int(random_state),
        )
    ]
    final_source = candidate.iloc[
        _stratified_context_indices(
            candidate,
            final_source_budget,
            random_state=int(random_state),
        )
    ]
    tuning_train = pd.concat([calibration_train, tuning_source], ignore_index=True)
    final_train = pd.concat([calibration, final_source], ignore_index=True)
    if len(tuning_train) != context_budget or len(final_train) != context_budget:
        raise RuntimeError("retraining tables do not match the fixed context budget")

    tables = RetrainingTables(
        tuning_train=tuning_train,
        tuning_validation=calibration_validation,
        final_train=final_train,
        query=query,
        candidate_source=candidate,
        calibration=calibration,
    )
    output = Path(output_dir)
    output.mkdir(parents=True, exist_ok=True)
    for name in tables.__dataclass_fields__:
        write_table(getattr(tables, name), output / f"{name}.parquet")
    audit = {
        "format": "xudongran.pegrna_retraining_tables.v1",
        "uses_published_weights": False,
        "sealed_test_opened": False,
        "query_labels_used_for_selection": False,
        "context_budget": int(context_budget),
        "candidate_source_cap": int(candidate_source_cap),
        "source_sheets": list(SOURCE_SHEETS),
        "query_sheet": QUERY_SHEET,
        "random_state": int(random_state),
        "rows": {name: len(getattr(tables, name)) for name in tables.__dataclass_fields__},
        "group_overlap": {
            "calibration_query": len(
                set(calibration["target_locus_id"]) & set(query["target_locus_id"])
            )
        },
    }
    (output / "audit.json").write_text(
        json.dumps(audit, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return tables


def load_retraining_tables(output_dir: str | Path) -> RetrainingTables:
    output = Path(output_dir)
    return RetrainingTables(
        **{
            name: read_table(output / f"{name}.parquet")
            for name in RetrainingTables.__dataclass_fields__
        }
    )


def regression_metrics(labels: np.ndarray, predictions: np.ndarray) -> dict[str, float]:
    from scipy.stats import pearsonr, spearmanr

    labels = np.asarray(labels, dtype=np.float64)
    predictions = np.asarray(predictions, dtype=np.float64)
    return {
        "spearman": float(spearmanr(labels, predictions).statistic),
        "pearson": float(pearsonr(labels, predictions).statistic),
        "mae": float(np.mean(np.abs(labels - predictions))),
        "mse": float(np.mean(np.square(labels - predictions))),
    }


def _group_split(
    frame: pd.DataFrame,
    *,
    train_fraction: float,
    random_state: int,
) -> tuple[pd.DataFrame, pd.DataFrame]:
    splitter = GroupShuffleSplit(
        n_splits=1,
        train_size=train_fraction,
        random_state=random_state,
    )
    train, held_out = next(
        splitter.split(frame, groups=frame["target_locus_id"].to_numpy())
    )
    return (
        frame.iloc[np.sort(train)].reset_index(drop=True),
        frame.iloc[np.sort(held_out)].reset_index(drop=True),
    )


def _stratified_source_cap(
    frame: pd.DataFrame,
    *,
    cap: int,
    random_state: int,
) -> pd.DataFrame:
    if cap < 1:
        raise ValueError("candidate source cap must be positive")
    if len(frame) <= cap:
        return frame.reset_index(drop=True)
    rng = np.random.default_rng(random_state)
    groups = {
        int(sheet): indices.to_numpy(dtype=np.int64)
        for sheet, indices in frame.groupby("source_sheet", sort=True).groups.items()
    }
    pools = {key: rng.permutation(value) for key, value in groups.items()}
    cursor = {key: 0 for key in pools}
    selected: list[int] = []
    while len(selected) < cap:
        progressed = False
        for key in sorted(pools):
            if cursor[key] >= len(pools[key]):
                continue
            selected.append(int(pools[key][cursor[key]]))
            cursor[key] += 1
            progressed = True
            if len(selected) == cap:
                break
        if not progressed:
            raise RuntimeError("source pools exhausted before reaching cap")
    return frame.iloc[np.sort(np.asarray(selected, dtype=np.int64))].reset_index(drop=True)


def _stratified_context_indices(
    frame: pd.DataFrame,
    budget: int,
    *,
    random_state: int,
) -> np.ndarray:
    if budget > len(frame):
        raise ValueError("context budget exceeds candidate source rows")
    labels = frame[LABEL_COLUMN].to_numpy(dtype=float)
    edges = np.unique(np.quantile(labels, np.linspace(0.0, 1.0, 9)))
    bins = np.digitize(labels, edges[1:-1], right=True)
    strata = np.asarray(
        [f"{cell}:{label_bin}" for cell, label_bin in zip(frame["cell_line"], bins)]
    )
    rng = np.random.default_rng(random_state)
    pools = [rng.permutation(np.flatnonzero(strata == key)) for key in np.unique(strata)]
    cursor = np.zeros(len(pools), dtype=np.int64)
    chosen: list[int] = []
    while len(chosen) < budget:
        progressed = False
        for position, pool in enumerate(pools):
            if cursor[position] >= len(pool):
                continue
            chosen.append(int(pool[cursor[position]]))
            cursor[position] += 1
            progressed = True
            if len(chosen) == budget:
                break
        if not progressed:
            raise RuntimeError("context strata exhausted before reaching budget")
    return np.sort(np.asarray(chosen, dtype=np.int64))
