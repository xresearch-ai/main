from fastapi import APIRouter, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from app.api.dependencies.stats import MetricsDep
from app.schemas.common import ErrorResponse
from app.schemas.stats import EndpointFilter, MethodFilter, StatsResponse

router = APIRouter(prefix="/stats", tags=["Statistics"])


@router.get("", response_model=StatsResponse, responses={503: {"model": ErrorResponse}})
def handler_get_stats(
    metrics: MetricsDep,
    endpoint: EndpointFilter = None,
    method: MethodFilter = None,
) -> StatsResponse:
    try:
        result = metrics.aggregate(endpoint=endpoint, method=method)
    except SQLAlchemyError:
        raise HTTPException(503) from None

    return StatsResponse.model_validate(result)
