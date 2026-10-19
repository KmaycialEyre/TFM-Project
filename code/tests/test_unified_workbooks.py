
from tfm_pe.paths import REPOSITORY_ROOT
import sys
from pathlib import Path
_REPO_ROOT = REPOSITORY_ROOT
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests
import pytest

from tfm_pe.data.unified.features import reverse_complement
from tfm_pe.data.unified.pipeline import (
    _hamming_one_target_pairs,
    _mismatch_source_target_group,
    _source_declares_unknown_mismatch,
    label_registration,
    load_contract,
    load_label_ontology,
)
from tfm_pe.data.unified.workbooks import (
    canonicalize_deepprime,
    canonicalize_pridict2_sheet2,
    pridict2_sheet2_conditions,
    pridict2_sheet2_wide_sequences,
    pridict2_sheet7_conditions,
    source_record_id,
)


def test_deepprime_mask_recovers_pbs_and_rtt() -> None:
    wide = list("A" * 74)
    wide[24:27] = list("TGG")
    wide_target = "".join(wide)
    pbs = wide_target[16:21]
    rtt = list(wide_target[21:31])
    rtt[4] = "C"
    rtt = "".join(rtt)
    masked = "X" * 16 + pbs + rtt + "X" * (74 - 31)
    record = {
        "Wide target sequence\n(Target 74bps)": wide_target,
        "Edited target sequence\n(masked by x)": masked,
        "PBSlen": 5,
        "RTlen": 10,
        "RT-PBSlen": 15,
        "Edit_pos": 5,
        "Edit_len": 1,
        "RHA_len": 5,
        "type_sub": 1,
        "type_ins": 0,
        "type_del": 0,
    }
    design, locus_id, window = canonicalize_deepprime(record)
    assert design.pbs == reverse_complement(pbs)
    assert design.rtt == reverse_complement(rtt)
    assert design.rtt_original == reverse_complement(wide_target[21:31])
    assert design.spacer == wide_target[4:24]
    assert design.pam_before == "TGG"
    assert design.pam_after == "TCG"
    assert design.right_homology_arm_length == 5
    assert window == wide_target
    assert locus_id.startswith("target_")


def test_pridict2_u6_spacer_is_recovered_from_target() -> None:
    wide = list("A" * 99)
    spacer_start = 9
    canonical_spacer = "CACCTACGTACGTACGTACG"
    wide[spacer_start : spacer_start + 20] = canonical_spacer
    wide[spacer_start + 20 : spacer_start + 23] = "TGG"
    wide_initial = "".join(wide)
    nick_index = spacer_start + 17
    rtt_original_target = wide_initial[nick_index : nick_index + 10]
    rtt_target = list(rtt_original_target)
    rtt_target[2] = "C" if rtt_target[2] != "C" else "A"
    rtt_target = "".join(rtt_target)
    rtt = reverse_complement(rtt_target)
    wide_mutated = wide_initial[: nick_index + 2] + rtt_target[2] + wide_initial[nick_index + 3 :]
    pbs = "AACCG"
    record = {
        "wide_initial_target": wide_initial,
        "wide_mutated_target": wide_mutated,
        "spacer": "G" + canonical_spacer[1:],
        "PBS": pbs,
        "RTT": rtt,
        "Extension_seq": rtt + pbs,
        "PBSlength": len(pbs),
        "RTTlength": len(rtt),
        "Correction_Type": "Replacement",
        "Correction_Length": 1,
        "Editing_Position": 2,
        "RT_initial_location": f"[{nick_index}, {nick_index + 10}]",
        "RT_mutated_location": f"[{nick_index}, {nick_index + 10}]",
        "RTToverhanglength": 7,
    }
    design, locus_id, window = canonicalize_pridict2_sheet2(record)
    assert design.spacer == canonical_spacer
    assert design.rtt_original == reverse_complement(rtt_original_target)
    assert design.rtt == rtt
    assert design.edit_position == 3
    assert design.pam_before == "TGG"
    assert len(window) == 74
    assert locus_id.startswith("target_")


