from typing import Protocol

from app.schemas.history import DeletedHistory, HistoryItem, HistoryQuery
from app.schemas.pagination import Page
from app.services.contracts import PredictionRecord


class HistoryRepository(Protocol):
    def page(self, query: HistoryQuery) -> tuple[list[PredictionRecord], int]: ...

    def delete_all(self) -> int: ...


class HistoryService:
    def __init__(self, repository: HistoryRepository) -> None:
        self._repository = repository

    def history(self, query: HistoryQuery) -> Page[HistoryItem]:
        records, total = self._repository.page(query)
        return Page(
            items=[
                HistoryItem(
                    prediction_id=record.prediction_id,
                    compound_id=record.compound_id,
                    target_id=record.target_id,
                    model_version=record.prediction.model_version,
                    score=record.prediction.score,
                    predicted_label=record.prediction.predicted_label,
                    threshold=record.prediction.threshold,
                    created_at=record.created_at,
                )
                for record in records
            ],
            total=total,
            limit=query.limit,
            offset=query.offset,
        )

    def clear(self) -> DeletedHistory:
        return DeletedHistory(deleted_count=self._repository.delete_all())
