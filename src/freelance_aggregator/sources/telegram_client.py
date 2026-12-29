from telethon import TelegramClient
from telethon.sessions import StringSession

from freelance_aggregator.core.config import Settings


def create_telegram_client(settings: Settings) -> TelegramClient:
    api_id = settings.telegram_api_id
    api_hash = settings.telegram_api_hash.get_secret_value()
    session = settings.telegram_session.get_secret_value()

    if api_id is None or not api_hash or not session:
        raise ValueError("Telegram credentials are not configured.")

    return TelegramClient(
        session=StringSession(session),
        api_id=api_id,
        api_hash=api_hash,
        receive_updates=False,
        flood_sleep_threshold=0,
    )
