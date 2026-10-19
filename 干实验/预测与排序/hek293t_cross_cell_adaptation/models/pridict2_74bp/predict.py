"""PRIDICT2-74bp-F1 prediction subprocess."""

from models.neural_workflow import target_predict

from .model import ADAPTER


def predict(config, data, *, cell, seed, force=False):
    return target_predict(ADAPTER, config, data, cell=cell, seed=seed, force=force)
