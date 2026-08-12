"""Batched TabPFN v3 regression over independent context/query pairs.

The sklearn estimator accepts one fitted context at a time.  TabPFN's
underlying transformer nevertheless has a dataset batch dimension.  This
module performs the official preprocessing independently for every context,
then stacks shape-compatible preprocessed datasets for one model forward.

Nothing from the neighboring PolicyContext or IMGPFM repositories is imported
at runtime.  Their task-batching implementations were used only as references.
"""

from __future__ import annotations

import dataclasses
import time
from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import version
from typing import Any

import numpy as np
import torch

from .tabpfn3 import TabPFN3Regressor


@dataclass(frozen=True)
class PairBatchPrediction:
    predictions: np.ndarray
    preprocessing_seconds: float
    forward_seconds: float
    requested_batch_size: int
    model_forward_count: int
    tabpfn_version: str


class TabPFN3ContextBatchRegressor(TabPFN3Regressor):
    """TabPFN v3 wrapper whose batch axis represents independent datasets."""

    def predict_pairs(
        self,
        context_features: Sequence[np.ndarray],
        context_labels: Sequence[np.ndarray],
        query_features: np.ndarray,
        *,
        model_seeds: Sequence[int] | None = None,
    ) -> PairBatchPrediction:
        contexts, labels, queries, seeds = _validate_pair_batch(
            context_features,
            context_labels,
            query_features,
            context_budget=int(self.context_budget),
            default_seed=int(self.estimator.random_state),
            model_seeds=model_seeds,
        )
        predictions = np.empty(len(contexts), dtype=np.float32)
        active: list[int] = []
        for position, target in enumerate(labels):
            unique = np.unique(target)
            if len(unique) == 1:
                predictions[position] = float(unique[0])
            else:
                active.append(position)

        preprocessing_seconds = 0.0
        forward_seconds = 0.0
        model_forward_count = 0
        if active:
            result, preprocessing_seconds, forward_seconds, model_forward_count = (
                _predict_regression_context_group_direct(
                    self.estimator,
                    contexts=[contexts[position] for position in active],
                    targets=[labels[position] for position in active],
                    queries=queries[active],
                    seeds=[seeds[position] for position in active],
                )
            )
            predictions[np.asarray(active, dtype=np.int64)] = result

        if not np.isfinite(predictions).all():
            raise FloatingPointError("batched TabPFN returned non-finite predictions")
        return PairBatchPrediction(
            predictions=predictions,
            preprocessing_seconds=float(preprocessing_seconds),
            forward_seconds=float(forward_seconds),
            requested_batch_size=len(contexts),
            model_forward_count=int(model_forward_count),
            tabpfn_version=version("tabpfn"),
        )


def _validate_pair_batch(
    context_features: Sequence[np.ndarray],
    context_labels: Sequence[np.ndarray],
    query_features: np.ndarray,
    *,
    context_budget: int,
    default_seed: int,
    model_seeds: Sequence[int] | None,
) -> tuple[list[np.ndarray], list[np.ndarray], np.ndarray, list[int]]:
    contexts = [np.asarray(value, dtype=np.float32) for value in context_features]
    labels = [np.asarray(value, dtype=np.float32).reshape(-1) for value in context_labels]
    queries = np.asarray(query_features, dtype=np.float32)
    if not contexts or len(contexts) != len(labels):
        raise ValueError("context feature and label batches must be non-empty and aligned")
    if queries.ndim == 1:
        queries = queries.reshape(1, -1)
    if queries.ndim != 2 or len(queries) != len(contexts):
        raise ValueError("one query row is required for every context")
    feature_width = int(queries.shape[1])
    for position, (features, target) in enumerate(zip(contexts, labels, strict=True)):
        if features.shape != (int(context_budget), feature_width):
            raise ValueError(
                f"context {position} must have shape ({context_budget}, {feature_width}), "
                f"found {features.shape}"
            )
        if target.shape != (int(context_budget),):
            raise ValueError(
                f"context labels {position} must have shape ({context_budget},), "
                f"found {target.shape}"
            )
        if not np.isfinite(features).all() or not np.isfinite(target).all():
            raise ValueError(f"context {position} contains non-finite values")
    if not np.isfinite(queries).all():
        raise ValueError("query batch contains non-finite values")
    seeds = (
        [int(default_seed)] * len(contexts)
        if model_seeds is None
        else [int(value) for value in model_seeds]
    )
    if len(seeds) != len(contexts):
        raise ValueError("model seed batch does not align with context/query pairs")
    return contexts, labels, queries, seeds


