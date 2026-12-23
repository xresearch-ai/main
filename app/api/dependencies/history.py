from typing import Annotated

from fastapi import Depends

from app.api.dependencies.common import DBSessionDep
from app.repositories.prediction import SqlAlchemyPredictionRepository
from app.services.history import HistoryService


def get_history_service(session: DBSessionDep) -> HistoryService:
    return HistoryService(SqlAlchemyPredictionRepository(session))


HistoryServiceDep = Annotated[HistoryService, Depends(get_history_service)]
