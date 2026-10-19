from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd


EXPERIMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT))

from analysis import _cluster_interval, _spearman, crossfit_residuals, select_maximum_contrast


def test_select_maximum_contrast_keeps_one_pair_per_unit() -> None:
    frame = pd.DataFrame(
        {
            "pair_id": ["a", "b", "c"],
            "cell": ["A549"] * 3,
            "target_locus_id": ["locus"] * 3,
            "condition_id": ["condition"] * 3,
            "source_dataset_id": ["source"] * 3,
            "edit_type": ["substitution"] * 3,
            "delta__x": [1.0, -3.0, 2.0],
        }
    )
    unit = ["cell", "target_locus_id", "condition_id", "source_dataset_id", "edit_type"]
    selected = select_maximum_contrast(frame, "delta__x", unit)
    assert selected.pair_id.tolist() == ["b"]


def test_cluster_interval_is_deterministic() -> None:
    frame = pd.DataFrame(
        {
            "target_locus_id": np.repeat(["a", "b", "c", "d"], 3),
            "x": np.arange(12, dtype=float),
            "y": np.arange(12, dtype=float) + np.tile([0.0, 0.2, -0.1], 4),
        }
    )
    statistic = lambda sample: _spearman(sample.x, sample.y)[0]
    first = _cluster_interval(frame, statistic, 100, 7, 0.95)
    second = _cluster_interval(frame, statistic, 100, 7, 0.95)
    assert first == second


def test_crossfit_residuals_remove_linear_nuisance() -> None:
    rng = np.random.default_rng(3)
    n = 120
    nuisance = rng.normal(size=n)
    feature = 2.0 * nuisance + rng.normal(scale=0.1, size=n)
    process = 3.0 * nuisance + rng.normal(scale=0.1, size=n)
    frame = pd.DataFrame(
        {
            "cell": np.where(np.arange(n) % 2, "A549", "HeLa"),
            "target_locus_id": [f"locus_{i // 3}" for i in range(n)],
            "feature": feature,
            "process": process,
            "nuisance": nuisance,
        }
    )
    discovery = frame.iloc[:90].reset_index(drop=True)
    validation = frame.iloc[90:].reset_index(drop=True)
    x_d, x_v, _ = crossfit_residuals(
        discovery, validation, "feature", ["nuisance"], [0.001, 0.1, 1.0], 5
    )
    y_d, y_v, _ = crossfit_residuals(
        discovery, validation, "process", ["nuisance"], [0.001, 0.1, 1.0], 5
    )
    assert abs(_spearman(x_d, y_d)[0]) < 0.3
    assert abs(_spearman(x_v, y_v)[0]) < 0.3

