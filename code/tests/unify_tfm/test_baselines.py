
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path

_PROJECT_DIR = (REPOSITORY_ROOT / '干实验/域适配与迁移/unify-tfm')
_SRC_DIR = _PROJECT_DIR / "src"
if str(_SRC_DIR) not in sys.path:
    sys.path.insert(0, str(_SRC_DIR))

import unittest
import numpy as np
from unify_tfm.benchmarks.baselines import (
    ImportanceWeightedGBDT,
    TabPFNWithMarkers,
    LLMTabularSurrogate,
)


class TestBaselines(unittest.TestCase):
    def test_iw_gbdt(self):
        np.random.seed(42)
        X_s = np.random.randn(50, 3)
        y_s = X_s[:, 0] * 3.0
        X_t = np.random.randn(20, 3) + 0.5
        X_test = np.random.randn(10, 3) + 0.5

        model = ImportanceWeightedGBDT(n_estimators=10)
        model.fit_with_shift(X_s, y_s, X_t)
        preds = model.predict(X_test)
        self.assertEqual(len(preds), 10)
        self.assertTrue(np.all(np.isfinite(preds)))

    def test_llm_tabular_surrogate(self):
        X_train = np.array([[1.0, 2.0], [3.0, 4.0]])
        y_train = np.array([10.0, 20.0])
        model = LLMTabularSurrogate()
        model.fit(X_train, y_train)

        prompts = model.serialize_prompt(X_train)
        self.assertEqual(len(prompts), 2)
        self.assertIn("f0=1.000", prompts[0])

        preds = model.predict(np.array([[1.1, 1.9]]))
        self.assertAlmostEqual(preds[0], 10.0)


if __name__ == "__main__":
    unittest.main()
