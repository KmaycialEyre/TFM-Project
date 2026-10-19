from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
_REPO_ROOT = REPOSITORY_ROOT
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))
import tests
import pytest

import tfm_pe.generation.pridict2.api as generator_api
from tfm_pe.data.unified.features import reverse_complement, validate_edit_alignment
from tfm_pe.data.unified.pipeline import feature_columns, load_feature_registry
from tfm_pe.generation.pridict2 import (
    EditRequest,
    GenerationConfig,
    generate,
    generate_batch,
    tfm_feature_frame,
)
from tfm_pe.generation.pridict2.cli import main as cli_main
from tfm_pe.generation.pridict2.cli import write_result
from tfm_pe.generation.pridict2.core import classify_nicking_guide

SMOKE_SEQUENCE = (
    "GCCTGGAGGTGTCTGGGTCCCTCCCCCACCCGACTACTTCACTCTCTGTCCTCTCTGCCCAGGAGCCCAGGAT"
    "GTGCGAGTTCAAGTGGCTACGGCCGA(G/C)GTGCGAGGCCAGCTCGGGGGCACCGTGGAGCTGCCGTGCCACC"
    "TGCTGCCACCTGTTCCTGGACTGTACATCTCCCTGGTGACCTGGCAGCGCCCAGATGCACCTGCGAACCACCAG"
    "AATGTGGCCGC"
)
FIXTURE_PATH = Path(__file__).parent / 'fixtures/pridict2_generator_golden.json'
UPSTREAM_BATCH_PATH = (
    Path(__file__).parent / 'fixtures/pridict2_batch_template.csv'
)


@pytest.fixture(scope="module")
def smoke_result():
    return generate(EditRequest("smoke_seq1", SMOKE_SEQUENCE))


def _candidate_key_digest(frame: pd.DataFrame) -> str:
    keys = sorted(
        {
            (
                row.target_strand,
                row.spacer_u6,
                row.pbs,
                row.rtt,
                int(row.pbs_length),
                int(row.rt_overhang_length),
                int(row.rtt_length),
                int(row.edit_position) - 1,
            )
            for row in frame.itertuples(index=False)
        }
    )
    payload = json.dumps(keys, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _nicking_key_digest(frame: pd.DataFrame) -> str:
    keys = sorted(
        {
            (
                row.target_strand,
                row.pridict2_spacer_19,
                int(row.nick_to_edit_distance),
                "PE3b" if row.pe3_class == "PE3b" else "No_PE3b",
                (
                    "Nicking_PAM_disrupt"
                    if row.pam_disrupted
                    else "No_nicking_PAM_disrupt"
                ),
                row.context_30nt,
                row.oligo_forward.upper(),
                row.oligo_reverse.upper(),
            )
            for row in frame.itertuples(index=False)
        }
    )
    payload = json.dumps(keys, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _assert_candidate_sequence_invariants(frame: pd.DataFrame) -> None:
    for row in frame.itertuples(index=False):
        original_rtt_target = reverse_complement(row.rtt_original)
        edited_rtt_target = reverse_complement(row.rtt)
        validate_edit_alignment(
            original_rtt_target,
            edited_rtt_target,
            row.edit_type,
            int(row.edit_position),
            int(row.edit_length),
        )
        assert row.extension == row.rtt + row.pbs
        assert row.wide_initial_target[9:29] == row.spacer
        assert row.wide_initial_target[29:32] == row.pam_before
        assert row.wide_mutated_target[29:32] == row.pam_after
        assert row.wide_initial_target[26 : 26 + len(original_rtt_target)] == (
            original_rtt_target
        )
        assert row.wide_mutated_target[26 : 26 + len(edited_rtt_target)] == edited_rtt_target
        expected_rha = (
            len(row.rtt) - int(row.edit_position) + 1
            if row.edit_type == "deletion"
            else len(row.rtt) - int(row.edit_position) - int(row.edit_length) + 1
        )
        assert int(row.right_homology_arm_length) == expected_rha


def test_official_smoke_candidate_set_matches_frozen_upstream(smoke_result) -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))
    candidates = smoke_result.candidates
    assert len(candidates) == fixture["candidate_rows"]
    assert candidates["target_strand"].value_counts().to_dict() == fixture["target_strand_rows"]
    assert sorted(candidates["pbs_length"].unique()) == fixture["pbs_lengths"]
    assert sorted(candidates["rt_overhang_length"].unique()) == fixture[
        "rt_overhang_lengths"
    ]
    assert _candidate_key_digest(candidates) == fixture["candidate_key_sha256"]
    assert smoke_result.requests.iloc[0]["warnings"] == "flank_below_documented_100"


