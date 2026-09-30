from argparse import ArgumentParser
from dataclasses import dataclass
from functools import partial
import logging
from multiprocessing import Process, Queue, set_start_method
import os
from pathlib import Path
import pickle as pkl
import random
import signal
from typing import Any, Callable, List, Tuple

import flax.linen as nn
from flax.training.train_state import TrainState
from jax import device_get, jit, vmap, value_and_grad
import jax.numpy as jnp
from jax.numpy.linalg import norm
from jax.random import PRNGKey, split
from jax.tree_util import tree_map
import numpy as np
import optax
from optax import softmax_cross_entropy_with_integer_labels as op_sce_int
import RNA

from reaction.utils import configure_logger, dt_str, r_squared, accuracy

from scripts.constants import dN
from scripts.pe.models import EditModel
from scripts.pe.pe_utils import seq_encoding, duplex_bpp, EditGenerator, \
                                MAX_POSSIBLE_LEN, EDIT_ENC_SIZE


def _target(generator: Callable[[], Any], q: Queue):
    while True:
        q.put(generator())


# Order by how prone to MMR correction edit is
_EDIT_ORDER = [('G', 'C'), ('A', 'G'), ('T', 'G'), ('C', 'A'), ('A', 'C'), ('G', 'T'),
               ('G', 'A'), ('A', 'T'), ('C', 'G'), ('T', 'C'), ('T', 'A'), ('C', 'T'),
               ('A', 'A'), ('C', 'C'), ('G', 'G'), ('T', 'T')]
# Map each *edit* in _EDIT_ORDER to the corresponding physical *mismatch*
#  0    1    2    3    4    5    6    7
# A:A  A:C  A:G  C:C  C:T  G:G  G:T  T:T
_MISMATCH_MAP = [3, 6, 2, 2, 4, 4, 1, 7, 5, 1, 0, 6, None, None, None, None]


