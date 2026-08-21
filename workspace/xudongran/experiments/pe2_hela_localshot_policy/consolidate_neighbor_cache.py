"""Validate and consolidate four independently-built neighbour cache shards."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path

import numpy as np

from localshot_policy import LocalShotPolicyConfig, policy_signature


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--assets-dir", required=True, type=Path)
    parser.add_argument("--shard", required=True, action="append", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    config = LocalShotPolicyConfig()
    expected_signature = policy_signature(config)
    hela_rows = len(np.load(args.assets_dir / "hela_scaled.npy", mmap_mode="r"))
    parts: list[dict[str, np.ndarray | int]] = []
    for path in args.shard:
        with np.load(path, allow_pickle=False) as value:
            signature = str(value["policy_signature"].item())
            if signature != expected_signature:
                raise ValueError(f"policy signature mismatch in {path}")
            parts.append(
                {
                    "start": int(value["start"].item()),
                    "stop": int(value["stop"].item()),
                    "hela_neighbors": np.asarray(value["hela_neighbors"], dtype=np.int32),
                    "hela_squared_distances": np.asarray(
                        value["hela_squared_distances"], dtype=np.float32
                    ),
                    "query_source_neighbors": np.asarray(
                        value["query_source_neighbors"], dtype=np.int32
                    ),
                    "query_source_squared_distances": np.asarray(
                        value["query_source_squared_distances"], dtype=np.float32
                    ),
                    "hela_joint_source_neighbors": np.asarray(
                        value["hela_joint_source_neighbors"], dtype=np.int32
                    ),
                    "hela_joint_source_squared_distances": np.asarray(
                        value["hela_joint_source_squared_distances"], dtype=np.float32
                    ),
                }
            )
    parts.sort(key=lambda value: int(value["start"]))
    cursor = 0
    for part in parts:
        if int(part["start"]) != cursor:
            raise ValueError(f"cache shards have a gap or overlap at {cursor}")
        cursor = int(part["stop"])
    if cursor != hela_rows:
        raise ValueError(f"cache shards cover {cursor} of {hela_rows} HeLa rows")

    array_names = [
        "hela_neighbors",
        "hela_squared_distances",
        "query_source_neighbors",
        "query_source_squared_distances",
        "hela_joint_source_neighbors",
        "hela_joint_source_squared_distances",
    ]
    arrays = {
        name: np.concatenate([np.asarray(part[name]) for part in parts], axis=0)
        for name in array_names
    }
    if arrays["hela_neighbors"].shape != (hela_rows, config.hela_neighbor_depth):
        raise ValueError("consolidated HeLa cache has the wrong shape")
    for name in ["query_source_neighbors", "hela_joint_source_neighbors"]:
        if arrays[name].shape != (hela_rows, config.source_neighbor_depth):
            raise ValueError(f"consolidated {name} cache has the wrong shape")
    for name in [
        "hela_squared_distances",
        "query_source_squared_distances",
        "hela_joint_source_squared_distances",
    ]:
        if not np.isfinite(arrays[name]).all():
            raise ValueError(f"{name} contains non-finite distances")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    temporary = args.output.with_name(f".{args.output.name}.{os.getpid()}.tmp.npz")
    try:
        np.savez_compressed(
            temporary,
            policy_signature=np.asarray(expected_signature),
            **arrays,
        )
        os.replace(temporary, args.output)
    finally:
        if temporary.exists():
            temporary.unlink()
    print(
        json.dumps(
            {
                "format": "xudongran.pe2_hela_localshot_neighbor_cache.v1",
                "hela_rows": hela_rows,
                "shards": len(parts),
                "output": str(args.output),
                "shapes": {name: list(value.shape) for name, value in arrays.items()},
            }
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