def test_all_official_batch_examples_match_frozen_upstream_generation() -> None:
    fixture = json.loads(FIXTURE_PATH.read_text(encoding="utf-8"))["official_batch"]
    source = pd.read_csv(UPSTREAM_BATCH_PATH)
    requests = [
        EditRequest(row.sequence_name, row.editseq) for row in source.itertuples(index=False)
    ]
    result = generate_batch(
        requests,
        GenerationConfig(include_nicking=True, include_ngs_primers=True),
    )
    assert result.errors.empty
    for request in requests:
        expected = fixture[request.sequence_name]
        request_id = result.requests.set_index("sequence_name").loc[
            request.sequence_name, "request_id"
        ]
        candidates = result.candidates.loc[result.candidates["request_id"].eq(request_id)]
        nicking = result.nicking_guides.loc[
            result.nicking_guides["request_id"].eq(request_id)
        ]
        primer = result.primers.loc[result.primers["request_id"].eq(request_id)].iloc[0]
        assert len(candidates) == expected["candidate_rows"]
        assert candidates["target_strand"].value_counts().to_dict() == expected[
            "target_strand_rows"
        ]
        assert _candidate_key_digest(candidates) == expected["candidate_key_sha256"]
        _assert_candidate_sequence_invariants(candidates)
        assert len(nicking) == expected["nicking_rows"]
        assert _nicking_key_digest(nicking) == expected["nicking_key_sha256"]
        assert primer["left_primer"] == expected["left_primer"]
        assert primer["right_primer"] == expected["right_primer"]
        assert primer["product_size"] == expected["product_size"]
        assert primer["primer_pair_penalty"] == pytest.approx(
            expected["primer_pair_penalty"], abs=1e-12
        )


def test_canonical_spacer_and_extension_invariants(smoke_result) -> None:
    candidates = smoke_result.candidates
    assert candidates["spacer"].str.len().eq(20).all()
    assert candidates["spacer_u6"].str.len().eq(20).all()
    assert candidates["spacer_u6"].str.startswith("G").all()
    assert (candidates["extension"] == candidates["rtt"] + candidates["pbs"]).all()
    assert (
        candidates["right_homology_arm_length"] == candidates["rt_overhang_length"]
    ).all()
    # The official fixture contains at least one spacer whose natural first base is not G.
    assert (candidates["spacer"] != candidates["spacer_u6"]).any()
    _assert_candidate_sequence_invariants(candidates)


def test_design_ids_are_request_independent_and_features_are_deduplicated() -> None:
    result = generate_batch(
        [EditRequest("source_a", SMOKE_SEQUENCE), EditRequest("source_b", SMOKE_SEQUENCE)]
    )
    requests = result.requests.set_index("sequence_name")
    assert requests.loc["source_a", "request_id"] != requests.loc["source_b", "request_id"]
    ids_by_request = {
        request_id: set(group["design_id"])
        for request_id, group in result.candidates.groupby("request_id")
    }
    assert len(ids_by_request) == 2
    assert len(result.candidates) == 1530
    assert len(result.features) == 765
    assert len({frozenset(ids) for ids in ids_by_request.values()}) == 1


