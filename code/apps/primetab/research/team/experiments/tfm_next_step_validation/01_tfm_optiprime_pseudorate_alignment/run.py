from __future__ import annotations

import argparse
import json
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from analysis import RATE_NAMES, analyze
from common import DEFAULT_CONFIG, EXPERIMENT_DIR, load_config, resolve_path, write_json
from optiprime_inputs import build_optiprime_inputs
from pairing import build_pair_dataset


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["prepare", "optiprime", "analyze", "smoke", "full"])
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--gpus", default="auto")
    parser.add_argument("--max-gpus", type=int)
    parser.add_argument("--cells", nargs="+")
    parser.add_argument("--force", action="store_true")
    return parser.parse_args()


def roots(config: dict, smoke: bool) -> tuple[Path, Path]:
    run_root = resolve_path(config["paths"]["run_root"])
    report_root = resolve_path(config["paths"]["report_root"])
    if smoke:
        run_root = run_root.with_name(run_root.name + "_smoke")
        report_root = report_root.with_name(report_root.name + "_smoke")
    return run_root, report_root


def update_status(run_root: Path, **updates: Any) -> None:
    path = run_root / "status.json"
    payload: dict[str, Any] = {}
    if path.exists():
        payload = json.loads(path.read_text())
    if updates.get("state") != "failed":
        payload.pop("error", None)
    payload.update(updates)
    payload["updated_at_utc"] = utc_now()
    write_json(path, payload)


def prepare(config: dict, run_root: Path, smoke: bool) -> Path:
    sampling = config["sampling"]
    cells = list(sampling["smoke_cells"] if smoke else sampling["cells"])
    cap = int(sampling["smoke_pairs_per_cell_group"]) if smoke else None
    update_status(
        run_root,
        state="preparing_pairs",
        mode="smoke" if smoke else "full",
        started_at_utc=utc_now(),
        elapsed_seconds=0.0,
        completed_cells=[],
        selected_gpus=[],
        gpu_bins=[],
    )
    pairs_path, _ = build_pair_dataset(
        config,
        run_root,
        cells=cells,
        max_pairs_per_cell_group=cap,
    )
    manifest = build_optiprime_inputs(config, pairs_path, run_root)
    update_status(run_root, state="inputs_ready", input_manifest=str(manifest))
    return manifest


