from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.api.middleware.metrics import MetricsMiddleware
from app.api.routers import auth, stats, system
from app.core.config import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory
from app.infrastructure.exceptions import validation_exclude_input_handler


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    engine = create_db_engine(settings.database_url)
    app.state.session_factory = create_session_factory(engine)
    try:
        yield
    finally:
        engine.dispose()
        app.state.session_factory = None


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="XR-DRPG", lifespan=lifespan)

    app.state.settings = settings if settings is not None else get_settings()
    app.state.session_factory = None

    app.add_exception_handler(RequestValidationError, validation_exclude_input_handler)
    app.add_middleware(MetricsMiddleware)

    app.include_router(auth.router)
    app.include_router(system.router)
    app.include_router(stats.router)

    return app


app = create_app()
