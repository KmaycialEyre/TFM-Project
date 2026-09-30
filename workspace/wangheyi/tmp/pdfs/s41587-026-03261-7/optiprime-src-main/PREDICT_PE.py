import argparse
from functools import partial
import json
import logging
from pathlib import Path
from typing import Dict, List

from jax import jit, vmap
import jax.numpy as jnp
from jax.random import PRNGKey
import numpy as np
import pandas as pd
from tqdm import tqdm

from reaction.rx_dataset import RxDataset
from reaction.rx_graph import read_rxfile
from reaction.rx_model import RxModel
from reaction.rx_module import RxModule
from reaction.models import FlaxRateModel, LinearRateModel, SharedFlaxRateModel
from reaction.utils import configure_logger, dt_str, \
    get_param_idxs, get_param_sizes, make_loader, prep_loader

from scripts.utils import deterministic_hash
from scripts.pe.models import EditModel, PegRNAMLP, SynModel
from scripts.pe.pe_datasets import process_fname
from scripts.pe.pe_inputs import PE_ON_INPUTS, SYN_INPUTS, \
                                 EDIT_INPUTS, MMR_INPUTS
from scripts.pe.pe_utils import format_pe_df

RATE_INPUTS = {'pe_on': PE_ON_INPUTS,
               'syn': SYN_INPUTS,
               'muts_off': EDIT_INPUTS,
               'rep_u': EDIT_INPUTS,
               'rep_e': EDIT_INPUTS,
               'mmr': MMR_INPUTS}
ALL_INPUTS = PE_ON_INPUTS + SYN_INPUTS + EDIT_INPUTS + MMR_INPUTS


def preprocess_fn(p: Path, df: pd.DataFrame) -> pd.DataFrame:
    logging.info(f'Preprocessing {p} for evalulation')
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


def init_loader(ds, batch_size, rx_graph):
    repeats = {'syn': ds.df['rtt'].str.len().values}
    loader, steps = make_loader(
        rx_dataset=ds,
        targets=ds.observed,
        weights=ds.df['weight'].values,
        batch_size=batch_size,
        training=False,
        using_rates=True,
        rate_idxs=get_param_idxs(rx_graph, ds),
        repeat_lens=repeats,
        group_idxs=ds.df['group_idx'].to_numpy(dtype=np.uint32),
        times=ds.df['time'].to_numpy(dtype=np.float32))
    loader = prep_loader(loader)
    return loader, steps


