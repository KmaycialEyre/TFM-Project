"""Per-unit state, locking, heartbeats, retry accounting, and recovery."""

from __future__ import annotations

import fcntl
import os
import socket
import subprocess
import time
import traceback
from contextlib import AbstractContextManager
from functools import lru_cache
from pathlib import Path
from types import TracebackType
from typing import Any, Self

from .io import atomic_json, read_json, sha256_file

VALID_STATUSES = {"pending", "running", "completed", "failed"}


@lru_cache(maxsize=8)
def _code_revision(run_root: str) -> str:
    selected = Path(run_root)
    while not selected.exists() and selected != selected.parent:
        selected = selected.parent
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "HEAD"],
            cwd=selected,
            text=True,
            stderr=subprocess.DEVNULL,
        ).strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


class UnitLock(AbstractContextManager["UnitLock"]):
    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self.handle: Any | None = None

    def __enter__(self) -> Self:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.handle = self.path.open("a+")
        fcntl.flock(self.handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        assert self.handle is not None
        fcntl.flock(self.handle.fileno(), fcntl.LOCK_UN)
        self.handle.close()
        self.handle = None


class UnitState:
    def __init__(self, run_root: str | Path, unit_id: str) -> None:
        safe = unit_id.replace("/", "__")
        self.unit_id = unit_id
        self.root = Path(run_root)
        self.path = self.root / "states" / f"{safe}.json"
        self.lock_path = self.root / "locks" / f"{safe}.lock"

    def read(self) -> dict[str, Any]:
        if not self.path.exists():
            return {"unit_id": self.unit_id, "status": "pending", "attempt": 0}
        value = read_json(self.path)
        if value.get("status") not in VALID_STATUSES:
            raise ValueError(f"invalid state status in {self.path}: {value.get('status')}")
        return value

    def is_complete(self, signature: str, outputs: list[str | Path] = ()) -> bool:
        value = self.read()
        return (
            value.get("status") == "completed"
            and value.get("signature") == signature
            and value.get("code_revision") == _code_revision(str(self.root))
            and all(Path(path).exists() for path in outputs)
        )

    def start(self, signature: str, *, metadata: dict[str, Any] | None = None) -> dict[str, Any]:
        previous = self.read()
        now = time.time()
        recovery = None
        if previous.get("status") == "running":
            recovery = {
                "attempt": previous.get("attempt"),
                "host": previous.get("host"),
                "pid": previous.get("pid"),
                "heartbeat_at_unix": previous.get("heartbeat_at_unix"),
            }
        value = {
            "unit_id": self.unit_id,
            "status": "running",
            "signature": signature,
            "code_revision": _code_revision(str(self.root)),
            "attempt": int(previous.get("attempt", 0)) + 1,
            "started_at_unix": now,
            "heartbeat_at_unix": now,
            "pid": os.getpid(),
            "host": socket.gethostname(),
            "metadata": metadata or {},
        }
        if recovery is not None:
            value["recovered_from"] = recovery
        atomic_json(self.path, value)
        return value

    def heartbeat(self, **progress: Any) -> None:
        value = self.read()
        if value.get("status") != "running":
            raise RuntimeError(f"cannot heartbeat non-running unit {self.unit_id}")
        value["heartbeat_at_unix"] = time.time()
        value["progress"] = progress
        atomic_json(self.path, value)

    def complete(self, *, outputs: dict[str, Any], metrics: dict[str, Any] | None = None) -> None:
        value = self.read()
        checksums = {
            key: sha256_file(path)
            for key, path in outputs.items()
            if isinstance(path, str) and Path(path).is_file()
        }
        value.update(
            status="completed",
            completed_at_unix=time.time(),
            outputs=outputs,
            output_sha256=checksums,
            metrics=metrics or {},
        )
        atomic_json(self.path, value)

    def fail(self, error: BaseException) -> None:
        value = self.read()
        value.update(
            status="failed",
            failed_at_unix=time.time(),
            error_type=type(error).__name__,
            error=str(error),
            traceback="".join(traceback.format_exception(error)),
        )
        atomic_json(self.path, value)
