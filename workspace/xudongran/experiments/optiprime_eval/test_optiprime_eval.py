"""Regression tests for the corrected OptiPrime adapter and evaluation protocol."""

from __future__ import annotations

import pytest
from build_inputs import (
    RELEASED_GROUPS,
    cell_time,
    context_mapping_status,
    group_name,
    map_editor,
    map_scaffold,
    reconstruct_edited,
)
from summarize import evaluation_protocol


def test_deepprime_optimized_scaffold_and_hela_context() -> None:
    assert map_scaffold("optimized") == "GC_F+E"
    assert group_name("DeepPrime", "HeLa") == "Kim_HeLa"
    assert cell_time("DeepPrime", "HeLa") == 7.0
    editor = map_editor("DeepPrime", "PE2max")
    assert editor == {
        "cas9_type": "PEmax-Cas9",
        "pe_type": "PE2",
        "motif": "none",
        "cas9_pam": "SpNGG",
        "rt_name": "PE2-RT",
    }


def test_deepprime_epegrna_and_nrch_flags() -> None:
    editor = map_editor("DeepPrime", "NRCH-PE4max-epegRNA")
    assert editor["cas9_type"] == "PEmax-Cas9"
    assert editor["pe_type"] == "PE4"
    assert editor["motif"] == "tevoPreQ1"
    assert editor["cas9_pam"] == "SpNRCH"


@pytest.mark.parametrize(
    ("cell", "editor_system", "expected_group", "expected_time", "expected_status"),
    [
        ("K562", "PE2", "Schwank_K562", 7.0, "released_group_exact"),
        ("K562-MLH1dn", "PE4", "Schwank_K562", 7.0, "released_group_exact"),
        ("HepG2", "PE2", "Liu_HeLa", 5.0, "prospective_hela_default"),
        (
            "mouse_hepatocyte_in_vivo",
            "PE2deltaRnH",
            "Liu_HeLa",
            5.0,
            "prospective_hela_default_pe2deltarnh_unrepresented",
        ),
    ],
)
def test_pridict2_context_mapping(
    cell: str,
    editor_system: str,
    expected_group: str,
    expected_time: float,
    expected_status: str,
) -> None:
    assert group_name("PRIDICT2", cell) == expected_group
    assert expected_group in RELEASED_GROUPS
    assert cell_time("PRIDICT2", cell) == expected_time
    assert context_mapping_status("PRIDICT2", cell, editor_system) == expected_status
    editor = map_editor("PRIDICT2", editor_system)
    assert editor["cas9_type"] == "PE2-Cas9"
    assert editor["motif"] == "tevoPreQ1"
    assert editor["pe_type"] == ("PE4" if "PE4" in editor_system else "PE2")


def test_conventional_scaffold_and_unknown_values_fail_closed() -> None:
    assert map_scaffold("conventional") == "SpCas9_OG"
    with pytest.raises(ValueError):
        map_scaffold("mystery")
    with pytest.raises(ValueError):
        group_name("DeepPrime", "K562")
    with pytest.raises(ValueError):
        map_editor("unknown", "PE2")


def test_reconstruct_edited_sequence_handles_all_edit_types() -> None:
    wide = "A" * 21 + "TTT" + "C" * 50
    assert reconstruct_edited(wide, "CGT", "substitution", 3) == (
        "A" * 21 + "ACG" + "C" * 50
    )
    assert reconstruct_edited(wide, "ACGT", "insertion", 1) == (
        "A" * 21 + "ACGT" + "C" * 50
    )
    assert reconstruct_edited(wide, "GT", "deletion", 1) == (
        "A" * 21 + "AC" + "C" * 50
    )


@pytest.mark.parametrize(
    ("source", "dataset", "split", "expected"),
    [
        ("DeepPrime", "Dataset2", "Test", "strict_held_out"),
        ("DeepPrime", "Dataset2", "Train", "training_source_overlap"),
        (
            "PRIDICT2",
            "PRIDICT2_Library_Diverse",
            None,
            "nested_cv_unresolved",
        ),
        (
            "PRIDICT2",
            "PRIDICT2_Arrayed_PE",
            None,
            "arrayed_source_overlap_unknown",
        ),
    ],
)
def test_evaluation_protocol_is_source_based(
    source: str, dataset: str, split: str | None, expected: str
) -> None:
    assert evaluation_protocol(source, dataset, split) == expected