def main(args):
    data_path = Path(args.data_dir).resolve()
    out_path = data_path / f'predictions_{dt_str()}'
    configure_logger(out_path)
    key0 = PRNGKey(0)
    rx_graph = read_rxfile(Path(args.rx_graph).resolve())
    dataset = RxDataset.load_dir(path=data_path,
                                 rx_graph=rx_graph,
                                 rx_inputs=ALL_INPUTS,
                                 preprocess_fn=preprocess_fn)
    # Initialize HetFormer
    weight_dir = args.weight_dirs[0]
    weight_path = Path(weight_dir).resolve()
    with (weight_path / 'metadata.json').open('r') as f:
        metadata = json.load(f)
    hetformer = EditModel(**metadata['edit_hparams'],
                          max_u_len=dataset.df['full_unedited'].str.len().max(),
                          max_e_len=dataset.df['full_edited'].str.len().max())
    rep_u_model = SharedFlaxRateModel(hetformer, rngs=['dropout'], name='rep_u', out_index=0)
    rep_e_model = SharedFlaxRateModel(hetformer, rngs=['dropout'], name='rep_u', out_index=1)
    muts_model = SharedFlaxRateModel(hetformer, rngs=['dropout'], name='rep_u', out_index=2)
    rep_u_model.init(dataset.get_inputs(EDIT_INPUTS, 0), key=key0)
    # Set up rate models
    rate_models: Dict[str, FlaxRateModel] = {'pe_on': FlaxRateModel(PegRNAMLP(4, 32), name='pe_on'),
                                             'syn': FlaxRateModel(SynModel(), name='syn'),
                                             'mmr': LinearRateModel(name='mmr'),
                                             'rep_u': rep_u_model,
                                             'rep_e': rep_e_model,
                                             'muts_off': muts_model}
    for k, rate_model in rate_models.items():
        rate_model.init(inputs=dataset.get_inputs(RATE_INPUTS[k], 0), key=key0)
    input_idxs: Dict[str, List[int]] = {k: dataset.get_input_idxs(RATE_INPUTS[k])
                                        for k in rate_models}
    # Set up full rate model
    rx_module = RxModule(rx_graph=rx_graph,
                         param_sizes=get_param_sizes(rx_graph, dataset),
                         init_name='unedited',
                         num_groups=len(dataset.groups))
    model = RxModel(rx_graph=rx_graph,
                    rx_module=rx_module,
                    models=rate_models)
    model.init_rates()
    apply_fn = jit(vmap(partial(model.full_apply, rngs=None, deterministic=True),
                        in_axes=[None, None, 0, 0, 0, 0, 0, 0]))
    # Make loader
    loader, num_steps = init_loader(dataset, args.batch_size, rx_graph)
    # Predictions!
    full_preds = jnp.zeros((len(args.weight_dirs), len(dataset)))
    full_gmats = jnp.zeros((len(args.weight_dirs), len(dataset), 55, 55))
    batch_size = args.batch_size if num_steps > 1 else len(dataset)
    for w_i, weight_dir in enumerate(args.weight_dirs):
        model.load_full(Path(weight_dir).resolve(), dataset)
        rate_params = model._rate_vars
        model_params = {model.name: model.model_vars for model in model.models.values()}
        preds = jnp.zeros((num_steps, batch_size, 2), dtype=jnp.float32)
        gmats = jnp.zeros((num_steps, batch_size, 55, 55), dtype=jnp.float32)
        for i in tqdm(range(num_steps)):
            batch = next(loader)
            _, _, _, rate_idxs, frozen_rates, repeat_lens, group_idxs, times, *inputs = batch
            model_inputs = {}
            for rate_name, idxs in input_idxs.items():
                model_inputs[rate_name] = [inputs[i] for i in idxs]
            batch_preds, modvars = apply_fn(rate_params, model_params, model_inputs,
                                            rate_idxs, frozen_rates, repeat_lens, group_idxs, times)
            preds = preds.at[i, :, :].set(batch_preds)
            gmats = gmats.at[i, :, :, :].set(modvars['intermediates']['g'][0])
        preds = preds.reshape((num_steps * batch_size, 2))
        gmats = gmats.reshape((num_steps * batch_size, 55, 55))
        preds = preds[:len(dataset), 1]
        gmats = gmats[:len(dataset), :, :]
        full_preds = full_preds.at[w_i, :].set(preds)
        full_gmats = full_gmats.at[w_i, :, :].set(gmats)
    mean_preds = full_preds.mean(axis=0)
    df = pd.DataFrame({f'model_{i}': full_preds[i, :] for i in range(len(args.weight_dirs))})
    df['mean_pred'] = mean_preds
    df.to_csv(out_path / 'predictions.csv')
    dataset.df.to_csv(out_path / 'joined_df.csv')
    np.save(out_path / 'gmats.npy', full_gmats)
    return out_path


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--data_dir', '-dd', required=True, type=str,
                        help='Directory with test set data files')
    parser.add_argument('--rx_graph', '-rx', required=True, type=str,
                        help='Path to RX file')
    parser.add_argument('--weight_dirs', action='extend', nargs='+', type=str, required=True,
                        help='Weight directory(s) to use. Compatible with globbing.')
    parser.add_argument('--batch_size', '-n', type=int, default=256,
                        help='Batch size to use')
    args = parser.parse_args()
    main(args)
