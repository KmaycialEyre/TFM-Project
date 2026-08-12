from pathlib import Path

import numpy as np
import pandas as pd

from official_reference.common import OfficialReferenceConfig
from official_reference.deepprime import EDITED_COLUMN, FEATURE_COLUMNS, TARGET_COLUMN, encode_sequences
from official_reference.oped import FC_WIDTHS, encode_order3
from official_reference.pridict2 import prepare_official_frame


def test_official_config_is_repo_relative_and_gpu_restricted():
    config = OfficialReferenceConfig.load()
    assert config.root.name == "TFM-Project"
    assert not str(config.values["sources"]["deepprime"]["repo"]).startswith("/")
    assert {
        config.runtime["deepprime_physical_gpu"],
        config.runtime["pridict2_physical_gpu"],
        config.runtime["oped_physical_gpu"],
    } <= {4, 5}


def test_deepprime_sequence_encoding_matches_signed_one_hot():
    target = "A" * 74
    edited = "x" * 74
    encoded = encode_sequences(pd.DataFrame({TARGET_COLUMN: [target], EDITED_COLUMN: [edited]}))
    assert encoded.shape == (1, 4, 2, 74)
    np.testing.assert_array_equal(encoded[0, :, 0, 0], np.asarray([1, -1, -1, -1]))
    np.testing.assert_array_equal(encoded[0, :, 1, 0], np.asarray([-1, -1, -1, -1]))
    assert len(FEATURE_COLUMNS) == 24


def test_pridict_native_frame_derives_author_aliases():
    values = {column: [1] for column in prepare_official_frame.__globals__["DIRECT_COLUMNS"]}
    for column in (
        "wide_initial_target",
        "wide_mutated_target",
        "Correction_Type",
        "protospacerlocation_only_initial",
        "PBSlocation",
        "RT_initial_location",
        "RT_mutated_location",
    ):
        values[column] = ["Replacement" if column == "Correction_Type" else "A"]
    values["deepeditposition_intermediate_individual"] = [None]
    frame = prepare_official_frame(pd.DataFrame(values))
    assert frame.loc[0, "RTlength"] == 1
    assert frame.loc[0, "RToverhanglength"] == 1
    assert frame.loc[0, "deepeditposition_lst"] == "[1]"


def test_pridict_native_frame_normalizes_quoted_multi_edit_positions():
    values = {column: [1] for column in prepare_official_frame.__globals__["DIRECT_COLUMNS"]}
    for column in (
        "wide_initial_target",
        "wide_mutated_target",
        "Correction_Type",
        "protospacerlocation_only_initial",
        "PBSlocation",
        "RT_initial_location",
        "RT_mutated_location",
    ):
        values[column] = ["Replacement" if column == "Correction_Type" else "A"]
    values["deepeditposition_intermediate_individual"] = ["['40', '41']"]
    frame = prepare_official_frame(pd.DataFrame(values))
    assert frame.loc[0, "deepeditposition_lst"] == "[40, 41]"


def test_oped_exact_checkpoint_widths_and_token_shapes():
    frame = pd.DataFrame(
        {"oriented_74nt_window": ["A" * 74], "pbs": ["AC"], "rtt": ["GT"]}
    )
    encoded = encode_order3(frame)
    assert FC_WIDTHS == (1024, 2048, 2048, 1024, 1024, 256)
    assert [tuple(value.shape) for value in encoded] == [
        (1, 47),
        (1, 17),
        (1, 50),
        (1, 46),
        (1, 16),
        (1, 49),
        (1, 45),
        (1, 15),
        (1, 48),
    ]
