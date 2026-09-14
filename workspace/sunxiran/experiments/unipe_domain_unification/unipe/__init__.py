"""UniPE domain-unification experiment package.

This package is an adapter-style workspace experiment. It does not modify
mature pipelines. ExtraTrees / Ridge results are engineering checks, never
TabPFN3 or formal biological TFM claims.
"""

from .constants import BACKEND_ENGINEERING, SEALED_CELL_LINES

__all__ = ["BACKEND_ENGINEERING", "SEALED_CELL_LINES"]