@dataclass
class BatchGenerator:
    rel_probs: List[float]
    batch_size: int
    # Initialized during post-init
    generator: EditGenerator = None

    def __post_init__(self):
        self.generator = EditGenerator(rel_type_probs=self.rel_probs)
        RNA.params_load_DNA_Mathews2004()

    @staticmethod
    def summary_targets(min_u: str, min_e: str) -> Tuple[Any, Any, Any, Any, Any]:
        # Counts of each base in unedited/edited strand
        u_counts = [min_u.count(x) for x in dN]
        e_counts = [min_e.count(x) for x in dN]
        counts = np.array(u_counts + e_counts, dtype=np.float32)
        u_len, e_len = len(min_u), len(min_e)
        # Classify the type of edit
        if u_len == e_len:
            edit_type = 0  # Sub
        elif u_len == 0:
            edit_type = 1  # Ins
        elif e_len == 0:
            edit_type = 2  # Del
        else:
            edit_type = 3  # Mix
        # Edit-type specific tasks
        # For substitutions, identify the SNP pairing most prone to MMR
        if edit_type == 0:
            idx = 16
            curr_cont = 0  # Current number of contiguous mismatches
            min_cont, max_cont = 100, 0  # Minimum and maximum num. of contiguous mismatches
            total_mm = 0
            for u_e in zip(min_u, min_e):
                u, e = u_e
                idx = min(idx, _EDIT_ORDER.index(u_e))
                if u == e:
                    min_cont = min(min_cont, curr_cont)
                    max_cont = max(max_cont, curr_cont)
                    curr_cont = 0
                else:
                    curr_cont += 1
                    total_mm += 1
            sub_idx = idx
            mm_idx = _MISMATCH_MAP[sub_idx]
            assert mm_idx is not None
            return (counts, edit_type), (sub_idx, mm_idx, (min_cont, max_cont, total_mm)), None, None, None
        # For ins/del, regress on the number of ins/del'ed bases
        elif edit_type == 1:
            return (counts, edit_type), None, e_len, None, None
        elif edit_type == 2:
            return (counts, edit_type), None, None, u_len, None
        # For mixed indel, regress on the "log(deformation ratio)": log(len(longer) / len(shorter))
        else:
            long_len, short_len = max(u_len, e_len), min(u_len, e_len)
            log_dfr = np.log(long_len) - np.log(short_len)
            return (counts, edit_type), None, None, None, log_dfr

    @staticmethod
    def seq_targets(full_unedited: str, full_edited: str):
        u_id = np.array([dN.index(x) for x in full_unedited], dtype=np.int64)
        e_id = np.array([dN.index(x) for x in full_edited], dtype=np.int64)
        return u_id, e_id

    def __call__(self):
        # Batch inputs
        batch_u_enc = np.zeros((self.batch_size, MAX_POSSIBLE_LEN + 2, EDIT_ENC_SIZE), dtype=np.float32)
        batch_e_enc = np.zeros((self.batch_size, MAX_POSSIBLE_LEN + 2, EDIT_ENC_SIZE), dtype=np.float32)
        batch_bpp = np.zeros((self.batch_size, MAX_POSSIBLE_LEN, MAX_POSSIBLE_LEN), dtype=np.float32)
        batch_u_len = np.zeros(self.batch_size, dtype=np.int64)
        batch_e_len = np.zeros(self.batch_size, dtype=np.int64)
        # Batch targets
        # General summary targets
        batch_counts = np.zeros((self.batch_size, 8), dtype=np.float32)
        batch_type = np.zeros(self.batch_size, dtype=np.int64)
        # Sub. summary targets
        batch_is_sub = np.zeros(self.batch_size, dtype=bool)
        batch_sub_idx = np.zeros(self.batch_size, dtype=np.int64)
        batch_mm_idx = np.zeros(self.batch_size, dtype=np.int64)
        batch_sub_floats = np.zeros((self.batch_size, 3), dtype=np.float32)
        # Ins. summary targets
        batch_is_ins = np.zeros(self.batch_size, dtype=bool)
        batch_ins_len = np.zeros(self.batch_size, dtype=np.float32)
        # Del. summary targets
        batch_is_del = np.zeros(self.batch_size, dtype=bool)
        batch_del_len = np.zeros(self.batch_size, dtype=np.float32)
        # Mix summary targets
        batch_is_mix = np.zeros(self.batch_size, dtype=bool)
        batch_log_dfr = np.zeros(self.batch_size, dtype=np.float32)
        # Sequence targets (cloze)
        batch_u_id = np.zeros((self.batch_size, MAX_POSSIBLE_LEN + 2), dtype=np.int64)
        batch_e_id = np.zeros((self.batch_size, MAX_POSSIBLE_LEN + 2), dtype=np.int64)

        for i in range(self.batch_size):
            (full_unedited, full_edited), (min_u, min_e), (pre_hom, post_hom) = self.generator()
            u_len, e_len = len(full_unedited), len(full_edited)
            faux_row = {'full_unedited': full_unedited,
                        'full_edited': full_edited,
                        'pre_hom': pre_hom,
                        'post_hom': post_hom}
            # Compute inputs
            u_enc, u_enc_len = seq_encoding(faux_row, unedited=True)
            e_enc, e_enc_len = seq_encoding(faux_row, unedited=False)
            bpp = duplex_bpp(faux_row)
            # Randomly replace 10% of nucleotides with <MASK> token (idx -1)
            u_mask = (np.random.rand(u_len) < 0.1) + 1
            e_mask = (np.random.rand(e_len) < 0.1) + 1
            u_enc[u_mask, 0:4] = 0
            u_enc[u_mask, -1] = 1
            e_enc[e_mask, 0:4] = 0
            e_enc[e_mask, -1] = 1
            # Compute targets
            summary_y = BatchGenerator.summary_targets(min_u, min_e)
            sequence_y = BatchGenerator.seq_targets(full_unedited, full_edited)
            # Update batch representation
            # Inputs
            batch_u_enc[i, 0:u_enc_len, :] = u_enc
            batch_e_enc[i, 0:e_enc_len, :] = e_enc
            batch_bpp[i, 0:u_len, 0:e_len] = bpp
            batch_u_len[i] = u_len
            batch_e_len[i] = e_len
            # General summary targets
            counts, edit_type = summary_y[0]
            batch_counts[i, :] = counts
            batch_type[i] = edit_type
            # Specific summary targets
            if edit_type == 0:
                batch_is_sub[i] = True
                batch_sub_idx[i], batch_mm_idx[i], batch_sub_floats[i, :] = summary_y[1]
            elif edit_type == 1:
                batch_is_ins[i] = True
                batch_ins_len[i] = summary_y[2]
            elif edit_type == 2:
                batch_is_del[i] = True
                batch_del_len[i] = summary_y[3]
            else:
                batch_is_mix[i] = True
                batch_log_dfr[i] = summary_y[4]
            # Sequence targets for cloze task
            batch_u_id[i, 1:u_len + 1] = sequence_y[0]
            batch_e_id[i, 1:e_len + 1] = sequence_y[1]
        return (batch_u_enc, batch_e_enc, batch_bpp, batch_u_len, batch_e_len), \
               ((batch_counts, batch_type),
                ((batch_is_sub, batch_sub_idx, batch_mm_idx, batch_sub_floats),
                 (batch_is_ins, batch_ins_len),
                 (batch_is_del, batch_del_len),
                 (batch_is_mix, batch_log_dfr)),
                (batch_u_id, batch_e_id))


