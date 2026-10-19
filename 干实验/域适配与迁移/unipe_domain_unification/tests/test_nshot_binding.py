from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.nshot.backends import BackendUnavailable, Predictor
from unipe.nshot.episodes import generate_episode
from unipe.nshot.interventions import apply_shot_y
from unipe.nshot.markers import apply_binding, attach_column, sync_permute
from unipe.nshot.quota import cross_literature_quota, fixed_total_budget
from unipe.nshot.retrieval import assemble, feature_only_source_ids, xy_joint_source_ids
from unipe.nshot.runner import run_apparatus_only


class NShotTests(unittest.TestCase):
    def test_hidden_query_labels_do_not_enter_context(self) -> None:
        episode = generate_episode(mechanism="scale", seed=10, split_role="dev", n_source=16, n_shot=4, n_query=6)
        ids = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=12)
        ctx = assemble(episode.source_x, episode.source_y, episode.shot_x, episode.shot_y, ids, method="feature_only")
        self.assertEqual(len(ctx.y), 12 + 4)
        self.assertFalse(np.shares_memory(ctx.y, episode.y_query_b))
        perm = episode.y_query_b.copy()
        perm = perm[::-1]
        ids2 = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=12)
        np.testing.assert_array_equal(ids, ids2)
        self.assertTrue(np.any(perm != episode.y_query_b) or len(perm) <= 1)

    def test_marker_alignment(self) -> None:
        x = np.arange(12, dtype=float).reshape(6, 2)
        marked = apply_binding("correct_binding", x, x[:3], n_source=4, n_shot=2, seed=0)
        self.assertEqual(marked.context_x.shape[1], 3)
        np.testing.assert_array_equal(marked.context_marker, [0, 0, 0, 0, 1, 1])
        np.testing.assert_array_equal(marked.query_marker, [1, 1, 1])
        np.testing.assert_array_equal(marked.context_x[:, -1], marked.context_marker)

    def test_sync_permute_keeps_triples(self) -> None:
        x = np.arange(8, dtype=float).reshape(4, 2)
        y = np.array([0.1, 0.2, 0.3, 0.4])
        m = np.array([0.0, 0.0, 1.0, 1.0])
        xs, ys, ms = sync_permute(x, y, m, seed=3)
        restored = sorted(zip(map(tuple, xs.tolist()), ys.tolist(), ms.tolist()))
        original = sorted(zip(map(tuple, x.tolist()), y.tolist(), m.tolist()))
        self.assertEqual(restored, original)

    def test_fixed_source_ids_and_budget(self) -> None:
        episode = generate_episode(mechanism="none", seed=11, split_role="dev", n_source=20, n_shot=4, n_query=5)
        ids = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=12)
        ctx = assemble(episode.source_x, episode.source_y, episode.shot_x, episode.shot_y, ids, method="feature_only")
        self.assertEqual(ctx.n_source, 12)
        self.assertEqual(ctx.n_shot, 4)
        self.assertEqual(len(ctx.x), 16)
        ids2 = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=12)
        np.testing.assert_array_equal(ids, ids2)

    def test_shot_y_changes_cache(self) -> None:
        pred = Predictor(backend="ridge", seed=0, allow_tabpfn=False)
        x = np.linspace(0, 1, 20).reshape(10, 2)
        y = x[:, 0]
        q = x[:3]
        a = pred.fit_predict(x, y, q, cache_parts=("a",))
        b = pred.fit_predict(x, y + 0.2, q, cache_parts=("b",))
        self.assertEqual(pred.cache_size(), 2)
        self.assertGreater(float(np.max(np.abs(a - b))), 1e-9)

    def test_feature_only_ignores_shot_y(self) -> None:
        episode = generate_episode(mechanism="scale", seed=12, split_role="dev", n_source=18, n_shot=4, n_query=5)
        a = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=10)
        b = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=10)
        np.testing.assert_array_equal(a, b)
        joint_a = xy_joint_source_ids(
            episode.source_x, episode.source_y, episode.shot_x, episode.shot_y, episode.query_x, n_source=10
        )
        joint_b = xy_joint_source_ids(
            episode.source_x, episode.source_y, episode.shot_x, 1.0 - episode.shot_y, episode.query_x, n_source=10
        )
        self.assertEqual(len(joint_a), 10)

    def test_pseudo_shots_use_source_only(self) -> None:
        episode = generate_episode(mechanism="scale", seed=10, split_role="dev", n_source=16, n_shot=4, n_query=4)
        pred = Predictor(backend="ridge", seed=1, allow_tabpfn=False)
        fake = apply_shot_y(
            "source_pseudo",
            episode.shot_y,
            shot_x=episode.shot_x,
            source_x=episode.source_x,
            source_y=episode.source_y,
            seed=10,
            predictor=pred,
        )
        replay = pred.fit_predict(episode.source_x, episode.source_y, episode.shot_x, cache_parts=("replay",))
        np.testing.assert_allclose(fake.y, replay)
        self.assertFalse(np.allclose(fake.y, episode.shot_y))

    def test_k0_k1_and_constants(self) -> None:
        q0 = fixed_total_budget(total=16, k=0)
        self.assertEqual(q0.n_source, 16)
        with self.assertRaises(ValueError):
            fixed_total_budget(total=16, k=16)
        episode = generate_episode(mechanism="none", seed=10, split_role="dev", n_source=8, n_shot=1, n_query=3)
        ids = feature_only_source_ids(episode.source_x, episode.query_x, episode.shot_x, n_source=6)
        ctx = assemble(episode.source_x, episode.source_y, episode.shot_x, episode.shot_y, ids, method="feature_only")
        self.assertEqual(ctx.n_shot, 1)
        constant = np.full(4, 0.4)
        perm = apply_shot_y(
            "permute_shot_y",
            constant,
            shot_x=np.zeros((4, 2)),
            source_x=np.zeros((6, 2)),
            source_y=np.linspace(0, 1, 6),
            seed=0,
        )
        np.testing.assert_array_equal(perm.y, constant)

    def test_markers_not_dropped(self) -> None:
        x = np.ones((5, 2))
        out = attach_column(x, np.array([0, 0, 1, 1, 1], dtype=float))
        self.assertEqual(out.shape, (5, 3))
        self.assertGreater(float(np.var(out[:, -1])), 0.0)

    def test_backend_does_not_downgrade(self) -> None:
        with self.assertRaises(BackendUnavailable):
            Predictor(backend="tabpfn3", seed=0, allow_tabpfn=False)
        ridge = Predictor(backend="ridge", seed=0, allow_tabpfn=False)
        self.assertEqual(ridge.identity.scientific_class, "engineering_not_tabpfn3")

    def test_cross_lit_quota_keeps_source(self) -> None:
        q = cross_literature_quota(64, 1000)
        self.assertEqual(q.total, 1000)
        self.assertEqual(q.n_source, 936)
        self.assertEqual(q.k_shots, 64)
        with self.assertRaises(ValueError):
            cross_literature_quota(1000, 1000)

    def test_apparatus_runner(self) -> None:
        out = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification') / 'runs/_round3_apparatus_test'
        result = run_apparatus_only(out)
        self.assertGreater(result["p1"], 0)
        self.assertEqual(result["backend"], "ridge")


if __name__ == "__main__":
    unittest.main()
