"""Model-level PRIDICT2-74bp-F1 entry point."""

from __future__ import annotations

import argparse

from models.data import ExperimentData
from models.neural_workflow import run_all_targets, source_search
from pipeline.config import ExperimentConfig

from .model import ADAPTER
from .pretrain import pretrain
from .profile import profile


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("stage", choices=["profile", "search", "pretrain", "targets", "full"])
    parser.add_argument("--config-dir")
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()
    config = ExperimentConfig.load(args.config_dir)
    data = ExperimentData.load(config)
    if args.stage in {"profile", "full"}:
        profile(config, data, force=args.force)
    if args.stage in {"search", "full"}:
        source_search(ADAPTER, config, data, force=args.force)
    if args.stage in {"pretrain", "full"}:
        pretrain(config, data, force=args.force)
    if args.stage in {"targets", "full"}:
        run_all_targets(ADAPTER, config, data, force=args.force)


if __name__ == "__main__":
    main()
