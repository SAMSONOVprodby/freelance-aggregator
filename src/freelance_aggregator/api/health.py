import asyncio
import logging

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse
from redis import RedisError
from redis.asyncio import Redis
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncEngine

from freelance_aggregator.core.config import Settings
from freelance_aggregator.models.health import (
    HealthChecks,
    HealthResponse,
    HealthStatus,
)

logger = logging.getLogger(__name__)

api_router = APIRouter(prefix="/health", tags=["health"])


async def check_postgres(engine: AsyncEngine, timeout: float) -> bool:
    try:
        async with asyncio.timeout(timeout):
            async with engine.connect() as connection:
                result = await connection.execute(text("SELECT 1"))
                return result.scalar() == 1
    except (SQLAlchemyError, OSError, TimeoutError) as exc:
        logger.warning("Postgres health check failed: %s", type(exc).__name__)
        return False


async def check_redis(redis: Redis, timeout: float) -> bool:
    try:
        async with asyncio.timeout(timeout):
            result = await redis.ping()
            return bool(result)
    except (RedisError, OSError, TimeoutError) as exc:
        logger.warning("Redis health check failed: %s", type(exc).__name__)
        return False


@api_router.get("/live")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@api_router.get(
    "/ready", response_model=HealthResponse, responses={503: {"model": HealthResponse}}
)
async def health_redis_and_db(request: Request) -> JSONResponse:
    engine: AsyncEngine = request.app.state.engine
    client: Redis = request.app.state.redis_client
    settings: Settings = request.app.state.settings

    db_ok, redis_ok = await asyncio.gather(
        check_postgres(engine, settings.health_check_timeout),
        check_redis(client, settings.health_check_timeout),
    )

    body = HealthResponse(
        status=HealthStatus.ok if (db_ok and redis_ok) else HealthStatus.unavailable,
        checks=HealthChecks(
            postgres=HealthStatus.ok if db_ok else HealthStatus.unavailable,
            redis=HealthStatus.ok if redis_ok else HealthStatus.unavailable,
        ),
    )

    status_code = 200 if (db_ok and redis_ok) else 503
    return JSONResponse(status_code=status_code, content=body.model_dump())
