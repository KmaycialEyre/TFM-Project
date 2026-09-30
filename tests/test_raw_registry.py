from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from tfm_pe.data.unified.raw_registry import build_run_registry
from tfm_pe.data.unified.raw_runner import load_exact_design_registry


def _manifest_row(run: str, library_name: str, study: str) -> dict[str, str]:
    return {
        "run_accession": run,
        "study_accession": study,
        "experiment_accession": f"ERX-{run}",
        "sample_accession": f"SAM-{run}",
        "study_title": "test",
        "experiment_title": library_name,
        "sample_title": library_name,
        "scientific_name": "test",
        "library_name": library_name,
        "library_strategy": "AMPLICON",
        "library_source": "GENOMIC",
        "library_selection": "PCR",
        "library_layout": "PAIRED",
        "instrument_model": "test",
        "read_count": "10",
        "base_count": "100",
        "fastq_bytes": "11;12",
        "fastq_md5": "a" * 32 + ";" + "b" * 32,
        "fastq_ftp": "example.org/read1.fastq.gz;example.org/read2.fastq.gz",
    }


def test_run_registry_classifies_exact_pilot_and_library_diverse(tmp_path: Path) -> None:
    deepprime = tmp_path / "deepprime.tsv"
    pridict2 = tmp_path / "pridict2.tsv"
    pd.DataFrame(
        [
            _manifest_row(
                "SRR-DP",
                "Yu2022_Library-Small_HEK293T_PE2max_rep1",
                "PRJNA906920",
            )
        ]
    ).to_csv(deepprime, sep="\t", index=False)
    pd.DataFrame(
        [
            _manifest_row(
                "SRR-PR",
                "lib_diverse_01-451_HEK_PE2_1",
                "PRJNA1025026",
            )
        ]
    ).to_csv(pridict2, sep="\t", index=False)

    result = build_run_registry(deepprime, pridict2).set_index("run_accession")

    assert result.loc["SRR-DP", "source_sheet"] == "3"
    assert result.loc["SRR-DP", "sample_role"] == "treated"
    assert result.loc["SRR-DP", "mapping_status"] == "exact_run_scope"
    assert result.loc["SRR-PR", "outcome_source_column"] == "HEKaverageedited"
    assert result.loc["SRR-PR", "biological_replicate"] == "1"
    assert result.loc["SRR-PR", "fastq_total_bytes"] == 23


def test_exact_design_registry_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "designs.parquet"
    pd.DataFrame(
        [
            {
                "design_key": "read-design-1",
                "primary_identity": "AACCGG",
                "identity_tokens": json.dumps(["AACCGG"]),
                "wt_window": "CCCC",
                "intended_window": "CCGC",
                "primary_read": 2,
                "allele_read": 2,
                "identity_allow_reverse_complement": True,
                "allele_allow_reverse_complement": False,
                "design_id": "design-1",
                "target_locus_id": "target-1",
                "observation_id": "observation-1",
                "control_match_id": "control-match-1",
                "source_study": "DeepPrime",
                "source_sheet": "Lib-Small",
                "source_excel_row": 5,
                "source_design_key": "source-1",
                "source_wide_target": "A" * 74,
                "preferred_identity_starts": json.dumps([89, 90, 91]),
            }
        ]
    ).to_parquet(path, index=False)

    design = load_exact_design_registry(path)[0]

    assert design.observation_id == "observation-1"
    assert design.control_match_id == "control-match-1"
    assert design.preferred_identity_starts == (89, 90, 91)

