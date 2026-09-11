"""Paired-edit HEK293T -> A549 PE2max historical selection replay."""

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
from experiments.cross_literature_calibration.context_builder import (
    PolicyContextBuilder,
    exact_neighbors,
)
from experiments.cross_literature_calibration.models import create_pair_model
from insilico_bo.acquisition import batch_ucb
from insilico_bo.protocol import Protocol
from pipelines.generator_ranker.feature_encoding import F1FeatureEncoder

DATA = Path(
    "/home/z/Projects/TFM-Project/workspace/xudongran/data/prime_editing_training_wide_v1.1.parquet"
)
WEIGHTS = "/home/z/Projects/TabPFN/weights/tabpfn-v3-regressor-v3_default.ckpt"
STRATEGIES = ["oneshot", "random", "rule", "bo"]


def write_json(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, indent=2, allow_nan=False))
    tmp.replace(path)


def fingerprint():
    files = [
        HERE / "run.py",
        ROOT / "workspace/xudongran/experiments/hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py",
    ]
    files += sorted((HERE.parent / "cross_literature_calibration").glob("*.py"))
    files += sorted((ROOT / "workspace/sunxiran/experiments/in_silico_bo/insilico_bo").glob("*.py"))
    return hashlib.sha256(b"".join(f.read_bytes() for f in files)).hexdigest()


def edit_key(row):
    def rc(s):
        return str(s).translate(str.maketrans("ACGT", "TGCA"))[::-1]

    original, edited, window = rc(row.rtt_original), rc(row.rtt), row.oriented_74nt_window
    if not original or not isinstance(window, str) or window.count(original) != 1:
        return None
    mutated = window.replace(original, edited, 1)
    return hashlib.sha256((window + "|" + mutated).encode()).hexdigest()


def prepare(out):
    out.mkdir(parents=True, exist_ok=True)
    if (out / "manifest.json").exists():
        raise ValueError("Use a new output directory for preparation")
    frame = pd.read_parquet(DATA)
    frame = frame[
        (frame.source_study == "DeepPrime")
        & (frame.editor_system == "PE2max")
        & frame.cell_line.isin(["HEK293T", "A549"])
    ].copy()
    valid = np.isfinite(
        frame.editing_efficiency_fraction
    ) & frame.editing_efficiency_fraction.between(0, 1)
    frame = frame.loc[valid].sort_values("observation_id")
    frame["edit_key"] = [edit_key(r) for r in frame.itertuples()]
    missing = frame.groupby("cell_line").edit_key.apply(lambda x: int(x.isna().sum())).to_dict()
    # Collapse repeated observations of one physical design within each fixed domain.
    frame["editing_efficiency_fraction"] = frame.groupby(
        ["cell_line", "design_id"]
    ).editing_efficiency_fraction.transform("mean")
    frame = frame.drop_duplicates(["cell_line", "design_id"])
    source = frame[frame.cell_line == "HEK293T"].copy().reset_index(drop=True)
    target = frame[(frame.cell_line == "A549") & frame.edit_key.notna()].copy()
    counts = target.groupby("edit_key").design_id.nunique()
    eligible = sorted(set(counts[counts == 4].index) & set(source.edit_key.dropna()))
    target = (
        target[target.edit_key.isin(eligible)]
        .sort_values(["edit_key", "design_id"])
        .reset_index(drop=True)
    )
    if not eligible:
        raise ValueError("No paired edits with four target designs")
    encoder = F1FeatureEncoder.fit(source)
    xs, xt = encoder.transform(source), encoder.transform(target)
    ranks = exact_neighbors(xs, xt, 1000, "cpu")
    np.savez(
        out / "prepared.npz",
        xs=xs,
        ys=source.editing_efficiency_fraction.to_numpy(),
        xt=xt,
        yt=target.editing_efficiency_fraction.to_numpy(),
        source_edits=source.edit_key.fillna("").to_numpy(dtype=str),
        target_edits=target.edit_key.to_numpy(dtype=str),
        source_ids=source.observation_id.to_numpy(dtype=str),
        target_ids=target.observation_id.to_numpy(dtype=str),
        design_ids=target.design_id.to_numpy(dtype=str),
        ranks=ranks,
    )
    target[
        [
            "observation_id",
            "design_id",
            "target_locus_id",
            "edit_key",
            "editing_efficiency_fraction",
        ]
    ].to_csv(out / "target_candidates.csv", index=False)
    source[
        [
            "observation_id",
            "design_id",
            "target_locus_id",
            "edit_key",
            "editing_efficiency_fraction",
        ]
    ].to_csv(out / "source_candidates.csv", index=False)
    paired = (
        frame.dropna(subset=["edit_key"])
        .groupby(["edit_key", "cell_line"])
        .design_id.nunique()
        .unstack()
    )
    paired.to_csv(out / "pairing_audit.csv")
    write_json(
        out / "manifest.json",
        {
            "code_hash": fingerprint(),
            "source_cell": "HEK293T",
            "target_cell": "A549",
            "system": "PE2max",
            "study": "DeepPrime",
            "n_source": len(source),
            "n_target": len(target),
            "eligible_edits": eligible,
            "ambiguous_rtt_mapping_excluded_from_pairing": missing,
            "rounds": 3,
            "batch_size": 1,
            "seeds": list(range(42, 47)),
            "strategies": STRATEGIES,
            "context_size": 1000,
            "n_estimators": 1,
            "target_label_access": "selected_only",
            "uncertainty": "half width of TabPFN central 80 percent predictive interval",
            "inference_precision": "float32",
            "hit_threshold": "within-edit target 75th percentile; evaluation only",
            "same_edit_source": "included before generic source contexts",
            "candidate_eligibility": "four designs, independent of efficiency values",
            "replicate_aggregation": "mean within cell and design",
            "data_size": DATA.stat().st_size,
            "data_mtime_ns": DATA.stat().st_mtime_ns,
        },
    )
    print(
        json.dumps(
            {
                "eligible_edits": len(eligible),
                "target_designs": len(target),
                "source_designs": len(source),
            }
        ),
        flush=True,
    )


