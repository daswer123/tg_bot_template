from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from bot.handlers.feedback import start_feedback_flow
from bot.keyboards import MenuAction, back_to_menu_keyboard, main_menu_keyboard
from bot.services import BotStatsService

router = Router(name="start")


def _welcome_text(first_name: str) -> str:
    safe_name = html.escape(first_name)
    return (
        f"Hi, <b>{safe_name}</b>!\n\n"
        "This bot is running on the modular <b>Aiogram 3</b> template.\n"
        "Pick an action below or send /help to see all commands."
    )


@router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    first_name = message.from_user.first_name if message.from_user else "there"
    await message.answer(
        _welcome_text(first_name),
        reply_markup=main_menu_keyboard(),
    )


@router.callback_query(MenuAction.filter(F.action == "home"))
async def cb_menu_home(callback: CallbackQuery) -> None:
    first_name = callback.from_user.first_name if callback.from_user else "there"
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            _welcome_text(first_name),
            reply_markup=main_menu_keyboard(),
        )
    await callback.answer()


@router.callback_query(MenuAction.filter(F.action == "stats"))
async def cb_menu_stats(callback: CallbackQuery, stats: BotStatsService) -> None:
    text = f"<b>Runtime Stats</b>\n\n<pre>{html.escape(stats.format_summary())}</pre>"
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=back_to_menu_keyboard())
    await callback.answer()


@router.callback_query(MenuAction.filter(F.action == "about"))
async def cb_menu_about(callback: CallbackQuery) -> None:
    text = (
        "<b>About this template</b>\n\n"
        "• Modular routers, typed callbacks, and FSM flows\n"
        "• Dependency injection via Dispatcher workflow_data\n"
        "• Middleware pipeline: error guard, logging, throttling\n"
        "• Polling and webhook modes out of the box"
    )
    if isinstance(callback.message, Message):
        await callback.message.edit_text(text, reply_markup=back_to_menu_keyboard())
    await callback.answer()


@router.callback_query(MenuAction.filter(F.action == "feedback"))
async def cb_menu_feedback(callback: CallbackQuery, state: FSMContext) -> None:
    await start_feedback_flow(callback, state)
    await callback.answer()
