from pydantic import BaseModel, ConfigDict

from app.services.stats import Latency


class StatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    total_requests: int
    successful_requests: int
    failed_requests: int
    latency_ms: Latency
