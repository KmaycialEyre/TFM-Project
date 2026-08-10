#!/usr/bin/env python3
"""Print a machine-readable local asset inventory."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFEST = ROOT / "data" / "manifests" / "assets.yaml"


def digest(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def main() -> None:
    manifest = yaml.safe_load(MANIFEST.read_text(encoding="utf-8"))
    records = []
    for section in ("assets", "model_assets"):
        for asset_id, item in manifest.get(section, {}).items():
            path_value = item.get("local_path")
            path = ROOT / path_value if path_value else None
            record = {
                "asset_id": asset_id,
                "declared_status": item.get("status"),
                "path": path_value,
                "present": bool(path and path.exists()),
            }
            if path and path.is_file():
                record.update({"bytes": path.stat().st_size, "sha256": digest(path)})
            extract_value = item.get("extract_to")
            if extract_value:
                record["extract_to"] = extract_value
                record["extracted"] = (ROOT / extract_value).is_dir()
            records.append(record)
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

