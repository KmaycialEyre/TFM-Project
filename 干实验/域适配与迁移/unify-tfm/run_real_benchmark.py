#!/usr/bin/env python3
"""Real HEK293T -> HeLa benchmark with locus-disjoint tests and GPU TabPFN.

python 干实验/域适配与迁移/unify-tfm/run_real_benchmark.py --output results/ --gpus 0 1 2
"""
from __future__ import annotations

from unify_tfm.inference.tabpfn import default_weights

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import multiprocessing as mp
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = REPOSITORY_ROOT
sys.path.insert(0, str(Path(__file__).parent / 'src'))
from unify_tfm.adaptation.bfqc import BalancedFloorQueryCoverConfig, select_balanced_floor_query_cover
from unify_tfm.adaptation.prior_regularized_attention import regularize_few_shot_predictions
from unify_tfm.benchmarks.baselines import ImportanceWeightedGBDT
from unify_tfm.benchmarks.real_nextgen import RealNextGenPredictor
from unify_tfm.datasets.optiprime import FEATURES, GROUP, default_data_path, load_optiprime, split_groups
from unify_tfm.inference.tabpfn import TabPFNEngine, default_weights, with_domain
from unify_tfm.runtime import begin_run, progress, save_json, utc_now

MODELS = ['iw_gbdt', 'tabpfn_target_only', 'tabpfn_naive', 'unify_tfm',
          'tabpfn_markers', 'unify_ot', 'unify_soft_prompt', 'unify_residual_gate', 'unify_nextgen']


def evaluate_predictions(y, prediction):
    prediction = np.asarray(prediction).reshape(-1)
    if len(y) != len(prediction) or not np.isfinite(prediction).all():
        raise ValueError('Invalid benchmark predictions')
    rho = None
    if np.std(prediction) > 0 and np.std(y) > 0:
        rho = float(spearmanr(y, prediction).statistic)
    return {'mae': float(np.abs(y - prediction).mean()),
            'rmse': float(np.sqrt(np.mean((y - prediction) ** 2))), 'spearman_rho': rho}


