"""Score a single target cell/seed split with OptiPrime (PREDICT_PE adapted)."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from functools import partial
from pathlib import Path

import jax.numpy as jnp
import numpy as np
import pandas as pd
from jax import jit, vmap
from jax.random import PRNGKey

OP = Path(os.environ["OPTIPRIME_REPO"]).resolve()
sys.path.insert(0, str(OP))

from reaction.models import FlaxRateModel, LinearRateModel, SharedFlaxRateModel
from reaction.rx_dataset import RxDataset
from reaction.rx_graph import read_rxfile
from reaction.rx_model import RxModel
from reaction.rx_module import RxModule
from reaction.utils import get_param_idxs, get_param_sizes, make_loader, prep_loader
from scripts.pe.models import EditModel, PegRNAMLP, SynModel
from scripts.pe.pe_inputs import EDIT_INPUTS, MMR_INPUTS, PE_ON_INPUTS, SYN_INPUTS
from scripts.pe.pe_utils import format_pe_df
from scripts.utils import deterministic_hash

RATE_INPUTS = {
    "pe_on": PE_ON_INPUTS,
    "syn": SYN_INPUTS,
    "muts_off": EDIT_INPUTS,
    "rep_u": EDIT_INPUTS,
    "rep_e": EDIT_INPUTS,
    "mmr": MMR_INPUTS,
}
ALL_INPUTS = PE_ON_INPUTS + SYN_INPUTS + EDIT_INPUTS + MMR_INPUTS
LOGGER = logging.getLogger(__name__)


def preprocess_fn(p: Path, df: pd.DataFrame) -> pd.DataFrame:
    LOGGER.info("Preprocessing %s", p)
    df = format_pe_df(p, df)
    df["time"] = df["time"] - 1
    df["spacer_hash"] = df["spacer"].apply(deterministic_hash)
    df["pegrna_hash"] = df["pegrna"].apply(deterministic_hash)
    df["edit_hash"] = df["min_edit"].apply(deterministic_hash)
    return df


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_csv", required=True)
    parser.add_argument("--output_csv", required=True)
    parser.add_argument("--rx_graph", required=True)
    parser.add_argument("--weight_dirs", nargs="+", required=True)
    parser.add_argument("--batch_size", type=int, default=256)
    args = parser.parse_args()

    out_path = Path(args.output_csv).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(level=logging.INFO, stream=sys.stdout)

    data_path = Path(args.input_csv).resolve()
    key0 = PRNGKey(0)
    rx_graph = read_rxfile(Path(args.rx_graph).resolve())

    dataset = RxDataset.load_dir(
        path=data_path.parent,
        rx_graph=rx_graph,
        rx_inputs=ALL_INPUTS,
        preprocess_fn=preprocess_fn,
    )

    weight_path = Path(args.weight_dirs[0]).resolve()
    with (weight_path / "metadata.json").open() as f:
        metadata = json.load(f)
    hetformer = EditModel(
        **metadata["edit_hparams"],
        max_u_len=dataset.df["full_unedited"].str.len().max(),
        max_e_len=dataset.df["full_edited"].str.len().max(),
    )
    rep_u_model = SharedFlaxRateModel(hetformer, rngs=["dropout"], name="rep_u", out_index=0)
    rep_e_model = SharedFlaxRateModel(hetformer, rngs=["dropout"], name="rep_u", out_index=1)
    muts_model = SharedFlaxRateModel(hetformer, rngs=["dropout"], name="rep_u", out_index=2)
    rep_u_model.init(dataset.get_inputs(EDIT_INPUTS, 0), key=key0)

    rate_models = {
        "pe_on": FlaxRateModel(PegRNAMLP(4, 32), name="pe_on"),
        "syn": FlaxRateModel(SynModel(), name="syn"),
        "mmr": LinearRateModel(name="mmr"),
        "rep_u": rep_u_model,
        "rep_e": rep_e_model,
        "muts_off": muts_model,
    }
    for name, model in rate_models.items():
        model.init(inputs=dataset.get_inputs(RATE_INPUTS[name], 0), key=key0)

    input_idxs = {k: dataset.get_input_idxs(RATE_INPUTS[k]) for k in rate_models}
    rx_module = RxModule(
        rx_graph=rx_graph,
        param_sizes=get_param_sizes(rx_graph, dataset),
        init_name="unedited",
        num_groups=len(dataset.groups),
    )
    model = RxModel(rx_graph=rx_graph, rx_module=rx_module, models=rate_models)
    model.init_rates()
    apply_fn = jit(
        vmap(
            partial(model.full_apply, rngs=None, deterministic=True),
            in_axes=[None, None, 0, 0, 0, 0, 0, 0],
        )
    )

    repeats = {"syn": dataset.df["rtt"].str.len().values}
    loader, num_steps = make_loader(
        rx_dataset=dataset,
        targets=dataset.observed,
        weights=dataset.df["weight"].values,
        batch_size=args.batch_size,
        training=False,
        using_rates=True,
        rate_idxs=get_param_idxs(rx_graph, dataset),
        repeat_lens=repeats,
        group_idxs=dataset.df["group_idx"].to_numpy(dtype=np.uint32),
        times=dataset.df["time"].to_numpy(dtype=np.float32),
    )
    loader = prep_loader(loader)

    full_preds = jnp.zeros((len(args.weight_dirs), len(dataset)))
    batch_size = args.batch_size if num_steps > 1 else len(dataset)
    for w_i, weight_dir in enumerate(args.weight_dirs):
        model.load_full(Path(weight_dir).resolve(), dataset)
        rate_params = model._rate_vars
        model_params = {m.name: m.model_vars for m in model.models.values()}
        preds = jnp.zeros((num_steps, batch_size, 2), dtype=jnp.float32)
        for i in range(num_steps):
            batch = next(loader)
            _, _, _, rate_idxs, frozen_rates, repeat_lens, group_idxs, times, *inputs = batch
            model_inputs = {k: [inputs[j] for j in idxs] for k, idxs in input_idxs.items()}
            batch_preds, _ = apply_fn(
                rate_params, model_params, model_inputs,
                rate_idxs, frozen_rates, repeat_lens, group_idxs, times,
            )
            preds = preds.at[i, :, :].set(batch_preds)
        preds = preds.reshape((num_steps * batch_size, 2))
        preds = preds[: len(dataset), 1]
        full_preds = full_preds.at[w_i, :].set(preds)

    mean_preds = np.asarray(full_preds.mean(axis=0))
    out_df = dataset.df[["observation_id"]].copy() if "observation_id" in dataset.df else pd.DataFrame()
    out_df["optiprime_pred"] = mean_preds
    for i in range(len(args.weight_dirs)):
        out_df[f"optiprime_model_{i}"] = np.asarray(full_preds[i])
    out_df.to_csv(out_path, index=False)
    LOGGER.info("Wrote %s", out_path)


if __name__ == "__main__":
    main()
