from argparse import ArgumentParser
import json
from pathlib import Path

from jax.lax import dynamic_update_slice
import jax.numpy as jnp
import flax.linen as nn

from scripts.modules.explicit_attention import ExplicitAttention
from scripts.modules.positional_encodings import PositionalEncodings
from scripts.modules.transformer_block import TransformerBlock
from scripts.utils import make_attention_mask, make_sequence_mask


class FoldAttnMaps(nn.Module):
    max_total: int

    def __call__(self, full: jnp.ndarray, cons: jnp.ndarray):
        x = jnp.zeros((4, self.max_total, self.max_total), dtype=jnp.float32)
        x = dynamic_update_slice(x, jnp.expand_dims(full, -3),             (0, 0, 0))
        x = dynamic_update_slice(x, jnp.expand_dims(full.transpose(), -3), (1, 0, 0))
        x = dynamic_update_slice(x, jnp.expand_dims(cons, -3),             (2, 0, 0))
        x = dynamic_update_slice(x, jnp.expand_dims(cons.transpose(), -3), (3, 0, 0))
        return x


# noinspection PyAttributeOutsideInit
class PegRNAModel(nn.Module):
    # Sequence lengths
    max_total: int
    # Actual parameters
    embed_dim: int
    fold_attn_dim: int
    fold_mlp_dim: int
    self_attn_depth: int
    self_attn_heads: int
    self_attn_dim: int
    self_mlp_dim: int
    dropout: float
    # Whether to output sequence-vectors or not
    pretraining: bool = False

    def setup(self):
        max_total = self.max_total + 2
        self.embedding = nn.Dense(self.embed_dim)
        self.pos_encodings = PositionalEncodings(self.embed_dim, max_total)
        self.fold_attn = FoldAttnMaps(max_total=max_total)
        self.fold_block = TransformerBlock(attn_module=ExplicitAttention,
                                           module_kwargs={'num_heads': 4,
                                                          'head_dim': self.fold_attn_dim},
                                           mlp_dim=self.fold_mlp_dim)
        sa_qkv_features = self.self_attn_heads * self.self_attn_dim
        self.attn_blocks = [TransformerBlock(attn_module=nn.MultiHeadDotProductAttention,
                                             module_kwargs={'num_heads': self.self_attn_heads,
                                                            'qkv_features': sa_qkv_features,
                                                            'dropout_rate': self.dropout},
                                             mlp_dim=self.self_mlp_dim)
                            for _ in range(self.self_attn_depth)]
        self.out_dense = nn.Dense(features=self.self_mlp_dim)
        self.out = nn.Dense(features=1)

    def __call__(self, pegrna_enc: jnp.ndarray, pegrna_len: int,
                 full_fold: jnp.ndarray, cons_fold: jnp.ndarray,
                 pegrna_conc: float, deterministic: bool):
        # Bookkeeping and masks
        pegrna_len = pegrna_len + 2
        attn_mask = make_attention_mask(pegrna_enc, pegrna_enc, pegrna_len, pegrna_len)
        seq_mask = make_sequence_mask(pegrna_enc, pegrna_len)
        # Actual computation
        pegrna_fold = self.fold_attn(full=full_fold, cons=cons_fold)
        x = self.embedding(pegrna_enc)
        x = self.pos_encodings(x, 0, seq_mask)
        x = self.fold_block(x, seq_mask, {'attn_weights': pegrna_fold})
        for attn_block in self.attn_blocks:
            x = attn_block(x, seq_mask, {'mask': attn_mask, 'deterministic': deterministic})
        out = x[..., 0, :]
        out = self.out_dense(out)
        out = nn.relu(out)
        if self.pretraining:
            _ = self.out(out)
            return x, out
        else:
            out = jnp.squeeze(self.out(out))
            out = jnp.log(pegrna_conc) + out
            out = jnp.nan_to_num(out, nan=-100)
            return out

    @staticmethod
    def add_model_parser_args(parser: ArgumentParser):
        group = parser.add_argument_group('pegrna_model', 'PegRNA model parameters')
        group.add_argument('--pegrna_embed_dim', '-ped', type=int, default=16,
                           help='Embedding dimension for pegrna model')
        group.add_argument('--pegrna_fold_attn_dim', '-pfad', type=int, default=8,
                           help='Number of dimensions PER FOLD for the pegRNA fold attn layer')
        group.add_argument('--pegrna_fold_mlp_dim', '-pfmd', type=int, default=16,
                           help='Number of hidden dimensions for the pegRNA fold MLP layer')
        group.add_argument('--pegrna_depth', '-pn', type=int, default=1,
                           help='Number of self-attention blocks for the pegRNA model')
        group.add_argument('--pegrna_self_attn_heads', '-psah', type=int, default=4,
                           help='Number of self-attention heads for the pegRNA model')
        group.add_argument('--pegrna_self_attn_dim', '-psad', type=int, default=4,
                           help='Number of self-attention dimensions PER HEAD for the pegRNA '
                                 'model')
        group.add_argument('--pegrna_self_mlp_dim', '-psmd', type=int, default=16,
                           help='Number of hidden dimensions for MLPs in self-attention blocks '
                                 'for the pegRNA model')
        group.add_argument('--pegrna_dropout', '-pd', type=float, default=0.0,
                           help='Dropout probability for the pegRNA model')

    @staticmethod
    def process_model_args(args):
        return dict(embed_dim=args.pegrna_embed_dim,
                    fold_attn_dim=args.pegrna_fold_attn_dim,
                    fold_mlp_dim=args.pegrna_fold_mlp_dim,
                    self_attn_depth=args.pegrna_depth,
                    self_attn_heads=args.pegrna_self_attn_heads,
                    self_attn_dim=args.pegrna_self_attn_dim,
                    self_mlp_dim=args.pegrna_self_mlp_dim,
                    dropout=args.pegrna_dropout)

    def dump_model_hyperparams(self, out_path: Path):
        with (out_path / 'PegRNAModel_hparams.json').open('w') as f:
            json.dump({'embed_dim': self.embed_dim,
                       'fold_attn_dim': self.fold_attn_dim,
                       'fold_mlp_dim': self.fold_mlp_dim,
                       'self_attn_depth': self.self_attn_depth,
                       'self_attn_heads': self.self_attn_heads,
                       'self_attn_dim': self.self_attn_dim,
                       'self_mlp_dim': self.self_mlp_dim,
                       'dropout': self.dropout}, f)