# noinspection PyAttributeOutsideInit
class PretrainModel(nn.Module):
    edit_model: EditModel

    def setup(self):
        # General summary outputs
        self.counts = nn.Dense(8)
        self.type = nn.Dense(4)
        # Sub. summary outputs
        self.sub_idx = nn.Dense(12)
        self.mm_idx = nn.Dense(8)
        self.sub_floats = nn.Dense(3)
        # Ins/del summary output
        self.indel_len = nn.Dense(1)
        # Mix summary output
        self.log_dfr = nn.Dense(1)
        # Cloze output
        self.id_ = nn.Dense(4)

    def __call__(self, u_enc: jnp.ndarray, e_enc: jnp.ndarray, bpp: jnp.ndarray,
                 u_len: int, e_len: int, deterministic: bool):
        u, e, x = self.edit_model(u_enc, e_enc, bpp, u_len, e_len, jnp.zeros(16), 10, deterministic)
        # Summary outputs
        x = jnp.squeeze(x)
        pred_counts = jnp.squeeze(self.counts(x))
        logit_type = self.type(x)
        logit_sub_idx = self.sub_idx(x)
        logit_mm_idx = self.mm_idx(x)
        pred_sub_floats = self.sub_floats(x)
        pred_indel_len = jnp.squeeze(self.indel_len(x))
        pred_log_dfr = jnp.squeeze(self.log_dfr(x))
        # Sequence outputs
        logit_u_id = self.id_(jnp.squeeze(u))
        logit_e_id = self.id_(jnp.squeeze(e))
        return (pred_counts, logit_type), \
               (logit_sub_idx, logit_mm_idx, pred_sub_floats, pred_indel_len, pred_log_dfr), \
               (logit_u_id, logit_e_id)


def general_summary_loss_acc(outputs0, targets0):
    # Unpack tuples
    pred_counts, logit_type = outputs0
    true_counts, true_type = targets0
    # Losses
    counts_loss = optax.l2_loss(pred_counts, true_counts).sum()
    type_loss = op_sce_int(logit_type, true_type).sum()
    # Scores
    counts_score = r_squared(pred_counts, true_counts)
    type_acc = accuracy(logit_type, true_type)
    return (counts_loss, type_loss), (counts_score, type_acc)


def special_summary_loss_acc(outputs1, targets1):
    # Unpack tuples
    logit_sub_idx, logit_mm_idx, pred_sub_floats, pred_indel_len, pred_log_dfr = outputs1
    sub_mask, true_sub_idx, true_mm_idx, true_sub_floats = targets1[0]
    ins_mask, true_ins_len = targets1[1]
    del_mask, true_del_len = targets1[2]
    mix_mask, true_log_dfr = targets1[3]
    # Losses
    sub_idx_loss = (sub_mask * op_sce_int(logit_sub_idx, true_sub_idx)).sum()
    mm_idx_loss = (sub_mask * op_sce_int(logit_mm_idx, true_mm_idx)).sum()
    sub_reg_loss = (sub_mask * optax.l2_loss(pred_sub_floats, true_sub_floats).sum(axis=-1)).sum()
    ins_len_loss = (ins_mask * optax.l2_loss(pred_indel_len, true_ins_len)).sum()
    del_len_loss = (del_mask * optax.l2_loss(pred_indel_len, true_del_len)).sum()
    log_dfr_loss = (mix_mask * optax.l2_loss(pred_log_dfr, true_log_dfr)).sum()
    # Scores
    sub_idx_score = accuracy(logit_sub_idx, true_sub_idx, sub_mask)
    mm_idx_score = accuracy(logit_mm_idx, true_mm_idx, sub_mask)
    sub_reg_score = r_squared(pred_sub_floats, true_sub_floats, sub_mask)
    ins_len_score = r_squared(pred_indel_len, true_ins_len, ins_mask)
    del_len_score = r_squared(pred_indel_len, true_del_len, del_mask)
    log_dfr_score = r_squared(pred_log_dfr, true_log_dfr, mix_mask)
    return (sub_idx_loss, mm_idx_loss, sub_reg_loss, ins_len_loss, del_len_loss, log_dfr_loss), \
           (sub_idx_score, mm_idx_score, sub_reg_score, ins_len_score, del_len_score, log_dfr_score)


