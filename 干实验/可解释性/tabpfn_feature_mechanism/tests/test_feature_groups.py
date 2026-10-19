from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

from pathlib import Path

import yaml
from feature_groups import load_feature_groups

CATEGORICAL_WIDTHS = {
    "pam_before": 3,
    "pam_after": 3,
    "base_before_edit": 1,
    "base_after_edit": 1,
    "base_before_nick": 1,
    "base_after_nick": 1,
}


def test_feature_groups_cover_the_frozen_73_to_107_contract() -> None:
    root = (REPOSITORY_ROOT / '干实验/可解释性/tabpfn_feature_mechanism')
    values = yaml.safe_load((root / 'configs/feature_groups.yaml').read_text())
    raw = tuple(feature for spec in values["groups"].values() for feature in spec["features"])
    encoded = []
    for feature in raw:
        width = CATEGORICAL_WIDTHS.get(feature)
        if width is None:
            encoded.append(feature)
        else:
            encoded.extend(
                f"{feature}__position_{position}__{base}"
                for position in range(width)
                for base in "ACGT"
            )
    groups = load_feature_groups(
        root / 'configs/feature_groups.yaml',
        contract_name="F1_sequence_v1",
        raw_feature_names=raw,
        encoded_feature_names=tuple(encoded),
    )
    assert len(raw) == len(set(raw)) == 73
    assert len(encoded) == len(set(encoded)) == 107
    assert len(groups) == 6
    assert sum(len(group.encoded_indices) for group in groups) == 107
