from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import argparse
import json
import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/域适配与迁移/unipe_domain_unification')
sys.path.insert(0, str(ROOT))

from unipe.audit import run_audit
from unipe.paths import experiment_path


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-dir", default=str(experiment_path("runs", "evidence_audit")))
    args = parser.parse_args()
    payload = run_audit(args.output_dir)
    claims = payload["claims"]
    print(f"wrote {args.output_dir}/audit.json")
    print(f"claims {len(claims)}")
    print(
        "cross-lit target-only spearman",
        payload["cross_literature_64"]["recomputed"]["target_only"]["spearman"]["mean"],
    )
    print(
        "cross-lit mixed spearman",
        payload["cross_literature_64"]["recomputed"]["in_context_policy"]["spearman"]["mean"],
    )
    print("formal_v1 max ranking drift", payload["formal_v1"]["max_abs_diff_vs_published_ranking"])
    print("optiprime cheap>BO", payload["optiprime"]["cheap_topk_stronger_than_bo"])
    print("cftr loader synthetic expensive", payload["synthetic_cftr"]["expensive_labels_are_formula"])


if __name__ == "__main__":
    main()
