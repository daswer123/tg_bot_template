from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime


@dataclass(frozen=True, slots=True)
class FeedbackEntry:
    """Single feedback item submitted through the FSM flow."""

    user_id: int
    topic: str
    text: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))


class BotStatsService:
    """Lightweight in-memory service for runtime stats and feedback entries.

    Replace or extend this service with your database/Redis client while keeping
    the exact same dependency-injection pattern via Dispatcher `workflow_data`.
    """

    def __init__(self, *, started_at: datetime | None = None) -> None:
        self._started_at: datetime = started_at or datetime.now(UTC)
        self._handled_updates: int = 0
        self._unique_users: set[int] = set()
        self._feedback: list[FeedbackEntry] = []

    def record_update(self, user_id: int | None) -> None:
        """Record an incoming update and track unique user IDs."""
        self._handled_updates += 1
        if user_id is not None:
            self._unique_users.add(user_id)

    def add_feedback(self, *, user_id: int, topic: str, text: str) -> FeedbackEntry:
        """Persist a feedback item and return the created entry."""
        entry = FeedbackEntry(user_id=user_id, topic=topic, text=text.strip())
        self._feedback.append(entry)
        return entry

    @property
    def handled_updates(self) -> int:
        return self._handled_updates

    @property
    def unique_users_count(self) -> int:
        return len(self._unique_users)

    @property
    def feedback_entries(self) -> tuple[FeedbackEntry, ...]:
        return tuple(self._feedback)

    def uptime_seconds(self, *, now: datetime | None = None) -> int:
        current = now or datetime.now(UTC)
        delta = current - self._started_at
        return max(0, int(delta.total_seconds()))

    def format_summary(self, *, now: datetime | None = None) -> str:
        """Render a concise human-readable stats summary."""
        uptime = self.uptime_seconds(now=now)
        hours, remainder = divmod(uptime, 3600)
        minutes, seconds = divmod(remainder, 60)
        return (
            f"Uptime: {hours:02d}:{minutes:02d}:{seconds:02d}\n"
            f"Updates handled: {self.handled_updates}\n"
            f"Unique users: {self.unique_users_count}\n"
            f"Feedback saved: {len(self._feedback)}"
        )
