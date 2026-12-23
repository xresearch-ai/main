from alembic import context

from app.core.config import Settings
from app.db.base import Base
from app.db.models.prediction import PredictionHistory as PredictionHistory
from app.db.models.stats import RequestMetric as RequestMetric
from app.db.models.users import User as User
from app.db.session import create_db_engine

target_metadata = Base.metadata


def run_migrations() -> None:
    url = Settings().database_url

    if context.is_offline_mode():
        context.configure(url=url, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
        return

    engine = create_db_engine(url)
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


run_migrations()
