"""Configuration and relocatable resource paths for pegRNA baselines."""

from __future__ import annotations

from tfm_pe.paths import CONFIG_ROOT

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any

CONFIG_ENVIRONMENT_VARIABLE = "PEGRNA_BASELINES_CONFIG"
DEFAULT_CONFIG_PATH = CONFIG_ROOT / "pegrna_baselines.json"


@dataclass(frozen=True)
class BaselineSettings:
    name: str
    values: dict[str, Any]
    config_path: Path

    @property
    def source_dir(self) -> Path:
        return self.resolve_path("source_dir")

    def resolve_path(self, key: str, *, base: Path | None = None) -> Path:
        try:
            value = self.values[key]
        except KeyError as exc:
            raise ValueError(f"{self.name!r} config is missing {key!r}") from exc
        path = Path(str(value)).expanduser()
        if path.is_absolute():
            return path
        return ((base or self.config_path.parent) / path).resolve()

    def source_path(self, key: str) -> Path:
        return self.resolve_path(key, base=self.source_dir)


def resolve_config_path(config_path: str | Path | None = None) -> Path:
    selected = config_path or os.environ.get(CONFIG_ENVIRONMENT_VARIABLE) or DEFAULT_CONFIG_PATH
    path = Path(selected).expanduser().resolve()
    if not path.is_file():
        raise FileNotFoundError(f"pegRNA baseline config not found: {path}")
    return path


def load_settings(config_path: str | Path | None = None) -> dict[str, Any]:
    path = resolve_config_path(config_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "baselines" not in payload:
        raise ValueError(f"pegRNA baseline config has no 'baselines' object: {path}")
    return payload


def load_baseline_settings(
    name: str,
    config_path: str | Path | None = None,
) -> BaselineSettings:
    path = resolve_config_path(config_path)
    payload = load_settings(path)
    try:
        values = payload["baselines"][name]
    except KeyError as exc:
        available = ", ".join(sorted(payload["baselines"]))
        raise ValueError(f"unknown pegRNA baseline {name!r}; available: {available}") from exc
    return BaselineSettings(name=name, values=values, config_path=path)
