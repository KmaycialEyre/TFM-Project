"""Isolation, reproducibility and production-mode regression checks."""

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

import numpy as np
import pytest

HERE = (REPOSITORY_ROOT / '干实验/域适配与迁移/cross_literature_calibration')
sys.path.insert(0, str(HERE.parents[1]))
from tfm_pe.experiments.cross_literature_calibration.context_builder import (
    PolicyContextBuilder,
    compute_quota,
    exact_neighbors,
)
from tfm_pe.experiments.cross_literature_calibration.data import (
    generate_synthetic_bundle,
    load_dataset_bundle,
    probe_order,
    sample_probes,
    split_target,
)
from tfm_pe.experiments.cross_literature_calibration.models import MLPFineTuneBaseline
from tfm_pe.experiments.cross_literature_calibration.run_calibration import compute_ece, compute_metrics


def test_fixed_nested_label_blind_shots():
    b = generate_synthetic_bundle()
    pool, evaluation = split_target(b.loci_target, 17)
    order = probe_order(b.loci_target, pool, 42)
    assert not set(b.loci_target[pool]) & set(b.loci_target[evaluation])
    assert len(set(b.loci_target[order[:32]])) == 32
    assert set(order[:4]) <= set(order[:8]) <= set(order[:32])
    for k in (0, 4, 8, 32):
        p, e = sample_probes(b.y_target, b.loci_target, k, 42)
        reversed_labels = b.y_target[::-1]
        pp, ee = sample_probes(reversed_labels, b.loci_target, k, 42)
        np.testing.assert_array_equal(p, pp)
        np.testing.assert_array_equal(e, ee)
        assert not set(b.loci_target[p]) & set(b.loci_target[e])


def test_insufficient_loci_fails_without_row_level_fallback():
    with pytest.raises(ValueError, match="distinct calibration loci"):
        sample_probes(np.arange(60), np.array([f"l{i % 3}" for i in range(60)]), 32, 42)


def test_real_data_missing_does_not_use_synthetic(tmp_path):
    with pytest.raises(FileNotFoundError, match="Real data required"):
        load_dataset_bundle(tmp_path, {}, dry_run=False)


def test_cached_context_matches_direct_and_keeps_budget():
    b = generate_synthetic_bundle(n_source=1200)
    builder = PolicyContextBuilder(b.X_source, b.y_source, b.loci_source, context_size=1000)
    ranks = exact_neighbors(b.X_source, b.X_target[:10], 1000)
    for k in (0, 4, 8):
        ids = builder.source_indices(ranks[0], ranks[1 : k + 1], k)
        x, y = builder.arrays(ids, b.X_target[1 : k + 1], b.y_target[1 : k + 1])
        xx, yy = builder.assemble_context(
            b.X_target[0], X_probes=b.X_target[1 : k + 1], y_probes=b.y_target[1 : k + 1]
        )
        np.testing.assert_array_equal(x, xx)
        np.testing.assert_array_equal(y, yy)
        assert x.shape == (1000, b.X_source.shape[1])
        assert len(np.unique(ids)) == 1000 - k
    with pytest.raises(ValueError, match="Exclude target loci"):
        builder.assemble_context(b.X_target[0], query_locus=b.loci_source[0])
    for total in (64, 1000, 2048):
        for k in (0, 8, 32):
            q = compute_quota(k, total)
            assert q.k_shots + q.n_floor + q.n_query_nn + q.n_joint_anchors == total
            assert min(q.n_floor, q.n_query_nn, q.n_joint_anchors) >= 0


def test_mlp_each_shot_restores_source_state():
    b = generate_synthetic_bundle(n_source=100, n_features=4)
    model = MLPFineTuneBaseline(42)
    model.fit_source(b.X_source, b.y_source)
    first = model.finetune_and_predict(b.X_target[:4], b.y_target[:4], b.X_target[40:50])
    model.finetune_and_predict(b.X_target[:8], b.y_target[:8], b.X_target[40:50])
    repeated = model.finetune_and_predict(b.X_target[:4], b.y_target[:4], b.X_target[40:50])
    np.testing.assert_array_equal(first, repeated)


def test_metrics_include_out_of_range_predictions_and_reject_missing():
    assert compute_ece(np.array([0.0, 1.0]), np.array([-0.5, 1.5])) == pytest.approx(0.5)
    with pytest.raises(ValueError, match="finite"):
        compute_metrics(np.array([0, 1]), np.array([np.nan, 1]))
    assert compute_metrics(np.array([0, 0.5, 1]), np.array([0.5, 0.5, 0.5]))["spearman"] is None
    assert compute_metrics(np.array([0, 0.5, 1]), np.array([0, 0.5, 1]))[
        "calibration_slope"
    ] == pytest.approx(1)


def test_numeric_cleaner_matches_official_categories_and_unseen_values():
    from tfm_pe.experiments.cross_literature_calibration.numeric_clean import clean_numeric_data
    from tabpfn.preprocessing.clean import clean_data, fix_dtypes, process_text_na_dataframe
    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.regressor import detect_feature_modalities

    rng = np.random.RandomState(17)
    x = rng.randn(200, 5).astype(np.float32)
    x[:, 1] = rng.choice([-0.25, 2.75], len(x))
    x[:, 2] = 3.0
    x[:, 3] = rng.choice([-5.5, 0.0, 7.25], len(x))
    schema = detect_feature_modalities(
        X=x,
        feature_names=None,
        provided_categorical_indices=[1, 2, 3],
        min_samples_for_inference=10,
        max_unique_for_category=10,
        min_unique_for_numerical=4,
    )
    expected, original_encoder, _ = clean_data(x, schema)
    actual, encoder, _ = clean_numeric_data(x, schema)
    np.testing.assert_array_equal(actual, expected)
    query = x[:5].copy()
    query[0, 1] = 999.0
    query[1, 3] = -999.0
    q_expected = process_text_na_dataframe(
        fix_dtypes(query, schema.indices_for(FeatureModality.CATEGORICAL)),
        ord_encoder=original_encoder,
    )
    np.testing.assert_array_equal(encoder.transform(query), q_expected)


def test_resume_only_predicts_unfinished_rows(tmp_path):
    from tfm_pe.experiments.cross_literature_calibration.run_calibration import infer_policy

    b = generate_synthetic_bundle(n_source=1200, n_target=10, n_features=4)
    builder = PolicyContextBuilder(b.X_source, b.y_source, context_size=1000)
    d = {"xt": b.X_target, "yt": b.y_target, "ranks": exact_neighbors(b.X_source, b.X_target, 1000)}
    path = tmp_path / "partial.npy"
    original = np.array([0.123, np.nan, 0.456, np.nan], dtype=np.float32)
    np.save(path, original)

    class CountingModel:
        calls = 0

        def fit(self, x, y):
            self.calls += 1
            self.value = y.mean()

        def predict(self, x):
            return np.full(len(x), self.value)

    model = CountingModel()
    prediction, stats = infer_policy(
        model, d, builder, np.arange(4), np.arange(4, 8), 2, path, True
    )
    assert model.calls == stats["pairs"] == 2
    assert stats["resumed_pairs"] == 2
    np.testing.assert_array_equal(prediction[[0, 2]], original[[0, 2]])
    assert np.isfinite(prediction).all()
    np.testing.assert_array_equal(prediction, np.load(path))
