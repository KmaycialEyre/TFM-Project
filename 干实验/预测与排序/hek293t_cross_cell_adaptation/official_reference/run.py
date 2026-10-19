"""Command-line orchestration for the isolated official-weight references."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import os
import subprocess
import sys
from pathlib import Path

from official_reference.common import OfficialReferenceConfig, summarize_predictions, verify_sources


def _run_stage(config: OfficialReferenceConfig, stage: str, *, limit: int | None = None) -> None:
    module = f"official_reference.{stage}"
    gpu = int(config.runtime[f"{stage}_physical_gpu"])
    command = [sys.executable, "-m", module, "--config", str(config.config_path)]
    if limit is not None:
        command.extend(["--limit", str(limit)])
    environment = os.environ.copy()
    environment["CUDA_VISIBLE_DEVICES"] = str(gpu)
    experiment_root = str((REPOSITORY_ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation'))
    environment["PYTHONPATH"] = experiment_root + os.pathsep + environment.get("PYTHONPATH", "")
    subprocess.run(command, env=environment, cwd=config.root, check=True)


def prediction_files(config: OfficialReferenceConfig) -> list[Path]:
    return [
        config.output_root / 'cache/deepprime/predictions.parquet',
        config.output_root / 'cache/pridict2/predictions.parquet',
        config.output_root / 'cache/oped/predictions.parquet',
    ]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=[
            "verify",
            "deepprime",
            "pridict2",
            "oped",
            "contamination_audit",
            "summarize",
            "smoke",
            "all",
        ],
    )
    parser.add_argument("--config", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    config = OfficialReferenceConfig.load(args.config)
    if args.stage == "verify":
        print(verify_sources(config))
        return
    if args.stage in {"deepprime", "pridict2", "oped", "contamination_audit"}:
        _run_stage(config, args.stage, limit=args.limit)
        return
    if args.stage == "summarize":
        missing = [path for path in prediction_files(config) if not path.is_file()]
        if missing:
            raise FileNotFoundError(f"official reference stages are incomplete: {missing}")
        print(summarize_predictions(config, prediction_files(config)))
        return
    if args.stage == "smoke":
        verify_sources(config)
        limit = int(args.limit or 16)
        for stage in ("deepprime", "pridict2", "oped"):
            _run_stage(config, stage, limit=limit)
        return
    verify_sources(config)
    for stage in ("deepprime", "pridict2", "oped"):
        _run_stage(config, stage)
    print(summarize_predictions(config, prediction_files(config)))


if __name__ == "__main__":
    main()
