from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from types import ModuleType

import pandas as pd

from analysis import RATE_NAMES, analyze
from pairing import build_pairs
from utils import DEFAULT_CONFIG, EXPERIMENT_DIR, load_config, resolve_path, write_json


def _load_legacy_module(path: Path, name: str) -> ModuleType:
    legacy_dir = path.parent
    sys.path.insert(0, str(legacy_dir))
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        if spec is None or spec.loader is None:
            raise ImportError(path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        sys.path.pop(0)


def _output_complete(path: Path, input_path: Path, weights: list[str]) -> bool:
    if not path.is_file() or not input_path.is_file():
        return False
    try:
        output = pd.read_csv(path)
        inputs = pd.read_csv(input_path, usecols=["observation_id"])
    except (OSError, ValueError, pd.errors.ParserError):
        return False
    required = {"observation_id", "model", "optiprime_pred", *[f"rate_{x}" for x in RATE_NAMES]}
    return (
        required.issubset(output.columns)
        and len(output) == len(inputs) * len(weights)
        and set(output.model) == set(weights)
        and set(output.observation_id) == set(inputs.observation_id)
        and not output.duplicated(["observation_id", "model"]).any()
        and output[list(required - {"observation_id", "model"})].notna().all().all()
    )


def prepare(config: dict, run_root: Path) -> None:
    pairs_path = build_pairs(config, run_root)
    legacy = resolve_path(config["paths"]["legacy_alignment_experiment"])
    module = _load_legacy_module(legacy / "optiprime_inputs.py", "same_locus_optiprime_inputs")
    manifest = module.build_optiprime_inputs(config, pairs_path, run_root)
    write_json(run_root / "status.json", {"state": "inputs_ready", "manifest": str(manifest)})


def _environment(gpu: int, optiprime_repo: Path) -> dict[str, str]:
    environment = os.environ.copy()
    environment.update(
        {
            "CUDA_VISIBLE_DEVICES": str(gpu),
            "OPTIPRIME_REPO": str(optiprime_repo),
            "LD_LIBRARY_PATH": (
                os.pathsep.join([*(str(folder) for folder in (Path.cwd() / '.venv-optiprime').glob('lib/python*/site-packages/nvidia/*/lib')), os.environ.get('LD_LIBRARY_PATH', '')])
            ),
            "TF_NUM_INTRAOP_THREADS": "4",
            "TF_NUM_INTEROP_THREADS": "1",
            "OMP_NUM_THREADS": "4",
            "XLA_PYTHON_CLIENT_PREALLOCATE": "false",
        }
    )
    return environment


def _run_cell(config: dict, run_root: Path, entry: dict, gpu: int, force: bool) -> str:
    cell = str(entry["cell"])
    input_path = resolve_path(entry["input_csv"])
    destination = run_root / "optiprime_outputs" / f"{cell}.csv"
    weights = list(map(str, config["optiprime"]["weights"]))
    if not force and _output_complete(destination, input_path, weights):
        return cell
    legacy = resolve_path(config["paths"]["legacy_alignment_experiment"])
    optiprime_repo = resolve_path(config["paths"]["optiprime_repo"])
    command = [
        str(config["paths"]["optiprime_python"]),
        str(legacy / "optiprime_rates.py"),
        "--input_csv",
        str(input_path),
        "--output_csv",
        str(destination),
        "--rx_graph",
        str(optiprime_repo / "graphs" / "pe_model.rx"),
        "--weight_dirs",
        *[str(optiprime_repo / "weights" / weight) for weight in weights],
        "--batch_size",
        str(config["optiprime"]["batch_size"]),
        "--prediction_boundary_tolerance",
        str(config["optiprime"]["prediction_boundary_tolerance"]),
    ]
    destination.parent.mkdir(parents=True, exist_ok=True)
    log_path = run_root / "logs" / f"optiprime_{cell}.log"
    log_path.parent.mkdir(parents=True, exist_ok=True)
    with log_path.open("w") as handle:
        result = subprocess.run(
            command,
            cwd=legacy,
            env=_environment(gpu, optiprime_repo),
            stdout=handle,
            stderr=subprocess.STDOUT,
            check=False,
        )
    if result.returncode != 0 or not _output_complete(destination, input_path, weights):
        tail = "\n".join(log_path.read_text(errors="replace").splitlines()[-80:])
        raise RuntimeError(f"OptiPrime failed for {cell} on GPU {gpu}\n{tail}")
    return cell


def run_optiprime(config: dict, run_root: Path, gpu_text: str, force: bool) -> None:
    manifest = json.loads((run_root / "optiprime_input_manifest.json").read_text())
    entries = list(manifest["inputs"])
    gpus = [int(value) for value in gpu_text.split(",") if value.strip()]
    allowed = set(map(int, config["optiprime"]["allowed_gpus"]))
    if not gpus or len(gpus) != len(set(gpus)) or set(gpus) - allowed:
        raise ValueError(f"GPUs must be unique members of {sorted(allowed)}")
    gpus = gpus[: min(len(gpus), int(config["optiprime"]["maximum_gpus"]), len(entries))]
    bins = [{"gpu": gpu, "entries": [], "rows": 0} for gpu in gpus]
    for entry in sorted(entries, key=lambda value: int(value["rows"]), reverse=True):
        target = min(bins, key=lambda value: value["rows"])
        target["entries"].append(entry)
        target["rows"] += int(entry["rows"])

    def run_bin(item: dict) -> list[str]:
        return [_run_cell(config, run_root, entry, item["gpu"], force) for entry in item["entries"]]

    completed = []
    write_json(run_root / "status.json", {"state": "running_optiprime", "gpu_bins": bins})
    with ThreadPoolExecutor(max_workers=len(bins)) as pool:
        futures = [pool.submit(run_bin, item) for item in bins]
        for future in as_completed(futures):
            completed.extend(future.result())
            write_json(
                run_root / "status.json",
                {"state": "running_optiprime", "completed_cells": sorted(completed), "gpu_bins": bins},
            )
    write_json(
        run_root / "status.json",
        {"state": "optiprime_complete", "completed_cells": sorted(completed), "gpu_bins": bins},
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["prepare", "optiprime", "analyze", "full"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--gpus", default="4,5")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = load_config(args.config.resolve())
    run_root = resolve_path(config["paths"]["run_root"])
    report_root = resolve_path(config["paths"]["report_root"])
    if args.mode in {"prepare", "full"}:
        prepare(config, run_root)
    if args.mode in {"optiprime", "full"}:
        run_optiprime(config, run_root, args.gpus, args.force)
    if args.mode in {"analyze", "full"}:
        write_json(run_root / "status.json", {"state": "analyzing"})
        result = analyze(config, run_root, report_root)
        write_json(run_root / "status.json", {"state": "complete", "result": str(result)})
        print(result)


if __name__ == "__main__":
    main()
