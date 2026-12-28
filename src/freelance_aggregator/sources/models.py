import uuid
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, Uuid, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from freelance_aggregator.db.base import Base
from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceRunStatus,
    SourceType,
)


class Source(Base):
    __tablename__ = "sources"

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, default=uuid.uuid4, nullable=False, primary_key=True
    )
    name: Mapped[str] = mapped_column(String(255))
    slug: Mapped[str] = mapped_column(String(100), unique=True)
    type: Mapped[SourceType] = mapped_column(
        Enum(
            SourceType,
            native_enum=False,
            values_callable=lambda enum: [item.value for item in enum],
            length=20,
        )
    )
    url: Mapped[str | None] = mapped_column(Text, nullable=True)
    adapter_key: Mapped[str] = mapped_column(String(100))
    is_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    permission_status: Mapped[SourcePermissionStatus] = mapped_column(
        Enum(
            SourcePermissionStatus,
            native_enum=False,
            values_callable=lambda enum: [item.value for item in enum],
            length=20,
        ),
        default=SourcePermissionStatus.PENDING,
    )
    permission_details: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    fetch_interval: Mapped[int] = mapped_column(default=300)
    next_fetch_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    cursor: Mapped[str | None] = mapped_column(Text, nullable=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSONB, default=dict)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    runs: Mapped[list["SourceRun"]] = relationship(
        back_populates="source",
        passive_deletes="all",
        lazy="raise",
    )


class SourceRun(Base):
    __tablename__ = "source_runs"
    id: Mapped[uuid.UUID] = mapped_column(
        Uuid, default=uuid.uuid4, nullable=False, primary_key=True
    )
    source_id: Mapped[uuid.UUID] = mapped_column(
        Uuid, ForeignKey("sources.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    status: Mapped[SourceRunStatus] = mapped_column(
        Enum(
            SourceRunStatus,
            native_enum=False,
            values_callable=lambda enum: [item.value for item in enum],
            length=20,
        ),
        default=SourceRunStatus.RUNNING,
    )
    collected_count: Mapped[int] = mapped_column(default=0)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    finished_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True, default=None
    )

    source: Mapped["Source"] = relationship(back_populates="runs", lazy="raise")
