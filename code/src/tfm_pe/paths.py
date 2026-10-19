"""Shared repository paths with optional environment overrides."""

from __future__ import annotations

import os
from pathlib import Path


def find_repository_root(start: str | Path | None = None) -> Path:
    """Locate this project without assuming the source directory depth."""
    configured = os.environ.get("TFM_REPOSITORY_ROOT")
    if configured:
        return Path(configured).expanduser().resolve()
    for origin in (Path(start or __file__).resolve(), Path.cwd().resolve()):
        for candidate in (origin, *origin.parents):
            manifest = candidate / "pyproject.toml"
            if manifest.is_file() and 'name = "tfm-prime-editing"' in manifest.read_text():
                return candidate
    raise RuntimeError("Set TFM_REPOSITORY_ROOT to a TFM Project checkout")


def _configured_path(variable: str, default: Path) -> Path:
    value = os.environ.get(variable)
    return Path(value).expanduser().resolve() if value else default.resolve()


REPOSITORY_ROOT = find_repository_root()
DATA_ROOT = _configured_path("TFM_DATA_ROOT", REPOSITORY_ROOT / "data")
CONFIG_ROOT = _configured_path("TFM_CONFIG_ROOT", REPOSITORY_ROOT / 'code/configs')
RESOURCE_ROOT = _configured_path("TFM_RESOURCE_ROOT", REPOSITORY_ROOT / "本地资源")
EXPERIMENT_ROOT = REPOSITORY_ROOT / "干实验"


def repository_relative(path: Path) -> str:
    """Return a stable repository-relative display path when possible."""

    resolved = path.expanduser().resolve()
    try:
        return str(resolved.relative_to(REPOSITORY_ROOT))
    except ValueError:
        return str(resolved)
