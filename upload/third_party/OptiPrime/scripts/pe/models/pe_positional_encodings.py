from jax.lax import dynamic_update_slice
import jax.numpy as jnp
import flax.linen as nn


# noinspection PyAttributeOutsideInit
class PEPositionalEncodings(nn.Module):
    num_dim: int
    max_len: int

    def setup(self):
        pos_emb = jnp.zeros((self.max_len, self.num_dim), dtype=jnp.float32)
        pos = jnp.arange(0, self.max_len, dtype=jnp.float32).reshape(-1, 1)
        div = jnp.exp2(jnp.arange(0, self.num_dim, 2, dtype=jnp.float32) * (-16.0 / self.num_dim))
        pos_emb = pos_emb.at[:, 0::2].set(jnp.sin(pos * div))
        pos_emb = pos_emb.at[:, 1::2].set(jnp.cos(pos * div))
        self.pos_emb = pos_emb

    def __call__(self, x: jnp.ndarray, u_len: int, e_len: int):
        pe = jnp.zeros((2 * self.max_len, self.num_dim), dtype=jnp.float32)
        pe = dynamic_update_slice(pe, self.pos_emb, (1, 0))
        pe = dynamic_update_slice(pe, self.pos_emb, (u_len + 2, 0))
        pe = pe[0:self.max_len, :]
        mask = jnp.isclose(x[:, 4], 1.0) | jnp.isclose(x[:, 5], 1.0)
        mask = jnp.expand_dims(mask, -1)
        mask = jnp.tile(mask, (1, self.num_dim))
        pe = jnp.where(mask, pe, 0)
        return jnp.concatenate((x, pe), axis=-1)
