from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.paths import experiment_path
from unipe.round2 import run_round2_mechanisms


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / 'configs/runner_round2.yaml'))
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "round2_mechanisms")))
    parser.add_argument("--skip-strength-sweep", action="store_true")
    args = parser.parse_args()
    result = run_round2_mechanisms(
        args.config,
        args.output_dir,
        include_strength_sweep=not args.skip_strength_sweep,
    )
    print(json.dumps({
        "output_dir": result["output_dir"],
        "feasibility": result["feasibility"],
        "n_dev_jobs": result["n_dev_jobs"],
        "n_eval_jobs": result["n_eval_jobs"],
        "n_sweep_jobs": result["n_sweep_jobs"],
        "min_gap_selection": result["min_gap_selection"],
        "eval_two_d": result["eval_two_d"],
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
