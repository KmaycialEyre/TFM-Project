"""PRIDICT2-74bp-F1 target fine-tuning subprocess."""

from models.neural_workflow import target_fine_tune

from .model import ADAPTER


def fine_tune(config, data, *, cell, seed, force=False):
    return target_fine_tune(ADAPTER, config, data, cell=cell, seed=seed, force=force)
