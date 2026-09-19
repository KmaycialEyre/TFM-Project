from abc import ABC, abstractmethod
from collections import defaultdict
from copy import deepcopy
import logging
from multiprocessing import Pool, cpu_count
from pathlib import Path
import pickle as pkl
from typing import Any, Dict, List, Tuple

import numpy as np
import pandas as pd
import scipy.sparse as ssp


class SinglePool:
    """
    A dummy pool that performs work in series rather than parallel. Required if start_worker_pool
    and stop_worker_pool are not called.
    """
    def imap_unordered(self, func, iterable):
        for x in iterable:
            yield func(x)


_POOL: Pool = SinglePool()  # Set this before processing


def start_worker_pool():
    global _POOL
    n_workers = min(4, max(1, cpu_count() - 1))
    logging.info(f'Starting worker pool with {n_workers=}')
    _POOL = Pool(n_workers)

def stop_worker_pool():
    global _POOL
    _POOL.close()  # noqa
    _POOL = None


class RxInput(ABC):
    name: str
    _instances = {}

    def __init_subclass__(cls, **kwargs):
        super().__init_subclass__(**kwargs)
        cls.name = cls.__name__
        if cls.name not in RxInput._instances:
            RxInput._instances[cls.name] = cls()

    def __hash__(self):
        return hash(self.name)

    @staticmethod
    def decorator(cls):
        return RxInput._instances[cls.name]

    def pre_process(self):
        pass

    @abstractmethod
    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        raise NotImplementedError('RxInputs must always implement process()')

    def post_process(self):
        pass

    def get(self, cache: Dict[str, Any], idx: int | slice | np.ndarray) -> np.ndarray:
        return cache[self.name][idx, ...]

    def split(self, full_cache: Dict[str, Any], sub_cache: Dict[str, Any],
              split_idx: int | slice | np.ndarray):
        sub_cache[self.name] = full_cache[self.name][split_idx, ...]

    def concat(self, full_cache: Dict[str, Any], sub_caches: List[Dict[str, Any]]):
        full_cache[self.name] = np.concatenate([sub_cache[self.name] for sub_cache in sub_caches])

    def tf_dataset(self, cache: Dict[str, Any]):
        # Only require tensorflow if training models
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        return tf.data.Dataset.from_tensor_slices(cache[self.name])

    def tf_process(self, x, cache):
        return x


class HashedScalarRxInput(RxInput, ABC):
    @abstractmethod
    def process_row(self, row: pd.Series) -> float:
        raise NotImplementedError('HashedScalarRxInputs must always implement .process_row()')

    @property
    @abstractmethod
    def hash_column(self):
        raise AttributeError('HashedRxInputs must set the .hash_column class variable')

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        data = np.zeros(len(df), dtype=np.float32)
        seen_entries = {}
        for i, row in df.iterrows():
            if (hash_ := row[self.hash_column]) not in seen_entries:
                seen_entries[hash_] = self.process_row(row)
            data[i] = seen_entries[hash_]
        cache[self.name] = data


