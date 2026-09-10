"""Three-round retrospective HEK293T -> 16HBE CFTR repair selection replay."""

import argparse
import dataclasses
import hashlib
import json
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [
    str(ROOT / "workspace/xudongran"),
    str(ROOT / "workspace/sunxiran/experiments/in_silico_bo"),
]
from experiments.cross_literature_calibration.models import create_pair_model
from insilico_bo.acquisition import batch_ucb
from insilico_bo.protocol import Protocol

WEIGHTS = "/home/z/Projects/TabPFN/weights/tabpfn-v3-regressor-v3_default.ckpt"
STRATEGIES = ["oneshot", "random", "rule", "bo"]


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2, allow_nan=False))
    tmp.replace(path)


def fingerprint():
    files = sorted(HERE.glob("*.py"))
    files += sorted((HERE.parent / "cross_literature_calibration").glob("*.py"))
    files += [HERE.parent / "hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py"]
    files += sorted((ROOT / "workspace/sunxiran/experiments/in_silico_bo/insilico_bo").glob("*.py"))
    return hashlib.sha256(b"".join(p.read_bytes() for p in files)).hexdigest()


def contexts(d, observed, values):
    assert len(observed) == len(values) and len(set(observed)) == len(observed)
    return np.concatenate([d["xs"], d["xt"][observed]]), np.concatenate([d["ys"], values])


def predict(model, d, remaining, observed, values):
    assert not set(remaining) & set(observed)
    x, y = contexts(d, observed, values)
    model.context_budget = len(y)
    result = model.predict_query_sets([x], [y], d["xt"][remaining][None])
    mean, width = result.predictions[0], result.uncertainty_half_widths[0]
    assert np.isfinite(mean).all() and np.isfinite(width).all()
    assert (width >= 0).all()
    return mean, width


def replay(model, d, seed, strategy):
    protocol = dataclasses.replace(
        Protocol.load(ROOT / "workspace/sunxiran/experiments/in_silico_bo/protocol.yaml"),
        rounds=3,
        batch_size=1,
    )
    rng = np.random.default_rng(seed)
    pool = np.arange(len(d["xt"]))
    observed, values, events = [], [], []
    fixed, fixed_prediction = None, None
    if strategy == "oneshot":
        mean, width = predict(model, d, pool, [], [])
        fixed_prediction = (mean, width)
        fixed = pool[batch_ucb(d["xt"], mean, width, d["xt"][:0], protocol, rng, k=3)]
    elif strategy == "rule":
        # Same label-free feature-centre heuristic as the A549 replay.
        score = -np.linalg.norm(d["xt"] - d["xt"].mean(axis=0), axis=1)
        fixed = np.argsort(-score, kind="stable")[:3]
    for r in range(1, 4):
        remaining = np.array([i for i in pool if i not in observed])
        prediction = None
        if fixed is not None:
            pick = int(fixed[r - 1])
            if fixed_prediction is not None:
                prediction = [float(fixed_prediction[0][pick]), float(fixed_prediction[1][pick])]
        elif strategy == "random":
            pick = int(rng.choice(remaining))
        else:
            mean, width = predict(model, d, remaining, observed, values)
            local = batch_ucb(
                d["xt"][remaining], mean, width, d["xt"][observed], protocol, rng, k=1
            )[0]
            pick = int(remaining[local])
            prediction = [float(mean[local]), float(width[local])]
        assert pick in remaining
        previous = [str(d["target_ids"][i]) for i in observed]
        # The selection is final before the historical target measurement is read.
        observed.append(pick)
        values.append(float(d["yt"][pick]))
        events.append(
            {
                "seed": seed,
                "strategy": strategy,
                "round": r,
                "design_id": str(d["target_ids"][pick]),
                "previous_target_context": previous if strategy == "bo" else [],
                "previously_selected": previous,
                "y": values[-1],
                "best_y": max(values),
                "predicted_mean": None if prediction is None else prediction[0],
                "predictive_half_width": None if prediction is None else prediction[1],
            }
        )
    threshold, optimum = float(np.quantile(d["yt"], 0.75)), float(max(d["yt"]))
    for event in events:
        event.update(
            hit_threshold=threshold,
            hit=int(event["best_y"] >= threshold),
            regret=optimum - event["best_y"],
        )
    return events


