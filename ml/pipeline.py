from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import FixedThresholdClassifier
from sklearn.pipeline import Pipeline, make_pipeline
from sklearn.preprocessing import StandardScaler

from ml.features import COMPOUND_FEATURES, CROSSED, FEATURE_SETS
from ml.splits import SEED
from ml.transformers import PairProducts


def make_model(feature_set: str) -> Pipeline:
    expansion = (
        make_pipeline(PairProducts(len(COMPOUND_FEATURES)), StandardScaler())
        if feature_set == CROSSED
        else "passthrough"
    )
    select = ColumnTransformer([("numeric", "passthrough", FEATURE_SETS[feature_set])])
    classifier = FixedThresholdClassifier(
        LogisticRegression(solver="liblinear", l1_ratio=0.0, max_iter=2000, random_state=SEED),
        threshold=0.5,
        pos_label=1,
        response_method="predict_proba",
    )
    return Pipeline(
        [
            ("select", select),
            ("impute", SimpleImputer(strategy="median", keep_empty_features=True)),
            ("scale", StandardScaler()),
            ("interactions", expansion),
            ("model", classifier),
        ]
    )
