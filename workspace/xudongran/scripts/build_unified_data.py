"""Workspace launcher for the self-contained unified-data pipeline."""

from __future__ import annotations

import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

from pipelines.unified_data.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
