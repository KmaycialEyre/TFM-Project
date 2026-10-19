"""Paired real-data domain-marker ablation; frozen TabPFN, no weight updates."""
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
from datetime import datetime, timezone

for key in ('HF_HUB_OFFLINE', 'TRANSFORMERS_OFFLINE', 'TABPFN_DISABLE_TELEMETRY'):
    os.environ[key] = '1'

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
REPO = ROOT.parents[3]
sys.path.insert(0, str(ROOT))
from unipe.nshot.backends import DEFAULT_TABPFN_CKPT
from unipe.nshot.markers import attach_column

SEEDS = [71, 72, 73]
KS = [4, 16, 64]
CONDITIONS = ['blind', 'correct', 'constant', 'shuffled', 'query_swap', 'recode', 'target_only']


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def prepare(name):
    path = REPO / 'data/expensive_cell_pe/interim' / (name + '_paired.parquet')
    df = pd.read_parquet(path)
    if name == 'optiprime_libmmr':
        features = ['pbs_length', 'homology_length', 'spacer_gc', 'pbs_gc', 'homology_gc'] + [c for c in df if c.startswith('cat_')]
        group, src, tgt, unit = 'Designed 5G pegRNA spacer', 'HEK293T_PE2_editing', 'HeLa_PE2_editing', 1.0
    else:
        features = ['Editing_Position', 'PBSlength', 'RTToverhanglength', 'RTTlength', 'Spacer_GC_content', 'Extension_GC_content', 'RT_GC_content', 'PBS_GC_content', 'MFE_protospacer', 'MFE_extension', 'MFE_rt', 'MFE_pbs', 'deepcas9']
        group, src, tgt, unit = 'spacer', 'HEKaverageedited', 'AdVaverageedited', 100.0
    # Keep original row indices as provenance; no feature includes editing outcomes.
    assert src not in features and tgt not in features
    assert df[group].notna().all()
    groups = df[group].astype(str).str.upper().str.strip().to_numpy()
    assert all(groups)
    x = df[features].to_numpy(float)
    assert np.isfinite(x).all(), 'Unexpected missing values: define preprocessing before running'
    ys, yt = df[src].to_numpy(float) / unit, df[tgt].to_numpy(float) / unit
    assert np.isfinite(ys).all() and np.isfinite(yt).all()
    assert min(ys.min(), yt.min()) >= 0 and max(ys.max(), yt.max()) <= 1
    order = np.random.default_rng(20260914).permutation(np.unique(groups))
    assert len(order) >= 150
    eval_groups, cal_groups, source_groups = order[:64], order[64:128], order[128:]
    rng = np.random.default_rng(20260915)
    query_ids = np.array([rng.choice(np.flatnonzero(groups == g)) for g in eval_groups])
    return dict(name=name, x=x, ys=ys, yt=yt, groups=groups, query_ids=query_ids,
                cal_groups=cal_groups, source_groups=source_groups, features=features,
                input_path=str(path), input_sha256=sha(path), source_label=src,
                target_label=tgt, label_divisor=unit)


def episode(data, seed):
    rng = np.random.default_rng(seed)
    groups = data['groups']
    source_ids = rng.choice(np.flatnonzero(np.isin(groups, data['source_groups'])), 128, replace=False)
    shot_ids = np.array([rng.choice(np.flatnonzero(groups == g)) for g in rng.permutation(data['cal_groups'])])
    query_ids = data['query_ids']
    blocks = [set(groups[idx]) for idx in (source_ids, shot_ids, query_ids)]
    assert all(not blocks[i] & blocks[j] for i in range(3) for j in range(i))
    return source_ids, shot_ids, query_ids


def mark(condition, x, q, n_source, seed):
    marker = np.r_[np.zeros(n_source), np.ones(len(x) - n_source)]
    qm = np.ones(len(q))
    if condition == 'blind':
        return x.copy(), q.copy()
    if condition == 'constant':
        marker[:] = 0
        qm[:] = 0
    elif condition == 'shuffled':
        marker = np.random.default_rng(seed + 999).permutation(marker)
    elif condition == 'query_swap':
        qm[:] = 0
    elif condition == 'recode':
        marker, qm = 1 - marker, 1 - qm
    elif condition != 'correct':
        raise ValueError(condition)
    return attach_column(x, marker), attach_column(q, qm)


