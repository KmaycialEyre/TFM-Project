from __future__ import annotations

import numpy as np

from .protocol import Protocol


def standardize(values: np.ndarray) -> np.ndarray:
    if len(values) == 0:
        return values
    scale = float(np.std(values))
    if scale < 1e-9:
        return np.zeros_like(values)
    return (values - float(np.mean(values))) / scale


def min_distance(points: np.ndarray, references: np.ndarray) -> np.ndarray:
    if len(points) == 0:
        return np.zeros(0)
    if len(references) == 0:
        return np.ones(len(points))
    delta = points[:, None, :] - references[None, :, :]
    return np.sqrt((delta**2).sum(axis=2)).min(axis=1)


def batch_ucb(
    X: np.ndarray,
    mean: np.ndarray,
    std: np.ndarray,
    reference_X: np.ndarray,
    protocol: Protocol,
    rng: np.random.Generator,
    *,
    k: int | None = None,
) -> np.ndarray:
    """Greedy batch: pick argmax mean + beta*std + lambda*distance, then update diversity."""

    remaining = np.arange(len(X))
    chosen: list[int] = []
    chosen_X = list(reference_X)
    z_mean = standardize(mean)
    z_std = standardize(std)
    width = protocol.batch_size if k is None else k
    for _ in range(min(width, len(remaining))):
        diversity = min_distance(X[remaining], np.asarray(chosen_X) if chosen_X else np.zeros((0, X.shape[1])))
        score = z_mean[remaining] + protocol.beta * z_std[remaining] + protocol.lambda_div * standardize(diversity)
        # Tiny noise only to break exact ties; does not retune the protocol.
        score = score + 1e-9 * rng.standard_normal(len(score))
        pick = int(remaining[int(np.argmax(score))])
        chosen.append(pick)
        chosen_X.append(X[pick])
        remaining = remaining[remaining != pick]
    return np.asarray(chosen, dtype=int)
