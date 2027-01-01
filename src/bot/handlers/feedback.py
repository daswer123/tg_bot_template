from __future__ import annotations

import html

from aiogram import F, Router
from aiogram.filters import Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message, ReplyKeyboardRemove

from bot.keyboards import (
    CANCEL_BUTTON_TEXT,
    ConfirmAction,
    FeedbackTopic,
    cancel_reply_keyboard,
    confirm_keyboard,
    feedback_topics_keyboard,
    main_menu_keyboard,
)
from bot.services import BotStatsService

router = Router(name="feedback")

TOPIC_LABELS = {
    "bug": "Bug report",
    "idea": "Feature idea",
    "other": "Other",
}


class FeedbackStates(StatesGroup):
    choosing_topic = State()
    writing_text = State()
    confirming = State()


async def start_feedback_flow(target: Message | CallbackQuery, state: FSMContext) -> None:
    """Entry helper shared between `/feedback` command and the inline menu button."""
    await state.set_state(FeedbackStates.choosing_topic)
    prompt = "<b>Feedback</b>\n\nStep 1/3 — choose a topic:"
    if isinstance(target, CallbackQuery) and isinstance(target.message, Message):
        await target.message.edit_text(prompt, reply_markup=feedback_topics_keyboard())
    elif isinstance(target, Message):
        await target.answer(prompt, reply_markup=feedback_topics_keyboard())


@router.message(Command("feedback"))
async def cmd_feedback(message: Message, state: FSMContext) -> None:
    await start_feedback_flow(message, state)


@router.message(Command("cancel"))
@router.message(StateFilter("*"), F.text.casefold() == CANCEL_BUTTON_TEXT.casefold())
async def cmd_cancel(message: Message, state: FSMContext) -> None:
    current = await state.get_state()
    if current is None:
        await message.answer("Nothing to cancel.", reply_markup=ReplyKeyboardRemove())
        return

    await state.clear()
    await message.answer(
        "Flow cancelled.",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.callback_query(FeedbackStates.choosing_topic, FeedbackTopic.filter())
async def cb_choose_topic(
    callback: CallbackQuery,
    callback_data: FeedbackTopic,
    state: FSMContext,
) -> None:
    await state.update_data(topic=callback_data.topic)
    await state.set_state(FeedbackStates.writing_text)

    label = TOPIC_LABELS[callback_data.topic]
    if isinstance(callback.message, Message):
        await callback.message.answer(
            f"Topic: <b>{label}</b>\n\nStep 2/3 — send your message (or tap Cancel):",
            reply_markup=cancel_reply_keyboard(),
        )
    await callback.answer()


@router.message(FeedbackStates.writing_text, F.text)
async def msg_feedback_text(message: Message, state: FSMContext) -> None:
    text = (message.text or "").strip()
    if not text:
        await message.answer("Please send a non-empty text message.")
        return

    data = await state.get_data()
    topic = data.get("topic", "other")
    await state.update_data(text=text)
    await state.set_state(FeedbackStates.confirming)

    preview = (
        "<b>Step 3/3 — confirm your feedback</b>\n\n"
        f"Topic: <b>{TOPIC_LABELS.get(topic, topic)}</b>\n"
        f"Message: {html.escape(text)}"
    )
    await message.answer("Draft ready.", reply_markup=ReplyKeyboardRemove())
    await message.answer(preview, reply_markup=confirm_keyboard())


@router.callback_query(FeedbackStates.confirming, ConfirmAction.filter(F.decision == "yes"))
async def cb_confirm_yes(
    callback: CallbackQuery,
    state: FSMContext,
    stats: BotStatsService,
) -> None:
    data = await state.get_data()
    user_id = callback.from_user.id if callback.from_user else 0
    stats.add_feedback(
        user_id=user_id,
        topic=str(data.get("topic", "other")),
        text=str(data.get("text", "")),
    )
    await state.clear()

    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            "Thanks! Your feedback has been saved.",
            reply_markup=main_menu_keyboard(),
        )
    await callback.answer("Saved")


@router.callback_query(FeedbackStates.confirming, ConfirmAction.filter(F.decision == "no"))
async def cb_confirm_no(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    if isinstance(callback.message, Message):
        await callback.message.edit_text(
            "Feedback discarded.",
            reply_markup=main_menu_keyboard(),
        )
    await callback.answer("Cancelled")
