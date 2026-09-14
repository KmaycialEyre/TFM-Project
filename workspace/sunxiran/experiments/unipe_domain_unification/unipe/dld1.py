from __future__ import annotations

from collections.abc import Iterable, Mapping

import pandas as pd

from .constants import SEALED_CANONICAL, SEALED_CELL_LINES


class SealedDomainError(RuntimeError):
    """Raised when a sealed evaluation domain would be read or used for selection."""


def normalize_cell_name(value: object) -> str:
    text = str(value).strip()
    if text.upper() == SEALED_CANONICAL:
        return SEALED_CANONICAL
    return text


def is_sealed_cell(value: object) -> bool:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return False
    text = str(value).strip()
    return text in SEALED_CELL_LINES or text.upper() == SEALED_CANONICAL


def sealed_values(values: Iterable[object]) -> list[str]:
    found: list[str] = []
    for value in values:
        if is_sealed_cell(value):
            found.append(SEALED_CANONICAL)
    return sorted(set(found))


def assert_no_sealed_cells(
    frame: pd.DataFrame,
    *,
    columns: Iterable[str] = ("cell_line", "cell", "expensive_cell_type", "cheap_cell_type"),
    context: str = "dataset",
) -> None:
    hits: list[str] = []
    for column in columns:
        if column in frame.columns:
            hits.extend(sealed_values(frame[column].tolist()))
    if hits:
        raise SealedDomainError(
            f"{context} contains sealed cell line(s) {sorted(set(hits))}; "
            "DLD1 remains sealed and fail-closed."
        )


def exclude_sealed_cells(
    frame: pd.DataFrame,
    *,
    column: str = "cell_line",
    context: str = "dataset",
) -> pd.DataFrame:
    if column not in frame.columns:
        return frame
    sealed = frame[column].map(is_sealed_cell)
    if bool(sealed.any()):
        # Exclusion is allowed for inventory construction, but labels of sealed
        # rows must not be used. Drop the rows before any model path.
        frame = frame.loc[~sealed].copy()
    assert_no_sealed_cells(frame, columns=(column,), context=context)
    return frame


def reject_sealed_domain_spec(spec: Mapping[str, object], *, context: str = "domain spec") -> None:
    for key in ("cell", "cell_line", "name"):
        if key in spec and is_sealed_cell(spec[key]):
            raise SealedDomainError(f"{context} requests sealed cell {SEALED_CANONICAL}.")
