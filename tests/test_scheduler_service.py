"""Tests for real SchedulerService background execution and SchedulerStorage."""

from __future__ import annotations

import time
from datetime import datetime, timezone, timedelta
from types import SimpleNamespace
from unittest.mock import patch, MagicMock

import pytest
from fbmarketsuite.services.scheduler_service import SchedulerService
from fbmarketsuite.storage.campaign_storage import CampaignStorage
from fbmarketsuite.storage.scheduler_storage import SchedulerStorage
from fbmarketsuite.models.marketplace_account import MarketplaceAccount


@pytest.fixture(autouse=True)
def clean_scheduler_storage(tmp_path):
    from fbmarketsuite.services.scheduler_service import SCHEDULER_SERVICE
    from fbmarketsuite.storage.scheduler_lock import SchedulerProcessLock

    SchedulerProcessLock.default_lock_dir = tmp_path / "lock"
    SCHEDULER_SERVICE._process_lock = SchedulerProcessLock()
    SCHEDULER_SERVICE.stop()
    SCHEDULER_SERVICE._process_lock.release()
    SchedulerStorage.save_schedules([])
    yield
    SCHEDULER_SERVICE.stop()
    SCHEDULER_SERVICE._process_lock.release()
    SchedulerStorage.save_schedules([])
    SchedulerProcessLock.default_lock_dir = None


def test_scheduler_once_future():
    now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)
    future_date = (now + timedelta(days=2)).strftime("%Y-%m-%d")
    record = {
        "id": "s-once-fut",
        "name": "Future Run",
        "schedule_type": "once",
        "target_date": future_date,
        "target_time": "14:00",
        "timezone": "UTC",
        "enabled": True,
    }
    next_run = SchedulerStorage.compute_next_run(record, reference_time=now)
    assert f"{future_date}T14:00:00" in next_run


def test_scheduler_daily_and_weekly_recurrence():
    now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)  # Thursday (weekday=3)

    # Daily: target 08:00 (past today -> should schedule tomorrow)
    daily_past = {
        "id": "s-daily-1",
        "schedule_type": "daily",
        "target_time": "08:00",
        "timezone": "UTC",
        "enabled": True,
    }
    next_daily = SchedulerStorage.compute_next_run(daily_past, reference_time=now)
    assert "2026-08-21T08:00:00" in next_daily

    # Daily: target 15:00 (future today -> should schedule today)
    daily_fut = {
        "id": "s-daily-2",
        "schedule_type": "daily",
        "target_time": "15:00",
        "timezone": "UTC",
        "enabled": True,
    }
    next_daily_fut = SchedulerStorage.compute_next_run(daily_fut, reference_time=now)
    assert "2026-08-20T15:00:00" in next_daily_fut

    # Weekly: Thursday=3. Next Monday=0, Friday=4
    weekly_multi = {
        "id": "s-weekly-1",
        "schedule_type": "weekly",
        "target_time": "12:00",
        "weekdays": [0, 4],  # Monday, Friday
        "timezone": "UTC",
        "enabled": True,
    }
    next_weekly = SchedulerStorage.compute_next_run(weekly_multi, reference_time=now)
    # Thursday 10:00 -> Next is Friday Aug 21 (weekday 4)
    assert "2026-08-21T12:00:00" in next_weekly


def test_scheduler_timezone_conversion():
    # Thursday 10:00 UTC = 06:00 EDT (America/New_York is UTC-4 in August)
    now_utc = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)

    # Schedule at 08:00 in America/New_York (future today in NY -> 12:00 UTC today)
    ny_sched = {
        "id": "s-ny-1",
        "schedule_type": "daily",
        "target_time": "08:00",
        "timezone": "America/New_York",
        "enabled": True,
    }
    next_ny = SchedulerStorage.compute_next_run(ny_sched, reference_time=now_utc)
    assert "2026-08-20T12:00:00" in next_ny


