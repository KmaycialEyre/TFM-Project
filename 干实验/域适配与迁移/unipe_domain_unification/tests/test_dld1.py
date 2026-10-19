from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
import unittest
from pathlib import Path

import pandas as pd

sys.path.insert(0, str((REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')))

from unipe.dld1 import SealedDomainError, assert_no_sealed_cells, exclude_sealed_cells, reject_sealed_domain_spec


class Dld1Tests(unittest.TestCase):
    def test_fail_closed_on_cell_line(self) -> None:
        frame = pd.DataFrame({"cell_line": ["HEK293T", "DLD1"], "y": [0.1, 0.2]})
        with self.assertRaises(SealedDomainError):
            assert_no_sealed_cells(frame)

    def test_exclude_then_safe(self) -> None:
        frame = pd.DataFrame({"cell_line": ["HeLa", "DLD1"], "y": [0.1, 0.2]})
        clean = exclude_sealed_cells(frame)
        self.assertEqual(clean["cell_line"].tolist(), ["HeLa"])
        assert_no_sealed_cells(clean)

    def test_spec_rejected(self) -> None:
        with self.assertRaises(SealedDomainError):
            reject_sealed_domain_spec({"cell": "dld1"})


if __name__ == "__main__":
    unittest.main()