def test_pridict2_missing_target_pair_uses_strict_train_pair_fallback() -> None:
    wide = list("A" * 99)
    spacer_start = 9
    spacer = "CACCTACGTACGTACGTACG"
    wide[spacer_start : spacer_start + 20] = spacer
    wide[spacer_start + 20 : spacer_start + 23] = "TGG"
    wide_initial = "".join(wide)
    nick_index = spacer_start + 17
    original_rtt = wide_initial[nick_index : nick_index + 10]
    edited_rtt = list(original_rtt)
    edited_rtt[2] = "C" if edited_rtt[2] != "C" else "G"
    edited_rtt = "".join(edited_rtt)
    wide_mutated = wide_initial[: nick_index + 2] + edited_rtt[2] + wide_initial[nick_index + 3 :]
    rtt = reverse_complement(edited_rtt)
    pbs = "AACCG"
    record = {
        "wide_initial_target": None,
        "wide_mutated_target": None,
        "wide_initial_train": wide_initial,
        "wide_mutated_train": wide_mutated,
        "spacer": spacer,
        "PBS": pbs,
        "RTT": rtt,
        "Extension_seq": rtt + pbs,
        "PBSlength": len(pbs),
        "RTTlength": len(rtt),
        "Correction_Type": "Replacement",
        "Correction_Length": 1,
        "Editing_Position": 2,
        "RT_initial_location": f"[{nick_index}, {nick_index + 10}]",
        "RT_mutated_location": f"[{nick_index}, {nick_index + 10}]",
        "RTToverhanglength": 7,
    }
    initial, mutated, recovery = pridict2_sheet2_wide_sequences(record)
    design, locus_id, window = canonicalize_pridict2_sheet2(record)

    assert initial == wide_initial
    assert mutated == wide_mutated
    assert recovery == "wide_target_recovered_from_train_pair"
    assert design.rtt == rtt
    assert locus_id.startswith("target_")
    assert len(window) == 74


def test_source_record_id_depends_on_exact_excel_row() -> None:
    first = source_record_id("abc", "2", 10)
    assert first == source_record_id("abc", "2", 10)
    assert first != source_record_id("abc", "2", 11)


def test_source_unknown_mismatch_requires_complete_sentinel_tuple() -> None:
    record = {
        "# of MM": "?",
        "pos of MM": "?",
        "Wild to MM": "?",
        "type of MM": "-",
    }
    assert _source_declares_unknown_mismatch(record)
    assert not _source_declares_unknown_mismatch({**record, "pos of MM": "1"})


def test_mismatch_source_target_group_is_deterministic_and_source_scoped() -> None:
    first = {
        "INDEX": "Group3_Target12_1MM_4A->c",
        "Target #": "12",
    }
    second = {
        "INDEX": "Group3_Target12_2MM_001_RTT12",
        "Target #": "12",
    }
    first_group, first_id = _mismatch_source_target_group(first)
    second_group, second_id = _mismatch_source_target_group(second)
    assert first_group == second_group == "Group3"
    assert first_id == second_id
    assert first_id.startswith("source_target_group_")


def test_mismatch_source_target_group_rejects_missing_or_invalid_source_group() -> None:
    with pytest.raises(ValueError, match="missing_source_target_group_fields"):
        _mismatch_source_target_group({"INDEX": "Group1_Target1_1MM_1A->c"})
    with pytest.raises(ValueError, match="invalid_source_group"):
        _mismatch_source_target_group({"INDEX": "Target1_1MM_1A->c", "Target #": "1"})


def test_contract_separates_schema_version_from_package_version() -> None:
    contract = load_contract()
    assert contract["contract_version"] == "v2"
    assert contract["package_version"] == "v1.2"
    assert (
        contract["non_training_audit_views"]["pegRNA_on_target_clean_mixed_labels"]["expected_rows"]
        == 465067
    )
    groups = contract["source_label_group_audit_views"]["pegRNA_on_target"]["groups"]
    assert sum(int(value["expected_rows"]) for value in groups.values()) == 465067
    harmonized = contract["training_views"]["pegRNA_on_target_harmonized"]
    assert harmonized["label"] == "harmonized_editing_efficiency_fraction"
    assert "raw-read" in harmonized["availability"]
    assert contract["mismatch_linkage"]["expected_source_target_groups"] == 347


def test_label_ontology_registers_every_source_tuple_once() -> None:
    ontology = load_label_ontology()
    mappings = ontology["source_mappings"]
    keys = {
        (
            str(item["source_study"]),
            str(item["source_sheet"]),
            str(item["outcome_source_column"]),
        )
        for item in mappings
    }
    assert len(mappings) == len(keys) == 31
    assert len(ontology["definitions"]) == 4


