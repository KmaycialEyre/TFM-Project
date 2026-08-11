from __future__ import annotations

import numpy as np
from modules.tfm_backends import create_model_factory
from pipelines.tl_andi import prepare_tl_andi_retrieval, retrieve_tl_andi_context


def test_tl_andi_retriever_returns_distilled_exact_context():
    rng = np.random.default_rng(12)
    X_source = rng.normal(size=(70, 3))
    y_source = X_source[:, 0] - X_source[:, 1]
    X_target = rng.normal(size=(20, 3))
    y_target = X_target[:, 0] - X_target[:, 1] + 0.2
    prepared = prepare_tl_andi_retrieval(
        X_source,
        y_source,
        X_target,
        y_target,
        model_factory=create_model_factory({"name": "ridge"}),
        bandwidth_quantiles=(0.2,),
        bandwidth_sample_size=50,
        kernel_batch_size=20,
    )
    result = retrieve_tl_andi_context(
        prepared,
        rng.normal(size=(15, 3)),
        bandwidth=float(prepared.bandwidths[0]),
        penalty=0.1,
        budget=12,
        query_representatives=8,
    )
    assert len(result.indices) == 12
    assert len(np.unique(result.indices)) == 12
    assert result.labels.shape == (12,)
    assert np.isfinite(result.labels).all()
