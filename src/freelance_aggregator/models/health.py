from enum import StrEnum

from pydantic import BaseModel


class HealthStatus(StrEnum):
    ok = "ok"
    unavailable = "unavailable"


class HealthChecks(BaseModel):
    postgres: HealthStatus
    redis: HealthStatus


class HealthResponse(BaseModel):
    status: HealthStatus
    checks: HealthChecks
