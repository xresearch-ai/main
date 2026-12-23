from typing import Self

import numpy as np
from numpy.typing import NDArray
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.utils.validation import validate_data


class PairProducts(TransformerMixin, BaseEstimator):  # type: ignore[misc]
    def __init__(self, n_compound_features: int) -> None:
        self.n_compound_features = n_compound_features

    def fit(self, X: object, y: object = None) -> Self:
        data = validate_data(self, X, dtype=float)
        if not 0 < self.n_compound_features < data.shape[1]:
            raise ValueError("В матрице должны быть признаки и молекулы, и мишени.")
        return self

    def transform(self, X: object) -> NDArray[np.float64]:
        data = validate_data(self, X, reset=False, dtype=float)
        split = self.n_compound_features
        products = data[:, :split, None] * data[:, None, split:]
        return np.column_stack((data, products.reshape(len(data), -1)))