class HashedLargeRxInput(RxInput, ABC):
    _data_fmt = '_{}_DATA'
    _meta_fmt = '_{}_META'

    @property
    def data_name(self):
        return HashedLargeRxInput._data_fmt.format(self.name)

    @property
    def meta_name(self):
        return HashedLargeRxInput._meta_fmt.format(self.name)

    @abstractmethod
    def process_row(self, row: pd.Series) -> np.ndarray:
        raise NotImplementedError('HashedRxInputs must always implement .process_row()')

    @property
    @abstractmethod
    def hash_column(self):
        raise AttributeError('HashedRxInputs must set the .hash_column class variable')

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        cache[self.name] = []
        cache[self.data_name] = {}
        cache[self.meta_name] = {}
        for i, row in df.iterrows():
            if (hash_ := row[self.hash_column]) not in cache[self.data_name]:
                data = self.process_row(row)
                cache[self.data_name][hash_] = data
            cache[self.name].append(hash_)

    def get_single(self, cache: Dict[str, Any], hash_: str):
        return cache[self.data_name][hash_]

    def get(self, cache: Dict[str, Any], idx: int | slice | np.ndarray) -> np.ndarray:
        # If shape is specified in metadata, then need to pad
        if 'shape' in cache[self.meta_name]:
            return self.get_padded(cache, idx)
        # Faster, but only works if entries are the same shape
        if isinstance(idx, int):
            return self.get_single(cache, cache[self.name][idx])
        else:  # slice or np.ndarray
            hashes = cache[self.name][idx] if isinstance(idx, slice) else \
                     [cache[self.name][i] for i in idx]
            return np.stack([self.get_single(cache, hash_) for hash_ in hashes], axis=0)

    def get_padded(self, cache: Dict[str, Any], idx: int | slice | np.ndarray) -> np.ndarray:
        shape = cache[self.meta_name]['shape']
        if isinstance(idx, int):
            retval = np.zeros(shape, dtype=np.float32)
            data = self.get_single(cache, cache[self.name][idx])
            r_slice = tuple([slice(0, x) for x in data.shape])
            retval[r_slice] = data
            return retval
        else:  # slice or np.ndarray
            hashes = cache[self.name][idx] if isinstance(idx, slice) else \
                     [cache[self.name][i] for i in idx]
            retval = np.zeros((len(hashes),) + shape, dtype=np.float32)
            for i, hash_ in enumerate(hashes):
                data = self.get_single(cache, hash_)
                r_slice = tuple([i] + [slice(0, x) for x in data.shape])
                retval[r_slice] = data
            return retval

    def split(self, full_cache: Dict[str, Any], sub_cache: Dict[str, Any],
              split_idx: slice | np.ndarray):
        sub_cache[self.name] = full_cache[self.name][split_idx] if isinstance(split_idx, slice) \
                               else [full_cache[self.name][i] for i in split_idx]
        sub_cache[self.data_name] = {k: full_cache[self.data_name][k]
                                     for k in sub_cache[self.name]}
        sub_cache[self.meta_name] = deepcopy(full_cache[self.meta_name])

    def concat(self, full_cache: Dict[str, Any], sub_caches: List[Dict[str, Any]]):
        full_cache[self.name] = sum([sub_cache[self.name] for sub_cache in sub_caches], [])
        full_cache[self.data_name] = {}
        for sub_cache in sub_caches:
            full_cache[self.data_name].update(sub_cache[self.data_name])
        full_cache[self.meta_name] = deepcopy(sub_caches[0][self.meta_name])

    def tf_dataset(self, cache: Dict[str, Any]):
        # Only require tensorflow if training models
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        return tf.data.Dataset.from_tensor_slices(self.get(cache, slice(None)))


