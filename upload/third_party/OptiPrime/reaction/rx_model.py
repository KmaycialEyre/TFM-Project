from functools import partial
import logging
from pathlib import Path
import pickle as pkl
from random import getrandbits
from typing import Any, Dict, Iterable, Optional, Sequence, Tuple

import flax.linen as nn
import flax.linen.initializers as init
from flax.core.frozen_dict import FrozenDict, \
                                  freeze as fd_freeze, \
                                  unfreeze as fd_unfreeze
from flax.training.train_state import TrainState
from jax import device_get, device_put, jit, value_and_grad, vmap
from jax.nn import softmax
import jax.numpy as jnp
from jax.numpy.linalg import norm
from jax.random import PRNGKey, split
import numpy as np
import optax
from tqdm import tqdm

from .models import FlaxRateModel
from .rx_dataset import RxDataset
from .rx_graph import RxGraph
from .rx_module import RxModule
from .utils import get_plate_mapping, r_squared, stable_kl_div, add_decay_to_init


class RxModel(object):
    def __init__(self, rx_graph: RxGraph, rx_module: RxModule, models: Dict[str, FlaxRateModel]):
        self.rx_graph = rx_graph
        self.rx_module = rx_module
        self.models = models
        self._rate_vars = None
        self.cache = {}

    @property
    def rate_params(self):
        if self._rate_vars is not None:
            return self._rate_vars['params']
        else:
            raise ValueError('Model not initialized yet but tried to get rate_vars')

    @rate_params.setter
    def rate_params(self, value):
        if self._rate_vars is not None:
            rate_vars = fd_unfreeze(self._rate_vars)
            rate_vars['params'] = value
            self._rate_vars = fd_freeze(rate_vars)
        else:
            self._rate_vars = fd_freeze({'params': value})

    def init_rates(self):
        logging.info('Initializing rates for RxModule')
        dummy_idxs = {k: 0 for k in self.rx_module.param_sizes}
        dummy_frozen = {}
        dummy_repeat = {k: 1 for k, v in self.rx_module.rx_graph.rates.items() if v.repeats > 1}
        params = self.rx_module.init(PRNGKey(0), dummy_idxs, dummy_frozen, dummy_repeat)['params']
        self.rate_params = params

    def full_apply(self, rate_params, model_params, inputs: Dict[str, Sequence[jnp.ndarray]],
                   rate_idxs: Dict[str, jnp.ndarray], frozen_rates: Dict[str, jnp.ndarray],
                   repeat_lens: Dict[str, jnp.ndarray], group_idxs: jnp.ndarray,
                   times: jnp.ndarray, rngs, deterministic: bool):
        rngs = {k: None for k in self.models} if deterministic else rngs
        rate_preds = {k: model.apply(model_params[model.name],
                                     *inputs[k],
                                     rngs=rngs[k],
                                     deterministic=deterministic)
                      for k, model in self.models.items()}
        frozen_rates = fd_unfreeze(frozen_rates)
        frozen_rates.update(rate_preds)
        return self.rx_module.apply(rate_params, rate_idxs, frozen_rates, repeat_lens,
                                    group_idxs, times, mutable='intermediates')

    def pretrain_rates(self, train_loader: Iterable, train_steps: int,
                       num_epochs: int = 1000, batch_size: int = 256, lr: float = 0.001,
                       lr_decay: float = 1.0, l1_decay: float = 1e-10, l2_decay: float = 0.0):
        logging.info(f'Pretraining rates for {num_epochs} epochs with a batch size of {batch_size} '
                     f'using Adam with an initial learning rate of {lr} and decaying by a factor '
                     f'of {lr_decay} each epoch. Imposing a penalty of {l1_decay} on the L1 norm '
                     f'of the generator matrix and {l2_decay} on group factors.')
        assert self._rate_vars is not None, 'Must init_rates() before pretrain_rates() can be' \
                                            'called for an RxModel.'
        # vmap over rx_module.apply
        vmap_apply = vmap(partial(self.rx_module.apply, mutable='intermediates'),
                          in_axes=[None] + 5 * [0], out_axes=0)

        @jit
        def pretrain_step(ts: TrainState, weights: jnp.ndarray, targets: jnp.ndarray,
                          rate_idxs: Sequence[Any], frozen_rates: Dict[str, jnp.ndarray],
                          repeat_lens: Dict[str, jnp.ndarray], group_idxs: jnp.ndarray,
                          times: jnp.ndarray) \
                -> Tuple[TrainState, Tuple[float, jnp.ndarray]]:
            def loss_fn(params) -> Tuple[float, jnp.ndarray]:
                preds, module_vars = vmap_apply(params, rate_idxs, frozen_rates, repeat_lens,
                                                group_idxs, times)
                n_batch = jnp.count_nonzero(weights)
                kl_div = stable_kl_div(targets, preds)
                kl_div = (weights * kl_div).sum() / n_batch
                g_l1 = norm(module_vars['intermediates']['g'][0], ord=1, axis=(1, 2))
                g_l1 = (weights * g_l1).sum() / n_batch
                return kl_div + l1_decay * g_l1, preds

            grad_fn = value_and_grad(loss_fn, has_aux=True)
            (loss, pred_obs), grads = grad_fn(ts.params)
            return ts.apply_gradients(grads=grads), (loss, pred_obs)

        def pretrain_epoch(ts: TrainState) -> Tuple[TrainState, Tuple[float, jnp.ndarray]]:
            losses = jnp.zeros(train_steps)
            trues = jnp.full((train_steps, batch_size, len(self.rx_graph.obs_names)),
                             dtype=jnp.float32, fill_value=jnp.nan)
            preds = jnp.full_like(trues, fill_value=jnp.nan)
            for i in range(train_steps):
                batch = next(train_loader)
                _, true, weights, rate_idxs, frozen_rates, repeat_lens, group_idxs, times = batch
                ts, (loss, pred) = pretrain_step(ts=ts, weights=weights, targets=true,
                                                 rate_idxs=rate_idxs, frozen_rates=frozen_rates,
                                                 repeat_lens=repeat_lens, group_idxs=group_idxs,
                                                 times=times)
                losses = losses.at[i].set(loss)
                trues = trues.at[i, :, :].set(true)
                preds = preds.at[i, :, :].set(pred)
            trues = trues.reshape((train_steps * batch_size, -1))
            preds = preds.reshape((train_steps * batch_size, -1))
            pred_r2s = r_squared(preds, trues)
            return ts, (losses.mean(), pred_r2s)

        # Set up trainer/TrainState
        tx = optax.adamw(optax.exponential_decay(init_value=lr,
                                                 transition_steps=train_steps,
                                                 decay_rate=lr_decay,
                                                 staircase=True),
                         weight_decay=l2_decay)
        ts = TrainState.create(apply_fn=self.rx_module.apply,
                               params=fd_unfreeze(self._rate_vars),
                               tx=tx)
        for i in range(1, num_epochs + 1):
            ts, (loss, pred_r2) = pretrain_epoch(ts)
            logging.info('==========')
            logging.info(f'[Rate Pretraining] Epoch {i}')
            logging.info(f'  Avg. Loss = {loss}')
            logging.info(f'  Train R2s = {pred_r2}')
        logging.info('==========')
        logging.info('[Rate Pretraining] Finished!')
        self.rate_params = ts.params['params']

    def train(self, out_path: Path, input_idxs: Dict[str, Sequence[int]],
              train_loader: Iterable, train_steps: int,
              val_loader: Optional[Iterable] = None, val_steps: Optional[int] = None,
              num_epochs: int = 1000, num_warmup: int = 25, batch_size: int = 256,
              lr: float = 0.001, lr_decay: float = 1.0,
              l1_decay: float = 1e-10, l2_decay: float = 0.0, init_decay: float = 0.0,
              l2_mask: Dict[str, Any] = None, init_mask: Dict[str, Any] = None,
              optim_mask: Dict[str, Any] = None, key: PRNGKey = None):
        # Check if models are all jax-based
        all_jax = True
        for _, model in self.models.items():
            if not model.jax_apply:
                all_jax = False
                break
        if not all_jax:
            raise NotImplementedError('Non-jax models not implemented!')
        # Define grad/loss function
        logging.info(f'Training model end-to-end for {num_epochs} with a batch size of '
                     f'{batch_size} using Adam with an initial learning rate of {lr} and '
                     f'decaying by a factor of {lr_decay} each epoch. Warming up to initial '
                     f'learning rate linearly over {num_warmup} epochs. Regularization:')
        logging.info(f'  l1 norm of generator matrix: {l1_decay}')
        logging.info(f'  l2 norm of weights: {l2_decay} (Masked: {l2_mask is not None})')
        logging.info(f'  l2 norm of inits: {init_decay} (Masked: {init_mask is not None})')

        train_vmap = vmap(partial(self.full_apply, deterministic=False),
                          in_axes=[None, None, 0, 0, 0, 0, 0, 0, 0], out_axes=0)
        val_vmap = vmap(partial(self.full_apply, rngs=None, deterministic=True),
                        in_axes=[None, None,   0, 0, 0, 0, 0, 0],    out_axes=0)
        val_vmap = jit(val_vmap)

        num_targets = len(self.rx_graph.obs_names)

        @jit
        def train_step(ts: TrainState, weights: jnp.ndarray, targets: jnp.ndarray,
                       inputs: Dict[str, Sequence[jnp.ndarray]],
                       rate_idxs: Dict[str, jnp.ndarray], frozen_rates: Dict[str, jnp.ndarray],
                       repeat_lens: Dict[str, jnp.ndarray], group_idxs: jnp.ndarray,
                       times: jnp.ndarray, rngs: Dict[str, Dict[str, PRNGKey]]) \
                -> Tuple[TrainState, Tuple[float, jnp.ndarray]]:
            def loss_fn(params) -> Tuple[float, jnp.ndarray]:
                preds, module_vars = train_vmap(params['rates'], params['models'], inputs,
                                                rate_idxs, frozen_rates, repeat_lens,
                                                group_idxs, times, rngs)
                n_batch = jnp.count_nonzero(weights)
                l2_loss = optax.l2_loss(preds, targets).sum(axis=-1)
                l2_loss = (weights * l2_loss).sum() / n_batch
                g_l1 = norm(module_vars['intermediates']['g'][0], ord=1, axis=(1, 2))
                g_l1 = (weights * g_l1).sum() / n_batch
                return l2_loss + l1_decay * g_l1, preds

            grad_fn = value_and_grad(loss_fn, has_aux=True)
            (loss, pred_obs), grads = grad_fn(ts.params)
            return ts.apply_gradients(grads=grads), (loss, pred_obs)

        def train_epoch(ts: TrainState, key: PRNGKey) \
                -> Tuple[TrainState, Tuple[float, jnp.ndarray]]:
            model_keys = split(key, len(self.models))
            epoch_rngs = {}
            for model_key, (k, model) in zip(model_keys, self.models.items()):
                sub_rngs = split(model_key, len(model.rng_names))
                sub_rngs = {name: sub_rng for name, sub_rng in zip(model.rng_names, sub_rngs)}
                sub_rngs = {name: split(sub_rng, train_steps) for name, sub_rng in sub_rngs.items()}
                epoch_rngs[k] = sub_rngs
            losses = jnp.zeros(train_steps)
            trues = jnp.zeros((train_steps, batch_size, num_targets), dtype=jnp.float32)
            preds = jnp.zeros_like(trues)
            for i in tqdm(range(train_steps)):
                batch = next(train_loader)
                _, true, weights, rate_idxs, frozen_rates, repeat_lens, group_idxs, times, *inputs = batch
                model_inputs = {}
                for rate_name, idxs in input_idxs.items():
                    model_inputs[rate_name] = [inputs[i] for i in idxs]
                batch_rngs = {k: {name: split(sub_rng[i], batch_size)
                                  for name, sub_rng in sub_rngs.items()}
                              for k, sub_rngs in epoch_rngs.items()}
                ts, (loss, pred) = train_step(ts=ts, weights=weights, targets=true,
                                              inputs=model_inputs,
                                              rate_idxs=rate_idxs, frozen_rates=frozen_rates,
                                              repeat_lens=repeat_lens, group_idxs=group_idxs,
                                              times=times, rngs=batch_rngs)
                losses = losses.at[i].set(loss)
                trues = trues.at[i, :, :].set(true)
                preds = preds.at[i, :, :].set(pred)
            trues = trues.reshape((train_steps * batch_size, -1))
            preds = preds.reshape((train_steps * batch_size, -1))
            pred_r2s = r_squared(preds, trues)
            return ts, (losses.mean(), pred_r2s)

        # Validation setup
        if val_loader is not None:
            assert val_steps is not None, 'val_steps must be specified if using val_loader'
            (out_path / 'val_preds').mkdir(parents=True, exist_ok=True)
            val_targets = jnp.zeros((val_steps, batch_size, num_targets), dtype=jnp.float32)
            val_weights = jnp.zeros((val_steps, batch_size), dtype=jnp.float32)
            for i in range(val_steps):
                val_batch = next(val_loader)
                _, true, weights, *_ = val_batch
                val_targets = val_targets.at[i, :, :].set(true)
                val_weights = val_weights.at[i, :].set(weights)
            val_targets = val_targets.reshape((val_steps * batch_size, num_targets))
            val_weights = val_weights.reshape((val_steps * batch_size))
            val_len = jnp.count_nonzero(val_weights)
            val_targets = val_targets[:val_len, :]
            jnp.save(out_path / 'val_preds' / 'val_targets.npy', val_targets)
            val_loader.df.to_csv(out_path / 'val_preds' / 'val_df.csv')  # noqa
        else:
            val_targets = None

        def validate(ts: TrainState):
            rate_params, model_params = ts.params['rates'], ts.params['models']
            val_preds = jnp.zeros((val_steps, batch_size, num_targets), dtype=jnp.float32)
            for i in range(val_steps):
                batch = next(val_loader)
                _, _, _, rate_idxs, frozen_rates, repeat_lens, group_idxs, times, *inputs = batch
                model_inputs = {}
                for rate_name, idxs in input_idxs.items():
                    model_inputs[rate_name] = [inputs[i] for i in idxs]
                preds, _ = val_vmap(rate_params, model_params, model_inputs,
                                    rate_idxs, frozen_rates, repeat_lens, group_idxs, times)
                val_preds = val_preds.at[i, :, :].set(preds)
            val_preds = val_preds.reshape((val_steps * batch_size, num_targets))
            val_preds = val_preds[:val_len, :]
            return r_squared(val_preds, val_targets), val_preds

        # Set up trainer/TrainState
        scheduler = optax.warmup_exponential_decay_schedule(init_value=0.0,
                                                            peak_value=lr,
                                                            warmup_steps=num_warmup,
                                                            transition_steps=train_steps,
                                                            transition_begin=0,
                                                            decay_rate=lr_decay,
                                                            staircase=True)
        params = {'rates': self._rate_vars,
                  'models': {model.name: model.model_vars for model in self.models.values()}}

        tx = optax.adamw(learning_rate=scheduler, weight_decay=l2_decay, mask=l2_mask)
        if optim_mask is not None:
            tx = optax.masked(tx, mask=optim_mask)
        if init_mask is not None:
            tx = optax.chain(tx, add_decay_to_init(weight_decay=init_decay, mask=init_mask))
        ts = TrainState.create(apply_fn=self.full_apply,
                               params=fd_freeze(params),
                               tx=tx)

        key = key if key is not None else PRNGKey(getrandbits(31))
        keys = split(key, num_epochs)
        for i in range(1, num_epochs + 1):
            logging.info('==========')
            logging.info(f'[Model Training] Epoch {i}')
            ts, (loss, pred_r2) = train_epoch(ts, keys[i - 1])
            logging.info(f'  Avg. Train Loss = {loss}')
            logging.info(f'  Train R2s = {pred_r2}')
            if val_loader is not None:
                r2, val_preds = validate(ts)
                jnp.save(out_path / 'val_preds' / f'{i}.npy', val_preds)
                logging.info(f'  Val R2 = {r2}')
        self.rate_params = ts.params['rates']['params']
        for model in self.models.values():
            model.model_vars = ts.params['models'][model.name]

    def dump_rates(self, out_path: Path, rx_ds: RxDataset):
        out_path = out_path / 'log_rates'
        out_path.mkdir(parents=True, exist_ok=True)
        current_rates = self.rate_params
        plate_mapping = get_plate_mapping(self.rx_graph, rx_ds)
        group_mapping = rx_ds.groups
        for rate_name in self.rx_graph.rate_names:
            # Load/prep dictionary
            fpath = out_path / f'{rate_name}.pkl'
            if fpath.is_file():
                with fpath.open('rb') as f:
                    rate_data = pkl.load(f)
            else:
                rate_data = {'log_rates': {},
                             'group_factors': {}}
            # Update dictionary
            if (len(plate_mapping[rate_name]) == 1) and (plate_mapping[rate_name] is None):
                rate_data['log_rates'] = current_rates[rate_name].item()
            else:
                rates = device_get(current_rates[rate_name])
                for i, entry in enumerate(plate_mapping[rate_name]):
                    rate_data['log_rates'][entry] = rates[i].item()
            for i, group in enumerate(group_mapping):
                rate_data['group_factors'][group] = current_rates[f'{rate_name}_factor'][i].item()
            # Dump dictionary
            with fpath.open('wb+') as f:
                pkl.dump(rate_data, f)

    def dump_full(self, out_path: Path, rx_ds: RxDataset):
        self.dump_rates(out_path=out_path, rx_ds=rx_ds)
        for model in self.models.values():
            model.dump(out_path=out_path)

    def load_rates(self, in_path: Path, rx_ds: RxDataset):
        in_path = in_path / 'log_rates'
        rate_params = fd_unfreeze(self.rate_params)
        plate_mapping = get_plate_mapping(self.rx_graph, rx_ds)
        group_mapping = rx_ds.groups
        for rate_name in self.rx_graph.rate_names:
            fpath = in_path / f'{rate_name}.pkl'
            if not fpath.is_file():
                logging.info(f'Could not find rate data for {rate_name}. Skipping...')
                continue
            log_rates = np.array(device_get(rate_params[rate_name]))
            with fpath.open('rb') as f:
                loaded_data = pkl.load(f)
            loaded = missing = 0
            if (len(plate_mapping[rate_name]) == 1) and (plate_mapping[rate_name] is None):
                log_rates = jnp.array([loaded_data['log_rates']])
                loaded = 1
            else:
                for i, entry in enumerate(plate_mapping[rate_name]):
                    if entry in loaded_data['log_rates']:
                        log_rates[i] = loaded_data['log_rates'][entry]
                        loaded += 1
                    else:
                        missing += 1
            rate_params[rate_name] = device_put(log_rates)
            logging.info(f'Loaded {loaded} rates for {rate_name} (Missing {missing}).')
            group_factors = np.array(device_get(rate_params[f'{rate_name}_factor']))
            loaded = missing = 0
            for i, group_name in enumerate(group_mapping):
                if group_name in loaded_data['group_factors']:
                    group_factors[i] = loaded_data['group_factors'][group_name]
                    loaded += 1
                else:
                    missing += 1
            rate_params[f'{rate_name}_factor'] = device_put(group_factors)
            logging.info(f'Loaded {loaded} group factors for {rate_name} (Missing {missing}).')
        self.rate_params = fd_freeze(rate_params)

    def load_full(self, in_path: Path, rx_ds: RxDataset):
        self.load_rates(in_path=in_path, rx_ds=rx_ds)
        for _, model in self.models.items():
            if (in_path / f'{model.name}_weights.bin').exists():
                model.load(in_path)


