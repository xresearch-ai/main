from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.core.config import Settings
from app.db.session import create_db_engine, create_session_factory


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings: Settings = app.state.settings
    url = settings.database_url
    engine = create_db_engine(url) if url is not None else None
    app.state.session_factory = create_session_factory(engine) if engine is not None else None
    try:
        yield
    finally:
        if engine is not None:
            engine.dispose()
        app.state.session_factory = None


def create_app(settings: Settings | None = None) -> FastAPI:
    app = FastAPI(title="XR-DRPG", lifespan=lifespan)
    app.state.settings = settings if settings is not None else Settings()
    app.state.session_factory = None
    return app


app = create_app()
