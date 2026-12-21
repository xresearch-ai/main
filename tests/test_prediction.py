from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import sessionmaker

from app.core.config import Settings
from app.main import create_app
from app.services.contracts import (
    ModelInfo,
    PairFeatures,
    Prediction,
    PredictionRecord,
    UnknownCatalogId,
)

REQUEST = {"compound_id": "CHEMBL123", "target_id": "ENSG456"}
FEATURES = PairFeatures(312.5, None, 45.0, 1, 2, 3, 2, 5, 6, 7)
MODEL_INFO = ModelInfo("test-model", "logistic_regression", ("logp", "molecular_weight"), 0.4)
PREDICTION = Prediction(0.46, 1, MODEL_INFO.model_version, MODEL_INFO.threshold)


class SmallCatalog:
    def get_features(self, compound_id: str, target_id: str) -> PairFeatures:
        if compound_id != REQUEST["compound_id"]:
            raise UnknownCatalogId("compound_id", compound_id)
        if target_id != REQUEST["target_id"]:
            raise UnknownCatalogId("target_id", target_id)
        return FEATURES


class RecordingPredictor:
    def __init__(self, info: ModelInfo | None = MODEL_INFO) -> None:
        self.info = info
        self.inputs: list[PairFeatures] = []

    def get_model_info(self) -> ModelInfo | None:
        return self.info

    def predict(self, features: PairFeatures) -> Prediction:
        self.inputs.append(features)
        return PREDICTION


class RecordingWriter:
    def __init__(self) -> None:
        self.records: list[PredictionRecord] = []

    def save(self, record: PredictionRecord) -> None:
        self.records.append(record)


class FailingWriter:
    def save(self, record: PredictionRecord) -> None:
        raise OperationalError("private query", {"secret": "private value"}, RuntimeError())


type PredictionApi = tuple[TestClient, FastAPI, RecordingPredictor, RecordingWriter]


@pytest.fixture
def api(tmp_path: Path) -> Iterator[PredictionApi]:
    app = create_app(Settings(model_dir=tmp_path, postgres_password=None))
    predictor = RecordingPredictor()
    writer = RecordingWriter()
    with TestClient(app) as client:
        app.state.predictor = predictor
        app.state.feature_catalog = SmallCatalog()
        app.state.session_factory = sessionmaker()
        app.state.prediction_writer_factory = lambda session: writer
        yield client, app, predictor, writer


def test_forward_returns_saved_prediction(api: PredictionApi) -> None:
    client, _, predictor, writer = api
    before = datetime.now(UTC)

    response = client.post("/forward", json=REQUEST)

    assert response.status_code == 200
    assert predictor.inputs == [FEATURES]
    (record,) = writer.records
    assert record.prediction == PREDICTION
    assert record.prediction_id.version == 4
    assert record.created_at.utcoffset() == timedelta(0)
    assert before <= record.created_at <= datetime.now(UTC)
    assert record.compound_id == REQUEST["compound_id"]
    assert record.target_id == REQUEST["target_id"]
    assert response.json() == {
        **REQUEST,
        "prediction_id": str(record.prediction_id),
        "model_version": PREDICTION.model_version,
        "score": PREDICTION.score,
        "predicted_label": PREDICTION.predicted_label,
        "threshold": PREDICTION.threshold,
        "created_at": record.created_at.isoformat().replace("+00:00", "Z"),
    }


@pytest.mark.parametrize(
    "body",
    [
        {"compound_id": REQUEST["compound_id"]},
        {**REQUEST, "target_id": 123},
        {**REQUEST, "compound_id": "  "},
        {**REQUEST, "target_id": "x" * 129},
        {**REQUEST, "score": 0.5},
    ],
)
def test_forward_rejects_invalid_input(api: PredictionApi, body: dict[str, object]) -> None:
    client, _, predictor, writer = api

    response = client.post("/forward", json=body)

    assert response.status_code == 422
    assert isinstance(response.json()["detail"], list)
    assert not predictor.inputs
    assert not writer.records


@pytest.mark.parametrize("field", ["compound_id", "target_id"])
def test_forward_reports_unknown_catalog_id(api: PredictionApi, field: str) -> None:
    client, _, predictor, writer = api

    response = client.post("/forward", json={**REQUEST, field: "unknown"})

    assert response.status_code == 404
    assert response.json() == {"detail": f"Unknown {field}: unknown"}
    assert not predictor.inputs
    assert not writer.records


@pytest.mark.parametrize(
    ("state_field", "detail"),
    [
        ("feature_catalog", "Feature catalog is unavailable"),
        ("prediction_writer_factory", "Prediction storage is unavailable"),
        ("session_factory", "Database is unavailable"),
    ],
)
def test_forward_requires_dependencies(
    api: PredictionApi,
    state_field: str,
    detail: str,
) -> None:
    client, app, predictor, writer = api
    setattr(app.state, state_field, None)

    response = client.post("/forward", json=REQUEST)

    assert response.status_code == 503
    assert response.json() == {"detail": detail}
    assert not predictor.inputs
    assert not writer.records


def test_missing_model_leaves_app_running(tmp_path: Path) -> None:
    app = create_app(Settings(model_dir=tmp_path, postgres_password=None))

    with TestClient(app) as client:
        assert app.state.predictor is None
        assert client.get("/docs").status_code == 200
        assert client.get("/models").status_code == 503
        assert client.post("/forward", json=REQUEST).status_code == 503


def test_predictor_without_model_info_is_unavailable(api: PredictionApi) -> None:
    client, _, predictor, writer = api
    predictor.info = None

    assert client.get("/models").status_code == 503
    assert client.post("/forward", json=REQUEST).status_code == 503
    assert not predictor.inputs
    assert not writer.records


def test_forward_returns_safe_error_when_save_fails(api: PredictionApi) -> None:
    client, app, predictor, _ = api
    app.state.prediction_writer_factory = lambda session: FailingWriter()

    response = client.post("/forward", json=REQUEST)

    assert predictor.inputs == [FEATURES]
    assert response.status_code == 503
    assert response.json() == {"detail": "Prediction storage is unavailable"}


def test_models_uses_predictor_metadata(api: PredictionApi) -> None:
    client, _, _, _ = api

    response = client.get("/models")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "model_version": MODEL_INFO.model_version,
                "model_type": MODEL_INFO.model_type,
                "input_features": list(MODEL_INFO.input_features),
                "threshold": MODEL_INFO.threshold,
            }
        ]
    }
