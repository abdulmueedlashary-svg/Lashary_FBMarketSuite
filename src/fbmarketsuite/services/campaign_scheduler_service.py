"""24/7 Automated Campaign Scheduler Service for hands-free recurring automations."""

from __future__ import annotations

import threading
import time
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, List, Optional, Union
from uuid import uuid4

from fbmarketsuite.storage.local_storage import LocalStorage


class CampaignSchedulerService:
    """Manages scheduled background campaigns (Daily Post, Auto-Renew, Relist, Auto-Reply)."""

    FILE_NAME = "campaign_schedules.json"
    _lock = threading.Lock()
    _background_thread: Optional[threading.Thread] = None
    _running: bool = False
    _callback: Optional[Callable[[Dict[str, Any]], None]] = None

    @classmethod
    def _now_utc(cls) -> datetime:
        return datetime.now(timezone.utc)

    @classmethod
    def load_campaigns(cls) -> List[Dict[str, Any]]:
        """Load all scheduled campaigns from storage."""
        data = LocalStorage.load_json(cls.FILE_NAME)
        return list(data.get("campaigns", []))

    @classmethod
    def get_all_campaigns(cls) -> List[Dict[str, Any]]:
        """Load all scheduled campaigns (alias for IPC router compatibility)."""
        return cls.load_campaigns()

    @classmethod
    def save_campaign(cls, campaign: Dict[str, Any]) -> Dict[str, Any]:
        """Create or update a scheduled campaign."""
        with cls._lock:
            campaigns = cls.load_campaigns()
            cid = campaign.get("id") or f"camp_{uuid4().hex[:8]}"
            campaign["id"] = cid

            if not campaign.get("next_run"):
                campaign["next_run"] = cls.calculate_next_run(
                    interval_type=campaign.get("interval_type", "daily"),
                    daily_time=campaign.get("daily_time", "09:00"),
                    custom_hours=int(campaign.get("custom_hours", 4)),
                )

            existing = next((c for c in campaigns if c.get("id") == cid), None)
            if existing:
                campaigns = [campaign if c.get("id") == cid else c for c in campaigns]
            else:
                campaigns.append(campaign)

            LocalStorage.save_json(cls.FILE_NAME, {"campaigns": campaigns})
            return campaign

    @classmethod
    def delete_campaign(cls, campaign_id: str) -> bool:
        """Remove a campaign from schedule."""
        with cls._lock:
            campaigns = [c for c in cls.load_campaigns() if c.get("id") != campaign_id]
            return LocalStorage.save_json(cls.FILE_NAME, {"campaigns": campaigns})

    @classmethod
    def toggle_campaign(cls, campaign_id: str, enabled: bool) -> bool:
        """Enable or pause a campaign schedule."""
        with cls._lock:
            campaigns = cls.load_campaigns()
            for c in campaigns:
                if c.get("id") == campaign_id:
                    c["enabled"] = bool(enabled)
                    if enabled and not c.get("next_run"):
                        c["next_run"] = cls.calculate_next_run(
                            interval_type=c.get("interval_type", "daily"),
                            daily_time=c.get("daily_time", "09:00"),
                            custom_hours=int(c.get("custom_hours", 4)),
                        )
            return LocalStorage.save_json(cls.FILE_NAME, {"campaigns": campaigns})

    @classmethod
    def calculate_next_run(
        cls,
        interval_type: str = "daily",
        daily_time: str = "09:00",
        custom_hours: int = 4,
        from_dt: Optional[datetime] = None,
    ) -> str:
        """Calculate the next ISO 8601 execution timestamp."""
        now = from_dt or cls._now_utc()
        itype = str(interval_type).lower()

        if itype == "hourly":
            nxt = now + timedelta(hours=1)
        elif itype == "custom_hours":
            nxt = now + timedelta(hours=max(1, custom_hours))
        else:
            # Daily at fixed local/UTC time
            try:
                parts = str(daily_time).split(":")
                hour, minute = int(parts[0]), int(parts[1])
            except Exception:
                hour, minute = 9, 0

            candidate = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now:
                candidate += timedelta(days=1)
            nxt = candidate

        return nxt.isoformat()

    @classmethod
    def check_and_get_due_campaigns(cls, now_iso: Optional[str] = None) -> List[Dict[str, Any]]:
        """Identify campaigns that are enabled and reached their next_run timestamp."""
        with cls._lock:
            now_dt = datetime.fromisoformat(now_iso) if now_iso else cls._now_utc()
            campaigns = cls.load_campaigns()
            due: List[Dict[str, Any]] = []

            for c in campaigns:
                if not c.get("enabled", True):
                    continue
                next_run_str = c.get("next_run")
                if not next_run_str:
                    continue
                try:
                    next_run_dt = datetime.fromisoformat(next_run_str)
                    if next_run_dt.tzinfo is None:
                        next_run_dt = next_run_dt.replace(tzinfo=timezone.utc)
                    if now_dt >= next_run_dt:
                        due.append(c)
                except Exception:
                    continue

            return due

    @classmethod
    def mark_campaign_run(cls, campaign_id: str, success: bool = True) -> None:
        """Record run completion and update the next scheduled timestamp."""
        with cls._lock:
            campaigns = cls.load_campaigns()
            now = cls._now_utc()
            for c in campaigns:
                if c.get("id") == campaign_id:
                    c["last_run"] = now.isoformat()
                    c["last_status"] = "success" if success else "failed"
                    c["next_run"] = cls.calculate_next_run(
                        interval_type=c.get("interval_type", "daily"),
                        daily_time=c.get("daily_time", "09:00"),
                        custom_hours=int(c.get("custom_hours", 4)),
                        from_dt=now,
                    )
            LocalStorage.save_json(cls.FILE_NAME, {"campaigns": campaigns})

    @classmethod
    def start_background_scheduler(cls, callback: Callable[[Dict[str, Any]], None], poll_interval: float = 30.0) -> None:
        """Start 24/7 background scheduler daemon thread."""
        if cls._running:
            cls._callback = callback
            return

        cls._callback = callback
        cls._running = True

        def _worker_loop():
            while cls._running:
                try:
                    due_list = cls.check_and_get_due_campaigns()
                    for campaign in due_list:
                        if cls._callback:
                            cb = cls._callback
                            def _run_single(camp=campaign, callback=cb):
                                try:
                                    callback(camp)
                                    cls.mark_campaign_run(camp["id"], success=True)
                                except Exception:
                                    cls.mark_campaign_run(camp["id"], success=False)
                            threading.Thread(target=_run_single, daemon=True).start()
                except Exception:
                    pass
                time.sleep(poll_interval)

        cls._background_thread = threading.Thread(target=_worker_loop, daemon=True, name="LasharyCampaignScheduler")
        cls._background_thread.start()

    @classmethod
    def stop_background_scheduler(cls) -> None:
        """Stop background scheduler daemon."""
        cls._running = False
