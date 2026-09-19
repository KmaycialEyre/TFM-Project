from typing import Any, Callable, Dict

import jax.numpy as jnp
import flax.linen as nn


class TransformerMLP(nn.Module):
    features: int

    @nn.compact
    def __call__(self, x: jnp.ndarray):
        x_features = x.shape[-1]
        x = nn.Dense(features=self.features, name='in')(x)
        x = nn.relu(x)
        x = nn.Dense(features=x_features, name='out')(x)
        return x


class TransformerBlock(nn.Module):
    attn_module: Callable[[Any], nn.Module]
    module_kwargs: Dict[str, Any]
    mlp_dim: int

    @nn.compact
    def __call__(self, x: jnp.ndarray, seq_mask: jnp.ndarray, kwargs=None) -> jnp.ndarray:
        kwargs = kwargs if kwargs is not None else {}
        x = x + self.attn_module(name='attn', **self.module_kwargs)(x, x, **kwargs)
        x = nn.LayerNorm(name='attn_layernorm')(seq_mask * x)
        x = x + TransformerMLP(name='mlp_block', features=self.mlp_dim)(x)
        x = nn.LayerNorm(name='mlp_layernorm')(seq_mask * x)
        return x
