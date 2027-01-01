from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, User

from bot.services.stats import BotStatsService

logger = logging.getLogger(__name__)


class RequestLoggingMiddleware(BaseMiddleware):
    """Logs every processed event with user ID, event type, and latency in ms."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        user: User | None = data.get("event_from_user")
        user_id = user.id if user else None

        stats: BotStatsService | None = data.get("stats")
        if stats is not None:
            stats.record_update(user_id)

        started = time.perf_counter()
        try:
            return await handler(event, data)
        finally:
            elapsed_ms = (time.perf_counter() - started) * 1000
            logger.info(
                "Handled %s from user=%s in %.1fms",
                type(event).__name__,
                user_id,
                elapsed_ms,
            )
