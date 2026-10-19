"""Record training and inference events locally."""
from pathlib import Path
import time
from .io import append_jsonl

def notify(run_root, event, title, body, *, metadata=None, required=False, retries=3):
    append_jsonl(Path(run_root) / "logs" / "events.jsonl", {
        "time_unix": time.time(), "event": event, "title": title,
        "body": body, "metadata": metadata or {},
    })
    return True
