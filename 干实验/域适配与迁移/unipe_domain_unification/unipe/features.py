from __future__ import annotations

from dataclasses import dataclass

import pandas as pd
import yaml

from .constants import AUDIT_METADATA, NEVER_MODEL_FEATURES, RETRIEVAL_METADATA
from .paths import FEATURE_REGISTRY


@dataclass(frozen=True)
class FeatureRoles:
    model_sequence: tuple[str, ...]
    model_context: tuple[str, ...]
    retrieval_metadata: tuple[str, ...]
    audit_metadata: tuple[str, ...]
    never_features: tuple[str, ...]
    zero_shot_disabled: tuple[str, ...]
    source: str


def load_feature_roles(path=FEATURE_REGISTRY) -> FeatureRoles:
    payload = yaml.safe_load(path.read_text(encoding="utf-8"))
    sets = payload.get("feature_sets", {})
    f1 = tuple(sets.get("F1_sequence_v1", {}).get("features", ()))
    f0 = tuple(sets.get("F0_core_v1", {}).get("features", ()))
    context = tuple(sets.get("F1_context_v1", {}).get("features", ()))
    never = tuple(payload.get("never_features", ()))
    return FeatureRoles(
        model_sequence=tuple(dict.fromkeys((*f0, *f1))),
        model_context=context,
        retrieval_metadata=tuple(sorted(RETRIEVAL_METADATA)),
        audit_metadata=tuple(sorted(AUDIT_METADATA)),
        never_features=tuple(sorted(set(never) | NEVER_MODEL_FEATURES)),
        zero_shot_disabled=("cell_line",),
        source=str(path),
    )


def assert_no_forbidden_model_features(columns: list[str], roles: FeatureRoles | None = None) -> None:
    roles = roles or load_feature_roles()
    overlap = sorted(set(columns) & set(roles.never_features))
    if overlap:
        raise ValueError(f"forbidden columns in model matrix: {overlap}")


def model_matrix(frame: pd.DataFrame, columns: list[str], roles: FeatureRoles | None = None) -> pd.DataFrame:
    roles = roles or load_feature_roles()
    assert_no_forbidden_model_features(columns, roles)
    missing = [column for column in columns if column not in frame.columns]
    if missing:
        raise KeyError(f"missing model columns: {missing}")
    return frame.loc[:, columns].copy()
