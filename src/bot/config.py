from __future__ import annotations

import json
from typing import Annotated, Literal

from pydantic import Field, SecretStr, field_validator, model_validator
from pydantic_settings import BaseSettings, NoDecode, SettingsConfigDict

LogLevel = Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]


class Settings(BaseSettings):
    """Application settings loaded from environment variables and `.env`."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    bot_token: SecretStr = Field(description="Telegram Bot API token from @BotFather")
    log_level: LogLevel = Field(default="INFO", description="Root logging level")
    admin_ids: Annotated[tuple[int, ...], NoDecode] = Field(
        default=(),
        description="Telegram user IDs with admin access (comma-separated or JSON array)",
    )
    throttle_rate: float = Field(
        default=0.7,
        ge=0.0,
        description="Per-user cooldown in seconds (0 disables throttling)",
    )

    # Optional webhook configuration (defaults to long polling)
    use_webhook: bool = Field(default=False, description="Run in webhook mode instead of polling")
    webhook_url: str | None = Field(
        default=None,
        description="Public HTTPS base URL for webhook (required when USE_WEBHOOK=true)",
    )
    webhook_path: str = Field(default="/webhook", description="HTTP path for incoming updates")
    webhook_secret: SecretStr | None = Field(
        default=None,
        description="Optional secret token verified via X-Telegram-Bot-Api-Secret-Token",
    )
    webhook_host: str = Field(default="0.0.0.0", description="Bind host for webhook HTTP server")
    webhook_port: int = Field(default=8080, ge=1, le=65535, description="Bind port for webhook")

    @field_validator("bot_token")
    @classmethod
    def _validate_bot_token(cls, value: SecretStr) -> SecretStr:
        raw = value.get_secret_value().strip()
        if not raw or ":" not in raw:
            raise ValueError("BOT_TOKEN must be a valid Telegram token in '<id>:<secret>' format")
        return SecretStr(raw)

    @field_validator("log_level", mode="before")
    @classmethod
    def _normalize_log_level(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip().upper()
        return value

    @field_validator("admin_ids", mode="before")
    @classmethod
    def _parse_admin_ids(cls, value: object) -> tuple[int, ...]:
        if value is None or value == "":
            return ()
        if isinstance(value, int):
            return (value,)
        if isinstance(value, str):
            stripped = value.strip()
            if not stripped:
                return ()
            if stripped.startswith("["):
                parsed = json.loads(stripped)
                return tuple(int(item) for item in parsed)
            return tuple(int(part.strip()) for part in stripped.split(",") if part.strip())
        if isinstance(value, (list, tuple, set)):
            return tuple(int(item) for item in value)
        raise ValueError("ADMIN_IDS must be a comma-separated string or sequence of integers")

    @field_validator("webhook_url", mode="before")
    @classmethod
    def _empty_str_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @field_validator("webhook_secret", mode="before")
    @classmethod
    def _empty_secret_to_none(cls, value: object) -> object:
        if isinstance(value, str) and not value.strip():
            return None
        return value

    @model_validator(mode="after")
    def _validate_webhook_settings(self) -> Settings:
        if not self.webhook_path.startswith("/"):
            raise ValueError("WEBHOOK_PATH must start with '/'")
        if self.use_webhook:
            if not self.webhook_url:
                raise ValueError("WEBHOOK_URL is required when USE_WEBHOOK=true")
            if not self.webhook_url.startswith("https://"):
                raise ValueError("WEBHOOK_URL must use https://")
        return self

    @property
    def full_webhook_url(self) -> str:
        """Full webhook endpoint URL combining `webhook_url` and `webhook_path`."""
        if not self.webhook_url:
            raise ValueError("WEBHOOK_URL is not configured")
        return f"{self.webhook_url.rstrip('/')}{self.webhook_path}"

    def is_admin(self, user_id: int) -> bool:
        """Check whether a Telegram user ID is listed in `ADMIN_IDS`."""
        return user_id in self.admin_ids
