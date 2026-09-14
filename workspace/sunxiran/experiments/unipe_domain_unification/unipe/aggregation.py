from __future__ import annotations

from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd


def read_result_table(path: str | Path) -> pd.DataFrame:
    frame = pd.read_csv(path)
    for column in ("spearman", "mae", "V_mae", "V_neg_spearman", "first_hit"):
        if column in frame.columns:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
    return frame


def summarize_results(frame: pd.DataFrame, group_cols: list[str]) -> pd.DataFrame:
    rows = []
    for keys, part in frame.groupby(group_cols, dropna=False):
        if not isinstance(keys, tuple):
            keys = (keys,)
        record = {col: value for col, value in zip(group_cols, keys)}
        record["n_runs"] = int(len(part))
        record["n_failed"] = int(part["spearman"].isna().sum()) if "spearman" in part else 0
        record["n_constant"] = int(part.get("n_constant_groups", pd.Series(dtype=int)).sum()) if "n_constant_groups" in part else 0
        if "spearman" in part:
            values = part["spearman"].to_numpy(dtype=float)
            record["spearman_mean"] = float(np.nanmean(values)) if np.isfinite(values).any() else np.nan
            record["spearman_std"] = float(np.nanstd(values, ddof=1)) if np.isfinite(values).sum() > 1 else np.nan
            record["spearman_nan_kept"] = int(np.isnan(values).sum())
        if "mae" in part:
            record["mae_mean"] = float(np.nanmean(part["mae"].to_numpy(dtype=float)))
        if "censored" in part:
            record["censor_rate"] = float(part["censored"].mean())
        rows.append(record)
    return pd.DataFrame(rows)


def recompute_mean_std(values: list[float]) -> dict[str, Any]:
    array = np.asarray(values, dtype=float)
    return {
        "n": int(np.isfinite(array).sum()),
        "mean": float(np.nanmean(array)) if np.isfinite(array).any() else float("nan"),
        "std": float(np.nanstd(array, ddof=1)) if np.isfinite(array).sum() > 1 else float("nan"),
        "values": [None if not np.isfinite(v) else float(v) for v in array.tolist()],
    }
