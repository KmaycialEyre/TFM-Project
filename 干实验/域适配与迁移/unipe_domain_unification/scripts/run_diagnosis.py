from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.diagnosis import run_conflict_diagnosis
from unipe.paths import experiment_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "conflict_diagnosis_64shot")))
    parser.add_argument("--n-boot", type=int, default=400)
    args = parser.parse_args()
    result = run_conflict_diagnosis(args.output_dir, n_boot=args.n_boot)
    keep = {k: result[k] for k in result if k not in {"locus_bootstrap_per_seed", "crossfit_affine"}}
    print(json.dumps({
        "output_dir": result["output_dir"],
        "inventory": result["inventory"],
        "pooled_seed_mean": result["pooled_seed_mean"],
        "within_locus": result["within_locus"],
        "concentration_per_seed": result["concentration_per_seed"],
        "n_keys_omitted_from_stdout": sorted(set(result) - set(keep)),
    }, indent=2, default=str))


if __name__ == "__main__":
    main()
