from argparse import ArgumentParser
from functools import partial
from pathlib import Path
import pickle as pkl
from typing import List, Optional, Sequence

from chex import assert_trees_all_equal_shapes
from flax.core.frozen_dict import freeze as fd_freeze
from flax.core.frozen_dict import unfreeze as fd_unfreeze
import flax.linen as nn
from jax import jit, vmap, device_get
import jax.numpy as jnp
from jax.random import PRNGKey
from jax.tree_util import tree_map

from .rate_model import RateModel


class FlaxRateModel(RateModel):
    jax_apply = True

    def __init__(self, model: nn.Module, rngs: Optional[List[str]] = None, name: str = 'FlaxModel'):
        super().__init__()
        self.model = model
        self.name = name
        self.rng_names = rngs if rngs is not None else []
        self.num_inputs = None
        self.in0_dim = None
        self.model_vars = None
        self.jit_single = None
        self.jit_vmap = None

    def init(self, inputs: Sequence[jnp.ndarray | float], key: PRNGKey):
        # Make apply functions
        self.num_inputs = len(inputs)
        self.in0_dim = inputs[0].ndim if isinstance(inputs[0], jnp.ndarray) else 0
        self.model_vars = self.model.init(key, *inputs, deterministic=True)
        self.jit_single = jit(partial(self.model.apply, self.model_vars, deterministic=True))
        self.jit_vmap = jit(vmap(partial(self.model.apply, self.model_vars, deterministic=True)))

    @property
    def apply(self):
        return self.model.apply

    def __call__(self, *inputs, **kwargs) -> jnp.ndarray:
        in0_dim = 0 if isinstance(inputs[0], float) else inputs[0].ndim
        if in0_dim == self.in0_dim:
            return self.jit_single(*inputs, **kwargs)
        else:
            return self.jit_vmap(*inputs, **kwargs)

    def dump(self, out_path: Path):
        params = fd_unfreeze(self.model_vars['params'])
        params = tree_map(lambda x: device_get(x), params)
        model_path = out_path / f'{self.name}_weights.bin'
        out_path.mkdir(parents=True, exist_ok=True)
        with model_path.open('wb+') as f:
            pkl.dump(params, f)

    def load(self, in_path: Path):
        assert self.model_vars is not None, 'Model must be initialized before loading weights'
        with (in_path / f'{self.name}_weights.bin').open('rb') as f:
            params = pkl.load(f)
        model_vars = fd_unfreeze(self.model_vars)
        assert_trees_all_equal_shapes(params, model_vars['params'])
        model_vars['params'] = params
        self.model_vars = fd_freeze(model_vars)

    @staticmethod
    def add_train_parser_args(parser: ArgumentParser):
        group = parser.add_argument_group('flax_train', 'Flax training arguments')
        group.add_argument('--flax_lr', '-flr', type=float, default=0.001,
                           help='Learning rate to use for pretraining flax model')
        group.add_argument('--flax_lr_decay', '-feta', type=float, default=1.0,
                           help='Factor to decay learning rate by each epoch')

    @staticmethod
    def process_train_args(args):
        return dict(flax_lr=args.flax_lr, flax_lr_decay=args.flax_lr_decay)
