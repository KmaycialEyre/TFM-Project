"""Input and generation contracts; these checks do not load a scoring model."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import read_input
from worker import prepare

EXAMPLES = Path(__file__).resolve().parent / "examples"


def test_csv_boolean_features_preserve_values():
    kind, table = read_input(EXAMPLES / "primetab-example.csv")
    assert kind == "features" and len(table) == 24
    raw = pd.read_csv(EXAMPLES / "primetab-example.csv")
    assert table.pam_disrupted.tolist() == raw.pam_disrupted.astype(int).tolist()


@pytest.mark.parametrize("change", ["duplicate_id", "invalid_number", "bad_target", "missing_feature"])
def test_reject_ambiguous_or_invalid_features(tmp_path, change):
    frame = pd.read_csv(EXAMPLES / "primetab-example.csv")
    if change == "duplicate_id":
        frame.loc[1, "rna_id"] = frame.loc[0, "rna_id"]
    elif change == "invalid_number":
        frame.loc[0, "tm_pbs_rna_dna"] = float("inf")
    elif change == "bad_target":
        frame.loc[0, "canonical_target_74"] = "ACGT"
    else:
        frame = frame.drop(columns="mfe_rtt")
    path = tmp_path / "bad.csv"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError):
        read_input(path)


def test_generator_tasks_make_scoreable_candidates():
    table = prepare(EXAMPLES / "edit-task-example.csv")
    assert len(table) == 4
    assert table.rna_id.is_unique
    assert table.canonical_target_74.str.len().eq(74).all()
    assert table.pbs.str.len().eq(13).all()


def test_reject_duplicate_headers_and_unbounded_task_expansion(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text("rna_id,rna_id\na,b\n")
    with pytest.raises(ValueError, match="重复列名"):
        read_input(path)
    frame = pd.read_csv(EXAMPLES / "edit-task-example.csv")
    frame["pbs_lengths"] = "1-100000000"
    frame.to_csv(path, index=False)
    with pytest.raises(ValueError, match="1～100"):
        read_input(path)
