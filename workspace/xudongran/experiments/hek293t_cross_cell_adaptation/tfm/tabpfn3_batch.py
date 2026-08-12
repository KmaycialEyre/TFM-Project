"""Batched TabPFN v3 regression over independent context/query pairs.

The sklearn estimator accepts one fitted context at a time.  TabPFN's GPU
preprocessors and underlying transformer nevertheless both have a dataset
batch dimension.  This module keeps each context statistically independent
while stacking shape-compatible datasets for GPU preprocessing and one model
forward.

Nothing from the neighboring PolicyContext or IMGPFM repositories is imported
at runtime.  Their task-batching implementations were used only as references.
"""

from __future__ import annotations

import copy
import dataclasses
import time
from collections.abc import Sequence
from dataclasses import dataclass
from importlib.metadata import version
from typing import Any

import numpy as np
import torch

from .tabpfn3 import TabPFN3Regressor

PAIR_BATCH_ALGORITHM_VERSION = "tabpfn3_independent_pair_batch_v2"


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
    """Preprocess independent tasks while fusing GPU work across the batch."""

    from tabpfn.architectures.shared.bar_distribution import FullSupportBarDistribution
    from tabpfn.constants import DEFAULT_SAVE_PEAK_MEMORY_FACTOR
    from tabpfn.inference import _maybe_run_gpu_preprocessing
    from tabpfn.preprocessing.clean import fix_dtypes, process_text_na_dataframe
    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.preprocessing.ensemble import (
        FeatureSubsamplingMethod,
        TabPFNEnsemblePreprocessor,
    )
    from tabpfn.preprocessing.transform import _transform_labels_one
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
    raw_full_members: list[list[torch.Tensor]] = []
    raw_target_members: list[list[torch.Tensor]] = []
    feature_schemas_by_item: list[list[Any]] = []
    gpu_preprocessors_by_item: list[list[Any]] = []
    configs_by_item: list[list[Any]] = []
    raw_distributions: list[Any] = []
    standardized_distributions: list[Any] = []
    cpu_jobs: list[dict[str, Any]] = []
    device = model.devices_[0]
    fast_inputs = _prepare_homogeneous_pair_inputs(
        model,
        contexts=contexts,
        targets=targets,
        queries=queries,
        seeds=seeds,
    )

    for position, (x_context, y_context, x_query, model_seed) in enumerate(
        zip(
            contexts,
            targets,
            queries,
            seeds,
            strict=True,
        )
    ):
        if fast_inputs is None:
            configs, x_valid, y_valid, standardized_distribution = (
                model._initialize_dataset_preprocessing(
                    X=x_context,
                    y=y_context,
                    random_state=int(model_seed),
                )
            )
            feature_schema = model.inferred_feature_schema_
            query_valid = ensure_compatible_predict_input_sklearn(
                x_query.reshape(1, -1),
                model,
            )
            categorical_indices = feature_schema.indices_for(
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
        else:
            configs = copy.deepcopy(fast_inputs["configs"])
            x_valid = fast_inputs["contexts"][position]
            y_valid = y_context
            standardized_distribution = fast_inputs["distribution"]
            feature_schema = fast_inputs["feature_schema"]
            query_valid = fast_inputs["queries"][position : position + 1]
        target_mean = float(np.mean(y_valid))
        target_std = float(np.std(y_valid)) + 1e-20
        y_standardized = ((y_valid - target_mean) / target_std).astype(np.float32)
        standardized_distribution = standardized_distribution.to(model.devices_[0])
        raw_distribution = FullSupportBarDistribution(
            standardized_distribution.borders * target_std + target_mean
        ).float().to(model.devices_[0])
        cpu_jobs.append(
            {
                "configs": configs,
                "x_valid": x_valid,
                "y_standardized": y_standardized,
                "feature_schema": feature_schema,
                "query_valid": query_valid,
                "model_seed": int(model_seed),
            }
        )
        raw_distributions.append(raw_distribution)
        standardized_distributions.append(standardized_distribution)

    def prepare_cpu(job: dict[str, Any]) -> tuple[list[Any], list[dict[str, Any]]]:
        preprocessor = TabPFNEnsemblePreprocessor(
            configs=job["configs"],
            n_samples=job["x_valid"].shape[0],
            feature_schema=job["feature_schema"],
            random_state=job["model_seed"],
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
            X_train=job["x_valid"],
            y_train=job["y_standardized"],
            task_type=model.estimator_type,
        )
        members = preprocessor.fit_transform_ensemble_members(
            X_train=job["x_valid"],
            y_train=job["y_standardized"],
        )
        return job["configs"], [
            {
                "context": member.X_train,
                "query": member.transform_X_test(job["query_valid"]),
                "target": member.y_train,
                "feature_schema": member.feature_schema,
                "gpu_preprocessor": member.gpu_preprocessor,
                "cpu_preprocessor": member.cpu_preprocessor,
                "feature_indices": member.feature_indices,
            }
            for member in members
        ]

    cpu_results: list[tuple[list[Any], list[dict[str, Any]]]] | None = None
    if fast_inputs is not None and len(cpu_jobs) > 1:
        # Feature pipelines are determined by the frozen feature schema and
        # model seed.  Fit the first pipeline, transform the full pair batch in
        # one vectorized call, and use an independently fitted final item as a
        # sentinel before accepting the reuse.
        first_result = prepare_cpu(cpu_jobs[0])
        sentinel_result = prepare_cpu(cpu_jobs[-1])
        first_members = first_result[1]
        sentinel_members = sentinel_result[1]
        reusable = bool(
            len(first_members) == len(sentinel_members)
            and all(
                repr(first["feature_schema"]) == repr(last["feature_schema"])
                and repr(first["gpu_preprocessor"])
                == repr(last["gpu_preprocessor"])
                and _equal_optional_indices(
                    first["feature_indices"],
                    last["feature_indices"],
                )
                for first, last in zip(
                    first_members,
                    sentinel_members,
                    strict=True,
                )
            )
        )
        transformed_by_estimator: list[tuple[np.ndarray, np.ndarray]] = []
        if reusable:
            context_rows = int(cpu_jobs[0]["x_valid"].shape[0])
            for member in first_members:
                context_values = np.stack(
                    [job["x_valid"] for job in cpu_jobs],
                    axis=0,
                )
                query_values = np.concatenate(
                    [job["query_valid"] for job in cpu_jobs],
                    axis=0,
                )
                feature_indices = member["feature_indices"]
                if feature_indices is not None:
                    context_values = context_values[..., feature_indices]
                    query_values = query_values[..., feature_indices]
                flat_contexts = context_values.reshape(
                    len(cpu_jobs) * context_rows,
                    context_values.shape[-1],
                )
                transformed_contexts = member["cpu_preprocessor"].transform(
                    flat_contexts
                ).X.reshape(len(cpu_jobs), context_rows, -1)
                transformed_queries = member["cpu_preprocessor"].transform(
                    query_values
                ).X
                transformed_by_estimator.append(
                    (transformed_contexts, transformed_queries)
                )
            reusable = all(
                np.array_equal(contexts[0], first["context"])
                and np.array_equal(contexts[-1], last["context"])
                and np.array_equal(queries[0:1], first["query"])
                and np.array_equal(queries[-1:], last["query"])
                for (contexts, queries), first, last in zip(
                    transformed_by_estimator,
                    first_members,
                    sentinel_members,
                    strict=True,
                )
            )
        if reusable:
            cpu_results = []
            for position, job in enumerate(cpu_jobs):
                item_configs = copy.deepcopy(fast_inputs["configs"])
                item_members: list[dict[str, Any]] = []
                for estimator_index, config in enumerate(item_configs):
                    transformed_contexts, transformed_queries = (
                        transformed_by_estimator[estimator_index]
                    )
                    item_members.append(
                        {
                            "context": transformed_contexts[position],
                            "query": transformed_queries[position : position + 1],
                            "target": _transform_labels_one(
                                config,
                                job["y_standardized"],
                            ),
                            "feature_schema": first_members[estimator_index][
                                "feature_schema"
                            ],
                            "gpu_preprocessor": first_members[estimator_index][
                                "gpu_preprocessor"
                            ],
                        }
                    )
                cpu_results.append((item_configs, item_members))
            reusable = all(
                np.array_equal(
                    cpu_results[position][1][estimator_index]["target"],
                    reference["target"],
                )
                for position, reference_members in (
                    (0, first_members),
                    (len(cpu_jobs) - 1, sentinel_members),
                )
                for estimator_index, reference in enumerate(reference_members)
            )
            if not reusable:
                cpu_results = None
    if cpu_results is None:
        # Four device workers provide outer CPU parallelism.  Additional Python
        # threads were slower on this host because numerical kernels contend.
        cpu_results = [prepare_cpu(job) for job in cpu_jobs]

    for configs, members in cpu_results:
        prepared_full: list[torch.Tensor] = []
        prepared_targets: list[torch.Tensor] = []
        prepared_schemas: list[Any] = []
        prepared_gpu_preprocessors: list[Any] = []
        for member in members:
            context_tensor = torch.as_tensor(
                member["context"],
                dtype=torch.float32,
                device=device,
            )
            query_tensor = torch.as_tensor(
                member["query"],
                dtype=torch.float32,
                device=device,
            )
            target_tensor = torch.as_tensor(
                member["target"],
                dtype=torch.float32,
                device=device,
            )
            full_tensor = torch.cat([context_tensor, query_tensor], dim=0)
            if model.forced_inference_dtype_ is not None:
                full_tensor = full_tensor.type(model.forced_inference_dtype_)
                target_tensor = target_tensor.type(model.forced_inference_dtype_)
            prepared_full.append(full_tensor)
            prepared_targets.append(target_tensor)
            prepared_schemas.append(member["feature_schema"])
            prepared_gpu_preprocessors.append(member["gpu_preprocessor"])
        raw_full_members.append(prepared_full)
        raw_target_members.append(prepared_targets)
        feature_schemas_by_item.append(prepared_schemas)
        gpu_preprocessors_by_item.append(prepared_gpu_preprocessors)
        configs_by_item.append(list(configs))

    estimator_counts = {len(configs) for configs in configs_by_item}
    if len(estimator_counts) != 1:
        raise RuntimeError(f"TabPFN tasks produced unequal estimator counts: {estimator_counts}")
    estimator_count = estimator_counts.pop()
    x_context_members: list[list[torch.Tensor]] = [[] for _ in contexts]
    y_context_members: list[list[torch.Tensor]] = [[] for _ in contexts]
    x_query_members: list[list[torch.Tensor]] = [[] for _ in contexts]
    categorical_by_item: list[list[list[int]]] = [[] for _ in contexts]
    for estimator_index in range(estimator_count):
        full_tensors = [item[estimator_index] for item in raw_full_members]
        target_tensors = [item[estimator_index] for item in raw_target_members]
        feature_schemas = [item[estimator_index] for item in feature_schemas_by_item]
        gpu_preprocessors = [
            item[estimator_index] for item in gpu_preprocessors_by_item
        ]
        train_row_counts = [int(value.shape[0]) for value in target_tensors]
        batch_gpu_preprocessing = _can_batch_gpu_preprocessing(
            full_tensors=full_tensors,
            feature_schemas=feature_schemas,
            gpu_preprocessors=gpu_preprocessors,
            train_row_counts=train_row_counts,
            seeds=seeds,
        )
        if batch_gpu_preprocessing:
            train_rows = train_row_counts[0]
            full_batch = torch.stack(full_tensors, dim=1)
            full_batch, feature_schema = _run_independent_batch_gpu_preprocessing(
                full_batch,
                gpu_preprocessor=gpu_preprocessors[0],
                num_train_rows=train_rows,
                feature_schema=feature_schemas[0],
            )
            if model.forced_inference_dtype_ is not None:
                full_batch = full_batch.type(model.forced_inference_dtype_)
            categorical_indices = feature_schema.indices_for(
                FeatureModality.CATEGORICAL
            )
            for batch_position, target_tensor in enumerate(target_tensors):
                x_context_members[batch_position].append(
                    full_batch[:train_rows, batch_position]
                )
                x_query_members[batch_position].append(
                    full_batch[train_rows:, batch_position]
                )
                y_context_members[batch_position].append(target_tensor)
                categorical_by_item[batch_position].append(categorical_indices)
        else:
            for batch_position, (
                full_tensor,
                target_tensor,
                feature_schema,
                gpu_preprocessor,
                train_rows,
            ) in enumerate(
                zip(
                    full_tensors,
                    target_tensors,
                    feature_schemas,
                    gpu_preprocessors,
                    train_row_counts,
                    strict=True,
                )
            ):
                full_tensor, feature_schema = _maybe_run_gpu_preprocessing(
                    full_tensor.unsqueeze(1),
                    gpu_preprocessor=gpu_preprocessor,
                    num_train_rows=train_rows,
                    feature_schema=feature_schema,
                )
                if model.forced_inference_dtype_ is not None:
                    full_tensor = full_tensor.type(model.forced_inference_dtype_)
                    target_tensor = target_tensor.type(model.forced_inference_dtype_)
                full_tensor = full_tensor.squeeze(1)
                x_context_members[batch_position].append(full_tensor[:train_rows])
                x_query_members[batch_position].append(full_tensor[train_rows:])
                y_context_members[batch_position].append(target_tensor)
                categorical_by_item[batch_position].append(
                    feature_schema.indices_for(FeatureModality.CATEGORICAL)
                )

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


def _prepare_homogeneous_pair_inputs(
    model: Any,
    *,
    contexts: list[np.ndarray],
    targets: list[np.ndarray],
    queries: np.ndarray,
    seeds: list[int],
) -> dict[str, Any] | None:
    """Validate and encode a homogeneous pair batch in two estimator calls.

    The official API repeatedly detects the same feature schema and fits the
    same categorical encoder for every retrieved context.  These contexts all
    originate from one frozen feature table.  We fit the encoder on the first
    context, transform the whole batch at once, and independently initialize
    the last context as a sentinel.  Any schema, configuration, or encoded
    value difference disables this fast path for the batch.
    """

    if len(contexts) < 2 or len(set(map(int, seeds))) != 1:
        return None
    from tabpfn.preprocessing.clean import fix_dtypes, process_text_na_dataframe
    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.validation import ensure_compatible_predict_input_sklearn

    seed = int(seeds[0])
    configs, first_x, first_y, distribution = (
        model._initialize_dataset_preprocessing(
            X=contexts[0],
            y=targets[0],
            random_state=seed,
        )
    )
    feature_schema = model.inferred_feature_schema_
    categorical_indices = feature_schema.indices_for(FeatureModality.CATEGORICAL)
    raw = np.concatenate(
        [np.stack(contexts, axis=0).reshape(-1, contexts[0].shape[1]), queries],
        axis=0,
    )
    encoded = ensure_compatible_predict_input_sklearn(raw, model)
    encoded = fix_dtypes(encoded, cat_indices=categorical_indices)
    encoded = process_text_na_dataframe(
        encoded,
        ord_encoder=getattr(model, "ordinal_encoder_", None),
        passthrough_inf=model.get_inference_config().PASSTHROUGH_INF,
    )
    context_value_count = len(contexts) * len(contexts[0])
    encoded_contexts = np.asarray(
        encoded[:context_value_count],
        dtype=np.float32,
    ).reshape(len(contexts), len(contexts[0]), -1)
    encoded_queries = np.asarray(encoded[context_value_count:], dtype=np.float32)
    if not np.array_equal(encoded_contexts[0], np.asarray(first_x, dtype=np.float32)):
        return None

    sentinel_configs, sentinel_x, sentinel_y, _sentinel_distribution = (
        model._initialize_dataset_preprocessing(
            X=contexts[-1],
            y=targets[-1],
            random_state=seed,
        )
    )
    compatible = bool(
        repr(model.inferred_feature_schema_) == repr(feature_schema)
        and repr(sentinel_configs) == repr(configs)
        and np.array_equal(sentinel_x, encoded_contexts[-1])
        and np.array_equal(first_y, targets[0])
        and np.array_equal(sentinel_y, targets[-1])
    )
    if not compatible:
        return None
    return {
        "configs": configs,
        "contexts": encoded_contexts,
        "queries": encoded_queries,
        "feature_schema": feature_schema,
        "distribution": distribution,
    }


def _equal_optional_indices(first: Any, second: Any) -> bool:
    if first is None or second is None:
        return first is None and second is None
    return bool(np.array_equal(first, second))


def _can_batch_gpu_preprocessing(
    *,
    full_tensors: list[torch.Tensor],
    feature_schemas: list[Any],
    gpu_preprocessors: list[Any],
    train_row_counts: list[int],
    seeds: list[int],
) -> bool:
    """Return whether one GPU call preserves every dataset's preprocessing."""

    if not full_tensors:
        return False
    # A preprocessing pipeline is derived from the model seed.  Different
    # seeds can select different transforms or feature permutations and must
    # therefore retain the scalar fallback.
    if len(set(map(int, seeds))) != 1:
        return False
    if len(set(train_row_counts)) != 1:
        return False
    if len({tuple(value.shape) for value in full_tensors}) != 1:
        return False
    if len({repr(value) for value in feature_schemas}) != 1:
        return False
    if any(value is None for value in gpu_preprocessors):
        return all(value is None for value in gpu_preprocessors)
    if len({repr(value) for value in gpu_preprocessors}) != 1:
        return False
    # TabPFN switches large matrices to a randomized SVD whose random stream
    # is scalar-task specific.  Keep that uncommon case on the exact scalar
    # path; the 1,000-row baseline uses exact SVD and is safe to batch.
    has_svd = any(
        step.__class__.__name__ == "TorchAddSVDFeaturesStep"
        for step, _modalities in gpu_preprocessors[0].steps
    )
    return not has_svd or train_row_counts[0] * full_tensors[0].shape[-1] <= 1_000_000


def _run_independent_batch_gpu_preprocessing(
    x: torch.Tensor,
    *,
    gpu_preprocessor: Any,
    num_train_rows: int,
    feature_schema: Any,
) -> tuple[torch.Tensor, Any]:
    """Run TabPFN GPU preprocessing without mixing independent datasets.

    TabPFN's ordinary scaling and quantile steps already retain the middle
    dataset dimension.  Its SVD step flattens that dimension, however, which
    leaks information across context/query pairs.  We replace only that step
    with an equivalent batched linear-algebra implementation.
    """

    if gpu_preprocessor is None:
        return x, feature_schema
    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.preprocessing.torch.pipeline_interface import (
        _extract_inf_masks,
        _restore_inf_masks,
    )
    from tabpfn.preprocessing.torch.steps import TorchAddSVDFeaturesStep

    inf_masks = _extract_inf_masks(x, feature_schema)
    for step, modalities in gpu_preprocessor.steps:
        indices = (
            list(range(x.shape[-1]))
            if modalities is None
            else feature_schema.indices_for_modalities(modalities)
        )
        if not indices:
            continue
        if isinstance(step, TorchAddSVDFeaturesStep):
            result = _independent_batch_svd_step(
                step,
                x,
                column_indices=indices,
                num_train_rows=num_train_rows,
            )
        else:
            result = step.fit_transform(
                x,
                column_indices=indices,
                num_train_rows=num_train_rows,
            )
        x = result.x
        if result.added_columns is not None:
            x = torch.cat([x, result.added_columns], dim=-1)
            feature_schema = feature_schema.append_columns(
                result.added_modality or FeatureModality.NUMERICAL,
                result.added_columns.shape[-1],
                name_prefix=step.added_feature_prefix(),
            )
        if result.schema_permutation is not None:
            feature_schema = feature_schema.apply_permutation(
                result.schema_permutation
            )
    _restore_inf_masks(x, feature_schema, inf_masks)
    return x, feature_schema.clear_gpu_transform_marks()


def _independent_batch_svd_step(
    step: Any,
    x: torch.Tensor,
    *,
    column_indices: list[int],
    num_train_rows: int,
) -> Any:
    """Append SVD features fitted separately along each dataset batch."""

    from tabpfn.preprocessing.datamodel import FeatureModality
    from tabpfn.preprocessing.steps.add_svd_features_step import get_svd_n_components
    from tabpfn.preprocessing.torch.pipeline_interface import (
        TorchPreprocessingStepResult,
    )

    selected = x[:, :, column_indices]
    feature_count = int(selected.shape[-1])
    if feature_count < 2:
        return TorchPreprocessingStepResult(x=x)
    component_count = get_svd_n_components(
        step.global_transformer_name,
        n_samples=int(num_train_rows),
        n_features=feature_count,
    )
    # [rows, datasets, features] -> [datasets, rows, features].  Reductions
    # below use the row axis, keeping every dataset completely independent.
    selected_by_dataset = selected.transpose(0, 1)
    train = selected_by_dataset[:, :num_train_rows]
    train_safe = torch.where(torch.isinf(train), float("nan"), train)
    nan_mask = torch.isnan(train_safe)
    valid = (~nan_mask).float().sum(dim=1)
    filled = torch.where(nan_mask, torch.zeros_like(train_safe), train_safe)
    mean = filled.sum(dim=1) / valid.clamp(min=1.0)
    squared = torch.where(
        nan_mask,
        torch.zeros_like(train_safe),
        (train_safe - mean.unsqueeze(1)) ** 2,
    ).sum(dim=1)
    standard_deviation = torch.sqrt(squared / max(int(num_train_rows), 1))
    standard_deviation = torch.where(
        (standard_deviation == 0) | torch.isnan(standard_deviation),
        torch.ones_like(standard_deviation),
        standard_deviation,
    )
    full_safe = torch.where(torch.isinf(selected_by_dataset), float("nan"), selected_by_dataset)
    full_safe = torch.where(torch.isnan(full_safe), mean.unsqueeze(1), full_safe)
    scaled = full_safe / (
        standard_deviation.unsqueeze(1) + torch.finfo(standard_deviation.dtype).eps
    )
    scaled = torch.where(
        torch.isfinite(scaled),
        torch.clip(scaled, min=-100, max=100),
        torch.zeros_like(scaled),
    )
    # The scalar TabPFN path uses exact torch.linalg.svd for the supported
    # matrix sizes.  CUDA handles the leading dataset dimension as a true
    # batch, so each decomposition remains independent.
    _u, _singular_values, components = torch.linalg.svd(
        scaled[:, :num_train_rows].float(),
        full_matrices=False,
    )
    components = components[:, :component_count]
    maximum_columns = components.abs().argmax(dim=-1, keepdim=True)
    signs = torch.gather(components, dim=-1, index=maximum_columns).sign()
    signs = torch.where(signs == 0, torch.ones_like(signs), signs)
    components = components * signs
    transformed = torch.matmul(scaled.float(), components.transpose(-2, -1))
    transformed = transformed.transpose(0, 1).to(dtype=x.dtype)
    return TorchPreprocessingStepResult(
        x=x,
        added_columns=transformed,
        added_modality=FeatureModality.NUMERICAL,
    )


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
