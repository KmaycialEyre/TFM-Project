from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd


MECHANISMS = (
    "control",
    "scale_shift",
    "support_gap",
    "local_reversal",
    "noise",
)


@dataclass(frozen=True)
class SyntheticBundle:
    source: pd.DataFrame
    target: pd.DataFrame
    mechanism: str
    seed: int
    strength: float
    feature_columns: tuple[str, ...]
    notes: str


def generate_mechanism_bundle(
    *,
    mechanism: str,
    seed: int = 42,
    n_source: int = 240,
    n_target: int = 180,
    n_features: int = 6,
        n_groups: int = 80,
    strength: float = 1.0,
) -> SyntheticBundle:
    if mechanism not in MECHANISMS:
        raise ValueError(mechanism)
    rng = np.random.default_rng(int(seed))
    feature_columns = tuple(f"f{i}" for i in range(n_features))

    def _draw(n: int, loc: float = 0.0) -> np.ndarray:
        return rng.normal(loc, 1.0, size=(n, n_features))

    source_x = _draw(n_source, 0.0)
    if mechanism == "support_gap":
        target_x = _draw(n_target, 3.0 * strength)
    else:
        target_x = _draw(n_target, 0.0)

    weights = rng.normal(0.0, 1.0, size=n_features)
    norm = float(np.linalg.norm(weights))
    weights = weights / (norm if norm > 1e-12 else 1.0)

    def latent(x: np.ndarray) -> np.ndarray:
        values = np.einsum("ij,j->i", np.asarray(x, dtype=np.float64), weights)
        return np.clip(values, -20.0, 20.0)

    source_latent = latent(source_x)
    target_latent = latent(target_x)
    source_y = source_latent + 0.15 * rng.normal(size=n_source)
    target_y = target_latent + 0.15 * rng.normal(size=n_target)
    notes = "shared linear latent; no constructed shift"

    if mechanism == "scale_shift":
        target_y = 0.35 * target_y + 0.20 * strength
        notes = "monotone affine observation scale; ranking should be recoverable"
    elif mechanism == "support_gap":
        notes = "target support shifted; source neighbors are far"
    elif mechanism == "local_reversal":
        flip = target_x[:, 0] > 0.0
        target_y = np.where(flip, -target_y * (1.0 + 0.5 * strength), target_y)
        notes = "local ranking reversal on f0>0; conflict should trigger fallback"
    elif mechanism == "noise":
        target_y = target_y + strength * rng.normal(size=n_target)
        notes = "extra observation noise; no systematic reversal"

    source = _frame(source_x, source_y, feature_columns, n_groups, prefix="src", seed=seed)
    target = _frame(target_x, target_y, feature_columns, n_groups, prefix="tgt", seed=seed + 1)
    source["source_study"] = "synthetic_source"
    target["source_study"] = "synthetic_target"
    source["cell_line"] = "HEK293T"
    target["cell_line"] = "HeLa"
    return SyntheticBundle(
        source=source,
        target=target,
        mechanism=mechanism,
        seed=int(seed),
        strength=float(strength),
        feature_columns=feature_columns,
        notes=notes,
    )


def _frame(
    x: np.ndarray,
    y: np.ndarray,
    feature_columns: tuple[str, ...],
    n_groups: int,
    *,
    prefix: str,
    seed: int,
) -> pd.DataFrame:
    rng = np.random.default_rng(int(seed) + 99)
    if len(y) < n_groups:
        raise ValueError(f"need at least {n_groups} rows to populate all groups")
    groups = np.arange(len(y)) % n_groups
    rng.shuffle(groups)
    data = {name: x[:, i] for i, name in enumerate(feature_columns)}
    data.update(
        {
            "editing_efficiency_fraction": y,
            "target_locus_id": [f"{prefix}_locus_{g}" for g in groups],
            "observation_id": [f"{prefix}_row_{i}" for i in range(len(y))],
            "design_id": [f"{prefix}_design_{i}" for i in range(len(y))],
        }
    )
    return pd.DataFrame(data)
