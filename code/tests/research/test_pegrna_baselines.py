from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from tfm_pe.pegrna_baselines.deepprime import DeepPrimeNetwork, DeepPrimeRegressor
from tfm_pe.pegrna_baselines.oped import encode_oped
from tfm_pe.pegrna_baselines.pridict2 import PRIDICT2LibraryNetwork
from tfm_pe.pegrna_baselines.schema import (
    DEEPPRIME_FEATURES,
    EDITED_74_COLUMN,
    LABEL_COLUMN,
    PBS_SEQUENCE_COLUMN,
    RTT_SEQUENCE_COLUMN,
    TARGET_47_COLUMN,
    TARGET_74_COLUMN,
    add_extension_sequence_columns,
)
from tfm_pe.pegrna_baselines.tree_models import DeepPrimeFeatureXGBoost


def _frame(rows: int = 8) -> pd.DataFrame:
    values: dict[str, object] = {
        TARGET_74_COLUMN: ["ACGT" * 18 + "AC"] * rows,
        EDITED_74_COLUMN: ["X" * 9 + "ACGT" * 8 + "AC" + "X" * 31] * rows,
        LABEL_COLUMN: np.linspace(1.0, 20.0, rows),
    }
    for index, feature in enumerate(DEEPPRIME_FEATURES):
        values[feature] = np.linspace(index + 1.0, index + 2.0, rows)
    values["PBS_length"] = [12] * rows
    values["RTT_length"] = [22] * rows
    values["extension_length"] = [34] * rows
    return pd.DataFrame(values)


def test_deepprime_extension_strings_are_recovered() -> None:
    frame = add_extension_sequence_columns(_frame(2))
    assert frame[PBS_SEQUENCE_COLUMN].str.len().tolist() == [12, 12]
    assert frame[RTT_SEQUENCE_COLUMN].str.len().tolist() == [22, 22]
    assert frame[TARGET_47_COLUMN].str.len().tolist() == [47, 47]


def test_deepprime_network_shape() -> None:
    model = DeepPrimeNetwork()
    output = model(torch.randn(4, 4, 2, 74), torch.randn(4, 24))
    assert output.shape == (4, 1)
    assert torch.all(output >= 0)


def test_deepprime_cpu_train_save_load(tmp_path) -> None:
    frame = _frame(8)
    model = DeepPrimeRegressor(device="cpu", random_state=1)
    model.fit(frame, validation=frame, epochs=1, batch_size=4, patience=1)
    prediction = model.predict(frame, batch_size=4)
    assert prediction.shape == (8,)
    checkpoint = tmp_path / "deepprime.pt"
    model.save(checkpoint)
    loaded = DeepPrimeRegressor.load(checkpoint, device="cpu")
    assert loaded.predict(frame, batch_size=4).shape == (8,)


def test_oped_encoding_order_and_padding() -> None:
    frame = add_extension_sequence_columns(_frame(3))
    encoded = encode_oped(
        frame,
        max_lengths={
            TARGET_47_COLUMN: 47,
            PBS_SEQUENCE_COLUMN: 17,
            RTT_SEQUENCE_COLUMN: 40,
        },
    )
    assert len(encoded) == 9
    assert encoded[0].shape == (3, 47)
    assert encoded[1].shape == (3, 17)
    assert encoded[2].shape == (3, 40)
    assert int(encoded[0].max()) <= 4
    assert int(encoded[3].max()) <= 16
    assert int(encoded[6].max()) <= 64


def test_pridict2_library_network_shape() -> None:
    model = PRIDICT2LibraryNetwork()
    initial = torch.randint(1, 5, (4, 74))
    mutated = torch.randint(1, 5, (4, 74))
    local = torch.zeros((4, 74), dtype=torch.bool)
    local[:, 4:24] = True
    output = model(initial, mutated, local, local, torch.randn(4, 24))
    assert output.shape == (4,)


def test_xgboost_uses_only_our_checkpoint(tmp_path) -> None:
    frame = _frame(16)
    model = DeepPrimeFeatureXGBoost(
        random_state=1,
        model_parameters={"n_estimators": 5, "max_depth": 2, "n_jobs": 1},
    )
    model.fit(frame)
    checkpoint = tmp_path / "tree.json"
    model.save(checkpoint)
    assert checkpoint.is_file()
    assert (tmp_path / "tree.json.meta.json").is_file()
    assert model.predict(frame).shape == (16,)
