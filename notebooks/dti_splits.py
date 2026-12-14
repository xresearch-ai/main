from collections.abc import Iterator

import numpy as np
import pandas as pd
from dti_data import PAIR_IDS
from numpy.typing import NDArray
from sklearn.model_selection import BaseCrossValidator, StratifiedGroupKFold
from sklearn.utils import check_random_state, indexable

SEED = 42
type Fold = tuple[NDArray[np.intp], NDArray[np.intp]]


class DoubleColdSplit(BaseCrossValidator):
    def __init__(self, n_splits: int = 3, random_state: int = SEED) -> None:
        self.n_splits = n_splits
        self.random_state = random_state

    def get_n_splits(self, X: object = None, y: object = None, groups: object = None) -> int:
        return self.n_splits**2

    def split(self, X: object, y: object = None, groups: object = None) -> Iterator[Fold]:
        X, y, groups = indexable(X, y, groups)
        
        pair_ids = X if groups is None else groups
        
        labels = np.zeros(len(pair_ids), dtype=int) if y is None else y
        
        rng = check_random_state(self.random_state)
        
        compound_folds, target_folds = (
            self._assign_folds(X, labels, pair_ids[column], rng) for column in PAIR_IDS
        )

        for compound_fold in range(self.n_splits):
            held_compounds = compound_folds == compound_fold
            
            for target_fold in range(self.n_splits):
                held_targets = target_folds == target_fold
                train = np.flatnonzero(~held_compounds & ~held_targets)
                test = np.flatnonzero(held_compounds & held_targets)
                yield train, test

    def _assign_folds(
        self, X: object, labels: object, group_ids: pd.Series, rng: np.random.RandomState
    ) -> NDArray[np.intp]:
        splitter = StratifiedGroupKFold(
            n_splits=self.n_splits, shuffle=True, random_state=rng.randint(2**31 - 1)
        )
        
        folds = np.empty(len(group_ids), dtype=np.intp)
        
        for fold, (_, held_out) in enumerate(splitter.split(X, labels, groups=group_ids)):
            folds[held_out] = fold
        return folds
