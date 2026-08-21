"""Leave-one-locus-out HeLa validation for a contiguous query shard."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import time
from pathlib import Path

import numpy as np
import pandas as pd

from localshot_policy import (
    LocalShotPolicyConfig,
    assemble_context,
    build_forbidden_source_map,
    combined_lexical_ranks,
    policy_signature,
    retrieval_quotas,
    select_local_context,
)
from tabpfn_runner import (
    AuthorizedGpuContextBatchRegressor,
    predict_items_with_oom_backoff,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", required=True, type=Path)
    parser.add_argument("--neighbor-cache", required=True, type=Path)
    parser.add_argument("--source-scaled", required=True, type=Path)
    parser.add_argument("--model-path", required=True, type=Path)
    parser.add_argument("--device", required=True)
    parser.add_argument("--start", required=True, type=int)
    parser.add_argument("--stop", required=True, type=int)
    parser.add_argument("--output-dir", required=True, type=Path)
    parser.add_argument("--k", action="append", type=int)
    parser.add_argument("--pair-batch-size", default=56, type=int)
    parser.add_argument("--model-seed", default=42, type=int)
    return parser.parse_args()


def index_by_locus(values: np.ndarray) -> dict[str, np.ndarray]:
    grouped: dict[str, list[int]] = {}
    for index, raw in enumerate(np.asarray(values).astype(str)):
        grouped.setdefault(raw, []).append(index)
    return {
        locus: np.asarray(indices, dtype=np.int64)
        for locus, indices in grouped.items()
    }


def selection_hash(values: np.ndarray) -> str:
    return hashlib.sha256(np.asarray(values, dtype=np.int64).tobytes()).hexdigest()


def atomic_json(path: Path, value: object) -> None:
    temporary = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    temporary.write_text(
        json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    os.replace(temporary, path)


def main() -> int:
    args = parse_args()
    started = time.perf_counter()
    config = LocalShotPolicyConfig()
    k_values = args.k or [4, 8, 16, 32, 64]
    if len(set(k_values)) != len(k_values):
        raise ValueError("k levels must be unique")
    args.output_dir.mkdir(parents=True, exist_ok=False)

    hela_x = np.load(args.assets_dir / "hela_scaled.npy", mmap_mode="r")
    hela_meta = pd.read_parquet(args.assets_dir / "hela_meta.parquet")
    hela_y = hela_meta["editing_efficiency_fraction"].to_numpy(dtype=np.float32)
    hela_ids = hela_meta["observation_id"].astype(str).to_numpy()
    hela_loci = hela_meta["target_locus_id"].astype(str).to_numpy()
    source_x = np.load(args.source_scaled, mmap_mode="r")
    source_y = np.load(args.assets_dir / "source_labels.npy", mmap_mode="r")
    source_meta = pd.read_parquet(args.assets_dir / "source_meta.parquet")
    source_ids = source_meta["observation_id"].astype(str).to_numpy()
    source_loci = source_meta["target_locus_id"].astype(str).to_numpy()
    floor_order = np.load(args.assets_dir / "floor_order.npy", mmap_mode="r")
    if not 0 <= args.start < args.stop <= len(hela_x):
        raise ValueError("invalid validation shard boundaries")

    cache_file = np.load(args.neighbor_cache, allow_pickle=False)
    if str(cache_file["policy_signature"].item()) != policy_signature(config):
        raise ValueError("neighbor cache policy signature mismatch")
    hela_neighbors = np.asarray(cache_file["hela_neighbors"], dtype=np.int32)
    query_source_neighbors = np.asarray(
        cache_file["query_source_neighbors"], dtype=np.int32
    )
    hela_joint_source_neighbors = np.asarray(
        cache_file["hela_joint_source_neighbors"], dtype=np.int32
    )
    if len(hela_neighbors) != len(hela_x):
        raise ValueError("neighbor cache does not align with HeLa rows")

    hela_forbidden = index_by_locus(hela_loci)
    source_forbidden = build_forbidden_source_map(source_loci, hela_forbidden)
    source_rank, hela_rank = combined_lexical_ranks(source_ids, hela_ids)
    item_indices = np.arange(args.start, args.stop, dtype=np.int64)

    model = AuthorizedGpuContextBatchRegressor(
        model_path=args.model_path,
        device=args.device,
        n_estimators=1,
        random_state=args.model_seed,
        context_budget=config.context_budget,
    )
    prediction_frames: list[pd.DataFrame] = []
    audit_frames: list[pd.DataFrame] = []
    inference_by_k: dict[str, object] = {}
    try:
        for k in k_values:
            quotas = retrieval_quotas(k, config)

            def build_context(query_index: int):
                locus = hela_loci[query_index]
                selection = select_local_context(
                    k_shots=k,
                    query_hela_neighbors=hela_neighbors[query_index],
                    query_source_neighbors=query_source_neighbors[query_index],
                    hela_shot_source_neighbors=hela_joint_source_neighbors,
                    floor_order=floor_order,
                    forbidden_hela_indices=hela_forbidden[locus],
                    forbidden_source_indices=source_forbidden[locus],
                    config=config,
                )
                context_x, context_y = assemble_context(
                    selection,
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
                    "observation_id": hela_ids[query_index],
                    "target_locus_id": locus,
                    "k": k,
                    **selection.audit(quotas),
                    "shot_indices_json": json.dumps(selection.shot_indices.tolist()),
                    "shot_observation_ids_json": json.dumps(
                        hela_ids[selection.shot_indices].tolist()
                    ),
                    "source_selection_sha256": selection_hash(selection.source_indices),
                }
                return context_x, context_y, audit

            def progress(done: int, total: int) -> None:
                print(
                    json.dumps(
                        {
                            "event": "validation_progress",
                            "device": args.device,
                            "k": k,
                            "done": done,
                            "total": total,
                        }
                    ),
                    flush=True,
                )

            predictions, audits, metrics = predict_items_with_oom_backoff(
                model,
                item_indices=item_indices,
                query_features=hela_x,
                build_context=build_context,
                model_seed=args.model_seed,
                batch_limit=args.pair_batch_size,
                device=args.device,
                progress_callback=progress,
            )
            prediction_frames.append(
                pd.DataFrame(
                    {
                        "query_index": item_indices,
                        "observation_id": hela_ids[item_indices],
                        "target_locus_id": hela_loci[item_indices],
                        "k": int(k),
                        "y_true": hela_y[item_indices],
                        "prediction": predictions,
                    }
                )
            )
            audit_frames.append(pd.DataFrame(audits))
            inference_by_k[str(k)] = metrics
    finally:
        model.release()
        cache_file.close()

    predictions = pd.concat(prediction_frames, ignore_index=True)
    audits = pd.concat(audit_frames, ignore_index=True)
    expected_rows = len(item_indices) * len(k_values)
    if len(predictions) != expected_rows or len(audits) != expected_rows:
        raise RuntimeError("validation outputs are incomplete")
    predictions.to_parquet(args.output_dir / "predictions.parquet", index=False)
    audits.to_parquet(args.output_dir / "retrieval_audit.parquet", index=False)

    manifest = {
        "format": "xudongran.pe2_hela_localshot_validation_shard.v1",
        "device": args.device,
        "start": args.start,
        "stop": args.stop,
        "query_rows": len(item_indices),
        "k_levels": k_values,
        "policy_signature": policy_signature(config),
        "policy": config.__dict__,
        "same_locus_excluded_from_hela": True,
        "same_locus_excluded_from_hek293t": True,
        "query_labels_used_for_retrieval": False,
        "shot_labels_used_for_joint_retrieval": True,
        "inference": inference_by_k,
        "elapsed_seconds": time.perf_counter() - started,
    }
    atomic_json(args.output_dir / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
