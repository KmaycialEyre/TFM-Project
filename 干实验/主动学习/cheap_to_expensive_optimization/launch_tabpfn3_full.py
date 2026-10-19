"""Detached four-GPU launcher with a lock and completion/failure notification."""

import sys

from tfm_pe.paths import REPOSITORY_ROOT

import concurrent.futures
import datetime
import fcntl
import json
import os
import subprocess
from pathlib import Path

ROOT = REPOSITORY_ROOT
EXP = Path(__file__).resolve().parent
OUT = EXP / "results/tabpfn3_full179_20260910"
PYTHON = sys.executable


def worker(gpu):
    with (OUT / f"gpu{gpu}.log").open("ab") as log:
        subprocess.run(
            [
                PYTHON,
                str(EXP / "run_tabpfn3_full.py"),
                "run",
                "--output",
                str(OUT),
                "--device",
                f"cuda:{gpu}",
                "--shard",
                str(gpu),
            ],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


def main():
    lock = (OUT / "run.lock").open("w")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    (OUT / "launch_record.json").write_text(
        json.dumps(
            {
                "pid": os.getpid(),
                "physical_gpus": [0, 1, 2, 3],
                "started_at": datetime.datetime.now().astimezone().isoformat(),
            },
            indent=2,
        )
    )
    status = 1
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
            for future in [executor.submit(worker, gpu) for gpu in range(4)]:
                future.result()
        subprocess.run(
            [PYTHON, str(EXP / "run_tabpfn3_full.py"), "collect", "--output", str(OUT)],
            cwd=ROOT,
            check=True,
        )
        status = 0
    finally:
        (OUT / "exit_code").write_text(str(status))
        endpoint = os.environ.get("BARK_ENDPOINT")
        if endpoint:
            payload = json.dumps(
                {
                    "title": "TabPFN3 全179位点已完成"
                    if status == 0
                    else "TabPFN3 全179位点需要检查",
                    "body": "0、1、2、3卡任务已结束，请查看结果目录。",
                },
                ensure_ascii=False,
            )
            subprocess.run(
                [
                    "curl",
                    "--silent",
                    "--show-error",
                    "--max-time",
                    "15",
                    "-X",
                    "POST",
                    endpoint,
                    "-H",
                    "Content-Type: application/json",
                    "--data",
                    payload,
                ],
                check=False,
            )


if __name__ == "__main__":
    main()
