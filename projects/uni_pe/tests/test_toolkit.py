import unittest
from uni_pe.toolkit.candidate_generator import generate_pegRNA_candidates
from uni_pe.toolkit.plate_exporter import export_96well_plate


class TestToolkit(unittest.TestCase):
    def test_candidate_generation(self):
        target_dna = "ATGCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG"
        cands = generate_pegRNA_candidates(
            target_dna=target_dna,
            nick_pos=25,
            edit_seq="C",
            pbs_len_range=(12, 14),
            rtt_len_range=(12, 15),
            target_locus_id="CFTR_ex10",
        )
        self.assertGreater(len(cands), 0)
        self.assertEqual(cands[0].target_locus_id, "CFTR_ex10")
        self.assertTrue(all(len(c.design_id) == 16 for c in cands))

    def test_plate_export(self):
        target_dna = "ATGCGATCGATCGATCGATCGATCGATCGATCGATCGATCGATCG"
        cands = generate_pegRNA_candidates(
            target_dna=target_dna,
            nick_pos=25,
            edit_seq="C",
            pbs_len_range=(12, 13),
            rtt_len_range=(12, 13),
        )

        plate = export_96well_plate(selected_candidates=cands, plate_id="TEST_PLATE")
        df = plate.to_dataframe()

        self.assertEqual(len(df), 96)
        self.assertEqual(df.loc[df["Well"] == "H12", "Role"].values[0], "Control-Blank")
        self.assertEqual(df.loc[df["Well"] == "A01", "Role"].values[0], "Cheap-Champion")


if __name__ == "__main__":
    unittest.main()
