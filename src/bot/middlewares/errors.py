from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from typing import Any

from aiogram import BaseMiddleware
from aiogram.exceptions import TelegramAPIError
from aiogram.types import CallbackQuery, Message, TelegramObject

logger = logging.getLogger(__name__)


class ErrorHandlingMiddleware(BaseMiddleware):
    """Catches unhandled handler exceptions and replies with a safe fallback."""

    async def __call__(
        self,
        handler: Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        try:
            return await handler(event, data)
        except asyncio.CancelledError:
            raise
        except Exception:
            logger.exception("Unhandled error while processing %s", type(event).__name__)
            await self._notify_user(event)
            return None

    async def _notify_user(self, event: TelegramObject) -> None:
        try:
            if isinstance(event, CallbackQuery):
                await event.answer("Something went wrong. Please try again.", show_alert=True)
            elif isinstance(event, Message):
                await event.answer("Something went wrong. Please try again later.")
        except TelegramAPIError:
            logger.debug("Failed to send fallback error reply to user", exc_info=True)
