from __future__ import annotations

import gzip
from pathlib import Path

import pandas as pd
import pytest

from tfm_pe.data.unified.harmonization import (
    ExactReadDesign,
    FastqRecord,
    ReadClassCounts,
    background_corrected_fraction,
    classify_allele,
    common_quantification_windows,
    count_exact_read_pairs,
    deepprime_common_windows,
    harmonize_count_frame,
    iter_fastq,
    load_harmonization_contract,
)


def test_fastq_gzip_is_detected_by_magic_with_part_suffix(tmp_path: Path) -> None:
    path = tmp_path / "reads.fastq.gz.part"
    with gzip.open(path, "wt", encoding="ascii") as handle:
        handle.write("@read-1/1\nACGT\n+\nIIII\n")

    record = next(iter_fastq(path))

    assert record.name == "read-1"
    assert record.sequence == "ACGT"
    assert record.qualities == (40, 40, 40, 40)


def test_harmonized_definition_includes_other_reads_in_denominator() -> None:
    treated = ReadClassCounts(n_wt=800, n_intended=100, n_other=100)
    control = ReadClassCounts(n_wt=940, n_intended=10, n_other=50)
    result = background_corrected_fraction(treated, control)

    assert treated.n_total == 1000
    assert control.n_total == 1000
    assert result.training_eligible
    assert result.failure_codes == ()
    assert result.raw_fraction == pytest.approx((0.10 - 0.01) / 0.99)
    assert result.raw_fraction != pytest.approx((100 / 900 - 10 / 950) / (1 - 10 / 950))


def test_background_correction_retains_negative_value_without_clipping() -> None:
    result = background_corrected_fraction(
        ReadClassCounts(n_wt=975, n_intended=5, n_other=20),
        ReadClassCounts(n_wt=950, n_intended=20, n_other=30),
    )

    assert result.raw_fraction is not None and result.raw_fraction < 0
    assert not result.training_eligible
    assert "corrected_fraction_below_0" in result.failure_codes


def test_technical_counts_pool_then_biological_fractions_average() -> None:
    rows = [
        # The control is pooled across registered replicates.
        {
            "observation_id": "control-a",
            "design_id": "d1",
            "control_group_id": "batch-a",
            "sample_role": "control",
            "biological_replicate": "c1",
            "technical_replicate": "1",
            "n_wt": 470,
            "n_intended": 5,
            "n_other": 25,
            "source_study": "test",
            "run_accession": "control-run-1",
        },
        {
            "observation_id": "control-b",
            "design_id": "d1",
            "control_group_id": "batch-a",
            "sample_role": "control",
            "biological_replicate": "c2",
            "technical_replicate": "1",
            "n_wt": 470,
            "n_intended": 5,
            "n_other": 25,
            "source_study": "test",
            "run_accession": "control-run-2",
        },
        # Biological replicate 1 is split into two technical replicates.
        {
            "observation_id": "obs-1",
            "design_id": "d1",
            "control_group_id": "batch-a",
            "sample_role": "treated",
            "biological_replicate": "b1",
            "technical_replicate": "1",
            "n_wt": 400,
            "n_intended": 50,
            "n_other": 50,
            "source_study": "test",
            "run_accession": "treated-run-2",
        },
        {
            "observation_id": "obs-1",
            "design_id": "d1",
            "control_group_id": "batch-a",
            "sample_role": "treated",
            "biological_replicate": "b1",
            "technical_replicate": "2",
            "n_wt": 400,
            "n_intended": 50,
            "n_other": 50,
            "source_study": "test",
            "run_accession": "treated-run-1",
        },
        {
            "observation_id": "obs-1",
            "design_id": "d1",
            "control_group_id": "batch-a",
            "sample_role": "treated",
            "biological_replicate": "b2",
            "technical_replicate": "1",
            "n_wt": 780,
            "n_intended": 120,
            "n_other": 100,
            "source_study": "test",
            "run_accession": "treated-run-3",
        },
    ]

    count_frame = pd.DataFrame(rows)
    count_frame["control_match_id"] = "target-a"
    count_frame[["n_wt", "n_intended", "n_other"]] = count_frame[
        ["n_wt", "n_intended", "n_other"]
    ].astype(str)
    result = harmonize_count_frame(count_frame).iloc[0]
    expected = (((0.10 - 0.01) / 0.99) + ((0.12 - 0.01) / 0.99)) / 2
    assert result["harmonized_editing_efficiency_fraction"] == pytest.approx(expected)
    assert result["biological_replicate_count"] == 2
    assert result["n_total"] == 2000
    assert result["control_n_total"] == 1000
    assert bool(result["training_eligible"])
    assert result["source_study"] == "test"
    assert result["run_accession"] == "treated-run-1;treated-run-2;treated-run-3"


def test_controls_are_not_pooled_across_target_contexts_with_same_design_id() -> None:
    rows = []
    for control_match_id, intended in (("target-a", 10), ("target-b", 40)):
        rows.append(
            {
                "observation_id": f"control-{control_match_id}",
                "design_id": "shared-design",
                "control_match_id": control_match_id,
                "control_group_id": "batch-a",
                "sample_role": "control",
                "biological_replicate": "1",
                "technical_replicate": "1",
                "n_wt": 1000 - intended,
                "n_intended": intended,
                "n_other": 0,
            }
        )
        rows.append(
            {
                "observation_id": f"observation-{control_match_id}",
                "design_id": "shared-design",
                "control_match_id": control_match_id,
                "control_group_id": "batch-a",
                "sample_role": "treated",
                "biological_replicate": "1",
                "technical_replicate": "1",
                "n_wt": 800,
                "n_intended": 200,
                "n_other": 0,
            }
        )

    result = harmonize_count_frame(pd.DataFrame(rows)).set_index("control_match_id")

    assert result.loc["target-a", "background_intended_fraction"] == pytest.approx(0.01)
    assert result.loc["target-b", "background_intended_fraction"] == pytest.approx(0.04)
    assert result.loc[
        "target-a", "harmonized_editing_efficiency_fraction"
    ] == pytest.approx((0.20 - 0.01) / 0.99)
    assert result.loc[
        "target-b", "harmonized_editing_efficiency_fraction"
    ] == pytest.approx((0.20 - 0.04) / 0.96)