def metrics(y, pred):
    return dict(mae=float(np.mean(abs(y - pred))), rmse=float(np.sqrt(np.mean((y-pred)**2))),
                bias=float(np.mean(pred-y)), spearman=float(spearmanr(y, pred).statistic))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)
    datasets = [prepare(name) for name in ('optiprime_libmmr', 'pridict2')]
    import torch
    import tabpfn
    from tabpfn import TabPFNRegressor
    torch.set_num_threads(4)
    ckpt_before = sha(DEFAULT_TABPFN_CKPT)
    manifest = dict(created_utc=datetime.now(timezone.utc).isoformat(), seeds=SEEDS, ks=KS,
                    conditions=CONDITIONS, n_source=128, n_query=64, planned_fits=132,
                    model_seed=0, n_estimators=1, device='cpu', tabpfn=tabpfn.__version__,
                    torch=torch.__version__, python=sys.executable,
                    checkpoint=str(DEFAULT_TABPFN_CKPT), checkpoint_sha256=ckpt_before,
                    script_sha256=sha(__file__), gradient_updates=0,
                    split='64 query spacer groups, 64 calibration spacer groups, remaining source groups; disjoint',
                    scope='Exploratory cached compact-feature regression; no PE optimization or causal MMR claim',
                    marker='numeric appended column; shuffled preserves source/target marker counts; query remains 1',
                    preprocessing='installed TabPFN defaults, source/context only fit; no external feature scaling; SUBSAMPLE_SAMPLES=None',
                    datasets=[{k:d[k] for k in ('name','features','input_path','input_sha256','source_label','target_label','label_divisor')} for d in datasets])
    (out/'manifest.json').write_text(json.dumps(manifest, indent=2))
    frozen, predictions, rows, audit = {}, {}, [], []
    for data in datasets:
        for seed in SEEDS:
            s,t,q = episode(data, seed)
            prefix = f"{data['name']}_s{seed}"
            for key,ids in [('source',s),('shots',t),('query',q)]:
                frozen[prefix+'_'+key+'_ids'] = ids
                frozen[prefix+'_'+key+'_x'] = data['x'][ids]
                frozen[prefix+'_'+key+'_y'] = data['ys' if key=='source' else 'yt'][ids]
                frozen[prefix+'_'+key+'_groups'] = data['groups'][ids].astype(str)
            audit.append(dict(dataset=data['name'],seed=seed,group_disjoint=True,
                              source_feature_collisions=int(128-len(np.unique(data['x'][s],axis=0)))))
    np.savez_compressed(out/'episodes.npz', **frozen)
    (out/'split_audit.json').write_text(json.dumps(audit,indent=2))
    started = time.perf_counter()
    calls = 0

    def predict(x,y,q):
        nonlocal calls
        model = TabPFNRegressor(model_path=str(DEFAULT_TABPFN_CKPT), device='cpu', n_estimators=1,
                               auto_scale_n_estimators=False, random_state=0,
                               ignore_pretraining_limits=True, n_preprocessing_jobs=1,
                               show_progress_bar=False, inference_config={'SUBSAMPLE_SAMPLES':None})
        # fit stores and preprocesses context; it does not perform gradient optimization.
        with torch.inference_mode():
            model.fit(x,y)
            assert model.inference_config_.SUBSAMPLE_SAMPLES is None
            p = np.asarray(model.predict(q),float)
        assert p.shape == (len(q),) and np.isfinite(p).all()
        calls += 1
        return p

    def save_row(data,seed,k,condition,p,truth):
        key=f"{data['name']}_s{seed}_k{k}_{condition}"
        predictions[key]=p
        row=dict(dataset=data['name'],seed=seed,k=k,condition=condition,**metrics(truth,p))
        rows.append(row)
        with (out/'metrics.jsonl').open('a') as f:
            f.write(json.dumps(row)+'\n')

    for data in datasets:
        for seed in SEEDS:
            s,t,q = episode(data,seed)
            xq, truth = data['x'][q], data['yt'][q]
            p = predict(data['x'][s],data['ys'][s],xq)
            save_row(data,seed,0,'source_only',p,truth)
            for k in KS:
                x=np.vstack([data['x'][s],data['x'][t[:k]]])
                y=np.r_[data['ys'][s],data['yt'][t[:k]]]
                for condition in CONDITIONS:
                    if condition == 'target_only':
                        xx, yy, qq = data['x'][t[:k]],data['yt'][t[:k]],xq
                    else:
                        xx,qq = mark(condition,x,xq,len(s),seed)
                        yy=y
                        assert np.array_equal(xx[:,:x.shape[1]],x)
                        assert np.array_equal(qq[:,:xq.shape[1]],xq)
                    p=predict(xx,yy,qq)
                    save_row(data,seed,k,condition,p,truth)
                np.savez_compressed(out/'predictions.npz',**predictions)
                print(f"{data['name']} seed={seed} k={k} fits={calls} elapsed={time.perf_counter()-started:.1f}s",flush=True)
    assert calls == manifest['planned_fits']
    assert sha(DEFAULT_TABPFN_CKPT) == ckpt_before
    frame=pd.DataFrame(rows)
    frame.to_csv(out/'metrics.csv',index=False)
    summary=frame.groupby(['dataset','k','condition'])[['mae','rmse','bias','spearman']].agg(['mean','std'])
    summary.to_csv(out/'summary.csv')
    paired=[]
    for name in [d['name'] for d in datasets]:
        for k in KS:
            sub=frame[(frame.dataset==name)&(frame.k==k)]
            for metric in ['mae','spearman']:
                pivot=sub.pivot(index='seed',columns='condition',values=metric)
                delta=pivot.correct-pivot.blind
                paired.append(dict(dataset=name,k=k,metric=metric,correct_minus_blind_mean=float(delta.mean()),
                                   delta_sd=float(delta.std()),correct_wins=int(((delta<0) if metric=='mae' else (delta>0)).sum()),n_seeds=3))
    (out/'paired_effects.json').write_text(json.dumps(paired,indent=2))
    (out/'run_record.json').write_text(json.dumps(dict(status='complete',fits=calls,elapsed_seconds=time.perf_counter()-started,
                                                      weights_unchanged=True,checkpoint_sha256=ckpt_before),indent=2))
    print(json.dumps(paired,indent=2),flush=True)


if __name__=='__main__':
    main()
