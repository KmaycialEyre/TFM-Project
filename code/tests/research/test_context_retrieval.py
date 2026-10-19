from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import json
from pathlib import Path

import numpy as np
from tfm_pe.experiments.cross_cell_context.data import BASE_SHEETS, CANDIDATE_SOURCE_SHEETS
from tfm_pe.experiments.cross_cell_context.run import _validation_selection_key
from tfm_pe.modules.context_retrieval import (
    BalancedFloorQueryCoverConfig,
    farthest_first_indices,
    select_balanced_floor_query_cover,
)


def test_farthest_first_is_deterministic_and_unique():
    X = np.asarray([[0.0], [1.0], [10.0], [11.0]])
    first = farthest_first_indices(X, 3)
    second = farthest_first_indices(X, 3)
    assert np.array_equal(first, second)
    assert len(np.unique(first)) == 3


def test_balanced_floor_query_cover_returns_exact_unique_budget():
    rng = np.random.default_rng(4)
    X_train = rng.normal(size=(80, 3))
    y_train = np.linspace(0.0, 10.0, 80)
    X_query = rng.normal(size=(20, 3))
    config = BalancedFloorQueryCoverConfig(
        budget=24,
        floor_fraction=0.5,
        representative_ratio=0.5,
        label_bins=4,
        neighbor_depth=40,
        random_state=7,
    )
    result = select_balanced_floor_query_cover(X_train, y_train, X_query, config)
    assert len(result.indices) == 24
    assert len(np.unique(result.indices)) == 24
    assert len(result.floor_indices) == 12
    assert len(result.query_indices) == 12


def test_pure_floor_does_not_depend_on_query_features():
    rng = np.random.default_rng(2)
    X_train = rng.normal(size=(40, 2))
    y_train = np.arange(40, dtype=float)
    config = BalancedFloorQueryCoverConfig(
        budget=16,
        floor_fraction=1.0,
        representative_ratio=1.0,
        label_bins=4,
        random_state=9,
    )
    first = select_balanced_floor_query_cover(X_train, y_train, np.zeros((4, 2)), config)
    second = select_balanced_floor_query_cover(X_train, y_train, np.ones((7, 2)), config)
    assert np.array_equal(first.indices, second.indices)


def test_cross_cell_experiment_freezes_budget_pool_and_allowed_gpus():
    config_path = (
        REPOSITORY_ROOT / '干实验/域适配与迁移/cross_cell_context/config.json'
    )
    config = json.loads(config_path.read_text(encoding="utf-8"))
    assert config["context_budget"] == 8_023
    assert config["candidate_source_cap"] > config["context_budget"]
    assert 0.0 < config["hela_calibration_fraction"] < 1.0
    assert config["calibration_validation_fraction"] == 0.5
    assert config["tl_andi"]["query_representatives"] is None
    assert config["tl_andi"]["selection_metric"] == "mse"
    assert set(config["devices"].values()) == {"cuda:4", "cuda:5"}


def test_spearman_variant_changes_only_the_tuning_objective():
    experiment_dir = REPOSITORY_ROOT / '干实验/域适配与迁移/cross_cell_context'
    mse_config = json.loads((experiment_dir / "config.json").read_text(encoding="utf-8"))
    spearman_config = json.loads(
        (experiment_dir / "config_spearman.json").read_text(encoding="utf-8")
    )
    assert spearman_config["tl_andi"]["selection_metric"] == "spearman"
    ignored = {"artifact_dir", "report_dir", "tl_andi"}
    assert {key: value for key, value in mse_config.items() if key not in ignored} == {
        key: value for key, value in spearman_config.items() if key not in ignored
    }
    mse_tl = {**mse_config["tl_andi"]}
    spearman_tl = {**spearman_config["tl_andi"]}
    mse_tl.pop("selection_metric")
    spearman_tl.pop("selection_metric")
    assert mse_tl == spearman_tl


def test_validation_selection_key_uses_requested_primary_metric():
    lower_mse = {"method": "a", "mse": 1.0, "spearman": 0.2}
    higher_spearman = {"method": "b", "mse": 2.0, "spearman": 0.8}
    rows = [lower_mse, higher_spearman]
    assert min(rows, key=lambda row: _validation_selection_key(row, "mse")) is lower_mse
    assert (
        min(rows, key=lambda row: _validation_selection_key(row, "spearman"))
        is higher_spearman
    )


def test_unified_candidate_pool_contains_original_source_sheets():
    assert set(BASE_SHEETS).issubset(CANDIDATE_SOURCE_SHEETS)
    assert len(CANDIDATE_SOURCE_SHEETS) == 13