def contexts(d, builder, rows, observed, observed_y, edit):
    assert not set(rows) & set(observed)
    assert len(observed) == len(observed_y)
    prior = np.flatnonzero(d["source_edits"] == edit)
    xs, ys = [], []
    for row in rows:
        generic = builder.source_indices(d["ranks"][row], d["ranks"][observed], len(observed))
        ids = list(dict.fromkeys([*prior.tolist(), *generic.tolist()]))[: 1000 - len(observed)]
        assert set(prior).issubset(ids) and len(ids) == 1000 - len(observed)
        x, y = builder.arrays(np.asarray(ids), d["xt"][observed], np.asarray(observed_y))
        xs.append(x)
        ys.append(y)
    return xs, ys


def predict(model, d, builder, rows, observed, observed_y, edit):
    cx, cy = contexts(d, builder, rows, observed, observed_y, edit)
    result = model.predict_pairs(cx, cy, d["xt"][rows])
    assert np.isfinite(result.predictions).all()
    assert result.uncertainty_half_widths is not None and np.isfinite(result.uncertainty_half_widths).all()
    return result.predictions, result.uncertainty_half_widths


def replay(model, d, builder, edit, seed, strategy):
    pool = np.flatnonzero(d["target_edits"] == edit)
    assert len(pool) == 4
    protocol = dataclasses.replace(
        Protocol.load(ROOT / "workspace/sunxiran/experiments/in_silico_bo/protocol.yaml"),
        version=2,
        rounds=3,
        batch_size=1,
    )
    rng = np.random.default_rng(seed)
    observed, values, events = [], [], []
    fixed = None
    if strategy == "oneshot":
        mean, std = predict(model, d, builder, pool, [], [], edit)
        fixed = pool[
            batch_ucb(d["xt"][pool], mean, std, np.empty((0, d["xt"].shape[1])), protocol, rng, k=3)
        ]
    if strategy == "rule":
        scores = -np.linalg.norm(d["xt"][pool] - d["xt"][pool].mean(axis=0), axis=1)
        fixed = pool[np.argsort(-scores, kind="stable")[:3]]
    for round_index in range(1, 4):
        remaining = np.asarray([r for r in pool if r not in observed], dtype=int)
        if fixed is not None:
            pick = int(fixed[round_index - 1])
        elif strategy == "random":
            pick = int(rng.choice(remaining))
        else:
            mean, std = predict(model, d, builder, remaining, observed, values, edit)
            local = batch_ucb(d["xt"][remaining], mean, std, d["xt"][observed], protocol, rng, k=1)[
                0
            ]
            pick = int(remaining[local])
        assert pick in remaining
        previous = observed.copy()
        # Target labels are revealed only after selection has been finalized.
        observed.append(pick)
        values.append(float(d["yt"][pick]))
        events.append(
            {
                "edit_key": edit,
                "seed": seed,
                "strategy": strategy,
                "round": round_index,
                "observation_id": str(d["target_ids"][pick]),
                "design_id": str(d["design_ids"][pick]),
                "y": values[-1],
                "best_y": max(values),
                "previous_target_context": [str(d["target_ids"][i]) for i in previous],
            }
        )
    # Oracle threshold is computed after the selection loop, exclusively for evaluation.
    threshold = float(np.quantile(d["yt"][pool], 0.75))
    optimum = float(np.max(d["yt"][pool]))
    for event in events:
        event.update(
            hit_threshold=threshold,
            hit=int(event["best_y"] >= threshold),
            regret=optimum - event["best_y"],
        )
    return events


