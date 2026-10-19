"""Prepare aligned HeLa/HEK293T arrays for the local-shot experiment."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

EXPERIMENTS_ROOT = Path(__file__).resolve().parents[1]
CROSS_CELL_ROOT = EXPERIMENTS_ROOT / "hek293t_cross_cell_adaptation"
if str(CROSS_CELL_ROOT) not in sys.path:
    sys.path.insert(0, str(CROSS_CELL_ROOT))

from pipeline.features import SourceFeatureTransformer  # noqa: E402

from localshot_policy import (  # noqa: E402
    LocalShotPolicyConfig,
    balanced_quantile_order,
    policy_signature,
)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--wide-table", required=True, type=Path)
    parser.add_argument("--source-manifest", required=True, type=Path)
    parser.add_argument("--source-scaled", required=True, type=Path)
    parser.add_argument("--transformer", required=True, type=Path)
    parser.add_argument("--output-dir", required=True, type=Path)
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


def main() -> int:
    args = parse_args()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    config = LocalShotPolicyConfig()
    transformer = SourceFeatureTransformer.load(args.transformer)

    columns = list(
        dict.fromkeys(
            [
                "observation_id",
                "target_locus_id",
                "cell_line",
                "editing_efficiency_fraction",
                *transformer.feature_names,
            ]
        )
    )
    wide = pd.read_parquet(args.wide_table, columns=columns)
    if wide["observation_id"].isna().any() or wide["observation_id"].duplicated().any():
        raise ValueError("wide-table observation IDs must be unique and non-null")

    hela = (
        wide.loc[wide["cell_line"].eq("HeLa")]
        .sort_values("observation_id", kind="stable")
        .reset_index(drop=True)
    )
    if len(hela) == 0:
        raise RuntimeError("no HeLa observations were found")
    hela_y = hela["editing_efficiency_fraction"].to_numpy(dtype=np.float32)
    hela_x = transformer.transform(hela)
    if not np.isfinite(hela_y).all() or ((hela_y < 0) | (hela_y > 1)).any():
        raise ValueError("HeLa labels must be finite fractions")

    source_meta = pd.read_parquet(
        args.source_manifest,
        columns=["observation_id", "target_locus_id", "row_position"],
    ).reset_index(drop=True)
    if source_meta["observation_id"].isna().any() or source_meta["observation_id"].duplicated().any():
        raise ValueError("source manifest observation IDs must be unique and non-null")
    # ``row_position`` refers to the original wide table, not the source
    # matrix.  The source matrix is produced by selecting IDs in manifest file
    # order, so file order itself is the alignment contract.
    source_x = np.load(args.source_scaled, mmap_mode="r")
    if source_x.shape != (len(source_meta), hela_x.shape[1]):
        raise ValueError(f"source/HeLa feature shape mismatch: {source_x.shape}/{hela_x.shape}")

    label_lookup = wide.set_index("observation_id")["editing_efficiency_fraction"]
    source_y = label_lookup.loc[source_meta["observation_id"]].to_numpy(dtype=np.float32)
    if not np.isfinite(source_y).all() or ((source_y < 0) | (source_y > 1)).any():
        raise ValueError("HEK293T labels must be finite fractions")

    overlap_loci = set(hela["target_locus_id"]).intersection(source_meta["target_locus_id"])
    overlap_source_rows = int(source_meta["target_locus_id"].isin(overlap_loci).sum())
    if len(overlap_loci) != hela["target_locus_id"].nunique():
        raise RuntimeError("expected every HeLa validation locus to exist in HEK293T")

    floor_order = balanced_quantile_order(
        source_y,
        bins=config.source_label_bins,
        random_state=config.random_state,
    )
    label_mean = float(source_y.mean())
    label_scale = max(float(source_y.std()), 1e-8)
    hela_joint = np.concatenate(
        [
            hela_x,
            config.label_weight * ((hela_y - label_mean) / label_scale)[:, None],
        ],
        axis=1,
    ).astype(np.float32, copy=False)

    np.save(args.output_dir / "hela_scaled.npy", hela_x)
    np.save(args.output_dir / "hela_joint_scaled.npy", hela_joint)
    np.save(args.output_dir / "source_labels.npy", source_y)
    np.save(args.output_dir / "floor_order.npy", floor_order)
    hela[["observation_id", "target_locus_id", "editing_efficiency_fraction"]].to_parquet(
        args.output_dir / "hela_meta.parquet", index=False
    )
    source_meta[["observation_id", "target_locus_id", "row_position"]].to_parquet(
        args.output_dir / "source_meta.parquet", index=False
    )

    manifest = {
        "format": "xudongran.pe2_hela_localshot_assets.v1",
        "policy_signature": policy_signature(config),
        "policy": config.__dict__,
        "hela_rows": len(hela),
        "hela_loci": int(hela["target_locus_id"].nunique()),
        "source_rows": len(source_meta),
        "source_loci": int(source_meta["target_locus_id"].nunique()),
        "feature_width": int(hela_x.shape[1]),
        "label_mean": label_mean,
        "label_scale": label_scale,
        "hela_loci_present_in_source": len(overlap_loci),
        "source_rows_on_hela_loci": overlap_source_rows,
        "source_files": {
            "wide_table": str(args.wide_table),
            "source_manifest": str(args.source_manifest),
            "source_scaled": str(args.source_scaled),
            "transformer": str(args.transformer),
        },
        "checksums": {
            "wide_table": sha256(args.wide_table),
            "source_manifest": sha256(args.source_manifest),
            "source_scaled": sha256(args.source_scaled),
            "transformer": sha256(args.transformer),
        },
    }
    atomic_json(args.output_dir / "manifest.json", manifest)
    print(json.dumps(manifest, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
