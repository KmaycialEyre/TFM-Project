"""Check the repaired rebuild entry and alignment of generated scoring resources."""
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "src"))


def test_rebuild_dispatches_valid_cli_after_verifying_inputs(tmp_path, monkeypatch):
    import main
    from unified_data.__main__ import build_parser
    (tmp_path / "data").mkdir()
    records = {}
    args = SimpleNamespace(workers=2, output=tmp_path / "built", wide_table=tmp_path / "wide.parquet")
    for name in ("deepprime", "pridict2"):
        path = tmp_path / (name + ".xlsx")
        path.write_bytes(name.encode())
        records[name] = {"local_path": path.name, "sha256": hashlib.sha256(path.read_bytes()).hexdigest()}
        setattr(args, name, path)
    (tmp_path / "data/sources.json").write_text(json.dumps(records))
    calls = []
    monkeypatch.setattr(main, "ROOT", tmp_path)
    monkeypatch.setattr(main.subprocess, "run", lambda command, **kwargs: calls.append(command))
    main.rebuild_data(args)
    parsed = build_parser().parse_args(calls[0][3:])
    assert parsed.command == "build-all" and parsed.workers == 2
    assert parsed.wide_table == args.wide_table and parsed.output == args.output
    args.deepprime.write_bytes(b"incorrect workbook")
    with pytest.raises(ValueError, match="hash mismatch"):
        main.rebuild_data(args)
    assert len(calls) == 1


def test_cpu_resource_builder_preserves_frozen_source_order(tmp_path):
    from prepare_resources import prepare_features
    from pipeline.schema import CATEGORICAL_DNA_WIDTHS, FeatureContract
    from pipeline.features import SourceFeatureTransformer
    registry = ROOT / "data/feature_registry.yaml"
    contract = FeatureContract.from_registry(registry, "F1_sequence_v1")
    rows = []
    for index, (identity, cell, locus, label) in enumerate([
        ("source-a", "HEK293T", "locus-a", .1),
        ("source-b", "HEK293T", "locus-b", .8),
        ("hela-a", "HeLa", "locus-a", .3),
        ("hela-b", "HeLa", "locus-b", .4),
    ]):
        row = {f: ("A" * CATEGORICAL_DNA_WIDTHS[f] if f in CATEGORICAL_DNA_WIDTHS else float(index + 1))
               for f in contract.columns}
        row.update(observation_id=identity, cell_line=cell, target_locus_id=locus, editing_efficiency_fraction=label)
        rows.append(row)
    frame = pd.DataFrame(rows)
    wide = tmp_path / "wide.parquet"
    frame.to_parquet(wide, index=False)
    manifest = tmp_path / "source.parquet"
    pd.DataFrame({"observation_id": ["source-b", "source-a"], "target_locus_id": ["locus-b", "locus-a"],
                  "row_position": [17, 91], "role": ["source_train", "source_validation"]}).to_parquet(manifest, index=False)
    resources = tmp_path / "resources"
    metadata = prepare_features(wide, manifest, registry, resources)
    assert metadata["source_rows"] == 2 and metadata["hela_rows"] == 2 and metadata["feature_width"] == 107
    assets = resources / "data/design_assets"
    assert pd.read_parquet(assets / "source_meta.parquet").observation_id.tolist() == ["source-b", "source-a"]
    np.testing.assert_array_equal(np.load(assets / "source_labels.npy"), np.array([.8, .1], dtype=np.float32))
    transformer = SourceFeatureTransformer.load(resources / "data/tfm_features/transformer.npz")
    np.testing.assert_array_equal(np.load(resources / "data/tfm_features/source_scaled.npy"),
                                  transformer.transform(frame.iloc[[1, 0]]))
    bad = pd.read_parquet(manifest)
    bad.loc[0, "target_locus_id"] = "wrong-locus"
    bad.to_parquet(manifest, index=False)
    with pytest.raises(ValueError, match="locus identities"):
        prepare_features(wide, manifest, registry, tmp_path / "invalid")
