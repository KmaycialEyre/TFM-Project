"""Dispatch final HEK293T pretraining through model-local files."""

from __future__ import annotations

from models.data import ExperimentData
from models.deepprime.model import ADAPTER as DEEPPRIME
from models.mlp.pretrain import pretrain as pretrain_mlp
from models.neural_workflow import source_pretrain
from models.oped.model import ADAPTER as OPED
from models.pridict2_74bp.model import ADAPTER as PRIDICT
from models.xgboost.pretrain import pretrain as pretrain_xgboost
from pipeline.config import ExperimentConfig


def run(config: ExperimentConfig, *, force: bool = False) -> None:
    data = ExperimentData.load(config)
    if config.model("xgboost")["enabled"]:
        pretrain_xgboost(config, data, force=force)
    if config.model("mlp")["enabled"]:
        pretrain_mlp(config, data, force=force)
    for adapter in (OPED, DEEPPRIME, PRIDICT):
        if config.model(adapter.name)["enabled"]:
            source_pretrain(adapter, config, data, force=force)
