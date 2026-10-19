"""Small, local-only TabPFN duplication pilot; no previous run is overwritten."""
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import dataclasses
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))
for key in ("HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "HF_HUB_DISABLE_XET", "TABPFN_DISABLE_TELEMETRY"):
    os.environ[key] = "1"

from unipe.nshot.backends import DEFAULT_TABPFN_CKPT, affine_on_shots
from unipe.nshot.episodes import generate_episode
from unipe.nshot.markers import attach_column

SEEDS = [30, 31, 32, 33, 34]
MECHANISMS = ["none", "scale", "local_reversal"]
REPEATS = [1, 2, 4, 8]


def build_context(episode, *, k=4, repeats=1, source_padding=False):
    """Return rows and provenance IDs; copies retain the original noisy label."""
    if not 1 <= k <= len(episode.shot_y) or repeats < 1:
        raise ValueError("invalid k or repeat count")
    source_ids = np.arange(len(episode.source_y))
    shot_ids = np.tile(np.arange(k), repeats)
    if source_padding:
        extra_count = k * (repeats - 1)
        order = np.random.default_rng(episode.seed + 10000).permutation(source_ids)
        source_ids = np.concatenate([source_ids, np.resize(order, extra_count)])
        shot_ids = np.arange(k)
    x = np.vstack([episode.source_x[source_ids], episode.shot_x[shot_ids]])
    y = np.concatenate([episode.source_y[source_ids], episode.shot_y[shot_ids]])
    return x, y, source_ids, shot_ids


def bind_arrays(x, query_x, n_source, bound):
    if not bound:
        return x.copy(), query_x.copy()
    marker = np.concatenate([np.zeros(n_source), np.ones(len(x) - n_source)])
    query_b = attach_column(query_x, np.ones(len(query_x)))
    query_a = attach_column(query_x, np.zeros(len(query_x)))
    return attach_column(x, marker), np.vstack([query_b, query_a])


class LocalModel:
    def __init__(self):
        import tabpfn
        import torch

        if not DEFAULT_TABPFN_CKPT.is_file():
            raise FileNotFoundError(f"Missing cached checkpoint: {DEFAULT_TABPFN_CKPT}")
        self.calls = 0
        self.identity = {
            "tabpfn": tabpfn.__version__, "torch": torch.__version__,
            "python": sys.executable, "device": "cpu", "n_estimators": 1,
            "model_seed": 0, "torch_threads": torch.get_num_threads(),
            "checkpoint": str(DEFAULT_TABPFN_CKPT),
            "checkpoint_bytes": DEFAULT_TABPFN_CKPT.stat().st_size,
        }

    def predict(self, x, y, query):
        from tabpfn import TabPFNRegressor

        model = TabPFNRegressor(
            model_path=str(DEFAULT_TABPFN_CKPT), device="cpu", n_estimators=1,
            auto_scale_n_estimators=False, random_state=0,
            ignore_pretraining_limits=True, n_preprocessing_jobs=1,
            show_progress_bar=False, inference_config={"SUBSAMPLE_SAMPLES": None},
        )
        model.fit(np.asarray(x, float), np.asarray(y, float))
        self.calls += 1
        config = dataclasses.asdict(model.inference_config_)
        if "resolved_inference_config" not in self.identity:
            self.identity["resolved_inference_config"] = config
        assert model.inference_config_.SUBSAMPLE_SAMPLES is None
        pred = np.asarray(model.predict(np.asarray(query, float)), float)
        if pred.shape != (len(query),) or not np.isfinite(pred).all():
            raise RuntimeError("Invalid prediction; no fallback is permitted")
        return pred


def digest(*arrays):
    result = hashlib.sha256()
    for array in arrays:
        value = np.ascontiguousarray(array)
        result.update(str(value.shape).encode())
        result.update(value.tobytes())
    return result.hexdigest()


def aggregate(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[(row["mechanism"], row["condition"])].append(row)
    result = []
    for (mechanism, condition), values in groups.items():
        item = {"mechanism": mechanism, "condition": condition, "n_episodes": len(values)}
        for metric in ("mae_b", "mae_a_query_as_a", "mae_b_query_as_a", "switch_error"):
            numbers = [value[metric] for value in values]
            item[metric] = float(np.mean(numbers))
            item[metric + "_sd_across_episodes"] = float(np.std(numbers, ddof=1))
        result.append(item)
    return result


def make_report(summary, rows, elapsed, calls, fingerprint):
    lookup = {(row["mechanism"], row["condition"]): row for row in summary}
    lines = [
        "# n-shot 重复：本地合成 pilot", "",
        f"5 个任务种子 {SEEDS} × 3 种机制；每个任务 32 条 source、固定的 64 个 query。",
        "主实验只有 4 个独立目标 shot，各出现 1/2/4/8 次。所有副本逐值相同，包括测量噪声。",
        "先生成 16 个 shot 的共同池，再取前 4/16 个；source、query 和原始噪声不随条件改变。",
        f"官方 TabPFN 8.0.8/v3 本地 CPU，n_estimators=1；{calls} 次拟合，{elapsed:.1f} 秒。",
        f"实际 FINGERPRINT_FEATURE={fingerprint}；SUBSAMPLE_SAMPLES=None；其他预处理保持已安装默认。",
        "合成先导实验，不是真实 PE 验证；五个任务不构成普遍性或显著性证明。", "",
        "## 主结果：目标 query 的 MAE（先每任务平均，再跨任务平均）", "",
        "| 机制 | 域标记 | r=1 | r=2 | r=4 | r=8 | r8 优于 r1 的任务数 |",
        "|---|---|---:|---:|---:|---:|---:|",
    ]
    for mechanism in MECHANISMS:
        for binding in ("blind", "bound"):
            numbers = [lookup[(mechanism, f"{binding}_r{r}")]["mae_b"] for r in REPEATS]
            per_seed = {(row["seed"], row["condition"]): row for row in rows if row["mechanism"] == mechanism}
            wins = sum(per_seed[(seed, f"{binding}_r8")]["mae_b"] < per_seed[(seed, f"{binding}_r1")]["mae_b"] for seed in SEEDS)
            lines.append(f"| {mechanism} | {binding} | " + " | ".join(f"{n:.4f}" for n in numbers) + f" | {wins}/5 |")
    lines += ["", "## 对照：同一组固定 query", "",
              "source_pad_r8 增加 28 条已有 source 的副本，使总长度同 r8（64 行），不是纯长度效应的完整分解。",
              "fresh16 使用 16 个不同 shot，输入长度同 4-shot×4（48 行）；它消耗更多独立目标观测。",
              "affine4/16 在对应数量的 shot 上拟合 source-only 预测到目标标签的仿射映射，不使用 query 标签。", "",
              "| 条件 | none MAE | scale MAE | local_reversal MAE |",
              "|---|---:|---:|---:|"]
    for condition in ("blind_source_pad_r8", "bound_source_pad_r8", "blind_fresh16", "bound_fresh16", "source_only", "target_only4", "target_only16", "affine4", "affine16"):
        numbers = [lookup[(m, condition)]["mae_b"] for m in MECHANISMS]
        lines.append(f"| {condition} | " + " | ".join(f"{n:.4f}" for n in numbers) + " |")
    lines += ["", "## 切换 query 域：同一 x、同一拟合上下文", "",
              "MAE_A 使用 query 标成源域 A 时的预测。switch_error = mean(abs((pred_B−pred_A)−(truth_B−truth_A)))。", "",
              "| 机制 | r | MAE_B（query=B） | MAE_A（query=A） | switch_error |",
              "|---|---:|---:|---:|---:|"]
    for mechanism in MECHANISMS:
        for r in (1, 8):
            row = lookup[(mechanism, f"bound_r{r}")]
            lines.append(f"| {mechanism} | {r} | {row['mae_b']:.4f} | {row['mae_a_query_as_a']:.4f} | {row['switch_error']:.4f} |")
    lines += ["", "## 范围与未运行项", "",
              "- 默认预处理下的端到端效果；不能直接解释为 attention 权重或似然权重乘 r。",
              "- 主实验固定 source 数量，输入总长度随 r 增长；source padding 只是方向性对照。",
              "- 未扫描 fingerprint 开关、输入行顺序、模型种子、更多 source 数量、shot 标签扰动或独立噪声强度。",
              "- 未测预测区间、真实实验室迁移、真实 PE 数据、主动选择 shot 或昂贵实验节省。",
              "- 本轮未按结果挑选 r、种子或机制；不能将局部最优 r 当作部署参数。",
              "- metrics.json 保留逐任务指标；summary.json 的标准差单位是独立任务，不是复制行或 query。",
              "- episodes.npz 保留生成数据，predictions.npz 保留预测与上下文行索引；manifest.json 在拟合前写入。", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "runs" / f"nshot_repetition_pilot_{stamp}")
    args = parser.parse_args()
    destination = args.output_dir.resolve()
    destination.mkdir(parents=True, exist_ok=False)
    manifest = {
        "created_utc": stamp, "seeds": SEEDS, "mechanisms": MECHANISMS,
        "repeats": REPEATS, "n_source": 32, "k_primary": 4, "k_pool": 16,
        "n_query": 64, "noise_sd": 0.03, "model_seed": 0,
        "script": str(Path(__file__).resolve()),
        "script_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "git_head": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
        "scientific_scope": "Synthetic paired exploratory pilot; no test-set tuning; no real PE claims",
        "input_convention": "full shot block tiled r times; source first; numeric domain column 0/1; query B then A",
        "planned_fits": 225,
    }
    (destination / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    print(f"Output: {destination}", flush=True)
    start = time.perf_counter()
    model = LocalModel()
    rows, raw, data, audits = [], {}, {}, []

    def record(ep, condition, pred_b, pred_a, *, k, repeats, source_ids, shot_ids, context_x, context_y):
        key = f"{ep.mechanism}_s{ep.seed}_{condition}"
        raw[key + "_pred_b"] = pred_b
        raw[key + "_pred_a"] = pred_a
        raw[key + "_source_ids"] = source_ids
        raw[key + "_shot_ids"] = shot_ids
        rows.append({
            "mechanism": ep.mechanism, "seed": ep.seed, "condition": condition,
            "k_unique": k, "repeats": repeats, "source_rows": len(source_ids),
            "target_rows": len(shot_ids), "input_rows": len(context_y),
            "context_sha256": digest(context_x, context_y), "prediction_key": key,
            "mae_b": float(np.mean(np.abs(pred_b - ep.y_query_b))),
            "mae_a_query_as_a": float(np.mean(np.abs(pred_a - ep.y_query_a))),
            "mae_b_query_as_a": float(np.mean(np.abs(pred_a - ep.y_query_b))),
            "switch_error": float(np.mean(np.abs((pred_b - pred_a) - (ep.y_query_b - ep.y_query_a)))),
        })

    for mechanism in MECHANISMS:
        for seed in SEEDS:
            ep = generate_episode(mechanism=mechanism, seed=seed, split_role="pilot", n_source=32, n_shot=16, n_query=64)
            prefix = f"{mechanism}_s{seed}"
            for field in ("source_x", "source_y", "shot_x", "shot_y", "query_x", "y_query_a", "y_query_b"):
                data[prefix + "_" + field] = getattr(ep, field)
            frozen = digest(ep.source_x, ep.source_y, ep.shot_x, ep.shot_y, ep.query_x)
            variants = [(f"r{r}", 4, r, False) for r in REPEATS] + [("source_pad_r8", 4, 8, True), ("fresh16", 16, 1, False)]
            for name, k, repeats, padding in variants:
                x, y, source_ids, shot_ids = build_context(ep, k=k, repeats=repeats, source_padding=padding)
                if not padding:
                    assert np.array_equal(source_ids, np.arange(32))
                    assert np.array_equal(shot_ids, np.tile(np.arange(k), repeats))
                for bound in (False, True):
                    cx, qx = bind_arrays(x, ep.query_x, len(source_ids), bound)
                    pred = model.predict(cx, y, qx)
                    pred_b = pred[:64]
                    pred_a = pred[64:] if bound else pred_b.copy()
                    condition = f"{'bound' if bound else 'blind'}_{name}"
                    record(ep, condition, pred_b, pred_a, k=k, repeats=repeats if not padding else 1,
                           source_ids=source_ids, shot_ids=shot_ids, context_x=cx, context_y=y)
            source_pred = model.predict(ep.source_x, ep.source_y, np.vstack([ep.shot_x, ep.query_x]))
            pred_q = source_pred[16:]
            record(ep, "source_only", pred_q, pred_q, k=0, repeats=0, source_ids=np.arange(32),
                   shot_ids=np.array([], int), context_x=ep.source_x, context_y=ep.source_y)
            for k in (4, 16):
                pred_t = model.predict(ep.shot_x[:k], ep.shot_y[:k], ep.query_x)
                record(ep, f"target_only{k}", pred_t, pred_t, k=k, repeats=1, source_ids=np.array([], int),
                       shot_ids=np.arange(k), context_x=ep.shot_x[:k], context_y=ep.shot_y[:k])
                pred_c = affine_on_shots(source_pred[:k], ep.shot_y[:k], pred_q)
                record(ep, f"affine{k}", pred_c, pred_q, k=k, repeats=1, source_ids=np.arange(32),
                       shot_ids=np.arange(k), context_x=np.vstack([ep.source_x, ep.shot_x[:k]]),
                       context_y=np.concatenate([ep.source_y, ep.shot_y[:k]]))
            assert frozen == digest(ep.source_x, ep.source_y, ep.shot_x, ep.shot_y, ep.query_x)
            audits.append({"mechanism": mechanism, "seed": seed, "inputs_unchanged": True,
                           "episode_sha256": frozen, "n_shots_in_reversal_region": int(np.sum(ep.shot_x[:4, 0] > 0))})
            print(f"{prefix}: complete; fits={model.calls}; elapsed={time.perf_counter()-start:.1f}s", flush=True)
    assert model.calls == manifest["planned_fits"]
    assert len(rows) == 255
    elapsed = time.perf_counter() - start
    summary = aggregate(rows)
    for filename, value in (("metrics.json", rows), ("summary.json", summary), ("audits.json", audits),
                            ("run_record.json", {"status": "complete", "elapsed_seconds": elapsed, "fits": model.calls, **model.identity})):
        (destination / filename).write_text(json.dumps(value, indent=2, default=str), encoding="utf-8")
    np.savez_compressed(destination / "predictions.npz", **raw)
    np.savez_compressed(destination / "episodes.npz", **data)
    fingerprint = model.identity["resolved_inference_config"]["FINGERPRINT_FEATURE"]
    report = make_report(summary, rows, elapsed, model.calls, fingerprint)
    (destination / "RESULTS.md").write_text(report, encoding="utf-8")
    print(report, flush=True)


if __name__ == "__main__":
    main()
