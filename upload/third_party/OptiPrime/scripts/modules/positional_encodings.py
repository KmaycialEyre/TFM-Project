from jax.lax import dynamic_update_slice
import jax.numpy as jnp
import flax.linen as nn


# noinspection PyAttributeOutsideInit
class PositionalEncodings(nn.Module):
    num_dim: int
    max_len: int

    def setup(self):
        pos_emb = jnp.zeros((self.max_len, self.num_dim), dtype=jnp.float32)
        pos = jnp.arange(0, self.max_len, dtype=jnp.float32).reshape(-1, 1)
        div = jnp.exp2(jnp.arange(0, self.num_dim, 2) * (-256.0 / self.num_dim))
        pos_emb = pos_emb.at[:, 0::2].set(jnp.sin(pos * div))
        pos_emb = pos_emb.at[:, 1::2].set(jnp.cos(pos * div))
        self.pos_emb = pos_emb

    def __call__(self, x: jnp.ndarray, start: int, mask: jnp.ndarray):
        pe = jnp.zeros((2 * self.max_len, self.num_dim), dtype=jnp.float32)
        pe = dynamic_update_slice(pe, self.pos_emb, (start, 0))
        pe = pe[0:self.max_len, :]
        pe = jnp.where(mask, pe, 0)
        return x + pe
