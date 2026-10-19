"""Best-effort milestone notifications without persisting the Bark credential."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any
from urllib.parse import quote

import requests

from .io import append_jsonl


def notify(
    run_root: str | Path,
    event: str,
    title: str,
    body: str,
    *,
    metadata: dict[str, Any] | None = None,
    required: bool = False,
    retries: int = 3,
) -> bool:
    record: dict[str, Any] = {
        "time_unix": time.time(),
        "event": event,
        "title": title,
        "body": body,
        "metadata": metadata or {},
        "sent": False,
    }
    base = os.environ.get("BARK_URL", "").rstrip("/")
    error: str | None = None
    if base:
        url = f"{base}/{quote(title, safe='')}/{quote(body, safe='')}"
        for attempt in range(1, retries + 1):
            try:
                response = requests.get(url, timeout=15)
                response.raise_for_status()
                record.update(sent=True, attempt=attempt, status_code=response.status_code)
                break
            except requests.RequestException as exc:
                error = f"{type(exc).__name__}: {exc}"
                if attempt < retries:
                    time.sleep(min(2 ** attempt, 8))
    else:
        error = "BARK_URL is unset"
    if error is not None and not record["sent"]:
        record["error"] = error
    append_jsonl(Path(run_root) / "notifications" / "events.jsonl", record)
    if required and not record["sent"]:
        raise RuntimeError(f"required Bark notification failed: {error}")
    return bool(record["sent"])
