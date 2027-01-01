from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from bot.config import Settings
from bot.services.stats import BotStatsService


@dataclass(slots=True)
class ServiceContainer:
    """Application dependency container injected into Aiogram's `workflow_data`.

    Every key returned by `as_workflow_data()` can be requested directly as a
    handler or middleware parameter by name (no globals required).
    """

    settings: Settings
    stats: BotStatsService

    @classmethod
    def create(cls, settings: Settings) -> ServiceContainer:
        return cls(
            settings=settings,
            stats=BotStatsService(),
        )

    def as_workflow_data(self) -> dict[str, Any]:
        return {
            "settings": self.settings,
            "stats": self.stats,
            "services": self,
        }
