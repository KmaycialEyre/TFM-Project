from __future__ import annotations

import numpy as np
from tfm_pe.modules.tfm_backends import create_model_factory
from tfm_pe.pipelines import create_pipeline
from tfm_pe.pipelines.tl_andi import TLANDIConfig, TLANDIPipeline


def regression_data(seed=0):
    rng = np.random.default_rng(seed)
    X_source = rng.normal(size=(80, 3))
    y_source = X_source[:, 0] - 0.5 * X_source[:, 1] + rng.normal(0, 0.2, 80)
    X_target = rng.normal(0.2, 1.0, size=(30, 3))
    y_target = X_target[:, 0] - 0.5 * X_target[:, 1] + 0.4 * X_target[:, 2]
    X_query = rng.normal(0.2, 1.0, size=(12, 3))
    return X_source, y_source, X_target, y_target, X_query


def test_pipeline_returns_finite_predictions_and_bounded_context():
    config = TLANDIConfig(
        context_budget=10,
        lambda_values=(0.0, 0.5),
        bandwidth_quantiles=(0.1, 0.3),
        bandwidth_sample_size=None,
        kernel_batch_size=32,
        random_state=3,
    )
    pipeline = TLANDIPipeline(
        model_factory=create_model_factory({"name": "ridge", "kwargs": {"alpha": 1.0}}),
        config=config,
    )
    result = pipeline.run(*regression_data())
    assert result.predictions.shape == (12,)
    assert np.isfinite(result.predictions).all()
    assert len(result.selected_anchor_indices) <= 10
    assert len(result.candidate_scores) == 5
    assert result.selected_method in {"target_only", "tl_andi"}


def test_pipeline_registry_accepts_plain_dictionary():
    pipeline = create_pipeline(
        "tl-andi",
        model_factory=create_model_factory({"name": "ridge"}),
        config={
            "context_budget": 5,
            "lambda_values": [0.0],
            "bandwidth_quantiles": [0.2],
        },
    )
    assert isinstance(pipeline, TLANDIPipeline)


def test_target_only_is_always_a_validation_candidate():
    pipeline = TLANDIPipeline(
        model_factory=create_model_factory({"name": "ridge"}),
        config=TLANDIConfig(
            context_budget=8,
            lambda_values=(0.0,),
            bandwidth_quantiles=(0.2,),
            random_state=2,
        ),
    )
    result = pipeline.run(*regression_data(seed=8))
    assert result.candidate_scores[0].method == "target_only"


def test_binary_classification_returns_probabilities_with_regression_operator():
    X_source, y_source, X_target, y_target, X_query = regression_data(seed=11)
    source_binary = (y_source > np.median(y_source)).astype(float)
    target_binary = (y_target > np.median(y_target)).astype(float)
    pipeline = TLANDIPipeline(
        model_factory=create_model_factory({"name": "ridge"}),
        config=TLANDIConfig(
            task="classification",
            context_budget=8,
            lambda_values=(0.1,),
            bandwidth_quantiles=(0.2,),
            random_state=4,
        ),
    )
    result = pipeline.run(X_source, source_binary, X_target, target_binary, X_query)
    assert np.all((0.0 <= result.predictions) & (result.predictions <= 1.0))
