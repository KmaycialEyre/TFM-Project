from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

EXPERIMENT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EXPERIMENT))

from analysis import _metric, add_signal_columns
from pairing import METADATA_COLUMNS


def _frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "cell": ["A549"] * 4,
            "target_locus_id": ["a", "b", "c", "d"],
            "tfm_delta": [-0.4, -0.1, 0.2, 0.5],
            "tfm_delta_std": [0.01] * 4,
            "optiprime_delta": [-0.3, -0.2, 0.1, 0.6],
            "optiprime_delta_std": [0.02] * 4,
            "observed_delta": [-0.2, -0.1, 0.1, 0.4],
            "delta_log_rate_pe_on": [-2.0, -1.0, 1.0, 2.0],
            "delta_log_rate_pe_off": [0.0] * 4,
            "delta_log_rate_syn": [-1.0, -0.5, 0.5, 1.0],
            "delta_log_rate_u_fen1": [0.0] * 4,
            "delta_log_rate_rep_u": [1.0, 0.5, -0.5, -1.0],
            "delta_log_rate_rep_e": [-1.0, -0.5, 0.5, 1.0],
            "delta_log_rate_muts_on": [0.0] * 4,
            "delta_log_rate_muts_off": [-1.0, -0.5, 0.5, 1.0],
            "delta_log_rate_mmr": [1.0, 0.5, -0.5, -1.0],
        }
    )


def test_productive_path_has_expected_direction() -> None:
    result = add_signal_columns(_frame())
    assert np.all(np.diff(result.productive_path) > 0)
    assert _metric(result, "productive_path")["direction_accuracy"] == 1.0


def test_signed_min_abstains_on_disagreement() -> None:
    frame = _frame()
    frame.loc[3, "optiprime_delta"] = -0.6
    result = add_signal_columns(frame)
    assert result.loc[3, "tfm_optiprime_signed_min"] == 0.0
    metric = _metric(result, "tfm_optiprime_signed_min")
    assert 0.0 < metric["coverage"] < 1.0


def test_metadata_and_feature_columns_can_be_deduplicated() -> None:
    requested = list(dict.fromkeys([*METADATA_COLUMNS, "edit_type_substitution", "pbs_length"]))
    assert requested.count("edit_type_substitution") == 1