def sequence_loss_acc(outputs2, targets2, u_len, e_len):
    logit_u_id, logit_e_id = outputs2
    true_u_id, true_e_id = targets2
    # Make sequence masks
    u_enc_len, e_enc_len = logit_u_id.shape[-2], logit_e_id.shape[-2]
    u_mask = jnp.expand_dims(jnp.arange(u_enc_len) - 1, axis=0).repeat(args.batch_size, axis=0)
    e_mask = jnp.expand_dims(jnp.arange(e_enc_len) - 1, axis=0).repeat(args.batch_size, axis=0)
    u_mask = (u_mask < jnp.expand_dims(u_len, -1)) & (u_mask >= 0)
    e_mask = (e_mask < jnp.expand_dims(e_len, -1)) & (u_mask >= 0)
    u_mask = u_mask.astype(jnp.float32)
    e_mask = e_mask.astype(jnp.float32)
    # Losses
    u_id_loss = (u_mask * op_sce_int(logit_u_id, true_u_id)).sum(axis=-1)
    u_id_loss = (u_id_loss / u_mask.sum(axis=-1)).sum()
    e_id_loss = (e_mask * op_sce_int(logit_e_id, true_e_id)).sum(axis=-1)
    e_id_loss = (e_id_loss / e_mask.sum(axis=-1)).sum()
    # Scores
    u_id_acc = accuracy(logit_u_id, true_u_id, u_mask)
    e_id_acc = accuracy(logit_e_id, true_e_id, e_mask)
    return (u_id_loss, e_id_loss), (u_id_acc, e_id_acc)


def log_info(i, loss, losses, scores):
    logging.info('==========')
    logging.info(f'[Pretraining] Step {i}')
    logging.info('==========')
    logging.info(f'  Total loss: {loss}')
    logging.info(f'    General losses:')
    logging.info(f'      Counts: {losses[0][0]}')
    logging.info(f'      Type: {losses[0][1]}')
    logging.info(f'    Specific losses:')
    logging.info(f'      Sub ID: {losses[1][0]}')
    logging.info(f'      MM ID: {losses[1][1]}')
    logging.info(f'      Sub floats: {losses[1][2]}')
    logging.info(f'      Ins len: {losses[1][3]}')
    logging.info(f'      Del len: {losses[1][4]}')
    logging.info(f'      Log DFR: {losses[1][5]}')
    logging.info(f'    Sequence losses:')
    logging.info(f'      U ID: {losses[2][0]}')
    logging.info(f'      E ID: {losses[2][1]}')
    logging.info(f'    Pair loss: {losses[3]}')
    logging.info(f'')
    logging.info(f'    General scores:')
    logging.info(f'      Counts: {scores[0][0][0:4]}')
    logging.info(f'              {scores[0][0][4:8]}')
    logging.info(f'      Type: {scores[0][1]}')
    logging.info(f'    Specific scores:')
    logging.info(f'      Sub ID: {scores[1][0]}')
    logging.info(f'      MM ID: {scores[1][1]}')
    logging.info(f'      Sub floats: {scores[1][2]}')
    logging.info(f'      Ins len: {scores[1][3]}')
    logging.info(f'      Del len: {scores[1][4]}')
    logging.info(f'      Log DFR: {scores[1][5]}')
    logging.info(f'   Sequence scores:')
    logging.info(f'      U ID: {scores[2][0]}')
    logging.info(f'      E ID: {scores[2][1]}')
    logging.info(f'')


