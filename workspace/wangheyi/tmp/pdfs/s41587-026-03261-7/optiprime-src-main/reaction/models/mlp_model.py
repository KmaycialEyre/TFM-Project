from pathlib import Path
from typing import Iterable, Optional

import flax.linen as nn
import jax.numpy as jnp
from jax.random import PRNGKey

from .flax_model import FlaxRateModel


class MLPModel(nn.Module):
    num_layers: int
    hidden_dim: int
    layernorm: bool = True

    @nn.compact
    def __call__(self, *inputs, deterministic: bool):
        x = jnp.hstack(inputs)
        if self.layernorm:
            x = nn.LayerNorm()(x)
        for i in range(self.num_layers):
            x = nn.Dense(features=self.hidden_dim)(x)
            x = nn.relu(x)
        x = nn.Dense(features=1)(x)
        return jnp.squeeze(x)


class MLPRateModel(FlaxRateModel):
    def __init__(self, num_layers: int, hidden_dim: int, name: str = 'MLPModel'):
        super().__init__(model=MLPModel(num_layers=num_layers, hidden_dim=hidden_dim), name=name)

    def pretrain_model(self, out_path: Path, key: PRNGKey, train_loader: Iterable, train_steps: int,
                       val_loader: Optional[Iterable] = None, val_steps: Optional[int] = None,
                       num_epochs: int = 1000, batch_size: int = 256, lr: float = 0.001,
                       lr_decay: float = 1.0, l2_decay: float = 0.0):
        pass  # FIXME
