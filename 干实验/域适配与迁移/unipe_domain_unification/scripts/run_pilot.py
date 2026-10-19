from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.paths import experiment_path
from unipe.runner import estimate_resources, run_synthetic_pilot


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--config",
        default=str(ROOT / 'configs/runner_pilot.yaml'),
    )
    parser.add_argument("--output-dir", default="")
    parser.add_argument("--estimate-only", action="store_true")
    args = parser.parse_args()
    estimate = estimate_resources(args.config)
    print(json.dumps(estimate, indent=2))
    if args.estimate_only:
        return
    output = args.output_dir or str(experiment_path("runs", "local_pilot_control"))
    result = run_synthetic_pilot(args.config, output)
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
