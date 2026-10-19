"""Model-level entry point that composes the MLP subprocess files."""

from __future__ import annotations

import argparse

from models.data import ExperimentData
from pipeline.config import ExperimentConfig
from pipeline.notifications import notify

from .fine_tune import fine_tune
from .predict import predict
from .pretrain import pretrain
from .profile import profile
from .search import search_source


def run_targets(config: ExperimentConfig, data: ExperimentData, *, force: bool = False) -> None:
    cells = list(map(str, config.experiment["data"]["target_cells"]))
    cells = [cell for cell in cells if cell != "HepG2"] + ["HepG2"]
    seeds = list(map(int, config.experiment["data"]["split_seeds"]))
    completed = 0
    for cell in cells:
        for seed in seeds:
            try:
                fine_tune(config, data, cell=cell, seed=seed, force=force)
                predict(config, data, cell=cell, seed=seed, force=force)
                completed += 1
            except BaseException as error:
                notify(
                    config.run_root,
                    "task_failed",
                    "MLP目标测试失败",
                    f"cell={cell} seed={seed} {type(error).__name__}: {error}",
                )
                raise
    notify(
        config.run_root,
        "model_test_completed",
        "MLP全部目标预测完成",
        f"completed={completed}/{len(cells) * len(seeds)} predictions={config.run_root / 'predictions' / 'mlp'}",
    )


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
        search_source(config, data, force=args.force)
    if args.stage in {"pretrain", "full"}:
        pretrain(config, data, force=args.force)
    if args.stage in {"targets", "full"}:
        run_targets(config, data, force=args.force)


if __name__ == "__main__":
    main()
