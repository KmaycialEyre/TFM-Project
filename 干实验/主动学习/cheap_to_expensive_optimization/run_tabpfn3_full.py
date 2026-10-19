"""Checkpointed four-GPU replay of all 179 eligible OptiPrime spacer-target groups."""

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
sys.path.insert(0, str(HERE))
from replay import OptimizationReplay
from strategies import (
    NaiveCheapTopKStrategy,
    RandomStrategy,
    RuleHeuristicStrategy,
    UniPEInContextBOStrategy,
    UniPENoCheapBOStrategy,
)
from tabpfn3_surrogate import DEFAULT_WEIGHTS, TabPFN3Surrogate

from data import get_optiprime_locus_pools, load_optiprime_libmmr_paired

STRATEGIES = {
    "unipe_in_context_bo": lambda seed: UniPEInContextBOStrategy(
        beta=1.5, lambda_div=0.3, seed=seed
    ),
    "unipe_no_cheap_bo": lambda seed: UniPENoCheapBOStrategy(beta=1.5, lambda_div=0.3, seed=seed),
    "naive_cheap_topk": NaiveCheapTopKStrategy,
    "rule_heuristic": RuleHeuristicStrategy,
    "random": RandomStrategy,
}


def serial(value):
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, np.ndarray):
        return value.tolist()
    raise TypeError(type(value).__name__)


def save(path, value):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(value, default=serial, allow_nan=False, indent=2))
    tmp.replace(path)


def fingerprint():
    paths = [
        HERE / n
        for n in [
            "data.py",
            "models.py",
            "strategies.py",
            "replay.py",
            "tabpfn3_surrogate.py",
            "run_tabpfn3_full.py",
            "launch_tabpfn3_full.py",
        ]
    ]
    paths += sorted((HERE.parent / "cross_literature_calibration").glob("*.py"))
    paths += [HERE.parent / "hek293t_cross_cell_adaptation/tfm/tabpfn3_batch.py"]
    return hashlib.sha256(b"".join(p.read_bytes() for p in paths)).hexdigest()


def prepare(args):
    out = args.output
    out.mkdir(parents=True, exist_ok=True)
    if (out / "manifest.json").exists():
        raise ValueError("Prepare into a fresh output directory")
    frame, features = load_optiprime_libmmr_paired(
        excel_path=str(args.raw), cache_path=str(out / "paired.parquet")
    )
    for column in ["HEK293T_PE2_editing", "HeLa_PE2_editing"]:
        assert np.isfinite(frame[column]).all() and frame[column].between(0, 1).all()
    pools = get_optiprime_locus_pools(frame, features, min_candidates=30, max_loci=None)
    assert len(pools) == 179, f"Expected 179 eligible groups, found {len(pools)}"
    assert frame.ID.is_unique
    for pool in pools:
        assert np.isfinite(pool.features.to_numpy()).all() and pool.n_candidates >= 30
    records = []
    for i, pool in enumerate(pools):
        records.append(
            {
                "index": i,
                "pool_id": pool.pool_id,
                "n_candidates": pool.n_candidates,
                "unique_feature_rows": len(pool.features.drop_duplicates()),
                "design_categories": sorted(pool.metadata.design_category.unique()),
            }
        )
    save(out / "pool_manifest.json", records)
    save(
        out / "manifest.json",
        {
            "base_commit": "3c1a0dc4a0f28ac28a9378c8a00076e440fef1a4",
            "code_hash": fingerprint(),
            "raw_sha256": hashlib.sha256(args.raw.read_bytes()).hexdigest(),
            "data_sha256": hashlib.sha256((out / "paired.parquet").read_bytes()).hexdigest(),
            "dataset": "OptiPrime Supp Table 4 LibMMR",
            "synthetic": False,
            "source": "HEK293T PE2",
            "target": "HeLa PE2",
            "n_pools": len(pools),
            "n_candidates": sum(p.n_candidates for p in pools),
            "min_candidates": 30,
            "pool_definition": "Name, spacer-target; one group can contain several intended edits",
            "features": features,
            "seeds": [42, 123, 456],
            "strategies": list(STRATEGIES),
            "rounds": 4,
            "batch_size": 4,
            "total_budget": 16,
            "hit_definition": "within-pool target 90th percentile, evaluation only",
            "n_estimators": 1,
            "weights": DEFAULT_WEIGHTS,
            "precision": "float32",
            "uncertainty": "central 80% predictive interval half-width, in percentage points",
            "acquisition_beta": 1.5,
            "diversity_penalty": 0.3,
            "physical_gpus": [0, 1, 2, 3],
            "target_label_access": "selected batches only; hidden labels and threshold masked for strategy",
        },
    )
    print(
        json.dumps(
            {
                "pools": len(pools),
                "candidates": sum(p.n_candidates for p in pools),
                "features": len(features),
            }
        ),
        flush=True,
    )


