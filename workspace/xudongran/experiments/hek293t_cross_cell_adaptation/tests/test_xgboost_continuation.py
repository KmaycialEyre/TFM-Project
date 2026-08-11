from __future__ import annotations

import numpy as np
from models.xgboost.model import build_continuation_model, build_source_model


def test_xgboost_continuation_adds_trees_without_mutating_source() -> None:
    rng = np.random.default_rng(23)
    features = rng.normal(size=(64, 6)).astype(np.float32)
    labels = rng.uniform(size=64).astype(np.float32)
    source_parameters = {
        "n_estimators": 3,
        "max_depth": 2,
        "learning_rate": 0.05,
    }
    source = build_source_model(source_parameters, n_jobs=1, seed=23)
    source.fit(features, labels, verbose=False)
    source_rounds = source.get_booster().num_boosted_rounds()
    continued = build_continuation_model(
        source_parameters,
        {"additional_trees": 2, "max_depth": 2, "learning_rate": 0.01},
        n_jobs=1,
        seed=24,
    )
    continued.fit(features[:16], labels[:16], xgb_model=source.get_booster(), verbose=False)
    assert source.get_booster().num_boosted_rounds() == source_rounds
    assert continued.get_booster().num_boosted_rounds() == source_rounds + 2
