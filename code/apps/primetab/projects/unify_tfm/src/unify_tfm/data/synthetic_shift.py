"""Controlled Distribution Shift Dynamics Generator.

Provides rigorous, mathematically defined synthetic benchmarks for tabular foundation models:
1. Covariate-only shift: P(X) shifts across domains, P(Y|X) is strictly invariant.
2. Concept-only shift: P(X) is strictly identical across domains, P(Y|X) shifts/inverts.
3. Mixed shift: Simultaneous covariate and concept shift.
"""

from __future__ import annotations

from typing import Any, Optional

import numpy as np

from unify_tfm.data.tableshift_loader import DatasetSplit


def generate_covariate_shift(
    n_source: int = 500,
    k_shot: int = 16,
    n_test: int = 200,
    n_features: int = 10,
    shift_magnitude: float = 1.5,
    noise_std: float = 0.2,
    seed: int = 42,
) -> DatasetSplit:
    """Generates pure covariate shift: P_s(X) != P_t(X), P_s(Y|X) == P_t(Y|X).

    Source: X_s ~ N(0, 1)
    Target: X_t ~ N(shift_magnitude, 1.3^2)
    Labeling function f(X) is strictly identical for source and target.

    Args:
        n_source: Number of source samples.
        k_shot: Number of target training samples.
        n_test: Number of target test samples.
        n_features: Number of tabular feature dimensions.
        shift_magnitude: Mean feature shift for target distribution.
        noise_std: Additive Gaussian label noise standard deviation.
        seed: Random seed for reproducibility.

    Returns:
        Structured DatasetSplit with covariate_only shift metadata.
    """
    rng = np.random.default_rng(seed)

    # Fixed canonical ground-truth linear + non-linear weight parameters
    # Deterministic base weights from seed
    weight_rng = np.random.default_rng(9999)
    weights = weight_rng.normal(0.0, 1.0, size=n_features).astype(np.float32)
    weights[0] = 3.0
    weights[1] = -2.0
    if n_features > 2:
        weights[2] = 1.5

    def ground_truth_f(X: np.ndarray) -> np.ndarray:
        linear_part = np.sum(X * weights, axis=-1)
        # Non-linear interaction between feature 0 and 1
        nonlin_part = 0.5 * np.sin(2.0 * X[:, 0]) + 0.3 * (X[:, 0] * X[:, 1])
        return (linear_part + nonlin_part).astype(np.float32)

    # 1. Source domain features: Standard normal N(0, 1)
    X_source = rng.normal(0.0, 1.0, size=(n_source, n_features)).astype(np.float32)
    y_source = ground_truth_f(X_source) + rng.normal(0.0, noise_std, size=n_source).astype(np.float32)

    # 2. Target domain features: Shifted mean and scaled variance
    shift_vec = np.full(n_features, shift_magnitude, dtype=np.float32)
    shift_vec[::2] = shift_magnitude * 1.2
    shift_vec[1::2] = -shift_magnitude * 0.8

    X_target_train = rng.normal(shift_vec, 1.3, size=(k_shot, n_features)).astype(np.float32)
    y_target_train = ground_truth_f(X_target_train) + rng.normal(0.0, noise_std, size=k_shot).astype(np.float32)

    X_target_test = rng.normal(shift_vec, 1.3, size=(n_test, n_features)).astype(np.float32)
    y_target_test = ground_truth_f(X_target_test) + rng.normal(0.0, noise_std, size=n_test).astype(np.float32)

    feature_names = [f"feat_{i}" for i in range(n_features)]

    return DatasetSplit(
        X_source=X_source,
        y_source=y_source,
        X_target_train=X_target_train,
        y_target_train=y_target_train,
        X_target_test=X_target_test,
        y_target_test=y_target_test,
        feature_names=feature_names,
        dataset_name="synthetic_covariate_shift",
        task_type="regression",
        metadata={
            "shift_type": "covariate_only",
            "shift_magnitude": shift_magnitude,
            "noise_std": noise_std,
            "seed": seed,
            "k_shot": k_shot,
            "delta_concept": 0.0,
        },
    )


