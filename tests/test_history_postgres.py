"""XR_TEST_PG_BIN=/path/to/bin uv run --locked pytest tests/test_history_postgres.py."""

import os
import subprocess
from collections.abc import Iterator
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from pathlib import Path
from secrets import token_hex
from tempfile import TemporaryDirectory
from uuid import UUID, uuid4

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies.auth import get_current_user
from app.core.config import Settings
from app.db.session import create_db_engine
from app.main import create_app
from app.repositories.prediction import SqlAlchemyPredictionRepository
from app.schemas.history import HistoryQuery
from app.services.contracts import CurrentUser, Prediction, PredictionRecord, PredictionWriter


@pytest.fixture
def postgres(monkeypatch: pytest.MonkeyPatch) -> Iterator[Settings]:
    binary_dir = os.getenv("XR_TEST_PG_BIN")
    if not binary_dir:
        pytest.skip("Set XR_TEST_PG_BIN to the directory containing initdb and pg_ctl")
    binaries = Path(binary_dir)
    # Private Unix socket only. Never connect to the developer's database.
    with TemporaryDirectory(prefix="xr-pg-", dir="/tmp") as root:
        data = Path(root) / "data"
        options = ["-U", "postgres", "-A", "trust", "--no-sync", "--locale=C", "-E", "UTF8"]
        subprocess.run(
            [binaries / "initdb", "-D", data, *options],
            check=True,
        )
        ctl: list[str | Path] = [binaries / "pg_ctl", "-D", data, "-w"]
        subprocess.run(
            [*ctl, "-l", Path(root) / "server.log", "-o", f"-h '' -k {root} -p 5432", "start"],
            check=True,
        )
        try:
            monkeypatch.delenv("PGHOSTADDR", raising=False)
            monkeypatch.delenv("PGSERVICE", raising=False)
            monkeypatch.setenv("POSTGRES_HOST", root)
            monkeypatch.setenv("POSTGRES_PORT", "5432")
            monkeypatch.setenv("POSTGRES_USER", "postgres")
            monkeypatch.setenv("POSTGRES_DB", "postgres")
            monkeypatch.setenv("POSTGRES_PASSWORD", token_hex(16))
            monkeypatch.setenv("JWT_SECRET", token_hex(32))
            yield Settings(dataset_dir=Path(root), model_dir=Path(root) / "model")
        finally:
            subprocess.run([*ctl, "-m", "fast", "stop"], check=True)


def test_migration_repository_and_api(postgres: Settings) -> None:
    config = Config("alembic.ini")
    command.upgrade(config, "head")
    command.check(config)
    assert postgres.database_url is not None
    engine = create_db_engine(postgres.database_url)
    app = create_app(postgres)
    now = datetime(2026, 1, 1, tzinfo=UTC)
    first = PredictionRecord(UUID(int=1), "C1", "T1", Prediction(0.1, 0, "v1", 0.4), now)
    second = replace(first, prediction_id=UUID(int=2))
    other = [
        replace(first, prediction_id=uuid4(), compound_id="C2"),
        replace(first, prediction_id=uuid4(), target_id="T2"),
        replace(
            first, prediction_id=uuid4(), prediction=replace(first.prediction, model_version="v2")
        ),
        replace(first, prediction_id=uuid4(), prediction=Prediction(0.9, 1, "v1", 0.4)),
        replace(first, prediction_id=uuid4(), created_at=now - timedelta(seconds=1)),
        replace(first, prediction_id=uuid4(), created_at=now + timedelta(seconds=1)),
    ]
    try:
        with Session(engine) as session:
            writer: PredictionWriter = app.state.prediction_writer_factory(session)
            for record in [first, second, *other]:
                writer.save(record)
                assert not session.in_transaction()
            for value in (float("nan"), float("inf"), -0.1, 1.1):
                for invalid in (
                    replace(first.prediction, score=value),
                    replace(first.prediction, threshold=value),
                ):
                    with pytest.raises(IntegrityError):
                        writer.save(replace(first, prediction_id=uuid4(), prediction=invalid))
                    assert not session.in_transaction()

        with Session(engine) as session:
            repo = SqlAlchemyPredictionRepository(session)
            assert repo.page(HistoryQuery(limit=1)) == ([other[-1]], 8)
            query = HistoryQuery(
                compound_id="C1",
                target_id="T1",
                model_version="v1",
                predicted_label=0,
                date_from=now,
                date_to=now,
                limit=1,
            )
            assert repo.page(query) == ([second], 2)
            assert repo.page(query.model_copy(update={"offset": 1})) == ([first], 2)
            assert repo.page(query.model_copy(update={"offset": 2})) == ([], 2)
            assert repo.page(HistoryQuery(target_id="absent")) == ([], 0)

        app.dependency_overrides[get_current_user] = lambda: CurrentUser(uuid4(), "tester")
        with TestClient(app) as client:
            response = client.get("/history?compound_id=C1&limit=1")
            assert response.json()["total"] == 7
            assert response.json()["items"][0]["prediction_id"] == str(other[-1].prediction_id)
            assert client.delete("/history").json() == {"deleted_count": 8}
            assert client.delete("/history").json() == {"deleted_count": 0}
            assert client.get("/history").json()["total"] == 0
        command.downgrade(config, "base")
        assert not inspect(engine).has_table("prediction_history")
    finally:
        engine.dispose()
