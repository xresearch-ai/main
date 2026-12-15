from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.stats import MetricsDep
from app.schemas.common import ErrorResponse
from app.schemas.stats import StatsResponse

router = APIRouter(tags=["Statistics"])


@router.get(
    "/stats",
    response_model=StatsResponse,
    responses={503: {"model": ErrorResponse, "description": "Database unavailable"}},
)
def handler_get_stats(metrics: MetricsDep) -> StatsResponse:
    try:
        result = metrics.aggregate()
    except SQLAlchemyError:
        raise HTTPException(503, "Database is unavailable") from None

    return StatsResponse.model_validate(result)
