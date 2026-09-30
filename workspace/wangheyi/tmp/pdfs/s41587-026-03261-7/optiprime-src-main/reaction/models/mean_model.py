from pathlib import Path
from typing import Iterable, Optional

import flax.linen as nn
import flax.linen.initializers as init
import jax.numpy as jnp
from jax.random import PRNGKey

from .flax_model import FlaxRateModel


class _MeanModel(nn.Module):
    use_bias: bool = True

    @nn.compact
    def __call__(self, total: int, *inputs, deterministic: bool):
        x = jnp.hstack(inputs)
        x = nn.Dense(features=1, use_bias=self.use_bias,
                     kernel_init=init.normal())(x)
        return jnp.squeeze(x) / total


class MeanRateModel(FlaxRateModel):
    jax_apply = True

    def __init__(self, use_bias: bool = True, name: str = 'LinearModel'):
        super().__init__(model=_MeanModel(use_bias=use_bias), name=name)

    def pretrain_model(self, out_path: Path, key: PRNGKey, train_loader: Iterable, train_steps: int,
                       val_loader: Optional[Iterable] = None, val_steps: Optional[int] = None,
                       num_epochs: int = 1000, batch_size: int = 256, lr: float = 0.001,
                       lr_decay: float = 1.0, l2_decay: float = 0.0):
        pass  # FIXME
