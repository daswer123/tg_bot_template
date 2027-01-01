from __future__ import annotations

import logging
import time
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject, User

logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    """Lightweight per-user rate limiter using a monotonic clock."""

    def __init__(
        self,
        rate_limit: float = 0.7,
        *,
        clock: Callable[[], float] = time.monotonic,
        max_entries: int = 10_000,
    ) -> None:
        self.rate_limit = rate_limit
        self._clock = clock
        self._max_entries = max_entries
        self._last_seen: dict[int, float] = {}

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if self.rate_limit <= 0:
            return await handler(event, data)

        user: User | None = data.get("event_from_user")
        if user is None:
            return await handler(event, data)

        now = self._clock()
        last = self._last_seen.get(user.id)
        if last is not None and (now - last) < self.rate_limit:
            logger.debug("Throttled user=%s (event=%s)", user.id, type(event).__name__)
            if isinstance(event, CallbackQuery):
                await event.answer("Slow down a bit, please.", show_alert=False)
            elif isinstance(event, Message):
                await event.answer("Too fast — give me a moment.")
            return None

        self._last_seen[user.id] = now
        if len(self._last_seen) > self._max_entries:
            self._prune(now)

        return await handler(event, data)

    def _prune(self, now: float) -> None:
        cutoff = now - max(self.rate_limit * 10, 60.0)
        self._last_seen = {uid: ts for uid, ts in self._last_seen.items() if ts >= cutoff}
