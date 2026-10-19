from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .data import CandidatePool
from .protocol import Protocol
from .replay import ReplayResult


def write_outputs(
    output_dir: Path,
    pool: CandidatePool,
    protocol: Protocol,
    result: ReplayResult,
    *,
    source: str,
) -> None:
    output_dir.mkdir(parents=True, exist_ok=True)
    result.selections.to_csv(output_dir / "selections.csv", index=False)
    result.curves.to_csv(output_dir / "curves.csv", index=False)
    result.context_log.to_csv(output_dir / "context_log.csv", index=False)
    final = result.curves.sort_values(["strategy", "round"]).groupby("strategy", as_index=False).tail(1)
    final.to_csv(output_dir / "summary.csv", index=False)
    manifest = {
        "protocol": protocol.name,
        "version": protocol.version,
        "source": source,
        "n_candidates": len(pool),
        "total_budget": protocol.total_budget,
        "strategies": list(protocol.strategies),
        "not_a_wet_experiment": True,
        "cells": sorted(set(pool.cell.tolist())),
        "note": "In-silico replay only. Do not describe these curves as wet-lab BO.",
    }
    (output_dir / "manifest.json").write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n")
    (output_dir / "REPORT.md").write_text(_markdown(protocol, final, source), encoding="utf-8")


def _markdown(protocol: Protocol, final: pd.DataFrame, source: str) -> str:
    lines = [
        "# In-silico BO replay",
        "",
        f"- Protocol: `{protocol.name}` v{protocol.version}",
        f"- Source: `{source}`",
        f"- Budget: {protocol.rounds} rounds × {protocol.batch_size} = {protocol.total_budget}",
        "- This is **not** a wet-lab experiment.",
        "",
        "| strategy | n_measured | best_y | n_hits | hit_rate |",
        "|---|---:|---:|---:|---:|",
    ]
    for row in final.itertuples(index=False):
        lines.append(
            f"| {row.strategy} | {int(row.n_measured)} | {row.best_y:.4f} | {int(row.n_hits)} | {row.hit_rate:.3f} |"
        )
    lines.extend(
        [
            "",
            "Read `curves.csv` for the budget–hit curve. Read `selections.csv` for every revealed label.",
            "Do not retune `protocol.yaml` after looking at these numbers.",
            "",
        ]
    )
    return "\n".join(lines)
