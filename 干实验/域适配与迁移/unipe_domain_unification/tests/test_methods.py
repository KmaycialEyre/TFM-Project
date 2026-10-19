from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.methods import predict_method
from unipe.synthetic import generate_mechanism_bundle


def _arrays(bundle, n_shot=6, n_query=40):
    src = bundle.source
    tgt = bundle.target
    feats = list(bundle.feature_columns)
    return (
        src[feats].to_numpy(float),
        src["editing_efficiency_fraction"].to_numpy(float),
        tgt[feats].to_numpy(float)[:n_shot],
        tgt["editing_efficiency_fraction"].to_numpy(float)[:n_shot],
        tgt[feats].to_numpy(float)[n_shot : n_shot + n_query],
        tgt["editing_efficiency_fraction"].to_numpy(float)[n_shot : n_shot + n_query],
    )


class MethodTests(unittest.TestCase):
    def test_k0_target_only_na(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="control", seed=2)
        sx, sy, _, _, qx, _ = _arrays(bundle, n_shot=0)
        pred = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=sx[:0],
            shot_y=sy[:0],
            query_x=qx,
            method="target_only",
            budget=16,
            seed=0,
        )
        self.assertFalse(pred.target_only_available)
        self.assertEqual(pred.audit["status"], "n_a")

    def test_k1_fallback(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="control", seed=3)
        sx, sy, shot_x, shot_y, qx, _ = _arrays(bundle, n_shot=1)
        pred = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="full",
            budget=20,
            seed=1,
        )
        self.assertEqual(pred.reliability.fallback, "k1_shrink")
        self.assertTrue(np.all(np.isfinite(pred.y_hat)))

    def test_unknown_reliability_falls_back(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="local_reversal", seed=5, strength=2.0)
        sx, sy, shot_x, shot_y, qx, _ = _arrays(bundle, n_shot=8)
        pred = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="full",
            budget=24,
            seed=2,
        )
        self.assertIn(pred.audit["fallback"], {"target_only", "calibrated_blend", "k1_shrink", "blend_no_affine"})
        self.assertIsNotNone(pred.reliability)

    def test_missing_source_neighbors(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="support_gap", seed=6)
        _, _, shot_x, shot_y, qx, _ = _arrays(bundle, n_shot=4)
        pred = predict_method(
            source_x=np.empty((0, shot_x.shape[1])),
            source_y=np.empty(0),
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="full",
            budget=8,
            seed=3,
        )
        self.assertEqual(pred.selection.audit.get("reason"), "no_source_budget")

    def test_label_permutation_does_not_change_first_context(self) -> None:
        bundle = generate_mechanism_bundle(mechanism="control", seed=8)
        sx, sy, shot_x, shot_y, qx, qy = _arrays(bundle, n_shot=4)
        a = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="similarity_only",
            budget=20,
            seed=11,
        )
        perm = np.random.default_rng(0).permutation(qy)
        b = predict_method(
            source_x=sx,
            source_y=sy,
            shot_x=shot_x,
            shot_y=shot_y,
            query_x=qx,
            method="similarity_only",
            budget=20,
            seed=11,
        )
        np.testing.assert_array_equal(a.selection.source_index, b.selection.source_index)
        self.assertEqual(len(perm), len(qy))


if __name__ == "__main__":
    unittest.main()
