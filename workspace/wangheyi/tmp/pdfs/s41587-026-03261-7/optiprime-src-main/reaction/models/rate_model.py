from abc import ABC, abstractmethod
from pathlib import Path

import jax.numpy as jnp


class RateModel(ABC):
    @property
    @abstractmethod
    def jax_apply(self):
        raise NotImplementedError('RateModels must set jax_apply')

    @abstractmethod
    def init(self, *args, **kwargs):
        raise NotImplementedError('RateModels must implement .init_model()')

    @abstractmethod
    def __call__(self, *inputs, **kwargs) -> jnp.ndarray:
        raise NotImplementedError('RateModels must implement .__call__()')

    @abstractmethod
    def dump(self, out_path: Path):
        raise NotImplementedError('RxModels must implement .dump()')

    @abstractmethod
    def load(self, in_path: Path):
        raise NotImplementedError('RxModels must implement .load()')
