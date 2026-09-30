from datetime import datetime
from functools import cache, partial
import logging
from multiprocessing import Process, Queue
import os
from pathlib import Path
import signal
from subprocess import check_output, CalledProcessError
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from jax.lax import broadcast
import jax.numpy as jnp
from jax.tree_util import tree_map
import numpy as np
from optax._src.base import GradientTransformation, NO_PARAMS_MSG
from optax._src.wrappers import masked as optax_masked

from .rx_dataset import RxDataset
from .rx_graph import RxGraph


def r_squared(y_pred: jnp.ndarray, y_true: jnp.ndarray, mask: jnp.ndarray = 1.0) -> jnp.ndarray:
    if isinstance(mask, float):
        y_mean = jnp.mean(y_true, axis=0)
    else:
        mask_missing_dims = y_true.ndim - mask.ndim
        mask = jnp.expand_dims(mask, list(range(-mask_missing_dims, 0)))
        y_pred = mask * y_pred
        y_true = mask * y_true
        y_mean = jnp.sum(y_true, axis=0) / jnp.sum(mask, axis=0)
    ss_resid = jnp.sum((y_pred - y_true)**2, axis=0)
    ss_total = jnp.sum((y_true - y_mean)**2, axis=0)
    return 1 - ss_resid / ss_total


def accuracy(y_pred: jnp.ndarray, y_true: jnp.ndarray, mask: jnp.ndarray = 1.0) -> jnp.ndarray:
    mask = broadcast(mask, y_true.shape)
    y_pred = jnp.argmax(y_pred, axis=-1)
    correct = mask * (y_true == y_pred)
    return correct.sum() / mask.sum()


def stable_kl_div(y_true: jnp.ndarray, y_pred: jnp.ndarray, eps: float = 1e-5) -> jnp.ndarray:
    denom = 1 + eps
    log_true = jnp.log((y_true + eps) / denom)
    log_pred = jnp.log((y_pred + eps) / denom)
    return jnp.sum(y_true * (log_true - log_pred), axis=-1)


def add_decay_to_init(weight_decay: float = 0.0, mask: Optional[Any] = None):
    def init_fn(params):
        return {'init': params}

    def update_fn(updates, state, params):
        if params is None:
            raise ValueError(NO_PARAMS_MSG)
        init = state['init']
        updates = tree_map(
            lambda g, p, i: g + weight_decay * (i - p), updates, params, init)
        return updates, state

    if mask is not None:
        return optax_masked(GradientTransformation(init_fn, update_fn), mask)
    return GradientTransformation(init_fn, update_fn)


def get_param_sizes(rx_graph: RxGraph, dataset: RxDataset):
    param_sizes = {}
    for rate_name, rate in rx_graph.rates.items():
        product = 1
        for plate in rate.plates:
            product *= dataset.rate_plate_sizes[plate]
        param_sizes[rate_name] = product
    return param_sizes


def get_param_idxs(rx_graph: RxGraph, dataset: RxDataset):
    param_idxs = {}
    for rate_name, rate in rx_graph.rates.items():
        idx = jnp.zeros(len(dataset), dtype=jnp.uint32)
        total = 1
        for plate in rate.plates:
            idx += total * dataset.rate_plate_idxs[plate]
            total *= dataset.rate_plate_sizes[plate]
        param_idxs[rate_name] = idx
    return param_idxs


def _mapping_helper(rate_plates: List[str], plate_mapping: Dict[str, List[int]]):
    plate0 = rate_plates[0]
    if len(rate_plates) == 1:
        return [(x,) for x in plate_mapping[plate0]]
    else:
        retval = []
        submap = _mapping_helper(rate_plates[1:], plate_mapping)
        for sub in submap:
            for x in plate_mapping[plate0]:
                retval.append((x,) + sub)
        return retval

def get_plate_mapping(rx_graph: RxGraph, dataset: RxDataset):
    plate_mapping = dataset.rate_plate_mapping
    mappings = {}
    for rate_name, rate in rx_graph.rates.items():
        rate_plates = rate.plates
        num_plates = len(rate_plates)
        if num_plates == 0:
            mappings[rate_name] = [None]
        elif num_plates == 1:
            plate_name = rate_plates[0]
            mappings[rate_name] = plate_mapping[plate_name]
        else:
            mappings[rate_name] = _mapping_helper(rate_plates, plate_mapping)
    return mappings


@cache
def dt_str() -> str:
    """
    Returns a human-readable string of the time at which this function was first called.
    """
    return datetime.now().strftime('%Y%m%d_%H%M%S')


