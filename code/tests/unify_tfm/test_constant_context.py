import numpy as np
from unify_tfm.inference.tabpfn import TabPFNEngine, constant_feature_prediction


def test_identical_observed_features_use_observed_empirical_distribution():
    X = np.ones((4, 13), dtype=np.float32)
    y = np.array([1, 4, 6, 13], dtype=np.float32)
    mean, width = constant_feature_prediction(X, y, 7)
    np.testing.assert_array_equal(mean, np.full(7, 6.0))
    lo, hi = np.quantile(y, [.1, .9])
    np.testing.assert_array_equal(width, np.full(7, (hi - lo) / 2))


def test_nonconstant_context_stays_on_tfm_path():
    X = np.ones((4, 13), dtype=np.float32)
    X[-1, 3] += 1
    assert constant_feature_prediction(X, np.arange(4), 7) is None


def test_engine_bypasses_gpu_for_constant_features_and_labels_backend():
    engine = object.__new__(TabPFNEngine)
    # No estimator exists: a regression into either model path fails this test.
    X = np.ones((4, 3), dtype=np.float32)
    y = np.array([1, 4, 6, 13], dtype=np.float32)
    a, aw = engine.predict_context(X, y, np.zeros((7, 3)))
    assert engine.last_prediction_kind == 'constant_features_observed_empirical'
    b, bw = engine.predict_context(X, y, np.full((7, 3), 999))
    np.testing.assert_array_equal(a, b)
    np.testing.assert_array_equal(aw, bw)
    engine.predict_context(X, np.ones(4), np.zeros((7, 3)))
    assert engine.last_prediction_kind == 'constant_observed_target'
