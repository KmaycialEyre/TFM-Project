"""Check the target-label boundary and grouped validation of the real runner."""
import numpy as np
import pytest

from unify_tfm.benchmarks.real_nextgen import RealNextGenPredictor, group_folds


class RecordingEngine:
    def __init__(self):
        self.calls = []
        self.last_prediction_kind = 'recording_test_engine'

    def predict_context(self, X, y, queries, seed=42):
        self.calls.append((X.copy(), y.copy(), queries.copy()))
        return np.full(len(queries), np.mean(y)), np.ones(len(queries))


def test_validation_partitions_shots_without_shared_groups():
    groups = np.array(['a', 'a', 'b', 'c', 'c', 'd', 'e', 'f'])
    folds = group_folds(groups, seed=123)
    validation_positions = []
    for train, validation in folds:
        assert not set(groups[train]) & set(groups[validation])
        assert sorted(np.r_[train, validation]) == list(range(len(groups)))
        validation_positions.extend(validation)
    assert sorted(validation_positions) == list(range(len(groups)))


@pytest.mark.parametrize('method', ['unify_residual_gate', 'unify_nextgen'])
def test_gate_predictions_never_receive_their_target_group_labels(method):
    engine = RecordingEngine()
    predictor = RealNextGenPredictor(engine, seed=42, budget=8)
    Xs = np.arange(-8, 0, dtype=np.float32).reshape(-1, 1)
    ys = np.arange(-18, -10, dtype=np.float32)
    Xshot = np.arange(10, 18, dtype=np.float32).reshape(-1, 1)
    yshot = np.arange(100, 108, dtype=np.float32)
    groups = np.array(['a', 'a', 'b', 'b', 'c', 'c', 'd', 'd'])
    query = np.array([[30.], [40.]], dtype=np.float32)
    prediction, details = predictor.predict(
        method, Xs, ys, Xshot, yshot, query, np.arange(8), groups,
    )
    assert np.isfinite(prediction).all()
    assert details['gate_status'] == 'held_out_group_calibration'
    assert len(details['validation_folds']) == 4
    for fold in details['validation_folds']:
        train, validation = fold['train_shot_positions'], fold['validation_shot_positions']
        assert not set(groups[train]) & set(groups[validation])
    # Inspect actual inputs of every inference call, including transformed features.
    shot_group_by_feature = dict(zip(Xshot[:, 0], groups))
    validation_calls = 0
    for context, target, queries in engine.calls:
        query_groups = {shot_group_by_feature[x] for x in queries[:, 0]
                        if x in shot_group_by_feature}
        if query_groups:
            validation_calls += 1
            train_groups = {shot_group_by_feature[x] for x in context[:, 0]
                            if x in shot_group_by_feature}
            assert not query_groups & train_groups
            withheld = np.flatnonzero(np.isin(groups, list(query_groups)))
            assert not set(yshot[withheld]) & set(target)
    assert validation_calls == 8


def test_one_target_group_does_not_get_a_training_error_gate():
    engine = RecordingEngine()
    predictor = RealNextGenPredictor(engine, budget=8)
    Xs = np.arange(8, dtype=np.float32).reshape(-1, 1)
    prediction, details = predictor.predict(
        'unify_residual_gate', Xs, Xs[:, 0], Xs[:4] + 10, np.arange(4) + 20,
        Xs[:2] + 30, np.arange(8), np.array(['same'] * 4),
    )
    assert details['gate_status'] == 'insufficient_distinct_shot_groups'
    assert details['validation_folds'] == []
    assert len(engine.calls) == 1
    assert np.isfinite(prediction).all()


def test_inference_error_is_propagated():
    class FailingEngine(RecordingEngine):
        def predict_context(self, *args, **kwargs):
            raise RuntimeError('GPU unavailable')
    predictor = RealNextGenPredictor(FailingEngine(), budget=8)
    X = np.arange(8, dtype=np.float32).reshape(-1, 1)
    with pytest.raises(RuntimeError, match='GPU unavailable'):
        predictor.predict('unify_ot', X, X[:, 0], X[:2], np.array([1., 2.]),
                          X[2:4], np.arange(8), np.array(['a', 'b']))
