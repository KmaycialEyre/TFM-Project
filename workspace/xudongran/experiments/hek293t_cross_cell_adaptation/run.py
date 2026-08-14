"""Single top-level experiment orchestrator; model logic stays in model files."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from typing import Any

from pipeline.config import ExperimentConfig
from pipeline.io import atomic_json, read_json
from pipeline.notifications import notify
from stages import audit_models
from stages.build_retrieval_cache import run as build_contexts
from stages.prepare_splits import run as prepare
from stages.profile_tfm import profile as profile_tfm
from stages.profile_tfm_per_query import profile as profile_tfm_per_query
from stages.run_tfm import run as run_tfm
from stages.run_tfm_per_query import run as run_tfm_per_query
from stages.run_tfm_shot_sweep import run as run_tfm_shot_sweep
from stages.search_adaptation import search_policy
from stages.smoke_test import run as smoke
from stages.summarize import summarize

MODEL_MODULES = {
    "xgboost": "models.xgboost.run",
    "mlp": "models.mlp.run",
    "oped": "models.oped.run",
    "deepprime": "models.deepprime.run",
    "pridict2_74bp": "models.pridict2_74bp.run",
}


def _model_command(config: ExperimentConfig, model: str, stage: str) -> list[str]:
    return [
        sys.executable,
        "-m",
        MODEL_MODULES[model],
        stage,
        "--config-dir",
        str(config.config_dir),
    ]


def _run_model(config: ExperimentConfig, model: str, stage: str) -> None:
    log = config.run_root / "logs" / f"{model}_{stage}.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    command = [
        sys.executable,
        "-m",
        "pipeline.retry",
        "--config-dir",
        str(config.config_dir),
        "--task",
        f"{model}/{stage}",
        "--",
        *_model_command(config, model, stage),
    ]
    with log.open("a", encoding="utf-8") as handle:
        completed = subprocess.run(
            command,
            cwd=config.root,
            stdout=handle,
            stderr=subprocess.STDOUT,
            env=os.environ.copy(),
            check=False,
        )
    if completed.returncode:
        raise RuntimeError(f"{model}/{stage} exited {completed.returncode}; log={log}")


def _profile_models(config: ExperimentConfig) -> None:
    for model in MODEL_MODULES:
        if config.model(model).get("enabled", False):
            _run_model(config, model, "profile")
    _retry_stage(config, "tabpfn3/profile", lambda: profile_tfm(config))
    if bool(config.experiment["tfm"].get("per_query", {}).get("enabled", False)):
        _retry_stage(
            config,
            "tabpfn3/profile_per_query_pairs",
            lambda: profile_tfm_per_query(config),
        )


def _build_tfm_contexts(config: ExperimentConfig, *, force: bool = False) -> None:
    per_query = config.experiment["tfm"].get("per_query", {})
    methods = (
        ("random",)
        if bool(per_query.get("enabled", False))
        and bool(per_query.get("replace_shared_policy", False))
        else ("random", "policy")
    )
    build_contexts(config, methods=methods, force=force)


def _run_tfm_methods(config: ExperimentConfig, *, force: bool = False) -> None:
    per_query = config.experiment["tfm"].get("per_query", {})
    enabled = bool(per_query.get("enabled", False))
    replace_shared = bool(per_query.get("replace_shared_policy", False))
    run_tfm(
        config,
        methods=("random",) if enabled and replace_shared else ("random", "policy"),
        force=force,
    )
    if enabled:
        run_tfm_per_query(config, force=force)


def _start_lane(
    config: ExperimentConfig, name: str, commands: list[list[str]]
) -> subprocess.Popen[str]:
    script = config.run_root / "runtime" / f"lane_{name}.sh"
    log = config.run_root / "logs" / f"lane_{name}.log"
    script.parent.mkdir(parents=True, exist_ok=True)
    log.parent.mkdir(parents=True, exist_ok=True)
    lines = ["#!/usr/bin/env bash", "set -euo pipefail", f"cd {str(config.root)!r}"]
    for index, command in enumerate(commands):
        wrapped = [
            sys.executable,
            "-m",
            "pipeline.retry",
            "--config-dir",
            str(config.config_dir),
            "--task",
            f"lane/{name}/{index}",
            "--",
            *command,
        ]
        lines.append(" ".join(_shell_quote(value) for value in wrapped))
    script.write_text("\n".join(lines) + "\n", encoding="utf-8")
    script.chmod(0o775)
    handle = log.open("a", encoding="utf-8")
    process = subprocess.Popen(
        [str(script)],
        cwd=config.root,
        stdout=handle,
        stderr=subprocess.STDOUT,
        text=True,
        start_new_session=True,
        env=os.environ.copy(),
    )
    atomic_json(
        config.run_root / "runtime" / f"lane_{name}.json",
        {
            "name": name,
            "pid": process.pid,
            "commands": commands,
            "log": str(log),
            "started_at_unix": time.time(),
        },
    )
    return process


def _shell_quote(value: str) -> str:
    import shlex

    return shlex.quote(value)


def _retry_stage(config: ExperimentConfig, name: str, function: Callable[[], Any]) -> Any:
    attempts = int(config.experiment["runtime"]["max_retries"]) + 1
    for attempt in range(1, attempts + 1):
        try:
            result = function()
            if attempt > 1 and bool(config.experiment["runtime"].get("notify_recovery", True)):
                notify(
                    config.run_root,
                    "task_recovered",
                    "实验阶段恢复成功",
                    f"stage={name}; recovered_on_attempt={attempt}/{attempts}",
                )
            return result
        except BaseException as error:
            if attempt == attempts:
                raise
            delay = min(30 * attempt, 120)
            notify(
                config.run_root,
                "task_retry",
                "实验阶段准备自动重试",
                f"stage={name}; {type(error).__name__}: {error}; next_attempt={attempt + 1}/{attempts}; delay={delay}s",
            )
            time.sleep(delay)
    raise AssertionError("unreachable retry state")


def full(config: ExperimentConfig) -> None:
    free_bytes = shutil.disk_usage(config.root).free
    minimum_free = int(config.experiment["runtime"]["minimum_free_disk_gib"]) * 2**30
    if free_bytes < minimum_free:
        raise RuntimeError(
            f"insufficient free disk for the formal run: {free_bytes / 2**30:.1f} GiB"
        )
    _retry_stage(config, "prepare", lambda: prepare(config))
    _retry_stage(config, "audit", lambda: audit_models.run(config))
    _retry_stage(config, "smoke", lambda: smoke(config))
    _profile_models(config)
    experiment_state_path = config.run_root / "runtime" / "experiment.json"
    if experiment_state_path.is_file():
        experiment_state = read_json(experiment_state_path)
    else:
        experiment_state = {
            "started_at_unix": time.time(),
            "config_dir": str(config.config_dir),
            "free_disk_bytes_at_start": free_bytes,
        }
        atomic_json(experiment_state_path, experiment_state)
    notify(
        config.run_root,
        "experiment_started",
        "HEK293T跨细胞大实验启动",
        f"run_root={config.run_root}; GPUs=4,5; models={','.join(name for name in MODEL_MODULES if config.model(name).get('enabled'))}; resumed={bool(experiment_state.get('launch_count', 0))}",
    )
    experiment_state["launch_count"] = int(experiment_state.get("launch_count", 0)) + 1
    experiment_state["last_launch_at_unix"] = time.time()
    atomic_json(experiment_state_path, experiment_state)
    cpu_commands = [_model_command(config, "xgboost", "full")]
    gpu4_commands = [_model_command(config, "mlp", "full")]
    gpu5_commands = (
        [_model_command(config, "oped", "full")]
        if config.model("oped").get("enabled", False)
        else []
    )
    lanes = {
        "cpu": _start_lane(config, "cpu", cpu_commands),
        "gpu4": _start_lane(config, "gpu4", gpu4_commands),
        "gpu5": _start_lane(config, "gpu5", gpu5_commands),
    }
    # TFM needs GPU 4, so begin it as soon as the MLP lane releases that card.
    gpu4_code = lanes["gpu4"].wait()
    if gpu4_code:
        raise RuntimeError(f"GPU4 MLP lane failed with exit code {gpu4_code}")
    per_query = dict(config.experiment["tfm"].get("per_query", {}))
    if bool(per_query.get("use_policy_search", True)):
        _retry_stage(config, "search_policy", lambda: search_policy(config))
    _retry_stage(config, "build_contexts", lambda: _build_tfm_contexts(config))
    per_query_enabled = bool(per_query.get("enabled", False))
    waited_lanes: set[str] = set()
    if per_query_enabled:
        shared_methods = (
            ("random",)
            if bool(per_query.get("replace_shared_policy", False))
            else ("random", "policy")
        )
        _retry_stage(
            config,
            "run_tfm_shared",
            lambda: run_tfm(config, methods=shared_methods),
        )
        # The per-query runner deliberately uses both allowed GPUs.  Wait for
        # the OPED lane before it claims GPU 5; GPU 4 is already free here.
        gpu5_code = lanes["gpu5"].wait()
        waited_lanes.add("gpu5")
        if gpu5_code:
            raise RuntimeError(f"GPU5 OPED lane failed with exit code {gpu5_code}")
        _retry_stage(
            config,
            "run_tfm_per_query",
            lambda: run_tfm_per_query(config),
        )
    else:
        _retry_stage(config, "run_tfm", lambda: _run_tfm_methods(config))
    gpu4_neural_commands = [
        _model_command(config, name, "full")
        for name in ("deepprime", "pridict2_74bp")
        if config.model(name).get("enabled", False)
    ]
    if gpu4_neural_commands:
        lanes["gpu4_neural"] = _start_lane(config, "gpu4_neural", gpu4_neural_commands)
    for name in ("cpu", "gpu5", "gpu4_neural"):
        if name not in lanes or name in waited_lanes:
            continue
        code = lanes[name].wait()
        if code:
            raise RuntimeError(f"{name} lane failed with exit code {code}")
    _retry_stage(
        config,
        "summarize",
        lambda: summarize(config, allow_partial=False, send_final_bark=True),
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "stage",
        choices=[
            "prepare",
            "audit",
            "smoke",
            "profile",
            "search_policy",
            "contexts",
            "tfm",
            "tfm_per_query",
            "tfm_shot_sweep",
            "summarize",
            "full",
        ],
    )
    parser.add_argument("--config-dir")
    parser.add_argument("--force", action="store_true")
    parser.add_argument("--allow-partial", action="store_true")
    parser.add_argument(
        "--seeds",
        nargs="+",
        type=int,
        help="Run only these configured split seeds (per-query stages).",
    )
    parser.add_argument(
        "--devices",
        nargs="+",
        help="Override configured CUDA devices (per-query stages).",
    )
    args = parser.parse_args()
    config = ExperimentConfig.load(args.config_dir)
    if args.stage == "prepare":
        prepare(config, force=args.force)
    elif args.stage == "audit":
        audit_models.run(config, force=args.force)
    elif args.stage == "smoke":
        smoke(config, force=args.force)
    elif args.stage == "profile":
        _profile_models(config)
    elif args.stage == "search_policy":
        search_policy(config, force=args.force)
    elif args.stage == "contexts":
        _build_tfm_contexts(config, force=args.force)
    elif args.stage == "tfm":
        _run_tfm_methods(config, force=args.force)
    elif args.stage == "tfm_per_query":
        run_tfm_per_query(
            config,
            force=args.force,
            seeds=args.seeds,
            devices=args.devices,
        )
    elif args.stage == "tfm_shot_sweep":
        run_tfm_shot_sweep(
            config,
            force=args.force,
            seeds=args.seeds,
            devices=args.devices,
        )
    elif args.stage == "summarize":
        summarize(
            config,
            allow_partial=args.allow_partial,
            send_final_bark=not args.allow_partial,
            force=args.force,
        )
    elif args.stage == "full":
        try:
            full(config)
        except BaseException as error:
            notify(
                config.run_root,
                "task_failed",
                "HEK293T大实验编排失败",
                f"{type(error).__name__}: {error}; log={config.run_root / 'logs'}",
            )
            raise


if __name__ == "__main__":
    main()
