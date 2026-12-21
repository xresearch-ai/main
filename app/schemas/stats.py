from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from app.services.stats import Latency

EndpointFilter = Annotated[
    str | None,
    Field(
        max_length=128,
        pattern=r"^(/[A-Za-z0-9_-]+)+$",
        description="Эндпоинт запроса",
    ),
]

MethodFilter = Annotated[
    Literal["GET", "POST", "DELETE"] | None,
    Field(description="HTTP-метод"),
]


class StatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    total_requests: int = Field(description="Общее число завершённых запросов")
    successful_requests: int = Field(description="Ответы 2xx")
    failed_requests: int = Field(description="Все остальные ответы")
    latency_ms: Latency = Field(description="Среднее и квантили серверного времени в миллисекундах")
