from __future__ import annotations

from aiogram.enums import ParseMode

from bot.app import create_bot, create_dispatcher
from bot.config import Settings
from bot.services import BotStatsService, ServiceContainer


def test_create_bot_uses_html_parse_mode(settings: Settings) -> None:
    bot = create_bot(settings)
    assert bot.default.parse_mode == ParseMode.HTML


def test_create_dispatcher_wires_di_and_router_order(settings: Settings) -> None:
    dp = create_dispatcher(settings)

    assert dp["settings"] is settings
    assert isinstance(dp["stats"], BotStatsService)
    assert isinstance(dp["services"], ServiceContainer)

    # Root router is attached to dispatcher, with `echo` registered last
    assert len(dp.sub_routers) == 1
    root = dp.sub_routers[0]
    router_names = [r.name for r in root.sub_routers]
    assert router_names == ["start", "help", "feedback", "echo"]
