import asyncio

from pydantic import BaseModel, Field
from telethon import TelegramClient
from telethon.tl.types import Message

from freelance_aggregator.core.config import get_settings
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.permissions import can_collect
from freelance_aggregator.sources.schemas import CollectionResult, RawOpportunity
from freelance_aggregator.sources.telegram_client import (
    create_telegram_client,
)


class TelegramConfig(BaseModel):
    channel: str = Field(min_length=1)
    batch_size: int = Field(default=100, ge=1, le=500)


def parse_message(
    message: Message,
    channel: str,
) -> RawOpportunity | None:
    text = (message.message or "").strip()

    if not text:
        return None

    title = text.splitlines()[0].strip()
    username = channel.removeprefix("@")

    return RawOpportunity(
        external_id=str(message.id),
        title=title[:255],
        original_url=f"https://t.me/{username}/{message.id}",
        description=text,
        published_at=message.date,
    )


async def collect_messages(
    client: TelegramClient,
    config: TelegramConfig,
    cursor: str | None,
) -> CollectionResult:
    last_id = int(cursor) if cursor is not None else 0

    if last_id < 0:
        raise ValueError("Telegram cursor must be non-negative.")

    opportunities: list[RawOpportunity] = []
    next_id = last_id

    async for message in client.iter_messages(
        config.channel,
        limit=config.batch_size,
        min_id=last_id,
        reverse=cursor is not None,
    ):
        next_id = max(next_id, message.id)

        if not isinstance(message, Message):
            continue

        opportunity = parse_message(message, config.channel)

        if opportunity is not None:
            opportunities.append(opportunity)

    return CollectionResult(
        opportunities=opportunities,
        next_cursor=str(next_id) if next_id > last_id else None,
    )


class TelegramAdapter:
    def collect(self, source: Source) -> CollectionResult:
        if not can_collect(source):
            raise PermissionError("Telegram source collection is not permitted.")

        config = TelegramConfig.model_validate(source.config)

        return asyncio.run(self._collect(config, source.cursor))

    async def _collect(
        self,
        config: TelegramConfig,
        cursor: str | None,
    ) -> CollectionResult:
        client = create_telegram_client(get_settings())

        try:
            await client.connect()

            if not await client.is_user_authorized():
                raise RuntimeError("Telegram session is not authorized.")

            return await collect_messages(
                client=client,
                config=config,
                cursor=cursor,
            )
        finally:
            await client.disconnect()
