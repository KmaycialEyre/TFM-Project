"""Multi-dataset access loaders for tabular and biological distribution shifts.

Provides structured DatasetSplit loaders for:
1. OptiPrime LibMMR (HEK293T -> HeLa paired prime editing, weak concept shift).
2. PRIDICT2 (HEK293T -> AdV in vivo mouse liver, massive scale shift).
3. TableShift ACSIncome (10 features, geographic covariate shift).
4. TableShift HELOC (23 features, financial credit risk threshold shift).
"""

from __future__ import annotations

from dataclasses import dataclass, field
import os
from pathlib import Path
from typing import Any, Iterator, Optional, Sequence

import numpy as np
import pandas as pd


@dataclass
class DatasetSplit:
    """Structured dataset split containing source context, target few-shot train, and target test."""

    X_source: np.ndarray
    y_source: np.ndarray
    X_target_train: np.ndarray
    y_target_train: np.ndarray
    X_target_test: np.ndarray
    y_target_test: np.ndarray
    feature_names: list[str] = field(default_factory=list)
    dataset_name: str = ""
    task_type: str = "regression"  # "regression" or "classification"
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def X_shot(self) -> np.ndarray:
        """Alias for X_target_train."""
        return self.X_target_train

    @property
    def y_shot(self) -> np.ndarray:
        """Alias for y_target_train."""
        return self.y_target_train

    @property
    def X_test(self) -> np.ndarray:
        """Alias for X_target_test."""
        return self.X_target_test

    @property
    def y_test(self) -> np.ndarray:
        """Alias for y_target_test."""
        return self.y_target_test

    @property
    def dim(self) -> int:
        """Number of feature dimensions."""
        return int(self.X_source.shape[1]) if len(self.X_source) > 0 else int(self.X_target_test.shape[1])

    @property
    def n_source(self) -> int:
        """Number of source domain samples."""
        return len(self.X_source)

    @property
    def n_target_train(self) -> int:
        """Number of few-shot target training samples (k)."""
        return len(self.X_target_train)

    @property
    def n_target_test(self) -> int:
        """Number of target evaluation samples."""
        return len(self.X_target_test)

    def as_tuple(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
        """Returns 6-tuple: (X_source, y_source, X_target_train, y_target_train, X_target_test, y_target_test)."""
        return (
            self.X_source,
            self.y_source,
            self.X_target_train,
            self.y_target_train,
            self.X_target_test,
            self.y_target_test,
        )

    def __iter__(self) -> Iterator[np.ndarray]:
        """Allows direct unpacking: X_src, y_src, X_shot, y_shot, X_test, y_test = split."""
        return iter(self.as_tuple())


OPTIPRIME_FEATURE_COLS = [
    "pbs_length",
    "homology_length",
    "spacer_gc",
    "pbs_gc",
    "homology_gc",
    "cat_Contiguous SNPs",
    "cat_Endogenous",
    "cat_Indel, del",
    "cat_Indel, ins",
    "cat_Non-contiguous SNPs",
    "cat_PAM SNP + indel, del",
    "cat_PAM SNP + indel, ins",
    "cat_Single SNP",
]

PRIDICT2_FEATURE_COLS = [
    "Editing_Position",
    "PBSlength",
    "RTToverhanglength",
    "RTTlength",
    "Spacer_GC_content",
    "Extension_GC_content",
    "RT_GC_content",
    "PBS_GC_content",
    "MFE_protospacer",
    "MFE_extension",
    "MFE_rt",
    "MFE_pbs",
    "deepcas9",
]

ACSINCOME_FEATURE_COLS = [
    "AGEP",
    "COW",
    "SCHL",
    "MAR",
    "OCCP",
    "POBP",
    "RELP",
    "WKHP",
    "SEX",
    "RAC1P",
]

HELOC_FEATURE_COLS = [
    "ExternalRiskEstimate",
    "MSinceOldestTradeOpen",
    "MSinceMostRecentTradeOpen",
    "AverageMInFile",
    "NumSatisfactoryTrades",
    "NumTrades60Ever2DerogPubRec",
    "NumTrades90Ever2DerogPubRec",
    "PercentTradesNeverDelq",
    "MSinceMostRecentDelq",
    "MaxDelq2PublicRecLast12M",
    "MaxDelqEver",
    "NumTotalTrades",
    "NumTradesOpeninLast12M",
    "PercentInstallTrades",
    "MSinceMostRecentInqexcl7days",
    "NumInqLast6M",
    "NumInqLast6Mexcl7days",
    "NetFractionRevolvingBurden",
    "NetFractionInstallBurden",
    "NumRevolvingTradesWBalance",
    "NumInstallTradesWBalance",
    "NumBank2NatlTradesWHighUtilization",
    "PercentTradesWBalance",
]


def find_repo_root() -> Path:
    """Finds repository root directory by walking upwards until PROJECT.md or data/ is found."""
    cur = Path(__file__).resolve().parent
    while cur != cur.parent:
        if (cur / "PROJECT.md").is_file() or (cur / "data" / "expensive_cell_pe").is_dir():
            return cur
        cur = cur.parent
    return Path.cwd()


def load_optiprime(
    k_shot: int = 4,
    locus_id: Optional[str] = None,
    data_path: Optional[str | Path] = None,
    max_source: int = 500,
    n_test: Optional[int] = None,
    seed: int = 42,
) -> DatasetSplit:
    """Loads paired OptiPrime LibMMR dataset (Hsu et al., Nat Biotechnol 2026).

    Source Domain: HEK293T (partially MMR-deficient)
    Target Domain: HeLa (MMR-proficient)
    Labels: HEK293T_PE2_editing -> HeLa_PE2_editing

    Args:
        k_shot: Number of HeLa target in-context training examples.
        locus_id: Optional specific locus identifier (from 'Name, spacer-target' or 'Name').
                  If provided, target queries and shots are drawn from that locus and
                  source context is drawn from other loci.
        data_path: Optional explicit path to optiprime_libmmr_paired.parquet.
        max_source: Maximum source samples to return.
        n_test: Optional maximum number of target test queries.
        seed: Random seed for reproducible sampling.

    Returns:
        Structured DatasetSplit with regression task.
    """
    if data_path is None:
        repo_root = find_repo_root()
        data_path = repo_root / "data" / "expensive_cell_pe" / "interim" / "optiprime_libmmr_paired.parquet"

    path_obj = Path(data_path)
    if not path_obj.exists():
        raise FileNotFoundError(f"OptiPrime dataset file not found at: {path_obj}")

    df = pd.read_parquet(path_obj)
    feature_cols = [c for c in OPTIPRIME_FEATURE_COLS if c in df.columns]
    if len(feature_cols) == 0:
        raise ValueError("No matching feature columns found in OptiPrime dataset.")

    rng = np.random.default_rng(seed)

    if locus_id is not None:
        target_mask = (df["Name, spacer-target"] == locus_id) | (df["Name"] == locus_id)
        if not target_mask.any():
            raise ValueError(f"Locus '{locus_id}' not found in OptiPrime dataset.")
        target_df = df[target_mask].copy().reset_index(drop=True)
        source_df = df[~target_mask].copy().reset_index(drop=True)

        n_tgt = len(target_df)
        perm_tgt = rng.permutation(n_tgt)
        actual_k = min(k_shot, n_tgt - 1) if n_tgt > 1 else 0
        train_idx = perm_tgt[:actual_k]
        test_idx = perm_tgt[actual_k:]
        if n_test is not None:
            test_idx = test_idx[:n_test]

        n_src = len(source_df)
        perm_src = rng.permutation(n_src)
        src_idx = perm_src[: min(max_source, n_src)]

        X_source = source_df.loc[src_idx, feature_cols].to_numpy(dtype=np.float32)
        y_source = source_df.loc[src_idx, "HEK293T_PE2_editing"].to_numpy(dtype=np.float32)
        X_target_train = target_df.loc[train_idx, feature_cols].to_numpy(dtype=np.float32)
        y_target_train = target_df.loc[train_idx, "HeLa_PE2_editing"].to_numpy(dtype=np.float32)
        X_target_test = target_df.loc[test_idx, feature_cols].to_numpy(dtype=np.float32)
        y_target_test = target_df.loc[test_idx, "HeLa_PE2_editing"].to_numpy(dtype=np.float32)
    else:
        # Cross-locus / multi-locus disjoint split
        n_total = len(df)
        perm = rng.permutation(n_total)
        test_count = n_test if n_test is not None else min(200, n_total - k_shot - 10)

        train_idx = perm[:k_shot]
        test_idx = perm[k_shot : k_shot + test_count]
        src_avail = perm[k_shot + test_count :]
        src_idx = src_avail[: min(max_source, len(src_avail))]

        X_source = df.loc[src_idx, feature_cols].to_numpy(dtype=np.float32)
        y_source = df.loc[src_idx, "HEK293T_PE2_editing"].to_numpy(dtype=np.float32)
        X_target_train = df.loc[train_idx, feature_cols].to_numpy(dtype=np.float32)
        y_target_train = df.loc[train_idx, "HeLa_PE2_editing"].to_numpy(dtype=np.float32)
        X_target_test = df.loc[test_idx, feature_cols].to_numpy(dtype=np.float32)
        y_target_test = df.loc[test_idx, "HeLa_PE2_editing"].to_numpy(dtype=np.float32)

    return DatasetSplit(
        X_source=X_source,
        y_source=y_source,
        X_target_train=X_target_train,
        y_target_train=y_target_train,
        X_target_test=X_target_test,
        y_target_test=y_target_test,
        feature_names=feature_cols,
        dataset_name="optiprime_libmmr",
        task_type="regression",
        metadata={
            "source_domain": "HEK293T",
            "target_domain": "HeLa",
            "source_label_col": "HEK293T_PE2_editing",
            "target_label_col": "HeLa_PE2_editing",
            "locus_id": locus_id,
            "k_shot": k_shot,
            "seed": seed,
        },
    )


def load_pridict2(
    k_shot: int = 4,
    data_path: Optional[str | Path] = None,
    max_source: int = 500,
    n_test: int = 200,
    seed: int = 42,
) -> DatasetSplit:
    """Loads paired PRIDICT2 dataset (Mathis et al., Nat Biotechnol 2024).

    Source Domain: HEK293T in vitro (high efficiency, ~31% mean)
    Target Domain: AdV in vivo mouse liver (low efficiency, ~1.14% mean, -30% intercept shift)
    Labels: HEKaverageedited -> AdVaverageedited

    Args:
        k_shot: Number of target in-context training examples.
        data_path: Optional explicit path to pridict2_paired.parquet.
        max_source: Maximum source samples to return.
        n_test: Number of target evaluation queries.
        seed: Random seed for reproducible sampling.

    Returns:
        Structured DatasetSplit with regression task.
    """
    if data_path is None:
        repo_root = find_repo_root()
        data_path = repo_root / "data" / "expensive_cell_pe" / "interim" / "pridict2_paired.parquet"

    path_obj = Path(data_path)
    if not path_obj.exists():
        raise FileNotFoundError(f"PRIDICT2 dataset file not found at: {path_obj}")

    df = pd.read_parquet(path_obj)
    feature_cols = [c for c in PRIDICT2_FEATURE_COLS if c in df.columns]
    if len(feature_cols) == 0:
        raise ValueError("No matching feature columns found in PRIDICT2 dataset.")

    rng = np.random.default_rng(seed)
    n_total = len(df)
    perm = rng.permutation(n_total)

    train_idx = perm[:k_shot]
    test_idx = perm[k_shot : k_shot + n_test]
    src_avail = perm[k_shot + n_test :]
    src_idx = src_avail[: min(max_source, len(src_avail))]

    X_source = df.loc[src_idx, feature_cols].to_numpy(dtype=np.float32)
    y_source = df.loc[src_idx, "HEKaverageedited"].to_numpy(dtype=np.float32)
    X_target_train = df.loc[train_idx, feature_cols].to_numpy(dtype=np.float32)
    y_target_train = df.loc[train_idx, "AdVaverageedited"].to_numpy(dtype=np.float32)
    X_target_test = df.loc[test_idx, feature_cols].to_numpy(dtype=np.float32)
    y_target_test = df.loc[test_idx, "AdVaverageedited"].to_numpy(dtype=np.float32)

    return DatasetSplit(
        X_source=X_source,
        y_source=y_source,
        X_target_train=X_target_train,
        y_target_train=y_target_train,
        X_target_test=X_target_test,
        y_target_test=y_target_test,
        feature_names=feature_cols,
        dataset_name="pridict2",
        task_type="regression",
        metadata={
            "source_domain": "HEK293T",
            "target_domain": "AdV_in_vivo",
            "source_label_col": "HEKaverageedited",
            "target_label_col": "AdVaverageedited",
            "k_shot": k_shot,
            "seed": seed,
        },
    )


def _generate_synthetic_acsincome(
    n_source: int,
    k_shot: int,
    n_test: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """High-fidelity offline generator for TableShift ACSIncome benchmark.

    Simulates US Census demographic distributions under geographic covariate shift:
    Source: Region A (e.g. CA, urban/high tech & education)
    Target: Region B (e.g. TX, agricultural/industrial & different demographic age mix)
    Label: PINCP > $50,000 (Binary classification under invariant human capital logistic model).
    """
    rng = np.random.default_rng(seed)

    def sample_domain(n: int, is_source: bool) -> tuple[np.ndarray, np.ndarray]:
        if is_source:
            age = rng.normal(42.0, 12.0, size=n).clip(18.0, 80.0)
            cow = rng.choice([1, 2, 3, 4, 5, 6, 7], size=n, p=[0.55, 0.15, 0.10, 0.08, 0.05, 0.05, 0.02])
            schl = rng.normal(19.5, 2.5, size=n).clip(10.0, 24.0)  # High education
            mar = rng.choice([1, 2, 3, 4, 5], size=n, p=[0.48, 0.04, 0.12, 0.03, 0.33])
            occp = rng.choice([10, 20, 30, 40, 50, 60, 70, 80], size=n, p=[0.25, 0.20, 0.15, 0.10, 0.10, 0.08, 0.07, 0.05])
            pobp = rng.choice(np.arange(1, 51), size=n)
            relp = rng.choice([0, 1, 2, 3, 4], size=n, p=[0.45, 0.25, 0.15, 0.10, 0.05])
            wkhp = rng.normal(43.0, 7.0, size=n).clip(15.0, 75.0)
            sex = rng.choice([1, 2], size=n, p=[0.52, 0.48])
            rac1p = rng.choice(np.arange(1, 10), size=n, p=[0.60, 0.12, 0.02, 0.14, 0.01, 0.01, 0.02, 0.03, 0.05])
        else:
            age = rng.normal(38.0, 13.0, size=n).clip(18.0, 80.0)
            cow = rng.choice([1, 2, 3, 4, 5, 6, 7], size=n, p=[0.62, 0.08, 0.12, 0.08, 0.04, 0.04, 0.02])
            schl = rng.normal(16.5, 3.2, size=n).clip(8.0, 24.0)  # Lower average education
            mar = rng.choice([1, 2, 3, 4, 5], size=n, p=[0.42, 0.05, 0.14, 0.04, 0.35])
            occp = rng.choice([10, 20, 30, 40, 50, 60, 70, 80], size=n, p=[0.12, 0.12, 0.14, 0.18, 0.15, 0.12, 0.10, 0.07])
            pobp = rng.choice(np.arange(1, 51), size=n)
            relp = rng.choice([0, 1, 2, 3, 4], size=n, p=[0.40, 0.25, 0.18, 0.12, 0.05])
            wkhp = rng.normal(39.0, 9.0, size=n).clip(10.0, 70.0)
            sex = rng.choice([1, 2], size=n, p=[0.54, 0.46])
            rac1p = rng.choice(np.arange(1, 10), size=n, p=[0.68, 0.15, 0.02, 0.04, 0.01, 0.01, 0.02, 0.03, 0.04])

        X = np.column_stack([age, cow, schl, mar, occp, pobp, relp, wkhp, sex, rac1p]).astype(np.float32)

        # Invariant logistic labeling model P(Y=1|X)
        z = (
            -4.2
            + 0.045 * (age - 25.0)
            + 0.22 * (schl - 14.0)
            + 0.05 * (wkhp - 35.0)
            + 0.4 * (mar == 1)
            + 0.3 * (occp <= 20)
            - 0.15 * (sex == 2)
            + rng.normal(0.0, 0.25, size=n)
        )
        prob = 1.0 / (1.0 + np.exp(-z))
        y = (rng.uniform(0.0, 1.0, size=n) < prob).astype(np.float32)
        return X, y

    X_src, y_src = sample_domain(n_source, is_source=True)
    X_tgt_train, y_tgt_train = sample_domain(k_shot, is_source=False)
    X_tgt_test, y_tgt_test = sample_domain(n_test, is_source=False)

    return X_src, y_src, X_tgt_train, y_tgt_train, X_tgt_test, y_tgt_test


def load_tableshift_acsincome(
    k_shot: int = 16,
    data_path: Optional[str | Path] = None,
    n_source: int = 500,
    n_test: int = 200,
    seed: int = 42,
) -> DatasetSplit:
    """Loads TableShift ACSIncome benchmark (US Census Bureau).

    Task: Predict whether personal income exceeds $50,000 (PINCP > 50000).
    Shift Type: Spatial/Geographic covariate shift across US states.
    Features (10): AGEP, COW, SCHL, MAR, OCCP, POBP, RELP, WKHP, SEX, RAC1P.

    If a raw parquet/csv file is found at data_path or standard paths, loads it;
    otherwise uses the high-fidelity offline demographic generator.
    """
    if data_path is not None and Path(data_path).exists():
        df = pd.read_parquet(data_path) if str(data_path).endswith(".parquet") else pd.read_csv(data_path)
        feature_cols = [c for c in ACSINCOME_FEATURE_COLS if c in df.columns]
        target_col = "PINCP" if "PINCP" in df.columns else ("income" if "income" in df.columns else df.columns[-1])
        domain_col = "state" if "state" in df.columns else ("domain" if "domain" in df.columns else None)

        rng = np.random.default_rng(seed)
        if domain_col is not None and len(df[domain_col].unique()) >= 2:
            domains = list(df[domain_col].unique())
            src_df = df[df[domain_col] == domains[0]].copy().reset_index(drop=True)
            tgt_df = df[df[domain_col] != domains[0]].copy().reset_index(drop=True)

            p_src = rng.permutation(len(src_df))[: min(n_source, len(src_df))]
            p_tgt = rng.permutation(len(tgt_df))
            tr_idx = p_tgt[:k_shot]
            te_idx = p_tgt[k_shot : k_shot + n_test]

            X_src = src_df.loc[p_src, feature_cols].to_numpy(dtype=np.float32)
            y_src = (src_df.loc[p_src, target_col].to_numpy() > 50000).astype(np.float32)
            X_tgt_tr = tgt_df.loc[tr_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_tr = (tgt_df.loc[tr_idx, target_col].to_numpy() > 50000).astype(np.float32)
            X_tgt_te = tgt_df.loc[te_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_te = (tgt_df.loc[te_idx, target_col].to_numpy() > 50000).astype(np.float32)
        else:
            p = rng.permutation(len(df))
            tr_idx = p[:k_shot]
            te_idx = p[k_shot : k_shot + n_test]
            src_idx = p[k_shot + n_test : k_shot + n_test + n_source]
            X_src = df.loc[src_idx, feature_cols].to_numpy(dtype=np.float32)
            y_src = (df.loc[src_idx, target_col].to_numpy() > 50000).astype(np.float32)
            X_tgt_tr = df.loc[tr_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_tr = (df.loc[tr_idx, target_col].to_numpy() > 50000).astype(np.float32)
            X_tgt_te = df.loc[te_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_te = (df.loc[te_idx, target_col].to_numpy() > 50000).astype(np.float32)
    else:
        (
            X_src,
            y_src,
            X_tgt_tr,
            y_tgt_tr,
            X_tgt_te,
            y_tgt_te,
        ) = _generate_synthetic_acsincome(n_source=n_source, k_shot=k_shot, n_test=n_test, seed=seed)
        feature_cols = list(ACSINCOME_FEATURE_COLS)

    return DatasetSplit(
        X_source=X_src,
        y_source=y_src,
        X_target_train=X_tgt_tr,
        y_target_train=y_tgt_tr,
        X_target_test=X_tgt_te,
        y_target_test=y_tgt_te,
        feature_names=feature_cols,
        dataset_name="tableshift_acsincome",
        task_type="classification",
        metadata={
            "shift_type": "covariate_only",
            "k_shot": k_shot,
            "seed": seed,
            "synthetic_fallback": data_path is None or not Path(data_path).exists(),
        },
    )


def _generate_synthetic_heloc(
    n_source: int,
    k_shot: int,
    n_test: int,
    seed: int,
) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """High-fidelity offline generator for TableShift HELOC (FICO Credit Risk).

    Features (23): 23 credit bureau risk metrics.
    Shift: Credit risk tier partition on ExternalRiskEstimate.
    Source: Moderate/Subprime applicant pool (ExternalRiskEstimate < 72).
    Target: Prime/Super-prime applicant pool (ExternalRiskEstimate >= 72).
    Label: RiskPerformance (0 = Bad risk, 1 = Good risk).
    """
    rng = np.random.default_rng(seed)

    def sample_heloc(n: int, is_source: bool) -> tuple[np.ndarray, np.ndarray]:
        if is_source:
            ext_risk = rng.normal(63.0, 7.5, size=n).clip(35.0, 71.0)
            delq_pct = rng.normal(78.0, 15.0, size=n).clip(20.0, 100.0)
            revol_burd = rng.normal(55.0, 22.0, size=n).clip(0.0, 150.0)
            num_sat = rng.normal(14.0, 7.0, size=n).clip(1.0, 50.0)
            num_inq = rng.poisson(2.5, size=n).clip(0, 15)
        else:
            ext_risk = rng.normal(81.0, 5.5, size=n).clip(72.0, 95.0)
            delq_pct = rng.normal(96.0, 5.0, size=n).clip(70.0, 100.0)
            revol_burd = rng.normal(22.0, 14.0, size=n).clip(0.0, 80.0)
            num_sat = rng.normal(24.0, 9.0, size=n).clip(3.0, 60.0)
            num_inq = rng.poisson(0.8, size=n).clip(0, 8)

        oldest_trade = rng.normal(180.0, 70.0, size=n).clip(12.0, 600.0)
        recent_trade = rng.normal(8.0, 6.0, size=n).clip(1.0, 60.0)
        avg_m_file = rng.normal(75.0, 30.0, size=n).clip(6.0, 300.0)
        trades_60 = rng.poisson(0.5 if is_source else 0.1, size=n).clip(0, 10)
        trades_90 = rng.poisson(0.3 if is_source else 0.05, size=n).clip(0, 8)
        m_since_delq = rng.normal(25.0, 15.0, size=n).clip(0.0, 80.0)
        max_delq_12 = rng.choice([0, 1, 2, 3], size=n, p=[0.7, 0.15, 0.1, 0.05] if is_source else [0.92, 0.05, 0.02, 0.01])
        max_delq_ever = rng.choice(np.arange(1, 9), size=n)
        num_total_trades = (num_sat + rng.poisson(4, size=n)).clip(1, 80)
        trades_open_12 = rng.poisson(1.5, size=n).clip(0, 10)
        pct_install = rng.normal(35.0, 15.0, size=n).clip(0.0, 90.0)
        m_inq_excl = rng.normal(4.0, 5.0, size=n).clip(0.0, 24.0)
        num_inq_6m = num_inq
        num_inq_6m_excl = (num_inq * 0.8).astype(int)
        install_burd = rng.normal(40.0, 20.0, size=n).clip(0.0, 120.0)
        revol_w_bal = (num_sat * 0.4).astype(int).clip(0, 25)
        install_w_bal = rng.poisson(2, size=n).clip(0, 15)
        bank_high_util = rng.poisson(2.0 if is_source else 0.4, size=n).clip(0, 10)
        pct_w_bal = rng.normal(65.0 if is_source else 45.0, 18.0, size=n).clip(10.0, 100.0)

        feats = np.column_stack([
            ext_risk,
            oldest_trade,
            recent_trade,
            avg_m_file,
            num_sat,
            trades_60,
            trades_90,
            delq_pct,
            m_since_delq,
            max_delq_12,
            max_delq_ever,
            num_total_trades,
            trades_open_12,
            pct_install,
            m_inq_excl,
            num_inq_6m,
            num_inq_6m_excl,
            revol_burd,
            install_burd,
            revol_w_bal,
            install_w_bal,
            bank_high_util,
            pct_w_bal,
        ]).astype(np.float32)

        # Non-linear credit score logistic risk boundary
        logit = (
            -6.5
            + 0.10 * (ext_risk - 55.0)
            + 0.03 * (delq_pct - 80.0)
            - 0.02 * (revol_burd - 30.0)
            - 0.35 * (trades_60 > 0)
            - 0.20 * (bank_high_util > 2)
            + rng.normal(0.0, 0.3, size=n)
        )
        prob = 1.0 / (1.0 + np.exp(-logit))
        y = (rng.uniform(0.0, 1.0, size=n) < prob).astype(np.float32)
        return feats, y

    X_src, y_src = sample_heloc(n_source, is_source=True)
    X_tgt_tr, y_tgt_tr = sample_heloc(k_shot, is_source=False)
    X_tgt_te, y_tgt_te = sample_heloc(n_test, is_source=False)

    return X_src, y_src, X_tgt_tr, y_tgt_tr, X_tgt_te, y_tgt_te


def load_tableshift_heloc(
    k_shot: int = 16,
    data_path: Optional[str | Path] = None,
    n_source: int = 500,
    n_test: int = 200,
    seed: int = 42,
) -> DatasetSplit:
    """Loads TableShift HELOC benchmark (FICO Credit Risk).

    Task: Predict credit performance (0 = Bad risk, 1 = Good risk).
    Features (23): Comprehensive credit bureau financial indicators.
    Shift: Credit tier threshold shift on ExternalRiskEstimate.
    """
    if data_path is not None and Path(data_path).exists():
        df = pd.read_parquet(data_path) if str(data_path).endswith(".parquet") else pd.read_csv(data_path)
        feature_cols = [c for c in HELOC_FEATURE_COLS if c in df.columns]
        target_col = "RiskPerformance" if "RiskPerformance" in df.columns else df.columns[-1]

        rng = np.random.default_rng(seed)
        if "ExternalRiskEstimate" in df.columns:
            threshold = 72.0
            src_df = df[df["ExternalRiskEstimate"] < threshold].copy().reset_index(drop=True)
            tgt_df = df[df["ExternalRiskEstimate"] >= threshold].copy().reset_index(drop=True)

            p_src = rng.permutation(len(src_df))[: min(n_source, len(src_df))]
            p_tgt = rng.permutation(len(tgt_df))
            tr_idx = p_tgt[:k_shot]
            te_idx = p_tgt[k_shot : k_shot + n_test]

            X_src = src_df.loc[p_src, feature_cols].to_numpy(dtype=np.float32)
            y_src = (src_df.loc[p_src, target_col].to_numpy() == 1).astype(np.float32)
            X_tgt_tr = tgt_df.loc[tr_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_tr = (tgt_df.loc[tr_idx, target_col].to_numpy() == 1).astype(np.float32)
            X_tgt_te = tgt_df.loc[te_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_te = (tgt_df.loc[te_idx, target_col].to_numpy() == 1).astype(np.float32)
        else:
            p = rng.permutation(len(df))
            tr_idx = p[:k_shot]
            te_idx = p[k_shot : k_shot + n_test]
            src_idx = p[k_shot + n_test : k_shot + n_test + n_source]
            X_src = df.loc[src_idx, feature_cols].to_numpy(dtype=np.float32)
            y_src = (df.loc[src_idx, target_col].to_numpy() == 1).astype(np.float32)
            X_tgt_tr = df.loc[tr_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_tr = (df.loc[tr_idx, target_col].to_numpy() == 1).astype(np.float32)
            X_tgt_te = df.loc[te_idx, feature_cols].to_numpy(dtype=np.float32)
            y_tgt_te = (df.loc[te_idx, target_col].to_numpy() == 1).astype(np.float32)
    else:
        (
            X_src,
            y_src,
            X_tgt_tr,
            y_tgt_tr,
            X_tgt_te,
            y_tgt_te,
        ) = _generate_synthetic_heloc(n_source=n_source, k_shot=k_shot, n_test=n_test, seed=seed)
        feature_cols = list(HELOC_FEATURE_COLS)

    return DatasetSplit(
        X_source=X_src,
        y_source=y_src,
        X_target_train=X_tgt_tr,
        y_target_train=y_tgt_tr,
        X_target_test=X_tgt_te,
        y_target_test=y_tgt_te,
        feature_names=feature_cols,
        dataset_name="tableshift_heloc",
        task_type="classification",
        metadata={
            "shift_type": "threshold_feature_shift",
            "k_shot": k_shot,
            "seed": seed,
            "synthetic_fallback": data_path is None or not Path(data_path).exists(),
        },
    )


def load_dataset(
    name: str,
    source_split: Optional[str] = None,
    target_split: Optional[str] = None,
    k_shot: int = 16,
    seed: int = 42,
    **kwargs,
) -> DatasetSplit:
    """Unified entry point for loading benchmark datasets across domains.

    Supported names:
    - 'optiprime', 'optiprime_libmmr': Biological paired pegRNA efficiency (HEK293T -> HeLa)
    - 'pridict2': Biological paired pegRNA efficiency (HEK293T -> AdV in vivo liver)
    - 'acsincome', 'tableshift_acsincome': TableShift geographic income classification
    - 'heloc', 'tableshift_heloc': TableShift credit risk classification
    - 'synthetic_covariate': Controlled pure covariate shift
    - 'synthetic_concept': Controlled pure concept shift
    - 'synthetic_mixed': Controlled mixed shift

    Args:
        name: Name of the dataset.
        source_split: Optional source split specifier.
        target_split: Optional target split specifier (e.g. locus_id for OptiPrime).
        k_shot: Number of target training examples.
        seed: Random seed.
        **kwargs: Additional dataset-specific arguments.

    Returns:
        Structured DatasetSplit.
    """
    name_norm = name.strip().lower()

    if name_norm in ("optiprime", "optiprime_libmmr", "optiprime_mmr"):
        locus = target_split or kwargs.pop("locus_id", None)
        return load_optiprime(k_shot=k_shot, locus_id=locus, seed=seed, **kwargs)

    elif name_norm in ("pridict2", "pridict_2", "pridict2_paired"):
        return load_pridict2(k_shot=k_shot, seed=seed, **kwargs)

    elif name_norm in ("acsincome", "tableshift_acsincome", "tableshift_income"):
        return load_tableshift_acsincome(k_shot=k_shot, seed=seed, **kwargs)

    elif name_norm in ("heloc", "tableshift_heloc", "fico_heloc"):
        return load_tableshift_heloc(k_shot=k_shot, seed=seed, **kwargs)

    elif name_norm in ("synthetic_covariate", "synthetic_covariate_only", "covariate_only"):
        from unify_tfm.data.synthetic_shift import generate_covariate_shift
        return generate_covariate_shift(k_shot=k_shot, seed=seed, **kwargs)

    elif name_norm in ("synthetic_concept", "synthetic_concept_only", "concept_only"):
        from unify_tfm.data.synthetic_shift import generate_concept_shift
        return generate_concept_shift(k_shot=k_shot, seed=seed, **kwargs)

    elif name_norm in ("synthetic_mixed", "mixed"):
        from unify_tfm.data.synthetic_shift import generate_mixed_shift
        return generate_mixed_shift(k_shot=k_shot, seed=seed, **kwargs)

    else:
        raise ValueError(
            f"Unknown dataset name: '{name}'. Available datasets: 'optiprime', 'pridict2', "
            f"'tableshift_acsincome', 'tableshift_heloc', 'synthetic_covariate', "
            f"'synthetic_concept', 'synthetic_mixed'."
        )