def test_scheduler_service_executes_due_schedule_and_prevents_duplicate():
    service = SchedulerService(tick_interval_seconds=0.1)
    try:
        now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)

        # 1. Create a campaign
        camp_id = "camp-sched-test-1"
        CampaignStorage.save_campaign({
            "id": camp_id,
            "name": "Auto Post Campaign",
            "mode": "old_listings",
            "account_ids": ["acc-1"],
            "group_name": "Default",
            "enabled": True,
        })

        # 2. Create a due schedule
        due_time_str = "2026-08-20T09:00:00+00:00"
        sched_id = "sched-due-1"
        SchedulerStorage.save_schedule({
            "id": sched_id,
            "name": "Morning Due Run",
            "campaign_id": camp_id,
            "schedule_type": "daily",
            "target_time": "09:00",
            "enabled": True,
            "next_run": due_time_str,
        })

        # Mock automation controller start
        with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": False}), \
             patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.start", return_value={"running": True}) as start_mock:

            # First tick: Should execute the due schedule
            outcomes = service.tick(reference_time=now)
            assert len(outcomes) == 1
            assert outcomes[0]["status"] == "started"
            assert start_mock.call_count == 1

            # Check updated schedule in storage
            updated = SchedulerStorage.get_schedule(sched_id)
            assert updated is not None
            assert updated["last_result"] == "Started"
            assert updated["last_run"] != ""
            assert updated["last_occurrence_id"] == f"{sched_id}@{due_time_str}"
            assert updated["next_run"] != due_time_str  # Advanced to future next run

            # Second tick at the same time: Must NOT fire again (Idempotency)
            outcomes2 = service.tick(reference_time=now)
            assert len(outcomes2) == 0
            assert start_mock.call_count == 1  # Still exactly 1
    finally:
        service.stop()


def test_scheduler_once_due_executes_and_marks_completed():
    service = SchedulerService(tick_interval_seconds=0.1)
    try:
        now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)

        camp_id = "camp-once-1"
        CampaignStorage.save_campaign({
            "id": camp_id,
            "name": "One Time Campaign",
            "mode": "old_listings",
            "account_ids": ["acc-1"],
            "group_name": "Default",
            "enabled": True,
        })

        sched_id = "sched-once-due-1"
        SchedulerStorage.save_schedule({
            "id": sched_id,
            "name": "One Time Due",
            "campaign_id": camp_id,
            "schedule_type": "once",
            "target_date": "2026-08-20",
            "target_time": "09:00",
            "enabled": True,
            "next_run": "2026-08-20T09:00:00+00:00",
        })

        with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": False}), \
             patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.start", return_value={"running": True}) as start_mock:

            outcomes = service.tick(reference_time=now)
            assert len(outcomes) == 1
            assert outcomes[0]["status"] == "started"

            updated = SchedulerStorage.get_schedule(sched_id)
            assert updated is not None
            assert updated["enabled"] is False
            assert updated["next_run"] == "Completed"

            # Subsequent tick will ignore completed schedule
            outcomes2 = service.tick(reference_time=now + timedelta(hours=1))
            assert len(outcomes2) == 0
    finally:
        service.stop()


def test_scheduler_handles_missing_campaign_and_busy_conflict():
    service = SchedulerService(tick_interval_seconds=0.1)
    try:
        now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)

        # 1. Missing campaign
        sched_missing = "sched-missing-camp"
        SchedulerStorage.save_schedule({
            "id": sched_missing,
            "name": "Missing Campaign Sched",
            "campaign_id": "non-existent-camp-99",
            "schedule_type": "daily",
            "target_time": "09:00",
            "enabled": True,
            "next_run": "2026-08-20T09:00:00+00:00",
        })

        outcomes = service.tick(reference_time=now)
        assert any(o["id"] == sched_missing and o["status"] == "failed" for o in outcomes)

        rec = SchedulerStorage.get_schedule(sched_missing)
        assert rec is not None
        assert rec["enabled"] is False
        assert "missing" in rec["next_run"].lower()

        # 2. Automation controller busy: should defer without advancing next_run
        camp_id = "camp-busy-1"
        CampaignStorage.save_campaign({
            "id": camp_id,
            "name": "Busy Campaign",
            "mode": "old_listings",
            "account_ids": ["acc-1"],
            "group_name": "Default",
            "enabled": True,
        })

        sched_busy = "sched-busy-1"
        SchedulerStorage.save_schedule({
            "id": sched_busy,
            "name": "Busy Test Schedule",
            "campaign_id": camp_id,
            "schedule_type": "daily",
            "target_time": "09:00",
            "enabled": True,
            "next_run": "2026-08-20T09:00:00+00:00",
        })

        with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": True}):
            outcomes_busy = service.tick(reference_time=now)
            assert any(o["id"] == sched_busy and o["status"] == "deferred" for o in outcomes_busy)

            rec_busy = SchedulerStorage.get_schedule(sched_busy)
            assert rec_busy is not None
            assert rec_busy["last_result"] == "Deferred: Automation busy"
            assert rec_busy["next_run"] == "2026-08-20T09:00:00+00:00"  # Still due for retry!
    finally:
        service.stop()
