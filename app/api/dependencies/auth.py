from typing import Annotated
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.common import DBSessionDep, SettingsDep
from app.infrastructure.password_hasher import password_hasher
from app.infrastructure.tokens import InvalidToken, TokenCodec
from app.repositories.user_repository import UserRepository
from app.services.auth import AuthService, InactiveUser, Unauthorized, UserReader
from app.services.contracts import CurrentUser

bearer_scheme = HTTPBearer(auto_error=False, bearerFormat="JWT")


def unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_tokens(settings: SettingsDep) -> TokenCodec:
    return TokenCodec(
        secret=settings.jwt_secret.get_secret_value(),
        ttl_seconds=settings.access_token_ttl_minutes * 60,
        algorithm=settings.jwt_algorithm,
    )


TokenCodecDep = Annotated[TokenCodec, Depends(get_tokens)]


def get_subject(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    tokens: TokenCodecDep,
) -> UUID:
    if credentials is None or not credentials.credentials.strip():
        raise unauthorized()
    try:
        return tokens.subject(credentials.credentials)
    except InvalidToken:
        raise unauthorized() from None


def get_users(session: DBSessionDep) -> UserReader:
    return UserRepository(session)


def get_auth_service(users: Annotated[UserReader, Depends(get_users)]) -> AuthService:
    return AuthService(users, password_hasher)


AuthServiceDep = Annotated[AuthService, Depends(get_auth_service)]


def get_current_user(
    subject: Annotated[UUID, Depends(get_subject)],
    service: AuthServiceDep,
) -> CurrentUser:
    try:
        return service.current_user(subject)
    except Unauthorized:
        raise unauthorized() from None
    except InactiveUser:
        raise HTTPException(403) from None
    except SQLAlchemyError:
        raise HTTPException(503) from None


CurrentUserDep = Annotated[CurrentUser, Depends(get_current_user)]
