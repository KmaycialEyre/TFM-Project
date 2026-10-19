"""CLI stage for deterministic data splitting."""

from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json
from pipeline.provenance import environment_manifest
from pipeline.splits import prepare_splits


def run(config: ExperimentConfig, *, force: bool = False):
    result = prepare_splits(config, force=force)
    provenance_path = config.run_root / "provenance" / "environment.json"
    if force or not provenance_path.is_file():
        atomic_json(provenance_path, environment_manifest(config))
    return result
