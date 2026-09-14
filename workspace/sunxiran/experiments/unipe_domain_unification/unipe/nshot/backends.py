from __future__ import annotations

import hashlib
import os
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.linear_model import LinearRegression, Ridge

from ..constants import BACKEND_ENGINEERING, BACKEND_TABPFN3, BACKEND_UNAVAILABLE


DEFAULT_TABPFN_CKPT = Path("/Users/sunxiran/Library/Caches/tabpfn/tabpfn-v3-regressor-v3_default.ckpt")


class BackendUnavailable(RuntimeError):
    pass


@dataclass(frozen=True)
class BackendIdentity:
    name: str
    scientific_class: str
    version: str
    device: str
    model_path: str | None
    n_estimators: int | None
    notes: str

    def as_dict(self) -> dict[str, Any]:
        return asdict(self)


def _array_digest(*arrays: np.ndarray) -> str:
    hasher = hashlib.sha256()
    for array in arrays:
        values = np.asarray(array)
        hasher.update(str(values.shape).encode())
        hasher.update(str(values.dtype).encode())
        hasher.update(np.ascontiguousarray(values).tobytes())
    return hasher.hexdigest()


def probe_tabpfn(
    *,
    model_path: str | Path = DEFAULT_TABPFN_CKPT,
    device: str = "cpu",
    allow_download: bool = False,
) -> dict[str, Any]:
    path = Path(model_path)
    report: dict[str, Any] = {
        "requested_device": device,
        "model_path": str(path),
        "ckpt_exists": path.is_file(),
        "ckpt_bytes": int(path.stat().st_size) if path.is_file() else 0,
        "allow_download": bool(allow_download),
        "hf_hub_offline": os.environ.get("HF_HUB_OFFLINE"),
        "available": False,
        "error": None,
        "scientific_class": BACKEND_TABPFN3,
    }
    if not allow_download:
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    if not path.is_file():
        report["error"] = "cached TabPFN regressor checkpoint is absent"
        return report
    try:
        import tabpfn
        import torch
        from tabpfn import TabPFNRegressor

        report["tabpfn_version"] = tabpfn.__version__
        report["torch_version"] = torch.__version__
        report["mps_available"] = bool(torch.backends.mps.is_available())
        report["cuda_available"] = bool(torch.cuda.is_available())
        rng = np.random.default_rng(0)
        x = rng.normal(size=(12, 3)).astype(np.float32)
        y = rng.normal(size=12).astype(np.float32)
        q = rng.normal(size=(3, 3)).astype(np.float32)
        model = TabPFNRegressor(
            model_path=str(path),
            device=device,
            n_estimators=1,
            auto_scale_n_estimators=False,
            random_state=0,
            ignore_pretraining_limits=True,
            n_preprocessing_jobs=1,
            show_progress_bar=False,
        )
        model.fit(x, y)
        pred = np.asarray(model.predict(q), dtype=float)
        report["available"] = bool(np.isfinite(pred).all())
        report["smoke_pred_finite"] = report["available"]
    except Exception as exc:  # noqa: BLE001 - probe must never raise
        report["error"] = f"{type(exc).__name__}: {exc}"
        report["available"] = False
    return report


