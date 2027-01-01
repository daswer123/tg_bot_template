from __future__ import annotations

import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.base import BaseStorage
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import BotCommand
from aiogram.webhook.aiohttp_server import SimpleRequestHandler, setup_application
from aiohttp import web

from bot.config import Settings
from bot.handlers import get_root_router
from bot.middlewares import (
    ErrorHandlingMiddleware,
    RequestLoggingMiddleware,
    ThrottlingMiddleware,
)
from bot.services import ServiceContainer

logger = logging.getLogger(__name__)

BOT_COMMANDS = [
    BotCommand(command="start", description="Open the main menu"),
    BotCommand(command="feedback", description="Send feedback (FSM example)"),
    BotCommand(command="ping", description="Check bot liveness and uptime"),
    BotCommand(command="help", description="Show available commands"),
    BotCommand(command="cancel", description="Cancel the current flow"),
]


def configure_logging(level: str) -> None:
    """Configure clean structured console logging for the bot process."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        force=True,
    )


def create_bot(settings: Settings) -> Bot:
    """Construct the Aiogram `Bot` instance with HTML default parse mode."""
    return Bot(
        token=settings.bot_token.get_secret_value(),
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )


def create_dispatcher(
    settings: Settings,
    *,
    services: ServiceContainer | None = None,
    storage: BaseStorage | None = None,
) -> Dispatcher:
    """Assemble the `Dispatcher` with DI container, middlewares, and routers."""
    container = services or ServiceContainer.create(settings)
    dp = Dispatcher(
        storage=storage or MemoryStorage(),
        **container.as_workflow_data(),
    )

    # Middleware execution order (outer -> inner):
    # 1. ErrorHandlingMiddleware  — catches unhandled exceptions safely
    # 2. RequestLoggingMiddleware — records latency & updates stats
    # 3. ThrottlingMiddleware     — protects handlers from per-user spam
    error_mw = ErrorHandlingMiddleware()
    logging_mw = RequestLoggingMiddleware()
    throttling_mw = ThrottlingMiddleware(rate_limit=settings.throttle_rate)

    for observer in (dp.message, dp.callback_query):
        observer.middleware(error_mw)
        observer.middleware(logging_mw)
        observer.middleware(throttling_mw)

    dp.include_router(get_root_router())
    dp.startup.register(_on_startup)
    dp.shutdown.register(_on_shutdown)
    return dp


async def _on_startup(bot: Bot, settings: Settings) -> None:
    await bot.set_my_commands(BOT_COMMANDS)
    me = await bot.get_me()
    mode = f"webhook ({settings.full_webhook_url})" if settings.use_webhook else "polling"
    logger.info("Bot @%s started in %s mode", me.username, mode)


async def _on_shutdown(bot: Bot, settings: Settings) -> None:
    if settings.use_webhook:
        await bot.delete_webhook(drop_pending_updates=False)
    logger.info("Bot stopped gracefully")


async def run_polling(bot: Bot, dp: Dispatcher) -> None:
    """Run the bot in long-polling mode with clean session teardown."""
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        await bot.session.close()


async def run_webhook(bot: Bot, dp: Dispatcher, settings: Settings) -> None:
    """Run the bot behind an aiohttp webhook server with graceful shutdown."""
    app = web.Application()
    secret = settings.webhook_secret.get_secret_value() if settings.webhook_secret else None

    async def _set_webhook(bot: Bot) -> None:
        await bot.set_webhook(
            url=settings.full_webhook_url,
            secret_token=secret,
            allowed_updates=dp.resolve_used_update_types(),
        )

    dp.startup.register(_set_webhook)

    handler = SimpleRequestHandler(dispatcher=dp, bot=bot, secret_token=secret)
    handler.register(app, path=settings.webhook_path)
    setup_application(app, dp, bot=bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, host=settings.webhook_host, port=settings.webhook_port)
    await site.start()
    logger.info("Webhook server listening on %s:%s", settings.webhook_host, settings.webhook_port)

    try:
        await _wait_forever()
    finally:
        await runner.cleanup()
        await bot.session.close()


async def _wait_forever() -> None:
    import asyncio

    await asyncio.Event().wait()


async def run_bot(settings: Settings | None = None) -> None:
    """Top-level async entrypoint that wires config, logging, bot, and dispatcher."""
    cfg = settings or Settings()  # type: ignore[call-arg]
    configure_logging(cfg.log_level)

    bot = create_bot(cfg)
    dp = create_dispatcher(cfg)

    if cfg.use_webhook:
        await run_webhook(bot, dp, cfg)
    else:
        await run_polling(bot, dp)
