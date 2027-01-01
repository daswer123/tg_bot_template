from __future__ import annotations

from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder, ReplyKeyboardBuilder

from bot.keyboards.callbacks import ConfirmAction, FeedbackTopic, MenuAction

CANCEL_BUTTON_TEXT = "Cancel"


def main_menu_keyboard() -> InlineKeyboardMarkup:
    """Main inline menu shown on `/start`."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Stats", callback_data=MenuAction(action="stats"))
    builder.button(text="About", callback_data=MenuAction(action="about"))
    builder.button(text="Send Feedback (FSM)", callback_data=MenuAction(action="feedback"))
    builder.adjust(2, 1)
    return builder.as_markup()


def back_to_menu_keyboard() -> InlineKeyboardMarkup:
    """Single-button keyboard returning to the main menu."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Back to Menu", callback_data=MenuAction(action="home"))
    return builder.as_markup()


def feedback_topics_keyboard() -> InlineKeyboardMarkup:
    """Topic picker for the feedback FSM example."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Bug report", callback_data=FeedbackTopic(topic="bug"))
    builder.button(text="Feature idea", callback_data=FeedbackTopic(topic="idea"))
    builder.button(text="Other", callback_data=FeedbackTopic(topic="other"))
    builder.adjust(2, 1)
    return builder.as_markup()


def confirm_keyboard() -> InlineKeyboardMarkup:
    """Confirm / cancel inline keyboard."""
    builder = InlineKeyboardBuilder()
    builder.button(text="Submit", callback_data=ConfirmAction(decision="yes"))
    builder.button(text="Cancel", callback_data=ConfirmAction(decision="no"))
    builder.adjust(2)
    return builder.as_markup()


def cancel_reply_keyboard() -> ReplyKeyboardMarkup:
    """Reply keyboard with a single Cancel button for text-input FSM steps."""
    builder = ReplyKeyboardBuilder()
    builder.button(text=CANCEL_BUTTON_TEXT)
    return builder.as_markup(resize_keyboard=True, one_time_keyboard=True)
