from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_OFFLINE", "1")
os.environ.setdefault("HF_HUB_DISABLE_XET", "1")

from unipe.nshot.runner import run_round3_nshot
from unipe.paths import experiment_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / "configs" / "round3_nshot.yaml"))
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "round3_nshot")))
    args = parser.parse_args()
    result = run_round3_nshot(args.config, args.output_dir)
    print(json.dumps({k: result[k] for k in result if k != "quotas"}, indent=2, default=str))


if __name__ == "__main__":
    main()
