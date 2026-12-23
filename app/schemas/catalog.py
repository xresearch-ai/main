from pydantic import BaseModel, Field

from app.schemas.pagination import Pagination


class CatalogQuery(Pagination):
    q: str | None = Field(
        default=None,
        max_length=128,
        description="Подстрока ID или названия без учёта регистра. Для мишеней также символ.",
    )


class Compound(BaseModel, frozen=True):
    id: str
    name: str | None
    canonical_smiles: str | None
    drug_type: str | None


class Target(BaseModel, frozen=True):
    id: str
    symbol: str | None
    name: str | None
    biotype: str | None
