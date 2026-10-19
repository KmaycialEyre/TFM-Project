
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path
_REPO_ROOT = REPOSITORY_ROOT
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests
import pytest

from tfm_pe.data.unified.features import (
    F0_CORE_V1_COLUMNS,
    F1_SEQUENCE_V1_COLUMNS,
    CanonicalDesign,
    compute_f0,
    compute_f1_sequence,
    tm_mismatch,
    validate_edit_alignment,
)
from tfm_pe.data.unified.pipeline import feature_columns, load_feature_registry


def example_design() -> CanonicalDesign:
    return CanonicalDesign(
        spacer="ACGTACGTACGTACGTACGT",
        pbs="AACCGGTT",
        rtt="ACGTCGATCGTA",
        pam_before="TGG",
        pam_after="TCG",
        edit_type="substitution",
        edit_position=4,
        edit_length=1,
        right_homology_arm_length=8,
        rtt_original="ACGACGATCGTA",
        base_before_edit="G",
        base_after_edit="C",
        base_before_nick="A",
        base_after_nick="C",
    )


def test_frozen_feature_widths_and_invariants() -> None:
    registry = load_feature_registry()
    f0_columns = feature_columns(registry, "F0_core_v1")
    f1_columns = feature_columns(registry, "F1_sequence_v1")
    context_columns = feature_columns(registry, "F1_context_v1")
    design = example_design()
    f0 = compute_f0(design)
    f1, _failures = compute_f1_sequence(design)

    assert len(f0_columns) == 17
    assert len(f1_columns) == 73
    assert len(context_columns) == 82
    assert list(F0_CORE_V1_COLUMNS) == f0_columns
    assert list(F1_SEQUENCE_V1_COLUMNS) == f1_columns
    assert set(f0_columns) == set(f0)
    assert set(f1_columns) == set(f1)
    assert f0["extension_length"] == f0["pbs_length"] + f0["rtt_length"]
    assert sum(f0[name] for name in (
        "edit_type_substitution",
        "edit_type_insertion",
        "edit_type_deletion",
    )) == 1
    for region in ("spacer", "pbs", "rtt", "extension"):
        total = sum(f1[f"base_fraction_{base}_{region}"] for base in "acgt")
        assert abs(total - 1.0) < 1e-12


def test_design_id_is_source_independent_and_sequence_sensitive() -> None:
    first = example_design()
    same = example_design()
    changed = CanonicalDesign(**{**first.__dict__, "rtt": "ACGTCGATCGTT"})
    assert first.design_id == same.design_id
    assert first.design_id != changed.design_id


def test_mismatch_tm_uses_three_prime_to_five_prime_complement() -> None:
    design = example_design()
    value = tm_mismatch(design.rtt, design.rtt_original)
    assert value is not None
    assert -100 < value < 150


def test_exact_edit_alignment_covers_substitution_insertion_and_deletion() -> None:
    validate_edit_alignment("AACCGG", "AATCGG", "substitution", 3, 1)
    validate_edit_alignment("AACCGG", "AATTTCCGG", "insertion", 3, 3)
    validate_edit_alignment("AATTTCCGG", "AACCGG", "deletion", 3, 3)


def test_library_off_alignment_retains_explicit_additional_mismatch() -> None:
    with pytest.raises(ValueError, match="edit_alignment_mismatch"):
        validate_edit_alignment("AACCGG", "TATCGG", "substitution", 3, 1)
    validate_edit_alignment(
        "AACCGG",
        "TATCGG",
        "substitution",
        3,
        1,
        allow_additional_mismatches=True,
    )


def test_substitution_declared_edit_must_be_present() -> None:
    with pytest.raises(ValueError, match="declared_edit_absent"):
        validate_edit_alignment(
            "AACCGG",
            "TACCGG",
            "substitution",
            3,
            1,
            allow_additional_mismatches=True,
        )
