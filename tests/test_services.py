from __future__ import annotations

from datetime import UTC, datetime, timedelta

from bot.services import BotStatsService


def test_bot_stats_service_tracks_updates_users_and_feedback() -> None:
    started = datetime(2026, 1, 1, 12, 0, 0, tzinfo=UTC)
    service = BotStatsService(started_at=started)

    service.record_update(10)
    service.record_update(10)
    service.record_update(20)
    service.record_update(None)

    entry = service.add_feedback(user_id=10, topic="bug", text="  Minor typo  ")

    assert service.handled_updates == 4
    assert service.unique_users_count == 2
    assert entry.text == "Minor typo"
    assert len(service.feedback_entries) == 1

    later = started + timedelta(hours=1, minutes=2, seconds=5)
    assert service.uptime_seconds(now=later) == 3725

    summary = service.format_summary(now=later)
    assert "Uptime: 01:02:05" in summary
    assert "Updates handled: 4" in summary
    assert "Unique users: 2" in summary
    assert "Feedback saved: 1" in summary
