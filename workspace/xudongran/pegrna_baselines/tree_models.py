"""Trainable tree baselines matching EasyPrime/ePRIDICT model families."""

from __future__ import annotations

import json
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from xgboost import XGBRegressor

from .base import CapabilityReport, PegRNABaseline, check_capability
from .schema import DEEPPRIME_FEATURES, LABEL_COLUMN
from .settings import load_baseline_settings

EASYPRIME_FEATURES = (
    "0",
    "1",
    "2",
    "3",
    "4",
    "5",
    "6",
    "7",
    "8",
    "9",
    "cas9_score",
    "RTT_GC",
    "RTT_length",
    "PBS_GC",
    "PBS_length",
    "N_subsitution",
    "N_deletion",
    "N_insertions",
    "Target_pos",
    "Target_end_flank",
    "dPAM",
)


class XGBoostEfficiencyRegressor(PegRNABaseline):
    """Reusable XGBoost regression implementation with explicit feature identity."""

    supports_training = True

    def __init__(
        self,
        *,
        name: str,
        feature_columns: Sequence[str],
        random_state: int = 42,
        device: str = "cpu",
        model_parameters: dict[str, Any] | None = None,
    ) -> None:
        self.name = name
        self.feature_columns = tuple(feature_columns)
        self.random_state = int(random_state)
        self.device = device
        defaults: dict[str, Any] = {
            "n_estimators": 600,
            "max_depth": 8,
            "learning_rate": 0.03,
            "subsample": 0.9,
            "colsample_bytree": 0.8,
            "reg_alpha": 0.1,
            "reg_lambda": 1.0,
            "objective": "reg:squarederror",
            "n_jobs": 8,
            "random_state": self.random_state,
            "device": self.device,
        }
        if model_parameters:
            defaults.update(model_parameters)
        self.model_parameters = defaults
        self.model = XGBRegressor(**defaults)
        self.is_fitted = False

    def preflight(self, frame: pd.DataFrame, *, operation: str = "predict") -> CapabilityReport:
        required = self.feature_columns
        if operation == "train":
            required = (*required, LABEL_COLUMN)
        return check_capability(
            baseline=self.name,
            operation=operation,
            frame=frame,
            required_columns=required,
            reasons=("model has not been trained or loaded",)
            if operation == "predict" and not self.is_fitted
            else (),
            metadata={
                "feature_columns": list(self.feature_columns),
                "device": self.device,
                "uses_published_weights": False,
            },
        )

    def fit(
        self,
        frame: pd.DataFrame,
        y: Any | None = None,
        *,
        validation: pd.DataFrame | None = None,
        validation_y: Any | None = None,
    ) -> XGBoostEfficiencyRegressor:
        self.preflight(frame, operation="train").require_ready()
        train_x = _feature_matrix(frame, self.feature_columns)
        train_y = _labels(frame, y)
        fit_kwargs: dict[str, Any] = {}
        if validation is not None:
            check_capability(
                baseline=self.name,
                operation="validate",
                frame=validation,
                required_columns=self.feature_columns,
            ).require_ready()
            fit_kwargs["eval_set"] = [
                (
                    _feature_matrix(validation, self.feature_columns),
                    _labels(validation, validation_y),
                )
            ]
            fit_kwargs["verbose"] = False
        self.model.fit(train_x, train_y, **fit_kwargs)
        self.is_fitted = True
        return self

    def predict(self, frame: pd.DataFrame, **kwargs: Any) -> np.ndarray:
        del kwargs
        self.preflight(frame).require_ready()
        prediction = self.model.predict(_feature_matrix(frame, self.feature_columns))
        return np.asarray(prediction, dtype=np.float64)

    def save(self, path: str | Path) -> None:
        if not self.is_fitted:
            raise RuntimeError("train the XGBoost regressor before saving")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.model.save_model(path)
        metadata = {
            "format": "xudongran.xgboost_efficiency.v1",
            "name": self.name,
            "feature_columns": list(self.feature_columns),
            "random_state": self.random_state,
            "device": self.device,
            "model_parameters": self.model_parameters,
            "uses_published_weights": False,
        }
        _metadata_path(path).write_text(
            json.dumps(metadata, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )

    @classmethod
    def load(cls, path: str | Path, *, device: str | None = None) -> XGBoostEfficiencyRegressor:
        path = Path(path)
        metadata = json.loads(_metadata_path(path).read_text(encoding="utf-8"))
        if metadata.get("format") != "xudongran.xgboost_efficiency.v1":
            raise ValueError(f"unsupported XGBoost checkpoint metadata: {path}")
        selected_device = metadata["device"] if device is None else device
        instance = cls(
            name=metadata["name"],
            feature_columns=metadata["feature_columns"],
            random_state=int(metadata["random_state"]),
            device=selected_device,
            model_parameters={**metadata["model_parameters"], "device": selected_device},
        )
        instance.model.load_model(path)
        instance.is_fitted = True
        return instance


class EasyPrimeRegressor(XGBoostEfficiencyRegressor):
    """Retrained EasyPrime XGBoost model using the publication's 21 inputs."""

    def __init__(
        self,
        *,
        random_state: int = 42,
        device: str = "cpu",
        model_parameters: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            name="easyprime_retrained",
            feature_columns=EASYPRIME_FEATURES,
            random_state=random_state,
            device=device,
            model_parameters=model_parameters,
        )


class DeepPrimeFeatureXGBoost(XGBoostEfficiencyRegressor):
    """Tree control trained on the same 24 numeric inputs as DeepPrime."""

    def __init__(
        self,
        *,
        random_state: int = 42,
        device: str = "cpu",
        model_parameters: dict[str, Any] | None = None,
    ) -> None:
        super().__init__(
            name="xgboost_deepprime_features",
            feature_columns=DEEPPRIME_FEATURES,
            random_state=random_state,
            device=device,
            model_parameters=model_parameters,
        )


class EPRIDICTRegressor(XGBoostEfficiencyRegressor):
    """Retrained ePRIDICT tree model; requires extracted chromatin features."""

    def __init__(
        self,
        *,
        profile: str = "light",
        config_path: str | Path | None = None,
        random_state: int = 42,
        device: str = "cpu",
        model_parameters: dict[str, Any] | None = None,
    ) -> None:
        if profile not in {"light", "full"}:
            raise ValueError("ePRIDICT profile must be 'light' or 'full'")
        settings = load_baseline_settings("epridict", config_path)
        key = "light_feature_names" if profile == "light" else "full_feature_names"
        feature_path = settings.source_path(key)
        if not feature_path.is_file():
            raise FileNotFoundError(f"ePRIDICT feature definition not found: {feature_path}")
        features = tuple(
            line.strip()
            for line in feature_path.read_text(encoding="utf-8").splitlines()
            if line.strip()
        )
        self.profile = profile
        self.settings = settings
        super().__init__(
            name=f"epridict_{profile}_retrained",
            feature_columns=features,
            random_state=random_state,
            device=device,
            model_parameters=model_parameters,
        )


def extract_epridict_features(
    frame: pd.DataFrame,
    *,
    feature_columns: Sequence[str],
    bigwig_dir: str | Path,
) -> pd.DataFrame:
    """Extract the exact window means used by ePRIDICT from hg38 locations."""

    try:
        import pyBigWig
    except ImportError as exc:
        raise RuntimeError("pyBigWig is required to extract ePRIDICT features") from exc
    required = ("chromosome", "position_hg38")
    missing = [column for column in required if column not in frame]
    if missing:
        raise ValueError(f"ePRIDICT coordinate columns are missing: {missing}")
    bigwig_dir = Path(bigwig_dir)
    result = frame.copy()
    handles: dict[str, Any] = {}
    try:
        for feature in feature_columns:
            parts = feature.split("_")
            if len(parts) < 3:
                raise ValueError(f"invalid ePRIDICT feature name: {feature}")
            filename = f"{parts[1]}.bigWig"
            window = int(parts[-1])
            path = bigwig_dir / filename
            if not path.is_file():
                raise FileNotFoundError(f"ePRIDICT chromatin track not found: {path}")
            handle = handles.setdefault(filename, pyBigWig.open(str(path)))
            values: list[float] = []
            for chromosome, position in zip(result["chromosome"], result["position_hg38"]):
                center = int(position)
                region = handle.values(str(chromosome), center - window, center + window)
                value = float(np.nanmean(np.asarray(region, dtype=np.float64)))
                values.append(value)
            result[feature] = values
    finally:
        for handle in handles.values():
            handle.close()
    return result


def _feature_matrix(frame: pd.DataFrame, columns: Sequence[str]) -> pd.DataFrame:
    matrix = frame.loc[:, list(columns)].apply(pd.to_numeric, errors="coerce")
    if matrix.isna().any().any() or not np.isfinite(matrix.to_numpy()).all():
        bad = matrix.columns[matrix.isna().any()].tolist()
        raise ValueError(f"tree baseline features contain missing/non-finite values: {bad}")
    return matrix


def _labels(frame: pd.DataFrame, y: Any | None) -> np.ndarray:
    values = frame[LABEL_COLUMN].to_numpy(dtype=np.float64) if y is None else np.asarray(y, dtype=np.float64)
    values = values.reshape(-1)
    if len(values) != len(frame):
        raise ValueError(f"label rows differ from frame rows: {len(values)} != {len(frame)}")
    if not np.isfinite(values).all():
        raise ValueError("efficiency labels contain NaN or infinity")
    return values


def _metadata_path(path: Path) -> Path:
    return path.with_name(path.name + ".meta.json")
