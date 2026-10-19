from __future__ import annotations

import pandas as pd
from pipeline.schema import GROUP_ID, ROW_ID
from pipeline.splits import _target_split


def synthetic_target(rows: int = 500) -> pd.DataFrame:
    return pd.DataFrame(
        {
            "index": range(rows),
            ROW_ID: [f"row_{index:04d}" for index in range(rows)],
            GROUP_ID: [f"locus_{index // 2:04d}" for index in range(rows)],
        }
    )


def test_target_split_is_reproducible_and_locus_disjoint() -> None:
    first = _target_split(synthetic_target(), shots=64, max_test_rows=300, seed=42)
    second = _target_split(synthetic_target(), shots=64, max_test_rows=300, seed=42)
    pd.testing.assert_frame_equal(first, second)
    shots = first[first.role.eq("adaptation")]
    test = first[first.role.eq("test")]
    assert len(shots) == 64
    assert len(test) == 300
    assert set(shots[ROW_ID]).isdisjoint(test[ROW_ID])
    assert set(shots[GROUP_ID]).isdisjoint(test[GROUP_ID])


def test_hepg2_uses_twelve_shots() -> None:
    split = _target_split(synthetic_target(107), shots=12, max_test_rows=3000, seed=42)
    assert int(split.role.eq("adaptation").sum()) == 12
