from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Latency:
    mean: float | None
    p50: float | None
    p90: float | None
    p95: float | None
    p99: float | None


@dataclass(frozen=True, slots=True)
class RequestStats:
    total_requests: int
    successful_requests: int
    latency_ms: Latency

    @property
    def failed_requests(self) -> int:
        return self.total_requests - self.successful_requests


class MetricsReader(Protocol):
    def aggregate(
        self, *, endpoint: str | None = None, method: str | None = None
    ) -> RequestStats: ...