def test_label_registration_separates_incompatible_efficiency_definitions() -> None:
    deepprime = label_registration("DeepPrime", "1", "Measured_PE_efficiency")
    library_diverse = label_registration("PRIDICT2", "2", "HEKaverageedited")
    arrayed = label_registration("PRIDICT2", "7", "K562_edited_percentage_endogenous")
    trip = label_registration("PRIDICT2", "12", "PE_editing_efficiency")

    assert (
        len(
            {
                deepprime["label_compatibility_group"],
                library_diverse["label_compatibility_group"],
                arrayed["label_compatibility_group"],
                trip["label_compatibility_group"],
            }
        )
        == 4
    )
    assert trip["label_evidence_status"] == "partially_verified"
    assert arrayed["label_evidence_status"] == "verified_with_partial_formula"


def test_unregistered_label_source_tuple_fails_closed() -> None:
    with pytest.raises(ValueError, match="unregistered_label_source_tuple"):
        label_registration("PRIDICT2", "2", "not_a_real_label")


def test_near_target_report_uses_cross_source_hamming_distance_one() -> None:
    pairs = _hamming_one_target_pairs(
        {"target_deep": "A" * 74},
        {
            "target_near": "C" + "A" * 73,
            "target_far": "CC" + "A" * 72,
            "target_exact": "A" * 74,
        },
    )
    assert pairs == [
        {
            "deepprime_target_locus_id": "target_deep",
            "pridict2_target_locus_id": "target_near",
            "hamming_distance": 1,
            "differing_position_1based": 1,
            "deepprime_base": "A",
            "pridict2_base": "C",
        }
    ]


def test_equivalent_sources_share_transcript_oriented_design_id() -> None:
    wide = list("A" * 74)
    spacer = "CACCTACGTACGTACGTACG"
    wide[4:24] = spacer
    wide[24:27] = "TGG"
    wide_initial = "".join(wide)
    nick_index = 21
    pbs_target = wide_initial[16:21]
    rtt_original_target = wide_initial[nick_index : nick_index + 10]
    rtt_target = list(rtt_original_target)
    rtt_target[4] = "C" if rtt_target[4] != "C" else "A"
    rtt_target = "".join(rtt_target)
    wide_mutated = wide_initial[: nick_index + 4] + rtt_target[4] + wide_initial[nick_index + 5 :]

    deepprime, _, _ = canonicalize_deepprime(
        {
            "Wide target sequence\n(Target 74bps)": wide_initial,
            "Edited target sequence\n(masked by x)": (
                "X" * 16 + pbs_target + rtt_target + "X" * 43
            ),
            "PBSlen": 5,
            "RTlen": 10,
            "RT-PBSlen": 15,
            "Edit_pos": 5,
            "Edit_len": 1,
            "RHA_len": 5,
            "type_sub": 1,
            "type_ins": 0,
            "type_del": 0,
        }
    )
    pbs = reverse_complement(pbs_target)
    rtt = reverse_complement(rtt_target)
    pridict2, _, _ = canonicalize_pridict2_sheet2(
        {
            "wide_initial_target": wide_initial,
            "wide_mutated_target": wide_mutated,
            "spacer": spacer,
            "PBS": pbs,
            "RTT": rtt,
            "Extension_seq": rtt + pbs,
            "PBSlength": 5,
            "RTTlength": 10,
            "Correction_Type": "Replacement",
            "Correction_Length": 1,
            "Editing_Position": 4,
            "RT_initial_location": "[21, 31]",
            "RT_mutated_location": "[21, 31]",
            "RTToverhanglength": 5,
        }
    )

    assert deepprime.pbs == pbs
    assert deepprime.rtt == rtt
    assert deepprime.rtt_original == reverse_complement(rtt_original_target)
    assert deepprime.design_id == pridict2.design_id


def test_pridict2_context_mapping_preserves_paper_verified_mmr_and_assay() -> None:
    sheet2 = pridict2_sheet2_conditions()
    assert sheet2["HEKaverageedited"]["mmr_status"] == "deficient"
    assert sheet2["K562averageedited"]["mmr_status"] == "proficient"
    assert sheet2["K562MLH1dnaverageedited"]["editor_system"] == "PE4"
    assert sheet2["AdVaverageedited"]["target_context"] == (
        "mixed_integrated_and_episomal_reporter"
    )

    sheet7 = pridict2_sheet7_conditions()
    assert sheet7["HEK293T_edited_percentage_endogenous"]["mmr_status"] == ("deficient")
    assert sheet7["K562_edited_percentage_reporter"]["assay_type"] == ("integrated_reporter")
