#!/usr/bin/env python3
"""Download manifest assets with resume, checksum logging, and safe ZIP extraction."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import sys
from pathlib import Path

from tfm_pe.assets import download, iter_assets, load_manifest, safe_extract_zip, sha256
from tfm_pe.paths import REPOSITORY_ROOT, CONFIG_ROOT

ROOT = REPOSITORY_ROOT
DEFAULT_MANIFEST = CONFIG_ROOT / "assets.yaml"


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("asset_ids", nargs="*", help="IDs to fetch; default: all URL assets")
    parser.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    parser.add_argument("--no-extract", action="store_true")
    args = parser.parse_args()

    manifest = load_manifest(args.manifest)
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
