from datetime import datetime
from uuid import UUID

from sqlalchemy import CheckConstraint, DateTime, Double, Index, SmallInteger, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.services.contracts import Label


class PredictionHistory(Base):
    __tablename__ = "prediction_history"
    __table_args__ = (
        CheckConstraint("compound_id ~ '[^[:space:]]'", name="ck_history_compound"),
        CheckConstraint("target_id ~ '[^[:space:]]'", name="ck_history_target"),
        CheckConstraint("model_version ~ '[^[:space:]]'", name="ck_history_version"),
        CheckConstraint("predicted_label IN (0, 1)", name="ck_history_label"),
        CheckConstraint("score BETWEEN 0 AND 1", name="ck_history_score"),
        CheckConstraint("threshold BETWEEN 0 AND 1", name="ck_history_threshold"),
        Index("ix_history_time_id", "created_at", "id"),
        Index("ix_history_compound", "compound_id"),
        Index("ix_history_target", "target_id"),
        Index("ix_history_version", "model_version"),
    )

    id: Mapped[UUID] = mapped_column(primary_key=True)
    compound_id: Mapped[str] = mapped_column(String(128))
    target_id: Mapped[str] = mapped_column(String(128))
    model_version: Mapped[str] = mapped_column(String(128))
    score: Mapped[float] = mapped_column(Double)
    predicted_label: Mapped[Label] = mapped_column(SmallInteger)
    threshold: Mapped[float] = mapped_column(Double)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
