from pydantic import BaseModel, Field


class Pagination(BaseModel):
    limit: int = Field(default=20, ge=1, le=100, description="Размер страницы.")
    offset: int = Field(default=0, ge=0, description="Сколько записей пропустить.")


class Page[T](BaseModel):
    items: list[T]
    total: int = Field(description="Количество совпадений до пагинации.")
    limit: int
    offset: int


class ErrorDetail(BaseModel):
    detail: str
