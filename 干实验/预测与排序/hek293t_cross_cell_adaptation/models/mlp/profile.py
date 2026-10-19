"""Empirical V100 batch-size profiling for the MLP."""

from models.neural_workflow import NeuralAdapter, batch_profile

from .model import tensors
from .search import build_model

ADAPTER = NeuralAdapter(name="mlp", build_model=build_model, tensors=tensors)


def profile(config, data, *, force=False):
    return batch_profile(ADAPTER, config, data, force=force)
