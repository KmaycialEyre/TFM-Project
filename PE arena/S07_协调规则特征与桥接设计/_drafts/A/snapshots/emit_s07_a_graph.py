#!/usr/bin/env python3
"""S07-A: parse draft YAML, emit edge index and counts. No Feat8/FASTQ/weights."""
from __future__ import annotations

import csv
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SNAP = Path(__file__).resolve().parent
ALLOWED = {"可确定对应", "需要桥接", "分别评价"}


def load(name: str):
    with (ROOT / name).open(encoding="utf-8") as f:
        return yaml.safe_load(f)


def main() -> None:
    graph = load("compatibility_graph.yaml")
    policies = load("harmonization_policies.yaml")
    e2 = load("e2_conditions.yaml")
    feats = load("public_feature_contracts.yaml")

    nodes = graph["nodes"]
    edges = graph["edges"]
    rel_counts = {k: 0 for k in ("可确定对应", "需要桥接", "分别评价")}
    for e in edges:
        rt = e["relation_type"]
        if rt not in ALLOWED:
            raise SystemExit(f"illegal relation_type: {rt}")
        if e.get("fit_executed"):
            raise SystemExit(f"fit_executed true on {e['edge_id']}")
        rel_counts[rt] += 1

    node_ids = {n["node_id"] for n in nodes}
    for e in edges:
        for key in ("source_node", "target_node"):
            if e[key] not in node_ids:
                raise SystemExit(f"dangling {key} {e[key]} on {e['edge_id']}")

    tsv = SNAP / "s07_a_edge_index_2026-09-26.tsv"
    with tsv.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, delimiter="\t")
        w.writerow(
            [
                "edge_id",
                "source_node",
                "target_node",
                "relation_type",
                "edge_class",
                "fit_executed",
            ]
        )
        for e in edges:
            w.writerow(
                [
                    e["edge_id"],
                    e["source_node"],
                    e["target_node"],
                    e["relation_type"],
                    e.get("edge_class", ""),
                    str(e.get("fit_executed", False)).lower(),
                ]
            )

    policy_class_counts = {}
    for p in policies["policies"]:
        if p["relation_type"] not in ALLOWED:
            raise SystemExit(f"illegal policy relation: {p['policy_id']}")
        if p.get("fit_executed"):
            raise SystemExit(f"policy fit_executed {p['policy_id']}")
        policy_class_counts[p["policy_class"]] = (
            policy_class_counts.get(p["policy_class"], 0) + 1
        )

    counts = {
        "date": "2026-09-26",
        "decision": "提案",
        "verification_status": "未验证",
        "note": "本草稿图目录计数，不是已验收N，不是已认证配对数",
        "n_nodes": len(nodes),
        "n_edges": len(edges),
        "relation_type_counts": rel_counts,
        "n_harmonization_policies": len(policies["policies"]),
        "policy_class_counts": policy_class_counts,
        "n_e2_conditions": len(e2["conditions"]),
        "n_public_features": len(feats["features"]),
        "f3_open": feats["meta"]["f3_open"],
        "fit_executed_any": False,
        "combat_run": False,
        "global_zscore_used_as_scale_proof": False,
        "unfitted": graph["unfitted_this_step"],
        "separately_evaluated_edge_ids": [
            e["edge_id"] for e in edges if e["relation_type"] == "分别评价"
        ],
    }
    js = SNAP / "s07_a_counts_2026-09-26.json"
    js.write_text(json.dumps(counts, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: counts[k] for k in ("n_nodes", "n_edges", "relation_type_counts")}, ensure_ascii=False))


if __name__ == "__main__":
    main()
