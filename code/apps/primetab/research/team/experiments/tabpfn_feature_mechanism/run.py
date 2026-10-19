"""Command-line orchestrator for the feature-mechanism exploration."""

from __future__ import annotations

import argparse
import multiprocessing as mp
import os
import subprocess
from urllib.parse import quote
from urllib.request import urlopen

from analysis import analyze
from config import MechanismConfig
from inference import run_lane


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=None)
    subparsers = parser.add_subparsers(dest="command", required=True)

    run_parser = subparsers.add_parser("run", help="run all configured cells and analyze")
    run_parser.add_argument("--cells", nargs="+")
    run_parser.add_argument("--devices", nargs="+")
    run_parser.add_argument("--force", action="store_true")

    analyze_parser = subparsers.add_parser("analyze", help="reanalyze completed predictions")
    analyze_parser.add_argument("--cells", nargs="+")

    smoke_parser = subparsers.add_parser("smoke", help="small GPU integration run")
    smoke_parser.add_argument("--cell", default="HeLa")
    smoke_parser.add_argument("--device", default="cuda:4")
    smoke_parser.add_argument("--queries", type=int, default=8)
    smoke_parser.add_argument("--force", action="store_true")

    subparsers.add_parser("test", help="run CPU unit tests")
    args = parser.parse_args()
    config = MechanismConfig.load(args.config)

    if args.command == "test":
        return subprocess.call(
            [
                str(config.repo_root / ".venv" / "bin" / "pytest"),
                "-q",
                str(config.experiment_root / "tests"),
            ],
            cwd=config.experiment_root,
        )
    if args.command == "analyze":
        summary = analyze(config, cells=args.cells)
        print(summary)
        return 0
    if args.command == "smoke":
        smoke_root = config.experiment_root / "runs" / "smoke"
        run_lane(
            str(config.path),
            str(args.device),
            [str(args.cell)],
            force=bool(args.force),
            query_count=int(args.queries),
            donor_repeats=1,
            run_root_override=str(smoke_root),
        )
        print(f"smoke run complete: {smoke_root}")
        return 0

    cells = list(map(str, args.cells or config.values["sampling"]["cells"]))
    devices = list(map(str, args.devices or config.values["model"]["devices"]))
    _validate_scope(config, cells, devices)
    assignments = [[] for _ in devices]
    for position, cell in enumerate(cells):
        assignments[position % len(devices)].append(cell)
    context = mp.get_context("spawn")
    workers = [
        context.Process(
            target=run_lane,
            name=f"feature-mechanism-{device.replace(':', '-')}",
            args=(str(config.path), device, assignment),
            kwargs={"force": bool(args.force)},
        )
        for device, assignment in zip(devices, assignments, strict=True)
        if assignment
    ]
    try:
        for worker in workers:
            worker.start()
        for worker in workers:
            worker.join()
        failed = [f"{worker.name}={worker.exitcode}" for worker in workers if worker.exitcode]
        if failed:
            raise RuntimeError("GPU worker failed: " + ", ".join(failed))
        summary = analyze(config, cells=cells)
        strongest = summary["strongest_group"]
        interaction = summary["strongest_interaction"]
        _bark(
            "TabPFN特征机制探索完成",
            f"cells={len(cells)}; queries={summary['queries']}; "
            f"最强特征组={strongest['name']} "
            f"(平均变化={100 * strongest['mean_absolute_effect']:.3f}个百分点); "
            f"最强交互={interaction['group_a']}×{interaction['group_b']} "
            f"(非加和变化={100 * interaction['mean_absolute_synergy']:.3f}个百分点); "
            f"报告={summary['report_path']}",
        )
        print(summary)
        return 0
    except BaseException as error:
        _bark(
            "TabPFN特征机制探索失败",
            f"{type(error).__name__}: {error}; run_root={config.run_root}",
        )
        raise


def _validate_scope(config: MechanismConfig, cells: list[str], devices: list[str]) -> None:
    configured_cells = set(map(str, config.values["sampling"]["cells"]))
    if not cells or set(cells) - configured_cells:
        raise ValueError(f"cells must be a non-empty subset of {sorted(configured_cells)}")
    if not devices or len(devices) != len(set(devices)):
        raise ValueError("devices must be non-empty and unique")
    if set(devices) - {"cuda:4", "cuda:5"}:
        raise ValueError("this experiment may use only cuda:4 and cuda:5")


def _bark(title: str, body: str) -> bool:
    base = os.environ.get("BARK_URL", "").rstrip("/")
    if not base:
        return False
    try:
        with urlopen(
            f"{base}/{quote(title, safe='')}/{quote(body, safe='')}",
            timeout=20,
        ) as response:
            return 200 <= int(response.status) < 300
    except Exception:  # noqa: BLE001 - Bark failure must not mask experiment status
        return False


if __name__ == "__main__":
    raise SystemExit(main())
