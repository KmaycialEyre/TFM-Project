"""OptiPrime Supplementary Table 4: measured HEK293T/HeLa PE2 pairs.

Labels are percentages. Only sequence-derived lengths, GC fractions and fixed
design-category indicators are features. All other measured outcomes are excluded.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import GroupShuffleSplit

CATEGORIES = [
    'Contiguous SNPs', 'Endogenous', 'Indel, del', 'Indel, ins',
    'Non-contiguous SNPs', 'PAM SNP + indel, del', 'PAM SNP + indel, ins', 'Single SNP',
]
FEATURES = ['pbs_length', 'homology_length', 'spacer_gc', 'pbs_gc', 'homology_gc'] + [
    f'cat_{value}' for value in CATEGORIES
]
GROUP = 'Name, spacer-target'
SOURCE = 'HEK293T_PE2_editing'
TARGET = 'HeLa_PE2_editing'
FILENAME = '41587_2026_3261_MOESM3_ESM.xlsx'


def default_data_path(root: Path) -> Path:
    configured = os.environ.get('TFM_OPTIPRIME_DATA')
    if configured:
        return Path(configured)
    candidates = [
        root / 'data/expensive_cell_pe/raw/hsu_2026_optiprime' / FILENAME,
        root / 'workspace/xudongran/experiments/cheap_to_expensive_optimization/raw' / FILENAME,
    ]
    return next((p for p in candidates if p.is_file()), candidates[0])


def load_optiprime(path: str | Path) -> tuple[pd.DataFrame, dict]:
    path = Path(path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f'Real OptiPrime input missing: {path}; pass --data FILE.xlsx')
    if path.suffix.lower() == '.parquet':
        frame = pd.read_parquet(path)
    elif path.suffix.lower() == '.xlsx':
        frame = pd.read_excel(path, sheet_name='Supp Table 4 LibMMR')
    else:
        raise ValueError('Input must be the raw .xlsx or a paired .parquet table')
    required = ['ID', GROUP, SOURCE, TARGET, 'PBS', 'Homology arm',
                'Designed 5G pegRNA spacer', 'Design category']
    missing = set(required) - set(frame.columns)
    if missing:
        raise ValueError(f'Missing OptiPrime columns: {sorted(missing)}')
    total = len(frame)
    frame = frame.dropna(subset=[SOURCE, TARGET]).copy()
    if frame['ID'].isna().any() or frame['ID'].duplicated().any() or frame[GROUP].isna().any():
        raise ValueError('OptiPrime row IDs must be unique and locus groups must be present')
    for column in [SOURCE, TARGET]:
        if not np.isfinite(frame[column]).all() or not frame[column].between(0, 1).all():
            raise ValueError(f'{column} must contain measured fractions in [0, 1]')
    for column in ['PBS', 'Homology arm', 'Designed 5G pegRNA spacer']:
        if not frame[column].map(lambda x: isinstance(x, str) and bool(x.strip())).all():
            raise ValueError(f'Missing sequence in {column}; no invented sequence features')
    unexpected = set(frame['Design category'].unique()) - set(CATEGORIES)
    if unexpected:
        raise ValueError(f'Unknown design categories: {unexpected}')
    frame['pbs_length'] = frame['PBS'].str.len()
    frame['homology_length'] = frame['Homology arm'].str.len()
    for feature, sequence in [('spacer_gc', 'Designed 5G pegRNA spacer'),
                              ('pbs_gc', 'PBS'), ('homology_gc', 'Homology arm')]:
        upper = frame[sequence].str.upper()
        frame[feature] = (upper.str.count('G') + upper.str.count('C')) / upper.str.len()
    for category in CATEGORIES:
        frame[f'cat_{category}'] = (frame['Design category'] == category).astype(float)
    frame['candidate_id'] = frame['ID'].map(lambda x: f'optiprime_{x}')
    frame['source_percent'] = frame[SOURCE].astype(float) * 100
    frame['target_percent'] = frame[TARGET].astype(float) * 100
    frame = frame.sort_values('ID').reset_index(drop=True)
    if not np.isfinite(frame[FEATURES].to_numpy(dtype=float)).all():
        raise ValueError('Non-finite sequence features')
    return frame, {
        'dataset': 'OptiPrime Supplementary Table 4 LibMMR', 'synthetic': False,
        'input_path': str(path), 'input_sha256': hashlib.sha256(path.read_bytes()).hexdigest(),
        'source_cell': 'HEK293T PE2', 'target_cell': 'HeLa PE2',
        'label_unit': 'percent', 'raw_rows': total, 'paired_rows': len(frame),
        'excluded_unpaired_rows': total - len(frame), 'features': FEATURES,
        'group_column': GROUP, 'group_count': int(frame[GROUP].nunique()),
        'group_definition': 'spacer-target group; a group can contain multiple intended edits',
    }


def split_groups(frame: pd.DataFrame, seed: int, test_fraction: float = .25):
    """Whole loci held out from both source training and target adaptation."""
    splitter = GroupShuffleSplit(n_splits=1, test_size=test_fraction, random_state=seed)
    train, test = next(splitter.split(frame, groups=frame[GROUP]))
    if set(frame.iloc[train][GROUP]) & set(frame.iloc[test][GROUP]):
        raise RuntimeError('Source/adaptation and test loci overlap')
    return train, test


def eligible_pools(frame: pd.DataFrame, min_candidates: int = 30, max_loci: int = 0):
    if min_candidates < 1 or max_loci < 0:
        raise ValueError('Invalid pool limits')
    groups = [(str(name), part.reset_index(drop=True))
              for name, part in frame.groupby(GROUP, sort=True) if len(part) >= min_candidates]
    if not groups:
        raise ValueError('No eligible measured candidate pools')
    return groups[:max_loci] if max_loci else groups
