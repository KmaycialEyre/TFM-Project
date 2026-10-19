"""Factory and capability inventory for retrained pegRNA baselines."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pandas as pd

from .base import CapabilityReport, PegRNABaseline, check_capability
from .deepprime import DeepPrimeRegressor
from .oped import OPEDRegressor
from .pridict2 import PRIDICT2LibraryRegressor
from .settings import load_baseline_settings
from .tree_models import (
    DeepPrimeFeatureXGBoost,
    EasyPrimeRegressor,
    EPRIDICTRegressor,
    XGBoostEfficiencyRegressor,
)

TRAINABLE_BASELINES = (
    "deepprime",
    "oped",
    "pridict2_74bp",
    "easyprime",
    "xgboost_deepprime_features",
    "epridict_light",
    "epridict_full",
)

CAPABILITY_ONLY_BASELINES = (
    "pridict2_native",
    "optiprime",
)


def create_baseline(
    name: str,
    *,
    checkpoint: str | Path | None = None,
    device: str | None = None,
    config_path: str | Path | None = None,
    random_state: int = 42,
    **kwargs: Any,
) -> PegRNABaseline:
    key = name.strip().lower()
    if checkpoint is not None:
        if key == "deepprime":
            return DeepPrimeRegressor.load(checkpoint, device=device or "cuda:4")
        if key == "oped":
            return OPEDRegressor.load(
                checkpoint,
                device=device or "cuda:5",
                config_path=config_path,
            )
        if key == "pridict2_74bp":
            return PRIDICT2LibraryRegressor.load(checkpoint, device=device or "cuda:5")
        if key in {
            "easyprime",
            "xgboost_deepprime_features",
            "epridict_light",
            "epridict_full",
        }:
            return XGBoostEfficiencyRegressor.load(checkpoint, device=device)
    if key == "deepprime":
        return DeepPrimeRegressor(device=device or "cuda:4", random_state=random_state)
    if key == "oped":
        return OPEDRegressor(
            device=device or "cuda:5",
            config_path=config_path,
            random_state=random_state,
            **kwargs,
        )
    if key == "pridict2_74bp":
        return PRIDICT2LibraryRegressor(
            device=device or "cuda:5",
            random_state=random_state,
            **kwargs,
        )
    if key == "easyprime":
        return EasyPrimeRegressor(
            device=device or "cpu",
            random_state=random_state,
            **kwargs,
        )
    if key == "xgboost_deepprime_features":
        return DeepPrimeFeatureXGBoost(
            device=device or "cpu",
            random_state=random_state,
            **kwargs,
        )
    if key in {"epridict_light", "epridict_full"}:
        return EPRIDICTRegressor(
            profile=key.removeprefix("epridict_"),
            config_path=config_path,
            device=device or "cpu",
            random_state=random_state,
            **kwargs,
        )
    available = ", ".join((*TRAINABLE_BASELINES, *CAPABILITY_ONLY_BASELINES))
    raise ValueError(f"unknown pegRNA baseline {name!r}; available: {available}")


def preflight_all(
    frame: pd.DataFrame,
    *,
    operation: str = "train",
    config_path: str | Path | None = None,
) -> list[CapabilityReport]:
    reports: list[CapabilityReport] = []
    for name in TRAINABLE_BASELINES:
        model = create_baseline(name, config_path=config_path, device="cpu")
        reports.append(model.preflight(frame, operation=operation))
    reports.extend(
        (
            native_pridict2_report(frame, operation=operation, config_path=config_path),
            optiprime_report(frame, operation=operation, config_path=config_path),
        )
    )
    return reports


def native_pridict2_report(
    frame: pd.DataFrame,
    *,
    operation: str,
    config_path: str | Path | None,
) -> CapabilityReport:
    settings = load_baseline_settings("pridict2", config_path)
    source = settings.source_dir
    script = settings.source_path("entrypoint")
    required = ("edit_sequence_with_100bp_flanks",)
    reasons: tuple[str, ...] = ()
    if operation == "train":
        reasons = (
            "native PRIDICT2 retraining additionally needs its labeled candidate-level tensor partition",
        )
    return check_capability(
        baseline="pridict2_native_retrained",
        operation=operation,
        frame=frame,
        required_columns=required,
        resources=(source, script),
        reasons=reasons,
        warnings=(
            "use pridict2_74bp for the explicitly labeled 74-bp adaptation",
        ),
        metadata={
            "source_commit": settings.values.get("commit"),
            "uses_published_weights": False,
        },
    )


def optiprime_report(
    frame: pd.DataFrame,
    *,
    operation: str,
    config_path: str | Path | None,
) -> CapabilityReport:
    del frame
    settings = load_baseline_settings("optiprime", config_path)
    return check_capability(
        baseline="optiprime",
        operation=operation,
        frame=None,
        reasons=(
            "no public training code or model specification is available in the configured source",
        ),
        metadata={
            "status": settings.values.get("status"),
            "uses_published_weights": False,
        },
    )
