"""Dispatch source searches through model-local subprocesses."""

from __future__ import annotations

from models.data import ExperimentData
from models.deepprime.model import ADAPTER as DEEPPRIME
from models.mlp.search import search_source as search_mlp
from models.neural_workflow import source_search
from models.oped.model import ADAPTER as OPED
from models.pridict2_74bp.model import ADAPTER as PRIDICT
from models.xgboost.search import search_source as search_xgboost
from pipeline.config import ExperimentConfig


def run(config: ExperimentConfig, *, force: bool = False) -> None:
    data = ExperimentData.load(config)
    if config.model("xgboost")["enabled"]:
        search_xgboost(config, data, force=force)
    if config.model("mlp")["enabled"]:
        search_mlp(config, data, force=force)
    for adapter in (OPED, DEEPPRIME, PRIDICT):
        if config.model(adapter.name)["enabled"]:
            source_search(adapter, config, data, force=force)
