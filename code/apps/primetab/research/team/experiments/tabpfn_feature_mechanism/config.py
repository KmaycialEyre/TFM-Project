"""Configuration and path resolution for the isolated exploration."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


@dataclass(frozen=True)
class MechanismConfig:
    path: Path
    values: dict[str, Any]
    repo_root: Path
    experiment_root: Path

    @classmethod
    def load(cls, path: str | Path | None = None) -> MechanismConfig:
        selected = (
            Path(path).resolve()
            if path is not None
            else Path(__file__).resolve().parent / "configs" / "experiment.yaml"
        )
        with selected.open("r", encoding="utf-8") as handle:
            values = yaml.safe_load(handle)
        if not isinstance(values, dict):
            raise TypeError(f"experiment configuration must be a mapping: {selected}")
        root_value = Path(str(values["repo_root"]))
        repo_root = (
            root_value.resolve()
            if root_value.is_absolute()
            else (selected.parent / root_value).resolve()
        )
        experiment_root = Path(__file__).resolve().parent
        result = cls(
            path=selected,
            values=values,
            repo_root=repo_root,
            experiment_root=experiment_root,
        )
        result.validate()
        return result

    def resolve(self, value: str | Path) -> Path:
        candidate = Path(value)
        return candidate if candidate.is_absolute() else (self.repo_root / candidate).resolve()

    @property
    def run_root(self) -> Path:
        return self.resolve(self.values["runtime"]["run_root"])

    @property
    def report_root(self) -> Path:
        return self.resolve(self.values["runtime"]["report_root"])

    @property
    def upstream_experiment(self) -> Path:
        return self.resolve(self.values["upstream"]["experiment_dir"])

    @property
    def upstream_config(self) -> Path:
        return self.resolve(self.values["upstream"]["config_dir"])

    @property
    def upstream_run(self) -> Path:
        return self.resolve(self.values["upstream"]["run_root"])

    @property
    def group_config(self) -> Path:
        return self.experiment_root / "configs" / "feature_groups.yaml"

    def validate(self) -> None:
        if not self.repo_root.is_dir():
            raise FileNotFoundError(f"repository root is absent: {self.repo_root}")
        if not self.upstream_experiment.is_dir() or not self.upstream_config.is_dir():
            raise FileNotFoundError("the frozen upstream experiment is absent")
        devices = list(map(str, self.values["model"]["devices"]))
        if set(devices) - {"cuda:4", "cuda:5"} or not devices:
            raise ValueError(f"this exploration is restricted to cuda:4 and cuda:5: {devices}")
        if int(self.values["model"]["context_budget"]) != 1000:
            raise ValueError("the exploratory context budget must remain 1000")
        if float(self.values["model"]["maximum_scalar_drift"]) <= 0:
            raise ValueError("the scalar-inference audit tolerance must be positive")
        if int(self.values["perturbation"]["donor_repeats"]) < 1:
            raise ValueError("at least one matched-donor repeat is required")
