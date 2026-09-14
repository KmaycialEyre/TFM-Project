import sys
from pathlib import Path
_REPO_ROOT = Path(__file__).resolve().parents[1]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests

import pandas as pd
import pytest

from tfm_pe.data.split_policy import SplitPolicy, canonicalize_cell_line
from tfm_pe.paths import WANGHEYI_WORKSPACE


def load_policy() -> SplitPolicy:
    return SplitPolicy.from_yaml(WANGHEYI_WORKSPACE / "configs" / "splits.yaml")


def test_canonical_cell_aliases() -> None:
    assert canonicalize_cell_line("DLD-1") == "DLD1"
    assert canonicalize_cell_line("HEK-293T") == "HEK293T"
    assert canonicalize_cell_line("hela") == "HeLa"


def test_strict_assignment() -> None:
    policy = load_policy()
    frame = pd.DataFrame(
        {
            "cell_line": ["HEK293T", "A549", "HeLa", "DLD-1", "K562", "HeLa"],
            "editor_system": ["PE2max", "PE2max", "PE2max", "PE2max", "PE2max", "PE4max"],
        }
    )
    assert policy.assign_split(frame).tolist() == [
        "train",
        "train",
        "cross_cell_validation",
        "sealed_test",
        "excluded",
        "excluded",
    ]


def test_fit_blocks_held_out_cells() -> None:
    policy = load_policy()
    leaked = pd.DataFrame(
        {"cell_line": ["HEK293T", "HeLa"], "editor_system": ["PE2max", "PE2max"]}
    )
    with pytest.raises(ValueError, match="Leakage blocked"):
        policy.assert_fit_frame(leaked)


def test_fit_accepts_only_train_cells() -> None:
    policy = load_policy()
    clean = pd.DataFrame(
        {"cell_line": ["HEK293T", "A549"], "editor_system": ["PE2max", "PE2max"]}
    )
    policy.assert_fit_frame(clean)