class HashedDiskRxInput(HashedLargeRxInput, ABC):
    @property
    @abstractmethod
    def mem_cached(self):
        raise NotImplementedError('DiskRxInputs must explicitly set whether to be fully cached '
                                  'in memory during training (mem_cached)')

    @property
    @abstractmethod
    def dtype(self):
        raise AttributeError('HashedRxInputs must set the .dtype class variable')

    def dpath(self, disk_path: Path, hash_: str) -> Path:
        hash2 = hash_[0:2]  # Faster than searching through one giant directory
        return disk_path / self.name / (hash2 + '_DATA.pkl')

    def mpath(self, disk_path: Path, hash_: str) -> Path:
        hash2 = hash_[0:2]  # Faster than searching through one giant directory
        return disk_path / self.name / (hash2 + '_META.pkl')

    @staticmethod
    def _worker(inputs: Tuple[str, pd.DataFrame, str, Tuple[str, List[int]]]):
        name, df, disk_path, shard_idxs = inputs
        self = RxInput._instances[name]  # Highkey cursed but ok
        hash2, idxs = shard_idxs
        dpath = self.dpath(disk_path, hash2)
        mpath = self.mpath(disk_path, hash2)
        new_data2 = {}
        if dpath.is_file() and mpath.is_file():
            with mpath.open('rb') as f:
                meta = pkl.load(f)
        else:
            meta = set()
        for i in idxs:
            row = df.iloc[i]
            hash_ = row[self.hash_column]
            data = self.process_row(row)
            new_data2[hash_] = data
            meta.add(hash_)
        if dpath.is_file():
            with dpath.open('rb') as f:
                data2 = pkl.load(f)
            data2.update(new_data2)
        else:
            data2 = new_data2
        with dpath.open('wb+') as f:
            pkl.dump(data2, f)
        with mpath.open('wb+') as f:
            pkl.dump(meta, f)
        return len(idxs)

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        cache[self.name] = hashes = df[self.hash_column].tolist()
        cache[self.data_name] = {x: None for x in hashes}
        cache[self.meta_name] = {}
        # Group by the shard (first 2 characters of hash)
        hash2s = [x[0:2] for x in hashes]
        groups = defaultdict(list)
        for i, hash2 in enumerate(hash2s):
            groups[hash2].append(i)
        groups = dict(groups)
        # Load data grouped by shard
        disk_path: Path = cache['_META']['disk_cache']
        if not (disk_path / self.name).is_dir():
            (disk_path / self.name).mkdir(parents=True)
        # Look for cached inputs
        new_groups = {}
        for hash2, idxs in groups.items():
            mpath = self.mpath(disk_path, hash2)
            if mpath.is_file():
                with mpath.open('rb') as f:
                    meta = pkl.load(f)
                new_hashes = {}
                for i in idxs:
                    if hashes[i] not in meta:
                        new_hashes[hashes[i]] = i
                new_idxs = list(new_hashes.values())
                if new_idxs:
                    new_groups[hash2] = new_idxs
            else:
                new_hashes = {hashes[i]: i for i in idxs}
                new_idxs = list(new_hashes.values())
                new_groups[hash2] = new_idxs
        # Return if done
        if not new_groups:
            return
        iter_ = zip(len(new_groups) * [self.name],
                    len(new_groups) * [df],
                    len(new_groups) * [disk_path],
                    new_groups.items())
        if verbose:
            from tqdm import tqdm
            with tqdm(total=len(new_groups)) as pbar:
                for _ in _POOL.imap_unordered(HashedDiskRxInput._worker, iter_):  # noqa
                    pbar.update(1)
        else:
            _ = [None for _ in _POOL.imap_unordered(HashedDiskRxInput._worker, iter_)]  # noqa

    def get_single(self, cache: Dict[str, Any], hash_: str, padded: bool = False):
        dpath = self.dpath(cache['_META']['disk_cache'], hash_)
        with dpath.open('rb') as f:
            data2 = pkl.load(f)
        data = data2[hash_]
        if padded:
            padding = cache[self.meta_name]['shape'] - data.shape
            padding = np.expand_dims(padding, axis=1)
            padding = np.pad(padding, [[0, 0], [1, 0]])
            data = np.pad(data, padding)
        return data

    def tf_dataset(self, cache: Dict[str, Any]):
        # Only require tensorflow if training models
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        logging.debug(f'Making TensorFlow dataset for {self.name}')
        if self.mem_cached:
            disk_path = cache['_META']['disk_cache']
            hashes = cache[self.name]
            hash2s = [x[0:2] for x in hashes]
            groups = defaultdict(list)
            for i, hash2 in enumerate(hash2s):
                groups[hash2].append(i)
            groups = dict(groups)
            full_data = np.zeros((len(hashes),) + cache[self.meta_name]['shape'], dtype=self.dtype)
            for hash2, idxs in groups.items():
                with self.dpath(disk_path, hash2).open('rb') as f:
                    group_data = pkl.load(f)
                for i in idxs:
                    data = group_data[hashes[i]]
                    full_idx = tuple([i] + [slice(0, x) for x in data.shape])
                    full_data[full_idx] = data
            dataset = tf.data.Dataset.from_tensor_slices(full_data)
        else:
            dataset = tf.data.Dataset.from_tensor_slices(cache[self.name])
            self.tf_load_data = tf.py_function(self.tf_load_data)  # noqa: attribute-outside-init
        return dataset

    def tf_load_data(self, hash_, cache):
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        # Warning: slow!
        hash2 = hash_[0:2]
        disk_path = cache['_META']['disk_cache']
        shape = cache[self.meta_name]['shape']
        retval = tf.zeros(shape=shape, dtype=self.dtype)
        with self.dpath(disk_path, hash2).open('rb') as f:
            data = pkl.load(f)[hash_]
        idx = tuple([slice(0, x) for x in data.shape])
        retval[idx] = data
        return retval

    def tf_process(self, x, cache):
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        if self.mem_cached:
            return x
        else:
            return self.tf_load_data(x, cache)


