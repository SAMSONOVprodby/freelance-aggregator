import asyncio
from datetime import UTC, datetime
from unittest.mock import AsyncMock, MagicMock

import pytest
from telethon.tl.types import Message

from freelance_aggregator.sources.adapters import telegram
from freelance_aggregator.sources.adapters.registry import get_adapter
from freelance_aggregator.sources.adapters.telegram import (
    TelegramAdapter,
    TelegramConfig,
    collect_messages,
    parse_message,
)
from freelance_aggregator.sources.enums import (
    SourcePermissionStatus,
    SourceType,
)
from freelance_aggregator.sources.models import Source
from freelance_aggregator.sources.schemas import CollectionResult

CHANNEL = "example_channel"
PUBLISHED_AT = datetime(2026, 1, 1, tzinfo=UTC)


def make_message(
    message_id: int,
    text: str | None,
) -> MagicMock:
    message = MagicMock(spec=Message)
    message.id = message_id
    message.message = text
    message.date = PUBLISHED_AT
    return message


def make_source(**overrides) -> Source:
    data = {
        "name": "Test Telegram Source",
        "slug": "test-telegram",
        "type": SourceType.TELEGRAM,
        "adapter_key": "telegram",
        "is_enabled": True,
        "permission_status": SourcePermissionStatus.APPROVED,
        "permission_details": {"collection_allowed": True},
        "config": {"channel": CHANNEL, "batch_size": 10},
        "cursor": "100",
    }
    data.update(overrides)
    return Source(**data)


def make_client(*messages) -> MagicMock:
    client = MagicMock()
    client.connect = AsyncMock()
    client.disconnect = AsyncMock()
    client.is_user_authorized = AsyncMock(return_value=True)

    async def iterate(*args, **kwargs):
        for message in messages:
            yield message

    client.iter_messages.side_effect = iterate
    return client


def test_parse_message():
    message = make_message(
        101,
        "Develop REST API\nPython developer needed.",
    )

    result = parse_message(message, f"@{CHANNEL}")

    assert result is not None
    assert result.external_id == "101"
    assert result.title == "Develop REST API"
    assert result.description == ("Develop REST API\nPython developer needed.")
    assert result.original_url == (f"https://t.me/{CHANNEL}/101")
    assert result.published_at == PUBLISHED_AT


@pytest.mark.parametrize("text", [None, "", "   \n"])
def test_parse_empty_message(text):
    message = make_message(101, text)

    assert parse_message(message, CHANNEL) is None


def test_parse_long_title():
    message = make_message(101, "A" * 300)

    result = parse_message(message, CHANNEL)

    assert result is not None
    assert len(result.title) == 255
    assert len(result.description) == 300


def test_first_collection():
    client = make_client(
        make_message(103, "Third order"),
        make_message(102, "Second order"),
        make_message(101, "First order"),
    )
    config = TelegramConfig(channel=CHANNEL, batch_size=3)

    result = asyncio.run(collect_messages(client, config, None))

    assert len(result.opportunities) == 3
    assert result.next_cursor == "103"

    client.iter_messages.assert_called_once_with(
        CHANNEL,
        limit=3,
        min_id=0,
        reverse=False,
    )


def test_incremental_collection():
    client = make_client(
        make_message(101, "First order"),
        make_message(102, "Second order"),
        make_message(103, "Third order"),
    )
    config = TelegramConfig(channel=CHANNEL, batch_size=3)

    result = asyncio.run(collect_messages(client, config, "100"))

    assert [item.external_id for item in result.opportunities] == ["101", "102", "103"]

    assert result.next_cursor == "103"

    client.iter_messages.assert_called_once_with(
        CHANNEL,
        limit=3,
        min_id=100,
        reverse=True,
    )


def test_collection_without_new_messages():
    client = make_client()
    config = TelegramConfig(channel=CHANNEL)

    result = asyncio.run(collect_messages(client, config, "100"))

    assert result.opportunities == []
    assert result.next_cursor is None


def test_cursor_advances_over_empty_messages():
    client = make_client(
        make_message(101, "Develop Telegram Bot"),
        make_message(102, None),
        make_message(103, ""),
    )
    config = TelegramConfig(channel=CHANNEL)

    result = asyncio.run(collect_messages(client, config, "100"))

    assert len(result.opportunities) == 1
    assert result.opportunities[0].external_id == "101"
    assert result.next_cursor == "103"


@pytest.mark.parametrize("cursor", ["-1", "invalid"])
def test_invalid_cursor(cursor):
    client = make_client()
    config = TelegramConfig(channel=CHANNEL)

    with pytest.raises(ValueError):
        asyncio.run(collect_messages(client, config, cursor))

    client.iter_messages.assert_not_called()


def test_adapter_collect(monkeypatch):
    client = make_client(make_message(101, "Develop REST API"))
    factory = MagicMock(return_value=client)

    monkeypatch.setattr(telegram, "create_telegram_client", factory)

    result = TelegramAdapter().collect(make_source())

    assert isinstance(result, CollectionResult)
    assert len(result.opportunities) == 1
    assert result.next_cursor == "101"

    factory.assert_called_once()
    client.connect.assert_awaited_once()
    client.is_user_authorized.assert_awaited_once()
    client.disconnect.assert_awaited_once()


def test_adapter_unauthorized_session(monkeypatch):
    client = make_client()
    client.is_user_authorized.return_value = False

    monkeypatch.setattr(
        telegram,
        "create_telegram_client",
        MagicMock(return_value=client),
    )

    with pytest.raises(
        RuntimeError,
        match="Telegram session is not authorized.",
    ):
        TelegramAdapter().collect(make_source())

    client.iter_messages.assert_not_called()
    client.disconnect.assert_awaited_once()


def test_adapter_collection_failure(monkeypatch):
    client = make_client()
    client.iter_messages.side_effect = RuntimeError("Collection failed.")

    monkeypatch.setattr(
        telegram,
        "create_telegram_client",
        MagicMock(return_value=client),
    )

    with pytest.raises(
        RuntimeError,
        match="Collection failed.",
    ):
        TelegramAdapter().collect(make_source())

    client.disconnect.assert_awaited_once()


def test_adapter_permission_denied(monkeypatch):
    factory = MagicMock()

    monkeypatch.setattr(telegram, "create_telegram_client", factory)

    source = make_source(
        permission_status=SourcePermissionStatus.PENDING,
    )

    with pytest.raises(
        PermissionError,
        match="Telegram source collection is not permitted.",
    ):
        TelegramAdapter().collect(source)

    factory.assert_not_called()


def test_telegram_adapter_registration():
    assert isinstance(
        get_adapter("telegram"),
        TelegramAdapter,
    )
