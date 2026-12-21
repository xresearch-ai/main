import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers.prediction import router as prediction_router
from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory
from app.infrastructure.predictor import SklearnPredictor

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    url = settings.database_url
    engine = create_db_engine(url) if url is not None else None
    app.state.session_factory = create_session_factory(engine) if engine is not None else None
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
    app.state.settings = settings if settings is not None else Settings()
    app.state.session_factory = None
    app.state.predictor = None
    app.include_router(prediction_router)
    return app


app = create_app()
