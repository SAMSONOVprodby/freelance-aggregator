import functools
from enum import StrEnum
from typing import Literal, Self
from urllib.parse import quote

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Environment(StrEnum):
    DEVELOPMENT = "development"
    TESTING = "testing"
    PRODUCTION = "production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
        frozen=True,
        env_ignore_empty=True,
    )

    app_name: str = "Freelance Aggregator"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    postgres_host: str = Field(default="127.0.0.1", min_length=1)
    postgres_port: int = Field(default=5432, ge=1, le=65535)
    postgres_db: str = Field(default="freelance_aggregator", min_length=1)
    postgres_password: SecretStr = SecretStr("")
    postgres_user: str = Field(default="freelance_aggregator", min_length=1)
    db_pool_size: int = Field(default=5, ge=1)
    db_max_overflow: int = Field(default=5, ge=0)
    db_pool_timeout: int = Field(default=30, ge=1)
    db_pool_recycle: int = Field(default=1800, ge=1)

    redis_host: str = Field(default="127.0.0.1", min_length=1)
    redis_port: int = Field(default=6379, ge=1, le=65535)
    redis_password: SecretStr = SecretStr("")
    redis_db: int = Field(default=0, ge=0, le=15)

    celery_worker_concurrency: int = Field(default=2, ge=1)
    celery_task_soft_time_limit: int = Field(default=240, ge=1)
    celery_task_time_limit: int = Field(default=300, ge=1)
    celery_worker_prefetch_multiplier: int = Field(default=1, ge=1)
    celery_broker_visibility_timeout: int = Field(default=3600, ge=1)
    health_check_timeout: float = Field(default=3.0, gt=0)

    telegram_api_id: int | None = Field(default=None, gt=0)
    telegram_api_hash: SecretStr = SecretStr("")
    telegram_session: SecretStr = SecretStr("")

    @model_validator(mode="after")
    def check_debug_in_production(self) -> Self:
        if self.environment == Environment.PRODUCTION and self.debug:
            raise ValueError("Debug mode must be disabled in production.")
        return self

    @model_validator(mode="after")
    def check_password_in_production(self) -> Self:
        if (
            self.environment == Environment.PRODUCTION
            and not self.postgres_password.get_secret_value()
        ):
            raise ValueError("PostgreSQL password must be configured in production.")
        return self

    @property
    def database_url(self) -> URL:
        return URL.create(
            drivername="postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )

    @property
    def redis_url(self) -> str:
        if self.redis_password.get_secret_value():
            redis_password = quote(self.redis_password.get_secret_value(), safe="")
            return f"redis://:{redis_password}@{self.redis_host}:{self.redis_port}/{self.redis_db}"
        return f"redis://{self.redis_host}:{self.redis_port}/{self.redis_db}"

    @model_validator(mode="after")
    def check_celery_task_time_limit(self) -> Self:
        if self.celery_task_time_limit <= self.celery_task_soft_time_limit:
            raise ValueError(
                "Celery soft time limit must be less than hard time limit."
            )
        return self

    @model_validator(mode="after")
    def check_visibility_timeout(self) -> Self:
        if self.celery_broker_visibility_timeout <= self.celery_task_time_limit:
            raise ValueError("Celery visibility timeout must exceed task time limit.")
        return self


@functools.lru_cache
def get_settings() -> Settings:
    return Settings()
