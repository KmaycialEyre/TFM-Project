#!/usr/bin/env python3
"""Print a machine-readable local asset inventory."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import json

from tfm_pe.assets import audit_manifest
from tfm_pe.paths import REPOSITORY_ROOT, CONFIG_ROOT

MANIFEST = CONFIG_ROOT / "assets.yaml"


def main() -> None:
    records = audit_manifest(MANIFEST, REPOSITORY_ROOT)
    print(json.dumps(records, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
