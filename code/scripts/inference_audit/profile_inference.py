"""Small reproducible TabPFN inference audit; synthetic data, no benchmark scores."""

from unify_tfm.inference.tabpfn import default_weights
import argparse
import json
import os
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from tabpfn import TabPFNRegressor


def timed(fn):
    torch.cuda.synchronize()
    start = time.perf_counter()
    result = fn()
    torch.cuda.synchronize()
    return result, time.perf_counter() - start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--mode', choices=['preprocessors', 'cache_auto', 'cache_int8'], required=True)
    parser.add_argument('--output', required=True)
    parser.add_argument('--context', type=int, default=512)
    parser.add_argument('--queries', type=int, default=32)
    parser.add_argument('--features', type=int, default=16)
    parser.add_argument('--estimators', type=int, default=2)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rng = np.random.default_rng(20260914)
    X = rng.normal(size=(args.context, args.features)).astype(np.float32)
    y = (2 * X[:, 0] + np.sin(X[:, 1]) + 0.2 * rng.normal(size=len(X))).astype(np.float32)
    Q = rng.normal(size=(args.queries, args.features)).astype(np.float32)
    model = TabPFNRegressor(
        model_path=default_weights(),
        device='cuda:0', n_estimators=args.estimators, auto_scale_n_estimators=False,
        random_state=42, n_preprocessing_jobs=1,
        fit_mode='fit_preprocessors' if args.mode == 'preprocessors' else 'fit_with_cache',
        kv_cache_precision='int8' if args.mode == 'cache_int8' else 'auto',
        memory_saving_mode=False,
    )
    _, cold_fit = timed(lambda: model.fit(X, y))
    reference, cold_predict = timed(lambda: model.predict(Q))
    _, warm_fit = timed(lambda: model.fit(X, y))
    model.predict(Q)
    rows = []
    for size in [1, 8, args.queries]:
        durations = []
        errors = []
        torch.cuda.reset_peak_memory_stats()
        for _ in range(2):
            pred, seconds = timed(lambda: np.concatenate([
                model.predict(Q[start:start + size])
                for start in range(0, len(Q), size)
            ]))
            durations.append(seconds)
            errors.append(float(np.max(np.abs(pred - reference))))
        rows.append(dict(chunk_size=size, seconds=durations,
                         median_seconds=float(np.median(durations)),
                         max_abs_difference=max(errors),
                         peak_allocated_mib=torch.cuda.max_memory_allocated() / 2**20))
        print(json.dumps(rows[-1]), flush=True)
    result = dict(mode=args.mode, config=vars(args), physical_gpu=os.environ.get('CUDA_VISIBLE_DEVICES'),
                  torch=version('torch'), tabpfn=version('tabpfn'), gpu=torch.cuda.get_device_name(0),
                  cold_fit_seconds=cold_fit, cold_predict_seconds=cold_predict,
                  reused_model_fit_seconds=warm_fit, predictions=reference.tolist(), measurements=rows)
    Path(args.output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'predictions'}), flush=True)


if __name__ == '__main__':
    main()
