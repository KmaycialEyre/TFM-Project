
from tfm_pe.paths import REPOSITORY_ROOT
from pathlib import Path
import sys
import unittest

import numpy as np

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT / 'code/scripts'))
from run_nshot_repetition_pilot import bind_arrays, build_context, digest
from unipe.nshot.episodes import generate_episode


class RepetitionPilotTests(unittest.TestCase):
    def setUp(self):
        self.episode = generate_episode(mechanism="scale", seed=30, split_role="test", n_source=32, n_shot=16, n_query=64)

    def test_copies_keep_source_query_and_labels_fixed(self):
        ep = self.episode
        before = digest(ep.source_x, ep.source_y, ep.shot_x, ep.shot_y, ep.query_x)
        for repeats in (1, 2, 4, 8):
            with self.subTest(repeats=repeats):
                x, y, source_ids, shot_ids = build_context(ep, repeats=repeats)
                np.testing.assert_array_equal(source_ids, np.arange(32))
                np.testing.assert_array_equal(shot_ids, np.tile(np.arange(4), repeats))
                np.testing.assert_array_equal(x[:32], ep.source_x)
                np.testing.assert_array_equal(y[:32], ep.source_y)
                np.testing.assert_array_equal(x[32:], ep.shot_x[shot_ids])
                np.testing.assert_array_equal(y[32:], ep.shot_y[shot_ids])
                self.assertEqual(len(y), 32 + 4 * repeats)
                self.assertEqual(before, digest(ep.source_x, ep.source_y, ep.shot_x, ep.shot_y, ep.query_x))

    def test_padding_matches_length_without_new_measurements(self):
        ep = self.episode
        x, y, source_ids, shot_ids = build_context(ep, repeats=8, source_padding=True)
        self.assertEqual((len(y), len(source_ids), len(shot_ids)), (64, 60, 4))
        self.assertEqual(len(np.unique(source_ids)), 32)
        np.testing.assert_array_equal(x[:60], ep.source_x[source_ids])
        np.testing.assert_array_equal(y[:60], ep.source_y[source_ids])

    def test_more_unique_shots_matches_r4_length(self):
        x4, y4, _, ids4 = build_context(self.episode, repeats=4)
        x16, y16, _, ids16 = build_context(self.episode, k=16)
        self.assertEqual(x4.shape, x16.shape)
        self.assertEqual(y4.shape, y16.shape)
        self.assertEqual((len(np.unique(ids4)), len(np.unique(ids16))), (4, 16))

    def test_query_binding_and_context_alignment(self):
        ep = self.episode
        x, y, source_ids, _ = build_context(ep, repeats=8)
        for bound in (False, True):
            with self.subTest(bound=bound):
                cx, qx = bind_arrays(x, ep.query_x, len(source_ids), bound)
                if bound:
                    np.testing.assert_array_equal(cx[:, :-1], x)
                    np.testing.assert_array_equal(cx[:, -1], np.r_[np.zeros(32), np.ones(32)])
                    np.testing.assert_array_equal(qx[:64, :-1], ep.query_x)
                    np.testing.assert_array_equal(qx[64:, :-1], ep.query_x)
                    self.assertTrue(np.all(qx[:64, -1] == 1) and np.all(qx[64:, -1] == 0))
                else:
                    np.testing.assert_array_equal(cx, x)
                    np.testing.assert_array_equal(qx, ep.query_x)
                self.assertEqual(len(cx), len(y))

    def test_hidden_query_labels_do_not_enter_context(self):
        ep = self.episode
        before = build_context(ep)
        ep.y_query_a[:] = -1000
        ep.y_query_b[:] = 1000
        after = build_context(ep)
        for left, right in zip(before, after):
            np.testing.assert_array_equal(left, right)


if __name__ == "__main__":
    unittest.main()