@cache
def git_commit() -> str:
    git_command = ['git', 'rev-parse', '--short', 'HEAD']
    try:
        return check_output(git_command).decode('ascii').strip()
    except FileNotFoundError:
        logging.warning('git was not found; no commit to log')
        return 'N/A'
    except CalledProcessError:
        logging.warning('Not in a git repo; no commit to log')
        return 'N/A'


def configure_logger(log_path: Path, level=logging.INFO):
    # disable absl-py logging
    logging.getLogger('absl').setLevel(logging.CRITICAL)
    log_path.mkdir(parents=True, exist_ok=True)
    log_path = log_path / 'log.txt'
    log_path.touch()
    logging.getLogger().setLevel(logging.INFO)
    logging.basicConfig(
        level=level,
        format='%(asctime)s %(levelname)-8s %(message)s',
        datefmt='%Y-%m-%d %H:%M:%S',
        handlers=[logging.FileHandler(log_path),
                  logging.StreamHandler()]
    )
    logging.info(f'Saving logs to {str(log_path)}')
    logging.info(f'Running analysis with commit ID {git_commit()}')


def make_batches(dataset: RxDataset, batch_size: int):
    ds_len = len(dataset)
    ds_steps = ds_len // batch_size
    if ds_len - ds_steps * batch_size == 0:
        idxs = jnp.arange(ds_len, dtype=jnp.uint32)
        mask = jnp.ones(ds_len, dtype=jnp.float32)
    else:
        ds_steps = ds_steps + 1
        idxs = jnp.arange(ds_steps * batch_size, dtype=jnp.uint32)
        idxs = idxs.at[ds_len:].set(0)
        mask = jnp.ones(ds_steps * batch_size, dtype=jnp.float32)
        mask = mask.at[ds_len:].set(0)
    return ds_steps, idxs, mask


def make_loader(rx_dataset: RxDataset, targets: np.ndarray, batch_size: int, *,
                weights: Optional[np.ndarray] = None,
                training: bool = True,
                using_rates: bool = False,
                rate_idxs: Optional[Dict[str, np.ndarray]] = None,
                frozen_rates: Optional[Dict[str, np.ndarray]] = None,
                repeat_lens: Optional[Dict[str, np.ndarray]] = None,
                group_idxs: Optional[int | np.ndarray] = None,
                times: Optional[float | np.ndarray] = None) -> \
        Tuple[Iterable, int]:
    # Only require tensorflow if training models
    import tensorflow as tf
    tf.config.set_visible_devices([], device_type='GPU')

    ds_len = len(rx_dataset)
    ds_steps = ds_len // batch_size
    frozen_none = (frozen_rates is None)
    repeat_none = (repeat_lens is None)
    weights = weights if weights is not None else np.ones(ds_len, dtype=np.float32)
    if using_rates:
        assert rate_idxs is not None, 'rate_idxs must be specified if using_rates'
        assert group_idxs is not None, 'group_idxs must be specified if using_rates'
        assert times is not None, 'times must be specified if using_rates'
        frozen_rates = frozen_rates if frozen_rates is not None else \
                       {'_NULL': np.zeros(ds_len, dtype=np.float32)}
        repeat_lens = repeat_lens if repeat_lens is not None else \
                      {'_NULL': np.zeros(ds_len, dtype=np.float32)}
        group_idxs = group_idxs if isinstance(group_idxs, np.ndarray) else \
                     np.full(ds_len, fill_value=group_idxs, dtype=np.uint32)
        times = times if isinstance(times, np.ndarray) else \
                np.full(ds_len, fill_value=times, dtype=np.float32)
    # Make datasets for indices, targets, and weights
    index_ds = tf.data.Dataset.range(ds_len)
    target_ds = tf.data.Dataset.from_tensor_slices(targets)
    weight_ds = tf.data.Dataset.from_tensor_slices(weights)
    # Make datasets for group_idxs and times, if applicable
    aux_ds = [tf.data.Dataset.from_tensor_slices(rate_idxs),
              tf.data.Dataset.from_tensor_slices(frozen_rates),
              tf.data.Dataset.from_tensor_slices(repeat_lens),
              tf.data.Dataset.from_tensor_slices(group_idxs),
              tf.data.Dataset.from_tensor_slices(times)] if using_rates else []
    # Make datasets for each input
    input_ds = [rx_input.tf_dataset(rx_dataset._cache) for rx_input in rx_dataset.rx_inputs]
    # Zip everything together for iteration
    dataset = tf.data.Dataset.zip(tuple([index_ds, target_ds, weight_ds] + aux_ds + input_ds))
    # Shuffle dataset if training
    if training:
        dataset = dataset.shuffle(ds_len)
    # If validation, extra batch is possible
    else:
        ds_steps = ds_steps if ds_len == ds_steps * batch_size else ds_steps + 1

    def process_inputs(*args):
        if using_rates:
            i, y, w, r, f, l, g, t, *xs = args
            proc_xs = [rx_input.tf_process(x, rx_dataset._cache)
                       for x, rx_input in zip(xs, rx_dataset.rx_inputs)]
            return i, y, w, r, f, l, g, t, *proc_xs
        else:
            i, y, w, *xs = args
            proc_xs = [rx_input.tf_process(x, rx_dataset._cache)
                       for x, rx_input in zip(xs, rx_dataset.rx_inputs)]
            return i, y, w, *proc_xs

    dataset = dataset.map(process_inputs, num_parallel_calls=tf.data.AUTOTUNE)
    dataset = dataset.batch(batch_size, drop_remainder=training)
    if frozen_none and using_rates:  # TensorFlow requires non-empty frozen_rates for batching
        dataset = dataset.map(lambda i, y, w, r, f, l, g, t, *x: (i, y, w, r, {}, l, g, t, *x))
    if repeat_none and using_rates:
        dataset = dataset.map(lambda i, y, w, r, f, l, g, t, *x: (i, y, w, r, f, {}, g, t, *x))
    dataset.df = rx_dataset.df
    return dataset, ds_steps


