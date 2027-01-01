from __future__ import annotations

from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from typing import Any

import pytest
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.base import BaseSession
from aiogram.enums import ParseMode
from aiogram.methods import AnswerCallbackQuery, EditMessageText, SendMessage, TelegramMethod
from aiogram.types import CallbackQuery, Chat, Message, Update, User

from bot.app import create_dispatcher
from bot.config import Settings
from bot.services import ServiceContainer

FAKE_TOKEN = "123456789:TEST_TOKEN_DO_NOT_USE_IN_PRODUCTION"


class FakeSession(BaseSession):
    """In-memory Aiogram session that records API calls without touching the network."""

    def __init__(self) -> None:
        super().__init__()
        self.calls: list[TelegramMethod[Any]] = []
        self._message_seq = 1000

    async def make_request(
        self,
        bot: Bot,
        method: TelegramMethod[Any],
        timeout: int | None = None,  # noqa: ASYNC109
    ) -> Any:
        self.calls.append(method)
        if isinstance(method, (SendMessage, EditMessageText)):
            self._message_seq += 1
            chat_id = int(method.chat_id) if method.chat_id is not None else 1
            return Message(
                message_id=self._message_seq,
                date=datetime.now(UTC),
                chat=Chat(id=chat_id, type="private"),
                text=method.text,
            )
        if isinstance(method, AnswerCallbackQuery):
            return True
        return True

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,  # noqa: ASYNC109
        chunk_size: int = 65536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes, None]:
        yield b""

    async def close(self) -> None:
        return None


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,  # type: ignore[call-arg]
        bot_token=FAKE_TOKEN,
        log_level="DEBUG",
        admin_ids=(42,),
        throttle_rate=0.0,
    )


@pytest.fixture
def services(settings: Settings) -> ServiceContainer:
    return ServiceContainer.create(settings)


@pytest.fixture
def fake_session() -> FakeSession:
    return FakeSession()


@pytest.fixture
async def bot(fake_session: FakeSession) -> AsyncGenerator[Bot, None]:
    instance = Bot(
        token=FAKE_TOKEN,
        session=fake_session,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    yield instance
    await instance.session.close()


@pytest.fixture
def dp(settings: Settings, services: ServiceContainer) -> Dispatcher:
    return create_dispatcher(settings, services=services)


def make_message_update(
    text: str,
    *,
    user_id: int = 100,
    first_name: str = "Alice",
    update_id: int = 1,
    message_id: int = 10,
) -> Update:
    user = User(id=user_id, is_bot=False, first_name=first_name)
    chat = Chat(id=user_id, type="private")
    msg = Message(
        message_id=message_id,
        date=datetime.now(UTC),
        chat=chat,
        from_user=user,
        text=text,
    )
    return Update(update_id=update_id, message=msg)


def make_callback_update(
    data: str,
    *,
    user_id: int = 100,
    first_name: str = "Alice",
    update_id: int = 2,
    message_id: int = 10,
) -> Update:
    user = User(id=user_id, is_bot=False, first_name=first_name)
    chat = Chat(id=user_id, type="private")
    msg = Message(
        message_id=message_id,
        date=datetime.now(UTC),
        chat=chat,
        from_user=User(id=999, is_bot=True, first_name="TemplateBot"),
        text="Previous message",
    )
    cb = CallbackQuery(
        id=f"cb-{update_id}",
        from_user=user,
        chat_instance="instance-1",
        message=msg,
        data=data,
    )
    return Update(update_id=update_id, callback_query=cb)