def generate_concept_shift(
    n_source: int = 500,
    k_shot: int = 16,
    n_test: int = 200,
    n_features: int = 10,
    concept_shift_type: str = "inversion_and_intercept",
    intercept_shift: float = 5.0,
    noise_std: float = 0.2,
    seed: int = 42,
) -> DatasetSplit:
    """Generates pure concept shift: P_s(X) == P_t(X), P_s(Y|X) != P_t(Y|X).

    Both source and target feature vectors X are drawn from the exact same
    multivariate Gaussian distribution N(0, 1). The conditional distribution
    P(Y|X) shifts (e.g. sign inversion on primary feature and intercept shift).

    Args:
        n_source: Number of source samples.
        k_shot: Number of target training samples.
        n_test: Number of target test samples.
        n_features: Number of tabular feature dimensions.
        concept_shift_type: Type of concept shift ('inversion_and_intercept', 'inversion', 'rotation').
        intercept_shift: Intercept shift added to target labels (PRIDICT2 analogy).
        noise_std: Additive Gaussian label noise standard deviation.
        seed: Random seed for reproducibility.

    Returns:
        Structured DatasetSplit with concept_only shift metadata.
    """
    rng = np.random.default_rng(seed)

    # Identical feature marginal distribution: X ~ N(0, 1) for BOTH source and target
    X_source = rng.normal(0.0, 1.0, size=(n_source, n_features)).astype(np.float32)
    X_target_train = rng.normal(0.0, 1.0, size=(k_shot, n_features)).astype(np.float32)
    X_target_test = rng.normal(0.0, 1.0, size=(n_test, n_features)).astype(np.float32)

    # Source labeling function: y_s = 3.0 * x0 - 2.0 * x1 + 1.5 * x2 + noise
    def source_f(X: np.ndarray) -> np.ndarray:
        y = 3.0 * X[:, 0] - 2.0 * X[:, 1]
        if n_features > 2:
            y = y + 1.5 * X[:, 2]
        return y.astype(np.float32)

    # Target labeling function: concept shift
    def target_f(X: np.ndarray) -> np.ndarray:
        if concept_shift_type in ("inversion_and_intercept", "inversion"):
            # Cheap Prior Trap / MMR Inversion analogy: x0 coefficient inverts from +3.0 to -2.5
            y = -2.5 * X[:, 0] - 2.0 * X[:, 1]
            if n_features > 2:
                y = y + 1.5 * X[:, 2]
            if concept_shift_type == "inversion_and_intercept":
                y = y + intercept_shift
        elif concept_shift_type == "rotation":
            # Rotate first two feature weights by 60 degrees
            theta = np.pi / 3.0
            w0 = 3.0 * np.cos(theta) - (-2.0) * np.sin(theta)
            w1 = 3.0 * np.sin(theta) + (-2.0) * np.cos(theta)
            y = w0 * X[:, 0] + w1 * X[:, 1]
            if n_features > 2:
                y = y + 1.5 * X[:, 2]
            y = y + intercept_shift
        else:
            raise ValueError(f"Unknown concept_shift_type: {concept_shift_type}")
        return y.astype(np.float32)

    y_source = source_f(X_source) + rng.normal(0.0, noise_std, size=n_source).astype(np.float32)
    y_target_train = target_f(X_target_train) + rng.normal(0.0, noise_std, size=k_shot).astype(np.float32)
    y_target_test = target_f(X_target_test) + rng.normal(0.0, noise_std, size=n_test).astype(np.float32)

    feature_names = [f"feat_{i}" for i in range(n_features)]

    return DatasetSplit(
        X_source=X_source,
        y_source=y_source,
        X_target_train=X_target_train,
        y_target_train=y_target_train,
        X_target_test=X_target_test,
        y_target_test=y_target_test,
        feature_names=feature_names,
        dataset_name="synthetic_concept_shift",
        task_type="regression",
        metadata={
            "shift_type": "concept_only",
            "concept_shift_type": concept_shift_type,
            "intercept_shift": intercept_shift,
            "noise_std": noise_std,
            "seed": seed,
            "k_shot": k_shot,
            "delta_covariate": 0.0,
        },
    )


