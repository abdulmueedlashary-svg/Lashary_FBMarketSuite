"""Real background execution engine for automation schedules."""

from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None  # type: ignore[assignment, misc]

from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER, CommandError
from fbmarketsuite.storage.campaign_storage import CampaignStorage
from fbmarketsuite.storage.scheduler_storage import SchedulerStorage
from fbmarketsuite.storage.scheduler_lock import SchedulerProcessLock

logger = logging.getLogger(__name__)


class SchedulerService:
    def __init__(
        self,
        tick_interval_seconds: float = 5.0,
        process_lock: SchedulerProcessLock | None = None,
    ) -> None:
        self.tick_interval_seconds = tick_interval_seconds
        self._lock = threading.Lock()
        self._stop_event = threading.Event()
        self._thread: threading.Thread | None = None
        self._running = False
        self._executed_occurrences: set[str] = set()
        self._process_lock = process_lock if process_lock is not None else SchedulerProcessLock()

    def is_running(self) -> bool:
        with self._lock:
            return self._running

    @property
    def has_process_lock(self) -> bool:
        return self._process_lock.is_locked

    def start(self) -> None:
        with self._lock:
            if self._running:
                return
            self._stop_event.clear()
            self._running = True
            self._thread = threading.Thread(
                target=self._run_loop,
                name="SchedulerExecutionThread",
                daemon=True,
            )
            self._thread.start()
            logger.info("Scheduler execution service started.")

    def stop(self, timeout: float = 3.0) -> None:
        with self._lock:
            self._stop_event.set()
            self._running = False
            thread = self._thread
            self._thread = None
        if thread and thread.is_alive():
            thread.join(timeout=timeout)
        self._process_lock.release()
        logger.info("Scheduler execution service stopped.")

    def _run_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self.tick()
            except Exception as exc:
                logger.error(f"Scheduler tick unexpected error: {exc}", exc_info=True)
            self._stop_event.wait(timeout=self.tick_interval_seconds)

    def tick(self, reference_time: datetime | None = None) -> list[dict[str, Any]]:
        """
        Evaluates all stored schedules against reference_time (defaults to utcnow).
        Returns a list of action outcome dictionaries.
        """
        if not self._process_lock.is_locked:
            if not self._process_lock.acquire():
                logger.debug("SchedulerProcessLock held by another process. Skipping tick in standby mode.")
                return []

        now = reference_time or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)

        outcomes: list[dict[str, Any]] = []
        schedules = SchedulerStorage.load_schedules()

        for schedule in schedules:
            if not schedule.get("enabled", True):
                continue

            sid = str(schedule.get("id", ""))
            schedule_type = str(schedule.get("schedule_type") or schedule.get("scheduleType") or "daily").casefold()
            next_run_str = str(schedule.get("next_run") or "")

            # If next_run is uncomputed or stale, recompute it
            if not next_run_str or next_run_str in {"Configured", "Not set"}:
                next_run_str = SchedulerStorage.compute_next_run(schedule, reference_time=now)
                schedule["next_run"] = next_run_str
                SchedulerStorage.save_schedule(schedule)

            if next_run_str in {"Disabled", "Completed", "Past"}:
                continue

            is_due = False
            due_dt: datetime | None = None
            try:
                due_dt = datetime.fromisoformat(next_run_str.replace("Z", "+00:00"))
                if due_dt.tzinfo is None:
                    due_dt = due_dt.replace(tzinfo=timezone.utc)
                if due_dt <= now:
                    is_due = True
            except Exception:
                if next_run_str == "Due":
                    is_due = True

            if not is_due:
                continue

            occurrence_id = f"{sid}@{next_run_str}"
            if occurrence_id in self._executed_occurrences or str(schedule.get("last_occurrence_id")) == occurrence_id:
                # Already processed this exact cycle occurrence
                continue

            outcome = self._execute_schedule(schedule, occurrence_id, now)
            outcomes.append(outcome)

        return outcomes

    def _execute_schedule(
        self, schedule: dict[str, Any], occurrence_id: str, now: datetime
    ) -> dict[str, Any]:
        sid = str(schedule.get("id", ""))
        campaign_id = str(schedule.get("campaign_id") or schedule.get("campaignId") or "").strip()
        now_iso = now.isoformat()

        campaign = CampaignStorage.get_campaign(campaign_id) if campaign_id else None
        if not campaign:
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Failed: Campaign not found"
            schedule["last_error"] = f"Linked campaign '{campaign_id}' does not exist"
            schedule["enabled"] = False
            schedule["next_run"] = "Error: Campaign missing"
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "failed", "error": "Campaign not found"}

        if not campaign.get("enabled", True):
            # Campaign disabled: skip and advance next run
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Skipped: Campaign disabled"
            schedule["last_occurrence_id"] = occurrence_id
            self._executed_occurrences.add(occurrence_id)
            schedule["next_run"] = SchedulerStorage.compute_next_run(schedule, reference_time=now)
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "skipped", "reason": "Campaign disabled"}

        account_ids = list(campaign.get("account_ids") or [])
        if not account_ids:
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Failed: No accounts assigned"
            schedule["last_error"] = "Campaign has no assigned accounts"
            schedule["last_occurrence_id"] = occurrence_id
            self._executed_occurrences.add(occurrence_id)
            schedule["next_run"] = SchedulerStorage.compute_next_run(schedule, reference_time=now)
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "failed", "error": "No accounts assigned"}

        allowed, license_err = AUTOMATION_CONTROLLER._check_entitlement()
        if not allowed:
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Blocked: License required"
            schedule["last_error"] = license_err or "Active subscription required."
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "blocked", "error": schedule["last_error"]}

        # Check if automation controller is already running a job
        controller_state = AUTOMATION_CONTROLLER.snapshot()
        if controller_state.get("running"):
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Deferred: Automation busy"
            schedule["last_error"] = "Automation coordinator is currently running another job"
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "deferred", "reason": "Automation busy"}

        # Construct and launch command
        command = {
            "accountIds": account_ids,
            "listingGroup": campaign.get("group_name", "Default"),
            "automationKey": campaign.get("mode", "old_listings"),
            "executionMode": "DRAFT_PUBLISH",
            "publishStrategy": "batch",
            "confirmPublish": True,
            "requestId": f"sched-{sid[:8]}-{uuid4().hex[:6]}",
        }

        try:
            state = AUTOMATION_CONTROLLER.start(command)
            schedule["last_run"] = now_iso
            schedule["last_result"] = "Started"
            schedule["last_error"] = ""
            schedule["last_occurrence_id"] = occurrence_id
            self._executed_occurrences.add(occurrence_id)

            schedule_type = str(schedule.get("schedule_type") or schedule.get("scheduleType") or "daily").casefold()
            if schedule_type == "once":
                schedule["enabled"] = False
                schedule["next_run"] = "Completed"
            else:
                schedule["next_run"] = SchedulerStorage.compute_next_run(schedule, reference_time=now)

            SchedulerStorage.save_schedule(schedule)

            campaign["status"] = "Running"
            campaign["last_run"] = now_iso
            CampaignStorage.save_campaign(campaign)

            return {"id": sid, "status": "started", "state": state}
        except CommandError as cmd_err:
            schedule["last_run"] = now_iso
            schedule["last_result"] = f"Failed: {cmd_err}"
            schedule["last_error"] = str(cmd_err)
            schedule["last_occurrence_id"] = occurrence_id
            self._executed_occurrences.add(occurrence_id)
            schedule["next_run"] = SchedulerStorage.compute_next_run(schedule, reference_time=now)
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "failed", "error": str(cmd_err)}
        except Exception as exc:
            schedule["last_run"] = now_iso
            schedule["last_result"] = f"Error: {exc}"
            schedule["last_error"] = str(exc)
            SchedulerStorage.save_schedule(schedule)
            return {"id": sid, "status": "error", "error": str(exc)}


SCHEDULER_SERVICE = SchedulerService()
