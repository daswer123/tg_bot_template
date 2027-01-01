from __future__ import annotations

from typing import Literal

from aiogram.filters.callback_data import CallbackData


class MenuAction(CallbackData, prefix="menu"):
    """Typed callback payload for the main inline menu."""

    action: Literal["home", "stats", "about", "feedback"]


class FeedbackTopic(CallbackData, prefix="fb_topic"):
    """Typed callback payload for choosing a feedback topic in the FSM flow."""

    topic: Literal["bug", "idea", "other"]


class ConfirmAction(CallbackData, prefix="confirm"):
    """Typed callback payload for generic confirm / cancel dialogs."""

    decision: Literal["yes", "no"]
