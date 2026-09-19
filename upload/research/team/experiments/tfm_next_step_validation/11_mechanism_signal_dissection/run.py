from __future__ import annotations

import argparse
import json
from pathlib import Path

from analysis import run_analysis
from utils import DEFAULT_CONFIG, load_config


def main() -> None:
    parser = argparse.ArgumentParser(description="Dissect stage-specific mechanism signals")
    parser.add_argument("--config", type=Path, default=DEFAULT_CONFIG)
    args = parser.parse_args()
    summary = run_analysis(load_config(args.config.resolve()))
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

