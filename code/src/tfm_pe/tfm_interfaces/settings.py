"""Configuration loading for shared server model resources."""

from __future__ import annotations

from tfm_pe.paths import CONFIG_ROOT, REPOSITORY_ROOT

import json
import os
from pathlib import Path
from typing import Any

CONFIG_ENVIRONMENT_VARIABLE = "TFM_BACKENDS_CONFIG"
DEFAULT_CONFIG_PATH = CONFIG_ROOT / "tfm_backends.json"


def resolve_config_path(config_path: str | Path | None = None) -> Path:
    """Resolve an explicit path, an environment override, or the workspace default."""
    selected = config_path or os.environ.get(CONFIG_ENVIRONMENT_VARIABLE) or DEFAULT_CONFIG_PATH
    path = Path(selected).expanduser()
    if not path.is_file():
        raise FileNotFoundError(f"TFM backend config not found: {path}")
    return path


def load_settings(config_path: str | Path | None = None) -> dict[str, Any]:
    path = resolve_config_path(config_path)
    payload = json.loads(path.read_text(encoding="utf-8"))
    if "backends" not in payload:
        raise ValueError(f"TFM backend config has no 'backends' object: {path}")
    def resolve_resources(value):
        if isinstance(value, dict):
            return {k: resolve_resources(v) for k, v in value.items()}
        if isinstance(value, str) and value.startswith("本地资源/"):
            return str(REPOSITORY_ROOT / value)
        return value
    return resolve_resources(payload)


def load_backend_settings(
    name: str, config_path: str | Path | None = None
) -> tuple[dict[str, Any], dict[str, Any]]:
    """Return one backend section and the shared network section."""
    payload = load_settings(config_path)
    try:
        backend = payload["backends"][name]
    except KeyError as exc:
        raise ValueError(f"TFM backend {name!r} is missing from the config") from exc
    return backend, payload.get("network", {})
