from __future__ import annotations

import pandas as pd
from pipeline.io import atomic_json
from pipeline.schema import ROW_ID
from stages.run_tfm import _valid_chunk


def test_tfm_chunk_requires_matching_signature_and_row_order(tmp_path) -> None:
    path = tmp_path / "chunk.parquet"
    ids = ["a", "b"]
    pd.DataFrame({ROW_ID: ids, "prediction": [0.1, 0.2]}).to_parquet(path, index=False)
    atomic_json(path.with_suffix(".json"), {"signature": "ok", "row_ids": ids})
    assert _valid_chunk(path, "ok", ids)
    assert not _valid_chunk(path, "stale", ids)
    assert not _valid_chunk(path, "ok", list(reversed(ids)))