class BatchLoader:
    def __init__(self, loader, prefetch: int = None, repeat: bool = True):
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        prefetch = prefetch if prefetch is not None else tf.data.AUTOTUNE
        self.df = loader.df
        loader = loader.prefetch(prefetch)
        if repeat:
            loader = loader.repeat()
        self.loader = loader.as_numpy_iterator()
        self.batch_size = None

    @staticmethod
    def pad_batch_axis(t: jnp.ndarray, batch_size: int):
        t_dims = t.ndim
        pad_width = [(0, batch_size - t.shape[0])] + [(0, 0) for _ in range(t_dims - 1)]
        return jnp.pad(t, pad_width)

    def __next__(self):
        batch_data = next(self.loader)
        if self.batch_size is None:  # First batch
            self.batch_size = batch_data[0].shape[0]
            return batch_data
        if batch_data[0].shape[0] == self.batch_size:
            return batch_data
        else:
            return tree_map(partial(BatchLoader.pad_batch_axis,
                                    batch_size=self.batch_size),
                            batch_data)

    def __iter__(self):
        return self


def prep_loader(loader, prefetch: int = None, repeat: bool = True) -> BatchLoader:
    return BatchLoader(loader=loader, prefetch=prefetch, repeat=repeat)


def _augment_target(batch_generator: Callable[[], Any], q: Queue):
    while True:
        q.put(batch_generator())


def async_augment(batch_generator: Callable[[], Any], tf_ds, ds_len: int, aug_ratio: float,
                  num_workers: int = 4, queue_size: int = 100):
    import tensorflow as tf
    tf.config.set_visible_devices([], device_type='GPU')
    # Number of data augmentation batches
    num_aug_batches = int(aug_ratio * ds_len)
    # Multiplexing which type of batch to return
    choice_ds = [0 for _ in range(ds_len)] + [1 for _ in range(num_aug_batches)]
    choice_ds = tf.constant(choice_ds, dtype=tf.int64)
    choice_ds = tf.data.Dataset.from_tensor_slices(choice_ds)
    choice_ds = choice_ds.shuffle(ds_len + num_aug_batches, reshuffle_each_iteration=True)
    # Get a dummy batch to get signature
    dummy_batch = batch_generator()
    signature = tuple([tf.TensorSpec(shape=x.shape, dtype=x.dtype) for x in dummy_batch])
    # Initialize worker pool
    q = Queue(maxsize=queue_size)
    workers = [Process(target=_augment_target, args=(batch_generator, q))
               for _ in range(num_workers)]
    for worker in workers:
        worker.start()

    def generator_fn():
        while True:
            yield q.get()

    def sigint_handler(signum, frame):
        for worker in workers:
            os.kill(worker.pid, signal.SIGKILL)
        original_int_handler(signum, frame)

    original_int_handler = signal.signal(signal.SIGINT, sigint_handler)

    def done_fn():
        for worker in workers:
            os.kill(worker.pid, signal.SIGKILL)

    aug_batch_ds = tf.data.Dataset.from_generator(generator_fn, output_signature=signature)
    loader = tf.data.Dataset.choose_from_datasets([tf_ds, aug_batch_ds], choice_ds)
    return loader, ds_len + num_aug_batches, done_fn
