from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from unipe.application import run_application_pilot_r2
from unipe.paths import experiment_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "application_pilot_r2")))
    args = parser.parse_args()
    result = run_application_pilot_r2(args.output_dir)
    print(json.dumps({
        "output_dir": result["output_dir"],
        "task": result["task"],
        "summary": result["summary"],
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
