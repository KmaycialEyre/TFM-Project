"""Workspace-safe launcher for the pegRNA retraining framework."""

from __future__ import annotations

import sys
from pathlib import Path

WORKSPACE = Path(__file__).resolve().parents[1]
if str(WORKSPACE) not in sys.path:
    sys.path.insert(0, str(WORKSPACE))

from pegrna_baselines.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
