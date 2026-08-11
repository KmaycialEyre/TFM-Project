"""Shared contracts for pegRNA efficiency baselines."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

import pandas as pd


class BaselineUnavailableError(RuntimeError):
    """Raised when a baseline cannot run with the configured resources or input."""


@dataclass(frozen=True)
class CapabilityReport:
    """Machine-readable explanation of whether one operation can be executed."""

    baseline: str
    operation: str
    ready: bool
    required_columns: tuple[str, ...] = ()
    missing_columns: tuple[str, ...] = ()
    missing_resources: tuple[str, ...] = ()
    reasons: tuple[str, ...] = ()
    warnings: tuple[str, ...] = ()
    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def require_ready(self) -> None:
        if self.ready:
            return
        details = [*self.reasons]
        if self.missing_columns:
            details.append(f"missing columns: {', '.join(self.missing_columns)}")
        if self.missing_resources:
            details.append(f"missing resources: {', '.join(self.missing_resources)}")
        suffix = "; ".join(details) or "capability check failed"
        raise BaselineUnavailableError(f"{self.baseline} {self.operation}: {suffix}")


def check_capability(
    *,
    baseline: str,
    operation: str,
    frame: pd.DataFrame | None,
    required_columns: tuple[str, ...] = (),
    resources: tuple[Path, ...] = (),
    reasons: tuple[str, ...] = (),
    warnings: tuple[str, ...] = (),
    metadata: dict[str, Any] | None = None,
) -> CapabilityReport:
    columns = set() if frame is None else set(frame.columns)
    missing_columns = tuple(column for column in required_columns if column not in columns)
    missing_resources = tuple(str(path) for path in resources if not path.exists())
    ready = not missing_columns and not missing_resources and not reasons
    return CapabilityReport(
        baseline=baseline,
        operation=operation,
        ready=ready,
        required_columns=required_columns,
        missing_columns=missing_columns,
        missing_resources=missing_resources,
        reasons=reasons,
        warnings=warnings,
        metadata={} if metadata is None else metadata,
    )


class PegRNABaseline(ABC):
    """Pointwise regression interface for locally retrained baselines."""

    name: str
    supports_training: bool = False

    @abstractmethod
    def preflight(self, frame: pd.DataFrame, *, operation: str = "predict") -> CapabilityReport:
        """Inspect inputs and local resources without loading a large model."""

    def fit(self, frame: pd.DataFrame, y: Any | None = None, **kwargs: Any) -> PegRNABaseline:
        del frame, y, kwargs
        raise BaselineUnavailableError(f"{self.name} does not support local training")

    @abstractmethod
    def predict(self, frame: pd.DataFrame, **kwargs: Any) -> Any:
        """Predict pegRNA editing efficiency for canonical rows."""

    def save(self, path: str | Path) -> None:
        del path
        raise BaselineUnavailableError(f"{self.name} does not create trainable checkpoints")
