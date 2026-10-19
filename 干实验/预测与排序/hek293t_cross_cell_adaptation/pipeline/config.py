"""Configuration loading with explicit path and environment resolution."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import copy
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

_ENV_PATTERN = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-(.*?))?\}")


def _expand_environment(value: Any) -> Any:
    if isinstance(value, str):
        def replace(match: re.Match[str]) -> str:
            name, default = match.group(1), match.group(2)
            if name in os.environ:
                return os.environ[name]
            if default is not None:
                return default
            raise KeyError(f"required environment variable is unset: {name}")

        return _ENV_PATTERN.sub(replace, value)
    if isinstance(value, list):
        return [_expand_environment(item) for item in value]
    if isinstance(value, dict):
        return {key: _expand_environment(item) for key, item in value.items()}
    return value


def _load_yaml(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        value = yaml.safe_load(handle)
    if not isinstance(value, dict):
        raise TypeError(f"configuration must be a mapping: {path}")
    return _expand_environment(value)


@dataclass(frozen=True)
class ExperimentConfig:
    root: Path
    experiment: dict[str, Any]
    models: dict[str, Any]
    search: dict[str, Any]
    config_dir: Path

    @classmethod
    def load(cls, config_dir: str | Path | None = None) -> ExperimentConfig:
        selected = (
            Path(config_dir).resolve()
            if config_dir is not None
            else (REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation') / "configs"
        )
        experiment = _load_yaml(selected / "experiment.yaml")
        model_config = _load_yaml(selected / "models.yaml")
        search_config = _load_yaml(selected / "search_spaces.yaml")
        root_value = Path(str(experiment["repo_root"]))
        root = (
            root_value.resolve()
            if root_value.is_absolute()
            else (selected / root_value).resolve()
        )
        config = cls(
            root=root,
            experiment=experiment,
            models=model_config["models"],
            search=search_config["search"],
            config_dir=selected,
        )
        config.validate()
        return config

    def path(self, value: str | Path) -> Path:
        path = Path(value)
        return path if path.is_absolute() else (self.root / path).resolve()

    @property
    def run_root(self) -> Path:
        return self.path(self.experiment["runtime"]["run_root"])

    @property
    def data_path(self) -> Path:
        return self.path(self.experiment["data"]["wide_table"])

    @property
    def feature_registry_path(self) -> Path:
        return self.path(self.experiment["data"]["feature_registry"])

    def model(self, name: str) -> dict[str, Any]:
        if name not in self.models:
            raise KeyError(f"unknown model: {name}")
        return copy.deepcopy(self.models[name])

    def validate(self) -> None:
        if not self.root.is_dir():
            raise FileNotFoundError(f"repository root does not exist: {self.root}")
        if not self.data_path.is_file():
            raise FileNotFoundError(f"unified table does not exist: {self.data_path}")
        allowed = set(map(int, self.experiment["runtime"]["allowed_gpus"]))
        if allowed != {4, 5, 6, 7}:
            raise ValueError(
                "this experiment must restrict CUDA to physical GPUs 4, 5, 6, and 7: "
                f"{allowed}"
            )
        for name, spec in self.models.items():
            device = str(spec.get("device", "cpu"))
            if device.startswith("cuda:") and int(device.split(":", 1)[1]) not in allowed:
                raise ValueError(f"model {name} requests forbidden device {device}")
        tfm_device = str(self.experiment["tfm"]["device"])
        if int(tfm_device.split(":", 1)[1]) not in allowed:
            raise ValueError(f"TFM requests forbidden device {tfm_device}")
        budget = int(self.experiment["tfm"]["context_budget"])
        if budget != 8023:
            raise ValueError(f"context budget must remain 8023, found {budget}")
        per_query = dict(self.experiment["tfm"].get("per_query", {}))
        if bool(per_query.get("enabled", False)):
            per_query_budget = int(per_query.get("context_budget", budget))
            maximum_shots = max(
                int(self.experiment["data"]["default_shots"]),
                *map(
                    int,
                    self.experiment["data"].get("shots_by_cell", {}).values(),
                ),
            )
            if not maximum_shots < per_query_budget <= budget:
                raise ValueError(
                    "per-query PolicyContext budget must exceed the largest shot set "
                    f"and not exceed {budget}, found {per_query_budget}"
                )
            for device in map(
                str,
                per_query.get("worker_devices", [tfm_device]),
            ):
                if (
                    not device.startswith("cuda:")
                    or int(device.split(":", 1)[1]) not in allowed
                ):
                    raise ValueError(f"per-query TFM requests forbidden device {device}")
