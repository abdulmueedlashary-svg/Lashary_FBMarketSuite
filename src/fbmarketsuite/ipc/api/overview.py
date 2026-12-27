"""Desktop API operations for overview."""

from __future__ import annotations

from datetime import datetime
from typing import Any
from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.constants import APP_NAME, APP_VERSION
from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER
from fbmarketsuite.services.storage_maintenance import StorageReport
from fbmarketsuite.services.system_telemetry import SystemTelemetry
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.ipc.api.common import TERMINAL_SUCCESS, NON_TERMINAL, _published_count, _attention_count


class OverviewService:
    @staticmethod
    def _jobs() -> list[dict[str, Any]]:
        controller_state = AUTOMATION_CONTROLLER.snapshot()
        active_job_id = str(controller_state.get("job_id") or controller_state.get("runId") or "")
        is_running = bool(controller_state.get("running"))

        raw_jobs = [job for job in WorkspaceStorage.load_jobs() if isinstance(job, dict)]
        normalized_jobs: list[dict[str, Any]] = []
        for raw in raw_jobs:
            job = dict(raw)
            status = str(job.get("status") or "ready").casefold()
            # If a historical persisted job was stored as running/ready/queued/waiting,
            # but is not part of the active in-process controller, present it as "incomplete"
            # so historical jobs are never presented as actively running.
            if status in NON_TERMINAL:
                if not (is_running and str(job.get("id") or "") == active_job_id):
                    job["status"] = "incomplete"
                    msg = str(job.get("message") or "").strip()
                    if not msg or msg.lower().startswith("running"):
                        job["message"] = "Interrupted before completion."
            normalized_jobs.append(job)
        return normalized_jobs

    @staticmethod
    def _latest_terminal_jobs(jobs: list[dict[str, Any]]) -> list[dict[str, Any]]:
        latest: list[dict[str, Any]] = []
        seen_accounts: set[str] = set()
        for job in jobs:
            status = str(job.get("status") or "ready").casefold()
            if status in NON_TERMINAL:
                continue
            account_id = str(job.get("account_id") or f"job:{job.get('id', '')}")
            if account_id in seen_accounts:
                continue
            seen_accounts.add(account_id)
            latest.append(job)
        return latest

    @classmethod
    def dashboard(
        cls,
        _accounts: list[dict[str, Any]] | None = None,
        _raw_jobs: list[dict[str, Any]] | None = None,
    ) -> dict[str, Any]:
        accounts = _accounts if _accounts is not None else cls.accounts()
        jobs = _raw_jobs if _raw_jobs is not None else cls._jobs()
        terminal = [job for job in jobs if str(job.get("status") or "").casefold() not in NON_TERMINAL]
        latest_terminal = cls._latest_terminal_jobs(jobs)
        today = datetime.now().date().isoformat()
        published_total = sum(_published_count(job.get("details") or {}) for job in jobs)
        listings_today = sum(
            _published_count(job.get("details") or {})
            for job in jobs
            if str(job.get("updated_at") or job.get("created_at") or "").startswith(today)
        )
        running = [job for job in jobs if str(job.get("status") or "").casefold() == "running"]
        success_rate = (
            round(100 * sum(str(job.get("status") or "").casefold() in TERMINAL_SUCCESS for job in terminal) / len(terminal))
            if terminal
            else 0
        )
        attention = sum(_attention_count(job.get("details") or {}) for job in latest_terminal)
        controller_state = AUTOMATION_CONTROLLER.snapshot()
        storage = cls._get_storage_report()
        bandwidth = MarketplaceAutomationRunner.get_bandwidth_stats()
        return {
            "appName": APP_NAME,
            "version": APP_VERSION,
            "metrics": {
                "accountsReady": sum(bool(row.get("ready")) for row in accounts),
                "listingsToday": listings_today,
                "publishedTotal": published_total,
                "needsAttention": attention,
                "runningTasks": len(running),
                "successRate": success_rate,
            },
            # A job persisted as "running" after a computer restart is history,
            # not proof that this new Flutter process owns an active browser run.
            # Only the in-process controller may drive active-stage UI controls.
            "automation": controller_state,
            "storage": {
                "summary": StorageReport.display_size(storage.total_bytes),
                "bytes": storage.total_bytes,
            },
            "bandwidth": bandwidth,
            "system": SystemTelemetry.snapshot(),
            "updatedAt": datetime.now().astimezone().isoformat(),
        }
