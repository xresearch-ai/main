from collections.abc import Iterator
from numbers import Integral

import numpy as np
import pandas as pd
from numpy.typing import NDArray
from sklearn.model_selection import BaseCrossValidator, StratifiedGroupKFold
from sklearn.utils import check_random_state, indexable

from ml.features import PAIR_IDS

SEED = 42
type Fold = tuple[NDArray[np.intp], NDArray[np.intp]]


class DoubleColdSplit(BaseCrossValidator):  # type: ignore[misc]
    """Cross compound and target folds using the pair IDs in groups or X.

    Training rows have neither held-out group. Test rows have both. Rows
    sharing just one held-out group are omitted from that split.
    """

    __metadata_request__split = {"groups": True}
    n_splits: int
    random_state: int

    def __init__(self, n_splits: int = 3, random_state: int = SEED) -> None:
        if not isinstance(n_splits, Integral) or n_splits < 2:
            raise ValueError("n_splits должно быть целым числом не меньше 2.")
        self.n_splits = n_splits
        self.random_state = random_state

    def get_n_splits(self, X: object = None, y: object = None, groups: object = None) -> int:
        return self.n_splits**2

    def split(self, X: object, y: object = None, groups: object = None) -> Iterator[Fold]:
        X, y, groups = indexable(X, y, groups)
        pair_ids = X if groups is None else groups
        if not isinstance(pair_ids, pd.DataFrame) or not set(PAIR_IDS) <= set(pair_ids.columns):
            raise ValueError("Передайте DataFrame с compound_id и target_id в groups или X.")
        if pair_ids[PAIR_IDS].isna().any().any():
            raise ValueError("Идентификаторы молекул и мишеней должны быть заполнены.")

        labels = y if y is not None else np.zeros(len(pair_ids), dtype=int)
        rng = check_random_state(self.random_state)
        assignments = []
        for axis in PAIR_IDS:
            if pair_ids[axis].nunique() < self.n_splits:
                raise ValueError(f"Для {axis} недостаточно уникальных групп для разбиения.")
            splitter = StratifiedGroupKFold(
                n_splits=self.n_splits, shuffle=True, random_state=rng.randint(2**31 - 1)
            )
            assignment = np.empty(len(pair_ids), dtype=int)
            for fold, (_, test) in enumerate(splitter.split(X, labels, pair_ids[axis])):
                assignment[test] = fold
            assignments.append(assignment)

        compounds, targets = assignments
        for compound_fold in range(self.n_splits):
            held_compounds = compounds == compound_fold
            for target_fold in range(self.n_splits):
                held_targets = targets == target_fold
                train = np.flatnonzero(~held_compounds & ~held_targets)
                test = np.flatnonzero(held_compounds & held_targets)
                if not train.size or not test.size:
                    raise ValueError("Пустая часть двойного разбиения. Уменьшите n_splits.")
                yield train, test


def make_folds(
    features: pd.DataFrame,
    labels: pd.Series,
    entities: pd.DataFrame,
    group_col: str | None,
    *,
    outer: bool,
) -> list[Fold]:
    seed = SEED if outer else SEED + 1
    if group_col is None:
        splitter = DoubleColdSplit(n_splits=3 if outer else 2, random_state=seed)
        axes = PAIR_IDS
        folds = list(splitter.split(features, labels, groups=entities))
    else:
        grouped = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=seed)
        axes = [group_col]
        folds = list(grouped.split(features, labels, groups=entities[group_col]))

    tested = np.bincount(np.concatenate([test for _, test in folds]), minlength=len(labels))
    if not np.all(tested == 1):
        raise ValueError("Каждая наблюдаемая пара должна оцениваться один раз.")
    for train, test in folds:
        if min(labels.iloc[train].nunique(), labels.iloc[test].nunique()) != 2:
            raise ValueError("В каждом фолде должны присутствовать два класса.")
        for axis in axes:
            if set(entities[axis].iloc[train]).intersection(entities[axis].iloc[test]):
                raise ValueError(f"Группы {axis} пересекаются между train и test.")
    return folds
