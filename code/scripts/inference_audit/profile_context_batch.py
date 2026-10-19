"""Audit the repository's independent-context forward against public TabPFN."""

from unify_tfm.inference.tabpfn import default_weights

from tfm_pe.paths import REPOSITORY_ROOT
import argparse
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import torch
from tabpfn import TabPFNRegressor

ROOT = REPOSITORY_ROOT
sys.path.insert(0, str(ROOT / '干实验/预测与排序/hek293t_cross_cell_adaptation'))
from tfm.tabpfn3_batch import _predict_regression_context_group_direct


def timed(fn):
    torch.cuda.synchronize()
    start = time.perf_counter()
    result = fn()
    torch.cuda.synchronize()
    return result, time.perf_counter() - start


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', required=True)
    parser.add_argument('--context', type=int, default=512)
    parser.add_argument('--features', type=int, default=16)
    parser.add_argument('--contexts', type=int, default=8)
    args = parser.parse_args()
    torch.set_num_threads(4)
    rng = np.random.default_rng(20260914)
    contexts = [rng.normal(loc=i * .3, scale=1 + i * .1, size=(args.context, args.features)).astype(np.float32) for i in range(args.contexts)]
    labels = [(2 * x[:, 0] + np.sin(x[:, 1]) + i * .2).astype(np.float32) for i, x in enumerate(contexts)]
    queries = rng.normal(size=(args.contexts, 1, args.features)).astype(np.float32)
    model = TabPFNRegressor(
        model_path=default_weights(),
        device='cuda:0', n_estimators=2, auto_scale_n_estimators=False,
        random_state=42, n_preprocessing_jobs=1,
        fit_mode='fit_preprocessors', memory_saving_mode=True,
    )
    model.fit(contexts[0], labels[0]); model.predict(queries[0])
    def scalar():
        result = []
        for x, y, q in zip(contexts, labels, queries):
            model.fit(x, y)
            result.append(model.predict(q))
        return np.asarray(result)
    reference, scalar_seconds = timed(scalar)
    def batched(order, size):
        outputs = []
        forwards = 0
        for start in range(0, len(order), size):
            group = order[start:start + size]
            pred, _, _, count = _predict_regression_context_group_direct(
                model, contexts=[contexts[i] for i in group], targets=[labels[i] for i in group],
                queries=queries[group], seeds=[42] * len(group))
            outputs.append(pred)
            forwards += count
        return np.concatenate(outputs), forwards
    rows = []
    for size in [1, 2, 4, args.contexts]:
        durations, differences = [], []
        torch.cuda.reset_peak_memory_stats()
        for _ in range(2):
            (pred, forwards), seconds = timed(lambda: batched(list(range(args.contexts)), size))
            durations.append(seconds)
            differences.append(float(np.max(np.abs(pred - reference))))
        rows.append(dict(context_batch_size=size, seconds=durations,
                         median_seconds=float(np.median(durations)), model_forwards=forwards,
                         max_abs_difference=max(differences),
                         peak_allocated_mib=torch.cuda.max_memory_allocated() / 2**20))
        print(json.dumps(rows[-1]), flush=True)
    normal, _ = batched(list(range(args.contexts)), args.contexts)
    perm = rng.permutation(args.contexts)
    reordered, _ = batched(list(perm), args.contexts)
    permutation_difference = float(np.max(np.abs(normal - reordered[np.argsort(perm)])))
    contexts[-1] = contexts[-1] * 7 + 9
    labels[-1] = labels[-1] * 5 - 4
    altered, _ = batched(list(range(args.contexts)), args.contexts)
    neighbor_difference = float(np.max(np.abs(normal[:-1] - altered[:-1])))
    result = dict(config=vars(args), physical_gpu=os.environ.get('CUDA_VISIBLE_DEVICES'),
                  scalar_seconds=scalar_seconds, measurements=rows,
                  permutation_max_abs_difference=permutation_difference,
                  changed_neighbor_max_abs_difference=neighbor_difference,
                  reference_predictions=reference.tolist())
    Path(args.output).write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
