from typing import Annotated

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.auth import CurrentUserDep
from app.api.dependencies.history import HistoryServiceDep
from app.api.middleware.metrics import app_metrics
from app.schemas.common import ErrorResponse
from app.schemas.history import DeletedHistory, HistoryItem, HistoryQuery
from app.schemas.pagination import Page

router = APIRouter(
    tags=["History"], responses={503: {"model": ErrorResponse, "description": "БД недоступна"}}
)


@router.get(
    "/history",
    summary="Получить историю предсказаний",
    description="Все фильтры применяются одновременно. Сначала новые записи, затем по убыванию "
    "UUID при равном времени. Если date_from позже date_to, возвращается 422.",
)
@app_metrics
def history(
    query: Annotated[HistoryQuery, Query()], service: HistoryServiceDep
) -> Page[HistoryItem]:
    try:
        return service.history(query)
    except SQLAlchemyError:
        raise HTTPException(503, "Prediction storage is unavailable") from None


@router.delete(
    "/history",
    summary="Удалить всю историю предсказаний",
    description="Требуется JWT активного пользователя. Статистика запросов сохраняется.",
    responses={
        401: {"model": ErrorResponse, "description": "JWT отсутствует или недействителен"},
        403: {"model": ErrorResponse, "description": "Пользователь деактивирован"},
    },
)
@app_metrics
def clear_history(_user: CurrentUserDep, service: HistoryServiceDep) -> DeletedHistory:
    try:
        return service.clear()
    except SQLAlchemyError:
        raise HTTPException(503, "Prediction storage is unavailable") from None
