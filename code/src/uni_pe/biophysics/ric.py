"""Rank Inversion Condition (RIC) for Prime Editing across mismatch repair (MMR) contexts.

Mathematical Formulation:
Let r = k_{rep, e} / k_{rep, u} be the production commitment ratio.
Let lambda = k_{MMR} / k_{rep, e} be the MMR burden ratio.

Given eta_A(d_i) > eta_A(d_j) in MMR-deficient cells (HEK293T),
a rank inversion eta_B(d_i) < eta_B(d_j) occurs in MMR-proficient cells (HeLa/16HBE)
if and only if:
    lambda_i - lambda_j > (1 / r_j) - (1 / r_i)
"""

from __future__ import annotations

from dataclasses import dataclass
import numpy as np


@dataclass(frozen=True)
class RankInversionDecision:
    """Decision audit for pair-wise Rank Inversion Condition."""

    design_i_id: str
    design_j_id: str
    source_rank_order: str  # e.g., "i > j"
    lambda_i: float
    lambda_j: float
    r_i: float
    r_j: float
    mmr_delta: float  # lambda_i - lambda_j
    production_delta: float  # (1 / r_j) - (1 / r_i)
    is_rank_inverted: bool
    ric_margin: float  # mmr_delta - production_delta


def evaluate_rank_inversion_condition(
    design_i_id: str,
    design_j_id: str,
    lambda_i: float,
    lambda_j: float,
    r_i: float,
    r_j: float,
    eta_A_i: float | None = None,
    eta_A_j: float | None = None,
) -> RankInversionDecision:
    """Evaluates the analytical Rank Inversion Condition (RIC) for a pair of pegRNAs."""
    if r_i <= 0.0 or r_j <= 0.0:
        raise ValueError("Production commitment ratios (r_i, r_j) must be strictly positive")

    mmr_delta = float(lambda_i - lambda_j)
    production_delta = float((1.0 / r_j) - (1.0 / r_i))
    ric_margin = mmr_delta - production_delta
    is_inverted = ric_margin > 0.0

    source_order = "i > j"
    if eta_A_i is not None and eta_A_j is not None:
        if eta_A_i < eta_A_j:
            source_order = "j > i"

    return RankInversionDecision(
        design_i_id=design_i_id,
        design_j_id=design_j_id,
        source_rank_order=source_order,
        lambda_i=float(lambda_i),
        lambda_j=float(lambda_j),
        r_i=float(r_i),
        r_j=float(r_j),
        mmr_delta=mmr_delta,
        production_delta=production_delta,
        is_rank_inverted=is_inverted,
        ric_margin=ric_margin,
    )
