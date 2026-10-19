"""Detached GPU experiments, with durable PIDs, logs, and exit status."""

from tfm_pe.paths import REPOSITORY_ROOT
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = REPOSITORY_ROOT
PYTHON = sys.executable
JOBS = {
    'benchmark': ['干实验/域适配与迁移/unify-tfm/run_real_benchmark.py', '--gpus', '0'],
    'replay': ['干实验/主动学习/uni-pe/run_active_replay.py', '--gpus', '1', '2'],
}


def environment():
    env = os.environ.copy()
    for key in ['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']:
        env.pop(key, None)
    env.update(NO_PROXY='*', no_proxy='*', HF_ENDPOINT='https://hf-mirror.com',
               PIP_INDEX_URL='https://mirrors.aliyun.com/pypi/simple',
               UV_DEFAULT_INDEX='https://mirrors.aliyun.com/pypi/simple',
               CUDA_VISIBLE_DEVICES='0,1,2', OMP_NUM_THREADS='4', MKL_NUM_THREADS='4',
               OPENBLAS_NUM_THREADS='4', PYTHONUNBUFFERED='1',
               TABPFN_MODEL_CACHE_DIR=os.environ.get('TABPFN_MODEL_CACHE_DIR', str(ROOT / '本地资源/模型/checkpoints/TabPFN')))
    return env


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, default=ROOT / '干实验/域适配与迁移/unify-tfm/runs/reorganized_20261019')
    parser.add_argument('--worker', choices=list(JOBS))
    parser.add_argument('--gpus', nargs='+', type=int, choices=[0, 1, 2])
    args = parser.parse_args()
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    env = environment()
    if args.worker:
        job = JOBS[args.worker]
        if args.gpus is not None:
            job = [job[0], '--gpus', *map(str, args.gpus)]
        command = [PYTHON, *job, '--output', str(out)]
        result = subprocess.run(command, cwd=ROOT, env=env)
        (out / f'{args.worker}.exit_code').write_text(str(result.returncode) + '\n')
        (out / f'{args.worker}.exit_status.json').write_text(json.dumps({
            'returncode': result.returncode, 'ended_at': datetime.now(timezone.utc).isoformat(),
            'command': command,
        }, indent=2))
        raise SystemExit(result.returncode)
    if (out / 'jobs.json').exists():
        raise RuntimeError('This launch already has job records; inspect them before resuming')
    records = {}
    for name in JOBS:
        with (out / f'{name}.log').open('ab', buffering=0) as log:
            proc = subprocess.Popen([PYTHON, str(Path(__file__).resolve()), '--output', str(out),
                                     '--worker', name], cwd=ROOT, env=env,
                                    stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                    start_new_session=True)
        records[name] = {'pid': proc.pid, 'log': str(out / f'{name}.log'),
                         'command': [PYTHON, *JOBS[name], '--output', str(out)]}
    records['started_at'] = datetime.now(timezone.utc).isoformat()
    (out / 'jobs.json').write_text(json.dumps(records, indent=2))
    print(json.dumps(records, indent=2), flush=True)


if __name__ == '__main__':
    main()
