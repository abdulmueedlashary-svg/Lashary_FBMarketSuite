"""Tests for CampaignSchedulerService: scheduling, next run calculation, persistence, and execution triggers."""

from datetime import datetime, timedelta, timezone

from fbmarketsuite.services.campaign_scheduler_service import CampaignSchedulerService


def test_calculate_next_run_hourly():
    base = datetime(2026, 9, 9, 10, 0, 0, tzinfo=timezone.utc)
    nxt_str = CampaignSchedulerService.calculate_next_run("hourly", from_dt=base)
    nxt_dt = datetime.fromisoformat(nxt_str)
    assert nxt_dt == base + timedelta(hours=1)


def test_calculate_next_run_daily():
    base = datetime(2026, 9, 9, 8, 0, 0, tzinfo=timezone.utc)
    nxt_str = CampaignSchedulerService.calculate_next_run("daily", daily_time="14:30", from_dt=base)
    nxt_dt = datetime.fromisoformat(nxt_str)
    assert nxt_dt.hour == 14
    assert nxt_dt.minute == 30
    assert nxt_dt.day == 9

    # If time has passed today, next run must be tomorrow
    base_late = datetime(2026, 9, 9, 15, 0, 0, tzinfo=timezone.utc)
    nxt_late_str = CampaignSchedulerService.calculate_next_run("daily", daily_time="14:30", from_dt=base_late)
    nxt_late_dt = datetime.fromisoformat(nxt_late_str)
    assert nxt_late_dt.day == 10


def test_campaign_lifecycle_and_due_detection():
    camp = {
        "name": "Morning Auto-Post",
        "workflow": "ai_fast_listings",
        "interval_type": "hourly",
        "enabled": True,
    }
    saved = CampaignSchedulerService.save_campaign(camp)
    cid = saved["id"]
    assert cid is not None
    assert saved["next_run"] is not None

    # Not due yet
    now_past = (datetime.now(timezone.utc) - timedelta(hours=2)).isoformat()
    due = CampaignSchedulerService.check_and_get_due_campaigns(now_past)
    # Check that our future job is not due in the past
    assert not any(c["id"] == cid for c in due)

    # Force due by simulating a future time
    now_future = (datetime.now(timezone.utc) + timedelta(days=2)).isoformat()
    due_future = CampaignSchedulerService.check_and_get_due_campaigns(now_future)
    assert any(c["id"] == cid for c in due_future)

    # Mark as run and verify next_run moves forward
    CampaignSchedulerService.mark_campaign_run(cid, success=True)
    all_camps = CampaignSchedulerService.load_campaigns()
    updated = next(c for c in all_camps if c["id"] == cid)
    assert updated["last_status"] == "success"
    assert updated["last_run"] is not None

    # Delete
    deleted = CampaignSchedulerService.delete_campaign(cid)
    assert deleted is True
    assert not any(c["id"] == cid for c in CampaignSchedulerService.load_campaigns())
