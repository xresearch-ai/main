from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.db.session import create_session_factory
from app.services.contracts import ModelInfo


class MetadataProvider:
    def get_model_info(self) -> ModelInfo:
        return ModelInfo("v-test", "classifier", ("logp", "tpsa"), 0.63)


def test_info(app: FastAPI, client: TestClient) -> None:
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json()["model"] is None
    app.state.predictor = MetadataProvider()
    info = client.get("/info").json()
    assert info["name"] == "XR-DRPG"
    assert info["description"]
    assert any("IC50" in line for line in info["limitations"])
    assert info["model"] == {
        "model_version": "v-test",
        "model_type": "classifier",
        "input_features": ["logp", "tpsa"],
        "threshold": 0.63,
    }


def test_health(app: FastAPI, client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 503
    assert response.json() == {
        "status": "not_ready",
        "database": False,
        "model": False,
        "catalog": False,
    }
    app.state.predictor = MetadataProvider()
    app.state.feature_catalog = object()
    assert client.get("/health").status_code == 503
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False})
    try:
        app.state.session_factory = create_session_factory(engine)
        ready = client.get("/health")
        assert ready.status_code == 200
        assert ready.json() == {
            "status": "ready",
            "database": True,
            "model": True,
            "catalog": True,
        }
        app.state.feature_catalog = None
        assert client.get("/health").status_code == 503
    finally:
        engine.dispose()
