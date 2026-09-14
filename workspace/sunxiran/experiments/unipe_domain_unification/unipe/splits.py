from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .dld1 import assert_no_sealed_cells


@dataclass(frozen=True)
class GroupSplit:
    """Locus/task grouped split. Test labels are not used to build the split."""

    protocol: str
    seed: int
    max_k: int
    train_groups: tuple[str, ...]
    calib_groups: tuple[str, ...]
    test_groups: tuple[str, ...]
    nested_k_groups: dict[int, tuple[str, ...]]

    def validate(self) -> None:
        calib = set(self.calib_groups)
        test = set(self.test_groups)
        if calib & test:
            raise ValueError("calibration and test groups overlap")
        previous: set[str] = set()
        for k in sorted(self.nested_k_groups):
            current = set(self.nested_k_groups[k])
            if not previous.issubset(current):
                raise ValueError(f"k={k} is not a nested prefix of smaller k")
            if not current.issubset(calib):
                raise ValueError("nested k groups escaped the calibration pool")
            previous = current


def grouped_nested_split(
    frame: pd.DataFrame,
    *,
    group_col: str,
    seed: int,
    calib_fraction: float = 0.2,
    max_k: int = 64,
    k_grid: tuple[int, ...] = (0, 4, 16, 32, 64),
    protocol: str = "Q_rank",
) -> GroupSplit:
    assert_no_sealed_cells(frame, context="split construction")
    if group_col not in frame.columns:
        raise KeyError(group_col)
    groups = np.array(sorted(frame[group_col].astype(str).unique()), dtype=object)
    rng = np.random.default_rng(int(seed))
    order = rng.permutation(len(groups))
    shuffled = groups[order]
    n_calib = max(1, int(round(float(calib_fraction) * len(shuffled))))
    n_calib = min(n_calib, max(1, len(shuffled) - 1))
    calib = tuple(str(x) for x in shuffled[:n_calib].tolist())
    test = tuple(str(x) for x in shuffled[n_calib:].tolist())
    usable_k = [k for k in k_grid if k <= min(int(max_k), len(calib))]
    nested: dict[int, tuple[str, ...]] = {0: tuple()}
    prefix = list(calib)
    for k in usable_k:
        nested[int(k)] = tuple(prefix[: int(k)])
    split = GroupSplit(
        protocol=protocol,
        seed=int(seed),
        max_k=int(max_k),
        train_groups=tuple(),
        calib_groups=calib,
        test_groups=test,
        nested_k_groups=nested,
    )
    split.validate()
    return split


def mask_groups(frame: pd.DataFrame, group_col: str, groups: tuple[str, ...]) -> pd.Series:
    return frame[group_col].astype(str).isin(set(groups))


def exclude_shared_groups(
    source: pd.DataFrame,
    target: pd.DataFrame,
    *,
    group_col: str,
    protocol: str,
) -> pd.DataFrame:
    """Q_rank excludes shared loci. Q_accel keeps same intended-edit rows."""

    if protocol == "Q_accel":
        return source
    shared = set(source[group_col].astype(str)) & set(target[group_col].astype(str))
    return source.loc[~source[group_col].astype(str).isin(shared)].copy()


def sample_source_pool(
    source: pd.DataFrame,
    n: int,
    *,
    seed: int,
    label_col: str | None = None,
    balanced: bool = False,
) -> pd.DataFrame:
    if n <= 0:
        return source.iloc[0:0].copy()
    if n >= len(source):
        return source.copy()
    rng = np.random.default_rng(int(seed))
    if balanced and label_col and label_col in source.columns:
        values = source[label_col].to_numpy(dtype=float)
        finite = np.isfinite(values)
        work = source.loc[finite].copy()
        if len(work) < n:
            work = source
        try:
            bins = pd.qcut(work[label_col], q=min(8, max(2, n)), duplicates="drop")
        except ValueError:
            index = rng.choice(len(source), size=n, replace=False)
            return source.iloc[np.sort(index)].copy()
        selected: list[int] = []
        groups = work.groupby(bins, observed=False)
        per = max(1, n // max(1, groups.ngroups))
        for _, part in groups:
            take = min(len(part), per)
            chosen = rng.choice(part.index.to_numpy(), size=take, replace=False)
            selected.extend(int(i) for i in chosen.tolist())
        leftover = [i for i in work.index.tolist() if i not in selected]
        if len(selected) < n and leftover:
            extra = rng.choice(leftover, size=min(n - len(selected), len(leftover)), replace=False)
            selected.extend(int(i) for i in np.asarray(extra).tolist())
        return source.loc[selected[:n]].copy()
    index = rng.choice(len(source), size=n, replace=False)
    return source.iloc[np.sort(index)].copy()
