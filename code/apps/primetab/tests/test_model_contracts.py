from __future__ import annotations

import numpy as np
import pandas as pd
import torch
from models.deepprime.model import DeepPrimeF1Network
from models.deepprime.model import tensors as deepprime_tensors
from models.mlp.model import UnifiedMLP
from models.mlp.model import tensors as mlp_tensors
from models.oped.model import OPEDOrder3Network
from models.oped.model import tensors as oped_tensors
from models.pridict2_74bp.model import PRIDICT274F1Network
from models.pridict2_74bp.model import tensors as pridict_tensors
from pipeline.features import SourceFeatureTransformer
from pipeline.schema import EXTENSION, PBS, RTT, RTT_ORIGINAL, WINDOW, FeatureContract


def frame(rows: int = 4, width: int = 73) -> tuple[pd.DataFrame, SourceFeatureTransformer]:
    features = tuple(f"f{index}" for index in range(width))
    value = pd.DataFrame(np.arange(rows * width).reshape(rows, width), columns=features)
    value[WINDOW] = "A" * 74
    value[PBS] = "ACGT"
    value[RTT] = "ACGTAC"
    value[RTT_ORIGINAL] = "ACGTAC"
    value[EXTENSION] = value[RTT] + value[PBS]
    transformer = SourceFeatureTransformer(
        feature_names=features,
        median=np.zeros(width, dtype=np.float32),
        mean=np.zeros(width, dtype=np.float32),
        scale=np.ones(width, dtype=np.float32),
    )
    return value, transformer


def test_all_adapted_models_emit_one_scalar_per_row() -> None:
    value, transformer = frame()
    models_and_tensors = [
        (UnifiedMLP(73, hidden_dims=(16,), dropout=0), mlp_tensors(value, transformer)),
        (
            DeepPrimeF1Network(num_features=73, hidden_size=16, dropout=0),
            deepprime_tensors(value, transformer),
        ),
        (
            PRIDICT274F1Network(
                num_features=73,
                embedding_dim=4,
                hidden_dim=4,
                num_layers=1,
                numeric_dim=8,
                dropout=0,
            ),
            pridict_tensors(value, transformer),
        ),
        (
            OPEDOrder3Network(
                ntokens=[4, 16, 64],
                embedding_size=8,
                hidden_size=[16, 16, 16],
                hidden_size_fully=[16],
                output_size=1,
                nhead=2,
                num_encoder_layers=[1, 1, 1],
                dropout=0,
                softmax_bool=False,
                other_size=0,
            ),
            oped_tensors(value, transformer),
        ),
    ]
    for model, inputs in models_and_tensors:
        model.eval()
        with torch.inference_mode():
            output = model(*inputs)
        assert output.shape == (len(value),)
        assert torch.isfinite(output).all()


def test_fixed_dna_categories_expand_without_target_fitted_vocabulary() -> None:
    raw = tuple(f"numeric_{index}" for index in range(67)) + (
        "pam_before",
        "pam_after",
        "base_before_edit",
        "base_after_edit",
        "base_before_nick",
        "base_after_nick",
    )
    contract = FeatureContract(name="test", columns=raw)
    value = pd.DataFrame({name: [1.0, 2.0] for name in raw[:67]})
    value["pam_before"] = ["TGG", "AAA"]
    value["pam_after"] = ["AGG", "CCC"]
    value["base_before_edit"] = ["A", "C"]
    value["base_after_edit"] = ["C", "G"]
    value["base_before_nick"] = ["G", "T"]
    value["base_after_nick"] = ["T", "A"]
    transformer = SourceFeatureTransformer.fit(value, contract)
    encoded = transformer.transform(value)
    assert contract.encoded_width == 107
    assert transformer.width == 107
    assert encoded.shape == (2, 107)
    assert np.isfinite(encoded).all()
