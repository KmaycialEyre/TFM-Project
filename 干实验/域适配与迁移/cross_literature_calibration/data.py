"""Explicit study splits, registered sequence features and label-blind calibration pools."""

from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

REPO_ROOT = REPOSITORY_ROOT
for path in (REPO_ROOT / 'code/src', REPO_ROOT / "code/src"):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))


@dataclass(frozen=True)
class DatasetBundle:
    X_source: np.ndarray
    y_source: np.ndarray
    loci_source: np.ndarray
    source_name: str
    X_target: np.ndarray
    y_target: np.ndarray
    loci_target: np.ndarray
    target_name: str
    feature_names: list[str]
    source_ids: np.ndarray | None = None
    target_ids: np.ndarray | None = None
    metadata: dict = field(default_factory=dict)


def split_target(loci: np.ndarray, seed: int, calibration_fraction: float = 0.2):
    """Fix a held-out locus split before selecting any shots, without reading labels."""
    unique = np.unique(loci.astype(str))
    if len(unique) < 3:
        raise ValueError("At least three target loci are required")
    order = np.random.RandomState(seed).permutation(unique)
    n_cal = min(len(unique) - 1, max(1, int(len(unique) * calibration_fraction)))
    mask = np.isin(loci, order[:n_cal])
    return np.flatnonzero(mask), np.flatnonzero(~mask)


def probe_order(loci: np.ndarray, pool: np.ndarray, seed: int) -> np.ndarray:
    """Select one random row per calibration locus in a label-independent nested order."""
    rng = np.random.RandomState(seed)
    shuffled = rng.permutation(pool)
    _, first = np.unique(loci[shuffled].astype(str), return_index=True)
    return shuffled[np.sort(first)]


def sample_probes(y_target, loci_target, k, seed):
    # Compatibility helper; the runner computes this split once across all seeds and k.
    pool, evaluation = split_target(np.asarray(loci_target), seed=20260909)
    order = probe_order(np.asarray(loci_target), pool, seed)
    if not 0 <= k <= len(order):
        raise ValueError(f"Need {k} distinct calibration loci, have {len(order)}")
    return order[:k], evaluation


def generate_synthetic_bundle(n_source=1200, n_target=400, n_features=12, seed=42):
    rng = np.random.RandomState(seed)
    weight = rng.normal(size=n_features) / np.sqrt(n_features)
    xs = rng.normal(size=(n_source, n_features)).astype(np.float32)
    xt = rng.normal(size=(n_target, n_features)).astype(np.float32)
    ys = 1 / (1 + np.exp(-(xs @ weight + rng.normal(0, 0.15, n_source))))
    yt = 0.6 / (1 + np.exp(-(xt @ weight * 0.7 - 0.8 + rng.normal(0, 0.15, n_target))))
    return DatasetBundle(
        xs,
        ys.astype(np.float32),
        np.array([f"s{i}" for i in range(n_source)]),
        "synthetic_source",
        xt,
        yt.astype(np.float32),
        np.array([f"t{i}" for i in range(n_target)]),
        "synthetic_target",
        [f"feat_{i}" for i in range(n_features)],
        np.array([f"s{i}" for i in range(n_source)]),
        np.array([f"t{i}" for i in range(n_target)]),
        {"synthetic": True},
    )


def load_dataset_bundle(repo_root: Path, config: dict, dry_run=False) -> DatasetBundle:
    if dry_run:
        return generate_synthetic_bundle()
    from tfm_pe.pipelines.generator_ranker.feature_encoding import (
        F1FeatureEncoder,
        encoded_feature_names,
    )

    path = Path(
        config.get(
            "data_path",
            repo_root / "data/prime_editing_training_wide_v1.1.parquet",
        )
    )
    if not path.is_absolute():
        path = repo_root / path
    if not path.is_file():
        raise FileNotFoundError(f"Real data required: {path}")
    df = pd.read_parquet(path)
    y = pd.to_numeric(df.editing_efficiency_fraction, errors="coerce")
    valid = y.notna() & np.isfinite(y) & y.between(0, 1) & df.target_locus_id.notna()

    def domain(spec):
        mask = valid.copy()
        for key, column in (
            ("dataset", "source_study"),
            ("cell", "cell_line"),
            ("system", "editor_system"),
        ):
            mask &= df[column].astype(str).str.casefold().eq(str(spec[key]).casefold())
        if str(spec["cell"]).upper() == "DLD1":
            raise ValueError("DLD1 is sealed and cannot be used in this experiment")
        selected = df.loc[mask].sort_values("observation_id").copy()
        if selected.empty:
            raise ValueError(f"No valid rows for {spec}")
        return selected

    source, target = domain(config["source_domain"]), domain(config["target_domain"])
    original_count = len(source)
    source = source[~source.target_locus_id.isin(target.target_locus_id)].copy()
    n_disjoint = len(source)
    limit = config.get("source_pool_size")
    if limit and len(source) > int(limit):
        # Only source labels are used for balancing the common source bank.
        bins = pd.qcut(source.editing_efficiency_fraction.rank(method="first"), 10, labels=False)
        rng = np.random.RandomState(config.get("source_seed", 17))
        queues = [rng.permutation(np.flatnonzero(bins.to_numpy() == b)) for b in range(10)]
        order = [q[j] for j in range(max(map(len, queues))) for q in queues if j < len(q)]
        source = source.iloc[order[: int(limit)]].sort_values("observation_id")
    if len(source) < config.get("context_size", 1000):
        raise ValueError("Not enough locus-disjoint source rows for the context budget")
    encoder = F1FeatureEncoder.fit(source)
    xs, xt = encoder.transform(source), encoder.transform(target)
    stat = path.stat()
    metadata = {
        "synthetic": False,
        "data_path": str(path),
        "data_size": stat.st_size,
        "data_mtime_ns": stat.st_mtime_ns,
        "source_before_locus_exclusion": original_count,
        "source_after_locus_exclusion": n_disjoint,
        "source_rows": len(source),
        "target_rows": len(target),
        "source_domain": config["source_domain"],
        "target_domain": config["target_domain"],
        "encoder": encoder.summary(),
    }
    return DatasetBundle(
        xs,
        source.editing_efficiency_fraction.to_numpy(np.float32),
        source.target_locus_id.astype(str).to_numpy(),
        str(config["source_domain"]),
        xt,
        target.editing_efficiency_fraction.to_numpy(np.float32),
        target.target_locus_id.astype(str).to_numpy(),
        str(config["target_domain"]),
        list(encoded_feature_names()),
        source.observation_id.astype(str).to_numpy(),
        target.observation_id.astype(str).to_numpy(),
        metadata,
    )
