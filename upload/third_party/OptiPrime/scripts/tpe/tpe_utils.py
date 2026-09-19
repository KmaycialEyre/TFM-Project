import logging
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.pe.pe_constants import *


_REQUIRED_COLUMNS = ['proto30', 'spacer', 'rtt', 'pbs']
_DEFAULT_VALUES = {'scaffold_name': 'OG_F+E',
                   'linker': '',
                   'motif': 'none',
                   'cas9_type': 'PE2-Cas9',
                   'cas9_pam': 'SpNGG',
                   'rt_name': 'PE2-RT',
                   'group': 'NO_GROUP',
                   'time': 1.0,
                   'split': np.nan,
                   'weight': 1.0,
                   'unedited': 1.0,
                   'u_nicked': 0.0,
                   'u_flap3': 0.0}
_ALL_COLUMNS = ['spacer', 'scaffold_name', 'rtt', 'pbs', 'linker', 'motif',         # pegRNA
                'cas9_type', 'cas9_pam', 'rt_name', 'pe_type',                      # editor
                'group', 'time', 'split', 'weight', 'unedited', 'edited', 'indel']  # other
def format_tpe_df(_: Path, df: pd.DataFrame) -> pd.DataFrame:
    df = df.reset_index(drop=True)
    # Check for required columns
    for col_name in _REQUIRED_COLUMNS:
        assert col_name in df.columns, f'{col_name} must be explicitly specified'
    # Set missing columns to defaults
    for col_name, default in _DEFAULT_VALUES.items():
        if col_name not in df.columns:
            logging.info(f'{col_name} not found, defaulting to {default}')
            df[col_name] = default
    df = df[df['weight'] > 0]
    df = df.fillna('')
    df['pegrna'] = (df['spacer'] + df['scaffold_name'].apply(lambda x: SCAFFOLDS[x]) +
                    df['rtt'] + df['pbs'] + df['linker'])
    df['u_pam'] = df['proto30'].str.slice(PS20_OFFSET + 20, PS20_OFFSET + 24)
    df['full_unedited'] = df['proto30']
    return df
