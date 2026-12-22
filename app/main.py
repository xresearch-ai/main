import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.routers import catalog, history
from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory
from app.infrastructure.catalog import ParquetCatalog
from app.repositories.prediction import SqlAlchemyPredictionRepository

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    url = settings.database_url
    engine = create_db_engine(url) if url is not None else None
    app.state.session_factory = create_session_factory(engine) if engine is not None else None
    try:
        try:
            app.state.feature_catalog = ParquetCatalog.load(settings.dataset_dir)
        except Exception as error:
            app.state.feature_catalog = None
            logger.warning("Catalog could not be loaded (%s)", type(error).__name__)
        yield
    finally:
        app.state.feature_catalog = None
        if engine is not None:
            engine.dispose()
        app.state.session_factory = None


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="XR-DRPG", lifespan=lifespan)
    app.state.settings = settings if settings is not None else Settings()
    app.state.session_factory = None
    app.state.feature_catalog = None
    app.state.prediction_writer_factory = SqlAlchemyPredictionRepository
    app.include_router(history.router)
    app.include_router(catalog.router)
    return app


app = create_app()
