from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analysis import _partial_rank_correlation, _slope
from inference import MechanismConfig, _module_indices, _variant_specs


def _config() -> MechanismConfig:
    return MechanismConfig.load(ROOT / "configs" / "experiment.yaml")


def test_variant_manifest_is_complete_and_ordered() -> None:
    specs = _variant_specs(_config())
    assert len(specs) == 34
    assert [spec["variant_position"] for spec in specs] == list(range(34))
    kinds = [spec["kind"] for spec in specs]
    assert kinds.count("baseline") == 1
    assert kinds.count("sham") == 1
    assert kinds.count("continuous_do") == 16
    assert kinds.count("module_donor") == 8
    assert kinds.count("real_same_locus_swap") == 8


def test_each_continuous_node_has_symmetric_doses() -> None:
    specs = _variant_specs(_config())
    continuous = [spec for spec in specs if spec["kind"] == "continuous_do"]
    nodes = _config().values["perturbation"]["nodes"]
    for node in nodes:
        doses = sorted(spec["dose"] for spec in continuous if spec["intervention"] == node)
        assert doses == [-1.0, -0.5, 0.5, 1.0]


def test_module_feature_mapping_requires_exact_names() -> None:
    names = ("x", "a", "b", "z")
    np.testing.assert_array_equal(_module_indices(names, ["a", "b"]), [1, 2])


def test_origin_constrained_slope() -> None:
    x = np.asarray([-1.0, -0.5, 0.5, 1.0])
    y = 0.25 * x
    assert np.isclose(_slope(x, y), 0.25)


def test_partial_rank_correlation_removes_shared_driver() -> None:
    import pandas as pd

    shared = np.repeat(np.arange(10, dtype=float), 2)
    within_group = np.tile([-0.25, 0.25], 10)
    frame = pd.DataFrame(
        {
            "left": shared + within_group,
            "right": shared - within_group,
            "shared": shared,
        }
    )
    assert _partial_rank_correlation(frame, "left", "right", ["shared"]) < 0
