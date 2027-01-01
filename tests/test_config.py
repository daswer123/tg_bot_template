from __future__ import annotations

import pytest
from pydantic import ValidationError

from bot.config import Settings


def test_settings_defaults() -> None:
    cfg = Settings(_env_file=None, bot_token="12345:valid_secret")  # type: ignore[call-arg]
    assert cfg.bot_token.get_secret_value() == "12345:valid_secret"
    assert cfg.log_level == "INFO"
    assert cfg.admin_ids == ()
    assert cfg.use_webhook is False
    assert cfg.throttle_rate == 0.7


def test_settings_rejects_invalid_token() -> None:
    with pytest.raises(ValidationError):
        Settings(_env_file=None, bot_token="not_a_token")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("raw_value", "expected"),
    [
        ("", ()),
        ("101", (101,)),
        ("101, 202, 303", (101, 202, 303)),
        ("[7, 8]", (7, 8)),
        (42, (42,)),
        ([1, 2], (1, 2)),
    ],
)
def test_admin_ids_parsing(raw_value: object, expected: tuple[int, ...]) -> None:
    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        bot_token="12345:valid_secret",
        admin_ids=raw_value,
    )
    assert cfg.admin_ids == expected
    if expected:
        assert cfg.is_admin(expected[0]) is True
        assert cfg.is_admin(999_999) is False


def test_log_level_case_insensitive() -> None:
    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        bot_token="12345:valid_secret",
        log_level="debug",
    )
    assert cfg.log_level == "DEBUG"


def test_webhook_requires_https_url() -> None:
    with pytest.raises(ValidationError, match="WEBHOOK_URL is required"):
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            bot_token="12345:valid_secret",
            use_webhook=True,
        )

    with pytest.raises(ValidationError, match="https://"):
        Settings(
            _env_file=None,  # type: ignore[call-arg]
            bot_token="12345:valid_secret",
            use_webhook=True,
            webhook_url="http://example.com",
        )

    cfg = Settings(
        _env_file=None,  # type: ignore[call-arg]
        bot_token="12345:valid_secret",
        use_webhook=True,
        webhook_url="https://bot.example.com/",
        webhook_path="/hook",
    )
    assert cfg.full_webhook_url == "https://bot.example.com/hook"
