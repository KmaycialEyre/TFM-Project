import argparse
from argparse import Namespace
import logging
from pathlib import Path

import numpy as np
import pandas as pd
import xgboost as xgb

import PREDICT_PE
from reaction.utils import configure_logger
from scripts.pe3.pe3_features import build_features, FEATURES


def run_optiprime(peg_dir: Path, rx_graph: Path, weight_dirs, batch_size: int) -> Path:
    logging.info('Running OptiPrime mechanistic model...')
    opti_args = Namespace(data_dir=str(peg_dir),
                          rx_graph=str(rx_graph),
                          weight_dirs=list(weight_dirs),
                          batch_size=batch_size)
    return PREDICT_PE.main(opti_args)


def predict_pe3(feature_df: pd.DataFrame, model_dir: Path) -> np.ndarray:
    model_paths = sorted(Path(model_dir).glob('PE3_editmodel_*.ubj'))
    assert model_paths, f'No PE3_editmodel_*.ubj found in {model_dir}'
    logging.info(f'Predicting with {len(model_paths)} PE3 edit model(s)...')
    dmatrix = xgb.DMatrix(feature_df[FEATURES], enable_categorical=True)
    preds = []
    for p in model_paths:
        bst = xgb.Booster()
        bst.load_model(str(p))
        preds.append(bst.predict(dmatrix))
    return np.vstack(preds).mean(axis=0)


def main(args):
    peg_dir = Path(args.peg_dir).resolve()
    out_file = Path(args.out_file).resolve()
    configure_logger(out_file.parent)

    opti_dir = run_optiprime(peg_dir, Path(args.rx_graph).resolve(),
                             args.weight_dirs, args.batch_size)

    nsg_df = pd.read_csv(args.nsg_file)
    experiments_df = pd.read_csv(args.experiments)
    feature_df = build_features(opti_dir, nsg_df, experiments_df)

    feature_df['pe3_editing_pred'] = predict_pe3(feature_df, Path(args.model_dir).resolve())
    out_cols = ['pegRNA_ID', 'nsgRNA_ID', 'pe_type', 'cell_type', 'pe3_editing_pred']
    feature_df[out_cols].to_csv(out_file, index=False)
    logging.info(f'Wrote {len(feature_df)} PE3 predictions to {out_file}')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--peg_dir', '-pd', required=True, type=str,
                        help='Directory of OptiPrime pegRNA input files (Lab_CellType_*.csv)')
    parser.add_argument('--nsg_file', '-ng', required=True, type=str,
                        help='CSV of nsgRNA features (nsgRNA_ID, PE3b, nick_idx, proto30, DeepSpCas9)')
    parser.add_argument('--experiments', '-ex', required=True, type=str,
                        help='CSV of pegRNA x nsgRNA pairings (pegRNA_ID, nsgRNA_ID, pe_type, cell_type)')
    parser.add_argument('--rx_graph', '-rx', required=True, type=str,
                        help='Path to RX file')
    parser.add_argument('--weight_dirs', action='extend', nargs='+', type=str, required=True,
                        help='OptiPrime weight directory(s). Compatible with globbing.')
    parser.add_argument('--model_dir', '-md', default='scripts/pe3/models', type=str,
                        help='Directory with PE3_editmodel_*.ubj XGBoost models')
    parser.add_argument('--out_file', '-o', default='pe3_predictions.csv', type=str,
                        help='Output CSV path')
    parser.add_argument('--batch_size', '-n', type=int, default=256,
                        help='Batch size for the OptiPrime stage')
    args = parser.parse_args()
    main(args)
