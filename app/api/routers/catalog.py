from typing import Annotated

from fastapi import APIRouter, Query

from app.api.dependencies.catalog import CatalogServiceDep
from app.schemas.catalog import CatalogQuery, Compound, Target
from app.schemas.pagination import ErrorDetail, Page

router = APIRouter(
    tags=["Catalog"], responses={503: {"model": ErrorDetail, "description": "Каталог недоступен"}}
)


@router.get("/compounds", summary="Найти молекулы в порядке возрастания ID")
def compounds(
    query: Annotated[CatalogQuery, Query()], service: CatalogServiceDep
) -> Page[Compound]:
    return service.compounds(query)


@router.get("/targets", summary="Найти белковые мишени в порядке возрастания ID")
def targets(query: Annotated[CatalogQuery, Query()], service: CatalogServiceDep) -> Page[Target]:
    return service.targets(query)
