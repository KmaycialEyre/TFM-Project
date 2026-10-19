"""PRIDICT2-74bp-F1 pretraining subprocess."""

from models.neural_workflow import source_pretrain

from .model import ADAPTER


def pretrain(config, data, *, force=False):
    return source_pretrain(ADAPTER, config, data, force=force)