class AuditedStrategy:
    def __init__(self, strategy):
        self.inner = strategy
        self.name = strategy.name
        self.round_audit = []

    def select_batch(self, pool, unselected_indices, batch_size, round_idx, history, surrogate):
        # The existing strategies receive a label-blind view, and observations in history.
        hidden = dataclasses.replace(
            pool, y_expensive=np.full(pool.n_candidates, np.nan), hit_threshold=float("nan")
        )
        assert set(history["selected_indices"]).isdisjoint(unselected_indices)
        batch = self.inner.select_batch(
            hidden, unselected_indices, batch_size, round_idx, history, surrogate
        )
        self.round_audit.append(
            {
                "round": round_idx,
                "previous_indices": list(history["selected_indices"]),
                "previous_y": list(history["revealed_y"]),
                "selected_indices": list(batch),
            }
        )
        return batch


def one_replay(pool, name, seed, surrogate):
    strategy = AuditedStrategy(STRATEGIES[name](seed))
    surrogate.seed = seed
    surrogate.audit = []
    history = OptimizationReplay(pool, total_budget=16, rounds=4, batch_size=4).run(
        strategy, surrogate, seed
    )
    assert len(history.selected_indices) == len(set(history.selected_indices)) == 16
    if name == "unipe_in_context_bo":
        assert surrogate.audit == [
            {"cheap_rows": pool.n_candidates, "target_rows": i} for i in [0, 4, 8, 12]
        ]
    elif name == "unipe_no_cheap_bo":
        assert surrogate.audit == [{"cheap_rows": 0, "target_rows": i} for i in [4, 8, 12]]
    else:
        assert surrogate.audit == []
    return {
        "history": dataclasses.asdict(history),
        "round_audit": strategy.round_audit,
        "model_contexts": surrogate.audit.copy(),
    }


def load(out):
    m = json.loads((out / "manifest.json").read_text())
    assert m["code_hash"] == fingerprint(), "Code drift since preparation"
    assert m["data_sha256"] == hashlib.sha256((out / "paired.parquet").read_bytes()).hexdigest()
    frame = pd.read_parquet(out / "paired.parquet")
    pools = get_optiprime_locus_pools(frame, m["features"], min_candidates=30, max_loci=None)
    assert len(pools) == m["n_pools"] == 179
    return m, pools


def worker(args):
    import torch

    torch.set_num_threads(2)
    m, pools = load(args.output)
    model = TabPFN3Surrogate(args.device, n_estimators=m["n_estimators"])
    dest = args.output / ("pilot" if args.stage == "pilot" else f"shard_{args.shard}")
    dest.mkdir(exist_ok=True)
    started = time.time()
    selected = [(0, pools[0])] if args.stage == "pilot" else list(enumerate(pools))[args.shard :: 4]
    if args.stage == "pilot":
        pool = pools[0]
        x = pool.features.to_numpy()
        model.fit(x, pool.y_cheap, np.zeros(len(x)))
        mean, width = model.predict(x)
        single, single_width = model.predict(x[:1])
        np.testing.assert_allclose(mean[:1], single, atol=1e-3, rtol=1e-3)
        np.testing.assert_allclose(width[:1], single_width, atol=1e-3, rtol=1e-3)
        perm_mean, perm_width = model.predict(x[::-1])
        np.testing.assert_allclose(mean, perm_mean[::-1], atol=1e-3, rtol=1e-3)
        np.testing.assert_allclose(width, perm_width[::-1], atol=1e-3, rtol=1e-3)
        save(
            dest / "validation.json",
            {
                "status": "passed",
                "batch_single_mean_max_abs": float(abs(mean[:1] - single).max()),
                "batch_single_width_max_abs": float(abs(width[:1] - single_width).max()),
                "query_order_max_abs": float(abs(mean - perm_mean[::-1]).max()),
                "uncertainty_range": [float(width.min()), float(width.max())],
            },
        )
    completed = 0
    for index, pool in selected:
        for seed in [42] if args.stage == "pilot" else m["seeds"]:
            for name in STRATEGIES:
                file = dest / f"pool{index:03d}_seed{seed}_{name}.json"
                if file.exists():
                    assert json.loads(file.read_text())["code_hash"] == m["code_hash"]
                    continue
                result = one_replay(pool, name, seed, model)
                result.update(pool_index=index, code_hash=m["code_hash"])
                save(file, result)
                completed += 1
        save(
            dest / "progress.json",
            {
                "finished_pool_index": index,
                "new_completed_runs": completed,
                "seconds": time.time() - started,
                "device": args.device,
            },
        )
        print(
            json.dumps(
                {
                    "pool_index": index,
                    "new_completed_runs": completed,
                    "seconds": time.time() - started,
                    "device": args.device,
                }
            ),
            flush=True,
        )
    model.release()
    save(
        dest / "complete.json",
        {"pools": len(selected), "seconds": time.time() - started, "code_hash": m["code_hash"]},
    )


