import argparse
from functools import partial
import logging
from pathlib import Path
import tempfile
from typing import Dict, List

from jax import jit, vmap
import jax.numpy as jnp
from jax.random import PRNGKey
import numpy as np
import pandas as pd
from scipy.optimize import minimize_scalar

from reaction.rx_dataset import RxDataset
from reaction.rx_graph import read_rxfile
from reaction.rx_module import RxModule
from reaction.rx_model import RxModel
from reaction.models import FlaxRateModel
from reaction.utils import configure_logger, dt_str, \
    get_param_idxs, get_param_sizes, make_loader, prep_loader

from scripts.utils import deterministic_hash
from scripts.pe.models import PegRNAMLP, SynModel
from scripts.tpe.tpe_inputs import PE_ON_INPUTS, SYN_INPUTS
from scripts.tpe.tpe_utils import format_tpe_df

RATE_INPUTS = {'pe_on': PE_ON_INPUTS,
               'syn': SYN_INPUTS}
ALL_INPUTS = PE_ON_INPUTS + SYN_INPUTS


def preprocess_fn(p: Path, df: pd.DataFrame) -> pd.DataFrame:
    logging.info(f'Preprocessing {p}...')
    df['group'] = 'Liu_HEK293T'
    df = format_tpe_df(p, df)
    df['spacer_hash'] = df['spacer'].apply(deterministic_hash)
    df['pegrna_hash'] = df['pegrna'].apply(deterministic_hash)
    df['motif'] = 'none'
    return df


def init_loader(ds, batch_size, rx_graph, time):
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
        times=np.full(len(ds), time, dtype=np.float32))
    loader = prep_loader(loader)
    return loader, steps


def main(args):
    # Check that batch_path exists
    batch_path = Path(args.batch_file).resolve()
    assert batch_path.is_file(), f'File not found: {args.batch_file}'
    out_path = batch_path.parent / f'predictions_{dt_str()}'
    configure_logger(out_path)
    key0 = PRNGKey(0)
    rx_graph = read_rxfile(Path(args.rx_graph).resolve())
    # Set up temp dir for making RxDataset
    temp_dir = tempfile.TemporaryDirectory()
    temp_path = Path(temp_dir.name).resolve()
    (temp_path / 'batch.csv').symlink_to(batch_path)
    # Initialize dataset
    dataset = RxDataset.load_dir(path=temp_path,
                                 rx_graph=rx_graph,
                                 rx_inputs=ALL_INPUTS,
                                 preprocess_fn=preprocess_fn)
    # Set up rate models
    rate_models: Dict[str, FlaxRateModel] = {'pe_on': FlaxRateModel(PegRNAMLP(4, 32), name='pe_on'),
                                             'syn': FlaxRateModel(SynModel(), name='syn')}
    for k, rate_model in rate_models.items():
        rate_model.init(inputs=dataset.get_inputs(RATE_INPUTS[k], 0), key=key0)
    input_idxs: Dict[str, List[int]] = {k: dataset.get_input_idxs(RATE_INPUTS[k])
                                        for k in rate_models}
    # Set up full rate model
    rx_module = RxModule(rx_graph=rx_graph,
                         param_sizes=get_param_sizes(rx_graph, dataset),
                         init_name='unedited',
                         num_groups=1)
    model = RxModel(rx_graph=rx_graph,
                    rx_module=rx_module,
                    models=rate_models)
    model.init_rates()
    apply_fn = jit(vmap(partial(model.full_apply, rngs=None, deterministic=True),
                        in_axes=[None, None, 0, 0, 0, 0, 0, 0]))

    logging.getLogger().setLevel(logging.WARNING)

    def get_predictions(time):
        nonlocal model
        loader, num_steps = init_loader(dataset, args.batch_size, rx_graph, time)
        full_preds = jnp.zeros((len(args.weight_dirs), len(dataset)))
        for w_i, weight_dir in enumerate(args.weight_dirs):
            model.load_full(Path(weight_dir).resolve(), dataset)
            rate_params = model._rate_vars
            model_params = {model.name: model.model_vars for model in model.models.values()}
            preds = jnp.zeros((num_steps, args.batch_size, 2), dtype=jnp.float32)
            for i in range(num_steps):
                batch = next(loader)
                _, _, _, rate_idxs, frozen_rates, repeat_lens, group_idxs, times, *inputs = batch
                model_inputs = {}
                for rate_name, idxs in input_idxs.items():
                    model_inputs[rate_name] = [inputs[i] for i in idxs]
                batch_preds, modvars = apply_fn(rate_params, model_params, model_inputs,
                                                rate_idxs, frozen_rates, repeat_lens, group_idxs, times)
                preds = preds.at[i, :, :].set(batch_preds)
            preds = preds.reshape((num_steps * args.batch_size, 2))
            preds = preds[:len(dataset), 1]
            full_preds = full_preds.at[w_i, :].set(preds)
        mean_preds = full_preds.mean(axis=0)
        return full_preds, mean_preds

    def opt_fn(time):
        full_preds, mean_preds = get_predictions(time)
        return 1 / (mean_preds.var() + 1e-8)

    res = minimize_scalar(opt_fn, bounds=(0.5, 10), method='bounded')
    print(f'Optimal time: {res.x}')
    full_preds, mean_preds = get_predictions(res.x)

    df = pd.DataFrame({f'model_{i}': full_preds[i, :] for i in range(len(args.weight_dirs))})
    df['mean_pred'] = mean_preds
    df.to_csv(out_path / 'predictions.csv')
    dataset.df.to_csv(out_path / 'joined_df.csv')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--batch_file', '-bf', required=True, type=str,
                        help='Batch file to make predictions for')
    parser.add_argument('--rx_graph', '-rx', required=True, type=str,
                        help='Path to RX file')
    parser.add_argument('--weight_dirs', action='extend', nargs='+', type=str, required=True,
                        help='Weight directory(s) to use. Compatible with globbing.')
    parser.add_argument('--batch_size', '-n', type=int, default=256,
                        help='Batch size to use')
    args = parser.parse_args()
    main(args)
