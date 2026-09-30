from argparse import ArgumentParser
import json
from pathlib import Path
from typing import Tuple

import jax.numpy as jnp
import flax.linen as nn
import flax.linen.initializers as init

from scripts.modules.cross_block import CrossBlock
from scripts.modules.explicit_attention import ExplicitAttention
from scripts.modules.positional_encodings import PositionalEncodings
from scripts.modules.transformer_block import TransformerMLP, TransformerBlock
from scripts.utils import make_attention_mask, make_sequence_mask


class BPPBlock(nn.Module):
    max_u_len: int
    max_e_len: int
    attn_dim: int
    mlp_dim: int

    @nn.compact
    def __call__(self, u_emb: jnp.ndarray, e_emb: jnp.ndarray, bpp: jnp.ndarray,
                 u_len: int, e_len: int) -> Tuple[jnp.ndarray, jnp.ndarray]:
        bpp_t = bpp.transpose()
        bpp = jnp.expand_dims(bpp, -3)
        bpp_t = jnp.expand_dims(bpp_t, -3)
        # Make masks
        u_mask = make_sequence_mask(u_emb, u_len)
        e_mask = make_sequence_mask(e_emb, e_len)
        # Cross-attention for unedited
        u = u_emb + ExplicitAttention(name='u_by_e',
                                      num_heads=1,
                                      head_dim=self.attn_dim)(u_emb, e_emb, bpp)
        u = nn.LayerNorm(name='u_attn_layernorm')(u_mask * u)
        u = u + TransformerMLP(name='u_mlp', features=self.mlp_dim)(u)
        u = nn.LayerNorm(name='u_mlp_layernorm')(u_mask * u)
        # Cross-attention for edited
        e = e_emb + ExplicitAttention(name='e_by_u',
                                      num_heads=1,
                                      head_dim=self.attn_dim)(e_emb, u_emb, bpp_t)
        e = nn.LayerNorm(name='e_attn_layernorm')(e_mask * e)
        e = e + TransformerMLP(name='e_mlp', features=self.mlp_dim)(e)
        e = nn.LayerNorm(name='e_mlp_layernorm')(e_mask * e)
        return u, e


