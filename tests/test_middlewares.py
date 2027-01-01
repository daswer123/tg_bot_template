from __future__ import annotations

from datetime import UTC, datetime
from typing import Any
from unittest.mock import AsyncMock

from aiogram.types import Chat, Message, User

from bot.middlewares import (
    ErrorHandlingMiddleware,
    RequestLoggingMiddleware,
    ThrottlingMiddleware,
)
from bot.services import BotStatsService


def _fake_message(user_id: int = 1) -> Message:
    msg = Message(
        message_id=1,
        date=datetime.now(UTC),
        chat=Chat(id=user_id, type="private"),
        from_user=User(id=user_id, is_bot=False, first_name="Tester"),
        text="hi",
    )
    return msg


async def test_request_logging_middleware_records_stats() -> None:
    stats = BotStatsService()
    mw = RequestLoggingMiddleware()
    event = _fake_message(user_id=55)
    handler = AsyncMock(return_value="ok")

    result = await mw(
        handler,
        event,
        {"event_from_user": event.from_user, "stats": stats},
    )

    assert result == "ok"
    assert stats.handled_updates == 1
    assert stats.unique_users_count == 1
    handler.assert_awaited_once()


async def test_throttling_middleware_blocks_burst_and_allows_after_cooldown() -> None:
    now = 100.0

    def fake_clock() -> float:
        return now

    mw = ThrottlingMiddleware(rate_limit=1.0, clock=fake_clock)
    event = _fake_message(user_id=7)
    object.__setattr__(event, "answer", AsyncMock())
    handler = AsyncMock(return_value="handled")
    data: dict[str, Any] = {"event_from_user": event.from_user}

    # First call passes
    assert await mw(handler, event, data) == "handled"
    assert handler.await_count == 1

    # Second call within cooldown is throttled
    now = 100.4
    assert await mw(handler, event, data) is None
    assert handler.await_count == 1
    event.answer.assert_awaited_once()

    # Third call after cooldown passes
    now = 101.2
    assert await mw(handler, event, data) == "handled"
    assert handler.await_count == 2


async def test_error_handling_middleware_catches_exception_and_notifies() -> None:
    mw = ErrorHandlingMiddleware()
    event = _fake_message(user_id=9)
    object.__setattr__(event, "answer", AsyncMock())

    async def broken_handler(_event: Any, _data: dict[str, Any]) -> None:
        raise RuntimeError("boom")

    result = await mw(broken_handler, event, {})
    assert result is None
    event.answer.assert_awaited_once()
