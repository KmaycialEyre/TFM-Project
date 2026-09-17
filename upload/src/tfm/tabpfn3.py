"""Local-weight TabPFN v3 regressor with explicit V100 placement."""

from __future__ import annotations

import gc
from pathlib import Path
from typing import Any

import numpy as np
import torch


class TabPFN3Regressor:
    def __init__(
        self,
        *,
        model_path: str | Path,
        device: str,
        n_estimators: int,
        random_state: int,
        context_budget: int = 8023,
        auto_scale_n_estimators: bool = False,
        fit_mode: str = "fit_with_cache",
        memory_saving_mode: Any = "auto",
        inference_precision: Any = "auto",
    ) -> None:
        selected = torch.device(device)
        if selected.type != "cuda" or selected.index is None or selected.index < 0:
            raise ValueError(
                f"TabPFN requires an explicit visible CUDA device, found {device}"
            )
        self.model_path = Path(model_path)
        self.context_budget = int(context_budget)
        if self.context_budget < 2:
            raise ValueError("TabPFN context budget must be at least 2")
        if not self.model_path.is_file():
            raise FileNotFoundError(f"TabPFN v3 regressor weight is absent: {self.model_path}")
        from tabpfn import TabPFNRegressor

        self.estimator = TabPFNRegressor(
            model_path=self.model_path,
            device=device,
            n_estimators=int(n_estimators),
            auto_scale_n_estimators=bool(auto_scale_n_estimators),
            random_state=int(random_state),
            show_progress_bar=False,
            fit_mode=fit_mode,
            memory_saving_mode=memory_saving_mode,
            inference_precision=inference_precision,
            keep_cache_on_device=True,
        )

    def fit(self, features: np.ndarray, labels: np.ndarray) -> TabPFN3Regressor:
        x = np.asarray(features, dtype=np.float32)
        y = np.asarray(labels, dtype=np.float32).reshape(-1)
        if x.shape != (len(y), x.shape[1]) or len(x) != self.context_budget:
            raise ValueError(
                f"TabPFN context must have {self.context_budget} aligned rows, "
                f"found {x.shape}/{y.shape}"
            )
        if not np.isfinite(x).all() or not np.isfinite(y).all():
            raise ValueError("TabPFN context contains non-finite values")
        self.estimator.fit(x, y)
        return self

    def predict(self, features: np.ndarray) -> np.ndarray:
        values = np.asarray(features, dtype=np.float32)
        prediction = np.asarray(self.estimator.predict(values), dtype=np.float32).reshape(-1)
        if len(prediction) != len(values) or not np.isfinite(prediction).all():
            raise FloatingPointError("TabPFN returned invalid predictions")
        return prediction

    def release(self) -> None:
        del self.estimator
        gc.collect()
        torch.cuda.empty_cache()
