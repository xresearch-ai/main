from typing import Literal

from pydantic import BaseModel

from app.services.contracts import ModelInfo


class ServiceInfo(BaseModel):
    name: Literal["XR-DRPG"] = "XR-DRPG"
    description: str
    model: ModelInfo | None
    limitations: list[str]


class Readiness(BaseModel):
    status: Literal["ready", "not_ready"]
    database: bool
    model: bool
    catalog: bool
