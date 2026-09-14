"""Dynamic Attention Gating and Residual Blending.

Re-exports from residual_gate for backward compatibility.
"""

from __future__ import annotations

from .residual_gate import (
    DynamicAttentionGate,
    DynamicAttentionGateConfig,
    GatingDecision,
)

__all__ = [
    "DynamicAttentionGate",
    "DynamicAttentionGateConfig",
    "GatingDecision",
]
