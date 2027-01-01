from __future__ import annotations

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from bot.config import Settings
from bot.services import BotStatsService

router = Router(name="help")


@router.message(Command("help"))
async def cmd_help(message: Message, settings: Settings) -> None:
    lines = [
        "<b>Available commands</b>",
        "",
        "/start — open the main menu",
        "/feedback — try the multi-step FSM form",
        "/cancel — cancel the active flow",
        "/ping — check bot liveness and uptime",
        "/help — show this message",
    ]
    if message.from_user and settings.is_admin(message.from_user.id):
        lines.append("")
        lines.append("<i>Admin access detected for your account.</i>")

    await message.answer("\n".join(lines))


@router.message(Command("ping"))
async def cmd_ping(message: Message, stats: BotStatsService) -> None:
    await message.answer(f"pong · uptime {stats.uptime_seconds()}s")
