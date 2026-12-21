from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.dependencies.system import ModelInfoDep, catalog_ready, database_ready
from app.api.middleware.metrics import app_metrics
from app.schemas.system import Readiness, ServiceInfo

router = APIRouter(prefix="", tags=["System"])


@router.get("/info", response_model=ServiceInfo)
@app_metrics
def handler_get_info(model: ModelInfoDep) -> ServiceInfo:
    return ServiceInfo(
        description="Оценка активности лекарственной молекулы в отношении белковой мишени.",
        model=model,
        limitations=[
            "Принимаются только compound_id и target_id из соответствующих каталогов. "
            "Пара может отсутствовать в обучающей выборке.",
            "В обучающей разметке класс 1 означает IC50 ≤ 1 мкМ, класс 0 — IC50 ≥ 10 мкМ. "
            "Промежуточные значения исключены.",
            "Score — оценка модели для класса 1. Порог указан в model.threshold "
            "для загруженной модели. Score не подтверждает клиническую эффективность.",
        ],
    )


@router.get(
    "/health",
    response_model=Readiness,
    responses={503: {"model": Readiness, "description": "Not ready"}},
)
def handler_get_health(
    response: Response,
    model: ModelInfoDep,
    database: Annotated[bool, Depends(database_ready)],
    catalog: Annotated[bool, Depends(catalog_ready)],
) -> Readiness:
    ready = database and model is not None and catalog
    if not ready:
        response.status_code = 503

    return Readiness(
        status="ready" if ready else "not_ready",
        database=database,
        model=model is not None,
        catalog=catalog,
    )