class Predictor:
    def __init__(
        self,
        *,
        backend: str,
        seed: int,
        allow_tabpfn: bool,
        tabpfn_device: str = "cpu",
        model_path: str | Path = DEFAULT_TABPFN_CKPT,
        n_estimators: int = 1,
    ):
        self.backend = str(backend)
        self.seed = int(seed)
        self.allow_tabpfn = bool(allow_tabpfn)
        self.tabpfn_device = tabpfn_device
        self.model_path = Path(model_path)
        self.n_estimators = int(n_estimators)
        self._cache: dict[str, np.ndarray] = {}
        self.identity = self._identity()

    def _identity(self) -> BackendIdentity:
        if self.backend in {"ridge", "extratrees"}:
            return BackendIdentity(
                name=self.backend,
                scientific_class=BACKEND_ENGINEERING,
                version="sklearn",
                device="cpu",
                model_path=None,
                n_estimators=None,
                notes="Engineering apparatus or labeled control. Not a TabPFN answer.",
            )
        if self.backend in {"tabpfn3", "tabpfn"}:
            if not self.allow_tabpfn:
                raise BackendUnavailable("TabPFN requested but allow_tabpfn is false; no silent fallback")
            return BackendIdentity(
                name="tabpfn3",
                scientific_class=BACKEND_TABPFN3,
                version="probe_pending",
                device=self.tabpfn_device,
                model_path=str(self.model_path),
                n_estimators=self.n_estimators,
                notes="Official TabPFNRegressor. Old CUDA wrappers are not used.",
            )
        raise ValueError(self.backend)

    def _fit_predict(self, x: np.ndarray, y: np.ndarray, query: np.ndarray, categorical_index: int | None) -> np.ndarray:
        xx = np.asarray(x, dtype=float)
        yy = np.asarray(y, dtype=float)
        qq = np.asarray(query, dtype=float)
        if self.backend == "ridge":
            model = Ridge(alpha=1.0)
            model.fit(xx, yy)
            return np.asarray(model.predict(qq), dtype=float)
        if self.backend == "extratrees":
            from sklearn.ensemble import ExtraTreesRegressor

            model = ExtraTreesRegressor(n_estimators=32, random_state=self.seed, n_jobs=1)
            model.fit(xx, yy)
            return np.asarray(model.predict(qq), dtype=float)
        if not self.allow_tabpfn:
            raise BackendUnavailable("TabPFN not allowed")
        from tabpfn import TabPFNRegressor

        if not self.model_path.is_file():
            raise BackendUnavailable(f"missing checkpoint {self.model_path}")
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
        kwargs: dict[str, Any] = {
            "model_path": str(self.model_path),
            "device": self.tabpfn_device,
            "n_estimators": self.n_estimators,
            "auto_scale_n_estimators": False,
            "random_state": self.seed,
            "ignore_pretraining_limits": True,
            "n_preprocessing_jobs": 1,
            "show_progress_bar": False,
        }
        if categorical_index is not None:
            kwargs["categorical_features_indices"] = [int(categorical_index)]
        model = TabPFNRegressor(**kwargs)
        model.fit(xx, yy)
        self.identity = BackendIdentity(
            name="tabpfn3",
            scientific_class=BACKEND_TABPFN3,
            version=__import__("tabpfn").__version__,
            device=self.tabpfn_device,
            model_path=str(self.model_path),
            n_estimators=self.n_estimators,
            notes="Official TabPFNRegressor local checkpoint. No ExtraTrees fallback.",
        )
        return np.asarray(model.predict(qq), dtype=float)

    def fit_predict(
        self,
        x: np.ndarray,
        y: np.ndarray,
        query: np.ndarray,
        *,
        cache_parts: tuple[Any, ...] = (),
        categorical_index: int | None = None,
    ) -> np.ndarray:
        key = _array_digest(x, y, query) + "|" + repr((self.backend, self.seed, cache_parts, categorical_index))
        if key in self._cache:
            return self._cache[key].copy()
        pred = self._fit_predict(x, y, query, categorical_index)
        self._cache[key] = pred
        return pred.copy()

    def cache_size(self) -> int:
        return len(self._cache)


def affine_on_shots(source_pred_shot: np.ndarray, shot_y: np.ndarray, source_pred_query: np.ndarray) -> np.ndarray:
    pred = np.asarray(source_pred_shot, dtype=float).reshape(-1, 1)
    truth = np.asarray(shot_y, dtype=float)
    if len(truth) < 2 or not np.isfinite(pred).all():
        return np.asarray(source_pred_query, dtype=float)
    model = LinearRegression()
    model.fit(pred, truth)
    return model.predict(np.asarray(source_pred_query, dtype=float).reshape(-1, 1)).reshape(-1)
