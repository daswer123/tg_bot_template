from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import StateFilter
from aiogram.types import Message

router = Router(name="echo")


@router.message(StateFilter(None), F.text)
async def msg_echo(message: Message) -> None:
    text = html.escape(message.text or "")
    await message.answer(f"Echo: {text}\n\n<i>Tip: send /help to explore commands.</i>")
