
from tfm_pe.paths import REPOSITORY_ROOT
import sys
import concurrent.futures
import datetime
import fcntl
import json
import os
import subprocess
from pathlib import Path

ROOT = REPOSITORY_ROOT
EXP = ROOT / "干实验/主动学习/sousa_cftr_replay"
OUT = EXP / "results/sousa_hek_to_16hbe_20260910" / "reorganized_20261019"
OUT.mkdir(parents=True, exist_ok=True)
PYTHON = sys.executable
lock = (OUT / "run.lock").open("w")
fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
(OUT / "launch_record.json").write_text(
    json.dumps(
        {
            "pid": os.getpid(),
            "started_at": datetime.datetime.now().astimezone().isoformat(),
            "physical_gpus": [0, 1],
        },
        indent=2,
    )
)


def worker(shard):
    with (OUT / f"gpu{shard}.log").open("ab") as log:
        subprocess.run(
            [
                PYTHON,
                str(EXP / "run.py"),
                "run",
                "--output",
                str(OUT),
                "--device",
                f"cuda:{shard}",
                "--shard",
                str(shard),
            ],
            cwd=ROOT,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )


status = 1
try:
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as executor:
        for future in [executor.submit(worker, s) for s in range(2)]:
            future.result()
    subprocess.run(
        [PYTHON, str(EXP / "run.py"), "collect", "--output", str(OUT)], cwd=ROOT, check=True
    )
    status = 0
finally:
    (OUT / "exit_code").write_text(str(status))
    endpoint = os.environ.get("BARK_ENDPOINT")
    if endpoint:
        payload = json.dumps(
            {
                "title": "CFTR 16HBE 回放完成" if status == 0 else "CFTR 16HBE 回放需要检查",
                "body": "两卡运行已结束，请查看结果目录。",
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
