"""Package measured experiment results into a compact, analysis-ready Git directory."""

from tfm_pe.paths import REPOSITORY_ROOT
import hashlib
import json
import shutil
import sys
from pathlib import Path

import pandas as pd

ROOT = REPOSITORY_ROOT
sys.path.insert(0, str(ROOT / 'code/src'))
from unify_tfm.datasets.optiprime import FEATURES, GROUP, default_data_path, load_optiprime
from unify_tfm.runtime import save_json

benchmark = ROOT / 'results/real_gpu_20260914/unify_tfm'
replay = ROOT / 'results/real_gpu_20260914_recovery/uni_pe'
out = ROOT / '干实验/域适配与迁移/unify-tfm/results/optiprime_gpu_20260914'
if out.exists():
    raise RuntimeError(f'Bundle already exists: {out}')
for folder in ['data', 'unify_tfm/splits', 'uni_pe', 'provenance', 'validation']:
    (out / folder).mkdir(parents=True, exist_ok=True)

frame, provenance = load_optiprime(default_data_path(ROOT))
columns = ['candidate_id', GROUP, 'Design category', *FEATURES, 'source_percent', 'target_percent']
frame[columns].rename(columns={GROUP: 'locus_id', 'Design category': 'design_category'}).to_parquet(
    out / 'data/paired_candidates.parquet', index=False)
save_json(out / 'data/dataset.json', {
    **provenance,
    'raw_workbook_in_repository': '干实验/主动学习/cheap_to_expensive_optimization/raw/41587_2026_3261_MOESM3_ESM.xlsx',
})

evaluations = pd.read_csv(benchmark / 'unify_tfm_benchmark_results.csv')
evaluations.to_csv(out / 'unify_tfm/evaluations.csv', index=False)
evaluations.groupby(['k_shot', 'model']).agg(
    repetitions=('seed', 'size'), mae_mean=('mae', 'mean'), mae_std=('mae', 'std'),
    rmse_mean=('rmse', 'mean'), spearman_mean=('spearman_rho', 'mean'),
).reset_index().to_csv(out / 'unify_tfm/summary.csv', index=False)
predictions = []
for path in sorted((benchmark / 'predictions').glob('*.parquet')):
    metrics = json.loads((benchmark / 'tasks' / f'{path.stem}.json').read_text())
    rows = pd.read_parquet(path)
    rows['seed'] = metrics['seed']
    rows['k_shot'] = metrics['k_shot']
    rows['model'] = metrics['model']
    predictions.append(rows)
pd.concat(predictions, ignore_index=True).to_parquet(out / 'unify_tfm/predictions.parquet', index=False)
shutil.copy2(benchmark / 'transfer_values.csv', out / 'unify_tfm/transfer_values.csv')
for path in (benchmark / 'splits').glob('*.json'):
    shutil.copy2(path, out / 'unify_tfm/splits' / path.name)

replays = pd.read_csv(replay / 'uni_pe_replay_summary.csv')
replays.to_csv(out / 'uni_pe/replays.csv', index=False)
replays.groupby('strategy').agg(
    replays=('seed', 'size'), mean_best_percent=('final_best', 'mean'),
    mean_regret_percentage_points=('regret', 'mean'), success_rate=('success_top10', 'mean'),
    escape_fraction=('escape_round', lambda s: s.notna().mean()),
).reset_index().to_csv(out / 'uni_pe/summary.csv', index=False)
rounds = pd.read_parquet(replay / 'uni_pe_trajectories.parquet')
rounds.to_parquet(out / 'uni_pe/rounds.parquet', index=False)
rounds.groupby(['strategy', 'round']).agg(
    replays=('seed', 'size'), mean_best_percent=('best_efficiency_percent', 'mean'),
    observed_candidates=('n_observed', 'first'),
).reset_index().to_csv(out / 'uni_pe/round_summary.csv', index=False)
selections = []
for row in rounds.to_dict('records'):
    base = {'locus_id': row['locus_id'], 'seed': row['seed'], 'strategy': row['strategy'],
            'round': row['round'], 'best_after_batch_percent': row['best_efficiency_percent'],
            'prediction_backend': row.get('prediction_backend')}
    for j, (candidate, measured) in enumerate(zip(row['selected_ids'], row['revealed_percent'])):
        selections.append({**base, 'position_in_batch': j,
                           'measurement_number': row['round'] * 4 + j + 1,
                           'candidate_id': candidate, 'measured_target_percent': measured})
pd.DataFrame(selections).to_parquet(out / 'uni_pe/selections.parquet', index=False)
shutil.copy2(replay / 'pools.json', out / 'uni_pe/pools.json')

for source, name in [
    (benchmark / 'manifest.json', 'benchmark_manifest.json'),
    (benchmark / 'complete.json', 'benchmark_complete.json'),
    (ROOT / 'results/real_gpu_20260914/benchmark.exit_status.json', 'benchmark_exit.json'),
    (replay / 'manifest.json', 'replay_manifest.json'),
    (replay / 'complete.json', 'replay_complete.json'),
    (replay.parent / 'replay.exit_status.json', 'replay_exit.json'),
    (replay / 'recovery_provenance.json', 'recovery_provenance.json'),
]:
    shutil.copy2(source, out / 'provenance' / name)
for source in [replay.parent / 'final_validation.json',
               ROOT / 'results/preflight_20260914/real_gpu_validation.json',
               ROOT / 'results/preflight_20260914/smoke_artifact_validation.json']:
    shutil.copy2(source, out / 'validation' / source.name)
print(json.dumps({'bundle': str(out), 'benchmark_evaluations': len(evaluations),
                  'replays': len(replays), 'rounds': len(rounds), 'selections': len(selections),
                  'bytes_before_documentation': sum(p.stat().st_size for p in out.rglob('*') if p.is_file())}, indent=2))
