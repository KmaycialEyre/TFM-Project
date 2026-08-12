from __future__ import annotations

import numpy as np
import pandas as pd
from pipeline.io import atomic_json
from pipeline.schema import ROW_ID
from retrieval.neighbor_cache import atomic_npz
from stages.run_tfm import _valid_chunk
from stages.run_tfm_per_query import _chunk_specs, _valid_context_chunk


def test_tfm_chunk_requires_matching_signature_and_row_order(tmp_path) -> None:
    path = tmp_path / "chunk.parquet"
    ids = ["a", "b"]
    pd.DataFrame({ROW_ID: ids, "prediction": [0.1, 0.2]}).to_parquet(path, index=False)
    atomic_json(path.with_suffix(".json"), {"signature": "ok", "row_ids": ids})
    assert _valid_chunk(path, "ok", ids)
    assert not _valid_chunk(path, "stale", ids)
    assert not _valid_chunk(path, "ok", list(reversed(ids)))


def test_per_query_context_chunk_requires_unique_rows_and_matching_ids(tmp_path) -> None:
    path = tmp_path / "contexts.npz"
    ids = ["q1", "q2"]
    indices = np.asarray([[1, 2, 3], [4, 5, 6]], dtype=np.int32)
    atomic_npz(
        path,
        signature=np.asarray("ok"),
        row_ids=np.asarray(ids, dtype="U"),
        source_indices=indices,
    )
    atomic_json(path.with_suffix(".json"), {"signature": "ok", "row_ids": ids})
    assert _valid_context_chunk(
        path,
        "ok",
        ids,
        source_rows=3,
        candidate_source_rows=7,
    )
    assert not _valid_context_chunk(path, "stale", ids, source_rows=3)
    assert not _valid_context_chunk(path, "ok", list(reversed(ids)), source_rows=3)

    atomic_npz(
        path,
        signature=np.asarray("ok"),
        row_ids=np.asarray(ids, dtype="U"),
        source_indices=np.asarray([[1, 1, 3], [4, 5, 6]], dtype=np.int32),
    )
    assert not _valid_context_chunk(path, "ok", ids, source_rows=3)

    atomic_npz(
        path,
        signature=np.asarray("ok"),
        row_ids=np.asarray(ids, dtype="U"),
        source_indices=np.asarray([[1, 2, 7], [4, 5, 6]], dtype=np.int32),
    )
    assert not _valid_context_chunk(
        path,
        "ok",
        ids,
        source_rows=3,
        candidate_source_rows=7,
    )


def test_context_cache_signature_is_independent_of_prediction_batching(tmp_path) -> None:
    common = {
        "query_ids": ["q1", "q2"],
        "batch_size": 2,
        "context_run_signature": "same-context",
        "context_root": tmp_path / "contexts",
        "prediction_root": tmp_path / "predictions",
    }
    first = _chunk_specs(prediction_run_signature="batch-8", **common)[0]
    second = _chunk_specs(prediction_run_signature="batch-24", **common)[0]
    assert first["context_signature"] == second["context_signature"]
    assert first["prediction_signature"] != second["prediction_signature"]
