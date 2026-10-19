#!/usr/bin/env python3
from __future__ import annotations

from tfm_pe.paths import REPOSITORY_ROOT

import sys
from pathlib import Path

ROOT = (REPOSITORY_ROOT / '干实验/可解释性/feature_perturbation_regimes')
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from analyze import CELL_META, load_inputs, run, same_edit_type_geometry


def test_mouse_is_out_of_spec() -> None:
    assert CELL_META["mouse_hepatocyte_in_vivo"]["optiprime_spec"] == "out_of_spec_hela_default"
    assert CELL_META["K562"]["species"] == "human"
    assert CELL_META["K562"]["regime"] == CELL_META["mouse_hepatocyte_in_vivo"]["regime"]
    assert CELL_META["HeLa"]["regime"] != CELL_META["K562"]["regime"]


def test_same_edit_type_does_not_keep_geometry_first_in_hela() -> None:
    raw = load_inputs()
    geometry = same_edit_type_geometry(raw["groups"], raw["geometry"])
    hela = geometry.loc[geometry["cell"] == "HeLa"].iloc[0]
    assert not bool(hela["geometry_still_first_if_same_edit_only"])
    k562 = geometry.loc[geometry["cell"] == "K562"].iloc[0]
    assert bool(k562["geometry_still_first_if_same_edit_only"])
    assert float(k562["inflation_cross_over_same"]) > 1.5


def test_run_writes_tables(tmp_path: Path) -> None:
    tables = run(tmp_path)
    alignment = tables["alignment_spec_status"]
    mouse = alignment.loc[
        (alignment["scope"] == "per_cell")
        & (alignment["cell"] == "mouse_hepatocyte_in_vivo")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    assert mouse["usable_in_primary_claim"] == False
    exact = alignment.loc[
        (alignment["scope"] == "exact_released_pooled")
        & (alignment["group"] == "spacer_and_local_sequence")
    ].iloc[0]
    assert exact["usable_in_primary_claim"] == True
    assert (tmp_path / "RESULTS.md").is_file()


if __name__ == "__main__":
    test_mouse_is_out_of_spec()
    test_same_edit_type_does_not_keep_geometry_first_in_hela()
    from tempfile import TemporaryDirectory

    with TemporaryDirectory() as folder:
        test_run_writes_tables(Path(folder))
    print("all checks passed")
