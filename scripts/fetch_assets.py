#!/usr/bin/env python3
"""Download manifest assets with resume, checksum logging, and safe ZIP extraction."""

from __future__ import annotations

import argparse
import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

import requests
import yaml

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_MANIFEST = ROOT / "data" / "manifests" / "assets.yaml"
CHUNK_SIZE = 1024 * 1024


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(CHUNK_SIZE), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download(url: str, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    partial = destination.with_suffix(destination.suffix + ".part")
    existing = partial.stat().st_size if partial.exists() else 0
    headers = {"Range": f"bytes={existing}-"} if existing else {}
    with requests.get(url, headers=headers, stream=True, timeout=(30, 120)) as response:
        if existing and response.status_code == 200:
            existing = 0
        response.raise_for_status()
        mode = "ab" if existing and response.status_code == 206 else "wb"
        with partial.open(mode) as handle:
            for chunk in response.iter_content(chunk_size=CHUNK_SIZE):
                if chunk:
                    handle.write(chunk)
    partial.replace(destination)


def safe_extract_zip(archive: Path, destination: Path) -> None:
    destination.parent.mkdir(parents=True, exist_ok=True)
    staging = destination.with_name(destination.name + ".extracting")
    if staging.exists():
        shutil.rmtree(staging)
    staging.mkdir(parents=True)
    with zipfile.ZipFile(archive) as bundle:
        for member in bundle.infolist():
            resolved = (staging / member.filename).resolve()
            if staging.resolve() not in resolved.parents and resolved != staging.resolve():
                raise ValueError(f"Unsafe ZIP path: {member.filename}")
        bundle.extractall(staging)
    children = [child for child in staging.iterdir() if child.name != "__MACOSX"]
    source = children[0] if len(children) == 1 and children[0].is_dir() else staging
    if destination.exists():
        raise FileExistsError(f"Refusing to overwrite existing directory: {destination}")
    if source == staging:
        staging.replace(destination)
    else:
        source.replace(destination)
        shutil.rmtree(staging)


def iter_assets(manifest: dict) -> dict[str, dict]:
    combined = dict(manifest.get("assets", {}))
    combined.update(manifest.get("model_assets", {}))
    return combined


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("asset_ids", nargs="*", help="IDs to fetch; default: all URL assets")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--no-extract", action="store_true")
    args = parser.parse_args()

    with args.manifest.open("r", encoding="utf-8") as handle:
        manifest = yaml.safe_load(handle)
    assets = iter_assets(manifest)
    selected = args.asset_ids or [key for key, item in assets.items() if item.get("url")]
    unknown = sorted(set(selected) - set(assets))
    if unknown:
        raise KeyError(f"Unknown asset IDs: {unknown}")

    for asset_id in selected:
        item = assets[asset_id]
        url = item.get("url")
        if not url:
            print(f"SKIP {asset_id}: no direct URL", file=sys.stderr)
            continue
        destination = ROOT / item["local_path"]
        if destination.exists():
            print(f"FOUND {asset_id}: {destination}")
        else:
            print(f"FETCH {asset_id}: {url}")
            download(url, destination)
        print(
            f"OK {asset_id}\tbytes={destination.stat().st_size}\t"
            f"sha256={sha256(destination)}\tpath={destination.relative_to(ROOT)}"
        )
        if item.get("extract_to") and not args.no_extract:
            extract_to = ROOT / item["extract_to"]
            if extract_to.exists():
                print(f"FOUND extracted {asset_id}: {extract_to}")
            else:
                safe_extract_zip(destination, extract_to)
                print(f"EXTRACTED {asset_id}: {extract_to.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

