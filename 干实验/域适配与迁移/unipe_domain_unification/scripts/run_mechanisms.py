from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import sys
from pathlib import Path

import yaml

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.paths import experiment_path
from unipe.runner import run_synthetic_pilot


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(ROOT / 'configs/runner_mechanisms.yaml'))
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "mechanism_stress")))
    args = parser.parse_args()
    config = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    output_root = Path(args.output_dir)
    output_root.mkdir(parents=True, exist_ok=True)
    summaries = []
    for mechanism in config.get("mechanisms", []):
        work = dict(config)
        work["mechanism"] = mechanism
        work["run_name"] = f"mechanism_{mechanism}"
        tmp = output_root / f"_{mechanism}.yaml"
        tmp.write_text(yaml.safe_dump(work, sort_keys=False), encoding="utf-8")
        result = run_synthetic_pilot(tmp, output_root / mechanism)
        summaries.append(result)
        print(mechanism, result["n_jobs"], result["results_csv"])
    (output_root / "index.json").write_text(json.dumps(summaries, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
