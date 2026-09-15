"""Atomic artifacts, reproducible run manifests, and progress reporting."""
from __future__ import annotations

import fcntl
import hashlib
import json
import os
import subprocess
import time
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import numpy as np


def serial(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    if isinstance(value, Path):
        return str(value)
    raise TypeError(type(value).__name__)


def save_json(path: Path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + f'.{os.getpid()}.tmp')
    temporary.write_text(json.dumps(value, default=serial, allow_nan=False, indent=2) + '\n')
    temporary.replace(path)


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def begin_run(out: Path, config: dict, dataset: dict, root: Path, expected_tasks: int):
    out.mkdir(parents=True, exist_ok=True)
    lock = (out / '.run.lock').open('w')
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    paths = sorted((root / 'projects/unify_tfm').rglob('*.py'))
    paths += sorted((root / 'projects/uni_pe').rglob('*.py'))
    paths += [root / 'workspace/xudongran/experiments/hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py',
              root / 'workspace/xudongran/experiments/cross_literature_calibration/numeric_clean.py']
    code_hash = hashlib.sha256(b''.join(p.read_bytes() for p in paths if p.is_file())).hexdigest()
    payload = {'config': config, 'dataset': dataset, 'code_sha256': code_hash}
    if config.get('model_path'):
        payload['model_sha256'] = hashlib.sha256(Path(config['model_path']).read_bytes()).hexdigest()
    signature = hashlib.sha256(json.dumps(payload, sort_keys=True, default=serial).encode()).hexdigest()
    manifest_path = out / 'manifest.json'
    if manifest_path.exists():
        existing = json.loads(manifest_path.read_text())
        if existing['run_signature'] != signature:
            raise ValueError('Output contains a different data/config/code run; choose a new --output')
    else:
        save_json(manifest_path, {
            **payload, 'run_signature': signature, 'created_at': utc_now(),
            'git_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
            'versions': {x: version(x) for x in ['torch', 'tabpfn', 'numpy', 'pandas', 'scikit-learn']},
            'expected_tasks': expected_tasks, 'cuda_visible_devices': os.environ.get('CUDA_VISIBLE_DEVICES'),
        })
    save_json(out / 'started.json', {'started_at': utc_now(), 'pid': os.getpid(), 'expected_tasks': expected_tasks})
    return lock


def progress(out: Path, gpu: int, completed: int, total: int, started: float, task: str, *, restored: int = 0):
    elapsed = time.perf_counter() - started
    item = {'gpu': gpu, 'pid': os.getpid(), 'completed_tasks': completed, 'total_tasks': total,
            'restored_tasks': restored, 'executed_tasks': completed - restored,
            'elapsed_seconds': elapsed, 'last_task': task, 'updated_at': utc_now(),
            'estimated_remaining_seconds': elapsed / (completed - restored) * (total - completed)
            if completed > restored else (0 if completed == total else None)}
    save_json(out / f'progress_gpu{gpu}.json', item)
    print(json.dumps(item), flush=True)
