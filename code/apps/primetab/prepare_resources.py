#!/usr/bin/env python3
"""Prepare the frozen feature, reference and weight resources used by WebUI."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
EXPERIMENT = ROOT / "research/team/experiments/pe2_hela_localshot_policy"
sys.path.insert(0, str(ROOT / "src"))
WEIGHT_NAME = "tabpfn-v3-regressor-v3_default.ckpt"
WEIGHT_SHA256 = "311ce18d97e9533d8585eaadafe040fbdd8070533209ed8696641dadc97a7301"
WEIGHT_REVISION = "e923ba9be85784206c9e2f43b0035c84d5fd5747"
WEIGHT_URL = f"https://huggingface.co/Prior-Labs/tabpfn_3/resolve/{WEIGHT_REVISION}/{WEIGHT_NAME}"


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as handle:
        for block in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare_features(wide_table, source_manifest, registry, resources):
    """Fit on frozen source IDs in manifest order, then use the original asset builder."""
    import numpy as np
    import pandas as pd
    from pipeline.features import SourceFeatureTransformer, select_by_ids
    from pipeline.schema import FeatureContract

    contract = FeatureContract.from_registry(registry, "F1_sequence_v1")
    columns = list(dict.fromkeys(["observation_id", "target_locus_id", "cell_line",
                                 "editing_efficiency_fraction", *contract.columns]))
    wide = pd.read_parquet(wide_table, columns=columns)
    if wide.observation_id.isna().any() or wide.observation_id.duplicated().any():
        raise ValueError("wide table IDs must be non-null and unique")
    manifest = pd.read_parquet(source_manifest)
    if manifest.observation_id.isna().any() or manifest.observation_id.duplicated().any():
        raise ValueError("source manifest IDs must be non-null and unique")
    source = select_by_ids(wide, manifest.observation_id)
    if not source.cell_line.eq("HEK293T").all():
        raise ValueError("frozen source IDs must refer to HEK293T observations")
    if not source.target_locus_id.astype(str).equals(manifest.target_locus_id.astype(str).reset_index(drop=True)):
        raise ValueError("frozen source locus identities differ from rebuilt data")
    source_y = source.editing_efficiency_fraction.to_numpy(dtype=np.float32)
    if not np.isfinite(source_y).all() or ((source_y < 0) | (source_y > 1)).any():
        raise ValueError("source labels must be finite fractions")
    features = resources / "data/tfm_features"
    features.mkdir(parents=True, exist_ok=True)
    transformer = SourceFeatureTransformer.fit(source, contract)
    transformer.save(features / "transformer.npz")
    np.save(features / "source_scaled.npy", transformer.transform(source))
    subprocess.run([sys.executable, str(EXPERIMENT / "prepare_assets.py"),
                    "--wide-table", str(wide_table), "--source-manifest", str(source_manifest),
                    "--source-scaled", str(features / "source_scaled.npy"),
                    "--transformer", str(features / "transformer.npz"),
                    "--output-dir", str(resources / "data/design_assets")],
                   cwd=ROOT, check=True)
    assets = resources / "data/design_assets"
    metadata = json.loads((assets / "manifest.json").read_text())
    metadata["resource_preparation_version"] = "primetab_resources_20261002"
    metadata["feature_registry_sha256"] = sha256(registry)
    metadata["source_id_order_sha256"] = hashlib.sha256(
        "\n".join(manifest.observation_id.astype(str)).encode()).hexdigest()
    return metadata


def prepare_weight(resources, *, weight_file=None, download=False):
    destination = resources / "models" / WEIGHT_NAME
    destination.parent.mkdir(parents=True, exist_ok=True)
    if weight_file:
        weight_file = Path(weight_file).expanduser().resolve()
        if sha256(weight_file) != WEIGHT_SHA256:
            raise ValueError("supplied model weight does not match the frozen SHA-256")
        if destination.resolve() != weight_file:
            shutil.copy2(weight_file, destination)
    elif not destination.is_file() and download:
        token = os.environ.get("HF_TOKEN")
        request = Request(WEIGHT_URL, headers={"Authorization": "Bearer " + token} if token else {})
        temporary = destination.with_suffix(".partial")
        try:
            with urlopen(request, timeout=120) as response, temporary.open("wb") as output:
                shutil.copyfileobj(response, output)
            if sha256(temporary) != WEIGHT_SHA256:
                raise ValueError("downloaded model weight does not match the frozen SHA-256")
            temporary.replace(destination)
        finally:
            temporary.unlink(missing_ok=True)
    if not destination.is_file():
        raise FileNotFoundError("provide --weight-file or --download-weight; see docs/EXTERNAL_RESOURCES.md")
    if sha256(destination) != WEIGHT_SHA256:
        raise ValueError("model weight does not match the frozen SHA-256")
    return destination


def build_neighbors(resources, device, query_batch_size):
    import numpy as np
    assets = resources / "data/design_assets"
    count = len(np.load(assets / "hela_scaled.npy", mmap_mode="r"))
    subprocess.run([sys.executable, str(EXPERIMENT / "build_neighbor_cache.py"),
                    "--assets-dir", str(assets), "--source-scaled",
                    str(resources / "data/tfm_features/source_scaled.npy"),
                    "--device", device, "--start", "0", "--stop", str(count),
                    "--query-batch-size", str(query_batch_size),
                    "--output", str(assets / "hela_source_neighbors.npz")], cwd=ROOT, check=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--wide-table", type=Path, default=ROOT / "data/training_wide.parquet")
    parser.add_argument("--source-manifest", type=Path, default=ROOT / "data/splits/source.parquet")
    parser.add_argument("--feature-registry", type=Path, default=ROOT / "data/feature_registry.yaml")
    parser.add_argument("--resources", type=Path, default=ROOT / "external_resources")
    parser.add_argument("--device", default="cuda:0", choices=[f"cuda:{i}" for i in range(4)])
    parser.add_argument("--query-batch-size", type=int, default=64)
    parser.add_argument("--weight-file", type=Path)
    parser.add_argument("--download-weight", action="store_true",
                        help="download the fixed revision; HF_TOKEN may be needed after obtaining access")
    parser.add_argument("--features-only", action="store_true", help="CPU preprocessing only; not ready for scoring")
    args = parser.parse_args()
    if args.query_batch_size < 1:
        parser.error("--query-batch-size must be positive")
    if args.weight_file and args.download_weight:
        parser.error("select either --weight-file or --download-weight")
    args.resources = args.resources.expanduser().resolve()
    if args.resources == ROOT or args.resources == ROOT / "results" or ROOT / "results" in args.resources.parents:
        parser.error("resources must be outside published results")
    for key in ("wide_table", "source_manifest", "feature_registry"):
        value = getattr(args, key).expanduser().resolve()
        if not value.is_file():
            parser.error(f"missing {key}: {value}; first run python main.py rebuild-data")
        setattr(args, key, value)
    if not args.features_only:
        prepare_weight(args.resources, weight_file=args.weight_file, download=args.download_weight)
    args.resources.mkdir(parents=True, exist_ok=True)
    # Disable scoring while reference arrays and their cache are being rebuilt.
    (args.resources / "resource_manifest.json").write_text(
        json.dumps({"ready_for_scoring": False, "status": "preparing"}) + "\n", encoding="utf-8")
    metadata = prepare_features(args.wide_table, args.source_manifest, args.feature_registry, args.resources)
    if not args.features_only:
        build_neighbors(args.resources, args.device, args.query_batch_size)
    metadata["ready_for_scoring"] = not args.features_only
    metadata["weight_revision"] = WEIGHT_REVISION
    metadata["weight_sha256"] = WEIGHT_SHA256
    metadata["resource_files_sha256"] = {
        str(p.relative_to(args.resources)): sha256(p)
        for p in sorted(args.resources.rglob("*")) if p.is_file() and p.name != "resource_manifest.json"
    }
    (args.resources / "resource_manifest.json").write_text(
        json.dumps(metadata, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"source_rows": metadata["source_rows"], "hela_rows": metadata["hela_rows"],
                      "ready_for_scoring": metadata["ready_for_scoring"]}))


if __name__ == "__main__":
    main()
