"""Read and write fitted pipelines in trusted local artifact directories."""

import pickle
import platform
from importlib.metadata import version
from pathlib import Path
from tempfile import NamedTemporaryFile
from typing import Literal, Self

from pydantic import BaseModel, ConfigDict, Field, PositiveFloat, PositiveInt, model_validator
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import FixedThresholdClassifier
from sklearn.pipeline import Pipeline
from sklearn.utils.validation import check_is_fitted

from ml.features import FEATURE_SETS

DEFAULT_MODEL_DIR = Path(__file__).resolve().parents[1] / "artifacts" / "models" / "logreg-v1"
DEFAULT_MODEL_VERSION = "logreg-v1"
type TrainingOrigin = Literal["fixed_hyperparameters", "notebook_grid_search"]


class LibraryVersions(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    python: str
    scikit_learn: str
    numpy: str
    scipy: str
    pandas: str

    @classmethod
    def current(cls) -> Self:
        return cls(
            python=platform.python_version(),
            scikit_learn=version("scikit-learn"),
            numpy=version("numpy"),
            scipy=version("scipy"),
            pandas=version("pandas"),
        )


class ModelMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True, allow_inf_nan=False)

    model_version: str = Field(min_length=1)
    model_type: Literal["logistic_regression"] = "logistic_regression"
    feature_set: str
    input_features: tuple[str, ...]
    threshold: float = Field(ge=0, le=1)
    c: PositiveFloat
    regularization: Literal["l2"] = "l2"
    seed: int
    n_pairs: PositiveInt
    training_origin: TrainingOrigin
    versions: LibraryVersions

    @model_validator(mode="after")
    def validate_features(self) -> Self:
        if self.feature_set not in FEATURE_SETS:
            raise ValueError("Unknown feature set.")
        if self.input_features != tuple(FEATURE_SETS[self.feature_set]):
            raise ValueError("Unexpected input feature order.")
        return self


def _fitted_classifier(pipeline: Pipeline) -> FixedThresholdClassifier:
    check_is_fitted(pipeline)
    classifier = pipeline[-1] if pipeline.steps else None
    if not isinstance(classifier, FixedThresholdClassifier):
        raise ValueError("Expected a fixed-threshold classifier at the end of the pipeline.")
    if (
        tuple(classifier.classes_) != (0, 1)
        or classifier.pos_label != 1
        or classifier.response_method != "predict_proba"
    ):
        raise ValueError("Expected a probability score for positive class 1.")
    return classifier


def _input_features(pipeline: Pipeline) -> tuple[str, ...]:
    selector = pipeline[0]
    if not isinstance(selector, ColumnTransformer):
        raise ValueError("Expected a column selector at the start of the pipeline.")
    check_is_fitted(selector)
    return tuple(selector.transformers_[0][2])


def _replace_file(path: Path, content: bytes) -> None:
    with NamedTemporaryFile(dir=path.parent, delete=False) as output:
        staged = Path(output.name)
        try:
            output.write(content)
            output.close()
            staged.chmod(0o644)
            staged.replace(path)
        finally:
            staged.unlink(missing_ok=True)


def export_model(
    pipeline: Pipeline,
    directory: Path,
    *,
    feature_set: str,
    model_version: str = DEFAULT_MODEL_VERSION,
    n_pairs: int,
    training_origin: TrainingOrigin,
) -> ModelMetadata:
    """Save the fitted pipeline and its metadata to a local artifact directory."""
    classifier = _fitted_classifier(pipeline)
    metadata = ModelMetadata(
        model_version=model_version,
        feature_set=feature_set,
        input_features=_input_features(pipeline),
        threshold=classifier.threshold,
        c=classifier.estimator_.C,
        seed=classifier.estimator_.random_state,
        n_pairs=n_pairs,
        training_origin=training_origin,
        versions=LibraryVersions.current(),
    )
    directory.mkdir(parents=True, exist_ok=True)
    _replace_file(directory / "model.pkl", pickle.dumps(pipeline, protocol=pickle.HIGHEST_PROTOCOL))
    _replace_file(directory / "metadata.json", (metadata.model_dump_json(indent=2) + "\n").encode())
    return metadata


def load_model(directory: Path) -> tuple[Pipeline, ModelMetadata]:
    """Load a fitted pipeline from a trusted local artifact directory."""
    metadata = ModelMetadata.model_validate_json((directory / "metadata.json").read_bytes())
    current = LibraryVersions.current()
    if current.python.split(".")[:2] != metadata.versions.python.split(".")[:2]:
        raise ValueError(f"Model requires Python {metadata.versions.python} (major/minor).")
    for library in ("scikit_learn", "numpy", "scipy", "pandas"):
        expected = getattr(metadata.versions, library)
        if expected != getattr(current, library):
            raise ValueError(f"Model requires {library}=={expected}.")

    path = directory / "model.pkl"
    try:
        with path.open("rb") as source:
            pipeline = pickle.load(source)
    except (pickle.UnpicklingError, EOFError, ImportError, AttributeError, ValueError) as error:
        raise ValueError(f"Cannot load model from {path}: {error}") from error
    if not isinstance(pipeline, Pipeline):
        raise ValueError(f"Expected a fitted sklearn Pipeline in {path}.")
    classifier = _fitted_classifier(pipeline)
    if classifier.threshold != metadata.threshold:
        raise ValueError("Pipeline threshold does not match model metadata.")
    if _input_features(pipeline) != metadata.input_features:
        raise ValueError("Pipeline input features do not match model metadata.")
    return pipeline, metadata
