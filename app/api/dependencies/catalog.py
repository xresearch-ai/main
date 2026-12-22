from typing import Annotated, cast

from fastapi import Depends, HTTPException, Request

from app.infrastructure.catalog import ParquetCatalog
from app.services.catalog import CatalogService


def get_catalog_service(request: Request) -> CatalogService:
    catalog = cast(ParquetCatalog | None, request.app.state.feature_catalog)
    if catalog is None:
        raise HTTPException(503, "Feature catalog is unavailable")
    return CatalogService(catalog.compounds, catalog.targets)


CatalogServiceDep = Annotated[CatalogService, Depends(get_catalog_service)]