def detect_idle_gpus(config: dict, maximum: int) -> list[int]:
    result = subprocess.run(
        [
            "nvidia-smi",
            "--query-gpu=index,memory.used,utilization.gpu",
            "--format=csv,noheader,nounits",
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    memory_limit = int(config["optiprime"]["idle_memory_mib"])
    utilization_limit = int(config["optiprime"]["idle_utilization_percent"])
    allowed = set(config["optiprime"].get("allowed_gpus", []))
    snapshot = []
    candidates = []
    for line in result.stdout.splitlines():
        index_text, memory_text, utilization_text = [part.strip() for part in line.split(",")]
        item = {
            "index": int(index_text),
            "memory_mib": int(memory_text),
            "utilization": int(utilization_text),
        }
        snapshot.append(item)
        if (
            (not allowed or item["index"] in allowed)
            and item["memory_mib"] <= memory_limit
            and item["utilization"] <= utilization_limit
        ):
            candidates.append(item)
    candidates.sort(key=lambda item: (item["memory_mib"], item["utilization"], item["index"]))
    selected = [item["index"] for item in candidates[:maximum]]
    print(f"GPU snapshot: {json.dumps(snapshot)}", flush=True)
    if not selected:
        raise RuntimeError("no GPU satisfies the configured idle thresholds")
    return selected


def resolve_gpus(config: dict, specification: str, maximum: int) -> list[int]:
    if maximum < 1:
        raise ValueError("maximum GPU count must be positive")
    if specification == "auto":
        return detect_idle_gpus(config, maximum)
    selected = [int(value.strip()) for value in specification.split(",") if value.strip()]
    if not selected or len(selected) != len(set(selected)):
        raise ValueError("--gpus must contain unique GPU indices")
    allowed = set(config["optiprime"].get("allowed_gpus", []))
    disallowed = sorted(set(selected) - allowed) if allowed else []
    if disallowed:
        raise ValueError(f"GPU indices are outside optiprime.allowed_gpus: {disallowed}")
    return selected[:maximum]


def optiprime_environment(gpu: int, optiprime_repo: Path) -> dict[str, str]:
    environment = os.environ.copy()
    environment["CUDA_VISIBLE_DEVICES"] = str(gpu)
    environment["OPTIPRIME_REPO"] = str(optiprime_repo)
    environment["LD_LIBRARY_PATH"] = (
        os.pathsep.join([*(str(folder) for folder in (Path.cwd() / '.venv-optiprime').glob('lib/python*/site-packages/nvidia/*/lib')), os.environ.get('LD_LIBRARY_PATH', '')])
    )
    environment["TF_NUM_INTRAOP_THREADS"] = "4"
    environment["TF_NUM_INTEROP_THREADS"] = "1"
    environment["OMP_NUM_THREADS"] = "4"
    environment["XLA_PYTHON_CLIENT_PREALLOCATE"] = "false"
    return environment


def output_path(run_root: Path, cell: str) -> Path:
    return run_root / "optiprime_outputs" / f"{cell}.csv"


def output_complete(
    input_csv: Path,
    output_csv: Path,
    expected_models: list[str],
) -> bool:
    if not input_csv.exists() or not output_csv.exists():
        return False
    try:
        input_ids = pd.read_csv(input_csv, usecols=["observation_id"])
        output = pd.read_csv(output_csv)
    except (OSError, ValueError, pd.errors.ParserError, pd.errors.EmptyDataError):
        return False
    required = {
        "observation_id",
        "model",
        "optiprime_pred",
        *[f"rate_{name}" for name in RATE_NAMES],
    }
    expected_rows = len(input_ids) * len(expected_models)
    numeric_columns = list(required - {"observation_id", "model"})
    rate_columns = [column for column in numeric_columns if column.startswith("rate_")]
    return (
        required.issubset(output.columns)
        and len(output) == expected_rows
        and not output.duplicated(["observation_id", "model"]).any()
        and set(output.observation_id) == set(input_ids.observation_id)
        and set(output.model) == set(expected_models)
        and output[numeric_columns].notna().all().all()
        and output["optiprime_pred"].between(0, 1).all()
        and output[rate_columns].gt(0).all().all()
    )


def pack_entries(entries: list[dict], gpus: list[int]) -> list[dict]:
    bins = [{"gpu": gpu, "entries": [], "rows": 0} for gpu in gpus[: len(entries)]]
    for entry in sorted(entries, key=lambda item: item["rows"], reverse=True):
        destination = min(bins, key=lambda item: item["rows"])
        destination["entries"].append(entry)
        destination["rows"] += int(entry["rows"])
    return bins


def run_gpu_bin(
    config: dict,
    run_root: Path,
    gpu: int,
    entries: list[dict],
    force: bool,
) -> list[str]:
    optiprime = config["optiprime"]
    paths = config["paths"]
    optiprime_repo = resolve_path(paths["optiprime_repo"])
    python = Path(paths["optiprime_python"])
    weight_names = list(optiprime["weights"])
    weights = [optiprime_repo / "weights" / name for name in weight_names]
    graph = optiprime_repo / "graphs/pe_model.rx"
    completed = []
    for entry in entries:
        cell = str(entry["cell"])
        input_csv = resolve_path(entry["input_csv"])
        destination = output_path(run_root, cell)
        if not force and output_complete(input_csv, destination, weight_names):
            print(f"cell={cell} already complete", flush=True)
            completed.append(cell)
            continue
        destination.parent.mkdir(parents=True, exist_ok=True)
        log_path = run_root / "logs" / f"optiprime_{cell}.log"
        log_path.parent.mkdir(parents=True, exist_ok=True)
        command = [
            str(python),
            str(EXPERIMENT_DIR / "optiprime_rates.py"),
            "--input_csv",
            str(input_csv),
            "--output_csv",
            str(destination),
            "--rx_graph",
            str(graph),
            "--weight_dirs",
            *[str(path) for path in weights],
            "--batch_size",
            str(optiprime["batch_size"]),
            "--prediction_boundary_tolerance",
            str(optiprime["prediction_boundary_tolerance"]),
        ]
        print(f"cell={cell} gpu={gpu} rows={entry['rows']} starting", flush=True)
        with log_path.open("w") as log_handle:
            result = subprocess.run(
                command,
                cwd=EXPERIMENT_DIR,
                env=optiprime_environment(gpu, optiprime_repo),
                stdout=log_handle,
                stderr=subprocess.STDOUT,
                check=False,
            )
        if result.returncode != 0:
            tail = "\n".join(log_path.read_text(errors="replace").splitlines()[-100:])
            raise RuntimeError(f"OptiPrime failed for {cell} on GPU {gpu}\n{tail}")
        if not output_complete(input_csv, destination, weight_names):
            raise RuntimeError(f"OptiPrime output validation failed for {cell}")
        print(f"cell={cell} gpu={gpu} complete: {destination}", flush=True)
        completed.append(cell)
    return completed


def run_optiprime(
    config: dict,
    run_root: Path,
    gpu_specification: str,
    maximum_gpus: int,
    force: bool,
    requested_cells: list[str] | None = None,
) -> None:
    manifest_path = run_root / "optiprime_input_manifest.json"
    manifest = json.loads(manifest_path.read_text())
    all_entries = list(manifest["inputs"])
    entries = list(all_entries)
    if requested_cells:
        available = {str(entry["cell"]) for entry in entries}
        unknown = sorted(set(requested_cells) - available)
        if unknown:
            raise ValueError(f"requested cells are absent from the input manifest: {unknown}")
        requested = set(requested_cells)
        entries = [entry for entry in entries if str(entry["cell"]) in requested]
    gpus = resolve_gpus(config, gpu_specification, min(maximum_gpus, len(entries)))
    bins = pack_entries(entries, gpus)
    selected_cells = {str(entry["cell"]) for entry in entries}
    completed = [
        str(entry["cell"])
        for entry in all_entries
        if str(entry["cell"]) not in selected_cells
        and output_complete(
            resolve_path(entry["input_csv"]),
            output_path(run_root, str(entry["cell"])),
            list(config["optiprime"]["weights"]),
        )
    ]
    update_status(
        run_root,
        state="running_optiprime",
        selected_gpus=gpus,
        selected_cells=sorted(selected_cells),
        gpu_bins=bins,
        completed_cells=sorted(completed),
    )
    with ThreadPoolExecutor(max_workers=len(bins)) as pool:
        futures = {
            pool.submit(
                run_gpu_bin,
                config,
                run_root,
                item["gpu"],
                item["entries"],
                force,
            ): item
            for item in bins
        }
        for future in as_completed(futures):
            completed.extend(future.result())
            update_status(
                run_root,
                state="running_optiprime",
                completed_cells=sorted(completed),
            )
    all_cells = {str(entry["cell"]) for entry in all_entries}
    state = "optiprime_complete" if set(completed) == all_cells else "optiprime_partial_complete"
    update_status(run_root, state=state, completed_cells=sorted(completed))


def main() -> None:
    args = parse_args()
    config = load_config(args.config.resolve())
    smoke = args.mode == "smoke"
    run_root, report_root = roots(config, smoke)
    maximum_gpus = int(
        args.max_gpus if args.max_gpus is not None else config["optiprime"]["maximum_gpus"]
    )
    start = time.monotonic()
    try:
        if args.mode in {"prepare", "smoke", "full"}:
            prepare(config, run_root, smoke)
        if args.mode in {"optiprime", "smoke", "full"}:
            run_optiprime(
                config,
                run_root,
                args.gpus,
                maximum_gpus,
                args.force,
                requested_cells=args.cells,
            )
        if args.mode in {"analyze", "smoke", "full"}:
            update_status(run_root, state="analyzing")
            result = analyze(
                config,
                run_root,
                report_root,
                bootstrap_iterations=200 if smoke else None,
            )
            manifest = json.loads((run_root / "optiprime_input_manifest.json").read_text())
            weight_names = list(config["optiprime"]["weights"])
            completed_cells = sorted(
                str(entry["cell"])
                for entry in manifest["inputs"]
                if output_complete(
                    resolve_path(entry["input_csv"]),
                    output_path(run_root, str(entry["cell"])),
                    weight_names,
                )
            )
            update_status(
                run_root,
                state="complete",
                result=str(result),
                elapsed_seconds=time.monotonic() - start,
                completed_cells=completed_cells,
            )
            print(f"RESULT READY: {result}", flush=True)
    except Exception as error:
        update_status(
            run_root,
            state="failed",
            error=repr(error),
            elapsed_seconds=time.monotonic() - start,
        )
        raise


if __name__ == "__main__":
    main()
