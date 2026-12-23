from collections.abc import Iterator
from secrets import token_hex
from time import time
from unittest.mock import MagicMock
from uuid import uuid4

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from httpx import Response
from pydantic import SecretStr, ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.api.dependencies.common import get_db_session
from app.core.config import Settings
from app.db.models.users import User
from app.infrastructure.password_hasher import password_hasher


@pytest.fixture
def user(app: FastAPI) -> Iterator[tuple[User, str]]:
    engine = create_engine(
        "sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False}
    )
    User.metadata.tables["users"].create(engine)
    password = token_hex(16)
    account = User(username="tester", password_hash=password_hasher.hash(password))
    try:
        with Session(engine, expire_on_commit=False) as session:
            session.add(account)
            session.commit()
            app.dependency_overrides[get_db_session] = lambda: session
            yield account, password
    finally:
        engine.dispose()


def assert_unauthorized(response: Response) -> None:
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_login_and_current_user(client: TestClient, user: tuple[User, str]) -> None:
    account, password = user
    login = client.post("/auth/token", json={"username": account.username, "password": password})
    assert login.status_code == 200
    token = login.json()
    assert set(token) == {"access_token"}
    headers = {"Authorization": f"Bearer {token['access_token']}"}
    me = client.get("/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json() == {"user_id": str(account.id), "username": account.username}
    account.is_active = False
    assert client.get("/auth/me", headers=headers).status_code == 403


def test_login_rejections(client: TestClient, user: tuple[User, str]) -> None:
    account, password = user

    def rejected(name: str, secret: str) -> str:
        response: Response = client.post("/auth/token", json={"username": name, "password": secret})
        assert_unauthorized(response)
        return response.text

    error = rejected(account.username, password + "x")
    assert rejected("missing", password) == error
    account.is_active = False
    assert rejected(account.username, password) == error


def test_invalid_tokens(app: FastAPI, client: TestClient, user: tuple[User, str]) -> None:
    account, _ = user
    now = int(time())
    claims = {"sub": str(account.id), "iat": now, "exp": now + 60}
    key = app.state.settings.jwt_secret.get_secret_value()

    assert_unauthorized(client.get("/auth/me"))
    for value in ("Basic abc", "Bearer invalid", "Bearer " + jwt.encode(claims, token_hex(32))):
        assert_unauthorized(client.get("/auth/me", headers={"Authorization": value}))

    for invalid in (
        {**claims, "sub": str(uuid4())},
        {**claims, "sub": "not-uuid"},
        {**claims, "iat": str(now)},
        {**claims, "exp": now - 1},
        {**claims, "exp": [now]},
        *({k: v for k, v in claims.items() if k != field} for field in claims),
    ):
        token = jwt.encode(invalid, key, algorithm="HS256")
        assert_unauthorized(client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}))


def test_login_validation_redacts_input(client: TestClient, user: tuple[User, str]) -> None:
    _, password = user
    for body in ({"password": password}, {"username": "x", "password": {"nested": password}}):
        response = client.post("/auth/token", json=body)
        assert response.status_code == 422
        assert password not in response.text
        for error in response.json()["detail"]:
            assert error["loc"][0] == "body"
            assert error["type"]
            assert "input" not in error


def test_db_errors(app: FastAPI, client: TestClient) -> None:
    session = MagicMock(spec=Session)
    session.scalar.side_effect = session.get.side_effect = SQLAlchemyError("internal detail")
    app.dependency_overrides[get_db_session] = lambda: session
    key = app.state.settings.jwt_secret.get_secret_value()
    now = int(time())
    token = jwt.encode({"sub": str(uuid4()), "iat": now, "exp": now + 60}, key)
    for response in (
        client.get("/auth/me", headers={"Authorization": f"Bearer {token}"}),
        client.post("/auth/token", json={"username": "tester", "password": token_hex()}),
    ):
        assert response.status_code == 503
        assert "internal detail" not in response.text


def test_required_secrets() -> None:
    with pytest.raises(ValidationError):
        Settings(postgres_password=SecretStr(""))
    with pytest.raises(ValidationError):
        Settings(jwt_secret=SecretStr("a" * 31))
