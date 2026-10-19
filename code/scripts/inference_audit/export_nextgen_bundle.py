"""Publish the completed next-generation OptiPrime result package."""
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
from pathlib import Path
import shutil

import numpy as np
import pandas as pd

ROOT = REPOSITORY_ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--run', type=Path, default=ROOT / 'results/nextgen_optiprime_20260915')
    parser.add_argument('--output', type=Path, default=ROOT / '干实验/域适配与迁移/unify-tfm/results/optiprime_nextgen_20260915')
    args = parser.parse_args()
    run, output = args.run.resolve(), args.output.resolve()
    source = run / 'unify_tfm'
    status = json.loads((run / 'exit_status.json').read_text())
    assert status['benchmark_returncode'] == status['verification_returncode'] == 0
    validation = json.loads((source / 'validation.json').read_text())
    assert validation['status'] == 'passed' and validation['evaluations'] == 135
    output.mkdir(parents=True, exist_ok=True)
    # README and the standalone verifier are authored before this exporter runs.
    allowed = {'README.md', 'verify_results.py'}
    if any(file.name not in allowed for file in output.iterdir()):
        raise RuntimeError('Output already contains a result export')

    def copy(src, relative):
        destination = output / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, destination)

    for name in ['manifest.json', 'complete.json', 'validation.json']:
        copy(source / name, 'provenance/' + name)
    for name in ['job.json', 'exit_status.json']:
        copy(run / name, 'provenance/' + name)
    old = ROOT / '干实验/域适配与迁移/unify-tfm/results/optiprime_gpu_20260914'
    for name in ['dataset.json', 'paired_candidates.parquet']:
        copy(old / 'data' / name, 'data/' + name)
    copy(source / 'unify_tfm_benchmark_results.csv', 'evaluations.csv')
    copy(source / 'summary.csv', 'summary.csv')
    copy(source / 'transfer_values.csv', 'transfer_values.csv')
    copy(ROOT / '干实验/域适配与迁移/unify-tfm/NEXTGEN_REAL_EXPERIMENT.md', 'protocol.md')
    for file in sorted((source / 'splits').glob('*.json')):
        copy(file, 'splits/' + file.name)

    evaluations = pd.read_csv(output / 'evaluations.csv')
    prediction_frames = []
    diagnostics = {}
    gates = []
    for record in evaluations.to_dict('records'):
        seed, k, method = int(record['seed']), int(record['k_shot']), record['model']
        task = f'seed{seed}_k{k}_{method}'
        prediction_frames.append(pd.read_parquet(source / 'predictions' / f'{task}.parquet').assign(
            seed=seed, k_shot=k, model=method))
        detail = json.loads((source / 'diagnostics' / f'{task}.json').read_text())
        diagnostics[task] = detail
        if detail.get('gate_status') == 'held_out_group_calibration':
            truth = np.asarray(detail['observed_target_y'])
            gates.append({'seed': seed, 'k_shot': k, 'model': method,
                          'gate_weight': detail['gate_weight'],
                          'validation_transfer_value': detail['transfer_value'],
                          'validation_unified_mae': float(np.abs(truth - detail['unified_validation_predictions']).mean()),
                          'validation_target_mae': float(np.abs(truth - detail['target_validation_predictions']).mean()),
                          'test_mae': record['mae'], 'folds': len(detail['validation_folds'])})
    pd.concat(prediction_frames, ignore_index=True).to_parquet(output / 'predictions.parquet', index=False)
    (output / 'diagnostics.json').write_text(json.dumps(diagnostics, allow_nan=False) + '\n')
    pd.DataFrame(gates).to_csv(output / 'gate_summary.csv', index=False)
    naive = evaluations[evaluations.model == 'tabpfn_naive'][['seed', 'k_shot', 'mae']].rename(columns={'mae': 'naive_mae'})
    pairs = evaluations.merge(naive, on=['seed', 'k_shot'])
    pairs['mae_improvement'] = pairs.naive_mae - pairs.mae
    pairs['relative_mae_improvement_percent'] = pairs.mae_improvement / pairs.naive_mae * 100
    pairs.to_csv(output / 'paired_comparison.csv', index=False)
    files = []
    for file in sorted(output.rglob('*')):
        if file.is_file() and file.name != 'artifact_manifest.json':
            files.append({'path': str(file.relative_to(output)), 'bytes': file.stat().st_size,
                          'sha256': hashlib.sha256(file.read_bytes()).hexdigest()})
    (output / 'artifact_manifest.json').write_text(json.dumps({'files': files}, indent=2) + '\n')
    print(json.dumps({'files': len(files) + 1, 'bytes': sum(f['bytes'] for f in files), 'output': str(output)}))


if __name__ == '__main__':
    main()