def test_tfm_feature_frame_is_exact_frozen_73_column_contract(smoke_result) -> None:
    expected = feature_columns(load_feature_registry(), "F1_sequence_v1")
    feature_frame = tfm_feature_frame(smoke_result)
    assert feature_frame.shape == (765, 73)
    assert feature_frame.index.name == "design_id"
    assert feature_frame.columns.tolist() == expected
    assert feature_frame.index.is_unique
    forbidden = ("score", "prediction", "rank", "percentile", "deepcas9", "pridict")
    assert not [column for column in feature_frame if any(x in column.lower() for x in forbidden)]


def test_nicking_and_primers_are_separate_and_unscored() -> None:
    result = generate(
        EditRequest("smoke_seq1", SMOKE_SEQUENCE),
        GenerationConfig(include_nicking=True, include_ngs_primers=True),
    )
    assert len(result.nicking_guides) == 41
    assert result.nicking_guides["pe3_class"].value_counts().to_dict() == {
        "PE3": 35,
        "PE3b": 6,
    }
    assert set(result.nicking_guides["spacer"].str.len()) == {20}
    assert len(result.primers) == 1
    assert result.primers.iloc[0]["product_size"] == 181
    combined_columns = [
        *result.candidates.columns,
        *result.nicking_guides.columns,
        *result.primers.columns,
    ]
    forbidden = ("score", "prediction", "rank", "percentile", "deepcas9")
    assert not [column for column in combined_columns if any(x in column.lower() for x in forbidden)]
    assert not set(result.nicking_guides["nicking_guide_id"]) & set(result.features["design_id"])


def test_nicking_classification_covers_pam_disruption_boundaries() -> None:
    assert classify_nicking_guide(-6) == ("PE3", False)
    assert classify_nicking_guide(-5) == ("PE3b", True)
    assert classify_nicking_guide(-4) == ("PE3b", True)
    assert classify_nicking_guide(-3) == ("PE3", False)
    assert classify_nicking_guide(-2) == ("PE3b", False)
    assert classify_nicking_guide(16) == ("PE3b", False)
    assert classify_nicking_guide(17) == ("PE3", False)


def test_batch_isolates_invalid_request_and_is_deterministic() -> None:
    requests = [
        EditRequest("valid", SMOKE_SEQUENCE),
        EditRequest("invalid", "A" * 100 + "(A/A)" + "C" * 100),
    ]
    first = generate_batch(requests)
    second = generate_batch(requests)
    assert len(first.candidates) == 765
    assert first.requests.set_index("sequence_name").loc["invalid", "status"] == "error"
    assert first.errors.loc[first.errors["sequence_name"] == "invalid", "code"].tolist() == [
        "declared_edit_absent"
    ]
    pd.testing.assert_frame_equal(first.candidates, second.candidates)
    pd.testing.assert_frame_equal(first.features, second.features)
    with pytest.raises(ValueError, match="sequence_name values must be unique"):
        generate_batch(
            [EditRequest("duplicate", SMOKE_SEQUENCE), EditRequest("duplicate", SMOKE_SEQUENCE)]
        )
    with pytest.raises(ValueError, match="at least one"):
        generate_batch([])


