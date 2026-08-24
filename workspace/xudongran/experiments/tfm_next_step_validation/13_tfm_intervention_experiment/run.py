from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import subprocess
import sys
import traceback
from pathlib import Path

EXPERIMENT_DIR = Path(__file__).resolve().parent
if str(EXPERIMENT_DIR) in sys.path:
    sys.path.remove(str(EXPERIMENT_DIR))
sys.path.insert(0, str(EXPERIMENT_DIR))

from analysis import analyze
from inference import (
    MechanismConfig,
    audit_scalar_effects,
    audit_true_scalar_effects,
    correct_scalar_predictions,
    correct_true_scalar_outliers,
    run_cell,
)
from utils import atomic_json

DEFAULT_CONFIG = EXPERIMENT_DIR / "configs" / "experiment.yaml"


def _worker(config_path: str, device: str, cells: list[str], force: bool, queue: object) -> None:
    try:
        results = [run_cell(config_path, device, cell, force=force) for cell in cells]
        queue.put({"ok": True, "device": device, "results": results})
    except Exception as error:  # noqa: BLE001 - process boundary must report worker failures
        queue.put(
            {
                "ok": False,
                "device": device,
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        )


def _audit_worker(config_path: str, device: str, cells: list[str], queue: object) -> None:
    try:
        results = [audit_scalar_effects(config_path, device, cell) for cell in cells]
        queue.put({"ok": True, "device": device, "results": results})
    except Exception as error:  # noqa: BLE001 - process boundary must report worker failures
        queue.put(
            {
                "ok": False,
                "device": device,
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        )


def _correct_worker(
    config_path: str, device: str, cells: list[str], force: bool, queue: object
) -> None:
    try:
        results = [
            correct_scalar_predictions(config_path, device, cell, force=force) for cell in cells
        ]
        queue.put({"ok": True, "device": device, "results": results})
    except Exception as error:  # noqa: BLE001 - process boundary must report worker failures
        queue.put(
            {
                "ok": False,
                "device": device,
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        )


def _true_audit_worker(config_path: str, device: str, cells: list[str], queue: object) -> None:
    try:
        results = [audit_true_scalar_effects(config_path, device, cell) for cell in cells]
        queue.put({"ok": True, "device": device, "results": results})
    except Exception as error:  # noqa: BLE001 - process boundary must report worker failures
        queue.put(
            {
                "ok": False,
                "device": device,
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        )


def _true_correct_worker(config_path: str, device: str, cells: list[str], queue: object) -> None:
    try:
        results = [correct_true_scalar_outliers(config_path, device, cell) for cell in cells]
        queue.put({"ok": True, "device": device, "results": results})
    except Exception as error:  # noqa: BLE001 - process boundary must report worker failures
        queue.put(
            {
                "ok": False,
                "device": device,
                "error": repr(error),
                "traceback": traceback.format_exc(),
            }
        )


def _run(config_path: Path, force: bool) -> dict:
    config = MechanismConfig.load(config_path)
    cells = list(map(str, config.values["sampling"]["cells"]))
    devices = list(map(str, config.values["model"]["devices"]))
    assignments = {device: cells[index :: len(devices)] for index, device in enumerate(devices)}
    context = mp.get_context("spawn")
    queue = context.Queue()
    processes = []
    for device, assigned in assignments.items():
        if not assigned:
            continue
        process = context.Process(
            target=_worker,
            args=(str(config_path), device, assigned, force, queue),
            name=f"tfm-intervention-{device.replace(':', '-')}",
        )
        process.start()
        processes.append(process)
    messages = [queue.get() for _ in processes]
    for process in processes:
        process.join()
    failures = [message for message in messages if not message["ok"]]
    if failures:
        details = "\n\n".join(message["traceback"] for message in failures)
        raise RuntimeError(f"intervention worker failed:\n{details}")
    cell_results = [result for message in messages for result in message["results"]]
    summary = analyze(config)
    manifest = {
        "format": "xudongran.tfm_intervention.run.v1",
        "assignments": assignments,
        "cell_results": sorted(cell_results, key=lambda value: value["cell"]),
        "analysis": summary,
    }
    atomic_json(config.run_root / "manifest.json", manifest)
    return manifest


def _test() -> int:
    command = [sys.executable, "-m", "pytest", "-q", str(EXPERIMENT_DIR / "tests")]
    return subprocess.run(command, cwd=EXPERIMENT_DIR, check=False).returncode


def _audit(config_path: Path) -> list[dict]:
    config = MechanismConfig.load(config_path)
    cells = list(map(str, config.values["sampling"]["cells"]))
    devices = list(map(str, config.values["model"]["devices"]))
    assignments = {device: cells[index :: len(devices)] for index, device in enumerate(devices)}
    context = mp.get_context("spawn")
    queue = context.Queue()
    processes = []
    for device, assigned in assignments.items():
        process = context.Process(
            target=_audit_worker,
            args=(str(config_path), device, assigned, queue),
        )
        process.start()
        processes.append(process)
    messages = [queue.get() for _ in processes]
    for process in processes:
        process.join()
    failures = [message for message in messages if not message["ok"]]
    if failures:
        raise RuntimeError("\n\n".join(message["traceback"] for message in failures))
    return [result for message in messages for result in message["results"]]


def _correct(config_path: Path, force: bool) -> dict:
    config = MechanismConfig.load(config_path)
    cells = list(map(str, config.values["sampling"]["cells"]))
    devices = list(map(str, config.values["model"]["devices"]))
    assignments = {device: cells[index :: len(devices)] for index, device in enumerate(devices)}
    context = mp.get_context("spawn")
    queue = context.Queue()
    processes = []
    for device, assigned in assignments.items():
        process = context.Process(
            target=_correct_worker,
            args=(str(config_path), device, assigned, force, queue),
        )
        process.start()
        processes.append(process)
    messages = [queue.get() for _ in processes]
    for process in processes:
        process.join()
    failures = [message for message in messages if not message["ok"]]
    if failures:
        raise RuntimeError("\n\n".join(message["traceback"] for message in failures))
    correction = [result for message in messages for result in message["results"]]
    return {"correction": correction, "analysis": analyze(config)}


def _true_audit(config_path: Path) -> list[dict]:
    config = MechanismConfig.load(config_path)
    cells = list(map(str, config.values["sampling"]["cells"]))
    devices = list(map(str, config.values["model"]["devices"]))
    assignments = {device: cells[index :: len(devices)] for index, device in enumerate(devices)}
    context = mp.get_context("spawn")
    queue = context.Queue()
    processes = []
    for device, assigned in assignments.items():
        process = context.Process(
            target=_true_audit_worker,
            args=(str(config_path), device, assigned, queue),
        )
        process.start()
        processes.append(process)
    messages = [queue.get() for _ in processes]
    for process in processes:
        process.join()
    failures = [message for message in messages if not message["ok"]]
    if failures:
        raise RuntimeError("\n\n".join(message["traceback"] for message in failures))
    return [result for message in messages for result in message["results"]]


def _true_correct(config_path: Path) -> dict:
    config = MechanismConfig.load(config_path)
    cells = list(map(str, config.values["sampling"]["cells"]))
    devices = list(map(str, config.values["model"]["devices"]))
    assignments = {device: cells[index :: len(devices)] for index, device in enumerate(devices)}
    context = mp.get_context("spawn")
    queue = context.Queue()
    processes = []
    for device, assigned in assignments.items():
        process = context.Process(
            target=_true_correct_worker,
            args=(str(config_path), device, assigned, queue),
        )
        process.start()
        processes.append(process)
    messages = [queue.get() for _ in processes]
    for process in processes:
        process.join()
    failures = [message for message in messages if not message["ok"]]
    if failures:
        raise RuntimeError("\n\n".join(message["traceback"] for message in failures))
    corrections = [result for message in messages for result in message["results"]]
    return {"true_scalar_overrides": corrections, "analysis": analyze(config)}


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the TFM intervention experiment")
    parser.add_argument(
        "command",
        choices=["test", "run", "audit", "true-audit", "correct", "true-correct", "analyze"],
    )
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    parser.add_argument("--force", action="store_true")
    arguments = parser.parse_args()
    if arguments.command == "test":
        return _test()
    if arguments.command == "audit":
        print(json.dumps(_audit(arguments.config.resolve()), ensure_ascii=False, indent=2))
        return 0
    if arguments.command == "true-audit":
        print(json.dumps(_true_audit(arguments.config.resolve()), ensure_ascii=False, indent=2))
        return 0
    if arguments.command == "true-correct":
        print(json.dumps(_true_correct(arguments.config.resolve()), ensure_ascii=False, indent=2))
        return 0
    if arguments.command == "correct":
        print(
            json.dumps(
                _correct(arguments.config.resolve(), arguments.force),
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0
    config = MechanismConfig.load(arguments.config)
    if arguments.command == "analyze":
        result = analyze(config)
    else:
        result = _run(arguments.config.resolve(), arguments.force)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
