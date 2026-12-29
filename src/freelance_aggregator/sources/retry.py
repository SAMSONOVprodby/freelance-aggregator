from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from math import ceil

import httpx
from celery.exceptions import SoftTimeLimitExceeded
from telethon.errors import FloodWaitError

BASE_RETRY_DELAY = 30
MAX_RETRY_DELAY = 1800


def calculate_retry_delay(failure_count: int) -> int:
    exponent = min(max(failure_count - 1, 0), 6)

    return min(
        BASE_RETRY_DELAY * 2**exponent,
        MAX_RETRY_DELAY,
    )


def is_retryable_error(error: Exception) -> bool:
    if isinstance(
        error,
        (
            httpx.NetworkError,
            httpx.TimeoutException,
            TimeoutError,
            ConnectionError,
            FloodWaitError,
            SoftTimeLimitExceeded,
        ),
    ):
        return True

    if isinstance(error, httpx.HTTPStatusError):
        status_code = error.response.status_code

        return status_code == 429 or 500 <= status_code <= 599

    return False


def parse_retry_after(value: str) -> int | None:
    value = value.strip()

    if value.isascii() and value.isdecimal():
        return int(value)

    try:
        retry_at = parsedate_to_datetime(value)
    except (ValueError, TypeError, OverflowError):
        return None

    if retry_at.tzinfo is None:
        retry_at = retry_at.replace(tzinfo=UTC)

    delay = (retry_at - datetime.now(UTC)).total_seconds()

    return max(0, ceil(delay))


def get_external_retry_delay(
    error: Exception,
) -> int | None:
    if isinstance(error, FloodWaitError):
        return max(0, error.seconds)

    if isinstance(error, httpx.HTTPStatusError):
        retry_after = error.response.headers.get("Retry-After")

        if retry_after is not None:
            return parse_retry_after(retry_after)

    return None


def get_retry_delay(
    error: Exception,
    failure_count: int,
    fetch_interval: int,
) -> int:
    if is_retryable_error(error):
        delay = calculate_retry_delay(failure_count)
    else:
        delay = fetch_interval

    external_delay = get_external_retry_delay(error)

    if external_delay is not None:
        delay = max(delay, external_delay)

    return delay
