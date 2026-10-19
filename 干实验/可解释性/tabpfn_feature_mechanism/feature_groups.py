"""Frozen biological feature-group contract and encoded-column mapping."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import yaml


@dataclass(frozen=True)
class FeatureGroup:
    name: str
    description: str
    raw_features: tuple[str, ...]
    encoded_indices: np.ndarray
    encoded_features: tuple[str, ...]


def load_feature_groups(
    path: str | Path,
    *,
    contract_name: str,
    raw_feature_names: tuple[str, ...],
    encoded_feature_names: tuple[str, ...],
) -> tuple[FeatureGroup, ...]:
    """Load groups and prove exact one-to-one coverage of the feature contract."""

    with Path(path).open("r", encoding="utf-8") as handle:
        values = yaml.safe_load(handle)
    if str(values.get("feature_set")) != str(contract_name):
        raise ValueError(f"group feature set {values.get('feature_set')} != {contract_name}")
    group_specs = values.get("groups")
    if not isinstance(group_specs, dict) or not group_specs:
        raise ValueError("feature group configuration is empty")

    raw_owner: dict[str, str] = {}
    groups: list[FeatureGroup] = []
    encoded_owner = np.full(len(encoded_feature_names), "", dtype=object)
    for name, spec in group_specs.items():
        raw_features = tuple(map(str, spec["features"]))
        if not raw_features:
            raise ValueError(f"feature group is empty: {name}")
        for feature in raw_features:
            if feature in raw_owner:
                raise ValueError(
                    f"raw feature {feature} belongs to both {raw_owner[feature]} and {name}"
                )
            raw_owner[feature] = str(name)
        raw_set = set(raw_features)
        indices = np.asarray(
            [
                index
                for index, encoded in enumerate(encoded_feature_names)
                if encoded in raw_set
                or any(encoded.startswith(f"{raw}__position_") for raw in raw_set)
            ],
            dtype=np.int64,
        )
        if not len(indices):
            raise ValueError(f"feature group has no encoded columns: {name}")
        overlap = [encoded_feature_names[index] for index in indices if encoded_owner[index]]
        if overlap:
            raise ValueError(f"encoded features appear in multiple groups: {overlap}")
        encoded_owner[indices] = str(name)
        groups.append(
            FeatureGroup(
                name=str(name),
                description=str(spec.get("description", "")),
                raw_features=raw_features,
                encoded_indices=indices,
                encoded_features=tuple(encoded_feature_names[index] for index in indices),
            )
        )

    expected_raw = set(raw_feature_names)
    actual_raw = set(raw_owner)
    if actual_raw != expected_raw:
        raise ValueError(
            "feature groups must cover the raw contract exactly; "
            f"missing={sorted(expected_raw - actual_raw)}, "
            f"extra={sorted(actual_raw - expected_raw)}"
        )
    missing_encoded = [
        encoded_feature_names[index] for index in np.flatnonzero(encoded_owner == "")
    ]
    if missing_encoded:
        raise ValueError(f"encoded features lack a group: {missing_encoded}")
    return tuple(groups)


def group_manifest(groups: tuple[FeatureGroup, ...]) -> list[dict[str, object]]:
    return [
        {
            "name": group.name,
            "description": group.description,
            "raw_features": list(group.raw_features),
            "encoded_features": list(group.encoded_features),
            "raw_width": len(group.raw_features),
            "encoded_width": len(group.encoded_features),
        }
        for group in groups
    ]
