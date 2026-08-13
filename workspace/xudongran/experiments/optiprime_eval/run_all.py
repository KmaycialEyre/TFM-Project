"""Run corrected OptiPrime evaluation seed-by-seed with multi-GPU shards."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path("/home/z/Projects/TFM-Project")
EVAL = ROOT / "workspace/xudongran/experiments/optiprime_eval"
EXP = ROOT / "workspace/xudongran/experiments/hek293t_cross_cell_adaptation"
OP = ROOT / "workspace/xudongran/external/optiprime"
VENV_PY = ROOT / ".venv/bin/python"
OP_PY = Path("/home/z/miniconda3/envs/optiprime/bin/python")

WIDE = ROOT / "workspace/xudongran/data/prime_editing_training_wide_v1.1.parquet"
DESIGNS = ROOT / "workspace/xudongran/data/prime_editing_unified/v1.1/tables/designs.parquet"
LOCI = ROOT / "workspace/xudongran/data/prime_editing_unified/v1.1/tables/target_loci.parquet"
RX = OP / "graphs/pe_model.rx"
WEIGHTS = [str(OP / f"weights/model_{i}") for i in range(1, 6)]

CELLS = [
    "A549",
    "HCT116",
    "HeLa",
    "HepG2",
    "K562",
    "K562-MLH1dn",
    "MDA-MB-231",
    "NIH3T3",
    "mouse_hepatocyte_in_vivo",
]
DEFAULT_SEEDS = [42, 43, 44, 45, 46]


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--run-dir",
        type=Path,
        default=EVAL / "runs/corrected_v2_seedwise",
    )
    parser.add_argument("--seeds", nargs="+", type=int, default=DEFAULT_SEEDS)
    parser.add_argument(
        "--gpus",
        default="auto",
        help="auto or comma-separated physical GPU indices, for example 4,5,6,7",
    )
    parser.add_argument("--max-gpus", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def detect_idle_gpus(max_gpus: int) -> list[int]:
    query = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=index,memory.used,utilization.gpu",
            "--format=csv,noheader,nounits",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    candidates: list[tuple[int, int, int]] = []
    snapshot: list[dict[str, int]] = []
    for line in query.stdout.splitlines():
        index_text, memory_text, utilization_text = [part.strip() for part in line.split(",")]
        index, memory, utilization = int(index_text), int(memory_text), int(utilization_text)
        snapshot.append({"index": index, "memory_mib": memory, "utilization": utilization})
        if memory <= 1500 and utilization <= 20:
            candidates.append((index, memory, utilization))
    candidates.sort(key=lambda item: (item[1], item[2], item[0]))
    selected = [item[0] for item in candidates[:max_gpus]]
    print(f"GPU snapshot: {json.dumps(snapshot)}", flush=True)
    if not selected:
        raise RuntimeError("no idle GPU found (requires <=1500 MiB memory and <=20% utilization)")
    return selected


def resolve_gpus(spec: str, max_gpus: int) -> list[int]:
    if max_gpus < 1:
        raise ValueError("--max-gpus must be positive")
    if spec == "auto":
        return detect_idle_gpus(max_gpus)
    gpus = [int(value.strip()) for value in spec.split(",") if value.strip()]
    if not gpus:
        raise ValueError("--gpus did not contain any GPU indices")
    if len(set(gpus)) != len(gpus):
        raise ValueError("--gpus contains duplicate indices")
    return gpus[:max_gpus]


def env_for(gpu: int) -> dict[str, str]:
    env = os.environ.copy()
    env["CUDA_VISIBLE_DEVICES"] = str(gpu)
    env["OPTIPRIME_REPO"] = str(OP)
    env["LD_LIBRARY_PATH"] = (
        "/usr/local/cuda-12.8/lib64:"
        "/home/z/miniconda3/envs/myenv/lib/python3.11/site-packages/nvidia/cudnn/lib"
    )
    env["TF_NUM_INTRAOP_THREADS"] = "4"
    env["TF_NUM_INTEROP_THREADS"] = "1"
    env["OMP_NUM_THREADS"] = "4"
    env["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
    return env


def write_status(run_dir: Path, **updates: Any) -> None:
    status_path = run_dir / "status.json"
    status: dict[str, Any] = {}
    if status_path.exists():
        status = json.loads(status_path.read_text())
    status.update(updates)
    status["updated_at_utc"] = utc_now()
    temporary = status_path.with_suffix(".json.tmp")
    temporary.write_text(json.dumps(status, indent=2) + "\n")
    temporary.replace(status_path)


def input_path(run_dir: Path, cell: str, seed: int) -> Path:
    return run_dir / "inputs" / cell / f"seed_{seed}" / "input.csv"


def output_path(run_dir: Path, cell: str, seed: int) -> Path:
    return run_dir / "outputs" / cell / f"seed_{seed}.csv"


def build_input(run_dir: Path, cell: str, seed: int, force: bool) -> Path:
    destination = input_path(run_dir, cell, seed)
    if destination.exists() and not force:
        return destination
    split = EXP / f"runs/formal_v1/splits/targets/{cell}/seed_{seed}.parquet"
    subprocess.run(
        [
            str(VENV_PY),
            str(EVAL / "build_inputs.py"),
            "--wide_table",
            str(WIDE),
            "--designs",
            str(DESIGNS),
            "--target_loci",
            str(LOCI),
            "--split",
            str(split),
            "--out_dir",
            str(run_dir / "inputs" / cell),
            "--cell",
            cell,
            "--seed",
            str(seed),
        ],
        check=True,
        cwd=ROOT,
    )
    return destination


def output_is_complete(run_dir: Path, cell: str, seed: int) -> bool:
    source = input_path(run_dir, cell, seed)
    destination = output_path(run_dir, cell, seed)
    if not source.exists() or not destination.exists():
        return False
    try:
        source_ids = pd.read_csv(source, usecols=["observation_id"])
        output = pd.read_csv(destination)
    except (OSError, ValueError, KeyError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return False
    required = {"observation_id", "optiprime_pred", *[f"optiprime_model_{i}" for i in range(5)]}
    return (
        required.issubset(output.columns)
        and output.observation_id.is_unique
        and len(output) == len(source_ids)
        and set(output.observation_id) == set(source_ids.observation_id)
        and output.optiprime_pred.notna().all()
    )


def pack_cells_by_rows(
    run_dir: Path, cells: list[str], seed: int, gpus: list[int]
) -> list[dict[str, Any]]:
    row_counts = {
        cell: len(pd.read_csv(input_path(run_dir, cell, seed), usecols=["observation_id"]))
        for cell in cells
    }
    bins = [{"gpu": gpu, "cells": [], "rows": 0} for gpu in gpus[: len(cells)]]
    for cell, rows in sorted(row_counts.items(), key=lambda item: item[1], reverse=True):
        target = min(bins, key=lambda item: item["rows"])
        target["cells"].append(cell)
        target["rows"] += rows
    return bins


def make_shard_input(
    run_dir: Path, seed: int, shard_index: int, cells: list[str]
) -> tuple[Path, Path, Path]:
    shard_dir = run_dir / "shards" / f"seed_{seed}" / f"shard_{shard_index}"
    data_dir = shard_dir / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    frames = [pd.read_csv(input_path(run_dir, cell, seed)) for cell in cells]
    combined = pd.concat(frames, ignore_index=True)
    if not combined.observation_id.is_unique:
        raise ValueError(f"duplicate observation IDs in seed {seed} shard {shard_index}")
    shard_input = data_dir / "input.csv"
    shard_output = shard_dir / "predictions.csv"
    shard_log = shard_dir / "run.log"
    combined.to_csv(shard_input, index=False)
    return shard_input, shard_output, shard_log


def run_shard(
    run_dir: Path,
    seed: int,
    shard_index: int,
    gpu: int,
    cells: list[str],
    batch_size: int,
) -> None:
    shard_input, shard_output, shard_log = make_shard_input(
        run_dir, seed, shard_index, cells
    )
    command = [
        str(OP_PY),
        str(EVAL / "run.py"),
        "--input_csv",
        str(shard_input),
        "--output_csv",
        str(shard_output),
        "--rx_graph",
        str(RX),
        "--weight_dirs",
        *WEIGHTS,
        "--batch_size",
        str(batch_size),
    ]
    print(
        f"seed={seed} shard={shard_index} gpu={gpu} cells={cells} starting",
        flush=True,
    )
    with shard_log.open("w") as log_handle:
        result = subprocess.run(
            command,
            cwd=EVAL,
            env=env_for(gpu),
            stdout=log_handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if result.returncode != 0:
        tail = "\n".join(shard_log.read_text(errors="replace").splitlines()[-80:])
        raise RuntimeError(
            f"seed={seed} shard={shard_index} failed on GPU {gpu}\n{tail}"
        )

    predictions = pd.read_csv(shard_output)
    if not predictions.observation_id.is_unique:
        raise ValueError(f"duplicate predictions in {shard_output}")
    for cell in cells:
        ids = pd.read_csv(input_path(run_dir, cell, seed), usecols=["observation_id"])
        cell_predictions = ids.merge(
            predictions, on="observation_id", how="left", validate="one_to_one"
        )
        if cell_predictions.optiprime_pred.isna().any():
            raise ValueError(f"missing predictions for {cell}/seed_{seed}")
        destination = output_path(run_dir, cell, seed)
        destination.parent.mkdir(parents=True, exist_ok=True)
        cell_predictions.to_csv(destination, index=False)
    print(
        f"seed={seed} shard={shard_index} gpu={gpu} cells={cells} complete",
        flush=True,
    )


def summarize(run_dir: Path, completed_seeds: list[int]) -> Path:
    result_name = f"through_seed_{completed_seeds[-1]}"
    subprocess.run(
        [
            str(VENV_PY),
            str(EVAL / "summarize.py"),
            "--run-dir",
            str(run_dir),
            "--seeds",
            *[str(seed) for seed in completed_seeds],
            "--result-name",
            result_name,
        ],
        check=True,
        cwd=ROOT,
    )
    return run_dir / "results" / result_name / "summary.json"


def main() -> None:
    args = parse_args()
    run_dir = args.run_dir.resolve()
    run_dir.mkdir(parents=True, exist_ok=True)
    gpus = resolve_gpus(args.gpus, args.max_gpus)
    completed_seeds: list[int] = []
    write_status(
        run_dir,
        state="running",
        started_at_utc=utc_now(),
        requested_seeds=args.seeds,
        completed_seeds=completed_seeds,
        selected_gpus=gpus,
        execution_order="strictly_seedwise",
    )
    print(f"selected GPUs: {gpus}", flush=True)

    try:
        for seed in args.seeds:
            write_status(run_dir, state="building_inputs", current_seed=seed)
            for cell in CELLS:
                build_input(run_dir, cell, seed, args.force)

            pending = [
                cell
                for cell in CELLS
                if args.force or not output_is_complete(run_dir, cell, seed)
            ]
            if pending:
                shards = pack_cells_by_rows(run_dir, pending, seed, gpus)
                write_status(
                    run_dir,
                    state="predicting",
                    current_seed=seed,
                    active_shards=shards,
                )
                with ThreadPoolExecutor(max_workers=len(shards)) as pool:
                    futures = {
                        pool.submit(
                            run_shard,
                            run_dir,
                            seed,
                            shard_index,
                            shard["gpu"],
                            shard["cells"],
                            args.batch_size,
                        ): shard
                        for shard_index, shard in enumerate(shards)
                    }
                    for future in as_completed(futures):
                        future.result()

            incomplete = [
                cell for cell in CELLS if not output_is_complete(run_dir, cell, seed)
            ]
            if incomplete:
                raise RuntimeError(f"seed {seed} has incomplete outputs: {incomplete}")

            completed_seeds.append(seed)
            write_status(
                run_dir,
                state="summarizing",
                current_seed=seed,
                completed_seeds=completed_seeds,
                active_shards=[],
            )
            summary_path = summarize(run_dir, completed_seeds)
            print(
                f"SEED {seed} RESULT READY: {summary_path}",
                flush=True,
            )
            write_status(
                run_dir,
                state="running" if seed != args.seeds[-1] else "complete",
                current_seed=None,
                completed_seeds=completed_seeds,
                latest_summary=str(summary_path),
            )
    except Exception as exc:
        write_status(run_dir, state="failed", error=repr(exc))
        raise

    print(f"all requested seeds complete: {completed_seeds}", flush=True)


if __name__ == "__main__":
    main()