def main(args, edit_args):
    edit_model = EditModel(max_u_len=MAX_POSSIBLE_LEN,
                           max_e_len=MAX_POSSIBLE_LEN,
                           **edit_args,
                           pretraining=True)
    edit_model.dump_model_hyperparams(args.out_path)
    model = PretrainModel(edit_model)
    generator = BatchGenerator(rel_probs=[10, 10, 5, 5, 10, 10, 2, 2],
                               batch_size=args.batch_size)
    dummy_in_batch, *_ = generator()
    dummy_in = tree_map(lambda x: x[0, ...], dummy_in_batch)
    key = PRNGKey(args.seed)
    key, sk = split(key)
    modvars = model.init(sk, *dummy_in, deterministic=True)
    tx = optax.adamw(optax.warmup_exponential_decay_schedule(init_value=0.0,
                                                             peak_value=args.lr,
                                                             warmup_steps=100,
                                                             transition_steps=1,
                                                             decay_rate=args.lr_decay,
                                                             transition_begin=0,
                                                             staircase=False),
                     weight_decay=args.l2_decay)
    ts = TrainState.create(apply_fn=model.apply,
                           params=modvars,
                           tx=tx)
    vmap_apply = vmap(partial(model.apply, deterministic=False, mutable='hetformer'),
                      in_axes=[None, 0, 0, 0, 0, 0])

    @jit
    def train_step(ts: TrainState, rngs, inputs, targets):
        def loss_fn(params):
            outputs, module_vars = vmap_apply(params, *inputs, rngs=rngs)
            gen_loss, gen_score = general_summary_loss_acc(outputs[0], targets[0])
            sp_loss, sp_score = special_summary_loss_acc(outputs[1], targets[1])
            seq_loss, seq_score = sequence_loss_acc(outputs[2], targets[2], inputs[3], inputs[4])
            pair_loss = norm(module_vars['hetformer']['edit_model']['sub_out']['subout_pair'][0],
                             ord=1, axis=(1, 2)).sum()
            u_loss = norm(module_vars['hetformer']['edit_model']['indel_out']['indel_u_gate'][0],
                          ord=1, axis=(1, 2)).sum()
            e_loss = norm(module_vars['hetformer']['edit_model']['indel_out']['indel_e_gate'][0],
                          ord=1, axis=(1, 2)).sum()
            l1_loss = pair_loss + u_loss + e_loss
            total_loss = gen_loss[0] + gen_loss[1] + \
                         sp_loss[0] + sp_loss[1] + sp_loss[2] + sp_loss[3] + sp_loss[4] + sp_loss[5] + \
                         100*seq_loss[0] + 100*seq_loss[1] + \
                         0.001*l1_loss
            return total_loss / args.batch_size, \
                   ((gen_loss, sp_loss, seq_loss, l1_loss), (gen_score, sp_score, seq_score))
        grad_fn = value_and_grad(loss_fn, has_aux=True)
        (loss, (losses, scores)), grads = grad_fn(ts.params)
        return ts.apply_gradients(grads=grads), (loss, (losses, scores))

    q = Queue(maxsize=100)
    workers = [Process(target=_target, args=(generator, q)) for _ in range(args.num_workers)]
    for worker in workers:
        worker.start()

    def sigint_handler(signum, frame):
        for worker in workers:
            os.kill(worker.pid, signal.SIGKILL)
        original_int_handler(signum, frame)

    original_int_handler = signal.signal(signal.SIGINT, sigint_handler)

    sks = split(key, args.num_steps)
    for i in range(1, args.num_steps + 1):
        inputs, targets = q.get()
        ts, (loss, (losses, scores)) = train_step(ts,
                                                  {'dropout': split(sks[i - 1], args.batch_size)},
                                                  inputs,
                                                  targets)
        if i % 100 == 0:
            log_info(i, loss, losses, scores)

        if i % 1000 == 0:
            logging.info('Dumping parameters...')
            params = ts.params['params']
            params = tree_map(lambda x: device_get(x), params)
            with (args.out_path / 'EditModel_params.bin').open('wb+') as f:
                pkl.dump(params, f)

    params = ts.params['params']
    params = tree_map(lambda x: device_get(x), params)
    with (args.out_path / 'EditModel_params.bin').open('wb+') as f:
        pkl.dump(params, f)

    for worker in workers:
        os.kill(worker.pid, signal.SIGKILL)


if __name__ == '__main__':
    set_start_method('spawn')
    parser = ArgumentParser()
    EditModel.add_model_parser_args(parser)
    parser.add_argument('--out_dir', '-o', type=str, default='./runs',
                        help='Where to create/store run logs and output')
    parser.add_argument('--num_steps', '-N', type=int, default=1000,
                        help='Number of SGD iterations to pretrain for')
    parser.add_argument('--batch_size', '-n', type=int, default=256,
                        help='Batch size to use')
    parser.add_argument('--lr', '-lr', type=float, default=0.001,
                        help='Initial learning rate for AdamW')
    parser.add_argument('--lr_decay', '-eta', type=float, default=1.0,
                        help='Learning rate decay per step for AdamW')
    parser.add_argument('--l2_decay', '-l2', type=float, default=1e-9,
                        help='L2 weight decay for AdamW')
    parser.add_argument('--seed', type=int, default=None,
                        help='Seed for reproducibility')
    parser.add_argument('--num_workers', type=int, default=1,
                        help='Batch generating workers')
    args = parser.parse_args()
    out_path = Path(args.out_dir).resolve() / f'0_pretrain_edit_{dt_str()}'
    out_path.mkdir(parents=True, exist_ok=True)
    args.out_path = out_path
    configure_logger(out_path)
    edit_args = EditModel.process_model_args(args)
    args.seed = args.seed if args.seed is not None else random.getrandbits(31)
    logging.info(f'Using random seed {args.seed}')
    main(args, edit_args)
