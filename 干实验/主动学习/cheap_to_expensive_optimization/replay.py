"""
Simulation and replay engine for sequential expensive-cell optimization (Q_accel).

Ensures strict anti-leakage:
- Ground truth expensive cell labels are hidden from strategies and surrogates.
- Labels are revealed only step-by-step for chosen candidates.
- Context is strictly auditable.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

import numpy as np

from data import CandidatePool
from models import BaseSurrogate
from strategies import BaseStrategy

logger = logging.getLogger(__name__)


@dataclass
class RoundRecord:
    """Record of a single optimization round."""
    round_idx: int
    batch_indices: List[int]
    batch_candidate_ids: List[str]
    batch_revealed_y: List[float]
    round_best_y: float
    cumulative_best_y: float
    new_hits: int
    total_cumulative_hits: int


@dataclass
class OptimizationHistory:
    """Full trajectory of an optimization run."""
    strategy_name: str
    pool_id: str
    intended_edit: str
    seed: int
    total_budget: int
    hit_threshold: float
    selected_indices: List[int] = field(default_factory=list)
    selected_candidate_ids: List[str] = field(default_factory=list)
    revealed_y: List[float] = field(default_factory=list)
    cumulative_best_y: List[float] = field(default_factory=list)
    is_hit: List[bool] = field(default_factory=list)
    round_records: List[RoundRecord] = field(default_factory=list)

    @property
    def final_best_y(self) -> float:
        return self.cumulative_best_y[-1] if self.cumulative_best_y else 0.0

    @property
    def total_hits(self) -> int:
        return sum(self.is_hit)

    @property
    def budget_to_first_hit(self) -> Optional[int]:
        """Number of expensive trials until first hit (1-indexed), or None if never hit."""
        for trial_idx, hit in enumerate(self.is_hit, start=1):
            if hit:
                return trial_idx
        return None


class OptimizationReplay:
    """Orchestrates multi-round active optimization simulation."""

    def __init__(
        self,
        pool: CandidatePool,
        total_budget: int = 16,
        rounds: int = 4,
        batch_size: int = 4,
    ):
        if rounds * batch_size != total_budget:
            raise ValueError(
                f"Rounds ({rounds}) * batch_size ({batch_size}) must equal total_budget ({total_budget})"
            )
        self.pool = pool
        self.total_budget = total_budget
        self.rounds = rounds
        self.batch_size = batch_size

    def run(
        self,
        strategy: BaseStrategy,
        surrogate: Optional[BaseSurrogate] = None,
        seed: int = 42,
    ) -> OptimizationHistory:
        """Executes the sequential optimization replay."""
        history = OptimizationHistory(
            strategy_name=strategy.name,
            pool_id=self.pool.pool_id,
            intended_edit=self.pool.intended_edit,
            seed=seed,
            total_budget=self.total_budget,
            hit_threshold=self.pool.hit_threshold,
        )

        unselected_indices = list(range(self.pool.n_candidates))
        current_best = 0.0
        cumulative_hits = 0

        # State dictionary passed to strategy (strictly without unselected y_expensive)
        state_dict = {
            "selected_indices": [],
            "revealed_y": [],
            "current_best": 0.0,
        }

        for round_idx in range(1, self.rounds + 1):
            # 1. Strategy selects batch of candidates from unselected pool
            batch = strategy.select_batch(
                pool=self.pool,
                unselected_indices=unselected_indices,
                batch_size=min(self.batch_size, len(unselected_indices)),
                round_idx=round_idx,
                history=state_dict,
                surrogate=surrogate,
            )

            if len(batch) == 0:
                logger.warning("Strategy returned empty batch at round %d", round_idx)
                break

            # Anti-leakage and validity checks
            for idx in batch:
                if idx not in unselected_indices:
                    raise RuntimeError(f"Candidate {idx} was already selected or invalid!")
                unselected_indices.remove(idx)

            # 2. Reveal ground truth expensive cell labels
            batch_cand_ids = [self.pool.candidate_ids[i] for i in batch]
            batch_y = [self.pool.reveal_expensive_score(i) for i in batch]

            round_new_hits = 0
            for idx, cand_id, y_val in zip(batch, batch_cand_ids, batch_y):
                current_best = max(current_best, y_val)
                hit = y_val >= self.pool.hit_threshold
                if hit:
                    round_new_hits += 1
                    cumulative_hits += 1

                history.selected_indices.append(idx)
                history.selected_candidate_ids.append(cand_id)
                history.revealed_y.append(y_val)
                history.cumulative_best_y.append(current_best)
                history.is_hit.append(hit)

            round_rec = RoundRecord(
                round_idx=round_idx,
                batch_indices=batch,
                batch_candidate_ids=batch_cand_ids,
                batch_revealed_y=batch_y,
                round_best_y=max(batch_y),
                cumulative_best_y=current_best,
                new_hits=round_new_hits,
                total_cumulative_hits=cumulative_hits,
            )
            history.round_records.append(round_rec)

            # Update state dictionary for next round
            state_dict["selected_indices"] = list(history.selected_indices)
            state_dict["revealed_y"] = list(history.revealed_y)
            state_dict["current_best"] = current_best

        return history