def worker(gpu, tasks, frame, cfg, out_string):
    out = Path(out_string)
    started = time.perf_counter()
    engine = TabPFNEngine(device=f'cuda:{gpu}', model_path=cfg['model_path'],
                         n_estimators=cfg['n_estimators'], backend=cfg['backend'])
    total = len(tasks) * len(cfg['shots']) * len(cfg['models'])
    done = 0
    restored = 0
    all_records = []
    for seed in tasks:
        train_idx, test_idx = split_groups(frame, seed, cfg['test_fraction'])
        train = frame.iloc[train_idx].reset_index(drop=True)
        test = frame.iloc[test_idx].reset_index(drop=True)
        rng = np.random.default_rng(seed)
        shot_order = rng.permutation(len(train))
        if cfg['max_test_rows'] and len(test) > cfg['max_test_rows']:
            test = test.iloc[np.sort(rng.choice(len(test), cfg['max_test_rows'], replace=False))].reset_index(drop=True)
        if max(cfg['shots']) > len(train):
            raise ValueError('Shot budget exceeds adaptation pool')
        Xs = train[FEATURES].to_numpy(np.float32)
        ys = train['source_percent'].to_numpy(np.float32)
        Xt = test[FEATURES].to_numpy(np.float32)
        yt = test['target_percent'].to_numpy(np.float32)
        budget = min(cfg['context_budget'], len(train))
        naive_idx = np.sort(rng.choice(len(train), budget, replace=False))
        selected_idx = select_balanced_floor_query_cover(
            Xs, ys, Xt, BalancedFloorQueryCoverConfig(budget=budget, random_state=seed)
        ).indices
        save_json(out / 'splits' / f'seed_{seed}.json', {
            'seed': seed, 'source_and_adaptation_groups': sorted(train[GROUP].unique()),
            'test_groups': sorted(test[GROUP].unique()),
            'source_row_ids': train['candidate_id'].tolist(), 'test_row_ids': test['candidate_id'].tolist(),
            'shot_order': train.iloc[shot_order[:max(cfg['shots'])]]['candidate_id'].tolist(),
            'naive_context_ids': train.iloc[naive_idx]['candidate_id'].tolist(),
            'bfqc_context_ids': train.iloc[selected_idx]['candidate_id'].tolist(),
            'query_features_used_for_bfqc': True, 'query_outcomes_used_for_selection': False,
        })
        for k in cfg['shots']:
            shot_idx = shot_order[:k]
            Xshot = Xs[shot_idx]
            yshot = train.iloc[shot_idx]['target_percent'].to_numpy(np.float32)
            shot_groups = train.iloc[shot_idx][GROUP].to_numpy()
            adapter = RealNextGenPredictor(engine, seed=seed, budget=budget,
                                          max_gate_folds=cfg['gate_folds'])
            for name in cfg['models']:
                task = f'seed{seed}_k{k}_{name}'
                result_file = out / 'tasks' / f'{task}.json'
                prediction_file = out / 'predictions' / f'{task}.parquet'
                diagnostics_file = out / 'diagnostics' / f'{task}.json'
                save_json(out / f'activity_gpu{gpu}.json', {
                    'active_task': task, 'started_at': utc_now(), 'completed_tasks': done,
                    'total_tasks': total, 'gpu': gpu,
                })
                if result_file.exists() and prediction_file.exists() and diagnostics_file.exists():
                    record = json.loads(result_file.read_text())
                    restored += 1
                else:
                    tick = time.perf_counter()
                    diagnostics = {'query_outcomes_used': False}
                    if name == 'iw_gbdt':
                        model = ImportanceWeightedGBDT(n_estimators=50, random_state=seed)
                        model.fit_with_shift(Xs, ys, Xshot) if k >= 2 else model.fit(Xs, ys)
                        preds = model.predict(Xt)
                    elif name == 'tabpfn_target_only':
                        preds, _ = engine.predict_context(Xshot, yshot, Xt, seed=seed)
                    elif name == 'tabpfn_naive':
                        preds, _ = engine.predict_context(np.vstack([Xs[naive_idx], Xshot]),
                                                         np.r_[ys[naive_idx], yshot], Xt, seed=seed)
                    elif name == 'tabpfn_markers':
                        preds, _ = engine.predict_context(
                            np.vstack([with_domain(Xs[naive_idx], False), with_domain(Xshot, True)]),
                            np.r_[ys[naive_idx], yshot], with_domain(Xt, True), seed=seed)
                    elif name == 'unify_tfm':
                        preds, _ = engine.predict_context(
                            np.vstack([with_domain(Xs[selected_idx], False), with_domain(Xshot, True)]),
                            np.r_[ys[selected_idx], yshot], with_domain(Xt, True), seed=seed)
                        preds = regularize_few_shot_predictions(preds, ys, k_shots=k)
                    elif name in {'unify_ot', 'unify_soft_prompt', 'unify_residual_gate', 'unify_nextgen'}:
                        preds, diagnostics = adapter.predict(
                            name, Xs, ys, Xshot, yshot, Xt, naive_idx, shot_groups,
                        )
                    else:
                        raise ValueError(name)
                    diagnostics.setdefault('prediction_kind', 'importance_weighted_gbdt' if name == 'iw_gbdt'
                                           else engine.last_prediction_kind)
                    diagnostics.update(model=name, seed=seed, k_shot=k,
                                       shot_candidate_ids=train.iloc[shot_idx]['candidate_id'].tolist())
                    record = {'dataset': 'optiprime_libmmr', 'source_cell': 'HEK293T_PE2',
                              'target_cell': 'HeLa_PE2', 'seed': seed, 'k_shot': k, 'model': name,
                              'n_source': len(Xs) if name == 'iw_gbdt' else (0 if name == 'tabpfn_target_only' else budget),
                              'n_test': len(Xt), 'n_test_groups': int(test[GROUP].nunique()),
                              'runtime_sec': time.perf_counter() - tick,
                              'device': 'cpu' if name == 'iw_gbdt' else f'cuda:{gpu}',
                              'prediction_kind': diagnostics['prediction_kind'],
                              **evaluate_predictions(yt, preds)}
                    prediction_file.parent.mkdir(parents=True, exist_ok=True)
                    temporary = prediction_file.with_suffix('.tmp.parquet')
                    pd.DataFrame({'candidate_id': test['candidate_id'], 'group': test[GROUP],
                                  'y_true_percent': yt, 'prediction_percent': preds}).to_parquet(temporary, index=False)
                    temporary.replace(prediction_file)
                    save_json(diagnostics_file, diagnostics)
                    save_json(result_file, record)
                all_records.append(record)
                done += 1
                progress(out, gpu, done, total, started, task, restored=restored)
    return all_records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path('results'))
    parser.add_argument('--data', type=Path, default=default_data_path(ROOT))
    parser.add_argument('--gpus', type=int, nargs='+', choices=[0, 1, 2], default=[0, 1, 2])
    parser.add_argument('--shots', type=int, nargs='+', default=[1, 2, 4, 8, 16])
    parser.add_argument('--seeds', type=int, nargs='+', default=[42, 123, 456])
    parser.add_argument('--reps', type=int, help='Optional generated seed count, 42 + 100 * rep')
    parser.add_argument('--models', nargs='+', choices=MODELS, default=MODELS)
    parser.add_argument('--context-budget', type=int, default=512)
    parser.add_argument('--test-fraction', type=float, default=.25)
    parser.add_argument('--max-test-rows', type=int, default=0, help='0 uses every held-out row')
    parser.add_argument('--model-path', type=Path, default=default_weights())
    parser.add_argument('--n-estimators', type=int, default=8)
    parser.add_argument('--backend', choices=['resident', 'public'], default='resident')
    parser.add_argument('--gate-folds', type=int, default=4)
    args = parser.parse_args()
    if args.reps is not None:
        if args.reps < 1:
            parser.error('--reps must be positive')
        args.seeds = [42 + 100 * i for i in range(args.reps)]
    if (min(args.shots) < 1 or args.context_budget < 2 or args.n_estimators < 1
            or not 0 < args.test_fraction < 1 or args.max_test_rows < 0 or args.gate_folds < 2):
        parser.error('Invalid shot, context, estimator, or test limits')
    for name in ['gpus', 'seeds', 'shots', 'models']:
        if len(set(getattr(args, name))) != len(getattr(args, name)):
            parser.error(f'Duplicate --{name} values')
    frame, provenance = load_optiprime(args.data)
    cfg = {k: str(v.resolve()) if isinstance(v, Path) else v for k, v in vars(args).items()}
    cfg['split_policy'] = 'locus-disjoint source/adaptation versus target test; nested random target shots'
    cfg['precision'] = 'float32'
    cfg['gate_protocol'] = 'group_crossfit_v1; target validation groups excluded from target context'
    cfg['query_feature_policy'] = 'unlabeled test features may inform BFQC, OT selection and soft prompts'
    cfg['experiment_protocol'] = 'optiprime_nextgen_20260915_v1'
    out = args.output.resolve() / 'unify_tfm'
    expected = len(args.seeds) * len(args.shots) * len(args.models)
    lock = begin_run(out, cfg, provenance, ROOT, expected)
    print(f'Real OptiPrime: {len(frame)} paired rows; {expected} evaluations; GPUs {args.gpus}', flush=True)
    records = []
    with ProcessPoolExecutor(max_workers=len(args.gpus), mp_context=mp.get_context('spawn')) as executor:
        futures = [executor.submit(worker, gpu, args.seeds[i::len(args.gpus)], frame, cfg, str(out))
                   for i, gpu in enumerate(args.gpus) if args.seeds[i::len(args.gpus)]]
        for future in futures:
            records.extend(future.result())
    df = pd.DataFrame(records).sort_values(['seed', 'k_shot', 'model'])
    if len(df) != expected:
        raise RuntimeError('Incomplete benchmark results')
    df.to_csv(out / 'unify_tfm_benchmark_results.csv', index=False)
    df.groupby(['k_shot', 'model']).agg(
        mae_mean=('mae', 'mean'), mae_std=('mae', 'std'),
        rmse_mean=('rmse', 'mean'), spearman_mean=('spearman_rho', 'mean'),
        evaluations=('mae', 'size'),
    ).to_csv(out / 'summary.csv')
    df.pivot_table(index='k_shot', columns='model', values='mae', aggfunc=['mean', 'std']).to_csv(out / 'unify_tfm_mae_pivot.csv')
    target = df[df.model == 'tabpfn_target_only'][['seed', 'k_shot', 'mae']].rename(columns={'mae': 'target_only_mae'})
    if len(target):
        transfer = df.merge(target, on=['seed', 'k_shot'])
        transfer['transfer_value_mae'] = transfer.target_only_mae - transfer.mae
        transfer.to_csv(out / 'transfer_values.csv', index=False)
    save_json(out / 'complete.json', {'completed_at': utc_now(), 'evaluations': len(df), 'synthetic': False})
    print(f'COMPLETE: {out}', flush=True)
    lock.close()


if __name__ == '__main__':
    main()
