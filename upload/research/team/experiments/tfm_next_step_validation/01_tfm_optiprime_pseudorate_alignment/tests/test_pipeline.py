from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

EXPERIMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT))

from common import REPO_ROOT, load_config
from numerics import stabilize_probabilities
from optiprime_inputs import infer_edit_types
from pairing import select_pairs
from rate_layout import RateLocation, extract_named_rates
from run import resolve_gpus


def test_repo_root_points_to_checkout() -> None:
    assert (REPO_ROOT / "pyproject.toml").is_file()


def test_gpu_allowlist_rejects_other_cards() -> None:
    config = load_config()
    assert resolve_gpus(config, "4,5", 2) == [4, 5]
    with pytest.raises(ValueError, match="allowed_gpus"):
        resolve_gpus(config, "0", 1)


def test_probability_boundary_stabilization_preserves_raw_scale() -> None:
    raw = np.array([-2.0e-7, 0.25, 1.0 + 3.0e-7], dtype=np.float32)
    stable, report = stabilize_probabilities(raw, tolerance=1.0e-5)
    np.testing.assert_allclose(stable, [0.0, 0.25, 1.0])
    assert report["below_zero_count"] == 1
    assert report["above_one_count"] == 1
    assert report["clipped_count"] == 2

    with pytest.raises(ValueError, match="exceeds tolerance"):
        stabilize_probabilities(np.array([-1.0e-3]), tolerance=1.0e-5)


def test_infer_edit_type_from_unified_one_hot() -> None:
    frame = pd.DataFrame(
        {
            "observation_id": ["a", "b", "c"],
            "edit_type_substitution": [1, 0, 0],
            "edit_type_insertion": [0, 1, 0],
            "edit_type_deletion": [0, 0, 1],
        }
    )
    assert infer_edit_types(frame).tolist() == ["substitution", "insertion", "deletion"]


def test_select_pairs_uses_matching_repeat_for_tfm_prediction() -> None:
    matched = pd.DataFrame(
        {
            "cell": ["A549", "A549", "A549"],
            "group": ["design_geometry"] * 3,
            "observation_id": ["query"] * 3,
            "donor_observation_id": ["far", "best", "wrong_type"],
            "repeat": [0, 1, 2],
            "neighbor_rank": [1, 2, 3],
            "complement_distance": [2.0, 1.0, 0.5],
            "group_distance": [4.0, 3.0, 5.0],
            "same_locus": [False, False, False],
            "used_test_labels": [False, False, False],
            "query_edit_type": ["substitution"] * 3,
            "donor_edit_type": ["substitution", "substitution", "deletion"],
            "same_edit_type": [True, True, False],
        }
    )
    predictions = pd.DataFrame(
        {
            "observation_id": ["query"] * 4,
            "kind": ["baseline", "single", "single", "single"],
            "group_a": ["", "design_geometry", "design_geometry", "design_geometry"],
            "repeat": [-1, 0, 1, 2],
            "prediction": [0.8, 0.7, 0.4, 0.1],
        }
    )
    result = select_pairs(
        matched,
        predictions,
        ["design_geometry"],
        require_same_edit_type=True,
        minimum_group_distance=0,
    )
    assert len(result) == 1
    assert result.loc[0, "donor_observation_id"] == "best"
    assert result.loc[0, "repeat"] == 1
    assert np.isclose(result.loc[0, "tfm_delta_original_minus_swapped"], 0.4)


def test_extract_repeated_and_direct_generator_edges() -> None:
    matrices = np.zeros((2, 5, 5), dtype=float)
    matrices[:, 0, 1] = [2.0, 3.0]
    matrices[0, 1, 2] = 5.0
    matrices[1, 1, 3] = 7.0
    layout = [
        RateLocation("direct", 0, 1),
        RateLocation("syn", 1, 2, repeats=4, repeat_offset_index=3),
    ]
    result = extract_named_rates(matrices, {"syn": np.array([1, 3])}, layout)
    np.testing.assert_allclose(result["direct"], [2.0, 3.0])
    np.testing.assert_allclose(result["syn"], [5.0, 7.0])
