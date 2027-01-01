from __future__ import annotations

from aiogram import Bot, Dispatcher
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage

from bot.keyboards import CANCEL_BUTTON_TEXT, ConfirmAction, FeedbackTopic, MenuAction
from bot.services import ServiceContainer
from tests.conftest import FakeSession, make_callback_update, make_message_update


async def test_start_command_and_menu_callbacks(
    bot: Bot,
    dp: Dispatcher,
    fake_session: FakeSession,
) -> None:
    await dp.feed_update(bot, make_message_update("/start", user_id=10, first_name="Danil"))
    assert len(fake_session.calls) == 1
    first = fake_session.calls[0]
    assert isinstance(first, SendMessage)
    assert "Danil" in first.text
    assert first.reply_markup is not None

    # Tap "Stats" inline button
    await dp.feed_update(
        bot,
        make_callback_update(MenuAction(action="stats").pack(), user_id=10, update_id=2),
    )
    edits = [c for c in fake_session.calls if isinstance(c, EditMessageText)]
    answers = [c for c in fake_session.calls if isinstance(c, AnswerCallbackQuery)]
    assert len(edits) == 1
    assert "Runtime Stats" in edits[0].text
    assert len(answers) == 1

    # Tap "Back to Menu"
    await dp.feed_update(
        bot,
        make_callback_update(MenuAction(action="home").pack(), user_id=10, update_id=3),
    )
    edits = [c for c in fake_session.calls if isinstance(c, EditMessageText)]
    assert len(edits) == 2
    assert "Aiogram 3" in edits[1].text


async def test_help_and_ping_commands(
    bot: Bot,
    dp: Dispatcher,
    fake_session: FakeSession,
) -> None:
    # Regular user
    await dp.feed_update(bot, make_message_update("/help", user_id=100, update_id=1))
    regular_reply = fake_session.calls[-1]
    assert isinstance(regular_reply, SendMessage)
    assert "/feedback" in regular_reply.text
    assert "Admin access" not in regular_reply.text

    # Admin user (id=42 in fixture)
    await dp.feed_update(bot, make_message_update("/help", user_id=42, update_id=2))
    admin_reply = fake_session.calls[-1]
    assert isinstance(admin_reply, SendMessage)
    assert "Admin access" in admin_reply.text

    # /ping
    await dp.feed_update(bot, make_message_update("/ping", user_id=100, update_id=3))
    ping_reply = fake_session.calls[-1]
    assert isinstance(ping_reply, SendMessage)
    assert ping_reply.text.startswith("pong · uptime")


async def test_feedback_fsm_happy_path(
    bot: Bot,
    dp: Dispatcher,
    fake_session: FakeSession,
    services: ServiceContainer,
) -> None:
    user_id = 777

    # Step 1: start FSM via /feedback
    await dp.feed_update(bot, make_message_update("/feedback", user_id=user_id, update_id=1))
    assert "Step 1/3" in fake_session.calls[-1].text

    # Step 2: pick topic via typed CallbackData
    await dp.feed_update(
        bot,
        make_callback_update(FeedbackTopic(topic="idea").pack(), user_id=user_id, update_id=2),
    )
    sent_texts = [c.text for c in fake_session.calls if isinstance(c, SendMessage)]
    assert any("Step 2/3" in t for t in sent_texts)

    # Step 3: send feedback body (must NOT be caught by echo)
    await dp.feed_update(
        bot,
        make_message_update("Add Redis storage recipe!", user_id=user_id, update_id=3),
    )
    sent_texts = [c.text for c in fake_session.calls if isinstance(c, SendMessage)]
    assert any("Step 3/3" in t and "Add Redis storage recipe!" in t for t in sent_texts)
    assert not any(t.startswith("Echo:") for t in sent_texts)

    # Confirm submission
    await dp.feed_update(
        bot,
        make_callback_update(ConfirmAction(decision="yes").pack(), user_id=user_id, update_id=4),
    )
    assert len(services.stats.feedback_entries) == 1
    entry = services.stats.feedback_entries[0]
    assert entry.user_id == user_id
    assert entry.topic == "idea"
    assert entry.text == "Add Redis storage recipe!"


async def test_feedback_fsm_cancel_and_echo_fallback(
    bot: Bot,
    dp: Dispatcher,
    fake_session: FakeSession,
) -> None:
    user_id = 888

    # Start FSM and cancel via reply button text
    await dp.feed_update(bot, make_message_update("/feedback", user_id=user_id, update_id=1))
    await dp.feed_update(
        bot,
        make_message_update(CANCEL_BUTTON_TEXT, user_id=user_id, update_id=2),
    )
    assert isinstance(fake_session.calls[-1], SendMessage)
    assert "Flow cancelled" in fake_session.calls[-1].text

    # After cancellation, plain text hits echo fallback
    await dp.feed_update(bot, make_message_update("hello world", user_id=user_id, update_id=3))
    echo_reply = fake_session.calls[-1]
    assert isinstance(echo_reply, SendMessage)
    assert "Echo: hello world" in echo_reply.text