def test_batch_commits_each_request_atomically_on_unexpected_feature_failure(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    official = pd.read_csv(UPSTREAM_BATCH_PATH).set_index("sequence_name")
    original = generator_api.compute_f1_sequence
    calls = 0

    def fail_first_feature(design):
        nonlocal calls
        calls += 1
        if calls == 1:
            raise RuntimeError("injected feature failure")
        return original(design)

    monkeypatch.setattr(generator_api, "compute_f1_sequence", fail_first_feature)
    result = generate_batch(
        [
            EditRequest("broken", SMOKE_SEQUENCE),
            EditRequest("healthy", official.loc["replacement1", "editseq"]),
        ]
    )
    requests = result.requests.set_index("sequence_name")
    assert len(result.requests) == 2
    assert requests.loc["broken", "status"] == "error"
    assert requests.loc["healthy", "status"] == "ok"
    broken_id = requests.loc["broken", "request_id"]
    healthy_id = requests.loc["healthy", "request_id"]
    assert not result.candidates["request_id"].eq(broken_id).any()
    assert result.candidates["request_id"].eq(healthy_id).sum() == 459
    assert result.errors.loc[result.errors["request_id"].eq(broken_id), "code"].tolist() == [
        "unexpected_generation_error"
    ]


def test_generation_config_rejects_invalid_ranges_and_canonicalizes_duplicates() -> None:
    config = GenerationConfig(pbs_lengths=[7, 7, 8], rt_overhang_lengths=[3, 3, 4])
    assert config.pbs_lengths == (7, 8)
    assert config.rt_overhang_lengths == (3, 4)
    with pytest.raises(ValueError, match="pbs_lengths"):
        GenerationConfig(pbs_lengths=[])
    with pytest.raises(ValueError, match="pbs_lengths"):
        GenerationConfig(pbs_lengths=[0])
    with pytest.raises(ValueError, match="rt_overhang_lengths"):
        GenerationConfig(rt_overhang_lengths=[-1])
    with pytest.raises(ValueError, match="max_edit_distance"):
        GenerationConfig(max_edit_distance=0)
    with pytest.raises(ValueError, match="max_edit_length"):
        GenerationConfig(max_edit_length=0)


def test_edit_length_boundaries_and_invalid_inputs() -> None:
    flank = "A" * 100
    outside = generate(EditRequest("long", flank + "(+" + "C" * 16 + ")" + flank))
    assert outside.requests.iloc[0]["outside_validated_range"]
    assert "outside_pridict2_validated_edit_range" in outside.requests.iloc[0]["warnings"]

    too_long = generate(EditRequest("too_long", flank + "(+" + "C" * 41 + ")" + flank))
    assert too_long.requests.iloc[0]["status"] == "error"
    assert too_long.errors.iloc[0]["code"] == "edit_too_long"

    short = generate(EditRequest("short", "A" * 98 + "(A/C)" + "T" * 100))
    assert short.errors.iloc[0]["code"] == "insufficient_flanking_sequence"

    invalid_dna = generate(EditRequest("invalid_dna", "A" * 100 + "(A/C)" + "N" * 100))
    assert invalid_dna.errors.iloc[0]["code"] == "invalid_dna"

    malformed = generate(EditRequest("malformed", "A" * 100 + "A/C" + "T" * 100))
    assert malformed.errors.iloc[0]["code"] == "invalid_edit_brackets"


@pytest.mark.parametrize(
    ("name", "sequence", "edit_type", "edit_length"),
    [
        ("multi", SMOKE_SEQUENCE.replace("(G/C)G", "(GG/CT)"), "substitution", 2),
        ("insertion", SMOKE_SEQUENCE.replace("(G/C)", "(+A)G"), "insertion", 1),
        ("deletion", SMOKE_SEQUENCE.replace("(G/C)", "(-G)"), "deletion", 1),
    ],
)
def test_supported_edit_types_generate_features(
    name: str, sequence: str, edit_type: str, edit_length: int
) -> None:
    result = generate(EditRequest(name, sequence))
    assert result.requests.iloc[0]["status"] == "ok"
    assert set(result.candidates["edit_type"]) == {edit_type}
    assert set(result.candidates["edit_length"]) == {edit_length}
    assert len(result.features) == len(result.candidates)


def test_no_pam_and_primer_failure_are_independent_structured_errors() -> None:
    sequence = "A" * 100 + "(A/C)" + "A" * 100
    result = generate(
        EditRequest("no_pam", sequence),
        GenerationConfig(include_ngs_primers=True),
    )
    assert result.requests.iloc[0]["status"] == "no_candidates"
    assert result.candidates.empty
    assert result.primers.empty
    assert set(result.errors["code"]) == {"no_candidate", "primer_pair_unavailable"}


def test_cli_parquet_csv_and_refuse_overwrite(tmp_path: Path) -> None:
    parquet_dir = tmp_path / "parquet"
    csv_dir = tmp_path / "csv"
    common = [
        "single",
        "--sequence-name",
        "smoke_seq1",
        "--sequence",
        SMOKE_SEQUENCE,
    ]
    assert cli_main([*common, "--output-dir", str(parquet_dir)]) == 0
    assert cli_main([*common, "--output-dir", str(csv_dir), "--format", "csv"]) == 0
    parquet_candidates = pd.read_parquet(parquet_dir / "candidates.parquet")
    csv_candidates = pd.read_csv(csv_dir / "candidates.csv")
    assert _candidate_key_digest(parquet_candidates) == _candidate_key_digest(csv_candidates)
    assert json.loads((parquet_dir / "manifest.json").read_text())["row_counts"][
        "features"
    ] == 765
    assert all(
        field.type == pa.string() for field in pq.read_schema(parquet_dir / "errors.parquet")
    )
    assert pq.read_schema(parquet_dir / "nicking_guides.parquet").field(
        "nick_to_edit_distance"
    ).type == pa.int64()
    with pytest.raises(FileExistsError):
        cli_main([*common, "--output-dir", str(parquet_dir)])
    output_file = tmp_path / "not-a-directory"
    output_file.write_text("preserve me", encoding="utf-8")
    with pytest.raises(FileExistsError, match="not a directory"):
        cli_main([*common, "--output-dir", str(output_file)])
    assert output_file.read_text(encoding="utf-8") == "preserve me"


def test_cli_rejects_empty_or_null_batch_cells(tmp_path: Path) -> None:
    empty = tmp_path / "empty.csv"
    empty.write_text("sequence_name,editseq\n", encoding="utf-8")
    with pytest.raises(ValueError, match="at least one"):
        cli_main(["batch", "--input", str(empty), "--output-dir", str(tmp_path / "out")])

    missing = tmp_path / "missing.csv"
    missing.write_text("sequence_name,editseq\nmissing,\n", encoding="utf-8")
    with pytest.raises(ValueError, match="null values"):
        cli_main(
            ["batch", "--input", str(missing), "--output-dir", str(tmp_path / "out")]
        )


def test_cli_batch_writes_successes_and_structured_failures_together(tmp_path: Path) -> None:
    source = tmp_path / "mixed.csv"
    pd.DataFrame(
        [
            {"sequence_name": "valid", "editseq": SMOKE_SEQUENCE},
            {
                "sequence_name": "invalid",
                "editseq": "A" * 100 + "(A/A)" + "C" * 100,
            },
        ]
    ).to_csv(source, index=False)
    output_dir = tmp_path / "mixed-output"
    assert (
        cli_main(
            ["batch", "--input", str(source), "--output-dir", str(output_dir)]
        )
        == 1
    )
    requests = pd.read_parquet(output_dir / "requests.parquet").set_index("sequence_name")
    assert requests.loc["valid", "status"] == "ok"
    assert requests.loc["invalid", "status"] == "error"
    assert len(pd.read_parquet(output_dir / "candidates.parquet")) == 765
    errors = pd.read_parquet(output_dir / "errors.parquet")
    assert errors[["sequence_name", "code"]].to_dict("records") == [
        {"sequence_name": "invalid", "code": "declared_edit_absent"}
    ]


def test_cli_output_is_atomic_when_table_write_fails(
    tmp_path: Path, smoke_result, monkeypatch: pytest.MonkeyPatch
) -> None:
    output_dir = tmp_path / "atomic"
    calls = 0
    original = pd.DataFrame.to_csv

    def fail_second_write(self, *args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise OSError("injected write failure")
        return original(self, *args, **kwargs)

    monkeypatch.setattr(pd.DataFrame, "to_csv", fail_second_write)
    requests = [EditRequest("smoke_seq1", SMOKE_SEQUENCE)]
    with pytest.raises(OSError, match="injected write failure"):
        write_result(smoke_result, output_dir, "csv", requests)
    assert not output_dir.exists()
    assert not list(tmp_path.glob(".atomic.staging-*"))


def test_import_does_not_load_prediction_frameworks() -> None:
    code = (
        "import sys; import tfm_pe.generation.pridict2; "
        "bad=[x for x in ('torch','tensorflow','pridict') if x in sys.modules]; "
        "raise SystemExit(1 if bad else 0)"
    )
    subprocess.run([sys.executable, "-c", code], check=True)
