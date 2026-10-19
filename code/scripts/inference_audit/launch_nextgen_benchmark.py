"""Launch the frozen OptiPrime matrix with durable logs and final verification."""
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime, timezone

from launch_real_experiments import environment

ROOT = REPOSITORY_ROOT


def now():
    return datetime.now(timezone.utc).isoformat()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=ROOT / 'results/nextgen_optiprime_20260915')
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    command = [sys.executable, str(ROOT / '干实验/域适配与迁移/unify-tfm/run_real_benchmark.py'),
               '--output', str(out), '--gpus', '0', '1', '2',
               '--seeds', '42', '123', '456', '--shots', '1', '2', '4', '8', '16',
               '--context-budget', '512', '--n-estimators', '8', '--gate-folds', '4']
    env = environment()
    if args.worker:
        code = subprocess.run(command, cwd=ROOT, env=env).returncode
        verification_code = None
        if code == 0:
            verification_code = subprocess.run([
                sys.executable, str(ROOT / 'code/scripts/inference_audit/validate_nextgen_results.py'),
                str(out / 'unify_tfm'),
            ], cwd=ROOT, env=env).returncode
        status = {'benchmark_returncode': code, 'verification_returncode': verification_code,
                  'ended_at': now(), 'command': command}
        temporary = out / f'exit_status.{os.getpid()}.tmp'
        temporary.write_text(json.dumps(status, indent=2) + '\n')
        temporary.replace(out / 'exit_status.json')
        raise SystemExit(code or verification_code or 0)

    receipt = out / 'job.json'
    with receipt.open('x') as handle:
        with (out / 'benchmark.log').open('ab', buffering=0) as log:
            process = subprocess.Popen(
                [sys.executable, str(Path(__file__).resolve()), '--output', str(out), '--worker'],
                cwd=ROOT, env=env, stdin=subprocess.DEVNULL, stdout=log,
                stderr=subprocess.STDOUT, start_new_session=True,
            )
        record = {'pid': process.pid, 'started_at': now(), 'command': command,
                  'log': str(out / 'benchmark.log'),
                  'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip()}
        handle.write(json.dumps(record, indent=2) + '\n')
    print(json.dumps(record, indent=2))


if __name__ == '__main__':
    main()