def generate_mixed_shift(
    n_source: int = 500,
    k_shot: int = 16,
    n_test: int = 200,
    n_features: int = 10,
    shift_magnitude: float = 1.2,
    intercept_shift: float = 5.0,
    noise_std: float = 0.2,
    seed: int = 42,
) -> DatasetSplit:
    """Generates mixed shift: P_s(X) != P_t(X) AND P_s(Y|X) != P_t(Y|X).

    Features undergo mean and scale shift; labeling function undergoes sign inversion
    and intercept shift.

    Args:
        n_source: Number of source samples.
        k_shot: Number of target training samples.
        n_test: Number of target test samples.
        n_features: Number of tabular feature dimensions.
        shift_magnitude: Covariate shift magnitude.
        intercept_shift: Concept intercept shift magnitude.
        noise_std: Additive Gaussian label noise standard deviation.
        seed: Random seed for reproducibility.

    Returns:
        Structured DatasetSplit with mixed shift metadata.
    """
    rng = np.random.default_rng(seed)

    # Source features & targets
    X_source = rng.normal(0.0, 1.0, size=(n_source, n_features)).astype(np.float32)
    y_source = (
        3.0 * X_source[:, 0]
        - 2.0 * X_source[:, 1]
        + (1.5 * X_source[:, 2] if n_features > 2 else 0.0)
        + rng.normal(0.0, noise_std, size=n_source)
    ).astype(np.float32)

    # Target features: Covariate shift
    shift_vec = np.full(n_features, shift_magnitude, dtype=np.float32)
    shift_vec[::2] = shift_magnitude * 1.3
    shift_vec[1::2] = -shift_magnitude * 0.7

    X_target_train = rng.normal(shift_vec, 1.3, size=(k_shot, n_features)).astype(np.float32)
    y_target_train = (
        -2.5 * X_target_train[:, 0]
        - 2.0 * X_target_train[:, 1]
        + (1.5 * X_target_train[:, 2] if n_features > 2 else 0.0)
        + intercept_shift
        + rng.normal(0.0, noise_std, size=k_shot)
    ).astype(np.float32)

    X_target_test = rng.normal(shift_vec, 1.3, size=(n_test, n_features)).astype(np.float32)
    y_target_test = (
        -2.5 * X_target_test[:, 0]
        - 2.0 * X_target_test[:, 1]
        + (1.5 * X_target_test[:, 2] if n_features > 2 else 0.0)
        + intercept_shift
        + rng.normal(0.0, noise_std, size=n_test)
    ).astype(np.float32)

    feature_names = [f"feat_{i}" for i in range(n_features)]

    return DatasetSplit(
        X_source=X_source,
        y_source=y_source,
        X_target_train=X_target_train,
        y_target_train=y_target_train,
        X_target_test=X_target_test,
        y_target_test=y_target_test,
        feature_names=feature_names,
        dataset_name="synthetic_mixed_shift",
        task_type="regression",
        metadata={
            "shift_type": "mixed",
            "shift_magnitude": shift_magnitude,
            "intercept_shift": intercept_shift,
            "noise_std": noise_std,
            "seed": seed,
            "k_shot": k_shot,
        },
    )


def generate_controlled_shift(
    shift_type: str = "covariate",
    n_source: int = 500,
    k_shot: int = 16,
    n_test: int = 200,
    n_features: int = 10,
    seed: int = 42,
    **kwargs: Any,
) -> DatasetSplit:
    """Unified dispatcher for controlled synthetic shift benchmarks.

    Args:
        shift_type: One of 'covariate'/'covariate_only', 'concept'/'concept_only', or 'mixed'.
        n_source: Number of source samples.
        k_shot: Number of target training samples.
        n_test: Number of target test samples.
        n_features: Number of feature dimensions.
        seed: Random seed.
        **kwargs: Additional parameters passed to specific generator.

    Returns:
        Structured DatasetSplit.
    """
    shift_norm = shift_type.strip().lower()
    if shift_norm in ("covariate", "covariate_only", "cov"):
        return generate_covariate_shift(
            n_source=n_source,
            k_shot=k_shot,
            n_test=n_test,
            n_features=n_features,
            seed=seed,
            **kwargs,
        )
    elif shift_norm in ("concept", "concept_only", "con"):
        return generate_concept_shift(
            n_source=n_source,
            k_shot=k_shot,
            n_test=n_test,
            n_features=n_features,
            seed=seed,
            **kwargs,
        )
    elif shift_norm in ("mixed", "both"):
        return generate_mixed_shift(
            n_source=n_source,
            k_shot=k_shot,
            n_test=n_test,
            n_features=n_features,
            seed=seed,
            **kwargs,
        )
    else:
        raise ValueError(
            f"Unknown shift_type: '{shift_type}'. Expected 'covariate', 'concept', or 'mixed'."
        )
