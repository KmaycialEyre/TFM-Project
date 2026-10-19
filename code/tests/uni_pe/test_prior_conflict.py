import unittest
import numpy as np
from uni_pe.biophysics.prior_conflict import compute_prior_conflict_score, predict_trap_probability


class TestPriorConflict(unittest.TestCase):
    def test_compute_prior_conflict_score(self):
        # 5 designs in pool
        eta_B = np.array([10.0, 15.0, 50.0, 20.0, 30.0])
        lambdas = np.array([2.5, 1.0, 0.2, 0.5, 0.8])
        cheap_champ_idx = 0  # design 0 has eta_B=10 but high MMR burden 2.5

        pcs, components = compute_prior_conflict_score(
            eta_B_surrogate=eta_B,
            lambda_estimates=lambdas,
            cheap_champion_idx=cheap_champ_idx,
            is_phi_risk=True,
        )

        self.assertGreater(pcs, 0.0)
        self.assertGreater(components["surrogate_champion_gap"], 0.0)
        self.assertGreater(components["excess_burden_cheap_champ"], 0.0)

    def test_predict_trap_probability(self):
        p_trap_high = predict_trap_probability(pcs_score=5.0, kendall_tau=-0.5)
        p_trap_low = predict_trap_probability(pcs_score=-2.0, kendall_tau=0.8)

        self.assertGreater(p_trap_high, 0.5)
        self.assertLess(p_trap_low, 0.5)


if __name__ == "__main__":
    unittest.main()
