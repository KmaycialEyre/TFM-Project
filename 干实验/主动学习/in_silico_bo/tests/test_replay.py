from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

import pandas as pd

ROOT = (REPOSITORY_ROOT / '干实验/主动学习/in_silico_bo')
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from insilico_bo.data import LeakageError, make_demo_pool, pool_from_frame
from insilico_bo.protocol import Protocol, default_protocol_path
from insilico_bo.replay import replay_all, replay_strategy
from insilico_bo.surrogate import ForestSurrogate


def load_protocol() -> Protocol:
    return Protocol.load(default_protocol_path())


def test_protocol_budget(protocol: Protocol) -> None:
    assert protocol.total_budget == 40
    assert "bo" in protocol.strategies


def test_dld1_is_rejected(protocol: Protocol) -> None:
    pool = make_demo_pool(n=20)
    frame = pd.DataFrame(pool.X, columns=list(pool.feature_names))
    frame.insert(0, "candidate_id", pool.ids)
    frame["y"] = pool.y
    frame["cell"] = "DLD1"
    try:
        pool_from_frame(frame, protocol)
    except LeakageError:
        return
    raise AssertionError("DLD1 rows must be rejected")


def test_selected_labels_leave_the_pool(protocol: Protocol) -> None:
    pool = make_demo_pool(n=80, seed=0)
    result = replay_strategy(pool, protocol, "random", seed=1)
    ids = result.selections["candidate_id"].tolist()
    assert len(ids) == protocol.total_budget
    assert len(set(ids)) == protocol.total_budget
    assert set(result.context_log["candidate_id"]).issubset(set(ids))


def test_surrogate_rejects_context_ids_as_queries(protocol: Protocol) -> None:
    pool = make_demo_pool(n=30, seed=1)
    model = ForestSurrogate(protocol)
    model.fit(pool.X[:8], pool.y[:8], pool.ids[:8])
    try:
        model.predict(pool.X[:3], pool.ids[:3])
    except ValueError as exc:
        assert "already in context" in str(exc)
        return
    raise AssertionError("surrogate must refuse context ids as queries")


def test_replay_all_writes_four_strategies(protocol: Protocol) -> None:
    pool = make_demo_pool(n=120, seed=2)
    result = replay_all(pool, protocol, seed=3)
    assert set(result.curves["strategy"]) == set(protocol.strategies)
    last = result.curves.sort_values("round").groupby("strategy").tail(1)
    assert (last["n_measured"] == protocol.total_budget).all()


def main() -> int:
    protocol = load_protocol()
    test_protocol_budget(protocol)
    test_dld1_is_rejected(protocol)
    test_selected_labels_leave_the_pool(protocol)
    test_surrogate_rejects_context_ids_as_queries(protocol)
    test_replay_all_writes_four_strategies(protocol)
    print("all checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
