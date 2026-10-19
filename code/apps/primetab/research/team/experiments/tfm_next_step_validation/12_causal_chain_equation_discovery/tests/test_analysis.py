from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd


EXPERIMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT))

from analysis import _positive_slope, select_mechanism_contrasts


def test_positive_slope_is_constrained() -> None:
    x = np.asarray([1.0, 2.0, 3.0])
    assert _positive_slope(x, -x) == 0.0
    assert np.isclose(_positive_slope(x, 2.0 * x), 2.0)


def test_linear_difference_equation_is_antisymmetric() -> None:
    coefficients = np.asarray([0.4, 0.2, 0.1, 0.3])
    values = np.asarray([1.2, -0.4, 0.8, 0.1])
    assert np.isclose(np.dot(coefficients, -values), -np.dot(coefficients, values))


def test_mechanism_selection_keeps_one_pair_per_unit() -> None:
    frame = pd.DataFrame(
        {
            "pair_id": ["a", "b"],
            "cell": ["A549", "A549"],
            "target_locus_id": ["locus", "locus"],
            "condition_id": ["condition", "condition"],
            "source_dataset_id": ["source", "source"],
            "edit_type": ["substitution", "substitution"],
            "split": ["discovery", "discovery"],
            "a": [0.1, 2.0],
            "b": [0.1, 0.1],
            "c": [0.1, 0.1],
            "d": [0.1, 0.1],
        }
    )
    config = {
        "analysis": {
            "discovery_split": "discovery",
            "unit_columns": [
                "cell",
                "target_locus_id",
                "condition_id",
                "source_dataset_id",
                "edit_type",
            ],
        },
        "raw_drivers": {
            "A": {"column": "a"},
            "B": {"column": "b"},
            "C": {"column": "c"},
            "D": {"column": "d"},
        },
    }
    selected = select_mechanism_contrasts(frame, config)
    assert selected.pair_id.tolist() == ["b"]

