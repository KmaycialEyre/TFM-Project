"""Audit original measured checkpoints and stage an explicit repair continuation."""
import hashlib
import json
import shutil
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'projects/unify_tfm/src'), str(ROOT / 'projects/uni_pe/src')]
from unify_tfm.datasets.optiprime import FEATURES, eligible_pools, load_optiprime
from unify_tfm.inference.tabpfn import TabPFNEngine
from unify_tfm.runtime import save_json, utc_now
from uni_pe.active_bo.real_replay import run_replay

old = ROOT / 'results/real_gpu_20260914/uni_pe'
dest = ROOT / 'results/real_gpu_20260914_recovery/uni_pe'
if dest.exists():
    raise RuntimeError('Recovery destination already exists; inspect before proceeding')
manifest = json.loads((old / 'manifest.json').read_text())
assert manifest['git_commit'].startswith('292958c')
cfg = manifest['config']
assert cfg['backend'] == 'resident' and cfg['n_estimators'] == 8
assert cfg['seeds'] == [42, 123, 456] and cfg['rounds'] == 5 and cfg['batch_size'] == 4
assert manifest['versions']['tabpfn'] == '8.2.0'
assert hashlib.sha256(Path(cfg['model_path']).read_bytes()).hexdigest() == manifest['model_sha256']
frame, data_meta = load_optiprime(cfg['data'])
assert data_meta['input_sha256'] == manifest['dataset']['input_sha256']
pools = dict(eligible_pools(frame))
assert len(pools) == 179
accepted, rejected = [], []
backend_rounds = 0
for path in sorted((old / 'tasks').glob('*.json')):
    r = json.loads(path.read_text())
    group = r['locus_id']
    part = pools[group]
    X = part[FEATURES].to_numpy(np.float32)
    source = part.source_percent.to_numpy(np.float32)
    target = part.target_percent.to_numpy(np.float32)
    assert r['strategy'] in cfg['strategies'] and r['seed'] in cfg['seeds']
    key = hashlib.sha256(group.encode()).hexdigest()[:16]
    assert path.stem == f'{key}_seed{r["seed"]}_{r["strategy"]}'
    assert len(r['trajectories']) == 5
    observed, values = [], []
    affected = False
    for i, row in enumerate(r['trajectories']):
        chosen = row['selected_indices']
        assert row['round'] == i and len(chosen) == 4
        assert row['observed_before_indices'] == observed
        np.testing.assert_allclose(row['observed_before_values'], values, atol=1e-6)
        assert set(chosen).isdisjoint(observed) and len(set(chosen)) == 4
        assert row['selected_ids'] == part.iloc[chosen].candidate_id.tolist()
        np.testing.assert_allclose(row['revealed_percent'], target[chosen], atol=1e-6)
        if i == 0:
            assert chosen == np.lexsort((np.arange(len(part)), -source))[:4].tolist()
        elif r['strategy'] == 'target_only_ucb':
            backend_rounds += 1
            # New behavior is confined to contexts the old implementation could
            # not run. Preserve checkpoints only if no round needs that branch.
            if np.unique(np.asarray(values, np.float32)).size > 1 and np.all(X[observed] == X[observed[:1]]):
                affected = True
        observed.extend(chosen)
        values.extend(target[chosen].tolist())
        assert row['n_observed'] == len(observed)
        assert abs(row['best_efficiency_percent'] - max(values)) < 1e-5
    assert r['n_observed'] == len(set(observed)) == 20
    assert abs(r['final_best'] - max(values)) < 1e-5
    assert abs(r['max_possible'] - float(target.max())) < 1e-5
    assert abs(r['regret'] - float(target.max()) + max(values)) < 1e-5
    assert r['success_top10'] == bool(max(values) >= np.quantile(target, .9))
    (rejected if affected else accepted).append(path)

# Reproduce the exact failed group with the repaired observed-only boundary path.
part = pools['x207']
engine = TabPFNEngine('cuda:0', model_path=cfg['model_path'], n_estimators=8)
reproductions = []
for seed in cfg['seeds']:
    result = run_replay(part[FEATURES].to_numpy(np.float32), part.source_percent.to_numpy(np.float32),
                        part.target_percent.to_numpy(np.float32), part.candidate_id.tolist(),
                        'target_only_ucb', 4, 5, seed, engine)
    assert result['n_observed'] == 20
    assert result['trajectories'][1]['prediction_backend'] == 'constant_features_observed_empirical'
    reproductions.append({'seed': seed, 'selected': [t['selected_ids'] for t in result['trajectories']],
                          'backends': [t.get('prediction_backend') for t in result['trajectories']]})

tasks = dest / 'tasks'
tasks.mkdir(parents=True)
inventory = []
for path in accepted:
    shutil.copy2(path, tasks / path.name)
    inventory.append({'task': path.name, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
save_json(dest / 'recovery_provenance.json', {
    'prepared_at': utc_now(), 'source_run': str(old), 'source_manifest': manifest,
    'reason': 'Explicit observed-only empirical prediction for identical input features',
    'preserved_checkpoint_count': len(accepted), 'invalidated_checkpoint_count': len(rejected),
    'invalidated_tasks': [p.name for p in rejected], 'pending_tasks': 2685 - len(accepted),
    'checks': ['original measured labels, IDs and split protocol', 'input and weights fingerprints',
               'no repeated selections', 'whole-batch observations', 'best value, regret and success',
               'completed target-only contexts do not use the newly added branch'],
    'target_only_rounds_audited': backend_rounds, 'preserved_checkpoints': inventory,
    'failed_group_reproductions': reproductions,
})
print(json.dumps({'preserved': len(accepted), 'invalidated': len(rejected),
                  'pending': 2685 - len(accepted), 'failed_group_reproduction': 'passed'}, indent=2))