def _predict_regression_context_group_direct(
    model: Any,
    *,
    contexts: list[np.ndarray],
    targets: list[np.ndarray],
    queries: np.ndarray,
    seeds: list[int],
) -> tuple[np.ndarray, float, float, int]:
    """Preprocess each task independently and fuse only the transformer call."""

    from tabpfn.architectures.shared.bar_distribution import FullSupportBarDistribution
    from tabpfn.constants import DEFAULT_SAVE_PEAK_MEMORY_FACTOR
    from tabpfn.inference import _maybe_run_gpu_preprocessing
    from tabpfn.preprocessing.clean import fix_dtypes, process_text_na_dataframe
    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.preprocessing.ensemble import (
        FeatureSubsamplingMethod,
        TabPFNEnsemblePreprocessor,
    )
    from tabpfn.regressor import _logits_to_output
    from tabpfn.utils import (
        get_autocast_context,
        pad_tensors,
        transform_borders_one,
        translate_probs_across_borders,
    )
    from tabpfn.validation import ensure_compatible_predict_input_sklearn

    _ensure_model_on_primary_device(model)
    preprocessing_started = time.perf_counter()
    x_context_members: list[list[torch.Tensor]] = []
    y_context_members: list[list[torch.Tensor]] = []
    x_query_members: list[list[torch.Tensor]] = []
    categorical_by_item: list[list[list[int]]] = []
    configs_by_item: list[list[Any]] = []
    raw_distributions: list[Any] = []
    standardized_distributions: list[Any] = []
    device = model.devices_[0]

    for x_context, y_context, x_query, model_seed in zip(
        contexts,
        targets,
        queries,
        seeds,
        strict=True,
    ):
        configs, x_valid, y_valid, standardized_distribution = (
            model._initialize_dataset_preprocessing(
                X=x_context,
                y=y_context,
                random_state=int(model_seed),
            )
        )
        query_valid = ensure_compatible_predict_input_sklearn(
            x_query.reshape(1, -1),
            model,
        )
        categorical_indices = model.inferred_feature_schema_.indices_for(
            FeatureModality.CATEGORICAL
        )
        query_valid = fix_dtypes(
            query_valid,
            cat_indices=categorical_indices,
        )
        query_valid = process_text_na_dataframe(
            query_valid,
            ord_encoder=getattr(model, "ordinal_encoder_", None),
            passthrough_inf=model.get_inference_config().PASSTHROUGH_INF,
        )
        target_mean = float(np.mean(y_valid))
        target_std = float(np.std(y_valid)) + 1e-20
        y_standardized = ((y_valid - target_mean) / target_std).astype(np.float32)
        standardized_distribution = standardized_distribution.to(model.devices_[0])
        raw_distribution = FullSupportBarDistribution(
            standardized_distribution.borders * target_std + target_mean
        ).float().to(model.devices_[0])
        preprocessor = TabPFNEnsemblePreprocessor(
            configs=configs,
            n_samples=x_valid.shape[0],
            feature_schema=model.inferred_feature_schema_,
            random_state=int(model_seed),
            n_preprocessing_jobs=model.n_preprocessing_jobs,
            keep_fitted_cache=False,
            enable_gpu_preprocessing=model.inference_config_.ENABLE_GPU_PREPROCESSING,
            feature_subsampling_method=FeatureSubsamplingMethod(
                model.inference_config_.FEATURE_SUBSAMPLING_METHOD
            ),
            constant_feature_count=(
                model.inference_config_.FEATURE_SUBSAMPLING_CONSTANT_FEATURE_COUNT
            ),
            subsample_samples=model.inference_config_.SUBSAMPLE_SAMPLES,
            importance_top_k_count=(
                model.inference_config_.FEATURE_SUBSAMPLING_IMPORTANCE_TOP_K_COUNT
            ),
            X_train=x_valid,
            y_train=y_standardized,
            task_type=model.estimator_type,
        )
        members = preprocessor.fit_transform_ensemble_members(
            X_train=x_valid,
            y_train=y_standardized,
        )
        prepared_contexts: list[torch.Tensor] = []
        prepared_targets: list[torch.Tensor] = []
        prepared_queries: list[torch.Tensor] = []
        prepared_categorical: list[list[int]] = []
        for member in members:
            train_rows = int(member.X_train.shape[0])
            context_tensor = torch.as_tensor(
                member.X_train,
                dtype=torch.float32,
                device=device,
            )
            query_tensor = torch.as_tensor(
                member.transform_X_test(query_valid),
                dtype=torch.float32,
                device=device,
            )
            target_tensor = torch.as_tensor(
                member.y_train,
                dtype=torch.float32,
                device=device,
            )
            full_tensor = torch.cat([context_tensor, query_tensor], dim=0).unsqueeze(1)
            if model.forced_inference_dtype_ is not None:
                full_tensor = full_tensor.type(model.forced_inference_dtype_)
                target_tensor = target_tensor.type(model.forced_inference_dtype_)
            full_tensor, feature_schema = _maybe_run_gpu_preprocessing(
                full_tensor,
                gpu_preprocessor=member.gpu_preprocessor,
                num_train_rows=train_rows,
                feature_schema=member.feature_schema,
            )
            if model.forced_inference_dtype_ is not None:
                full_tensor = full_tensor.type(model.forced_inference_dtype_)
                target_tensor = target_tensor.type(model.forced_inference_dtype_)
            full_tensor = full_tensor.squeeze(1)
            prepared_contexts.append(full_tensor[:train_rows])
            prepared_queries.append(full_tensor[train_rows:])
            prepared_targets.append(target_tensor)
            prepared_categorical.append(
                feature_schema.indices_for(FeatureModality.CATEGORICAL)
            )
        x_context_members.append(prepared_contexts)
        y_context_members.append(prepared_targets)
        x_query_members.append(prepared_queries)
        categorical_by_item.append(prepared_categorical)
        configs_by_item.append(list(configs))
        raw_distributions.append(raw_distribution)
        standardized_distributions.append(standardized_distribution)

    estimator_counts = {len(configs) for configs in configs_by_item}
    if len(estimator_counts) != 1:
        raise RuntimeError(f"TabPFN tasks produced unequal estimator counts: {estimator_counts}")
    estimator_count = estimator_counts.pop()
    translated_by_item: list[list[torch.Tensor]] = [[] for _ in contexts]
    torch.cuda.synchronize(device)
    preprocessing_seconds = time.perf_counter() - preprocessing_started
    forward_seconds = 0.0
    model_forward_count = 0
    for estimator_index in range(estimator_count):
        x_context_batch = torch.stack(
            pad_tensors(
                [item[estimator_index] for item in x_context_members],
                labels=False,
            )
        )
        y_context_batch = torch.stack(
            pad_tensors(
                [item[estimator_index] for item in y_context_members],
                labels=True,
            )
        )
        x_query_batch = torch.stack(
            pad_tensors(
                [item[estimator_index] for item in x_query_members],
                labels=False,
            )
        )
        x_full = torch.cat([x_context_batch, x_query_batch], dim=1).transpose(0, 1)
        y_full = y_context_batch.transpose(0, 1)
        x_full = x_full.to(device)
        y_full = y_full.to(device)
        if model.forced_inference_dtype_ is not None:
            x_full = x_full.type(model.forced_inference_dtype_)
            y_full = y_full.type(model.forced_inference_dtype_)

        configs_for_estimator = [
            configs[estimator_index] for configs in configs_by_item
        ]
        model_indices = {int(config._model_index) for config in configs_for_estimator}
        if len(model_indices) != 1:
            raise RuntimeError(
                "a fused TabPFN estimator batch selected more than one underlying model"
            )
        architecture = model.models_[model_indices.pop()]
        categorical_indices = [
            item[estimator_index] for item in categorical_by_item
        ]
        performance_options = dataclasses.replace(
            architecture.get_default_performance_options(),
            save_peak_memory_factor=DEFAULT_SAVE_PEAK_MEMORY_FACTOR,
        )
        torch.cuda.synchronize(device)
        forward_started = time.perf_counter()
        with torch.inference_mode(), get_autocast_context(
            device,
            enabled=model.use_autocast_,
        ):
            raw_output = architecture(
                x_full,
                y_full,
                only_return_standard_out=True,
                categorical_inds=categorical_indices,
                performance_options=performance_options,
                task_type="regression",
            )
        torch.cuda.synchronize(device)
        forward_seconds += time.perf_counter() - forward_started
        model_forward_count += 1
        if isinstance(raw_output, dict):
            raw_output = raw_output["standard"]

        for batch_position, config in enumerate(configs_for_estimator):
            output = raw_output[:, batch_position].float()
            if model.softmax_temperature != 1:
                output = output / model.softmax_temperature
            standard_borders = (
                standardized_distributions[batch_position].borders.detach().cpu().numpy()
            )
            if config.target_transform is None:
                transformed_borders = standard_borders.copy()
                cancel_mask = None
            else:
                cancel_mask, _descending, transformed_borders = transform_borders_one(
                    standard_borders,
                    target_transform=config.target_transform,
                    repair_nan_borders_after_transform=(
                        model.inference_config_.FIX_NAN_BORDERS_AFTER_TARGET_TRANSFORM
                    ),
                )
            if cancel_mask is not None:
                output = output.clone()
                output[..., cancel_mask] = float("-inf")
            translated = translate_probs_across_borders(
                output,
                frm=torch.as_tensor(transformed_borders.copy(), device=output.device),
                to=standardized_distributions[batch_position].borders.to(output.device),
            )
            if model.average_before_softmax:
                translated = translated.log()
            translated_by_item[batch_position].append(translated)

        del x_full, y_full, x_context_batch, y_context_batch, x_query_batch, raw_output

    predictions = np.empty(len(contexts), dtype=np.float32)
    for batch_position, translated_outputs in enumerate(translated_by_item):
        accumulated = torch.stack(translated_outputs).sum(dim=0)
        if model.average_before_softmax:
            probabilities = (accumulated / len(translated_outputs)).softmax(dim=-1)
        else:
            probabilities = accumulated / len(translated_outputs)
        logits = probabilities.clamp_min(torch.finfo(probabilities.dtype).tiny).log().float()
        prediction = _logits_to_output(
            output_type="mean",
            logits=logits,
            criterion=raw_distributions[batch_position],
            quantiles=[0.1, 0.5, 0.9],
        )
        predictions[batch_position] = float(np.asarray(prediction).reshape(-1)[0])
    return predictions, preprocessing_seconds, forward_seconds, model_forward_count


def _ensure_model_on_primary_device(model: Any) -> None:
    if getattr(model, "_xudongran_models_on_primary_device", False):
        return
    if not hasattr(model, "models_"):
        model._initialize_model_variables()
    device = model.devices_[0]
    for architecture in model.models_:
        architecture.to(device)
        architecture.eval()
    model._xudongran_models_on_primary_device = True
