from datetime import UTC
from typing import Annotated, Self
from uuid import UUID

from pydantic import AwareDatetime, BaseModel, Field, field_validator, model_validator

from app.schemas.pagination import Pagination
from app.services.contracts import Label

HistoryKey = Annotated[str, Field(min_length=1, max_length=128, pattern=r"\S")]


class HistoryQuery(Pagination):
    compound_id: HistoryKey | None = None
    target_id: HistoryKey | None = None
    model_version: HistoryKey | None = None
    predicted_label: int | None = Field(default=None, ge=0, le=1)
    date_from: AwareDatetime | None = Field(
        default=None, description="Начало интервала включительно, ISO 8601 с часовым поясом."
    )
    date_to: AwareDatetime | None = Field(
        default=None, description="Конец интервала включительно, ISO 8601 с часовым поясом."
    )

    @field_validator("compound_id", "target_id", "model_version")
    @classmethod
    def reject_nul(cls, value: str | None) -> str | None:
        if value is not None and "\x00" in value:
            raise ValueError("Null characters are not allowed")
        return value

    @field_validator("date_from", "date_to", mode="before")
    @classmethod
    def require_iso_datetime(cls, value: object) -> object:
        # AwareDatetime also accepts Unix timestamps by default.
        if isinstance(value, str) and value[10:11] not in ("T", "t", " "):
            raise ValueError("Expected an ISO datetime with timezone")
        return value

    @model_validator(mode="after")
    def normalize_interval(self) -> Self:
        try:
            if self.date_from is not None:
                self.date_from = self.date_from.astimezone(UTC)
            if self.date_to is not None:
                self.date_to = self.date_to.astimezone(UTC)
        except OverflowError as error:
            raise ValueError("Date outside UTC range") from error
        if self.date_from and self.date_to and self.date_from > self.date_to:
            raise ValueError("date_from must not be later than date_to")
        return self


class HistoryItem(BaseModel):
    prediction_id: UUID
    compound_id: str
    target_id: str
    model_version: str
    score: float = Field(ge=0, le=1)
    predicted_label: Label
    threshold: float = Field(ge=0, le=1)
    created_at: AwareDatetime


class DeletedHistory(BaseModel):
    deleted_count: int
