from typing import Any, Callable, Dict, Tuple

import jax.numpy as jnp
import flax.linen as nn

from .transformer_block import TransformerMLP


class CrossBlock(nn.Module):
    attn_module: Callable[[Any], nn.Module]
    module_kwargs: Dict[str, Any]
    mlp_dim: int

    @nn.compact
    def __call__(self, x1: jnp.ndarray, x2: jnp.ndarray, mask1: jnp.ndarray, mask2: jnp.ndarray,
                 kwargs1: Dict[str, Any] = None, kwargs2: Dict[str, Any] = None) \
            -> Tuple[jnp.ndarray, jnp.ndarray]:
        kwargs1 = kwargs1 if kwargs1 is not None else {}
        kwargs2 = kwargs2 if kwargs2 is not None else {}
        x1_init, x2_init = x1, x2
        x1 = self.attn_module(name='attn12', **self.module_kwargs)(x1_init, x2_init, **kwargs1)
        x1 = nn.LayerNorm(name='attn12_layernorm')(mask1 * x1)
        x1 = x1 + TransformerMLP(name='mlp1_block', features=self.mlp_dim)(x1)
        x1 = nn.LayerNorm(name='mlp1_layernorm')(mask1 * x1)
        x2 = self.attn_module(name='attn21', **self.module_kwargs)(x2_init, x1_init, **kwargs2)
        x2 = nn.LayerNorm(name='attn21_layernorm')(mask2 * x2)
        x2 = x2 + TransformerMLP(name='mlp2_block', features=self.mlp_dim)(x2)
        x2 = nn.LayerNorm(name='mlp2_layernorm')(mask2 * x2)
        return x1, x2
