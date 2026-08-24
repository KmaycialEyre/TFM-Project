#!/usr/bin/env python3
"""Run the frozen in-silico BO replay. See HANDOFF.md before changing anything."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from insilico_bo.data import demo_frame, load_pool, make_demo_pool
from insilico_bo.protocol import Protocol, default_protocol_path
from insilico_bo.replay import replay_all
from insilico_bo.report import write_outputs


def main() -> int:
    parser = argparse.ArgumentParser(description="In-silico pegRNA BO replay")
    parser.add_argument("--demo", action="store_true", help="Run the built-in synthetic pool")
    parser.add_argument("--input", type=Path, help="CSV or Parquet pool with candidate_id, y, numeric features")
    parser.add_argument("--output-dir", type=Path, help="Output directory")
    parser.add_argument("--protocol", type=Path, default=default_protocol_path())
    parser.add_argument("--seed", type=int, default=None)
    args = parser.parse_args()

    if args.demo == bool(args.input):
        parser.error("choose exactly one of --demo or --input")

    protocol = Protocol.load(args.protocol)
    if args.demo:
        pool = make_demo_pool(seed=protocol.random_state)
        source = "demo"
        default_out = ROOT / "output" / "demo"
    else:
        pool = load_pool(args.input, protocol)
        source = str(args.input)
        default_out = ROOT / "output" / args.input.stem

    result = replay_all(pool, protocol, seed=args.seed)
    output_dir = args.output_dir or default_out
    write_outputs(output_dir, pool, protocol, result, source=source)
    if args.demo:
        demo_path = output_dir / "demo_pool.csv"
        demo_frame(pool).to_csv(demo_path, index=False)
    print(f"wrote {output_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
