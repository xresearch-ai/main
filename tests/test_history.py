from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.history import get_history_service
from app.core.config import Settings
from app.main import create_app
from app.schemas.history import HistoryQuery
from app.services.contracts import CurrentUser, Prediction, PredictionRecord
from app.services.history import HistoryService

NOW = datetime(2026, 1, 1, tzinfo=UTC)


class MemoryHistory:
    def __init__(self) -> None:
        self.records = [
            PredictionRecord(UUID(int=1), "C1", "T2", Prediction(0.2, 0, "v1", 0.4), NOW)
        ]
        self.last_query: HistoryQuery | None = None

    def page(self, query: HistoryQuery) -> tuple[list[PredictionRecord], int]:
        self.last_query = query
        return self.records[query.offset : query.offset + query.limit], len(self.records)

    def delete_all(self) -> int:
        count = len(self.records)
        self.records.clear()
        return count


def test_history_http_and_authorized_delete(tmp_path: Path) -> None:
    app = create_app(Settings(dataset_dir=tmp_path, model_dir=tmp_path))
    repository = MemoryHistory()
    app.dependency_overrides[get_history_service] = lambda: HistoryService(repository)
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(uuid4(), "tester")
    with TestClient(app) as client:
        app.state.session_factory = None
        params = {
            "compound_id": "C1",
            "target_id": "T2",
            "model_version": "v1",
            "predicted_label": "0",
            "date_from": "2026-01-01T03:00:00+03:00",
            "date_to": "2025-12-31T23:00:00-01:00",
            "limit": "1",
        }
        response = client.get("/history", params=params)
        assert response.status_code == 200
        assert repository.last_query == HistoryQuery(
            compound_id="C1",
            target_id="T2",
            model_version="v1",
            predicted_label=0,
            date_from=NOW,
            date_to=NOW,
            limit=1,
        )
        assert repository.last_query.date_from is not None
        assert repository.last_query.date_from.tzinfo is UTC
        assert response.json() == {
            "items": [
                {
                    "prediction_id": str(UUID(int=1)),
                    "compound_id": "C1",
                    "target_id": "T2",
                    "model_version": "v1",
                    "score": 0.2,
                    "predicted_label": 0,
                    "threshold": 0.4,
                    "created_at": "2026-01-01T00:00:00Z",
                }
            ],
            "total": 1,
            "limit": 1,
            "offset": 0,
        }
        assert client.get("/history?offset=2").json() == {
            "items": [],
            "total": 1,
            "limit": 20,
            "offset": 2,
        }
        assert client.delete("/history").json() == {"deleted_count": 1}
        assert client.delete("/history").json() == {"deleted_count": 0}
        assert client.get("/history").json()["total"] == 0


def test_history_validation(tmp_path: Path) -> None:
    app = create_app(Settings(dataset_dir=tmp_path, model_dir=tmp_path))
    app.dependency_overrides[get_history_service] = lambda: HistoryService(MemoryHistory())
    with TestClient(app) as client:
        app.state.session_factory = None
        for query in (
            "date_from=2026-01-02T00:00:00Z&date_to=2026-01-01T00:00:00Z",
            "date_from=2026-01-01T00:00:00",
            "date_to=1767225600",
            "date_to=invalid",
            "date_to=2026-01-01T00:00:00%2B26:00",
            "target_id=bad%00id",
            "predicted_label=2",
            "limit=0",
            "limit=101",
            "offset=-1",
        ):
            assert client.get(f"/history?{query}").status_code == 422, query


def test_database_unavailable(tmp_path: Path) -> None:
    app = create_app(Settings(dataset_dir=tmp_path, model_dir=tmp_path))
    app.dependency_overrides[get_current_user] = lambda: CurrentUser(uuid4(), "tester")
    with TestClient(app) as client:
        app.state.session_factory = None
        assert client.get("/history").status_code == 503
        assert client.delete("/history").status_code == 503


def test_database_error_is_not_an_empty_page(tmp_path: Path) -> None:
    class BrokenHistory(MemoryHistory):
        def page(self, query: HistoryQuery) -> tuple[list[PredictionRecord], int]:
            raise OperationalError("private query", {}, RuntimeError("sensitive"))

    app = create_app(Settings(dataset_dir=tmp_path, model_dir=tmp_path))
    app.dependency_overrides[get_history_service] = lambda: HistoryService(BrokenHistory())
    with TestClient(app) as client:
        app.state.session_factory = None
        response = client.get("/history")
        assert response.status_code == 503
        assert response.json() == {"detail": "Prediction storage is unavailable"}