class HashedScalarDiskRxInput(HashedDiskRxInput, ABC):
    mem_cached = True
    dtype = np.float32

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        super().process(df, cache)
        full_data = np.zeros(len(df))
        hashes = df[self.hash_column].tolist()
        groups = defaultdict(list)
        for i, hash_ in enumerate(hashes):
            groups[hash_[0:2]].append((i, hash_))
        groups = dict(groups)
        disk_path: Path = cache['_META']['disk_cache']
        for hash2, entries in groups.items():
            with self.dpath(disk_path, hash2).open('rb') as f:
                data2 = pkl.load(f)
            for i, hash_ in entries:
                full_data[i] = data2[hash_]
        cache[self.name] = full_data

    def get(self, cache: Dict[str, Any], idx: int | slice | np.ndarray) -> np.ndarray:
        return RxInput.get(self, cache, idx)

    def split(self, full_cache: Dict[str, Any], sub_cache: Dict[str, Any],
              split_idx: int | slice | np.ndarray):
        return RxInput.split(self, full_cache, sub_cache, split_idx)

    def concat(self, full_cache: Dict[str, Any], sub_caches: List[Dict[str, Any]]):
        return RxInput.concat(self, full_cache, sub_caches)

    def tf_dataset(self, cache: Dict[str, Any]):
        return RxInput.tf_dataset(self, cache)

    def tf_process(self, x, cache):
        return RxInput.tf_process(self, x, cache)


