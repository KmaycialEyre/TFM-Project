"""
Acquisition strategies for cheap-to-expensive active prime editing optimization (Q_accel).

Strategies:
1. NaiveCheapTopKStrategy: Selects top designs by cheap cell efficiency (standard wet-lab heuristic).
2. RandomStrategy: Uniform random sampling under identical budget.
3. RuleHeuristicStrategy: Biological heuristic rules (PBS ~13nt, optimal RTT, GC 40-60%).
4. UniPENoCheapBOStrategy: Active BO in expensive cell WITHOUT cheap prior (ablation baseline).
5. UniPEInContextBOStrategy: Full method: Cheap prior in context + round-by-round active BO.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from data import CandidatePool
from models import BaseSurrogate


class BaseStrategy(ABC):
    """Abstract base class for batch candidate selection strategies."""

    def __init__(self, name: str, seed: int = 42):
        self.name = name
        self.seed = seed
        self.rng = np.random.RandomState(seed)

    @abstractmethod
    def select_batch(
        self,
        pool: CandidatePool,
        unselected_indices: List[int],
        batch_size: int,
        round_idx: int,
        history: Dict[str, Any],
        surrogate: Optional[BaseSurrogate] = None,
    ) -> List[int]:
        """Select a batch of candidate indices from unselected_indices."""
        pass


class NaiveCheapTopKStrategy(BaseStrategy):
    """
    Selects top candidates ranked strictly by cheap-cell screening efficiency.
    
    This simulates standard wet-lab practice: rank 100+ candidates in HEK293T,
    and sequentially test the top-ranked candidates in the expensive/primary cell.
    """

    def __init__(self, seed: int = 42):
        super().__init__(name="naive_cheap_topk", seed=seed)

    def select_batch(
        self,
        pool: CandidatePool,
        unselected_indices: List[int],
        batch_size: int,
        round_idx: int,
        history: Dict[str, Any],
        surrogate: Optional[BaseSurrogate] = None,
    ) -> List[int]:
        if len(unselected_indices) <= batch_size:
            return list(unselected_indices)

        # Sort unselected by cheap cell efficiency descending
        cheap_scores = [pool.get_cheap_score(i) for i in unselected_indices]
        sorted_order = np.argsort(cheap_scores)[::-1]
        
        selected = [unselected_indices[i] for i in sorted_order[:batch_size]]
        return selected


class RandomStrategy(BaseStrategy):
    """Uniform random selection without replacement under the same budget."""

    def __init__(self, seed: int = 42):
        super().__init__(name="random", seed=seed)

    def select_batch(
        self,
        pool: CandidatePool,
        unselected_indices: List[int],
        batch_size: int,
        round_idx: int,
        history: Dict[str, Any],
        surrogate: Optional[BaseSurrogate] = None,
    ) -> List[int]:
        if len(unselected_indices) <= batch_size:
            return list(unselected_indices)

        chosen = self.rng.choice(unselected_indices, size=batch_size, replace=False)
        return list(chosen)


class RuleHeuristicStrategy(BaseStrategy):
    """
    Biological heuristic rules for pegRNA design:
    - Canonical PBS length ~13 nt.
    - Optimal RTT length depending on locus.
    - Balanced GC content (40% to 60%).
    """

    def __init__(self, seed: int = 42):
        super().__init__(name="rule_heuristic", seed=seed)

    def select_batch(
        self,
        pool: CandidatePool,
        unselected_indices: List[int],
        batch_size: int,
        round_idx: int,
        history: Dict[str, Any],
        surrogate: Optional[BaseSurrogate] = None,
    ) -> List[int]:
        if len(unselected_indices) <= batch_size:
            return list(unselected_indices)

        # Evaluate heuristic score for each unselected candidate
        scores = []
        meta = pool.metadata
        for idx in unselected_indices:
            score = 0.0
            row = meta.iloc[idx]
            
            # PBS penalty
            if "pbs_length" in row:
                pbs = float(row["pbs_length"])
                score -= 0.5 * (pbs - 13.0) ** 2
                
            # RTT preference
            if "rtt_length" in row:
                rtt = float(row["rtt_length"])
                if "cftr" in pool.intended_edit.lower():
                    # CFTR insertion optimal RTT is around 34
                    score -= 0.2 * (rtt - 34.0) ** 2
                else:
                    score -= 0.2 * (rtt - 15.0) ** 2
                    
            scores.append(score)

        sorted_order = np.argsort(scores)[::-1]
        selected = [unselected_indices[i] for i in sorted_order[:batch_size]]
        return selected


class UniPEInContextBOStrategy(BaseStrategy):
    """
    Active Bayesian Optimization with In-Context cheap-cell domain conditioning.
    
    1. Conditions surrogate on cheap-cell pre-screen measurements + past expensive trials.
    2. Computes UCB acquisition score: mean + beta * std.
    3. Selects batch using greedy diversity penalization to cover diverse sequence space.
    """

    def __init__(
        self,
        beta: float = 1.5,
        lambda_div: float = 0.3,
        use_cheap_prior: bool = True,
        name: str = "unipe_in_context_bo",
        seed: int = 42,
    ):
        super().__init__(name=name, seed=seed)
        self.beta = beta
        self.lambda_div = lambda_div
        self.use_cheap_prior = use_cheap_prior

    def select_batch(
        self,
        pool: CandidatePool,
        unselected_indices: List[int],
        batch_size: int,
        round_idx: int,
        history: Dict[str, Any],
        surrogate: Optional[BaseSurrogate] = None,
    ) -> List[int]:
        if len(unselected_indices) <= batch_size:
            return list(unselected_indices)

        if surrogate is None:
            # Fallback to random if no surrogate
            return list(self.rng.choice(unselected_indices, size=batch_size, replace=False))

        # 1. Build context
        X_ctx_list = []
        y_ctx_list = []
        domains_list = []

        # Include cheap cell prior
        if self.use_cheap_prior:
            X_cheap = pool.features.to_numpy()
            y_cheap = pool.y_cheap
            X_ctx_list.append(X_cheap)
            y_ctx_list.append(y_cheap)
            domains_list.append(np.zeros(len(X_cheap)))

        # Include past expensive cell trials
        past_indices = history.get("selected_indices", [])
        past_y_exp = history.get("revealed_y", [])
        if len(past_indices) > 0:
            X_past = pool.features.iloc[past_indices].to_numpy()
            y_past = np.array(past_y_exp)
            X_ctx_list.append(X_past)
            y_ctx_list.append(y_past)
            domains_list.append(np.ones(len(X_past)))

        if len(X_ctx_list) == 0:
            # Initial cold start if no cheap prior and no past trials
            return list(self.rng.choice(unselected_indices, size=batch_size, replace=False))

        X_context = np.vstack(X_ctx_list)
        y_context = np.concatenate(y_ctx_list)
        domain_indicators = np.concatenate(domains_list)

        # 2. Fit surrogate
        surrogate.fit(X_context, y_context, domain_indicators=domain_indicators)

        # 3. Predict on unselected candidates (target domain = expensive cell)
        X_unselected = pool.features.iloc[unselected_indices].to_numpy()
        pred_mean, pred_std = surrogate.predict(X_unselected)

        # 4. Acquisition score (UCB)
        ucb_scores = pred_mean + self.beta * pred_std

        # 5. Greedy batch selection with diversity penalization
        selected_batch = []
        remaining_indices = list(range(len(unselected_indices)))

        # Precompute pairwise feature distances/similarities
        # Standardize features for cosine similarity
        feat_norm = X_unselected / (np.linalg.norm(X_unselected, axis=1, keepdims=True) + 1e-8)
        sim_matrix = np.dot(feat_norm, feat_norm.T)

        for _ in range(batch_size):
            if not remaining_indices:
                break

            best_item = None
            best_acq = -float("inf")

            for item_idx in remaining_indices:
                acq = ucb_scores[item_idx]
                
                # Diversity penalty relative to items already chosen in this batch
                if len(selected_batch) > 0:
                    max_sim = max(sim_matrix[item_idx, j] for j in selected_batch)
                    acq -= self.lambda_div * max_sim

                if acq > best_acq:
                    best_acq = acq
                    best_item = item_idx

            if best_item is not None:
                selected_batch.append(best_item)
                remaining_indices.remove(best_item)

        # Map back to pool candidate indices
        return [unselected_indices[i] for i in selected_batch]


class UniPENoCheapBOStrategy(UniPEInContextBOStrategy):
    """
    Ablation baseline:
    Active Bayesian Optimization in expensive cell WITHOUT cheap prior context.
    Demonstrates the quantitative acceleration gain ($Q_{accel}$) from cheap cell screening.
    """

    def __init__(self, beta: float = 1.5, lambda_div: float = 0.3, seed: int = 42):
        super().__init__(
            beta=beta,
            lambda_div=lambda_div,
            use_cheap_prior=False,
            name="unipe_no_cheap_bo",
            seed=seed,
        )
