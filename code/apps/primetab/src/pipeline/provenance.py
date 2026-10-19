"""Code, configuration, input and hardware provenance."""

from __future__ import annotations

import json
import platform
import subprocess
import sys
from pathlib import Path
from typing import Any

from .config import ExperimentConfig
from .io import sha256_file


def git_revision(root: Path) -> str:
    version = root / "models" / "source_version.json"
    if version.is_file():
        source = json.loads(version.read_text())["experiment_source_commit"]
        return source + "+submission-v1"
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=root, text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unversioned"


def run_signature(config: ExperimentConfig, *, extra: dict[str, Any] | None = None) -> str:
    from .io import stable_hash

    payload = {
        "git_revision": git_revision(config.root),
        "experiment_config": sha256_file(config.config_dir / "experiment.yaml"),
        "models_config": sha256_file(config.config_dir / "models.yaml"),
        "search_config": sha256_file(config.config_dir / "search_spaces.yaml"),
        "data_size": config.data_path.stat().st_size,
        "data_mtime_ns": config.data_path.stat().st_mtime_ns,
        "extra": extra or {},
    }
    return stable_hash(payload)


def environment_manifest(config: ExperimentConfig) -> dict[str, Any]:
    value: dict[str, Any] = {
        "python": sys.version,
        "platform": platform.platform(),
        "git_revision": git_revision(config.root),
        "data_path": str(config.data_path),
        "data_size": config.data_path.stat().st_size,
        "data_sha256": sha256_file(config.data_path),
        "config_sha256": {
            name: sha256_file(config.config_dir / name)
            for name in ("experiment.yaml", "models.yaml", "search_spaces.yaml")
        },
    }
    try:
        import torch

        value["torch"] = torch.__version__
        value["torch_cuda"] = torch.version.cuda
        value["cuda_devices"] = {
            str(index): torch.cuda.get_device_name(index)
            for index in config.experiment["runtime"]["allowed_gpus"]
        }
    except (ImportError, RuntimeError) as exc:
        value["torch_error"] = str(exc)
    return value
