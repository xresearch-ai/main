from datetime import UTC, datetime
from uuid import uuid4

from app.services.contracts import FeatureCatalog, PredictionRecord, PredictionWriter, Predictor


class ModelUnavailable(RuntimeError):
    """The model could not produce a valid prediction."""


class PredictionService:
    def __init__(
        self, catalog: FeatureCatalog, predictor: Predictor, writer: PredictionWriter
    ) -> None:
        self._catalog = catalog
        self._predictor = predictor
        self._writer = writer

    def forward(self, compound_id: str, target_id: str) -> PredictionRecord:
        features = self._catalog.get_features(compound_id, target_id)
        prediction = self._predictor.predict(features)
        record = PredictionRecord(
            prediction_id=uuid4(),
            compound_id=compound_id,
            target_id=target_id,
            prediction=prediction,
            created_at=datetime.now(UTC),
        )
        self._writer.save(record)
        return record
