from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models.stats import RequestMetric
from app.services.stats import Latency, RequestStats


class MetricsRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def record(self, method: str, endpoint: str, status_code: int, duration_ms: float) -> None:
        metric = RequestMetric(
            method=method,
            endpoint=endpoint,
            status_code=status_code,
            duration_ms=duration_ms,
        )

        try:
            self.session.add(metric)
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def aggregate(self, *, endpoint: str | None = None, method: str | None = None) -> RequestStats:
        duration = RequestMetric.duration_ms

        statement = select(
            func.count(),
            func.count().filter(RequestMetric.status_code.between(200, 299)),
            func.avg(duration),
            func.percentile_cont(0.50).within_group(duration),
            func.percentile_cont(0.90).within_group(duration),
            func.percentile_cont(0.95).within_group(duration),
            func.percentile_cont(0.99).within_group(duration),
        )

        if endpoint is not None:
            statement = statement.where(RequestMetric.endpoint == endpoint)
        if method is not None:
            statement = statement.where(RequestMetric.method == method)

        total, success, mean, p50, p90, p95, p99 = self.session.execute(statement).one()

        return RequestStats(
            total_requests=total,
            successful_requests=success,
            latency_ms=Latency(mean, p50, p90, p95, p99),
        )
