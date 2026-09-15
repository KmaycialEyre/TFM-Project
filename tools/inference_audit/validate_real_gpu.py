"""Validate real input provenance and resident/public GPU prediction parity."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'projects/unify_tfm/src'), str(ROOT / 'projects/uni_pe/src')]
from unify_tfm.datasets.optiprime import FEATURES, GROUP, default_data_path, load_optiprime, eligible_pools
from unify_tfm.inference.tabpfn import TabPFNEngine, with_domain
from unify_tfm.runtime import save_json

frame, meta = load_optiprime(default_data_path(ROOT))
assert meta['input_sha256'] == 'af55814d2f8b9d5d5c54751581751678c0cddf678377e40551b2837b73a47ff1'
assert len(frame) == 8672
pools = eligible_pools(frame)
assert len(pools) == 179 and sum(len(f) for _, f in pools) == 8286
resident = TabPFNEngine('cuda:2', n_estimators=8, backend='resident')
public = TabPFNEngine('cuda:2', n_estimators=8, backend='public')
errors = []
for index in [0, 30]:
    name, part = pools[index]
    X = part[FEATURES].to_numpy(np.float32)
    ys = part['source_percent'].to_numpy(np.float32)
    yt = part['target_percent'].to_numpy(np.float32)
    observed = np.arange(4)
    context = np.vstack([with_domain(X, False), with_domain(X[observed], True)])
    labels = np.r_[ys, yt[observed]]
    queries = with_domain(X[4:20], True)
    a, aw = resident.predict_context(context, labels, queries, seed=42 + index)
    b, bw = public.predict_context(context, labels, queries, seed=42 + index)
    error = {'locus': name, 'mean_max_abs_percent': float(np.max(np.abs(a-b))),
             'interval_max_abs_percent': float(np.max(np.abs(aw-bw)))}
    np.testing.assert_allclose(a, b, atol=.001, rtol=1e-5)
    np.testing.assert_allclose(aw, bw, atol=.001, rtol=1e-5)
    perm = np.random.default_rng(42).permutation(len(queries))
    c, cw = resident.predict_context(context, labels, queries[perm], seed=42 + index)
    np.testing.assert_allclose(c[np.argsort(perm)], a, atol=.001, rtol=1e-5)
    error['permutation_max_abs_percent'] = float(np.max(np.abs(c[np.argsort(perm)] - a)))
    errors.append(error)
    print(json.dumps(error), flush=True)
constant, width = resident.predict_context(X[:1], yt[:1], X[1:4])
np.testing.assert_array_equal(constant, np.full(3, yt[0]))
np.testing.assert_array_equal(width, np.zeros(3))
save_json(ROOT / 'results/preflight_20260914/real_gpu_validation.json',
          {'status': 'passed', 'dataset': meta, 'eligible_loci': len(pools),
           'eligible_candidates': sum(len(f) for _, f in pools), 'gpu': 2,
           'n_estimators': 8, 'precision': 'float32', 'errors': errors})
print('REAL GPU VALIDATION PASSED', flush=True)
