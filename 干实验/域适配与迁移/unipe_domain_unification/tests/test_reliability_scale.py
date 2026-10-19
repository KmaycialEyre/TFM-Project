from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.reliability import (
    coverage_score,
    coverage_score_v2,
    reliability_from_shots,
    reliability_from_shots_v2,
)
from unipe.synthetic import generate_mechanism_bundle


def _shots(scale: float = 1.0, duplicate: bool = False):
    bundle = generate_mechanism_bundle(mechanism="control", seed=4, n_source=80, n_target=60, n_groups=20)
    feats = list(bundle.feature_columns)
    src_x = bundle.source[feats].to_numpy(float)
    shot_x = bundle.target[feats].to_numpy(float)[:8]
    shot_y = bundle.target["editing_efficiency_fraction"].to_numpy(float)[:8] * scale
    query_x = bundle.target[feats].to_numpy(float)[8:30]
    rng = np.random.default_rng(0)
    # Source predictions on the original latent scale, then *scale, plus error.
    shot_pred = shot_y / scale
    shot_pred = (0.7 * shot_pred + 0.3 * rng.normal(size=len(shot_pred))) * scale
    if duplicate:
        src_x = np.hstack([src_x, src_x])
        shot_x = np.hstack([shot_x, shot_x])
        query_x = np.hstack([query_x, query_x])
    return src_x, shot_x, shot_y, shot_pred, query_x


class ReliabilityScaleTests(unittest.TestCase):
    def test_v1_label_scale_changes_weight(self) -> None:
        a = reliability_from_shots(
            source_x=_shots(1.0)[0],
            shot_x=_shots(1.0)[1],
            shot_y=_shots(1.0)[2],
            shot_pred_source=_shots(1.0)[3],
            query_x=_shots(1.0)[4],
            n_source=40,
        )
        b = reliability_from_shots(
            source_x=_shots(100.0)[0],
            shot_x=_shots(100.0)[1],
            shot_y=_shots(100.0)[2],
            shot_pred_source=_shots(100.0)[3],
            query_x=_shots(100.0)[4],
            n_source=40,
        )
        self.assertEqual(a.version, "v1")
        self.assertGreater(abs(a.weight - b.weight), 1e-6)
        self.assertGreater(abs(a.residual_mae - b.residual_mae), 1.0)

    def test_v2_label_scale_stable(self) -> None:
        src_x, shot_x, shot_y, shot_pred, query_x = _shots(1.0)
        a = reliability_from_shots_v2(
            source_x=src_x,
            shot_x=shot_x,
            shot_y=shot_y,
            shot_pred_source=shot_pred,
            query_x=query_x,
            n_source=40,
        )
        src_x, shot_x, shot_y, shot_pred, query_x = _shots(100.0)
        b = reliability_from_shots_v2(
            source_x=src_x,
            shot_x=shot_x,
            shot_y=shot_y,
            shot_pred_source=shot_pred,
            query_x=query_x,
            n_source=40,
        )
        self.assertEqual(a.version, "v2")
        self.assertLess(abs(a.weight - b.weight), 1e-8)
        self.assertLess(abs(a.residual_normalized - b.residual_normalized), 1e-8)

    def test_v1_feature_duplication_changes_coverage(self) -> None:
        src, shot, y, pred, qry = _shots(1.0, duplicate=False)
        cov = coverage_score(qry, src)
        src_d, shot_d, _, _, qry_d = _shots(1.0, duplicate=True)
        cov_d = coverage_score(qry_d, src_d)
        self.assertGreater(abs(cov - cov_d), 1e-6)

    def test_v2_feature_duplication_stable_coverage(self) -> None:
        src, _, _, _, qry = _shots(1.0, duplicate=False)
        src_d, _, _, _, qry_d = _shots(1.0, duplicate=True)
        self.assertAlmostEqual(coverage_score_v2(qry, src), coverage_score_v2(qry_d, src_d), places=10)

    def test_v1_not_replaced(self) -> None:
        src, shot, y, pred, qry = _shots(1.0)
        a = reliability_from_shots(
            source_x=src, shot_x=shot, shot_y=y, shot_pred_source=pred, query_x=qry, n_source=10
        )
        b = reliability_from_shots_v2(
            source_x=src, shot_x=shot, shot_y=y, shot_pred_source=pred, query_x=qry, n_source=10
        )
        self.assertEqual(a.version, "v1")
        self.assertEqual(b.version, "v2")


if __name__ == "__main__":
    unittest.main()
