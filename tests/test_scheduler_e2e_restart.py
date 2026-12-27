"""End-to-End test proving scheduler persistence across full application/process restarts."""

from datetime import datetime, timezone, timedelta
from unittest.mock import patch, MagicMock

import pytest
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.scheduler_service import SchedulerService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.campaign_storage import CampaignStorage
from fbmarketsuite.storage.scheduler_storage import SchedulerStorage


@pytest.fixture(autouse=True)
def clean_storage(tmp_path):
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


def test_scheduler_full_e2e_restart_and_idempotency(tmp_path):
    now = datetime(2026, 8, 20, 10, 0, 0, tzinfo=timezone.utc)

    # 1. Setup account and campaign
    acc = MarketplaceAccount(id="acc-e2e-1", name="E2E Account", profile_dir="profile", status="Ready")
    AccountStorage.save_accounts([acc])

    camp_id = "camp-e2e-restart-1"
    CampaignStorage.save_campaign({
        "id": camp_id,
        "name": "E2E Recurring Campaign",
        "mode": "old_listings",
        "account_ids": ["acc-e2e-1"],
        "group_name": "Default",
        "enabled": True,
    })

    # 2. Setup due schedule
    due_iso = "2026-08-20T09:30:00+00:00"
    sched_id = "sched-e2e-restart-1"
    SchedulerStorage.save_schedule({
        "id": sched_id,
        "name": "E2E Daily Morning",
        "campaign_id": camp_id,
        "schedule_type": "daily",
        "target_time": "09:30",
        "timezone": "UTC",
        "enabled": True,
        "next_run": due_iso,
    })

    # 3. Instance 1: Starts, executes due schedule, advances next_run, persists, stops
    service_1 = SchedulerService(tick_interval_seconds=0.1)
    with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": False}), \
         patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.start", return_value={"running": True}) as start_mock_1:

        outcomes_1 = service_1.tick(reference_time=now)
        assert len(outcomes_1) == 1
        assert outcomes_1[0]["id"] == sched_id
        assert outcomes_1[0]["status"] == "started"
        assert start_mock_1.call_count == 1

    service_1.stop()

    # 4. Verify disk persistence after Instance 1 stop
    reloaded_schedules = SchedulerStorage.load_schedules()
    saved = next(s for s in reloaded_schedules if s["id"] == sched_id)
    assert saved["last_result"] == "Started"
    assert saved["last_occurrence_id"] == f"{sched_id}@{due_iso}"
    assert saved["next_run"] > due_iso  # Rolled over to tomorrow: 2026-08-21T09:30:00+00:00

    # 5. Instance 2 (Simulated App Restart): Starts, ticks at the same moment, must NOT repeat
    service_2 = SchedulerService(tick_interval_seconds=0.1)
    with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": False}), \
         patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.start", return_value={"running": True}) as start_mock_2:

        outcomes_2 = service_2.tick(reference_time=now)
        assert len(outcomes_2) == 0  # No duplicate execution!
        assert start_mock_2.call_count == 0

    service_2.stop()

    # 6. Advance clock to next day (due again): Instance 3 starts and executes the new cycle
    next_day_now = now + timedelta(days=1, minutes=1)
    service_3 = SchedulerService(tick_interval_seconds=0.1)
    with patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.snapshot", return_value={"running": False}), \
         patch("fbmarketsuite.services.scheduler_service.AUTOMATION_CONTROLLER.start", return_value={"running": True}) as start_mock_3:

        outcomes_3 = service_3.tick(reference_time=next_day_now)
        assert len(outcomes_3) == 1
        assert outcomes_3[0]["id"] == sched_id
        assert outcomes_3[0]["status"] == "started"
        assert start_mock_3.call_count == 1

    service_3.stop()
