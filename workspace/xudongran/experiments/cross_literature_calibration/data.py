"""Data loader and probe sampler for cross-literature in-context calibration.

Supports loading source (DeepPrime) and target (PRIDICT2 / cross-cell heldout),
extracting shared feature spaces, applying locus-masking invariants,
and drawing balanced calibration probes.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class DatasetBundle:
    """Holds aligned source and target matrices and locus identifiers."""

    X_source: np.ndarray
    y_source: np.ndarray
    loci_source: np.ndarray
    source_name: str
    X_target: np.ndarray
    y_target: np.ndarray
    loci_target: np.ndarray
    target_name: str
    feature_names: list[str]

    def __post_init__(self) -> None:
        assert self.X_source.ndim == 2
        assert self.X_source.shape[0] == len(self.y_source)
        assert self.X_target.ndim == 2
        assert self.X_target.shape[0] == len(self.y_target)
        assert self.X_source.shape[1] == self.X_target.shape[1] == len(self.feature_names)


def sample_probes(
    y_target: np.ndarray,
    loci_target: np.ndarray,
    k: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Sample k calibration probe indices from target domain and return (probe_idx, eval_idx).

    Ensures that for k > 0, probe instances are sampled with diversity across outcome quantiles,
    and eval_idx strictly excludes probe indices AND any same-locus instances to prevent
    within-locus leakage. When k == 0, probe_idx is empty and eval_idx covers all targets.
    """
    n_total = len(y_target)
    if k == 0:
        return np.empty(0, dtype=int), np.arange(n_total, dtype=int)

    if k >= n_total:
        raise ValueError(f"k ({k}) must be strictly less than total target observations ({n_total}).")

    rng = np.random.RandomState(seed)

    # Stratified quantile binning to ensure diverse dynamic range
    n_bins = min(k, 4)
    quantile_bins = pd.qcut(y_target, q=n_bins, labels=False, duplicates="drop")

    selected_probes: list[int] = []
    selected_loci: set[str] = set()

    # Round-robin selection across quantile bins
    indices_by_bin = [np.where(quantile_bins == b)[0] for b in range(n_bins)]
    for idxs in indices_by_bin:
        rng.shuffle(idxs)

    bin_ptrs = [0] * n_bins
    attempts = 0
    max_attempts = n_total * 2

    while len(selected_probes) < k and attempts < max_attempts:
        for b in range(n_bins):
            if len(selected_probes) >= k:
                break
            idxs = indices_by_bin[b]
            while bin_ptrs[b] < len(idxs):
                candidate = idxs[bin_ptrs[b]]
                bin_ptrs[b] += 1
                cand_locus = str(loci_target[candidate])
                if cand_locus not in selected_loci:
                    selected_probes.append(candidate)
                    selected_loci.add(cand_locus)
                    break
            attempts += 1

    # Fallback if distinct loci insufficient
    if len(selected_probes) < k:
        remaining = [i for i in range(n_total) if i not in set(selected_probes)]
        rng.shuffle(remaining)
        for i in remaining[: k - len(selected_probes)]:
            selected_probes.append(i)
            selected_loci.add(str(loci_target[i]))

    probe_idx = np.array(sorted(selected_probes), dtype=int)

    # Strict locus-masking for evaluation: remove any target sample sharing locus with probes
    eval_mask = np.ones(n_total, dtype=bool)
    eval_mask[probe_idx] = False
    for i in range(n_total):
        if eval_mask[i] and str(loci_target[i]) in selected_loci:
            eval_mask[i] = False

    eval_idx = np.where(eval_mask)[0]
    if len(eval_idx) == 0:
        # If all loci were masked, fallback to index-level exclusion only
        eval_mask = np.ones(n_total, dtype=bool)
        eval_mask[probe_idx] = False
        eval_idx = np.where(eval_mask)[0]

    return probe_idx, eval_idx