class HashedSparseDiskRxInput(HashedDiskRxInput, ABC):
    @staticmethod
    def _worker(inputs: Tuple[str, pd.DataFrame, str, Tuple[str, List[int]]]):
        name, df, disk_path, shard_idxs = inputs
        self = RxInput._instances[name]  # Highkey cursed but ok
        hash2, idxs = shard_idxs
        dpath = self.dpath(disk_path, hash2)
        mpath = self.mpath(disk_path, hash2)
        new_data2 = {}
        if dpath.is_file() and mpath.is_file():
            with mpath.open('rb') as f:
                meta = pkl.load(f)
        else:
            meta = set()
        for i in idxs:
            row = df.iloc[i]
            hash_ = row[self.hash_column]
            coo: np.ndarray | ssp.coo_array = self.process_row(row)
            if isinstance(coo, np.ndarray):
                coo = ssp.coo_array(coo)
            i, j, data = ssp.find(coo)
            data = data.astype(self.dtype)
            idxs = np.vstack((i, j)).astype(np.int64)
            shape = np.array(coo.shape).astype(np.int64)
            new_data2[hash_] = {'data': data, 'idxs': idxs, 'shape': shape}
            meta.add(hash_)
        if dpath.is_file():
            with dpath.open('rb') as f:
                data2 = pkl.load(f)
            data2.update(new_data2)
        else:
            data2 = new_data2
        with dpath.open('wb+') as f:
            pkl.dump(data2, f)
        with mpath.open('wb+') as f:
            pkl.dump(meta, f)
        return len(idxs)

    def process(self, df: pd.DataFrame, cache: Dict[str, Any], verbose: bool = False):
        cache[self.name] = hashes = df[self.hash_column].tolist()
        cache[self.data_name] = {x: None for x in hashes}
        cache[self.meta_name] = {}
        # Group by the shard (first 2 characters of hash)
        hash2s = [x[0:2] for x in hashes]
        groups = defaultdict(list)
        for i, hash2 in enumerate(hash2s):
            groups[hash2].append(i)
        groups = dict(groups)
        # Load data grouped by shard
        disk_path: Path = cache['_META']['disk_cache']
        if not (disk_path / self.name).is_dir():
            (disk_path / self.name).mkdir(parents=True, exist_ok=True)  # exist_ok b/c concurrency
        # Look for cached inputs
        new_groups = {}
        for hash2, idxs in groups.items():
            mpath = self.mpath(disk_path, hash2)
            if mpath.is_file():
                with mpath.open('rb') as f:
                    meta = pkl.load(f)
                new_hashes = {}
                for i in idxs:
                    if hashes[i] not in meta:
                        new_hashes[hashes[i]] = i
                new_idxs = list(new_hashes.values())
                if new_idxs:
                    new_groups[hash2] = new_idxs
            else:
                new_hashes = {hashes[i]: i for i in idxs}
                new_idxs = list(new_hashes.values())
                new_groups[hash2] = new_idxs
        # Return if done
        if not new_groups:
            return
        iter_ = zip(len(new_groups) * [self.name],
                    len(new_groups) * [df],
                    len(new_groups) * [disk_path],
                    new_groups.items())
        if verbose:
            from tqdm import tqdm
            with tqdm(total=len(new_groups)) as pbar:
                for _ in _POOL.imap_unordered(HashedSparseDiskRxInput._worker, iter_):  # noqa
                    pbar.update(1)
        else:
            _ = [None for _ in _POOL.imap_unordered(HashedSparseDiskRxInput._worker, iter_)] # noqa

    def get_single(self, cache: Dict[str, Any], hash_: str, padded: bool = False):
        disk_path: Path = cache['_META']['disk_cache']
        dpath = self.dpath(disk_path, hash_)
        with dpath.open('rb') as f:
            data2 = pkl.load(f)
        coo = data2[hash_]
        data, idxs, shape = coo['data'], coo['idxs'], coo['shape']
        idxs = idxs.reshape((2, -1))
        if padded:
            shape = cache[self.meta_name]['shape']
        coo = ssp.coo_array((data, (idxs[0, :], idxs[1, :])), shape=shape)
        return coo.todense()

    def tf_dataset(self, cache: Dict[str, Any]):
        # Only require tensorflow if training models
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')
        logging.debug(f'Making TensorFlow dataset for {self.name}')
        disk_path = cache['_META']['disk_cache']
        hashes = cache[self.name]
        hash2s = [x[0:2] for x in hashes]
        groups = defaultdict(list)
        for i, hash2 in enumerate(hash2s):
            groups[hash2].append(i)
        groups = dict(groups)
        full_data = []
        full_idxs = []
        for hash2, idxs in groups.items():
            with self.dpath(disk_path, hash2).open('rb') as f:
                data2 = pkl.load(f)
            group_data = []
            group_idxs = []
            for i in idxs:
                coo = data2[hashes[i]]
                data, idxs = coo['data'], coo['idxs']
                group_data.append(data)
                idxs = idxs.reshape((2, -1))
                idxs = np.vstack((np.full(idxs.shape[-1], fill_value=i, dtype=np.int64), idxs))
                group_idxs.append(idxs)
            full_data.append(np.hstack(group_data))
            full_idxs.append(np.hstack(group_idxs))
        full_data = np.hstack(full_data)
        full_idxs = np.hstack(full_idxs)
        full_shape = [len(hashes)] + list(cache[self.meta_name]['shape'])
        full_tsts = tf.sparse.SparseTensor(indices=full_idxs.transpose(),
                                           values=full_data,
                                           dense_shape=full_shape)
        full_tsts = tf.sparse.reorder(full_tsts)
        dataset = tf.data.Dataset.from_tensor_slices(full_tsts)
        if self.mem_cached:
            dataset = dataset.map(tf.sparse.to_dense, num_parallel_calls=tf.data.AUTOTUNE)
        return dataset

    def tf_process(self, x, cache):
        import tensorflow as tf
        tf.config.set_visible_devices([], device_type='GPU')

        if self.mem_cached:
            return x
        else:
            return tf.sparse.to_dense(x)
