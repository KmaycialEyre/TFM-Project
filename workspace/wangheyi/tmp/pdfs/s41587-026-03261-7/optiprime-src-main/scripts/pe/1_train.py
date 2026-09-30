import argparse
import json
import logging
from pathlib import Path
import pickle as pkl
from typing import Dict, List

from flax.core.frozen_dict import freeze as fd_freeze, unfreeze as fd_unfreeze
from jax.random import split
import numpy as np
import pandas as pd

from reaction.arguments import add_model_train_args, process_model_train_args
from reaction.rx_dataset import RxDataset
from reaction.rx_model import RxModel
from reaction.rx_module import RxModule
from reaction.models import FlaxRateModel, LinearRateModel, SharedFlaxRateModel
from reaction.utils import get_param_idxs, get_param_sizes, make_loader, prep_loader

from scripts.utils import deterministic_hash

from models import EditModel, PegRNAMLP, SynModel
from pe_datasets import process_fname
from pe_inputs import PE_ON_INPUTS, SYN_INPUTS, \
                      EDIT_INPUTS, MMR_INPUTS
from pe_utils import format_pe_df

RATE_INPUTS = {'pe_on': PE_ON_INPUTS,
               'syn': SYN_INPUTS,
               'muts_off': EDIT_INPUTS,
               'rep_u': EDIT_INPUTS,
               'rep_e': EDIT_INPUTS,
               'mmr': MMR_INPUTS}
ALL_INPUTS = PE_ON_INPUTS + SYN_INPUTS + EDIT_INPUTS + MMR_INPUTS


def preprocess_fn(p: Path, df: pd.DataFrame) -> pd.DataFrame:
    logging.info(f'Preprocessing {p} for MMR training')
    name_parts = p.stem.split('_')
    lab_name, cell_type = name_parts[0], name_parts[1]
    df['group'] = f'{lab_name}_{cell_type}'
    process_fname(p, df)
    df = format_pe_df(p, df)
    df['time'] = df['time'] - 1  # Approx. time for DNA to express protein
    df['spacer_hash'] = df['spacer'].apply(deterministic_hash)
    df['pegrna_hash'] = df['pegrna'].apply(deterministic_hash)
    df['edit_hash'] = df['min_edit'].apply(deterministic_hash)
    return df


def make_loaders(train_ds, val_ds, batch_size, rx_graph):
    train_repeats = {'syn': train_ds.df['rtt'].str.len().values}
    train_loader, train_steps = make_loader(
        rx_dataset=train_ds,
        targets=train_ds.observed,
        weights=train_ds.df['weight'].values,
        batch_size=batch_size,
        training=True,
        using_rates=True,
        rate_idxs=get_param_idxs(rx_graph, train_ds),
        repeat_lens=train_repeats,
        group_idxs=train_ds.df['group_idx'].to_numpy(dtype=np.uint32),
        times=train_ds.df['time'].to_numpy(dtype=np.float32))
    train_loader = prep_loader(train_loader)
    if val_ds is None:
        return (train_loader, train_steps), (None, None)
    val_repeats = {'syn': val_ds.df['rtt'].str.len().values}
    val_loader, val_steps = make_loader(
        rx_dataset=val_ds,
        targets=val_ds.observed,
        weights=val_ds.df['weight'].values,
        batch_size=batch_size,
        training=False,
        using_rates=True,
        rate_idxs=get_param_idxs(rx_graph, val_ds),
        repeat_lens=val_repeats,
        group_idxs=val_ds.df['group_idx'].to_numpy(dtype=np.uint32),
        times=val_ds.df['time'].to_numpy(dtype=np.float32))
    val_loader = prep_loader(val_loader)
    return (train_loader, train_steps), (val_loader, val_steps)


