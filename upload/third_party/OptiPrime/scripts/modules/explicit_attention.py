import jax.numpy as jnp
import flax.linen as nn


class ExplicitAttention(nn.Module):
    num_heads: int  # One "bias" per head
    head_dim: int  # NOT qkv_features; # of features / head

    @nn.compact
    def __call__(self, q_in: jnp.ndarray, kv_in: jnp.ndarray, attn_weights: jnp.ndarray):
        x = nn.DenseGeneral(name='value', axis=-1, features=(self.num_heads, self.head_dim))(kv_in)
        x = jnp.einsum('...hqk,...khd->...qhd', attn_weights, x)
        x = nn.DenseGeneral(name='out', axis=(-2, -1), features=q_in.shape[-1])(x)
        return x
