import os
from math import isfinite
from unittest.mock import MagicMock

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.api.dependencies.prediction import get_prediction_service
from app.api.middleware.metrics import app_metrics
from app.repositories.metrics_repository import MetricsRepository
from app.services.contracts import UnknownCatalogId
from app.services.prediction import PredictionService


def test_business_metrics(app: FastAPI, client: TestClient) -> None:
    service = MagicMock(spec=PredictionService)
    service.forward.side_effect = UnknownCatalogId("compound_id", "unknown")
    app.dependency_overrides[get_prediction_service] = lambda: service

    factory = MagicMock()
    app.state.session_factory = factory
    session = factory.return_value.__enter__.return_value
    session.execute.side_effect = SQLAlchemyError("internal detail")

    assert client.get("/info?x=ignored").status_code == 200
    assert client.get("/auth/me").status_code == 401
    assert (
        client.post("/forward", json={"compound_id": "unknown", "target_id": "T1"}).status_code
        == 404
    )
    assert client.post("/forward", json={}).status_code == 422
    assert client.get("/models").status_code == 503
    assert client.get("/history").status_code == 503
    assert client.delete("/history").status_code == 401
    assert client.get("/compounds").status_code == 503
    assert client.get("/targets").status_code == 503
    assert client.post("/auth/token", json={}).status_code == 422
    for path in ("/health", "/docs", "/docs/oauth2-redirect", "/redoc", "/openapi.json"):
        client.get(path)
    assert client.get("/missing").status_code == 404
    assert client.get("/forward").status_code == 405
    stats = client.get("/stats")
    assert stats.status_code == 503
    assert "internal detail" not in stats.text

    rows = [call.args[0] for call in session.add.call_args_list]
    assert [(row.method, row.endpoint, row.status_code) for row in rows] == [
        ("GET", "/info", 200),
        ("GET", "/auth/me", 401),
        ("POST", "/forward", 404),
        ("POST", "/forward", 422),
        ("GET", "/models", 503),
        ("GET", "/history", 503),
        ("DELETE", "/history", 401),
        ("GET", "/compounds", 503),
        ("GET", "/targets", 503),
        ("POST", "/auth/token", 422),
    ]
    assert session.commit.call_count == len(rows)
    assert all(isfinite(row.duration_ms) and row.duration_ms >= 0 for row in rows)


def test_metrics_opt_in(app: FastAPI, client: TestClient) -> None:
    @app.get("/unobserved-test-route")
    def unobserved() -> None:
        pass

    @app.get("/reports")
    @app_metrics
    async def reports() -> None:
        pass

    factory = MagicMock()
    app.state.session_factory = factory
    session = factory.return_value.__enter__.return_value

    assert client.get("/unobserved-test-route").status_code == 200
    assert client.get("/reports").status_code == 200
    session.add.assert_called_once()
    assert session.add.call_args.args[0].endpoint == "/reports"


def test_failed_metric_write(
    app: FastAPI, client: TestClient, caplog: pytest.LogCaptureFixture
) -> None:
    factory = MagicMock()
    app.state.session_factory = factory
    session = factory.return_value.__enter__.return_value
    session.commit.side_effect = SQLAlchemyError("internal detail")
    response = client.get("/info")
    assert response.status_code == 200
    assert response.json()["name"] == "XR-DRPG"
    session.rollback.assert_called_once()
    assert "Failed to save metrics" in caplog.text
    assert "internal detail" not in caplog.text


def test_invalid_filters(app: FastAPI, client: TestClient) -> None:
    app.state.session_factory = MagicMock()
    for path in ("", "info", "/info?key=value", "//info", "/" + "x" * 128):
        assert client.get("/stats", params={"endpoint": path}).status_code == 422
    for method in ("get", "PATCH", ""):
        response = client.get("/stats", params={"method": method})
        assert response.status_code == 422
        error = response.json()["detail"][0]
        assert error["loc"] == ["query", "method"]
        assert "input" not in error


def test_postgres_stats(app: FastAPI, client: TestClient) -> None:
    url = os.getenv("XR_TEST_POSTGRES_URL")
    if not url:
        pytest.skip("Set XR_TEST_POSTGRES_URL to a migrated test PostgreSQL database")

    engine = create_engine(url)
    try:
        with engine.begin() as connection:
            connection.exec_driver_sql(
                "CREATE TEMP TABLE request_metrics "
                "(LIKE public.request_metrics INCLUDING ALL) ON COMMIT DROP"
            )
            connection.exec_driver_sql("SET LOCAL search_path TO pg_temp")
            factory = sessionmaker(bind=connection)
            app.state.session_factory = factory

            def stats(**filters: str) -> dict[str, object]:
                response = client.get("/stats", params=filters)
                assert response.status_code == 200
                data: dict[str, object] = response.json()
                return data

            empty = stats()
            assert empty == {
                "total_requests": 0,
                "successful_requests": 0,
                "failed_requests": 0,
                "latency_ms": dict.fromkeys(("mean", "p50", "p90", "p95", "p99")),
            }
            with factory() as session:
                repository = MetricsRepository(session)
                repository.record("GET", "/history", 200, 10)
                repository.record("DELETE", "/history", 204, 20)
                repository.record("GET", "/info", 302, 30)
                repository.record("POST", "/forward", 422, 40)

            assert stats() == {
                "total_requests": 4,
                "successful_requests": 2,
                "failed_requests": 2,
                "latency_ms": pytest.approx(
                    {"mean": 25, "p50": 25, "p90": 37, "p95": 38.5, "p99": 39.7}
                ),
            }
            assert stats(endpoint="/models") == empty
            assert stats(endpoint="/history", method="POST") == empty
            assert stats(endpoint="/history")["successful_requests"] == 2
            assert stats(method="GET") == {
                "total_requests": 2,
                "successful_requests": 1,
                "failed_requests": 1,
                "latency_ms": pytest.approx(
                    {"mean": 20, "p50": 20, "p90": 28, "p95": 29, "p99": 29.8}
                ),
            }
            assert stats(endpoint="/history", method="DELETE") == {
                "total_requests": 1,
                "successful_requests": 1,
                "failed_requests": 0,
                "latency_ms": dict.fromkeys(("mean", "p50", "p90", "p95", "p99"), 20),
            }
    finally:
        engine.dispose()
