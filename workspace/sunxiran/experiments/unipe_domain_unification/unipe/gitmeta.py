from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .paths import REPO_ROOT


def _git(*args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=REPO_ROOT,
        check=False,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return ""
    return result.stdout.strip()


def snapshot(extra: dict[str, Any] | None = None) -> dict[str, Any]:
    status = _git("status", "--porcelain")
    record = {
        "repo_root": str(REPO_ROOT),
        "commit": _git("rev-parse", "HEAD"),
        "commit_short": _git("rev-parse", "--short", "HEAD"),
        "branch": _git("branch", "--show-current"),
        "dirty": bool(status),
        "dirty_entries": [line for line in status.splitlines() if line.strip()],
        "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
    }
    if extra:
        record.update(extra)
    return record


def write_run_record(path: str | Path, extra: dict[str, Any] | None = None) -> dict[str, Any]:
    record = snapshot(extra)
    destination = Path(path)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(_to_json(record), encoding="utf-8")
    return record


def _to_json(record: dict[str, Any]) -> str:
    import json

    return json.dumps(record, ensure_ascii=False, indent=2) + "\n"
