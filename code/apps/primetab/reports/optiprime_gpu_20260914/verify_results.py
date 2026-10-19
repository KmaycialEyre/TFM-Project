"""Verify the published result bundle on CPU from a repository checkout."""
import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

HERE = Path(__file__).resolve().parent
manifest = json.loads((HERE / 'artifact_manifest.json').read_text())
for item in manifest['files']:
    path = HERE / item['path']
    assert path.stat().st_size == item['bytes'], item['path']
    assert hashlib.sha256(path.read_bytes()).hexdigest() == item['sha256'], item['path']

dataset = json.loads((HERE / 'data/dataset.json').read_text())
raw = HERE.parents[1] / dataset['raw_workbook_in_repository']
assert hashlib.sha256(raw.read_bytes()).hexdigest() == dataset['input_sha256']
data = pd.read_parquet(HERE / 'data/paired_candidates.parquet').set_index('candidate_id')
assert len(data) == 8672 and data.index.is_unique
assert np.isfinite(data[['source_percent', 'target_percent']]).all().all()

evaluations = pd.read_csv(HERE / 'unify_tfm/evaluations.csv')
predictions = pd.read_parquet(HERE / 'unify_tfm/predictions.parquet')
assert len(evaluations) == 60 and not evaluations.duplicated(['seed', 'k_shot', 'model']).any()
assert not predictions.duplicated(['seed', 'k_shot', 'model', 'candidate_id']).any()
assert len(predictions) == evaluations.n_test.sum()
index = evaluations.set_index(['seed', 'k_shot', 'model'])
for key, group in predictions.groupby(['seed', 'k_shot', 'model']):
    expected = index.loc[key]
    truth = group.y_true_percent.to_numpy()
    pred = group.prediction_percent.to_numpy()
    np.testing.assert_allclose(truth, data.loc[group.candidate_id, 'target_percent'], atol=1e-5)
    assert np.isfinite(pred).all()
    assert abs(np.abs(truth - pred).mean() - expected.mae) < 1e-5
    assert abs(np.sqrt(np.mean((truth - pred) ** 2)) - expected.rmse) < 1e-5
    if np.std(pred) > 1e-6:
        assert abs(spearmanr(truth, pred).statistic - expected.spearman_rho) < 1e-8
for path in (HERE / 'unify_tfm/splits').glob('*.json'):
    split = json.loads(path.read_text())
    assert set(split['source_and_adaptation_groups']).isdisjoint(split['test_groups'])
    assert set(split['source_row_ids']).isdisjoint(split['test_row_ids'])
    assert set(split['shot_order']).issubset(split['source_row_ids'])

replays = pd.read_csv(HERE / 'uni_pe/replays.csv')
selections = pd.read_parquet(HERE / 'uni_pe/selections.parquet')
rounds = pd.read_parquet(HERE / 'uni_pe/rounds.parquet')
assert len(replays) == 2685 and len(selections) == 53700 and len(rounds) == 13425
keys = ['locus_id', 'seed', 'strategy']
assert not replays.duplicated(keys).any()
assert not selections.duplicated(keys + ['candidate_id']).any()
assert not selections.duplicated(keys + ['measurement_number']).any()
assert not rounds.duplicated(keys + ['round']).any()
assert (selections.groupby(keys).size() == 20).all()
assert (rounds.groupby(keys).size() == 5).all()
np.testing.assert_allclose(selections.measured_target_percent,
                           data.loc[selections.candidate_id, 'target_percent'], atol=1e-5)
selected_best = selections.groupby(keys).measured_target_percent.max()
replay_index = replays.set_index(keys).sort_index()
np.testing.assert_allclose(selected_best.sort_index(), replay_index.final_best, atol=1e-5)
np.testing.assert_allclose(replay_index.max_possible - replay_index.final_best, replay_index.regret, atol=1e-5)
assert (rounds.n_observed == (rounds['round'] + 1) * 4).all()
boundary = rounds[rounds.prediction_backend == 'constant_features_observed_empirical']
assert len(boundary) == 3 and set(boundary.locus_id) == {'x207'} and set(boundary['round']) == {1}
print('PASS: 60 evaluations; 2,685 replays; 13,425 rounds; 53,700 selections; all file hashes valid.')
