from collections.abc import Mapping

import pandas as pd
from sklearn.metrics import fbeta_score, make_scorer
from sklearn.model_selection import GridSearchCV
from sklearn.pipeline import Pipeline
from threadpoolctl import threadpool_limits

from ml.features import CROSSED, FEATURE_SETS, NUMERIC_FEATURES
from ml.pipeline import make_model
from ml.splits import make_folds

BETA = 0.5
SELECTED_C = 0.01
SELECTED_THRESHOLD = 0.4

PARAM_GRID = {
    "model__estimator__C": [0.01, 0.1, 1.0],
    "model__threshold": [percent / 100 for percent in range(20, 81, 5)],
}
F05_SCORER = make_scorer(fbeta_score, beta=BETA, zero_division=0)


def fit_candidates(
    X_train: pd.DataFrame, y_train: pd.Series, ids_train: pd.DataFrame
) -> dict[str, GridSearchCV]:
    cv = make_folds(X_train, y_train, ids_train, group_col=None, outer=False)
    searches = {}
    for feature_set in FEATURE_SETS:
        search = GridSearchCV(
            make_model(feature_set),
            PARAM_GRID,
            scoring=F05_SCORER,
            cv=cv,
            refit=True,
            error_score="raise",
        )
        searches[feature_set] = search.fit(X_train, y_train)
    return searches


def best_candidate(searches: Mapping[str, GridSearchCV]) -> str:
    return max(searches, key=lambda feature_set: searches[feature_set].best_score_)


def fit_selected(pairs: pd.DataFrame) -> Pipeline:
    model = make_model(CROSSED).set_params(
        model__estimator__C=SELECTED_C, model__threshold=SELECTED_THRESHOLD
    )
    with threadpool_limits(limits=1):
        model.fit(pairs[NUMERIC_FEATURES], pairs["label"])
    return model
