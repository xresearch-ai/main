from dataclasses import dataclass
from datetime import datetime
from typing import Literal, Protocol
from uuid import UUID

Label = Literal[0, 1]


class UnknownCatalogId(LookupError):
    def __init__(self, field: Literal["compound_id", "target_id"], value: str) -> None:
        self.field = field
        self.value = value
        super().__init__(f"Unknown {field}: {value}")


@dataclass(frozen=True, slots=True)
class PairFeatures:
    """Features in model input order. None marks a missing measurement."""

    molecular_weight: float | None
    logp: float | None
    tpsa: float | None
    h_bond_donors: float | None
    h_bond_acceptors: float | None
    rotatable_bonds: float | None
    aromatic_rings: float | None
    n_go_functions: float | None
    n_go_processes: float | None
    n_pathways: float | None


class FeatureCatalog(Protocol):
    def get_features(self, compound_id: str, target_id: str) -> PairFeatures:
        """Resolve both IDs independently. Raise UnknownCatalogId for an absent ID."""


@dataclass(frozen=True, slots=True)
class Prediction:
    """Class-1 score and label assigned by the fitted pipeline."""

    score: float
    predicted_label: Label
    model_version: str
    threshold: float


class Predictor(Protocol):
    def predict(self, features: PairFeatures) -> Prediction: ...


@dataclass(frozen=True, slots=True)
class PredictionRecord:
    """Prediction history entry with a UTC creation timestamp."""

    prediction_id: UUID
    compound_id: str
    target_id: str
    prediction: Prediction
    created_at: datetime


class PredictionWriter(Protocol):
    def save(self, record: PredictionRecord) -> None:
        """Commit synchronously before returning. Roll back on failure."""


@dataclass(frozen=True, slots=True)
class ModelInfo:
    model_version: str
    model_type: str
    input_features: tuple[str, ...]
    threshold: float


class ModelMetadataProvider(Protocol):
    def get_model_info(self) -> ModelInfo | None:
        """Return loaded model metadata, or None while the model is unavailable."""


@dataclass(frozen=True, slots=True)
class CurrentUser:
    user_id: UUID
    username: str
