"""Generate pegRNA candidates and rank them with the frozen HeLa prism policy."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EXPERIMENT = ROOT / 'research/team/experiments/pe2_hela_localshot_policy'


def build_parser():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', required=True, type=Path, help='CSV of edit requests and generation parameters')
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--device', default='cuda:0')
    parser.add_argument('--resources', type=Path, default=ROOT, help='Prepared resource root; see prepare_resources.py')
    parser.add_argument('--pair-batch-size', type=int, default=16)
    parser.add_argument('--generate-only', action='store_true', help='Generate and check candidates on CPU')
    return parser


def run(args):
    import pandas as pd
    source = args.input.resolve()
    output = args.output.resolve()
    resources = args.resources.expanduser().resolve()
    if args.pair_batch_size < 1:
        raise ValueError('pair-batch-size must be positive')
    if output.exists() and any(output.iterdir()):
        raise FileExistsError(f'Output directory must be empty: {output}')
    output.mkdir(parents=True, exist_ok=True)
    env = os.environ.copy()
    env['PYTHONPATH'] = os.pathsep.join(map(str, [ROOT/'src', ROOT/'research/team']))
    env['TABPFN_MODEL_CACHE_DIR'] = str(resources/'models')
    env['TABPFN_ALLOW_CPU_LARGE_DATASET'] = 'true'
    def execute(*arguments):
        subprocess.run([sys.executable, *map(str, arguments)], cwd=ROOT, env=env, check=True)
    execute(EXPERIMENT/'prepare_generation_tasks.py', '--input', source, '--output-dir', output/'tasks')
    tables = []
    errors = []
    for index, task in enumerate(sorted((output/'tasks').glob('task_*.csv')), 1):
        generated = output/'generation'/task.stem
        execute('-m', 'pipelines.generator_ranker', '--input', task, '--generate-only', '--output-dir', generated)
        error = pd.read_parquet(generated/'errors.parquet')
        if len(error):
            error.insert(0, 'source_task_row', index)
            errors.append(error)
        candidates = pd.read_parquet(generated/'candidates.parquet')
        if candidates.empty:
            continue
        if args.generate_only:
            candidates.insert(0, 'source_task_row', index)
            tables.append(candidates)
        else:
            scored = output/'scored'/task.stem
            execute(EXPERIMENT/'score_task.py', '--source-task-row', index,
                    '--generation-dir', generated, '--assets-dir', resources/'data/design_assets',
                    '--neighbor-cache', resources/'data/design_assets/hela_source_neighbors.npz',
                    '--source-scaled', resources/'data/tfm_features/source_scaled.npy',
                    '--transformer', resources/'data/tfm_features/transformer.npz',
                    '--model-path', resources/'models/tabpfn-v3-regressor-v3_default.ckpt',
                    '--selected-k', EXPERIMENT/'results/validation_selected_k.json',
                    '--device', args.device, '--pair-batch-size', args.pair_batch_size,
                    '--output-dir', scored)
            tables.append(pd.read_parquet(scored/'ranked_candidates.parquet'))
    error_table = pd.concat(errors, ignore_index=True) if errors else pd.DataFrame(columns=['source_task_row', 'error'])
    error_table.to_csv(output/'errors.csv', index=False, encoding='utf-8')
    if not tables:
        raise ValueError(f'No candidates were generated; see {output / "errors.csv"}')
    results = pd.concat(tables, ignore_index=True)
    results['candidate_id'] = results['source_task_row'].astype(str) + ':' + results['design_id'].astype(str)
    results['track'] = 'track_2_prime_editing'
    results['model'] = 'generation_only' if args.generate_only else 'prism_hela_localshot16_tabpfn3'
    results['run_version'] = 'primetab_submission_20260919'
    results['prediction_scale'] = 'not_scored' if args.generate_only else 'editing_efficiency_fraction'
    results['uncertainty_status'] = 'not_estimated'
    results['notes'] = 'Generated sequence constraints checked' if args.generate_only else 'Within-task prediction rank; wet-lab outcome pending'
    results.to_csv(output/'results.csv', index=False, encoding='utf-8')
    results.to_parquet(output/'results.parquet', index=False)
    manifest = {'input_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                'task_count': len(list((output/'tasks').glob('task_*.csv'))),
                'candidate_count': len(results), 'generation_errors': len(error_table),
                'mode': 'generate_only' if args.generate_only else 'generate_and_rank',
                'model_loaded': not args.generate_only,
                'context': None if args.generate_only else {'rows': 1000, 'hela_shots': 16, 'same_locus_exclusion': True},
                'outputs': ['results.csv', 'results.parquet', 'errors.csv', 'generation/']}
    (output/'manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
    print(json.dumps(manifest), flush=True)
    if len(error_table):
        raise RuntimeError('Some edit requests failed generation; inspect errors.csv')


if __name__ == '__main__':
    run(build_parser().parse_args())
