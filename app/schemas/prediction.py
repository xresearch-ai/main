from datetime import datetime
from typing import Annotated
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator

from app.services.contracts import Label

CatalogId = Annotated[str, StringConstraints(strict=True, min_length=1, max_length=128)]
Threshold = Annotated[float, Field(ge=0, le=1, description="Порог модели для присвоения класса 1.")]


class ForwardRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    compound_id: CatalogId = Field(description="Идентификатор молекулы в каталоге.")
    target_id: CatalogId = Field(description="Идентификатор белковой мишени в каталоге.")

    @field_validator("compound_id", "target_id")
    @classmethod
    def reject_blank_id(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("Catalog ID must contain a non-whitespace character")
        return value


class ForwardResponse(BaseModel):
    prediction_id: UUID
    compound_id: str
    target_id: str
    model_version: str
    score: float = Field(
        ge=0,
        le=1,
        description="Оценка модели для класса 1. Клиническая вероятность не установлена.",
    )
    predicted_label: Label = Field(
        description="Класс активности по обучающей разметке. 1 соответствует IC50 <= 1 мкМ, "
        "0 соответствует IC50 >= 10 мкМ."
    )
    threshold: Threshold
    created_at: datetime = Field(description="Время создания предсказания в UTC.")


class ModelResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    model_version: str
    model_type: str
    input_features: tuple[str, ...] = Field(description="Признаки в порядке входа модели.")
    threshold: Threshold


class ModelsResponse(BaseModel):
    items: list[ModelResponse]


class ErrorResponse(BaseModel):
    detail: str
