from pathlib import Path

import pandas as pd


BAD_FNAME = 'Unrecognized file name: {}'
MISSING_COL = 'File missing `{}` column: {}'


def process_liu(p: Path, df: pd.DataFrame):
    name_parts = p.stem.split('_')
    cell_type, pe_type = name_parts[1], name_parts[3]
    assert cell_type in ['HEK293T', 'HeLa']
    assert pe_type in ['PE2', 'PE4']
    df['scaffold_name'] = 'BlpI_F+E'
    df['motif'] = 'tevoPreQ1'
    df['cas9_type'] = 'PEmax-Cas9'
    df['pe_type'] = pe_type
    df['time'] = 3.0 if cell_type == 'HEK293T' else 5.0


def process_schwank(p: Path, df: pd.DataFrame):
    name_parts = p.stem.split('_')
    type_editor = name_parts[3]
    pe_type = type_editor[0:3]
    is_max = type_editor[3:] == 'max'
    df['cas9_type'] = 'PEmax-Cas9' if is_max else 'PE2-Cas9'
    df['pe_type'] = pe_type
    df['time'] = 7.0


def process_hkim(p: Path, df: pd.DataFrame):
    name_parts = p.stem.split('_')
    lib_name, details = name_parts[2], name_parts[3]
    pe_type = details[0:3]
    is_max = 'max' in details
    is_epeg = '-e' in details
    is_nrch = 'NRCH' in details
    df['cas9_type'] = 'PEmax-Cas9' if is_max else 'PE2-Cas9'
    df['pe_type'] = pe_type
    df['motif'] = 'tevoPreQ1' if is_epeg else 'none'
    df['cas9_pam'] = 'SpNRCH' if is_nrch else 'SpNGG'
    df['time'] = 8.0 if lib_name == 'LibClinvar' else 7.0


def process_ykim(p: Path, df: pd.DataFrame):
    name_parts = p.stem.split('_')
    pam_var = name_parts[2]
    df['cas9_type'] = 'PE2-Cas9'
    df['pe_type'] = 'PE2'
    df['motif'] = 'none'
    df['cas9_pam'] = pam_var
    df['time'] = 3.0


def process_fname(p: Path, df: pd.DataFrame):
    lab_name, _ = p.stem.split('_', maxsplit=1)
    if lab_name == 'Liu':
        process_liu(p, df)
    elif lab_name == 'Schwank':
        process_schwank(p, df)
    elif lab_name == 'Kim':
        process_hkim(p, df)
    elif lab_name == 'YKim':
        process_ykim(p, df)
    else:
        raise NotImplementedError(BAD_FNAME.format(p.name))
