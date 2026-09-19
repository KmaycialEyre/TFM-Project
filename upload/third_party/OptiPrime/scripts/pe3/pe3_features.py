import logging
from pathlib import Path
from typing import List

import numpy as np
import pandas as pd
from rs3.seq import predict_seq as rs3_predict

MEAN_RATE_IDXS: List[int] = [0, 2, 4, 5, 7, 8]
FEATURES: List[str] = (['nick_offset', 'hom_offset', 'PE3b', 'pe_type', 'cell_type'] +
                       [f'mean_{i}' for i in MEAN_RATE_IDXS] +
                       ['mean_pred', 'nsg_RS3', 'DeepSpCas9'])
CATEGORICAL_FEATURES: List[str] = ['pe_type', 'cell_type']


def _mean_log_rates(gmats: np.ndarray) -> np.ndarray:
    g_i, g_j = gmats[0, 0, :, :].nonzero()
    mask = (g_i != g_j) & (g_i < 6)
    log_rates = np.log(gmats[:, :, g_i[mask], g_j[mask]])  # (n_models, n_pegrnas, n_rates)
    return log_rates.mean(axis=0)  # (n_pegrnas, n_rates)


def build_features(opti_dir: Path,
                   nsg_df: pd.DataFrame,
                   experiments_df: pd.DataFrame) -> pd.DataFrame:
    opti_dir = Path(opti_dir)
    logging.info(f'Building PE3 features from {opti_dir}')

    # --- pegRNA-level OptiPrime features ---
    joined = pd.read_csv(opti_dir / 'joined_df.csv', index_col=0)
    preds = pd.read_csv(opti_dir / 'predictions.csv', index_col=0)
    gmats = np.load(opti_dir / 'gmats.npy')
    assert len(joined) == len(preds) == gmats.shape[1], \
        'joined_df / predictions / gmats are misaligned'

    peg = joined[['pegRNA_ID', 'pe_type', 'cell_type', 'nick_idx', 'rtt']].reset_index(drop=True)
    peg['mean_pred'] = preds['mean_pred'].values
    mean_rates = _mean_log_rates(gmats)
    for i in MEAN_RATE_IDXS:
        peg[f'mean_{i}'] = mean_rates[:, i]
    # Homology end (3' end of the RTT) on the target, used for the nick offset.
    peg['homend_idx'] = peg['nick_idx'] + peg['rtt'].str.len()
    peg = peg.rename(columns={'nick_idx': 'nick_idx_peg'})

    # --- nsgRNA features ---
    nsg = nsg_df.copy()
    nsg['PE3b'] = nsg['PE3b'].astype(float)
    nsg['nsg_RS3'] = rs3_predict(nsg['proto30'].tolist())
    nsg = nsg.rename(columns={'nick_idx': 'nick_idx_nsg'})

    # --- join on the experiment pairings ---
    df = (experiments_df.merge(peg, on=['pegRNA_ID', 'pe_type', 'cell_type'], how='left')
                        .merge(nsg[['nsgRNA_ID', 'PE3b', 'nick_idx_nsg', 'nsg_RS3', 'DeepSpCas9']],
                               on='nsgRNA_ID', how='left'))
    missing = df['mean_pred'].isna()
    if missing.any():
        logging.warning(f'{missing.sum()} experiment(s) had no matching OptiPrime '
                        'prediction and will be dropped')
        df = df[~missing].reset_index(drop=True)

    df['nick_offset'] = df['nick_idx_nsg'] - df['nick_idx_peg']
    df['hom_offset'] = df['nick_idx_nsg'] - df['homend_idx']
    df['pe_type'] = df['pe_type'].astype('category')
    df['cell_type'] = df['cell_type'].astype('category')
    return df
