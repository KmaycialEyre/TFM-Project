from __future__ import annotations

import json

import numpy as np
import pytest
from tfm_pe.tfm_interfaces import LimiX16M, TabFM, TabPFN3, create_tfm
from tfm_pe.tfm_interfaces.settings import DEFAULT_CONFIG_PATH


class FakeRegressor:
    def fit(self, X, y):
        self.mean_ = float(np.asarray(y).mean())
        return self

    def predict(self, X):
        return np.full(len(X), self.mean_)


class FakeClassifier:
    def fit(self, X, y):
        self.classes_ = np.unique(y)
        return self

    def predict(self, X):
        return np.full(len(X), self.classes_[0])

    def predict_proba(self, X):
        output = np.zeros((len(X), len(self.classes_)))
        output[:, 0] = 1.0
        return output


class FakeLimiXPredictor:
    def predict(self, X_train, y_train, X_test, task_type):
        if task_type == "Classification":
            output = np.zeros((len(X_test), 2))
            output[:, 1] = 1.0
            return output
        return np.full(len(X_test), np.asarray(y_train).mean())


@pytest.fixture
def data():
    X = np.arange(24, dtype=np.float32).reshape(8, 3)
    y_reg = np.linspace(10.0, 24.0, 8)
    y_cls = np.asarray(["low", "high"] * 4)
    return X, y_reg, y_cls


@pytest.mark.parametrize("adapter", [TabPFN3, TabFM])
def test_standard_regression_contract(adapter, data):
    X, y, _ = data
    model = adapter(task="regression", estimator=FakeRegressor())
    assert model.fit(X, y) is model
    assert model.predict(X[:2]).shape == (2,)


@pytest.mark.parametrize("adapter", [TabPFN3, TabFM])
def test_standard_classification_contract(adapter, data):
    X, _, y = data
    model = adapter(task="classification", estimator=FakeClassifier())
    model.fit(X, y)
    assert model.predict(X[:3]).shape == (3,)
    assert model.predict_proba(X[:3]).shape == (3, 2)


def test_limix_classification_maps_back_original_labels(data):
    X, _, y = data
    model = LimiX16M(task="classification", predictor=FakeLimiXPredictor())
    model.fit(X, y)
    assert model.predict_proba(X[:2]).shape == (2, 2)
    assert model.predict(X[:2]).tolist() == ["low", "low"]


def test_limix_regression_restores_target_scale(data):
    X, y, _ = data
    model = LimiX16M(task="regression", predictor=FakeLimiXPredictor())
    model.fit(X, y)
    assert np.allclose(model.predict(X[:2]), y.mean())


def test_registry_aliases():
    assert isinstance(create_tfm("tabpfn-v3", "regression", estimator=FakeRegressor()), TabPFN3)
    assert isinstance(
        create_tfm("limix-16m", "classification", predictor=FakeLimiXPredictor()), LimiX16M
    )


def test_registry_rejects_unknown_name():
    with pytest.raises(ValueError, match="unknown TFM"):
        create_tfm("unknown", "regression")


def test_backend_paths_are_replaceable_through_config(tmp_path):
    payload = json.loads(DEFAULT_CONFIG_PATH.read_text(encoding="utf-8"))
    configured_path = tmp_path / "shared-tabpfn.ckpt"
    payload["backends"]["tabpfn3"]["weights"]["regression"] = str(configured_path)
    config_path = tmp_path / "tfm_backends.json"
    config_path.write_text(json.dumps(payload), encoding="utf-8")

    model = TabPFN3(
        "regression",
        config_path=config_path,
        estimator=FakeRegressor(),
    )
    assert model.model_path == configured_path
