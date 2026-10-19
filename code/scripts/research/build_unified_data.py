"""Workspace launcher for the self-contained unified-data pipeline."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

WORKSPACE = (REPOSITORY_ROOT / "code")
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

from tfm_pe.pipelines.unified_data.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
