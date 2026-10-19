"""In-silico active learning and Bayesian optimization replay engine."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
from .acquisition import mechanism_conditioned_acquisition
from .surrogates import BaseSurrogateModel, ExtraTreesSurrogate


@dataclass
class OptimizationState:
    """State tracker for active learning iterations."""

    round_idx: int = 0
    observed_indices: list[int] = field(default_factory=list)
    observed_values: list[float] = field(default_factory=list)
    best_value: float = -float("inf")
    history_log: list[dict[str, Any]] = field(default_factory=list)

    def assert_disjointness(self, unobserved_indices: list[int]) -> None:
        """Fail-closed assertion ensuring observed pool never overlaps with candidate pool."""
        obs_set = set(self.observed_indices)
        assert obs_set.isdisjoint(unobserved_indices), "Leakage detected: Candidate pool overlaps observed set!"


class InSilicoBOReplay:
    """Simulates active learning optimization rounds on historical or candidate pools."""

    def __init__(
        self,
        X_pool: np.ndarray,
        y_pool: np.ndarray,
        candidate_ids: list[str],
        batch_size: int = 4,
        max_rounds: int = 5,
        surrogate: BaseSurrogateModel | None = None,
    ):
        self.X_pool = X_pool
        self.y_pool = y_pool
        self.candidate_ids = candidate_ids
        self.batch_size = batch_size
        self.max_rounds = max_rounds
        self.surrogate = surrogate or ExtraTreesSurrogate()
        self.state = OptimizationState()

    def step(self, chosen_indices: list[int]) -> dict[str, Any]:
        """Executes one active acquisition step."""
        for idx in chosen_indices:
            val = float(self.y_pool[idx])
            self.state.observed_indices.append(idx)
            self.state.observed_values.append(val)
            if val > self.state.best_value:
                self.state.best_value = val

        self.state.round_idx += 1
        round_info = {
            "round": self.state.round_idx,
            "chosen_indices": chosen_indices,
            "best_value": self.state.best_value,
            "n_observed": len(self.state.observed_indices),
        }
        self.state.history_log.append(round_info)
        return round_info

    def run_replay(
        self,
        initial_indices: list[int],
        p_trap: float = 0.0,
    ) -> OptimizationState:
        """Executes full multi-round active learning replay."""
        # Round 0: initialize with initial indices
        self.step(initial_indices)

        while self.state.round_idx < self.max_rounds:
            unobserved = [i for i in range(len(self.X_pool)) if i not in self.state.observed_indices]
            if not unobserved:
                break
            self.state.assert_disjointness(unobserved)

            # Fit surrogate on observed set
            X_obs = self.X_pool[self.state.observed_indices]
            y_obs = np.array(self.state.observed_values)
            self.surrogate.fit(X_obs, y_obs)

            # Predict on unobserved candidate pool
            X_cand = self.X_pool[unobserved]
            preds = self.surrogate.predict_with_uncertainty(X_cand)

            # Diversity bonus (distance to closest observed point)
            dists = np.min(np.linalg.norm(X_cand[:, None, :] - X_obs[None, :, :], axis=2), axis=1)
            dists_norm = dists / (np.max(dists) + 1e-8)

            cheap_prior_probs = np.zeros(len(unobserved))
            surrogate_gap = np.zeros(len(unobserved))
            is_cheap_champ = np.zeros(len(unobserved), dtype=bool)

            scores = mechanism_conditioned_acquisition(
                mu=preds.mean,
                sigma=preds.uncertainty,
                diversity_bonus=dists_norm,
                cheap_prior_probs=cheap_prior_probs,
                surrogate_gap=surrogate_gap,
                is_cheap_champion=is_cheap_champ,
                cheap_champion_observed_count=0,
                p_trap=p_trap,
            )

            # Select top batch_size candidates
            top_k_rel = np.argsort(-scores)[: min(self.batch_size, len(unobserved))]
            selected = [unobserved[i] for i in top_k_rel]
            self.step(selected)

        return self.state
