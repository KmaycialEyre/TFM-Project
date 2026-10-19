from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.methods import predict_method
from unipe.methods_v2 import predict_method_v2
from unipe.synthetic import generate_mechanism_bundle


def _arrays(n_shot: int):
    bundle = generate_mechanism_bundle(mechanism="control", seed=9, n_source=90, n_target=70, n_groups=20)
    feats = list(bundle.feature_columns)
    return (
        bundle.source[feats].to_numpy(float),
        bundle.source["editing_efficiency_fraction"].to_numpy(float),
        bundle.target[feats].to_numpy(float)[:n_shot],
        bundle.target["editing_efficiency_fraction"].to_numpy(float)[:n_shot],
        bundle.target[feats].to_numpy(float)[n_shot : n_shot + 25],
    )


class MethodV2Tests(unittest.TestCase):
    def test_target_only_k1_is_na(self) -> None:
        sx, sy, shot_x, shot_y, qx = _arrays(1)
        pred = predict_method_v2(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="always_target",
            budget=16,
            seed=0,
        )
        self.assertFalse(pred.target_only_available)
        self.assertEqual(pred.audit["status"], "n_a")
        self.assertTrue(np.all(np.isnan(pred.y_hat)))

    def test_k1_weight_polarity_is_source_weight(self) -> None:
        sx, sy, shot_x, shot_y, qx = _arrays(1)
        pred = predict_method_v2(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="reliability_v2",
            budget=16,
            seed=1,
        )
        self.assertEqual(pred.audit["fallback"], "k1_source_weight")
        w = pred.reliability.weight
        source = predict_method_v2(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="always_source",
            budget=16,
            seed=1,
        )
        expected = w * source.y_hat + (1.0 - w) * float(shot_y[0])
        np.testing.assert_allclose(pred.y_hat, expected, rtol=1e-6, atol=1e-6)

    def test_blend_uncertainty_unavailable(self) -> None:
        sx, sy, shot_x, shot_y, qx = _arrays(6)
        pred = predict_method_v2(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="fixed_blend",
            budget=20,
            seed=2,
        )
        self.assertIsNone(pred.uncertainty)
        self.assertEqual(pred.audit["uncertainty_status"], "unavailable")

    def test_same_model_uncertainty_available(self) -> None:
        sx, sy, shot_x, shot_y, qx = _arrays(6)
        pred = predict_method_v2(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="always_source",
            budget=20,
            seed=3,
        )
        self.assertIsNotNone(pred.uncertainty)
        self.assertEqual(pred.audit["uncertainty_status"], "source_only")

    def test_empty_source_budget_falls_back_to_target(self) -> None:
        sx, sy, shot_x, shot_y, qx = _arrays(6)
        pred = predict_method_v2(
            source_x=sx[:0],
            source_y=sy[:0],
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="risk_compare",
            budget=6,
            seed=4,
        )
        self.assertEqual(pred.audit["fallback"], "no_source_budget_use_target")
        self.assertTrue(np.all(np.isfinite(pred.y_hat)))

    def test_v1_predict_method_unchanged_k0(self) -> None:
        sx, sy, _, _, qx = _arrays(4)
        pred = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=sx[:0],
            shot_y=sy[:0],
            query_x=qx,
            method="target_only",
            budget=8,
            seed=0,
        )
        self.assertEqual(pred.audit["status"], "n_a")


if __name__ == "__main__":
    unittest.main()
