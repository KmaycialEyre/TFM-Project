"""Validate one generator CSV and split it into stable one-row task files."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
from pathlib import Path
import sys

import pandas as pd

XUDONGRAN_ROOT = (REPOSITORY_ROOT / "code")
if str(XUDONGRAN_ROOT) not in sys.path:
    sys.path.insert(0, str(XUDONGRAN_ROOT))

from tfm_pe.pipelines.generator_ranker.task_csv import load_generator_tasks  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> int:
    args = parse_args()
    tasks = load_generator_tasks(args.input)
    frame = pd.read_csv(args.input, dtype="string", keep_default_na=False)
    if len(frame) != len(tasks):
        raise RuntimeError("validated task count does not match the input table")
    args.output_dir.mkdir(parents=True, exist_ok=False)
    for task in tasks:
        task_name = f"task_{task.task_row:06d}"
        frame.iloc[[task.task_row - 1]].to_csv(
            args.output_dir / f"{task_name}.csv", index=False
        )
    manifest = {
        "format": "xudongran.pe2_generation_task_split.v1",
        "input": str(args.input),
        "input_sha256": sha256(args.input),
        "task_count": len(tasks),
        "task_rows": [task.task_row for task in tasks],
    }
    (args.output_dir / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
