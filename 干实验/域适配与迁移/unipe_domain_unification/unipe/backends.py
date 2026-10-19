from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from sklearn.linear_model import Ridge

from .constants import BACKEND_ENGINEERING, BACKEND_TABPFN3, BACKEND_UNAVAILABLE


class BackendUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class BackendSpec:
    name: str
    cls: str
    scientific_class: str
    notes: str


def resolve_backend(name: str) -> BackendSpec:
    key = str(name).lower()
    if key in {"extratrees", "extra_trees", "et"}:
        return BackendSpec(
            name="extratrees",
            cls="sklearn.ensemble.ExtraTreesRegressor",
            scientific_class=BACKEND_ENGINEERING,
            notes="Local engineering surrogate. Never report as TabPFN3.",
        )
    if key in {"ridge", "linear"}:
        return BackendSpec(
            name="ridge",
            cls="sklearn.linear_model.Ridge",
            scientific_class=BACKEND_ENGINEERING,
            notes="Local engineering surrogate. Never report as TabPFN3.",
        )
    if key in {"tabpfn3", "tabpfn"}:
        return BackendSpec(
            name="tabpfn3",
            cls="tabpfn.TabPFNRegressor",
            scientific_class=BACKEND_TABPFN3,
            notes="Only if a real TabPFN model loads. No mock, no constant uncertainty.",
        )
    raise ValueError(f"unknown backend: {name}")


class FittedBackend:
    def __init__(self, spec: BackendSpec, model: Any, uncertainty: str):
        self.spec = spec
        self.model = model
        self.uncertainty = uncertainty

    def predict(self, x: np.ndarray) -> np.ndarray:
        if len(x) == 0:
            return np.empty(0, dtype=float)
        pred = np.asarray(self.model.predict(np.asarray(x, dtype=float)), dtype=float)
        return pred.reshape(-1)

    def predict_with_uncertainty(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray | None]:
        mean = self.predict(x)
        if self.uncertainty == "none":
            return mean, None
        if self.uncertainty == "tree_std" and hasattr(self.model, "estimators_"):
            tree_preds = np.stack([est.predict(np.asarray(x, dtype=float)) for est in self.model.estimators_], axis=0)
            return mean, np.std(tree_preds, axis=0)
        return mean, None


def fit_backend(
    name: str,
    x: np.ndarray,
    y: np.ndarray,
    *,
    seed: int = 42,
    allow_tabpfn: bool = False,
) -> FittedBackend:
    spec = resolve_backend(name)
    xx = np.asarray(x, dtype=float)
    yy = np.asarray(y, dtype=float)
    if len(xx) == 0:
        raise ValueError("cannot fit backend on empty context")
    if spec.scientific_class == BACKEND_TABPFN3:
        if not allow_tabpfn:
            raise BackendUnavailable(
                "TabPFN3 was requested but allow_tabpfn is false. "
                "Do not substitute ExtraTrees silently."
            )
        try:
            from tabpfn import TabPFNRegressor
        except Exception as exc:  # pragma: no cover - environment dependent
            raise BackendUnavailable(f"TabPFN3 import failed: {exc}") from exc
        model = TabPFNRegressor(random_state=int(seed), n_estimators=1)
        model.fit(xx, yy)
        return FittedBackend(spec, model, uncertainty="model")
    if spec.name == "ridge":
        model = Ridge(alpha=1.0)
        model.fit(xx, yy)
        return FittedBackend(spec, model, uncertainty="none")
    model = ExtraTreesRegressor(
        n_estimators=64,
        min_samples_leaf=1,
        random_state=int(seed),
        n_jobs=1,
    )
    model.fit(xx, yy)
    return FittedBackend(spec, model, uncertainty="tree_std")


def constant_uncertainty_is_forbidden(std: np.ndarray | None) -> None:
    if std is None:
        return
    if len(std) and np.nanstd(std) == 0.0 and np.all(np.isfinite(std)):
        raise ValueError("constant uncertainty cannot be treated as a calibrated predictive interval")
