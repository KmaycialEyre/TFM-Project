"""Dispatch all target adaptations/predictions."""

from __future__ import annotations

from models.data import ExperimentData
from models.deepprime.model import ADAPTER as DEEPPRIME
from models.mlp.run import run_targets as run_mlp
from models.neural_workflow import run_all_targets
from models.oped.model import ADAPTER as OPED
from models.pridict2_74bp.model import ADAPTER as PRIDICT
from models.xgboost.run import run_targets as run_xgboost
from pipeline.config import ExperimentConfig


def run(config: ExperimentConfig, *, force: bool = False) -> None:
    data = ExperimentData.load(config)
    if config.model("xgboost")["enabled"]:
        run_xgboost(config, data, force=force)
    if config.model("mlp")["enabled"]:
        run_mlp(config, data, force=force)
    for adapter in (OPED, DEEPPRIME, PRIDICT):
        if config.model(adapter.name)["enabled"]:
            run_all_targets(adapter, config, data, force=force)
