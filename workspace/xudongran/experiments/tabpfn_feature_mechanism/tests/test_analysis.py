from __future__ import annotations

import numpy as np
import pandas as pd
from analysis import (
    _design_edit_type_control,
    _design_pair_edit_type_control,
    _group_effects_by_repeat,
    _group_repeat_stability,
    _interaction_effects,
    bootstrap_mean_interval,
    regression_metrics,
)


def test_interaction_formula_recovers_known_non_additive_effect() -> None:
    rows = []
    truth = np.asarray([0.1, 0.2, 0.4, 0.8])
    for position, target in enumerate(truth):
        common = {
            "cell": "cell",
            "observation_id": f"q{position}",
            "target_locus_id": f"l{position}",
            "edit_type": "substitution",
            "truth": float(target),
        }
        rows.append(
            common
            | {
                "kind": "baseline",
                "repeat": -1,
                "group_a": "",
                "group_b": "",
                "prediction": float(target),
            }
        )
        for repeat in range(2):
            rows.append(
                common
                | {
                    "kind": "single",
                    "repeat": repeat,
                    "group_a": "a",
                    "group_b": "",
                    "prediction": float(target - 0.1),
                }
            )
            rows.append(
                common
                | {
                    "kind": "single",
                    "repeat": repeat,
                    "group_a": "b",
                    "group_b": "",
                    "prediction": float(target - 0.2),
                }
            )
            rows.append(
                common
                | {
                    "kind": "pair",
                    "repeat": repeat,
                    "group_a": "a",
                    "group_b": "b",
                    "prediction": float(target - 0.27),
                }
            )
    cell, query = _interaction_effects(pd.DataFrame(rows), bootstrap_repeats=50)
    assert len(cell) == 1
    np.testing.assert_allclose(cell.iloc[0]["mean_absolute_synergy"], 0.03)
    np.testing.assert_allclose(query["synergy"], 0.03)


def test_interaction_merge_supports_one_group_in_multiple_pairs() -> None:
    rows = []
    truth = np.asarray([0.1, 0.2, 0.4, 0.8])
    single_effects = {"a": 0.1, "b": 0.2, "c": 0.05}
    for position, target in enumerate(truth):
        common = {
            "cell": "cell",
            "observation_id": f"q{position}",
            "target_locus_id": f"l{position}",
            "edit_type": "substitution",
            "truth": float(target),
        }
        rows.append(
            common
            | {
                "kind": "baseline",
                "repeat": -1,
                "group_a": "",
                "group_b": "",
                "prediction": float(target),
            }
        )
        for group, effect in single_effects.items():
            rows.append(
                common
                | {
                    "kind": "single",
                    "repeat": 0,
                    "group_a": group,
                    "group_b": "",
                    "prediction": float(target - effect),
                }
            )
        for first, second in [("a", "b"), ("a", "c"), ("b", "c")]:
            additive = single_effects[first] + single_effects[second]
            rows.append(
                common
                | {
                    "kind": "pair",
                    "repeat": 0,
                    "group_a": first,
                    "group_b": second,
                    "prediction": float(target - additive + 0.01),
                }
            )

    cell, query = _interaction_effects(pd.DataFrame(rows), bootstrap_repeats=20)

    assert len(cell) == 3
    assert len(query) == 12
    np.testing.assert_allclose(cell["mean_absolute_synergy"], 0.01)


def test_metric_and_bootstrap_helpers() -> None:
    truth = np.asarray([0.0, 1.0, 2.0, 3.0])
    metrics = regression_metrics(truth, truth)
    assert metrics["spearman"] == 1.0
    assert metrics["mae"] == 0.0
    low, high = bootstrap_mean_interval(np.ones(10), repeats=20, seed=1)
    assert low == high == 1.0


def test_edit_type_and_repeat_controls_preserve_alignment() -> None:
    rows = []
    audit = []
    for position, target in enumerate([0.2, 0.7]):
        common = {
            "cell": "cell",
            "observation_id": f"q{position}",
            "target_locus_id": f"l{position}",
            "edit_type": "substitution",
            "truth": target,
        }
        rows.append(
            common
            | {
                "kind": "baseline",
                "repeat": -1,
                "group_a": "",
                "group_b": "",
                "prediction": target,
            }
        )
        for repeat, design_effect in [(0, 0.1), (1, 0.2)]:
            rows.append(
                common
                | {
                    "kind": "single",
                    "repeat": repeat,
                    "group_a": "design_geometry",
                    "group_b": "",
                    "prediction": target - design_effect,
                }
            )
            rows.append(
                common
                | {
                    "kind": "single",
                    "repeat": repeat,
                    "group_a": "spacer_and_local_sequence",
                    "group_b": "",
                    "prediction": target - 0.05,
                }
            )
            rows.append(
                common
                | {
                    "kind": "pair",
                    "repeat": repeat,
                    "group_a": "design_geometry",
                    "group_b": "spacer_and_local_sequence",
                    "prediction": target - design_effect - 0.05 + 0.01,
                }
            )
            audit.append(
                {
                    "cell": "cell",
                    "observation_id": f"q{position}",
                    "repeat": repeat,
                    "group": "design_geometry",
                    "same_edit_type": repeat == 0,
                    "query_edit_type": "substitution",
                    "donor_edit_type": "substitution" if repeat == 0 else "deletion",
                }
            )

    frame = pd.DataFrame(rows)
    donors = pd.DataFrame(audit)
    control = _design_edit_type_control(frame, donors)
    pair_control = _design_pair_edit_type_control(frame, donors)
    by_repeat = _group_effects_by_repeat(frame)
    stability = _group_repeat_stability(by_repeat)

    assert len(control) == 2
    np.testing.assert_allclose(
        control.sort_values("same_edit_type", ascending=False)["mean_absolute_effect"],
        [0.1, 0.2],
    )
    np.testing.assert_allclose(pair_control["mean_absolute_synergy"], 0.01)
    design = stability.loc[stability["group"].eq("design_geometry")].iloc[0]
    assert design["top_one_runs"] == 2
