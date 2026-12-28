import logging
from collections.abc import AsyncGenerator
from contextlib import AsyncExitStack, asynccontextmanager

import redis
from fastapi import FastAPI

from freelance_aggregator.api.health import api_router
from freelance_aggregator.core.config import Environment, Settings, get_settings
from freelance_aggregator.core.logging import configure_logging
from freelance_aggregator.db.engine import create_async_engine
from freelance_aggregator.db.session import create_async_session_factory

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging(app.state.settings)
    app.state.engine = None
    app.state.redis_client = None

    async with AsyncExitStack() as stack:
        app.state.engine = create_async_engine(app.state.settings)
        stack.push_async_callback(app.state.engine.dispose)
        app.state.session_factory = create_async_session_factory(app.state.engine)
        app.state.redis_client = redis.asyncio.Redis.from_url(
            app.state.settings.redis_url,
            socket_connect_timeout=app.state.settings.health_check_timeout,
            socket_timeout=app.state.settings.health_check_timeout,
        )
        stack.push_async_callback(app.state.redis_client.aclose)
        yield


def create_app(settings: Settings) -> FastAPI:

    app = FastAPI(
        title=settings.app_name,
        debug=settings.debug,
        lifespan=lifespan,
        docs_url="/docs"
        if not settings.environment == Environment.PRODUCTION
        else None,
        redoc_url="/redoc"
        if not settings.environment == Environment.PRODUCTION
        else None,
        openapi_url="/openapi.json"
        if not settings.environment == Environment.PRODUCTION
        else None,
    )

    app.state.settings = settings

    app.include_router(api_router)

    return app


app = create_app(get_settings())
