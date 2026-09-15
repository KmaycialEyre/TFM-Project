"""Verify this result package on CPU from a repository checkout."""
import hashlib
import itertools
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
for item in json.loads((HERE / 'artifact_manifest.json').read_text())['files']:
    file = HERE / item['path']
    assert file.stat().st_size == item['bytes'], item['path']
    assert hashlib.sha256(file.read_bytes()).hexdigest() == item['sha256'], item['path']

dataset = json.loads((HERE / 'data/dataset.json').read_text())
workbook = HERE.parents[1] / dataset['raw_workbook_in_repository']
assert hashlib.sha256(workbook.read_bytes()).hexdigest() == dataset['input_sha256']
data = pd.read_parquet(HERE / 'data/paired_candidates.parquet').set_index('candidate_id')
assert len(data) == 8672 and data.index.is_unique
cfg = json.loads((HERE / 'provenance/manifest.json').read_text())['config']
evaluations = pd.read_csv(HERE / 'evaluations.csv')
predictions = pd.read_parquet(HERE / 'predictions.parquet')
diagnostics = json.loads((HERE / 'diagnostics.json').read_text())
keys = ['seed', 'k_shot', 'model']
expected = set(itertools.product(cfg['seeds'], cfg['shots'], cfg['models']))
assert set(evaluations[keys].itertuples(index=False, name=None)) == expected
assert len(evaluations) == len(expected) == 135
assert not predictions.duplicated(keys + ['candidate_id']).any()
assert len(predictions) == evaluations.n_test.sum() == 293805
assert set(predictions[keys].itertuples(index=False, name=None)) == expected
index = evaluations.set_index(keys)
splits = {}
for file in (HERE / 'splits').glob('*.json'):
    split = json.loads(file.read_text())
    splits[split['seed']] = split
    source, test = split['source_row_ids'], split['test_row_ids']
    assert set(data.loc[source, 'locus_id']).isdisjoint(data.loc[test, 'locus_id'])
    assert set(split['shot_order']).issubset(source)

gates = 0
for (seed, k, model), rows in predictions.groupby(keys):
    record = index.loc[(seed, k, model)]
    split = splits[seed]
    assert rows.candidate_id.tolist() == split['test_row_ids']
    measured = data.loc[rows.candidate_id, 'target_percent'].to_numpy(np.float32)
    assert np.array_equal(measured, rows.y_true_percent)
    pred = rows.prediction_percent.to_numpy()
    assert np.isfinite(pred).all()
    assert abs(np.abs(measured - pred).mean() - record.mae) < 1e-5
    assert abs(np.sqrt(np.mean((measured - pred) ** 2)) - record.rmse) < 1e-5
    if np.std(pred) > 0 and np.std(measured) > 0:
        assert abs(spearmanr(measured, pred).statistic - record.spearman_rho) < 1e-8
    else:
        assert pd.isna(record.spearman_rho)
    detail = diagnostics[f'seed{seed}_k{k}_{model}']
    assert detail['query_outcomes_used'] is False
    assert detail['shot_candidate_ids'] == split['shot_order'][:k]
    if detail.get('gate_status') == 'held_out_group_calibration':
        groups = np.asarray(detail['shot_groups'])
        assert groups.tolist() == data.loc[detail['shot_candidate_ids'], 'locus_id'].tolist()
        assert np.array_equal(detail['observed_target_y'],
                              data.loc[detail['shot_candidate_ids'], 'target_percent'].to_numpy(np.float32))
        covered = []
        for fold in detail['validation_folds']:
            train, valid = fold['train_shot_positions'], fold['validation_shot_positions']
            assert sorted(train + valid) == list(range(k))
            assert not set(groups[train]) & set(groups[valid])
            covered.extend(valid)
        assert sorted(covered) == list(range(k))
        assert 0 <= detail['gate_weight'] <= 1
        gates += 1
assert gates == 18

previous = pd.read_parquet(HERE.parent / 'optiprime_gpu_20260914/unify_tfm/predictions.parquet')
paired = predictions.merge(previous, on=keys + ['candidate_id'], suffixes=('_new', '_old'), validate='one_to_one')
assert len(paired) == 130580
assert np.array_equal(paired.y_true_percent_new, paired.y_true_percent_old)
assert np.array_equal(paired.prediction_percent_new, paired.prediction_percent_old)
print('PASS: 135 evaluations; 293,805 predictions; 18 held-out gates; 130,580 exact baseline matches; all file hashes valid.')
