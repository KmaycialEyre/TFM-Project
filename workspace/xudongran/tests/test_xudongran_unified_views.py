from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest
from pipelines.unified_data.views import (
    materialize_training_table,
    verify_training_table,
)


def _write_package(root: Path, *, mismatched_design: bool = False) -> None:
    (root / "tasks").mkdir(parents=True)
    (root / "features").mkdir()
    (root / "tables").mkdir()
    training = pd.DataFrame(
        {
            "observation_id": ["obs_1", "obs_2"],
            "design_id": ["design_1", "design_2"],
            "target_locus_id": ["target_1", "target_2"],
            "editing_efficiency_fraction": [0.25, 0.75],
            "source_study": ["DeepPrime", "PRIDICT2"],
            "cell_line": ["HEK293T", "K562"],
        }
    )
    features = pd.DataFrame(
        {
            "observation_id": ["obs_1", "obs_2"],
            "design_id": ["wrong", "design_2"]
            if mismatched_design
            else ["design_1", "design_2"],
            "pbs_length": [8, 9],
            "feature_status": ["complete", "complete"],
        }
    )
    designs = pd.DataFrame(
        {
            "design_id": ["design_1", "design_2"],
            "spacer": ["A" * 20, "C" * 20],
            "pbs": ["A" * 8, "C" * 9],
            "rtt": ["G" * 10, "T" * 11],
            "extension": ["G" * 10 + "A" * 8, "T" * 11 + "C" * 9],
            "rtt_original": ["G" * 10, "T" * 11],
        }
    )
    loci = pd.DataFrame(
        {
            "target_locus_id": ["target_1", "target_2"],
            "oriented_74nt_window": ["A" * 74, "C" * 74],
        }
    )
    training.to_parquet(root / "tasks" / "pegRNA_on_target_training.parquet")
    features.to_parquet(root / "features" / "f1_context_v1.parquet")
    designs.to_parquet(root / "tables" / "designs.parquet")
    loci.to_parquet(root / "tables" / "target_loci.parquet")


def test_materialized_training_table_has_sequences_features_and_label(tmp_path: Path) -> None:
    package = tmp_path / "package"
    _write_package(package)
    output = tmp_path / "wide.parquet"
    materialize_training_table(package, output)
    result = verify_training_table(package, output)
    frame = pd.read_parquet(output)

    assert result["status"] == "pass"
    assert result["rows"] == 2
    assert result["experiment_split_applied"] is False
    assert result["sealed_cell_lines_present"] == []
    assert frame["observation_id"].tolist() == ["obs_1", "obs_2"]
    assert frame["pbs_length"].tolist() == [8, 9]
    assert frame["spacer"].str.len().tolist() == [20, 20]
    assert output.with_suffix(".audit.json").is_file()


def test_materialization_rejects_design_identity_mismatch(tmp_path: Path) -> None:
    package = tmp_path / "package"
    _write_package(package, mismatched_design=True)
    with pytest.raises(ValueError, match="design_id differs"):
        materialize_training_table(package, tmp_path / "wide.parquet")
