import numpy as np

from uni_pe.active_bo.real_replay import run_replay


class RecordingEngine:
    def __init__(self):
        self.contexts = []

    def predict_context(self, X, y, queries, seed):
        self.contexts.append((X.copy(), y.copy()))
        return queries[:, 0] + np.mean(y), np.full(len(queries), .2)


def test_unobserved_outcomes_cannot_change_next_selection():
    X = np.arange(72, dtype=np.float32).reshape(24, 3) / 20
    cheap = np.arange(24, dtype=np.float32)[::-1] + 1
    target = np.arange(24, dtype=np.float32) / 2
    changed = target.copy()
    changed[4:] = 90 - changed[4:]
    ids = [str(i) for i in range(24)]
    for strategy in ['standard_ucb', 'target_only_ucb', 'uni_pe_mechanism', 'random']:
        a, b = RecordingEngine(), RecordingEngine()
        original = run_replay(X, cheap, target, ids, strategy, 4, 2, 42, a)
        perturbed = run_replay(X, cheap, changed, ids, strategy, 4, 2, 42, b)
        assert original['trajectories'][1]['selected_indices'] == perturbed['trajectories'][1]['selected_indices']
        for (xa, ya), (xb, yb) in zip(a.contexts, b.contexts):
            np.testing.assert_array_equal(xa, xb)
            np.testing.assert_array_equal(ya, yb)


def test_replay_reveals_whole_batches_without_duplicates():
    X = np.arange(72, dtype=np.float32).reshape(24, 3) / 20
    cheap = np.arange(24, dtype=np.float32)[::-1] + 1
    target = np.arange(24, dtype=np.float32)
    engine = RecordingEngine()
    result = run_replay(X, cheap, target, [str(i) for i in range(24)], 'standard_ucb', 4, 5, 42, engine)
    selected = []
    for row in result['trajectories']:
        assert row['observed_before_indices'] == selected
        assert not set(selected) & set(row['selected_indices'])
        selected.extend(row['selected_indices'])
        np.testing.assert_array_equal(row['revealed_percent'], target[row['selected_indices']])
        assert row['best_efficiency_percent'] == target[selected].max()
    assert len(selected) == result['n_observed'] == 20
    assert [len(y) for _, y in engine.contexts] == [28, 32, 36, 40]


def test_random_replay_is_seeded_and_keeps_shared_initial_batch():
    X = np.arange(72, dtype=np.float32).reshape(24, 3)
    cheap = np.arange(24, dtype=np.float32)
    target = cheap.copy()
    ids = list(map(str, range(24)))
    a = run_replay(X, cheap, target, ids, 'random', 4, 3, 42, None)
    b = run_replay(X, cheap, target, ids, 'random', 4, 3, 42, None)
    c = run_replay(X, cheap, target, ids, 'random', 4, 3, 43, None)
    assert a == b
    assert a['trajectories'][0] == c['trajectories'][0]
    assert a['trajectories'][1]['selected_indices'] != c['trajectories'][1]['selected_indices']