def collect(out):
    m, pools = load(out)
    records, trajectories = [], []
    for shard in range(4):
        folder = out / f"shard_{shard}"
        assert (folder / "complete.json").exists()
        for file in sorted(folder.glob("pool*_seed*.json")):
            record = json.loads(file.read_text())
            assert record["code_hash"] == m["code_hash"]
            pool = pools[record["pool_index"]]
            h = record["history"]
            ids = h["selected_indices"]
            assert len(ids) == len(set(ids)) == 16
            np.testing.assert_allclose(h["revealed_y"], pool.y_expensive[ids])
            np.testing.assert_allclose(
                h["cumulative_best_y"], np.maximum.accumulate(pool.y_expensive[ids])
            )
            assert h["pool_id"] == pool.pool_id
            for r, audit in enumerate(record["round_audit"]):
                assert audit["previous_indices"] == ids[: r * 4]
                np.testing.assert_allclose(audit["previous_y"], pool.y_expensive[ids[: r * 4]])
            hits = np.asarray(h["cumulative_best_y"]) >= pool.hit_threshold
            first_hit = int(np.flatnonzero(hits)[0] + 1) if hits.any() else None
            rec = {
                "pool_id": pool.pool_id,
                "strategy": h["strategy_name"],
                "seed": h["seed"],
                "pool_max_y": float(pool.y_expensive.max()),
                "hit_threshold": pool.hit_threshold,
                "final_best_y": h["cumulative_best_y"][-1],
                "final_regret": float(pool.y_expensive.max() - h["cumulative_best_y"][-1]),
                "hit_at_b4": bool(hits[3]),
                "hit_at_b8": bool(hits[7]),
                "hit_at_b16": bool(hits[15]),
                "budget_to_hit": first_hit,
                "budget_to_hit_censored17": first_hit if first_hit is not None else 17,
            }
            records.append(rec)
            for i, idx in enumerate(ids):
                trajectories.append(
                    {
                        "pool_id": pool.pool_id,
                        "strategy": h["strategy_name"],
                        "seed": h["seed"],
                        "trial_step": i + 1,
                        "round": i // 4 + 1,
                        "candidate_index": idx,
                        "candidate_id": pool.candidate_ids[idx],
                        "y": h["revealed_y"][i],
                        "cumulative_best": h["cumulative_best_y"][i],
                        "hit": bool(hits[i]),
                        "regret": float(pool.y_expensive.max() - h["cumulative_best_y"][i]),
                    }
                )
    per = pd.DataFrame(records)
    assert len(per) == 179 * 3 * 5 and not per.duplicated(["pool_id", "strategy", "seed"]).any()
    per.to_csv(out / "optiprime_per_locus.csv", index=False)
    steps = pd.DataFrame(trajectories)
    steps.to_parquet(out / "optiprime_all_selections.parquet", index=False)
    summary = per.groupby("strategy").agg(
        n_runs=("seed", "size"),
        n_loci=("pool_id", "nunique"),
        sr_at_b4=("hit_at_b4", "mean"),
        sr_at_b8=("hit_at_b8", "mean"),
        sr_at_b16=("hit_at_b16", "mean"),
        mean_budget_to_hit_successes=("budget_to_hit", "mean"),
        mean_budget_to_hit_censored17=("budget_to_hit_censored17", "mean"),
        mean_final_best=("final_best_y", "mean"),
        mean_regret=("final_regret", "mean"),
    )
    summary.to_csv(out / "optiprime_summary_metrics.csv")
    steps.groupby(["strategy", "trial_step"]).agg(
        mean_best=("cumulative_best", "mean"),
        mean_regret=("regret", "mean"),
        hit_rate=("hit", "mean"),
    ).to_csv(out / "optiprime_trajectories.csv")
    report = "# TabPFN3: full 179-group OptiPrime replay\n\n"
    report += "179 spacer-target groups, 3 seeds, 5 strategies, 4 rounds of 4 selections. All outcomes are measured HEK293T/HeLa PE2 values.\n\n"
    report += "Success is reaching the within-group target 90th percentile. Summary success rates are fractions. First-hit averages among successful runs and a failure-penalized value (17 for no hit within 16 trials) are both provided.\n\n"
    report += "Groups can contain multiple intended edits at a spacer target. Results concern design selection in these published groups. The model uses the benchmark's existing 13 numeric/design-category features and a cell indicator.\n\n"
    report += (
        "```csv\n"
        + summary.to_csv()
        + "```\n\nAll 2,685 trajectories and 42,960 selections passed coverage, label and history checks.\n"
    )
    (out / "BENCHMARK_REPORT.md").write_text(report)
    save(
        out / "complete.json",
        {
            "status": "completed",
            "n_pools": 179,
            "runs": len(per),
            "selections": len(steps),
            "validated": True,
            "code_hash": m["code_hash"],
        },
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("stage", choices=["prepare", "pilot", "run", "collect"])
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--raw", type=Path)
    p.add_argument("--device", default="cuda:0", choices=[f"cuda:{i}" for i in range(4)])
    p.add_argument("--shard", type=int, default=0, choices=range(4))
    args = p.parse_args()
    if args.stage == "prepare":
        prepare(args)
    elif args.stage == "collect":
        collect(args.output)
    else:
        worker(args)
