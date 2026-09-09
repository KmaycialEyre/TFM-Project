"""Unit and integration tests for the cross-literature calibration package."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

PACKAGE_DIR = Path(__file__).resolve().parents[1]
if str(PACKAGE_DIR) not in sys.path:
    sys.path.insert(0, str(PACKAGE_DIR))

from context_builder import PolicyContextBuilder, compute_quota
from data import generate_synthetic_bundle, sample_probes
from models import (
    MLPFineTuneBaseline,
    MockTabPFNSurrogate,
    RidgeAdapterBaseline,
    TabPFNCalibrationModel,
)
from run_calibration import compute_ece, compute_metrics


def test_synthetic_data_bundle():
    bundle = generate_synthetic_bundle(n_source=100, n_target=50, n_features=12, seed=42)
    assert bundle.X_source.shape == (100, 12)
    assert bundle.X_target.shape == (50, 12)
    assert len(bundle.y_source) == 100
    assert len(bundle.y_target) == 50
    assert len(bundle.loci_source) == 100
    assert len(bundle.loci_target) == 50


def test_probe_sampling_k0_and_k_positive():
    y = np.linspace(0.1, 0.9, 40)
    loci = np.array([f"locus_{i % 10}" for i in range(40)])

    # k = 0
    p0, e0 = sample_probes(y, loci, k=0, seed=42)
    assert len(p0) == 0
    assert len(e0) == 40

    # k = 4
    p4, e4 = sample_probes(y, loci, k=4, seed=42)
    assert len(p4) == 4
    assert len(set(p4).intersection(set(e4))) == 0
    # Probe loci must not be in eval loci
    probe_loci = set(loci[p4])
    eval_loci = set(loci[e4])
    assert len(probe_loci.intersection(eval_loci)) == 0


def test_context_quota_and_builder():
    quota_0 = compute_quota(k=0, total=1000)
    assert quota_0.k_shots == 0
    assert quota_0.total == 1000

    quota_16 = compute_quota(k=16, total=1000)
    assert quota_16.k_shots == 16
    assert quota_16.total == 1000

    bundle = generate_synthetic_bundle(n_source=1200, n_target=50, n_features=8, seed=42)
    builder = PolicyContextBuilder(
        X_source=bundle.X_source,
        y_source=bundle.y_source,
        loci_source=bundle.loci_source,
        context_size=1000,
    )

    query = bundle.X_target[0]
    # k = 0 context
    X_ctx_0, y_ctx_0 = builder.assemble_context(query)
    assert X_ctx_0.shape == (1000, 8)
    assert len(y_ctx_0) == 1000

    # k = 8 context
    probes_x = bundle.X_target[1:9]
    probes_y = bundle.y_target[1:9]
    X_ctx_8, y_ctx_8 = builder.assemble_context(query, X_probes=probes_x, y_probes=probes_y)
    assert X_ctx_8.shape == (1000, 8)
    assert len(y_ctx_8) == 1000


def test_models_and_metrics_calculation():
    y_true = np.array([0.1, 0.3, 0.5, 0.7, 0.9])
    y_pred = np.array([0.15, 0.28, 0.52, 0.68, 0.85])

    metrics = compute_metrics(y_true, y_pred)
    assert metrics["spearman"] > 0.9
    assert metrics["pearson"] > 0.9
    assert metrics["mae"] < 0.1
    assert 0.0 <= metrics["ece"] <= 1.0

    # Model inference with CPU surrogate
    model = TabPFNCalibrationModel(device="cpu", use_surrogate=True)
    X_ctx = np.random.randn(50, 4)
    y_ctx = np.random.rand(50)
    X_q = np.random.randn(5, 4)

    preds = model.predict_in_context(X_ctx, y_ctx, X_q)
    assert len(preds) == 5


if __name__ == "__main__":
    print("Running test_synthetic_data_bundle...")
    test_synthetic_data_bundle()
    print("Running test_probe_sampling_k0_and_k_positive...")
    test_probe_sampling_k0_and_k_positive()
    print("Running test_context_quota_and_builder...")
    test_context_quota_and_builder()
    print("Running test_models_and_metrics_calculation...")
    test_models_and_metrics_calculation()
    print("All unit tests passed successfully!")
