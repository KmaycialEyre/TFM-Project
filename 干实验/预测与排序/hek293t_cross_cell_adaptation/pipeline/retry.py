"""Run a subprocess with bounded retries and Bark recovery events."""

from __future__ import annotations

import argparse
import subprocess
import time

from .config import ExperimentConfig
from .notifications import notify


def run_with_retries(
    config: ExperimentConfig,
    *,
    task: str,
    command: list[str],
) -> int:
    if not command:
        raise ValueError("retry wrapper received an empty command")
    attempts = int(config.experiment["runtime"]["max_retries"]) + 1
    last_code = 1
    for attempt in range(1, attempts + 1):
        print(f"[retry] task={task} attempt={attempt}/{attempts}", flush=True)
        completed = subprocess.run(command, cwd=config.root, check=False)
        last_code = int(completed.returncode)
        if last_code == 0:
            if attempt > 1 and bool(config.experiment["runtime"].get("notify_recovery", True)):
                notify(
                    config.run_root,
                    "task_recovered",
                    "实验任务恢复成功",
                    f"task={task}; recovered_on_attempt={attempt}/{attempts}",
                )
            return 0
        if attempt < attempts:
            delay = min(30 * attempt, 120)
            notify(
                config.run_root,
                "task_retry",
                "实验任务准备自动重试",
                f"task={task}; exit_code={last_code}; next_attempt={attempt + 1}/{attempts}; delay={delay}s",
            )
            time.sleep(delay)
    notify(
        config.run_root,
        "task_failed",
        "实验任务重试后仍失败",
        f"task={task}; exit_code={last_code}; attempts={attempts}",
    )
    return last_code


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config-dir")
    parser.add_argument("--task", required=True)
    parser.add_argument("command", nargs=argparse.REMAINDER)
    args = parser.parse_args()
    command = list(args.command)
    if command and command[0] == "--":
        command = command[1:]
    config = ExperimentConfig.load(args.config_dir)
    raise SystemExit(run_with_retries(config, task=str(args.task), command=command))


if __name__ == "__main__":
    main()
