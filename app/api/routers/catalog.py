from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies.catalog import CatalogServiceDep
from app.api.middleware.metrics import app_metrics
from app.schemas.catalog import CatalogQuery, Compound, Target
from app.schemas.common import ErrorResponse
from app.schemas.pagination import Page

router = APIRouter(
    tags=["Catalog"], responses={503: {"model": ErrorResponse, "description": "Каталог недоступен"}}
)


@router.get("/compounds", summary="Найти молекулы в порядке возрастания ID")
@app_metrics
def compounds(
    query: Annotated[CatalogQuery, Query()], service: CatalogServiceDep
) -> Page[Compound]:
    return service.compounds(query)


@router.get("/targets", summary="Найти белковые мишени в порядке возрастания ID")
@app_metrics
def targets(query: Annotated[CatalogQuery, Query()], service: CatalogServiceDep) -> Page[Target]:
    return service.targets(query)