def main(args, train_args, edit_args):
    key = train_args.rng_key
    dataset = RxDataset.load_dir(path=train_args.data_path,
                                 rx_graph=train_args.rx_graph,
                                 rx_inputs=ALL_INPUTS,
                                 preprocess_fn=preprocess_fn)
    train_ds, val_ds = dataset.split_preset(train_args.val_split)
    if args.train_frac != 1.0:
        assert 0 < args.train_frac < 1, 'Invalid train_frac (must be between 0 and 1)'
        key, sk = split(key)
        train_ds, _ = train_ds.split_random(1 - args.train_frac, key=sk)
    # Set up rate models
    rate_models: Dict[str, FlaxRateModel] = {'pe_on': FlaxRateModel(PegRNAMLP(4, 32), name='pe_on'),
                                             'syn': FlaxRateModel(SynModel(), name='syn'),
                                             'mmr': LinearRateModel(name='mmr')}
    for k, rate_model in rate_models.items():
        key, sk = split(key)
        rate_model.init(inputs=dataset.get_inputs(RATE_INPUTS[k], 0), key=sk)
    input_idxs: Dict[str, List[int]] = {k: dataset.get_input_idxs(RATE_INPUTS[k])
                                        for k in rate_models}
    # Set up edit model
    key, sk = split(key)
    # If a pretraining dir was specified, load the weights. Otherwise random initialize
    if args.edit_pretrain_dir is None:
        edit_model = EditModel(**edit_args,
                               max_u_len=dataset.df['full_unedited'].str.len().max(),
                               max_e_len=dataset.df['full_edited'].str.len().max())
        rep_u_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=0)
        rep_e_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=1)
        muts_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=2)
        rep_u_model.init(dataset.get_inputs(EDIT_INPUTS, 0), key=sk)
        edit_hparams = edit_args
    else:
        edit_path = Path(args.edit_pretrain_dir).resolve()
        assert (edit_path / 'EditModel_hparams.json').is_file(), 'Missing hparams for EditModel'
        assert (edit_path / 'EditModel_params.bin').is_file(), 'Missing params for EditModel'
        with (edit_path / 'EditModel_hparams.json').open('rb') as f:
            edit_hparams = json.load(f)
        edit_model = EditModel(**edit_hparams,
                               max_u_len=dataset.df['full_unedited'].str.len().max(),
                               max_e_len=dataset.df['full_edited'].str.len().max())
        rep_u_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=0)
        rep_e_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=1)
        muts_model = SharedFlaxRateModel(edit_model, rngs=['dropout'], name='rep_u', out_index=2)
        with (edit_path / 'EditModel_params.bin').open('rb') as f:
            params = pkl.load(f)
        rep_u_model.init(dataset.get_inputs(EDIT_INPUTS, 0), key=sk)
        modvars = fd_unfreeze(rep_u_model.model_vars)
        out_norm_params = modvars['params']['out_norm']
        out_dense_params = modvars['params']['out_dense']  # Different num. inputs from pretraining
        out_params = modvars['params']['out']  # Different num. outputs from pretraining
        modvars['params'] = fd_unfreeze(params['edit_model'])
        modvars['params']['out_norm'] = out_norm_params
        modvars['params']['out_dense'] = out_dense_params
        modvars['params']['out'] = out_params
        rep_u_model.model_vars = fd_freeze(modvars)
    # Dump metadata
    with (train_args.out_path / 'metadata.json').open('w+') as f:
        metadata = {'edit_hparams': edit_hparams}
        json.dump(metadata, f)
    # Set rate models and inputs
    rate_models['rep_u'] = rep_u_model
    rate_models['rep_e'] = rep_e_model
    rate_models['muts_off'] = muts_model
    input_idxs['rep_u'] = input_idxs['rep_e'] = input_idxs['muts_off'] = \
            dataset.get_input_idxs(RATE_INPUTS['rep_u'])
    rx_module = RxModule(rx_graph=train_args.rx_graph,
                         param_sizes=get_param_sizes(train_args.rx_graph, dataset),
                         init_name='unedited',
                         num_groups=len(dataset.groups))
    model = RxModel(rx_graph=train_args.rx_graph,
                    rx_module=rx_module,
                    models=rate_models)
    model.init_rates()
    # If previous run was specified, load rates/weights from there
    if train_args.run_path is not None:
        model.load_full(train_args.run_path, dataset)
    # Make train/val loaders and train!
    (train_loader, train_steps), (val_loader, val_steps) = make_loaders(train_ds,
                                                                        val_ds,
                                                                        train_args.batch_size,
                                                                        train_args.rx_graph)
    init_mask = {'rates': False,
                 'models': False}
    # Only expand init_mask as necessary
    if train_args.run_path is not None:  # From 1_train_easy
        rate_params = {'pe_on': True, 'pe_off': True,
                       'syn': True, 'u_fen1': True,
                       'rep_u': False, 'rep_e': False, 'mmr': False,
                       'muts_on': False, 'muts_off': False}
        factors = {}
        for k, v in rate_params.items():
            factors[f'{k}_factor'] = v
        rate_params.update(factors)
        init_mask['rates'] = {'params': rate_params}
        init_mask['models'] = {k.name: True for k in model.models.values()}
        init_mask['models']['rep_u'] = False
        init_mask['models']['mmr'] = False
    if args.edit_pretrain_dir is not None:
        if not isinstance(init_mask['models'], dict):
            init_mask['models'] = {k.name: False for k in model.models.values()}
        edit_params = model.models['rep_u'].model_vars['params']
        init_mask['models']['rep_u'] = {'params': {p: True for p in edit_params},
                                        'hetformer': False}
        init_mask['models']['rep_u']['params']['indel_out'] = False
        init_mask['models']['rep_u']['params']['sub_out'] = False
        init_mask['models']['rep_u']['params']['out_norm'] = False
        init_mask['models']['rep_u']['params']['out_dense'] = False
        init_mask['models']['rep_u']['params']['out'] = False

    model.train(out_path=train_args.out_path,
                input_idxs=input_idxs,
                train_loader=train_loader,
                train_steps=train_steps,
                val_loader=val_loader,
                val_steps=val_steps,
                # Optimizer hyperparameters
                num_warmup=train_args.num_warmup,
                num_epochs=train_args.num_epochs,
                batch_size=train_args.batch_size,
                lr=train_args.lr,
                lr_decay=train_args.lr_decay,
                # Regularization hyperparameters
                l1_decay=train_args.l1_decay,
                l2_decay=train_args.l2_decay,
                init_decay=train_args.init_decay,
                init_mask=fd_freeze(init_mask),
                key=key)
    # Save models
    model.dump_rates(train_args.out_path, dataset)
    for k, rate_model in rate_models.items():
        rate_model.dump(train_args.out_path)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    add_model_train_args(parser)
    parser.add_argument('--edit_pretrain_dir', '-eptd', type=str, default=None,
                        help='Pretraining run to use for EditModel')
    parser.add_argument('--train_frac', '-f', type=float, default=1.0,
                        help='Fraction of training data to use')
    EditModel.add_model_parser_args(parser)
    args = parser.parse_args()
    edit_args = EditModel.process_model_args(args)
    train_args = process_model_train_args(args)
    main(args, train_args, edit_args)
