from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy.orm import Session, sessionmaker

from app.infrastructure.system import database_available
from app.services.contracts import ModelInfo, ModelMetadataProvider


def get_model_info(request: Request) -> ModelInfo | None:
    provider: ModelMetadataProvider | None = getattr(request.app.state, "predictor", None)
    return provider.get_model_info() if provider is not None else None


def catalog_ready(request: Request) -> bool:
    return getattr(request.app.state, "feature_catalog", None) is not None


def database_ready(request: Request) -> bool:
    factory: sessionmaker[Session] | None = request.app.state.session_factory
    return database_available(factory)


ModelInfoDep = Annotated[ModelInfo | None, Depends(get_model_info)]
