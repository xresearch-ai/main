import os
from collections.abc import Iterator
from pathlib import Path
from secrets import token_hex

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.config import Settings

os.environ.update(
    POSTGRES_PASSWORD=token_hex(16),
    JWT_SECRET=token_hex(32),
    POSTGRES_USER="xr_test",
    POSTGRES_DB="xr_test",
    POSTGRES_HOST="127.0.0.1",
    POSTGRES_PORT="1",
    JWT_ALGORITHM="HS256",
    ACCESS_TOKEN_TTL_MINUTES="5",
)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    return Settings(model_dir=tmp_path / "model", dataset_dir=tmp_path / "dataset")


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    from app.main import create_app

    return create_app(settings=settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        app.state.session_factory = None
        yield client
