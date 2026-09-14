import unittest
import numpy as np
from uni_pe.active_bo.acquisition import mechanism_conditioned_acquisition
from uni_pe.active_bo.surrogates import ExtraTreesSurrogate
from uni_pe.active_bo.replay import InSilicoBOReplay


class TestAcquisitionAndReplay(unittest.TestCase):
    def test_acquisition_trap_penalty(self):
        mu = np.array([50.0, 45.0])
        sigma = np.array([5.0, 10.0])
        div = np.array([0.1, 0.9])
        prior_p = np.array([0.9, 0.1])
        gap = np.array([0.0, 5.0])
        is_champ = np.array([True, False])

        # Candidate 0 is cheap champion, tested once, high trap probability
        scores = mechanism_conditioned_acquisition(
            mu=mu,
            sigma=sigma,
            diversity_bonus=div,
            cheap_prior_probs=prior_p,
            surrogate_gap=gap,
            is_cheap_champion=is_champ,
            cheap_champion_observed_count=1,
            p_trap=0.9,
            current_rho=0.1,
        )

        # Candidate 1 should receive high exploration promotion and candidate 0 should be penalized
        self.assertGreater(scores[1], scores[0])

    def test_in_silico_replay_loop(self):
        np.random.seed(42)
        X_pool = np.random.randn(20, 4)
        y_pool = np.random.rand(20) * 100.0
        cands = [f"cand_{i}" for i in range(20)]

        replay = InSilicoBOReplay(
            X_pool=X_pool,
            y_pool=y_pool,
            candidate_ids=cands,
            batch_size=2,
            max_rounds=3,
        )

        final_state = replay.run_replay(initial_indices=[0, 1])
        self.assertEqual(final_state.round_idx, 3)
        self.assertEqual(len(final_state.observed_indices), 6)
        self.assertGreater(final_state.best_value, -float("inf"))


if __name__ == "__main__":
    unittest.main()
