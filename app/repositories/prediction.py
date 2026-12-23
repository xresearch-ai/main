from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC

from sqlalchemy import delete, func, select, true
from sqlalchemy.orm import Session, aliased

from app.db.models.prediction import PredictionHistory
from app.schemas.history import HistoryQuery
from app.services.contracts import Prediction, PredictionRecord


def _to_record(row: PredictionHistory) -> PredictionRecord:
    return PredictionRecord(
        prediction_id=row.id,
        compound_id=row.compound_id,
        target_id=row.target_id,
        prediction=Prediction(
            score=row.score,
            predicted_label=row.predicted_label,
            model_version=row.model_version,
            threshold=row.threshold,
        ),
        created_at=row.created_at.astimezone(UTC),
    )


class SqlAlchemyPredictionRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    @contextmanager
    def _transaction(self) -> Iterator[None]:
        # Authentication may already have started a transaction on this request's session.
        try:
            yield
            self._session.commit()
        except Exception:
            self._session.rollback()
            raise

    def save(self, record: PredictionRecord) -> None:
        prediction = record.prediction
        with self._transaction():
            self._session.add(
                PredictionHistory(
                    id=record.prediction_id,
                    compound_id=record.compound_id,
                    target_id=record.target_id,
                    model_version=prediction.model_version,
                    score=prediction.score,
                    predicted_label=prediction.predicted_label,
                    threshold=prediction.threshold,
                    created_at=record.created_at,
                )
            )

    def page(self, query: HistoryQuery) -> tuple[list[PredictionRecord], int]:
        filters = []
        if query.compound_id is not None:
            filters.append(PredictionHistory.compound_id == query.compound_id)
        if query.target_id is not None:
            filters.append(PredictionHistory.target_id == query.target_id)
        if query.model_version is not None:
            filters.append(PredictionHistory.model_version == query.model_version)
        if query.predicted_label is not None:
            filters.append(PredictionHistory.predicted_label == query.predicted_label)
        if query.date_from is not None:
            filters.append(PredictionHistory.created_at >= query.date_from)
        if query.date_to is not None:
            filters.append(PredictionHistory.created_at <= query.date_to)

        # One snapshot for both queries. The left join preserves total even past the last page.
        count = (
            select(func.count().label("total"))
            .select_from(PredictionHistory)
            .where(*filters)
            .subquery()
        )
        page = aliased(
            PredictionHistory,
            select(PredictionHistory)
            .where(*filters)
            .order_by(PredictionHistory.created_at.desc(), PredictionHistory.id.desc())
            .limit(query.limit)
            .offset(min(query.offset, 2**63 - 1))
            .subquery(),
        )
        statement = (
            select(count.c.total, page)
            .select_from(count)
            .outerjoin(page, true())
            .order_by(page.created_at.desc(), page.id.desc())
        )
        with self._transaction():
            rows = self._session.execute(statement).all()
            return [_to_record(item) for _, item in rows if item is not None], rows[0].total

    def delete_all(self) -> int:
        with self._transaction():
            result = self._session.connection().execute(delete(PredictionHistory))
            return result.rowcount
