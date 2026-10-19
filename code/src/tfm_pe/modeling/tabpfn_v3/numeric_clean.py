"""Equivalent array-only ordinal cleaning for the finite numeric F1 input contract.

Reuse TabPFN's dataset initialization verbatim, substituting only its cleaning
function in an instance-local function namespace. No installed package/global
function is modified. Category inference and all learned preprocessing remain
per context and are supplied by the original TabPFN implementation.
"""

from types import FunctionType, MethodType

import numpy as np


class NumericOrdinalEncoder:
    _numeric_array_transform = True
    # Compatibility with TabPFN's dtype-alignment wrapper for its public API.

    def __init__(self, categories):
        self.categories = categories
        self.named_transformers_ = {}

    def transform(self, values):
        values = np.asarray(values, dtype=np.float64)
        if not np.isfinite(values).all():
            raise ValueError("Numeric cleaning requires finite input")
        result = values.copy()
        for column, categories in self.categories.items():
            positions = np.searchsorted(categories, values[:, column])
            bounded = np.minimum(positions, len(categories) - 1)
            known = (positions < len(categories)) & (categories[bounded] == values[:, column])
            result[:, column] = np.where(known, positions, -1)
        return result


def clean_numeric_data(X, feature_schema, *, passthrough_inf=False):
    from tabpfn.preprocessing.clean import clean_data
    from tabpfn.preprocessing.datamodel import FeatureModality

    array = np.asarray(X)
    if array.dtype.kind not in "fiu" or not np.isfinite(array).all():
        return clean_data(X, feature_schema, passthrough_inf=passthrough_inf)
    categories = {
        column: np.unique(array[:, column].astype(np.float64))
        for column in feature_schema.indices_for(FeatureModality.CATEGORICAL)
    }
    encoder = NumericOrdinalEncoder(categories)
    return encoder.transform(array), encoder, feature_schema


def enable_numeric_cleaning(estimator):
    original = estimator._initialize_dataset_preprocessing.__func__
    if "clean_data" not in original.__globals__:
        raise RuntimeError("Unsupported TabPFN initialization contract")
    namespace = {**original.__globals__, "clean_data": clean_numeric_data}
    adapted = FunctionType(
        original.__code__, namespace, original.__name__, original.__defaults__, original.__closure__
    )
    adapted.__kwdefaults__ = original.__kwdefaults__
    estimator._initialize_dataset_preprocessing = MethodType(adapted, estimator)
