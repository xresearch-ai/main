from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.auth import AuthServiceDep, CurrentUserDep, TokenCodecDep, unauthorized
from app.api.middleware.metrics import app_metrics
from app.schemas.auth import TokenRequest, TokenResponse, UserResponse
from app.schemas.common import ErrorResponse
from app.services.auth import Unauthorized

router = APIRouter(prefix="/auth", tags=["Auth"])


@router.post(
    "/token",
    response_model=TokenResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
)
@app_metrics
def handler_post_auth_token(
    body: TokenRequest,
    tokens: TokenCodecDep,
    service: AuthServiceDep,
) -> TokenResponse:
    try:
        token = service.login(body.username, body.password.get_secret_value(), tokens)
    except Unauthorized:
        raise unauthorized() from None
    except SQLAlchemyError:
        raise HTTPException(503) from None

    return TokenResponse(access_token=token)


@router.get(
    "/me",
    response_model=UserResponse,
    responses={
        401: {"model": ErrorResponse, "description": "Invalid credentials"},
        403: {"model": ErrorResponse, "description": "Inactive user"},
        503: {"model": ErrorResponse, "description": "Service unavailable"},
    },
)
@app_metrics
def handler_get_auth_me(user: CurrentUserDep) -> UserResponse:
    return UserResponse(user_id=user.user_id, username=user.username)