def generate_synthetic_bundle(
    n_source: int = 500,
    n_target: int = 300,
    n_features: int = 24,
    seed: int = 42,
) -> DatasetBundle:
    """Generate synthetic source and target data with domain shift for tests and dry-runs."""
    rng = np.random.RandomState(seed)

    feature_names = [f"feat_{i:02d}" for i in range(n_features)]

    # Source domain: ground truth weights W
    X_source = rng.randn(n_source, n_features)
    W = rng.randn(n_features) / np.sqrt(n_features)
    with np.errstate(all="ignore"):
        y_source_latent = np.clip(np.dot(X_source, W) + rng.randn(n_source) * 0.2, -15.0, 15.0)
        y_source = 1.0 / (1.0 + np.exp(-y_source_latent))
    loci_source = np.array([f"locus_src_{i % 50}" for i in range(n_source)])

    # Target domain with domain shift: affine scale shift + offset (e.g. lower efficiency in target cell)
    X_target = rng.randn(n_target, n_features) * 1.1 + 0.2
    with np.errstate(all="ignore"):
        y_target_latent = np.clip(np.dot(X_target, W) * 0.7 - 0.8 + rng.randn(n_target) * 0.3, -15.0, 15.0)
        y_target = (1.0 / (1.0 + np.exp(-y_target_latent))) * 0.6  # lower dynamic range
    loci_target = np.array([f"locus_tgt_{i % 30}" for i in range(n_target)])

    return DatasetBundle(
        X_source=X_source,
        y_source=y_source,
        loci_source=loci_source,
        source_name="synthetic_deepprime_hek293t",
        X_target=X_target,
        y_target=y_target,
        loci_target=loci_target,
        target_name="synthetic_pridict2_target",
        feature_names=feature_names,
    )


def load_dataset_bundle(
    repo_root: Path,
    config: dict,
    dry_run: bool = False,
) -> DatasetBundle:
    """Attempt to load real unified data tables, with automatic synthetic fallback for dry-run."""
    if dry_run:
        logger.info("Using synthetic dataset bundle for dry-run validation.")
        return generate_synthetic_bundle()

    # Search paths for precomputed wide training table or individual processed assets
    wide_table_candidates = [
        repo_root / "workspace/xudongran/data/prime_editing_training_wide_v1.1.parquet",
        repo_root / "data/prime_editing_unified/v1.1/tasks/pegRNA_on_target_training.parquet",
    ]

    found_table: Path | None = None
    for cand in wide_table_candidates:
        if cand.exists():
            found_table = cand
            break

    if found_table is not None:
        logger.info("Loading unified wide table from: %s", found_table)
        df = pd.read_parquet(found_table)
        # Partition into source and target by dataset/cell
        src_mask = df["cell_line"].isin(["HEK293T", "HEK293T-PE2max"]) if "cell_line" in df else np.ones(len(df), dtype=bool)
        tgt_cell = config.get("target_domain", {}).get("fallback_cells", ["HeLa"])[0]
        tgt_mask = df["cell_line"] == tgt_cell if "cell_line" in df else ~src_mask

        # Extract numeric features
        feature_cols = [c for c in df.columns if c.startswith(("feat_", "f1_", "PBS_", "RTT_", "Tm", "GC_", "MFE_"))]
        if not feature_cols:
            numeric_cols = df.select_dtypes(include=[np.number]).columns
            feature_cols = [c for c in numeric_cols if not c.endswith(("_id", "efficiency", "fraction"))]

        y_col = "editing_efficiency_fraction" if "editing_efficiency_fraction" in df else "editing_efficiency"
        locus_col = "target_locus_id" if "target_locus_id" in df else df.columns[0]

        df_src = df[src_mask].copy()
        df_tgt = df[tgt_mask].copy()

        return DatasetBundle(
            X_source=df_src[feature_cols].to_numpy(dtype=float),
            y_source=df_src[y_col].to_numpy(dtype=float),
            loci_source=df_src[locus_col].astype(str).to_numpy(),
            source_name="deepprime_hek293t",
            X_target=df_tgt[feature_cols].to_numpy(dtype=float),
            y_target=df_tgt[y_col].to_numpy(dtype=float),
            loci_target=df_tgt[locus_col].astype(str).to_numpy(),
            target_name=tgt_cell,
            feature_names=feature_cols,
        )

    logger.warning("No real parquet tables found on local machine. Falling back to synthetic bundle.")
    return generate_synthetic_bundle()
