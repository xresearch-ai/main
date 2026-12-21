import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.exceptions import RequestValidationError

from app.api.middleware.metrics import MetricsMiddleware
from app.api.routers import auth, stats, system
from app.api.routers.prediction import router as prediction_router
from app.core.config import Settings, get_settings
from app.db.session import create_db_engine, create_session_factory
from app.infrastructure.exceptions import validation_exclude_input_handler
from app.infrastructure.predictor import SklearnPredictor

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    engine = create_db_engine(settings.database_url)
    app.state.session_factory = create_session_factory(engine)
    try:
        try:
            app.state.predictor = SklearnPredictor(settings.model_dir)
        except Exception as error:
            app.state.predictor = None
            logger.warning("Model could not be loaded (%s)", type(error).__name__)
        yield
    finally:
        app.state.predictor = None
        if engine is not None:
            engine.dispose()
        app.state.session_factory = None


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="XR-DRPG", lifespan=lifespan)

    app.state.settings = settings if settings is not None else get_settings()
    app.state.session_factory = None
    app.state.predictor = None

    app.add_exception_handler(RequestValidationError, validation_exclude_input_handler)
    app.add_middleware(MetricsMiddleware)

    app.include_router(auth.router)
    app.include_router(system.router)
    app.include_router(stats.router)
    app.include_router(prediction_router)
    return app


app = create_app()
