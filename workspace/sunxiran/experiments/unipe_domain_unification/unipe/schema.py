from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

import numpy as np

from .constants import PROTOCOL_ID, RESULT_SCHEMA
from .gitmeta import snapshot


def _jsonable(value: Any) -> Any:
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    if isinstance(value, dict):
        return {str(k): _jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_jsonable(v) for v in value]
    return value


def result_row(
    *,
    run_id: str,
    question: str,
    source_domains: list[str],
    target_domain: str,
    n_pool: int,
    budget: int,
    k: int,
    selection: str,
    method: str,
    backend: str,
    backend_class: str,
    seed: int,
    n_eval: int,
    n_tasks: int,
    spearman: float,
    spearman_status: str,
    mae: float,
    n_constant_groups: int,
    transfer_value_mae: float,
    transfer_value_neg_spearman: float,
    elapsed_s: float,
    synthetic: bool,
    output_dir: str,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    row = {
        "schema": RESULT_SCHEMA,
        "protocol_id": PROTOCOL_ID,
        "run_id": run_id,
        "question": question,
        "source_domains": source_domains,
        "target_domain": target_domain,
        "N": int(n_pool),
        "B": int(budget),
        "k": int(k),
        "selection": selection,
        "method": method,
        "backend": backend,
        "backend_class": backend_class,
        "seed": int(seed),
        "n_eval": int(n_eval),
        "n_tasks": int(n_tasks),
        "spearman": None if not np.isfinite(spearman) else float(spearman),
        "spearman_status": spearman_status,
        "mae": None if not np.isfinite(mae) else float(mae),
        "n_constant_groups": int(n_constant_groups),
        "V_mae": None if not np.isfinite(transfer_value_mae) else float(transfer_value_mae),
        "V_neg_spearman": None
        if not np.isfinite(transfer_value_neg_spearman)
        else float(transfer_value_neg_spearman),
        "elapsed_s": float(elapsed_s),
        "synthetic": bool(synthetic),
        "output_dir": output_dir,
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
        "git": snapshot(),
    }
    if extra:
        row["extra"] = _jsonable(extra)
    return _jsonable(row)
