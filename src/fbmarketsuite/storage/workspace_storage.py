"""Local persistence for listing drafts and job history."""

import threading
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.utils.sanitizer import redact_sensitive_text


class WorkspaceStorage:
    DRAFTS_FILE = "listing_drafts.json"
    JOBS_FILE = "job_history.json"
    FB_DRAFTS_FILE = "facebook_drafts.json"
    ACCOUNT_RESTRICTIONS_FILE = "marketplace_account_restrictions.json"
    RUN_STATES_FILE = "marketplace_run_states.json"
    _lock = threading.Lock()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @classmethod
    def load_drafts(cls) -> list[dict[str, Any]]:
        return list(LocalStorage.load_json(cls.DRAFTS_FILE).get("drafts", []))

    @classmethod
    def save_draft(cls, listing_type: str, payload: dict[str, Any], draft_id: str = "") -> dict[str, Any]:
        drafts = cls.load_drafts()
        identifier = draft_id or uuid4().hex
        existing = next((item for item in drafts if item.get("id") == identifier), None)
        draft = {
            "id": identifier,
            "listing_type": listing_type,
            "payload": payload,
            "updated_at": cls._now(),
            "created_at": existing.get("created_at") if existing else cls._now(),
        }
        drafts = [item for item in drafts if item.get("id") != identifier]
        drafts.insert(0, draft)
        LocalStorage.save_json(cls.DRAFTS_FILE, {"drafts": drafts})
        return draft

    @classmethod
    def delete_draft(cls, draft_id: str) -> bool:
        drafts = [item for item in cls.load_drafts() if item.get("id") != draft_id]
        return LocalStorage.save_json(cls.DRAFTS_FILE, {"drafts": drafts})

    @classmethod
    def load_jobs(cls) -> list[dict[str, Any]]:
        return list(LocalStorage.load_json(cls.JOBS_FILE).get("jobs", []))

    @classmethod
    def add_job(
        cls,
        job_type: str,
        account_id: str,
        draft_id: str,
        message: str,
        assignment: str = "",
        facebook_draft_id: str = "",
        facebook_draft_url: str = "",
    ) -> dict[str, Any]:
        with cls._lock:
            jobs = cls.load_jobs()
            assigned_group = assignment or draft_id
            job = {
                "id": uuid4().hex,
                "job_type": job_type,
                "account_id": account_id,
                "assignment": assigned_group,
                "draft_id": assigned_group,  # Legacy backwards compatibility
                "facebook_draft_id": facebook_draft_id,
                "facebook_draft_url": facebook_draft_url,
                "status": "ready",
                "message": message,
                "created_at": cls._now(),
            }
            jobs.insert(0, job)
            LocalStorage.save_json(cls.JOBS_FILE, {"jobs": jobs[:200]})
            return job

    @classmethod
    def update_job(cls, job_id: str, status: str, message: str = "", **extra) -> bool:
        with cls._lock:
            jobs = cls.load_jobs()
            updated = False
            for job in jobs:
                if job.get("id") != job_id:
                    continue
                job["status"] = status
                if message:
                    job["message"] = message
                job.update(extra)
                job["updated_at"] = cls._now()
                updated = True
                break
            return updated and LocalStorage.save_json(cls.JOBS_FILE, {"jobs": jobs[:200]})

    @classmethod
    def load_facebook_drafts(cls) -> list[dict[str, Any]]:
        return list(LocalStorage.load_json(cls.FB_DRAFTS_FILE).get("facebook_drafts", []))

    @classmethod
    def save_facebook_draft_record(
        cls,
        batch_id: str,
        account_id: str,
        product_index: int,
        product_title: str,
        facebook_draft_id: str,
        facebook_draft_url: str,
        status: str = "DRAFT_CREATED",
        payload: dict[str, Any] | None = None,
        retry_count: int = 0,
        record_id: str = "",
    ) -> dict[str, Any]:
        with cls._lock:
            records = cls.load_facebook_drafts()
            identifier = record_id or uuid4().hex
            existing = next((item for item in records if item.get("id") == identifier), None)
            now = cls._now()
            record = {
                "id": identifier,
                "batch_id": batch_id,
                "account_id": account_id,
                "product_index": product_index,
                "product_title": product_title,
                "facebook_draft_id": facebook_draft_id,
                "facebook_draft_url": facebook_draft_url,
                "status": status,
                "created_at": existing.get("created_at") if existing else now,
                "updated_at": now,
                "retry_count": retry_count,
                "failure_reason": "",
                "state_history": [
                    *(list(existing.get("state_history", [])) if existing else []),
                    {"state": status, "at": now, "reason": ""},
                ],
                "payload": payload or {},
            }
            records = [item for item in records if item.get("id") != identifier]
            records.insert(0, record)
            LocalStorage.save_json(cls.FB_DRAFTS_FILE, {"facebook_drafts": records[:400]})
            return record

    @classmethod
    def update_facebook_draft_status(cls, record_id: str, status: str, message: str = "", **extra) -> bool:
        with cls._lock:
            records = cls.load_facebook_drafts()
            updated = False
            for rec in records:
                if rec.get("id") != record_id:
                    continue
                rec["status"] = status
                transition_time = cls._now()
                if message:
                    rec["message"] = message
                    if status.endswith("FAILED") or status in {
                        "DRAFT_MISMATCH", "DRAFT_SAVED_ID_UNRESOLVED", "PHASE1_CANCELLED",
                        "PUBLISH_UNCERTAIN", "RATE_LIMITED", "LOGIN_REQUIRED",
                    }:
                        rec["failure_reason"] = message
                rec.update(extra)
                rec.setdefault("state_history", []).append(
                    {"state": status, "at": transition_time, "reason": message}
                )
                rec["updated_at"] = transition_time
                updated = True
                if status in ("READY_TO_PUBLISH", "PUBLISHED"):
                    try:
                        from fbmarketsuite.services.auto_resume_service import AutoResumeService
                        AutoResumeService.record_item_success(
                            session_id=str(rec.get("batch_id") or ""),
                            account_id=str(rec.get("account_id") or ""),
                            item_index=int(rec.get("product_index") or 0),
                            title=str(rec.get("product_title") or ""),
                            status=status,
                            draft_id=str(rec.get("id") or ""),
                        )
                    except Exception:
                        pass
                break
            return updated and LocalStorage.save_json(cls.FB_DRAFTS_FILE, {"facebook_drafts": records[:400]})

    @classmethod
    def load_account_restrictions(cls) -> list[dict[str, Any]]:
        return list(
            LocalStorage.load_json(cls.ACCOUNT_RESTRICTIONS_FILE).get(
                "account_restrictions", []
            )
        )

    @classmethod
    def save_account_restriction(
        cls,
        account_id: str,
        *,
        blocked_operation: str,
        reason: str,
        facebook_message: str,
        run_id: str,
        requested_count: int,
        completed_drafts: int,
        remaining_items: list[int],
        retry_after: str = "",
        reset_at: str = "UNKNOWN",
    ) -> dict[str, Any]:
        """Persist a platform restriction without storing session material."""
        with cls._lock:
            restrictions = cls.load_account_restrictions()
            now = cls._now()
            record = {
                "account_id": str(account_id or ""),
                "blocked_operation": str(blocked_operation or ""),
                "reason": str(reason or ""),
                "detected_at": now,
                "facebook_message": redact_sensitive_text(str(facebook_message or ""))[:500],
                "retry_after": str(retry_after or ""),
                "reset_at": str(reset_at or "UNKNOWN"),
                "run_id": str(run_id or ""),
                "requested_count": max(0, int(requested_count or 0)),
                "completed_drafts": max(0, int(completed_drafts or 0)),
                "remaining_items": [int(value) for value in remaining_items],
                "active": True,
                "updated_at": now,
            }
            restrictions = [
                item
                for item in restrictions
                if not (
                    str(item.get("account_id") or "") == record["account_id"]
                    and str(item.get("blocked_operation") or "")
                    == record["blocked_operation"]
                )
            ]
            restrictions.insert(0, record)
            LocalStorage.save_json(
                cls.ACCOUNT_RESTRICTIONS_FILE,
                {"account_restrictions": restrictions[:200]},
            )
            return record

    @staticmethod
    def _restriction_has_expired(record: dict[str, Any], now: datetime) -> bool:
        raw = str(record.get("reset_at") or "UNKNOWN").strip()
        try:
            reset = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return False  # Unknown or invalid times must keep the restriction active.
        if reset.tzinfo is None:
            reset = reset.replace(tzinfo=timezone.utc)
        return reset <= now

    @classmethod
    def active_account_restriction_ids(cls, blocked_operation: str) -> set[str]:
        """Read restriction status for an entire UI snapshot in one pass."""
        now = datetime.now(timezone.utc)
        seen: set[str] = set()
        blocked: set[str] = set()
        for record in cls.load_account_restrictions():
            if not isinstance(record, dict) or not record.get("active", True):
                continue
            if str(record.get("blocked_operation") or "") != blocked_operation:
                continue
            account_id = str(record.get("account_id") or "")
            if account_id in seen:
                continue
            seen.add(account_id)
            if not cls._restriction_has_expired(record, now):
                blocked.add(account_id)
        return blocked

    @classmethod
    def get_active_account_restriction(
        cls, account_id: str, blocked_operation: str
    ) -> dict[str, Any] | None:
        """Return an active restriction, expiring only an explicit reset time."""
        restrictions = cls.load_account_restrictions()
        target = next(
            (
                item
                for item in restrictions
                if bool(item.get("active", True))
                and str(item.get("account_id") or "") == str(account_id or "")
                and str(item.get("blocked_operation") or "")
                == str(blocked_operation or "")
            ),
            None,
        )
        if not target:
            return None
        if not cls._restriction_has_expired(target, datetime.now(timezone.utc)):
            return dict(target)
        cls.clear_account_restriction(account_id, blocked_operation, "reset time expired")
        return None

    @classmethod
    def clear_account_restriction(
        cls, account_id: str, blocked_operation: str, reason: str = "manually cleared"
    ) -> bool:
        """Explicitly clear a persisted restriction for a controlled later run."""
        with cls._lock:
            restrictions = cls.load_account_restrictions()
            changed = False
            for item in restrictions:
                if (
                    str(item.get("account_id") or "") == str(account_id or "")
                    and str(item.get("blocked_operation") or "")
                    == str(blocked_operation or "")
                    and bool(item.get("active", True))
                ):
                    item["active"] = False
                    item["cleared_at"] = cls._now()
                    item["clear_reason"] = redact_sensitive_text(str(reason or ""))[:300]
                    item["updated_at"] = cls._now()
                    changed = True
            return changed and LocalStorage.save_json(
                cls.ACCOUNT_RESTRICTIONS_FILE,
                {"account_restrictions": restrictions[:200]},
            )

    @classmethod
    def load_run_states(cls) -> list[dict[str, Any]]:
        return list(LocalStorage.load_json(cls.RUN_STATES_FILE).get("run_states", []))

    @classmethod
    def save_run_state(cls, state: dict[str, Any]) -> dict[str, Any]:
        """Upsert restart-safe phase/counter state for one automation run."""
        with cls._lock:
            states = cls.load_run_states()
            record = dict(state or {})
            record["run_id"] = str(record.get("run_id") or uuid4().hex)
            record["updated_at"] = cls._now()
            existing = next(
                (item for item in states if item.get("run_id") == record["run_id"]),
                None,
            )
            record["created_at"] = (
                existing.get("created_at") if existing else cls._now()
            )
            states = [
                item for item in states if item.get("run_id") != record["run_id"]
            ]
            states.insert(0, record)
            LocalStorage.save_json(cls.RUN_STATES_FILE, {"run_states": states[:200]})
            return record

    @classmethod
    def find_resumable_run(
        cls,
        *,
        account_id: str,
        automation_key: str,
        data_group_name: str,
        payload_signature: str,
    ) -> dict[str, Any] | None:
        return next(
            (
                dict(item)
                for item in cls.load_run_states()
                if str(item.get("account_id") or "") == str(account_id or "")
                and str(item.get("automation_key") or "") == str(automation_key or "")
                and str(item.get("data_group_name") or "") == str(data_group_name or "")
                and str(item.get("payload_signature") or "") == str(payload_signature or "")
                and str(item.get("phase") or "") == "CREATE_DRAFTS_BLOCKED"
            ),
            None,
        )
