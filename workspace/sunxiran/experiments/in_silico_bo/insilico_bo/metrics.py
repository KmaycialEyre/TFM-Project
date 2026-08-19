from __future__ import annotations

import numpy as np
import pandas as pd

from .data import CandidatePool
from .protocol import Protocol


def hit_threshold(pool: CandidatePool, protocol: Protocol) -> float:
    if protocol.hit_threshold is not None:
        return float(protocol.hit_threshold)
    return float(np.quantile(pool.y, protocol.hit_quantile))


def summarize_rounds(
    pool: CandidatePool,
    protocol: Protocol,
    strategy: str,
    picked_by_round: list[np.ndarray],
) -> pd.DataFrame:
    threshold = hit_threshold(pool, protocol)
    rows: list[dict[str, float | int | str]] = []
    chosen: list[int] = []
    for round_index, batch in enumerate(picked_by_round, start=1):
        chosen.extend(int(index) for index in batch)
        values = pool.y[np.asarray(chosen, dtype=int)]
        rows.append(
            {
                "strategy": strategy,
                "round": round_index,
                "n_measured": len(chosen),
                "budget": protocol.total_budget,
                "best_y": float(values.max()) if len(values) else float("nan"),
                "mean_y": float(values.mean()) if len(values) else float("nan"),
                "n_hits": int((values >= threshold).sum()),
                "hit_rate": float((values >= threshold).mean()) if len(values) else 0.0,
                "hit_threshold": threshold,
            }
        )
    return pd.DataFrame(rows)
