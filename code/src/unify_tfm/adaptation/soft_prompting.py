"""Continuous Soft Domain Prompting and Adaptive Wasserstein Scaling.

Re-exports from soft_domain_prompt for backward compatibility.
"""

from __future__ import annotations

from .soft_domain_prompt import (
    ContinuousSoftPrompt,
    SoftPromptConfig,
    SoftPromptFrame,
    compute_mmd,
    inject_soft_domain_prompt,
)

__all__ = [
    "ContinuousSoftPrompt",
    "SoftPromptConfig",
    "SoftPromptFrame",
    "compute_mmd",
    "inject_soft_domain_prompt",
]