# noinspection PyAttributeOutsideInit
class EditModel(nn.Module):
    # Sequence lengths
    max_u_len: int
    max_e_len: int
    # Actual parameters
    embed_dim: int
    align_attn_dim: int
    align_mlp_dim: int
    self_attn_depth: int
    self_attn_heads: int
    self_attn_dim: int
    self_mlp_dim: int
    dropout: float
    # Whether to output sequence-vectors or not
    pretraining: bool = False

    def setup(self):
        max_u_len = self.max_u_len + 2
        max_e_len = self.max_e_len + 2
        self.embedding = nn.Dense(self.embed_dim)
        self.pos_encodings_u = PositionalEncodings(self.embed_dim, max_u_len)
        self.pos_encodings_e = PositionalEncodings(self.embed_dim, max_e_len)
        self.edit_attn = BPPBlock(max_u_len=max_u_len,
                                  max_e_len=max_e_len,
                                  attn_dim=self.align_attn_dim,
                                  mlp_dim=self.align_mlp_dim)
        sa_qkv_features = self.self_attn_heads * self.self_attn_dim
        self.x_stack = [CrossBlock(attn_module=nn.MultiHeadDotProductAttention,
                                   module_kwargs={'num_heads': self.self_attn_heads,
                                                  'qkv_features': sa_qkv_features,
                                                  'dropout_rate': self.dropout},
                                   mlp_dim=self.self_mlp_dim)
                        for _ in range(self.self_attn_depth)]
        self.s_stack = [TransformerBlock(attn_module=nn.MultiHeadDotProductAttention,
                                         module_kwargs={'num_heads': self.self_attn_heads,
                                                        'qkv_features': sa_qkv_features,
                                                        'dropout_rate': self.dropout},
                                         mlp_dim=self.self_mlp_dim)
                        for _ in range(self.self_attn_depth)]
        self.out_dense = nn.Dense(features=self.self_mlp_dim)
        self.out = nn.Dense(features=1, kernel_init=init.normal())

    def __call__(self, u_enc: jnp.ndarray, e_enc: jnp.ndarray, bpp: jnp.ndarray,
                 u_len: int, e_len: int, deterministic: bool):
        # Bookkeeping and masks
        u_len, e_len = u_len + 2, e_len + 2
        ue_attn_mask = make_attention_mask(u_enc, e_enc, u_len, e_len)
        eu_attn_mask = make_attention_mask(e_enc, u_enc, e_len, u_len)
        u_attn_mask = make_attention_mask(u_enc, u_enc, u_len, u_len)
        e_attn_mask = make_attention_mask(e_enc, e_enc, e_len, e_len)
        u_seq_mask = make_sequence_mask(u_enc, u_len)
        e_seq_mask = make_sequence_mask(e_enc, e_len)
        bpp = jnp.pad(bpp, 1)
        # Actual computation
        u, e = self.embedding(u_enc), self.embedding(e_enc)
        u, e = self.pos_encodings_u(u, 0, u_seq_mask), self.pos_encodings_e(e, 0, e_seq_mask)
        u, e = self.edit_attn(u, e, bpp, u_len, e_len)
        for x_block, s_block in zip(self.x_stack, self.s_stack):
            u, e = x_block(u, e, u_seq_mask, e_seq_mask,
                           kwargs1={'mask': ue_attn_mask, 'deterministic': deterministic},
                           kwargs2={'mask': eu_attn_mask, 'deterministic': deterministic})
            u = s_block(u, u_seq_mask, {'mask': u_attn_mask, 'deterministic': deterministic})
            e = s_block(e, e_seq_mask, {'mask': e_attn_mask, 'deterministic': deterministic})
        x_u = u[..., 0, :]
        x_e = e[..., 0, :]
        x = jnp.concatenate((x_u, x_e), axis=-1)
        x = self.out_dense(x)
        x = nn.relu(x)
        out = self.out(x)
        if self.pretraining:
            return x, u, e
        else:
            return jnp.squeeze(out)

    @staticmethod
    def add_model_parser_args(parser: ArgumentParser):
        group = parser.add_argument_group('edit_model', 'Edit model parameters')
        group.add_argument('--edit_embed_dim', '-eed', type=int, default=16,
                           help='Embedding dimension for edit model')
        group.add_argument('--edit_align_attn_dim', '-eaad', type=int, default=8,
                           help='Number of dimensions for the edit alignment attention layer')
        group.add_argument('--edit_align_mlp_dim', '-eamd', type=int, default=16,
                           help='Number of hidden dimensions for the edit alignment MLP layer')
        group.add_argument('--edit_depth', '-en', type=int, default=1,
                           help='Number of self-attention blocks for the edit model')
        group.add_argument('--edit_self_attn_heads', '-esah', type=int, default=4,
                           help='Number of self-attention heads for the edit model')
        group.add_argument('--edit_self_attn_dim', '-esad', type=int, default=4,
                           help='Number of self-attention dimensions PER HEAD for the edit model')
        group.add_argument('--edit_self_mlp_dim', '-esmd', type=int, default=16,
                           help='Number of hidden dimensions for MLPs in self-attention blocks '
                                'for the edit model')
        group.add_argument('--edit_dropout', '-ed', type=float, default=0.0,
                           help='Dropout probability for the edit model')

    @staticmethod
    def process_model_args(args):
        return dict(embed_dim=args.edit_embed_dim,
                    align_attn_dim=args.edit_align_attn_dim,
                    align_mlp_dim=args.edit_align_mlp_dim,
                    self_attn_depth=args.edit_depth,
                    self_attn_heads=args.edit_self_attn_heads,
                    self_attn_dim=args.edit_self_attn_dim,
                    self_mlp_dim=args.edit_self_mlp_dim,
                    dropout=args.edit_dropout)

    def dump_model_hyperparams(self, out_path: Path):
        with (out_path / 'EditModel_hparams.json').open('w+') as f:
            json.dump({'embed_dim': self.embed_dim,
                       'align_attn_dim': self.align_attn_dim,
                       'align_mlp_dim': self.align_mlp_dim,
                       'self_attn_depth': self.self_attn_depth,
                       'self_attn_heads': self.self_attn_heads,
                       'self_attn_dim': self.self_attn_dim,
                       'self_mlp_dim': self.self_mlp_dim,
                       'dropout': self.dropout}, f)
