from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

EXPERIMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT))

from pairing import _edit_type, _mark_selections


def test_edit_type_requires_exactly_one_active_column() -> None:
    frame = pd.DataFrame(
        {
            "edit_type_substitution": [1, 0, 0],
            "edit_type_insertion": [0, 1, 0],
            "edit_type_deletion": [0, 0, 1],
        }
    )
    assert _edit_type(frame).tolist() == ["substitution", "insertion", "deletion"]


def test_primary_selection_keeps_one_pair_per_experimental_unit() -> None:
    frame = pd.DataFrame(
        {
            "pair_id": ["a", "b", "c"],
            "cell": ["A549", "A549", "A549"],
            "target_locus_id": ["locus1", "locus1", "locus2"],
            "condition_id": ["condition1"] * 3,
            "source_dataset_id": ["dataset1"] * 3,
            "edit_type": ["substitution"] * 3,
            "tfm_delta": [0.1, -0.8, 0.2],
            "distance_design_geometry": [1.0, 2.0, 1.0],
            "specificity_design_geometry": [0.5, 0.7, 0.6],
            "selection_score_design_geometry": [0.5, 1.5, 0.8],
        }
    )
    result = _mark_selections(frame, ["design_geometry"]).set_index("pair_id")
    assert result.screening_selected.sum() == 2
    assert result.loc["b", "screening_selected"]
    assert result.loc["c", "screening_selected"]
    assert result.selected_design_geometry.sum() == 2