def test_failed_biological_replicate_is_audited_without_discarding_eligible_one() -> None:
    rows = [
        {
            "observation_id": "control",
            "design_id": "d1",
            "control_match_id": "target-a",
            "control_group_id": "batch-a",
            "sample_role": "control",
            "biological_replicate": "1",
            "technical_replicate": "1",
            "n_wt": 990,
            "n_intended": 10,
            "n_other": 0,
        },
        {
            "observation_id": "observation",
            "design_id": "d1",
            "control_match_id": "target-a",
            "control_group_id": "batch-a",
            "sample_role": "treated",
            "biological_replicate": "1",
            "technical_replicate": "1",
            "n_wt": 800,
            "n_intended": 200,
            "n_other": 0,
        },
        {
            "observation_id": "observation",
            "design_id": "d1",
            "control_match_id": "target-a",
            "control_group_id": "batch-a",
            "sample_role": "treated",
            "biological_replicate": "2",
            "technical_replicate": "1",
            "n_wt": 90,
            "n_intended": 10,
            "n_other": 0,
        },
    ]

    result = harmonize_count_frame(pd.DataFrame(rows)).iloc[0]

    assert bool(result["training_eligible"])
    assert result["harmonized_editing_efficiency_fraction"] == pytest.approx(
        (0.20 - 0.01) / 0.99
    )
    assert result["biological_replicate_count"] == 2
    assert result["eligible_biological_replicate_count"] == 1
    assert result["excluded_biological_replicate_count"] == 1
    assert result["harmonization_failure_codes"] is None
    assert result["excluded_replicate_failure_codes"] == "treated_depth_below_200"


def test_deepprime_source_alleles_reconstruct_common_window() -> None:
    wide = "ACGTGCTGGAGCGGCCGCGCGGCTGGGGCGTTCATCTACCACGCCTACGTGTGAGTGGCCGGCGGGGCCCCCGT"
    wt, intended = deepprime_common_windows(
        wide,
        "GTGCTGGAGCGGCCGCGCGGCTGGGGCGTTCATCTACCACGCCTA",
        "GTGCTGGAGCGGCCGCGCGGCTGGGCGTTCATCTACCACGCCTA",
        rtt_length=23,
    )

    assert wt == "CGGCTGGGGCGTTCATCTACCACGCCTA"
    assert intended == "CGGCTGGGCGTTCATCTACCACGCCTA"
    assert classify_allele(wt, wt, intended) == "wt"
    assert classify_allele(intended, wt, intended) == "intended"
    assert classify_allele("A" + wt[1:], wt, intended) == "other"


def test_common_window_uses_edited_flap_length_for_insertion() -> None:
    wt = "ACGT" * 25
    intended = wt[:35] + "G" + wt[35:]
    wt_window, intended_window = common_quantification_windows(
        wt,
        intended,
        nick_index=21,
        rtt_length=20,
    )

    assert len(intended_window) == len(wt_window) + 1
    assert intended_window[:16] == wt_window[:16]


def test_reference_exact_matcher_uses_one_common_classifier() -> None:
    design = ExactReadDesign(
        design_key="d1",
        primary_identity="AACCGG",
        identity_tokens=("AACCGG", "TTAA"),
        wt_window="CCCC",
        intended_window="CCGC",
        primary_read=2,
        allele_read=1,
        identity_allow_reverse_complement=False,
    )

    def record(name: str, sequence: str, quality: int = 35) -> FastqRecord:
        return FastqRecord(name, sequence, (quality,) * len(sequence))

    pairs = [
        (record("r1", "GGGCCCCAAA"), record("r1", "TTAACCAACCGGTT")),
        (record("r2", "GGGCCGCAAA"), record("r2", "TTAACCAACCGGTT")),
        (record("r3", "GGGCCTCAAA"), record("r3", "TTAACCAACCGGTT")),
        (record("r4", "GGGCCCCAAA", quality=10), record("r4", "TTAACCAACCGGTT")),
        (record("r5", "GGGCCCCAAA"), record("r5", "TTAACCAACCGGTT", quality=10)),
    ]
    counts, audit = count_exact_read_pairs(pairs, [design])
    row = counts.iloc[0]

    assert (row["n_wt"], row["n_intended"], row["n_other"]) == (1, 1, 1)
    assert row["n_low_quality"] == 1
    assert row["n_total"] == 3
    assert audit == {
        "read_pairs": 5,
        "unassigned_identity": 0,
        "low_quality_identity": 1,
        "ambiguous_identity": 0,
        "low_quality": 1,
        "assigned": 3,
    }


def test_harmonization_contract_forbids_source_label_substitution() -> None:
    contract = load_harmonization_contract()
    assert contract["purpose"]["primary_label"] == "harmonized_editing_efficiency_fraction"
    assert "never substituted" in contract["purpose"]["source_label_policy"]
    assert contract["background_correction"]["clipping"] == "forbidden"
    assert contract["read_definition"]["denominator"] == "n_wt + n_intended + n_other"
