from functools import cache
from hashlib import sha256
from typing import Optional

from jax import jit
import jax.numpy as jnp
import numpy as np
import scipy.sparse as ssp
import RNA

from reaction.utils import stable_kl_div

from .constants import rN, dN, RNA_DNA_dG, RNA_RNA_dG, DNA_DNA_dG, HASH_SIZE


EPS = 1e-5
def np_stable_log(x, eps=EPS):
    return np.log((x + eps) / (1 + eps))


def jnp_stable_log(x, eps=EPS):
    return jnp.log((x + eps) / (1 + eps))


@cache
def oh_encode_dna(s: str) -> np.ndarray:
    enc = np.zeros((len(s), 4))
    for i, x in enumerate(s):
        enc[i, dN.index(x)] = 1
    return enc


@cache
def oh_encode_rna(s: str) -> np.ndarray:
    enc = np.zeros((len(s), 4))
    for i, x in enumerate(s):
        enc[i, rN.index(x)] = 1
    return enc


def binary_kl_div(y_true: jnp.ndarray, y_pred: jnp.ndarray, eps: float = 1e-5):
    y_true = jnp.expand_dims(y_true, -1)
    y_pred = jnp.expand_dims(y_pred, -1)
    kl_forward = stable_kl_div(y_true, y_pred, eps=eps)
    kl_backward = stable_kl_div(1 - y_true, 1 - y_pred, eps=eps)
    return kl_forward + kl_backward


def deterministic_hash(s: str, length: int = HASH_SIZE) -> str:
    hash_ = sha256(s.encode('ascii'))
    return hash_.hexdigest()[:length]


def dna_to_rna(dna: str) -> str:
    return dna.replace('T', 'U')


def rna_to_dna(rna: str) -> str:
    return rna.replace('U', 'T')


_RC_TRANS = str.maketrans('ACGT', 'tgca')
def revcomp_dna(dna: str):
    return dna.translate(_RC_TRANS)[::-1].upper()


def rna_dna_nn_energy(rna: str) -> float:
    energy = 0
    for i in range(len(rna) - 1):
        stack = rna[i:i+2]
        energy += RNA_DNA_dG['stack'][stack]
    return energy


def rna_rna_nn_energy(rna: str) -> float:
    energy = 0
    for i in range(len(rna) - 1):
        stack = rna[i:i+2]
        energy += RNA_RNA_dG['stack'][stack]
    return energy


def dna_dna_nn_energy(dna: str) -> float:
    energy = 0
    for i in range(len(dna) - 1):
        stack = dna[i:i+2]
        energy += DNA_DNA_dG['stack'][stack]
    return energy


def make_pos_encoding(length: int, dims: int) -> np.ndarray:
    assert dims % 2 == 0, 'Positional encodings must have even dimensions'
    pe = np.zeros((length, dims), dtype=np.float32)
    pos = np.arange(0, length, dtype=np.float32).reshape(-1, 1)
    div = np.exp2(np.arange(0, dims, 2) * (-256.0 / dims))
    pe[:, 0::2] = np.sin(pos*div)
    pe[:, 1::2] = np.cos(pos*div)
    return pe


def rna_fc(seq: str, constraint: Optional[str] = None):
    # Enable sampling from Boltzmann ensemble for RNA folding
    md = RNA.md()
    md.uniq_ML = 1  # noqa
    fc = RNA.fold_compound(seq, md, RNA.OPTION_PF)
    if constraint is not None:
        fc.hc_add_from_db(constraint)
    _, z = fc.pf()
    return fc, z


def rna_fold(seq: str) -> np.ndarray:
    """
    Returns a dense array with the base-pairing probability between two bases in SEQ.
    """
    fc, _ = rna_fc(seq=seq)
    return np.array(fc.bpp(), dtype=np.float32)[1:, 1:]


def sparse_rna_fold(seq: str, cutoff: float = 0.001) -> ssp.coo_array:
    """
    Returns a sparse array with the base-pairing probability between two bases in SEQ (for
    probabilities over CUTOFF).
    """
    bpp = rna_fold(seq)
    bpp = np.where((bpp >= cutoff), bpp, 0)
    return ssp.coo_array(bpp)


def rna_cons_fold(seq: str, constraint: str, cutoff: float = 0.001) -> ssp.coo_array:
    """
    Computes the base-pairing probabilities for SEQ and the MFE structure for SEQ, given
    a hard constraint string CONS. Returns a sparse array with the base-pairing probability
    between two bases (for probabilities over CUTOFF).
    """
    fc, _ = rna_fc(seq=seq, constraint=constraint)
    bpp = np.array(fc.bpp(), dtype=np.float32)[1:, 1:]
    bpp = np.where((bpp >= cutoff), bpp, 0)
    return ssp.coo_array(bpp)


def rna_distance(seq: str, start: int, end: int) -> float:
    def distance(db: str):
        dists = np.abs(np.arange(len(seq)) - start)
        d_bp_stack = []
        prev_d = 10000
        # Rightward update
        for i, (x, d) in enumerate(zip(db, dists)):
            # Update based on adjacency
            d = min(d, prev_d + 1)
            # Manage stack for base pairing
            if x == '(':
                d_bp_stack.append(d)
            elif x == ')':
                new_d = d_bp_stack.pop() + 1
                d = min(d, new_d)  # If base pairing gives better distance
            dists[i] = prev_d = d
        # Leftward update
        prev_d = 10000
        for i in range(len(seq) - 1, -1, -1):
            d = dists[i]
            d = min(d, prev_d + 1)
            dists[i] = prev_d = d
        return dists[end]

    fc, _ = rna_fc(seq=seq)
    samples = fc.pbacktrack(100)
    distances = [distance(db) for db in samples]
    return np.mean(distances)


@cache
def db_to_array(st: str) -> np.ndarray:
    """
    Converts from a dot-bracket notation of an RNA fold to an array like that returned by rna_fold
    """
    retval = np.zeros((2, len(st), len(st)), dtype=np.float32)
    stack = []
    for i, x in enumerate(st):
        if x == '(':
            stack.append(i)
        elif x == ')':
            j = stack.pop()
            retval[0, i, j] = 1
            retval[1, j, i] = 1
    return retval


@jit
def make_attention_mask(q_in: jnp.ndarray, kv_in: jnp.ndarray, q_len: int, kv_len: int):
    mask = (jnp.expand_dims((jnp.arange(0, q_in.shape[-2]) < q_len), -1) &
            jnp.expand_dims((jnp.arange(0, kv_in.shape[-2]) < kv_len), -2))
    mask = jnp.expand_dims(mask, -3)
    return mask


@jit
def make_sequence_mask(x: jnp.ndarray, x_len: int):
    return jnp.expand_dims((jnp.arange(x.shape[-2]) < x_len), -1)