def worker(out, device, shard, pilot):
    import torch

    torch.set_num_threads(2)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["code_hash"] == fingerprint()
    d = dict(np.load(out / "prepared.npz", allow_pickle=False))
    assert (
        manifest["prepared_sha256"]
        == hashlib.sha256((out / "prepared.npz").read_bytes()).hexdigest()
    )
    model = create_pair_model(
        device, len(d["xs"]), WEIGHTS, n_estimators=1, seed=42, precision="float32"
    )
    model.estimator.pair_collect_uncertainty = True
    dest = out / ("pilot" if pilot else f"shard_{shard}")
    dest.mkdir(exist_ok=True)
    started = time.time()
    if pilot:
        rows = np.arange(len(d["xt"]))
        mean, width = predict(model, d, rows, [], [])
        m1, w1 = predict(model, d, rows[:1], [], [])
        np.testing.assert_allclose(mean[:1], m1, atol=1e-3, rtol=1e-3)
        np.testing.assert_allclose(width[:1], w1, atol=1e-3, rtol=1e-3)
        poisoned = {**d, "yt": np.full_like(d["yt"], np.nan)}
        for a, b in zip(
            contexts(d, [0], [float(d["yt"][0])]), contexts(poisoned, [0], [float(d["yt"][0])])
        ):
            np.testing.assert_array_equal(a, b)
        # Permuting query rows must preserve corresponding predictions.
        mr, wr = predict(model, d, rows[::-1], [], [])
        np.testing.assert_allclose(mean, mr[::-1], atol=1e-3, rtol=1e-3)
        np.testing.assert_allclose(width, wr[::-1], atol=1e-3, rtol=1e-3)
        write_json(
            dest / "validation.json",
            {
                "status": "passed",
                "hidden_labels_excluded": True,
                "batch_single_mean_max_abs": float(abs(mean[:1] - m1).max()),
                "batch_single_width_max_abs": float(abs(width[:1] - w1).max()),
                "query_order_max_abs": float(abs(mean - mr[::-1]).max()),
            },
        )
    for seed in [42] if pilot else manifest["seeds"][shard::2]:
        for strategy in STRATEGIES:
            path = dest / f"seed{seed}_{strategy}.json"
            if not path.exists():
                write_json(path, replay(model, d, seed, strategy))
        print(
            json.dumps({"seed": seed, "device": device, "seconds": time.time() - started}),
            flush=True,
        )
    model.release()
    write_json(
        dest / "complete.json", {"seconds": time.time() - started, "code_hash": fingerprint()}
    )


def collect(out):
    rows = []
    for shard in range(2):
        folder = out / f"shard_{shard}"
        assert (folder / "complete.json").exists()
        for path in folder.glob("seed*.json"):
            rows.extend(json.loads(path.read_text()))
    frame = pd.DataFrame(rows)
    assert len(frame) == 60 and not frame.duplicated(["seed", "strategy", "round"]).any()
    target = pd.read_json(out / "target_candidates.json").set_index("design_id")
    optimum = target.y.max()
    for (_, strategy), group in frame.groupby(["seed", "strategy"]):
        group = group.sort_values("round")
        assert group.design_id.nunique() == 3
        seen, vals = [], []
        for row in group.itertuples():
            assert row.previously_selected == seen
            assert row.previous_target_context == (seen if strategy == "bo" else [])
            assert abs(row.y - target.loc[row.design_id, "y"]) < 1e-8
            seen.append(row.design_id)
            vals.append(row.y)
            assert abs(row.best_y - max(vals)) < 1e-8
            assert abs(row.regret - (optimum - max(vals))) < 1e-8
    frame.to_parquet(out / "selections.parquet", index=False)
    frame.groupby(["strategy", "round"]).agg(
        hit_rate=("hit", "mean"), best_y=("best_y", "mean"), regret=("regret", "mean")
    ).to_csv(out / "summary.csv")
    write_json(
        out / "complete.json",
        {
            "status": "completed",
            "records": len(frame),
            "validated": True,
            "code_hash": fingerprint(),
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["seal", "pilot", "run", "collect"])
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--device", default="cuda:0")
    p.add_argument("--shard", type=int, default=0)
    args = p.parse_args()
    if args.stage == "seal":
        manifest = json.loads((args.output / "manifest.json").read_text())
        manifest.update(
            code_hash=fingerprint(),
            prepared_sha256=hashlib.sha256((args.output / "prepared.npz").read_bytes()).hexdigest(),
        )
        write_json(args.output / "manifest.json", manifest)
    elif args.stage == "collect":
        collect(args.output)
    else:
        worker(args.output, args.device, args.shard, args.stage == "pilot")
