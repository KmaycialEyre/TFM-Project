"""Run released OptiPrime weights and save compact per-process pseudorates."""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
from jax import device_get, jit, vmap
from jax.random import PRNGKey
from numerics import stabilize_probabilities
from rate_layout import build_rate_layout, extract_named_rates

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


def preprocess_fn(path: Path, frame: pd.DataFrame) -> pd.DataFrame:
    LOGGER.info("Preprocessing %s", path)
    frame = format_pe_df(path, frame)
    frame["time"] = frame["time"] - 1
    frame["spacer_hash"] = frame["spacer"].apply(deterministic_hash)
    frame["pegrna_hash"] = frame["pegrna"].apply(deterministic_hash)
    frame["edit_hash"] = frame["min_edit"].apply(deterministic_hash)
    return frame


def make_eval_loader(dataset: RxDataset, graph: object, batch_size: int):
    repeats = {"syn": dataset.df["rtt"].str.len().values}
    loader, steps = make_loader(
        rx_dataset=dataset,
        targets=dataset.observed,
        weights=dataset.df["weight"].values,
        batch_size=batch_size,
        training=False,
        using_rates=True,
        rate_idxs=get_param_idxs(graph, dataset),
        repeat_lens=repeats,
        group_idxs=dataset.df["group_idx"].to_numpy(dtype=np.uint32),
        times=dataset.df["time"].to_numpy(dtype=np.float32),
    )
    return prep_loader(loader), steps


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--input_csv", required=True)
    parser.add_argument("--output_csv", required=True)
    parser.add_argument("--rx_graph", required=True)
    parser.add_argument("--weight_dirs", nargs="+", required=True)
    parser.add_argument("--batch_size", type=int, default=256)
    parser.add_argument("--prediction_boundary_tolerance", type=float, default=1.0e-5)
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, stream=sys.stdout)
    input_path = Path(args.input_csv).resolve()
    output_path = Path(args.output_csv).resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)

    key0 = PRNGKey(0)
    graph = read_rxfile(Path(args.rx_graph).resolve())
    rate_layout = build_rate_layout(graph)
    dataset = RxDataset.load_dir(
        path=input_path.parent,
        rx_graph=graph,
        rx_inputs=ALL_INPUTS,
        preprocess_fn=preprocess_fn,
    )
    if "observation_id" not in dataset.df:
        raise ValueError("OptiPrime input is missing observation_id")
    if dataset.df.observation_id.duplicated().any():
        raise ValueError("OptiPrime input contains duplicate observation IDs")

    first_weight = Path(args.weight_dirs[0]).resolve()
    with (first_weight / "metadata.json").open() as handle:
        metadata = json.load(handle)
    edit_model = EditModel(
        **metadata["edit_hparams"],
        max_u_len=dataset.df["full_unedited"].str.len().max(),
        max_e_len=dataset.df["full_edited"].str.len().max(),
    )
    rep_u_model = SharedFlaxRateModel(edit_model, rngs=["dropout"], name="rep_u", out_index=0)
    rep_e_model = SharedFlaxRateModel(edit_model, rngs=["dropout"], name="rep_u", out_index=1)
    muts_model = SharedFlaxRateModel(edit_model, rngs=["dropout"], name="rep_u", out_index=2)
    rep_u_model.init(dataset.get_inputs(EDIT_INPUTS, 0), key=key0)

    rate_models = {
        "pe_on": FlaxRateModel(PegRNAMLP(4, 32), name="pe_on"),
        "syn": FlaxRateModel(SynModel(), name="syn"),
        "mmr": LinearRateModel(name="mmr"),
        "rep_u": rep_u_model,
        "rep_e": rep_e_model,
        "muts_off": muts_model,
    }
    for name, model_part in rate_models.items():
        model_part.init(inputs=dataset.get_inputs(RATE_INPUTS[name], 0), key=key0)
    input_indices = {name: dataset.get_input_idxs(RATE_INPUTS[name]) for name in rate_models}
    module = RxModule(
        rx_graph=graph,
        param_sizes=get_param_sizes(graph, dataset),
        init_name="unedited",
        num_groups=len(dataset.groups),
    )
    model = RxModel(rx_graph=graph, rx_module=module, models=rate_models)
    model.init_rates()
    apply_fn = jit(
        vmap(
            partial(model.full_apply, rngs=None, deterministic=True),
            in_axes=[None, None, 0, 0, 0, 0, 0, 0],
        )
    )

    model_labels = [Path(path).resolve().name for path in args.weight_dirs]
    if len(model_labels) != len(set(model_labels)):
        raise ValueError(f"weight directory names are not unique: {model_labels}")

    output_frames: list[pd.DataFrame] = []
    for model_label, weight_dir in zip(model_labels, args.weight_dirs):
        LOGGER.info("Scoring released weight %s", model_label)
        model.load_full(Path(weight_dir).resolve(), dataset)
        rate_parameters = model._rate_vars
        model_parameters = {
            model_part.name: model_part.model_vars for model_part in model.models.values()
        }
        loader, steps = make_eval_loader(dataset, graph, args.batch_size)
        prediction_batches: list[np.ndarray] = []
        rate_batches: dict[str, list[np.ndarray]] = {location.name: [] for location in rate_layout}
        for _ in range(steps):
            batch = next(loader)
            (
                _,
                _,
                _,
                rate_indices,
                frozen_rates,
                repeat_lengths,
                group_indices,
                times,
                *inputs,
            ) = batch
            model_inputs = {
                name: [inputs[index] for index in indices]
                for name, indices in input_indices.items()
            }
            batch_predictions, module_variables = apply_fn(
                rate_parameters,
                model_parameters,
                model_inputs,
                rate_indices,
                frozen_rates,
                repeat_lengths,
                group_indices,
                times,
            )
            prediction_batches.append(np.asarray(device_get(batch_predictions))[:, 1])
            matrices = np.asarray(device_get(module_variables["intermediates"]["g"][0]))
            repeated = {
                name: np.asarray(device_get(values)) for name, values in repeat_lengths.items()
            }
            extracted = extract_named_rates(matrices, repeated, rate_layout)
            for name, values in extracted.items():
                rate_batches[name].append(values)

        count = len(dataset)
        frame = dataset.df[["observation_id"]].copy()
        frame["model"] = model_label
        frame["optiprime_pred"] = np.concatenate(prediction_batches)[:count]
        for name, batches in rate_batches.items():
            frame[f"rate_{name}"] = np.concatenate(batches)[:count]
        output_frames.append(frame)

    output = pd.concat(output_frames, ignore_index=True)
    expected_rows = len(dataset) * len(args.weight_dirs)
    rate_columns = [f"rate_{location.name}" for location in rate_layout]
    if len(output) != expected_rows:
        raise ValueError(f"expected {expected_rows} output rows, got {len(output)}")
    if output.duplicated(["observation_id", "model"]).any():
        raise ValueError("duplicate observation/model output rows")
    raw_predictions = output.optiprime_pred.to_numpy(copy=True)
    stable_predictions, boundary_report = stabilize_probabilities(
        raw_predictions,
        args.prediction_boundary_tolerance,
    )
    output["optiprime_pred_raw"] = raw_predictions
    output["optiprime_pred_was_clipped"] = raw_predictions != stable_predictions
    output["optiprime_pred"] = stable_predictions
    LOGGER.info("Prediction boundary validation: %s", json.dumps(boundary_report, sort_keys=True))
    if output[rate_columns].isna().any().any() or output[rate_columns].le(0).any().any():
        raise ValueError("extracted OptiPrime pseudorates must be finite and positive")

    temporary = output_path.with_suffix(output_path.suffix + ".tmp")
    output.to_csv(temporary, index=False)
    temporary.replace(output_path)
    LOGGER.info(
        "Wrote %s rows=%d observations=%d rates=%s",
        output_path,
        len(output),
        len(dataset),
        [location.name for location in rate_layout],
    )


if __name__ == "__main__":
    main()
