import unittest
from uni_pe.biophysics.ric import evaluate_rank_inversion_condition


class TestRIC(unittest.TestCase):
    def test_rank_inversion_condition_satisfied(self):
        # Candidate i: high production r_i=5.0, but heavy MMR burden lambda_i=2.0
        # Candidate j: moderate production r_j=2.0, low MMR burden lambda_j=0.2
        # mmr_delta = 2.0 - 0.2 = 1.8
        # prod_delta = (1 / 2.0) - (1 / 5.0) = 0.5 - 0.2 = 0.3
        # 1.8 > 0.3 -> rank inversion condition IS met!
        decision = evaluate_rank_inversion_condition(
            design_i_id="cand_i",
            design_j_id="cand_j",
            lambda_i=2.0,
            lambda_j=0.2,
            r_i=5.0,
            r_j=2.0,
            eta_A_i=45.0,
            eta_A_j=30.0,
        )
        self.assertTrue(decision.is_rank_inverted)
        self.assertAlmostEqual(decision.ric_margin, 1.5)

    def test_rank_inversion_condition_not_satisfied(self):
        # mmr_delta = 0.1, prod_delta = 0.3 -> not inverted
        decision = evaluate_rank_inversion_condition(
            design_i_id="cand_i",
            design_j_id="cand_j",
            lambda_i=0.3,
            lambda_j=0.2,
            r_i=5.0,
            r_j=2.0,
        )
        self.assertFalse(decision.is_rank_inverted)


if __name__ == "__main__":
    unittest.main()
