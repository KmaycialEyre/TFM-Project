"""Run one real prism job in a disposable process, streaming completed scores."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

from schema import ROOT, MAX_ROWS, preview, read_input

EXPERIMENT = ROOT / "research/team/experiments/pe2_hela_localshot_policy"
sys.path.insert(0, str(EXPERIMENT))
sys.path.insert(0, str(EXPERIMENT.parent / "hek293t_cross_cell_adaptation"))


def emit(**event):
    print("WEBUI_EVENT " + json.dumps(event, ensure_ascii=False, allow_nan=False), flush=True)


def result_metadata(frame, *, run_version="primetab_webui_20261002"):
    """Add competition result fields without changing scores or row order."""
    result = frame.copy()
    if "candidate_id" not in result:
        identity = "design_id" if "design_id" in result else "rna_id"
        result["candidate_id"] = result[identity]
    result["track"] = "track_2_prime_editing"
    result["run_version"] = run_version
    result["notes"] = "Model prediction; wet-lab editing efficiency not measured"
    return result


def prepare(path):
    import pandas as pd
    mode, frame = read_input(path)
    if mode == "features":
        return frame
    from pipelines.generator_ranker.task_csv import load_generator_tasks
    from pipelines.generator_ranker.generator import generate
    tables = []
    for task in load_generator_tasks(path):
        emit(phase="generating")
        generated = generate(task.request, config=task.config)
        if len(generated.errors) or generated.candidates.empty:
            raise ValueError(f"第 {task.task_row} 项任务未能完整生成候选，请检查编辑序列。")
        extra = [c for c in generated.features if c not in generated.candidates or c == "design_id"]
        table = generated.candidates.merge(generated.features[extra], on="design_id", validate="one_to_one")
        table["source_task_row"] = task.task_row
        tables.append(table)
        if sum(len(t) for t in tables) > MAX_ROWS:
            raise ValueError(f"生成结果超过 {MAX_ROWS} 条，请减少任务或 PBS/RTT 长度组合。")
    result = pd.concat(tables, ignore_index=True)
    result["rna_id"] = [f"RNA-{i+1:03d}" for i in range(len(result))]
    return result


def run(args):
    if getattr(args, "generate_only", False):
        frame = prepare(args.input).reset_index(drop=True)
        frame.to_csv(args.output / "candidates.csv", index=False, encoding="utf-8-sig")
        emit(status="generated", phase="generated", prepared=True, total=len(frame),
             rows=preview(frame, "features"), current=[])
        return
    import numpy as np
    import pandas as pd
    from pipeline.features import SourceFeatureTransformer
    from build_neighbor_cache import exact_gpu_knn
    from localshot_policy import (LocalShotPolicyConfig, assemble_context, combined_lexical_ranks,
                                 policy_signature, select_local_context, target_locus_id)
    from tabpfn_runner import AuthorizedGpuContextBatchRegressor, predict_items_with_oom_backoff

    started = time.perf_counter()
    frame = prepare(args.input).reset_index(drop=True)
    rows = preview(frame, "features")
    emit(phase="features", prepared=True, total=len(frame), rows=rows)
    config = LocalShotPolicyConfig()
    selection = json.loads((EXPERIMENT / "results/validation_selected_k.json").read_text())
    k = int(selection["selected_k"])
    assets = args.resources / "data/design_assets"
    features = args.resources / "data/tfm_features"
    model_path = args.resources / "models/tabpfn-v3-regressor-v3_default.ckpt"
    query_x = SourceFeatureTransformer.load(features / "transformer.npz").transform(frame)
    source_x = np.load(features / "source_scaled.npy", mmap_mode="r")
    source_y = np.load(assets / "source_labels.npy", mmap_mode="r")
    source_meta = pd.read_parquet(assets / "source_meta.parquet")
    hela_x = np.load(assets / "hela_scaled.npy", mmap_mode="r")
    hela_meta = pd.read_parquet(assets / "hela_meta.parquet")
    hela_y = hela_meta.editing_efficiency_fraction.to_numpy(dtype=np.float32)
    source_rank, hela_rank = combined_lexical_ranks(source_meta.observation_id.astype(str).to_numpy(),
                                                  hela_meta.observation_id.astype(str).to_numpy())
    floor_order = np.load(assets / "floor_order.npy", mmap_mode="r")
    with np.load(assets / "hela_source_neighbors.npz", allow_pickle=False) as cache:
        if str(cache["policy_signature"].item()) != policy_signature(config):
            raise ValueError("参考样本缓存与当前模型配置不匹配。")
        joint = np.asarray(cache["hela_joint_source_neighbors"], dtype=np.int32)
    loci = np.array(sorted({target_locus_id(str(v)) for v in frame.canonical_target_74}))
    forbidden_source = np.flatnonzero(np.isin(source_meta.target_locus_id.astype(str), loci)).astype(np.int64)
    forbidden_hela = np.flatnonzero(np.isin(hela_meta.target_locus_id.astype(str), loci)).astype(np.int64)
    emit(phase="retrieval")
    hn, _, _ = exact_gpu_knn(hela_x, query_x, neighbors=config.hela_neighbor_depth,
                             device=args.device, query_batch_size=256)
    sn, _, _ = exact_gpu_knn(source_x, query_x, neighbors=config.source_neighbor_depth,
                             device=args.device, query_batch_size=256)
    emit(phase="model")
    model = AuthorizedGpuContextBatchRegressor(model_path=model_path, device=args.device, n_estimators=1,
                                             random_state=42, context_budget=config.context_budget)
    original_predict = model.predict_pairs
    cursor = 0
    def tracked_predict(contexts, labels, queries, **kwargs):
        nonlocal cursor
        indices = list(range(cursor, cursor + len(queries)))
        emit(phase="scoring", status="running", current=indices)
        result = original_predict(contexts, labels, queries, **kwargs)
        scores = np.asarray(result.predictions).reshape(-1)
        if not np.isfinite(scores).all():
            raise ValueError("模型返回了无效评分。")
        cursor += len(scores)
        emit(phase="scoring", done=cursor, current=[],
             scores=[{"index": i, "score": float(s)} for i, s in zip(indices, scores)])
        return result
    model.predict_pairs = tracked_predict
    def build_context(index):
        chosen = select_local_context(k_shots=k, query_hela_neighbors=hn[index], query_source_neighbors=sn[index],
                                      hela_shot_source_neighbors=joint, floor_order=floor_order,
                                      forbidden_hela_indices=forbidden_hela, forbidden_source_indices=forbidden_source,
                                      config=config)
        x, y = assemble_context(chosen, source_x=source_x, source_y=source_y, hela_x=hela_x, hela_y=hela_y,
                                 source_order_rank=source_rank, hela_order_rank=hela_rank,
                                 context_budget=config.context_budget)
        audit = {"query_index": int(index), "source_indices_sha256": hashlib.sha256(chosen.source_indices.tobytes()).hexdigest(),
                 "hela_indices": chosen.shot_indices.tolist()}
        return x, y, audit
    try:
        predictions, audits, metrics = predict_items_with_oom_backoff(model, item_indices=np.arange(len(frame)),
            query_features=query_x, build_context=build_context, model_seed=42, batch_limit=args.pair_batch_size,
            device=args.device)
    finally:
        model.release()
    emit(phase="exporting", current=[])
    output = frame.copy()
    output["rna_id"] = [r["name"] for r in rows]
    output["input_row"] = np.arange(1, len(frame)+1)
    output["predicted_efficiency"] = predictions.astype(np.float64)
    output["predicted_efficiency_percent"] = predictions.astype(np.float64) * 100
    output["model"] = "prism"
    output["cell_line"] = "HeLa"
    output = output.sort_values(["predicted_efficiency", "input_row"], ascending=[False, True], kind="stable")
    output["rank"] = np.arange(1, len(output)+1)
    output = result_metadata(output)
    # Escape user-supplied strings that spreadsheets could evaluate as formulas.
    for column in output.select_dtypes(include=["object", "string"]):
        output[column] = output[column].map(lambda x: "'"+x if isinstance(x,str) and x.lstrip().startswith(("=", "+", "-", "@")) else x)
    output.to_csv(args.output / "results.csv", index=False, encoding="utf-8-sig")
    manifest = {"model": "prism", "cell_line": "HeLa", "model_seed": 42, "n_estimators": 1,
                "track": "track_2_prime_editing", "run_version": "primetab_webui_20261002",
                "context_rows": config.context_budget, "hela_shots": k, "same_locus_exclusion": True,
                "input_sha256": hashlib.sha256(args.input.read_bytes()).hexdigest(), "rows": len(frame),
                "prediction_scale": "editing_efficiency_fraction", "scores_clipped": False,
                "elapsed_seconds": time.perf_counter()-started, "inference": metrics, "contexts": audits}
    (args.output / "manifest.json").write_text(json.dumps(manifest, indent=2)+"\n")
    emit(status="complete", phase="exporting", done=len(frame), current=[])


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--resources", type=Path, required=True)
    parser.add_argument("--device", default="cuda:0")
    parser.add_argument("--pair-batch-size", type=int, default=4)
    parser.add_argument("--generate-only", action="store_true")
    args = parser.parse_args()
    try:
        run(args)
    except Exception as exc:
        import traceback
        traceback.print_exc()
        emit(status="failed", error=str(exc) if isinstance(exc, ValueError) else "评分执行失败，请查看任务日志。")
        sys.exit(1)
