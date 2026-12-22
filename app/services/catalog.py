from app.schemas.catalog import CatalogQuery, Compound, Target
from app.schemas.pagination import Page


def _search[T: (Compound, Target)](items: tuple[T, ...], query: CatalogQuery) -> Page[T]:
    term = (query.q or "").casefold()
    if term:
        items = tuple(
            item
            for item in items
            if term in item.id.casefold()
            or term in (item.name or "").casefold()
            or (isinstance(item, Target) and term in (item.symbol or "").casefold())
        )
    return Page(
        items=list(items[query.offset : query.offset + query.limit]),
        total=len(items),
        limit=query.limit,
        offset=query.offset,
    )


class CatalogService:
    def __init__(self, compounds: tuple[Compound, ...], targets: tuple[Target, ...]) -> None:
        self._compounds = compounds
        self._targets = targets

    def compounds(self, query: CatalogQuery) -> Page[Compound]:
        return _search(self._compounds, query)

    def targets(self, query: CatalogQuery) -> Page[Target]:
        return _search(self._targets, query)
