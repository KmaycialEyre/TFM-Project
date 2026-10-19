from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pytest
from stages.run_tfm_per_query import _method_name, _nested_shots
from stages.run_tfm_shot_sweep import (
    _balanced_shot_assignments,
    _prediction_path,
    _shot_levels,
)


def _config() -> SimpleNamespace:
    return SimpleNamespace(
        run_root=Path("/tmp/formal_v1"),
        experiment={
            "data": {
                "default_shots": 64,
                "shots_by_cell": {"HepG2": 12},
            },
            "tfm": {
                "context_budget": 8023,
                "per_query": {
                    "context_budget": 1000,
                    "shot_sweep": {
                        "enabled": True,
                        "default_levels": [4, 8, 16, 32, 64],
                        "levels_by_cell": {"HepG2": [2, 4, 8, 12]},
                        "reuse_max_shot_predictions": True,
                    },
                },
            },
        },
    )


def test_nested_shots_are_prefixes_of_frozen_adaptation_order() -> None:
    adaptation = pd.DataFrame({"row": list(range(64))})

    selected = _nested_shots(adaptation, shot_count=16)

    assert selected["row"].tolist() == list(range(16))
    assert len(_nested_shots(adaptation, shot_count=None)) == 64
    with pytest.raises(ValueError):
        _nested_shots(adaptation, shot_count=0)
    with pytest.raises(ValueError):
        _nested_shots(adaptation, shot_count=65)


def test_cell_specific_levels_end_at_the_frozen_maximum() -> None:
    config = _config()

    assert _shot_levels(config, "A549") == [4, 8, 16, 32, 64]
    assert _shot_levels(config, "HepG2") == [2, 4, 8, 12]


def test_shot_method_paths_do_not_overwrite_reused_maximum() -> None:
    config = _config()

    lower = _prediction_path(
        config,
        cell="A549",
        seed=42,
        shot_count=32,
        reuse_maximum=True,
    )
    maximum = _prediction_path(
        config,
        cell="A549",
        seed=42,
        shot_count=64,
        reuse_maximum=True,
    )

    assert _method_name(1000, shot_count=32) in str(lower)
    assert _method_name(1000) in str(maximum)
    assert "shot64" not in str(maximum)
    assert lower != maximum


def test_balancing_starts_one_cell_curve_across_four_devices() -> None:
    tasks = [
        (cell, 42, shot)
        for cell in ("A549", "HCT116")
        for shot in (4, 8, 16, 32)
    ]
    query_rows = {("A549", 42): 3000, ("HCT116", 42): 3000}

    assignments = _balanced_shot_assignments(
        tasks,
        query_rows=query_rows,
        device_count=4,
    )

    assert [lane[0][0] for lane in assignments] == ["A549"] * 4
    assert [sum(query_rows[(cell, seed)] for cell, seed, _shot in lane) for lane in assignments] == [6000] * 4
