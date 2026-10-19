"""Verify measured outcomes, split boundaries, gate records and prior baselines."""
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import itertools
import json
from pathlib import Path
import sys

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = REPOSITORY_ROOT
sys.path.insert(0, str(ROOT / 'code/src'))
from unify_tfm.datasets.optiprime import GROUP, load_optiprime
from unify_tfm.adaptation.residual_gate import DynamicAttentionGate
from unify_tfm.runtime import save_json, utc_now


def validate(out):
    manifest = json.loads((out / 'manifest.json').read_text())
    cfg = manifest['config']
    frame, provenance = load_optiprime(Path(cfg['data']))
    assert provenance == manifest['dataset'], 'Raw input provenance changed'
    lookup = frame.set_index('candidate_id')
    evaluations = pd.read_csv(out / 'unify_tfm_benchmark_results.csv')
    expected = set(itertools.product(cfg['seeds'], cfg['shots'], cfg['models']))
    actual = set(evaluations[['seed', 'k_shot', 'model']].itertuples(index=False, name=None))
    assert len(evaluations) == len(expected) and actual == expected
    gate_count = prediction_count = 0
    all_predictions = []
    splits = {}
    for seed in cfg['seeds']:
        split = json.loads((out / 'splits' / f'seed_{seed}.json').read_text())
        splits[seed] = split
        source_ids, test_ids = split['source_row_ids'], split['test_row_ids']
        assert len(set(source_ids)) == len(source_ids)
        assert len(set(test_ids)) == len(test_ids)
        assert not set(source_ids) & set(test_ids)
        assert not set(lookup.loc[source_ids, GROUP]) & set(lookup.loc[test_ids, GROUP])
        assert set(split['shot_order']) <= set(source_ids)
        assert set(split['naive_context_ids']) <= set(source_ids)
        assert set(split['bfqc_context_ids']) <= set(source_ids)

    for record in evaluations.to_dict('records'):
        seed, k, method = int(record['seed']), int(record['k_shot']), record['model']
        task = f'seed{seed}_k{k}_{method}'
        predictions = pd.read_parquet(out / 'predictions' / f'{task}.parquet')
        details = json.loads((out / 'diagnostics' / f'{task}.json').read_text())
        split = splits[seed]
        assert predictions.candidate_id.tolist() == split['test_row_ids']
        assert len(predictions) == int(record['n_test'])
        measured = lookup.loc[predictions.candidate_id, 'target_percent'].to_numpy(np.float32)
        assert np.array_equal(measured, predictions.y_true_percent.to_numpy())
        assert predictions['group'].tolist() == lookup.loc[predictions.candidate_id, GROUP].tolist()
        pred = predictions.prediction_percent.to_numpy()
        assert np.isfinite(pred).all()
        assert np.isclose(np.abs(measured - pred).mean(), record['mae'], atol=1e-7)
        assert np.isclose(np.sqrt(np.mean((measured - pred) ** 2)), record['rmse'], atol=1e-7)
        if np.std(pred) > 0 and np.std(measured) > 0:
            assert np.isclose(spearmanr(measured, pred).statistic, record['spearman_rho'], atol=1e-9)
        else:
            assert pd.isna(record['spearman_rho'])
        assert details['query_outcomes_used'] is False
        shot_ids = split['shot_order'][:k]
        assert details['shot_candidate_ids'] == shot_ids
        if details.get('gate_status') == 'held_out_group_calibration':
            groups = np.asarray(details['shot_groups'])
            assert groups.tolist() == lookup.loc[shot_ids, GROUP].tolist()
            yshot = lookup.loc[shot_ids, 'target_percent'].to_numpy(np.float32)
            assert np.array_equal(yshot, details['observed_target_y'])
            covered = []
            for fold in details['validation_folds']:
                train = fold['train_shot_positions']
                validation = fold['validation_shot_positions']
                assert sorted(train + validation) == list(range(k))
                assert not set(groups[train]) & set(groups[validation])
                covered.extend(validation)
            assert sorted(covered) == list(range(k))
            decision = DynamicAttentionGate().compute_gate(
                yshot, np.asarray(details['unified_validation_predictions']),
                np.asarray(details['target_validation_predictions']),
            )
            assert np.isclose(decision.gate_weight, details['gate_weight'], atol=1e-12)
            gate_count += 1
        for index in details.get('selected_source_indices', []):
            assert 0 <= index < len(split['source_row_ids'])
        prediction_count += len(predictions)
        all_predictions.append(predictions.assign(seed=seed, k_shot=k, model=method))

    baseline_report = {'status': 'not_applicable_to_query_subset'}
    previous_root = ROOT / '干实验/域适配与迁移/unify-tfm/results/optiprime_gpu_20260914/unify_tfm'
    if cfg['max_test_rows'] == 0 and previous_root.is_dir():
        previous = pd.read_parquet(previous_root / 'predictions.parquet')
        current = pd.concat(all_predictions, ignore_index=True)
        keys = ['candidate_id', 'seed', 'k_shot', 'model']
        common = current.merge(previous, on=keys, suffixes=('_current', '_previous'), validate='one_to_one')
        expected_previous = previous[
            previous.seed.isin(cfg['seeds']) & previous.k_shot.isin(cfg['shots'])
            & previous.model.isin(cfg['models'])
        ]
        assert len(common) == len(expected_previous), 'Missing prior-baseline prediction pairs'
        assert np.array_equal(common.y_true_percent_current, common.y_true_percent_previous)
        for seed in cfg['seeds']:
            old_split = previous_root / 'splits' / f'seed_{seed}.json'
            if old_split.exists():
                old = json.loads(old_split.read_text())
                for key in ['source_row_ids', 'test_row_ids', 'naive_context_ids', 'bfqc_context_ids']:
                    assert splits[seed][key] == old[key], f'Changed previous {key}'
                limit = min(len(old['shot_order']), len(splits[seed]['shot_order']))
                assert splits[seed]['shot_order'][:limit] == old['shot_order'][:limit]
        delta = np.abs(common.prediction_percent_current - common.prediction_percent_previous)
        assert np.allclose(common.prediction_percent_current, common.prediction_percent_previous,
                           rtol=0, atol=1e-4), f'Prior baseline changed: max delta {delta.max()}'
        baseline_report = {'status': 'passed', 'compared_predictions': len(common),
                           'max_absolute_difference': float(delta.max()) if len(delta) else 0.0}
    report = {'status': 'passed', 'validated_at': utc_now(), 'evaluations': len(expected),
              'predictions': prediction_count, 'calibrated_gates': gate_count,
              'query_labels_match_raw_measurements': True, 'source_test_groups_disjoint': True,
              'gate_validation_groups_excluded': True, 'prior_baseline_comparison': baseline_report}
    save_json(out / 'validation.json', report)
    print(json.dumps(report, indent=2))
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path, help='The run directory containing manifest.json')
    validate(parser.parse_args().output.resolve())