def worker(out, device, shard, shards, pilot=False):
    import torch

    torch.set_num_threads(2)
    manifest = json.loads((out / "manifest.json").read_text())
    assert manifest["code_hash"] == fingerprint()
    d = dict(np.load(out / "prepared.npz", allow_pickle=False))
    builder = PolicyContextBuilder(d["xs"], d["ys"])
    model = create_pair_model(device, 1000, WEIGHTS, n_estimators=1, seed=42, precision="float32")
    model.estimator.pair_collect_uncertainty = True
    edits = manifest["eligible_edits"][:1] if pilot else manifest["eligible_edits"][shard::shards]
    dest = out / ("pilot_gpu7" if pilot else f"shard_{shard}")
    dest.mkdir(exist_ok=True)
    started = time.time()
    if pilot:
        edit = edits[0]
        rows = np.flatnonzero(d["target_edits"] == edit)
        mean, std = predict(model, d, builder, rows, [], [], edit)
        mean1, std1 = predict(model, d, builder, rows[:1], [], [], edit)
        np.testing.assert_allclose(mean[:1], mean1, atol=1e-3, rtol=1e-3)
        np.testing.assert_allclose(std[:1], std1, atol=1e-3, rtol=1e-3)
        poisoned = {**d, "yt": np.full_like(d["yt"], np.nan)}
        c1, y1 = contexts(d, builder, rows[1:], rows[:1].tolist(), [float(d["yt"][rows[0]])], edit)
        c2, y2 = contexts(
            poisoned, builder, rows[1:], rows[:1].tolist(), [float(d["yt"][rows[0]])], edit
        )
        for a, b in zip(c1 + y1, c2 + y2):
            np.testing.assert_array_equal(a, b)
        write_json(
            dest / "validation.json",
            {
                "status": "passed",
                "batch_vs_single_mean_max_abs": float(np.max(abs(mean[:1] - mean1))),
                "batch_vs_single_interval_half_width_max_abs": float(np.max(abs(std[:1] - std1))),
                "unrevealed_labels_excluded": True,
                "source_same_edit_included": True,
            },
        )
    count = 0
    for edit in edits:
        for seed in [42] if pilot else manifest["seeds"]:
            for strategy in STRATEGIES:
                path = dest / f"{edit}_{seed}_{strategy}.json"
                if path.exists():
                    continue
                events = replay(model, d, builder, edit, seed, strategy)
                write_json(path, events)
                count += 1
            print(
                json.dumps(
                    {
                        "device": device,
                        "edit": edit,
                        "seed": seed,
                        "finished_configs": count,
                        "seconds": time.time() - started,
                    }
                ),
                flush=True,
            )
    model.release()
    write_json(
        dest / "complete.json",
        {"edits": len(edits), "seconds": time.time() - started, "code_hash": fingerprint()},
    )


def collect(out):
    manifest = json.loads((out / "manifest.json").read_text())
    rows = []
    for shard in range(2):
        folder = out / f"shard_{shard}"
        assert (folder / "complete.json").exists()
        for path in folder.glob("*.json"):
            if path.name != "complete.json":
                rows.extend(json.loads(path.read_text()))
    frame = pd.DataFrame(rows)
    assert len(frame) == len(manifest["eligible_edits"]) * 5 * 4 * 3
    assert not frame.duplicated(["edit_key", "seed", "strategy", "round"]).any()
    frame.to_parquet(out / "selections.parquet", index=False)
    frame.groupby(["strategy", "round"]).agg(
        hit_rate=("hit", "mean"), best_y=("best_y", "mean"), regret=("regret", "mean")
    ).to_csv(out / "summary.csv")
    write_json(
        out / "complete.json",
        {"records": len(frame), "status": "completed", "code_hash": fingerprint()},
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["prepare", "pilot", "run", "collect"])
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--device", default="cuda:7")
    parser.add_argument("--shard", type=int, default=0)
    args = parser.parse_args()
    if args.stage == "prepare":
        prepare(args.output)
    elif args.stage == "collect":
        collect(args.output)
    else:
        worker(args.output, args.device, args.shard, 2, args.stage == "pilot")
