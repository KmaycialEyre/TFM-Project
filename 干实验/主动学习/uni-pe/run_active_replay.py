#!/usr/bin/env python3
"""Real OptiPrime HEK293T -> HeLa replay with GPU TabPFN and hidden target outcomes.

python 干实验/主动学习/uni-pe/run_active_replay.py --output results/ --gpus 1 2
"""
from __future__ import annotations

from unify_tfm.inference.tabpfn import default_weights

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd

ROOT = REPOSITORY_ROOT
sys.path[:0] = [str(Path(__file__).parent / 'src'), str(ROOT / 'code/src')]
from uni_pe.active_bo.real_replay import STRATEGIES, run_replay
from unify_tfm.datasets.optiprime import FEATURES, default_data_path, eligible_pools, load_optiprime
from unify_tfm.inference.tabpfn import TabPFNEngine, default_weights
from unify_tfm.runtime import begin_run, progress, save_json, utc_now


def worker(gpu, pools, cfg, out_string):
    out = Path(out_string)
    started = time.perf_counter()
    engine = TabPFNEngine(device=f'cuda:{gpu}', model_path=cfg['model_path'],
                         n_estimators=cfg['n_estimators'], backend=cfg['backend'])
    total = len(pools) * len(cfg['seeds']) * len(cfg['strategies'])
    done = 0
    restored = 0
    records = []
    for group, frame in pools:
        X = frame[FEATURES].to_numpy(np.float32)
        cheap = frame['source_percent'].to_numpy(np.float32)
        target = frame['target_percent'].to_numpy(np.float32)
        ids = frame['candidate_id'].tolist()
        group_key = hashlib.sha256(group.encode()).hexdigest()[:16]
        for seed in cfg['seeds']:
            for strategy in cfg['strategies']:
                key = f'{group_key}_seed{seed}_{strategy}'
                path = out / 'tasks' / f'{key}.json'
                if path.exists():
                    result = json.loads(path.read_text())
                    restored += 1
                else:
                    tick = time.perf_counter()
                    result = run_replay(X, cheap, target, ids, strategy, cfg['batch_size'],
                                        cfg['rounds'], seed, engine)
                    result.update({'locus_id': group, 'seed': seed, 'strategy': strategy,
                                   'n_candidates': len(X), 'device': f'cuda:{gpu}' if strategy not in {'random', 'cheap_greedy'} else 'cpu',
                                   'runtime_sec': time.perf_counter() - tick})
                    save_json(path, result)
                records.append({k: v for k, v in result.items() if k != 'trajectories'})
                done += 1
                progress(out, gpu, done, total, started, key, restored=restored)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('results'))
    parser.add_argument('--data', type=Path, default=default_data_path(ROOT))
    parser.add_argument('--gpus', nargs='+', type=int, choices=[0, 1, 2], default=[0, 1, 2])
    parser.add_argument('--n-loci', type=int, default=0, help='0 uses all eligible measured groups')
    parser.add_argument('--min-candidates', type=int, default=30)
    parser.add_argument('--seeds', nargs='+', type=int, default=[42, 123, 456])
    parser.add_argument('--batch-size', type=int, default=4)
    parser.add_argument('--rounds', type=int, default=5, help='Includes the common initial batch')
    parser.add_argument('--strategies', nargs='+', choices=STRATEGIES, default=STRATEGIES)
    parser.add_argument('--model-path', type=Path, default=default_weights())
    parser.add_argument('--n-estimators', type=int, default=8)
    parser.add_argument('--backend', choices=['resident', 'public'], default='resident')
    args = parser.parse_args()
    if min(args.batch_size, args.rounds, args.n_estimators, args.min_candidates) < 1 or args.n_loci < 0:
        parser.error('Invalid replay limits')
    for name in ['gpus', 'seeds', 'strategies']:
        if len(set(getattr(args, name))) != len(getattr(args, name)):
            parser.error(f'Duplicate --{name} values')
    frame, provenance = load_optiprime(args.data)
    pools = eligible_pools(frame, args.min_candidates, args.n_loci)
    if min(len(part) for _, part in pools) < args.batch_size * args.rounds:
        parser.error('Replay budget exceeds the smallest pool; reduce --rounds/--batch-size')
    provenance.update({'eligible_loci': len(pools), 'eligible_candidates': sum(len(f) for _, f in pools)})
    cfg = {k: str(v.resolve()) if isinstance(v, Path) else v for k, v in vars(args).items()}
    cfg.update({'precision': 'float32', 'initial_policy': 'common top source batch',
                'constant_feature_policy': 'observed outcome mean and empirical 10th-90th percentile half-width; explicit per-round backend annotation',
                'uncertainty': 'central 80% predictive interval half-width',
                'target_access': 'observed batches only; full target vector is simulator/evaluation-only',
                'conflict_weight': '(1 - observed source/target Spearman)/2, >=4 variable observations; heuristic, not a calibrated probability',
                'unavailable_biophysics': 'No fabricated lambda/r/true-trap inputs; RIC and calibrated PCS not evaluated',
                'target_only_control': 'target_only_ucb uses only already observed HeLa measurements',
                'standard_ucb_and_mechanism': 'same HEK293T source data and observed HeLa context'})
    out = args.output.resolve() / 'uni_pe'
    expected = len(pools) * len(args.seeds) * len(args.strategies)
    lock = begin_run(out, cfg, provenance, ROOT, expected)
    save_json(out / 'pools.json', [{'locus_id': g, 'candidate_ids': f.candidate_id.tolist()} for g, f in pools])
    print(f'Real OptiPrime: {len(pools)} loci, {provenance["eligible_candidates"]} candidates, {expected} replays; GPUs {args.gpus}', flush=True)
    records = []
    with ProcessPoolExecutor(max_workers=len(args.gpus), mp_context=mp.get_context('spawn')) as executor:
        futures = [executor.submit(worker, gpu, pools[i::len(args.gpus)], cfg, str(out))
                   for i, gpu in enumerate(args.gpus) if pools[i::len(args.gpus)]]
        for future in futures:
            records.extend(future.result())
    df = pd.DataFrame(records).sort_values(['locus_id', 'seed', 'strategy'])
    if len(df) != expected:
        raise RuntimeError('Incomplete replay results')
    df.to_csv(out / 'uni_pe_replay_summary.csv', index=False)
    df.groupby('strategy')[['final_best', 'regret', 'success_top10']].agg(['mean', 'std']).to_csv(out / 'uni_pe_performance_pivot.csv')
    trajectories = []
    for path in sorted((out / 'tasks').glob('*.json')):
        result = json.loads(path.read_text())
        for row in result['trajectories']:
            trajectories.append({'locus_id': result['locus_id'], 'seed': result['seed'],
                                 'strategy': result['strategy'], **row})
    pd.DataFrame(trajectories).to_parquet(out / 'uni_pe_trajectories.parquet', index=False)
    save_json(out / 'complete.json', {'completed_at': utc_now(), 'replays': len(df),
                                     'selected_candidates': int(df.n_observed.sum()), 'synthetic': False})
    print(f'COMPLETE: {out}', flush=True)
    lock.close()


if __name__ == '__main__':
    main()
