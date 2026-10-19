"""PRIDICT2-74bp-F1 V100 profiling subprocess."""

from models.neural_workflow import batch_profile

from .model import ADAPTER


def profile(config, data, *, force=False):
    return batch_profile(ADAPTER, config, data, force=force)
