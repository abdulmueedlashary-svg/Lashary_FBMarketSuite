"""Auto-Resume & Interruption Recovery Service.

Persists listing session state after every draft or publish action, enabling
1-click recovery from power loss, network outages, or application crashes.
"""

from __future__ import annotations

import logging
import threading
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fbmarketsuite.storage.local_storage import LocalStorage

logger = logging.getLogger(__name__)


class AutoResumeService:
    """Manages persistent listing checkpoints and interruption recovery."""

    ACTIVE_SESSION_FILE = "marketplace_active_session.json"
    SESSION_HISTORY_FILE = "marketplace_session_history.json"
    _lock = threading.Lock()

    @staticmethod
    def _now() -> str:
        return datetime.now(timezone.utc).isoformat()

    @classmethod
    def start_session(
        cls,
        automation_type: str,
        execution_mode: str,
        data_group_name: str,
        accounts: List[Dict[str, Any]],
        total_items: int,
        session_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Record the beginning of a multi-account / multi-item listing batch."""
        with cls._lock:
            sid = session_id or uuid4().hex
            session = {
                "session_id": sid,
                "status": "IN_PROGRESS",
                "automation_type": automation_type,
                "execution_mode": execution_mode,
                "data_group_name": data_group_name,
                "accounts": [
                    {
                        "id": str(acc.get("id") or acc.get("account_id") or ""),
                        "name": str(acc.get("name") or acc.get("username") or ""),
                    }
                    for acc in accounts
                ],
                "total_items": total_items,
                "completed_items": [],  # list of {account_id, item_index, title, status, draft_id, timestamp}
                "created_at": cls._now(),
                "updated_at": cls._now(),
            }
            LocalStorage.save_json(cls.ACTIVE_SESSION_FILE, session)
            return session

    @classmethod
    def record_item_success(
        cls,
        session_id: str,
        account_id: str,
        item_index: int,
        title: str,
        status: str = "PUBLISHED",
        draft_id: Optional[str] = None,
    ) -> None:
        """Atomically record progress for a single item."""
        with cls._lock:
            data = LocalStorage.load_json(cls.ACTIVE_SESSION_FILE)
            if not data or data.get("session_id") != session_id:
                return

            completed = data.get("completed_items", [])
            # Avoid duplicate records for the same account + index
            completed = [c for c in completed if not (c.get("account_id") == account_id and c.get("item_index") == item_index)]
            completed.append({
                "account_id": account_id,
                "item_index": item_index,
                "title": title,
                "status": status,
                "draft_id": draft_id or "",
                "timestamp": cls._now(),
            })

            data["completed_items"] = completed
            data["updated_at"] = cls._now()
            LocalStorage.save_json(cls.ACTIVE_SESSION_FILE, data)

    @classmethod
    def complete_session(cls, session_id: str) -> None:
        """Mark session as successfully completed and archive it."""
        with cls._lock:
            data = LocalStorage.load_json(cls.ACTIVE_SESSION_FILE)
            if not data or data.get("session_id") != session_id:
                return

            data["status"] = "COMPLETED"
            data["updated_at"] = cls._now()

            # Archive to history
            history = LocalStorage.load_json(cls.SESSION_HISTORY_FILE).get("history", [])
            history.append(data)
            # Keep last 50 sessions
            LocalStorage.save_json(cls.SESSION_HISTORY_FILE, {"history": history[-50:]})

            # Clear active session
            LocalStorage.save_json(cls.ACTIVE_SESSION_FILE, {})

    @classmethod
    def discard_active_session(cls) -> None:
        """Discard any active unfinished session."""
        with cls._lock:
            LocalStorage.save_json(cls.ACTIVE_SESSION_FILE, {})

    @classmethod
    def detect_interrupted_session(cls) -> Optional[Dict[str, Any]]:
        """Detect if an unfinished session exists from an earlier run."""
        with cls._lock:
            data = LocalStorage.load_json(cls.ACTIVE_SESSION_FILE)
            if not data or not isinstance(data, dict):
                return None

            if data.get("status") == "IN_PROGRESS" and data.get("session_id"):
                completed_count = len(data.get("completed_items", []))
                total = data.get("total_items", 0)
                # If there are items that were not yet completed
                if completed_count < total or total == 0:
                    return data
            return None

    @classmethod
    def get_remaining_work(cls, session: Dict[str, Any]) -> Dict[str, Any]:
        """Compute remaining items and accounts for an interrupted session."""
        completed_set = {
            (c.get("account_id"), c.get("item_index"))
            for c in session.get("completed_items", [])
        }
        total_items = int(session.get("total_items", 0))
        accounts = session.get("accounts", [])

        remaining_accounts = []
        for acc in accounts:
            acc_id = acc.get("id")
            # Count how many items this account completed
            acc_done = sum(1 for (a_id, _) in completed_set if a_id == acc_id)
            if acc_done < total_items:
                remaining_accounts.append({
                    **acc,
                    "completed_count": acc_done,
                    "remaining_count": max(0, total_items - acc_done),
                })

        return {
            "session_id": session.get("session_id"),
            "automation_type": session.get("automation_type"),
            "execution_mode": session.get("execution_mode"),
            "data_group_name": session.get("data_group_name"),
            "total_items": total_items,
            "completed_total": len(completed_set),
            "remaining_total": max(0, (total_items * len(accounts)) - len(completed_set)),
            "accounts": remaining_accounts,
            "completed_items": session.get("completed_items", []),
        }
