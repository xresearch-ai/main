from typing import Annotated

from fastapi import Depends

from app.api.dependencies.common import DBSessionDep
from app.repositories.metrics_repository import MetricsRepository
from app.services.stats import MetricsReader


def get_metrics(session: DBSessionDep) -> MetricsReader:
    return MetricsRepository(session)


MetricsDep = Annotated[MetricsReader, Depends(get_metrics)]
