from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Double, Identity, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class RequestMetric(Base):
    __tablename__ = "request_metrics"

    id: Mapped[int] = mapped_column(BigInteger, Identity(), primary_key=True)
    method: Mapped[str] = mapped_column(String(16))
    endpoint: Mapped[str] = mapped_column(String(128))
    status_code: Mapped[int]
    duration_ms: Mapped[float] = mapped_column(Double)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