##############################################
###  CODE FOR RUNNING CONTROL EXPERIMENTS  ###
##############################################
# noinspection PyAttributeOutsideInit
class LinearModule(RxModule):
    def setup(self):
        # Instead of generator etc, we just have a linear model
        self.dense = nn.Dense(len(self.rx_graph.obs_idxs))
        self.log_rates = {k: self.param(k, init.normal(), (v,))
                          for k, v in self.param_sizes.items()}

    def __call__(self, rate_idxs: Dict[str, int], frozen_rates: Dict[str, float],
                 repeat_lens: Dict[str, int] = None, group_idx: int = 0, time: float = 1.0) \
            -> jnp.ndarray:
        # extract rates and turn rates from dict into vector
        rates = FrozenDict({k: v[rate_idxs[k]]
                            for k, v in self.log_rates.items()})
        rates = FrozenDict(rates.copy(frozen_rates))
        rates = jnp.array([rates[k] for k in self.rx_graph.rate_names])
        self.sow('intermediates', 'g', jnp.diag(rates))
        # turn repeat_lens from dict into vector
        repeat_lens = FrozenDict(repeat_lens) if repeat_lens is not None else FrozenDict({})
        repeat_lens = jnp.array([repeat_lens[k] for k in repeat_lens])
        # concat everything and put through linear module
        x = jnp.hstack([rates, repeat_lens])
        x = self.dense(x)
        return softmax(x)


class ControlModel(RxModel):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.rx_module = LinearModule(rx_graph=self.rx_module.rx_graph,
                                      param_sizes=self.rx_module.param_sizes,
                                      init_name=self.rx_module.init_name,
                                      num_groups=self.rx_module.num_groups)
