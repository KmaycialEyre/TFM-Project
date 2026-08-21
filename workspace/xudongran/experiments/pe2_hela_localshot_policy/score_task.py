"""Score one RNA's generated candidates with the selected local-shot policy."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

EXPERIMENTS_ROOT = Path(__file__).resolve().parents[1]
CROSS_CELL_ROOT = EXPERIMENTS_ROOT / "hek293t_cross_cell_adaptation"
if str(CROSS_CELL_ROOT) not in sys.path:
    sys.path.insert(0, str(CROSS_CELL_ROOT))

from pipeline.features import SourceFeatureTransformer  # noqa: E402

from build_neighbor_cache import exact_gpu_knn  # noqa: E402
from localshot_policy import (  # noqa: E402
    LocalShotPolicyConfig,
    assemble_context,
    combined_lexical_ranks,
    policy_signature,
    retrieval_quotas,
    select_local_context,
    target_locus_id,
)
from tabpfn_runner import (  # noqa: E402
    AuthorizedGpuContextBatchRegressor,
    predict_items_with_oom_backoff,
)

BASELINE_NAME = "tabpfn3_hela_localshot_policy_per_query_ctx1000"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-task-row", required=True, type=int)
    parser.add_argument("--generation-dir", required=True, type=Path)
    parser.add_argument("--assets-dir", required=True, type=Path)
    parser.add_argument("--neighbor-cache", required=True, type=Path)
    parser.add_argument("--source-scaled", required=True, type=Path)
    parser.add_argument("--transformer", required=True, type=Path)
    parser.add_argument("--model-path", required=True, type=Path)
    parser.add_argument("--selected-k", required=True, type=Path)
    parser.add_argument("--device", required=True)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--knn-query-batch-size", default=256, type=int)
    parser.add_argument("--pair-batch-size", default=56, type=int)
    parser.add_argument("--model-seed", default=42, type=int)
    return parser.parse_args()


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def atomic_json(path: Path, value: object) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def add_source_task_row(frame: pd.DataFrame, source_task_row: int) -> pd.DataFrame:
    result = frame.copy()
    if "source_task_row" in result:
        result = result.drop(columns=["source_task_row"])
    result.insert(0, "source_task_row", int(source_task_row))
    return result


def selection_hash(values: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(values, dtype=np.int64).tobytes()).hexdigest()


def main() -> int:
    args = parse_args()
    started = time.perf_counter()
    config = LocalShotPolicyConfig()
    selected = json.loads(args.selected_k.read_text(encoding="utf-8"))
    k = int(selected["selected_k"])
    quotas = retrieval_quotas(k, config)
    args.output_dir.mkdir(parents=True, exist_ok=False)

    candidates = pd.read_parquet(args.generation_dir / "candidates.parquet")
    features = pd.read_parquet(args.generation_dir / "features.parquet")
    requests = pd.read_parquet(args.generation_dir / "requests.parquet")
    primers = pd.read_parquet(args.generation_dir / "primers.parquet")
    errors = pd.read_parquet(args.generation_dir / "errors.parquet")
    if len(requests) != 1 or requests.iloc[0]["status"] != "ok" or len(errors):
        raise RuntimeError("generation output is not a clean single-task result")
    if candidates["design_id"].isna().any() or candidates["design_id"].duplicated().any():
        raise RuntimeError("candidate design IDs must be unique and non-null")
    if features["design_id"].isna().any() or features["design_id"].duplicated().any():
        raise RuntimeError("feature design IDs must be unique and non-null")
    if set(candidates["design_id"].astype(str)) != set(features["design_id"].astype(str)):
        raise RuntimeError("candidate and feature design IDs differ")
    candidate_order = candidates["design_id"].astype(str).tolist()
    features = features.set_index(features["design_id"].astype(str)).loc[candidate_order].reset_index(
        drop=True
    )

    transformer = SourceFeatureTransformer.load(args.transformer)
    query_x = transformer.transform(features)
    source_x = np.load(args.source_scaled, mmap_mode="r")
    source_y = np.load(args.assets_dir / "source_labels.npy", mmap_mode="r")
    source_meta = pd.read_parquet(args.assets_dir / "source_meta.parquet")
    source_ids = source_meta["observation_id"].astype(str).to_numpy()
    source_loci = source_meta["target_locus_id"].astype(str).to_numpy()
    floor_order = np.load(args.assets_dir / "floor_order.npy", mmap_mode="r")
    hela_x = np.load(args.assets_dir / "hela_scaled.npy", mmap_mode="r")
    hela_meta = pd.read_parquet(args.assets_dir / "hela_meta.parquet")
    hela_y = hela_meta["editing_efficiency_fraction"].to_numpy(dtype=np.float32)
    hela_ids = hela_meta["observation_id"].astype(str).to_numpy()
    hela_loci = hela_meta["target_locus_id"].astype(str).to_numpy()
    source_rank, hela_rank = combined_lexical_ranks(source_ids, hela_ids)

    cache_file = np.load(args.neighbor_cache, allow_pickle=False)
    if str(cache_file["policy_signature"].item()) != policy_signature(config):
        raise ValueError("neighbor cache policy signature mismatch")
    hela_joint_source_neighbors = np.asarray(
        cache_file["hela_joint_source_neighbors"], dtype=np.int32
    )

    task_target_ids = np.asarray(
        sorted(
            {
                target_locus_id(value)
                for value in candidates["canonical_target_74"].astype(str)
            }
        )
    )
    forbidden_hela = np.flatnonzero(np.isin(hela_loci, task_target_ids)).astype(np.int64)
    forbidden_source = np.flatnonzero(np.isin(source_loci, task_target_ids)).astype(np.int64)

    candidate_hela_neighbors, candidate_hela_distances, hela_knn_metrics = exact_gpu_knn(
        hela_x,
        query_x,
        neighbors=config.hela_neighbor_depth,
        device=args.device,
        query_batch_size=args.knn_query_batch_size,
    )
    candidate_source_neighbors, candidate_source_distances, source_knn_metrics = exact_gpu_knn(
        source_x,
        query_x,
        neighbors=config.source_neighbor_depth,
        device=args.device,
        query_batch_size=args.knn_query_batch_size,
    )

    model = AuthorizedGpuContextBatchRegressor(
        model_path=args.model_path,
        device=args.device,
        n_estimators=1,
        random_state=args.model_seed,
        context_budget=config.context_budget,
    )
    item_indices = np.arange(len(candidates), dtype=np.int64)

    def build_context(query_index: int):
        selection_for_query = select_local_context(
            k_shots=k,
            query_hela_neighbors=candidate_hela_neighbors[query_index],
            query_source_neighbors=candidate_source_neighbors[query_index],
            hela_shot_source_neighbors=hela_joint_source_neighbors,
            floor_order=floor_order,
            forbidden_hela_indices=forbidden_hela,
            forbidden_source_indices=forbidden_source,
            config=config,
        )
        context_x, context_y = assemble_context(
            selection_for_query,
            source_x=source_x,
            source_y=source_y,
            hela_x=hela_x,
            hela_y=hela_y,
            source_order_rank=source_rank,
            hela_order_rank=hela_rank,
            context_budget=config.context_budget,
        )
        audit = {
            "query_index": query_index,
            "design_id": candidate_order[query_index],
            "k": k,
            **selection_for_query.audit(quotas),
            "shot_indices_json": json.dumps(selection_for_query.shot_indices.tolist()),
            "shot_observation_ids_json": json.dumps(
                hela_ids[selection_for_query.shot_indices].tolist()
            ),
            "source_selection_sha256": selection_hash(
                selection_for_query.source_indices
            ),
        }
        return context_x, context_y, audit

    def progress(done: int, total: int) -> None:
        print(
            json.dumps(
                {
                    "event": "task_progress",
                    "source_task_row": args.source_task_row,
                    "device": args.device,
                    "done": done,
                    "total": total,
                }
            ),
            flush=True,
        )

    try:
        predictions, audits, inference_metrics = predict_items_with_oom_backoff(
            model,
            item_indices=item_indices,
            query_features=query_x,
            build_context=build_context,
            model_seed=args.model_seed,
            batch_limit=args.pair_batch_size,
            device=args.device,
            progress_callback=progress,
        )
    finally:
        model.release()
        cache_file.close()
    audit_frame = pd.DataFrame(audits)
    if len(predictions) != len(candidates) or len(audit_frame) != len(candidates):
        raise RuntimeError("candidate scoring outputs are incomplete")

    score_frame = pd.DataFrame(
        {
            "design_id": candidate_order,
            "predicted_efficiency": predictions.astype(np.float64),
            "nearest_hela_squared_distance": candidate_hela_distances[:, 0],
            "nearest_hek293t_squared_distance": candidate_source_distances[:, 0],
        }
    )
    ranked = candidates.merge(score_frame, on="design_id", how="left", validate="one_to_one")
    ranked = ranked.sort_values(
        ["predicted_efficiency", "design_id"],
        ascending=[False, True],
        kind="stable",
    ).reset_index(drop=True)
    ranked.insert(0, "source_task_row", int(args.source_task_row))
    ranked.insert(1, "baseline", BASELINE_NAME)
    ranked["rank"] = np.arange(1, len(ranked) + 1, dtype=np.int64)
    ranked["candidate_count"] = len(ranked)

    shot_rows: list[dict[str, object]] = []
    for row in audit_frame.itertuples(index=False):
        shot_indices = np.asarray(json.loads(row.shot_indices_json), dtype=np.int64)
        query_index = int(row.query_index)
        neighbor_positions = {
            int(value): position
            for position, value in enumerate(candidate_hela_neighbors[query_index])
        }
        for shot_rank, shot_index in enumerate(shot_indices, start=1):
            neighbor_position = neighbor_positions[int(shot_index)]
            shot_rows.append(
                {
                    "source_task_row": int(args.source_task_row),
                    "design_id": candidate_order[query_index],
                    "shot_rank": shot_rank,
                    "hela_observation_id": hela_ids[shot_index],
                    "hela_target_locus_id": hela_loci[shot_index],
                    "hela_label": float(hela_y[shot_index]),
                    "squared_feature_distance": float(
                        candidate_hela_distances[query_index, neighbor_position]
                    ),
                }
            )
    selected_shots = pd.DataFrame(shot_rows)

    np.savez_compressed(
        args.output_dir / "query_neighbors.npz",
        design_id=np.asarray(candidate_order, dtype="U"),
        candidate_hela_neighbors=candidate_hela_neighbors,
        candidate_hela_squared_distances=candidate_hela_distances,
        candidate_source_neighbors=candidate_source_neighbors,
        candidate_source_squared_distances=candidate_source_distances,
        task_target_locus_ids=task_target_ids.astype("U"),
    )
    ranked.to_parquet(args.output_dir / "ranked_candidates.parquet", index=False)
    ranked.head(10).to_csv(args.output_dir / "top10_candidates.csv", index=False)
    audit_frame.to_parquet(args.output_dir / "retrieval_audit.parquet", index=False)
    selected_shots.to_parquet(args.output_dir / "selected_hela_shots.parquet", index=False)
    add_source_task_row(requests, args.source_task_row).to_parquet(
        args.output_dir / "requests.parquet", index=False
    )
    add_source_task_row(primers, args.source_task_row).to_parquet(
        args.output_dir / "primers.parquet", index=False
    )

    manifest = {
        "format": "xudongran.pe2_hela_localshot_task_scores.v1",
        "baseline": BASELINE_NAME,
        "source_task_row": int(args.source_task_row),
        "device": args.device,
        "candidate_rows": len(candidates),
        "selected_k": k,
        "policy_signature": policy_signature(config),
        "policy": config.__dict__,
        "quotas": quotas.__dict__,
        "target_exclusion": {
            "task_canonical_target_locus_ids": task_target_ids.tolist(),
            "excluded_hela_rows": len(forbidden_hela),
            "excluded_hek293t_rows": len(forbidden_source),
            "applied_to_every_candidate": True,
        },
        "retrieval": {
            "hela_shots": "per-query feature kNN after target-locus exclusion",
            "source_floor": "label-stratified deterministic floor",
            "source_query": "per-query feature kNN",
            "source_shot_xy": "depthwise allocation over labeled HeLa shots in feature+label space",
            "query_labels_used": False,
            "shot_labels_used": True,
            "hela_knn": hela_knn_metrics,
            "source_knn": source_knn_metrics,
        },
        "tabpfn": {
            "model_path": str(args.model_path),
            "n_estimators": 1,
            "model_seed": int(args.model_seed),
            "requested_pair_batch_size": int(args.pair_batch_size),
            **inference_metrics,
        },
        "score_range": {
            "minimum": float(np.min(predictions)),
            "maximum": float(np.max(predictions)),
        },
        "source_files": {
            "generation_dir": str(args.generation_dir),
            "assets_dir": str(args.assets_dir),
            "neighbor_cache": str(args.neighbor_cache),
            "source_scaled": str(args.source_scaled),
            "transformer": str(args.transformer),
            "selected_k": str(args.selected_k),
        },
        "checksums": {
            "generation_candidates": sha256(args.generation_dir / "candidates.parquet"),
            "generation_features": sha256(args.generation_dir / "features.parquet"),
            "transformer": sha256(args.transformer),
            "model": sha256(args.model_path),
            "selected_k": sha256(args.selected_k),
        },
        "elapsed_seconds": time.perf_counter() - started,
    }
    atomic_json(args.output_dir / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
