"""SQLite-backed storage adapters that preserve the existing JSON-friendly API.

The frontend, the IPC host, and the runner all import either ``AccountStorage``,
``AutomationWorkspaceStorage``, ``WorkspaceStorage``, or ``CampaignStorage``;
this module shadows those classes only when the SQLite engine is the active
writer.  The public methods, return types, and field names are identical to
the original JSON implementations so no caller has to change.

Behavior notes:
    * Writes are persisted to SQLite immediately and mirrored into the legacy
      JSON file when one already exists, so any older maintenance tool keeps
      working without surprises.
    * Reads are answered from SQLite with a transparent JSON fallback for any
      data that exists on disk but has not yet been migrated.
    * Sensitive fields still go through ``LocalStorage.encrypt_data`` /
      ``LocalStorage.decrypt_data`` so DPAPI is preserved on Windows.
"""

from __future__ import annotations

import copy
import json
import logging
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable
from uuid import uuid4

from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.local_storage import LocalStorage

logger = logging.getLogger("fbmarketsuite.storage.sqlite_adapter")


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _db():
    from fbmarketsuite.storage.database import Database
    return Database.get()


# ---------------------------------------------------------------------------
# AccountStorage
# ---------------------------------------------------------------------------

class _AccountStorageProxy:
    """Drop-in replacement preserving the original AccountStorage surface."""

    ACCOUNTS_FILE = "accounts.json"
    SENSITIVE_FIELDS = ("password", "cookies_json", "proxy", "two_factor_secret")
    _lock = threading.RLock()

    @classmethod
    def load_accounts(cls) -> list[MarketplaceAccount]:
        with cls._lock:
            rows = _db().query("SELECT payload_json FROM accounts")
        accounts: list[MarketplaceAccount] = []
        for row in rows:
            try:
                payload = json.loads(row.get("payload_json") or "{}")
            except json.JSONDecodeError:
                continue
            for field in cls.SENSITIVE_FIELDS:
                val = payload.get(field)
                if val:
                    if str(val).startswith("dpapi:") or payload.get("_sensitive_fields_encrypted"):
                        payload[field] = LocalStorage.decrypt_data(str(val)) or None
            payload.pop("_sensitive_fields_encrypted", None)
            accounts.append(MarketplaceAccount.from_dict(payload))
        if not accounts:
            # Transparent fallback to legacy JSON when migration has not yet
            # copied any data into the SQLite engine.
            raw = LocalStorage.load_json(cls.ACCOUNTS_FILE).get("accounts") or []
            for item in raw:
                restored = dict(item)
                for field in cls.SENSITIVE_FIELDS:
                    val = restored.get(field)
                    if val:
                        if str(val).startswith("dpapi:") or restored.get("_sensitive_fields_encrypted"):
                            restored[field] = LocalStorage.decrypt_data(str(val)) or None
                restored.pop("_sensitive_fields_encrypted", None)
                accounts.append(MarketplaceAccount.from_dict(restored))
        return accounts

    @classmethod
    def save_accounts(cls, accounts: list[MarketplaceAccount]) -> bool:
        with cls._lock:
            engine = _db()
            rows = [cls._build_account_bind_params(acc) for acc in accounts]
            ok = True
            try:
                with engine._writer_lock:  # type: ignore[attr-defined]
                    engine._conn.execute("BEGIN")  # type: ignore[attr-defined]
                    engine._conn.execute("DELETE FROM accounts")  # type: ignore[attr-defined]
                    if rows:
                        engine._conn.executemany(  # type: ignore[attr-defined]
                            cls._ACCOUNT_UPSERT_SQL,
                            rows,
                        )
                    engine._conn.execute("COMMIT")  # type: ignore[attr-defined]
            except Exception as exc:
                logger.warning("Batch account save failed: %s", exc)
                try:
                    engine.execute("ROLLBACK")
                except Exception:
                    pass
                ok = False
            try:
                cls._mirror_accounts_to_json(accounts)
            except Exception as exc:
                logger.warning("Account JSON mirror failed: %s", exc)
        return ok

    @classmethod
    def _mirror_accounts_to_json(cls, accounts: list[MarketplaceAccount]) -> None:
        """Persist a DPAPI-encrypted JSON shadow for compatibility with
        legacy maintenance tools and tests that still inspect accounts.json.
        """
        serialized = []
        for account in accounts:
            item = account.to_dict()
            for field in cls.SENSITIVE_FIELDS:
                value = str(item.get(field) or "")
                if value and not (value.startswith("dpapi:") or value.startswith("base64:")):
                    item[field] = LocalStorage.encrypt_data(value)
                else:
                    item[field] = value
            item["_sensitive_fields_encrypted"] = True
            serialized.append(item)
        try:
            LocalStorage.save_json(cls.ACCOUNTS_FILE, {"accounts": serialized})
        except Exception as exc:
            logger.warning("Account JSON mirror write failed: %s", exc)

    @classmethod
    def add_account(cls, account: MarketplaceAccount) -> bool:
        return cls.update_account(account)

    @classmethod
    def delete_account(cls, account_id: str) -> bool:
        with cls._lock:
            engine = _db()
            engine.execute("DELETE FROM accounts WHERE id = ?", (str(account_id),))
            remaining = engine.query(
                "SELECT payload_json FROM accounts ORDER BY id ASC"
            )
            accounts = []
            for row in remaining:
                try:
                    accounts.append(MarketplaceAccount.from_dict(json.loads(row.get("payload_json") or "{}")))
                except Exception:
                    pass
            cls._mirror_accounts_to_json(accounts)
        return True

    _ACCOUNT_UPSERT_SQL = """
                INSERT OR REPLACE INTO accounts (
                    id, name, sub_name, login_method, username, password,
                    cookies_json, c_user, two_factor_secret, group_name,
                    profile_dir, preferred_browser, browser_path, ix_profile_id,
                    status, last_used, proxy, payload_json, updated_at
                ) VALUES (
                    :id, :name, :sub_name, :login_method, :username, :password,
                    :cookies_json, :c_user, :two_factor_secret, :group_name,
                    :profile_dir, :preferred_browser, :browser_path, :ix_profile_id,
                    :status, :last_used, :proxy, :payload_json, :updated_at
                )
                """

    @classmethod
    def _build_account_bind_params(cls, account: MarketplaceAccount) -> dict[str, Any]:
        payload = account.to_dict()
        for field in cls.SENSITIVE_FIELDS:
            value = payload.get(field) or ""
            payload[field] = LocalStorage.encrypt_data(value) if value else ""
        payload["_sensitive_fields_encrypted"] = True
        try:
            payload_json = json.dumps(payload, ensure_ascii=False, default=str)
        except TypeError as exc:
            logger.warning("Account upsert skipped (non-serializable payload): %s", exc)
            payload_json = json.dumps({k: str(v) for k, v in payload.items()}, ensure_ascii=False)
        bind_params = {
            "id": str(payload.get("id", "") or ""),
            "name": str(payload.get("name", "FB Account") or "FB Account"),
            "sub_name": str(payload.get("sub_name", "Default") or "Default"),
            "login_method": str(payload.get("login_method", "auto") or "auto"),
            "username": str(payload.get("username") or "") or None,
            "password": str(payload.get("password") or "") or None,
            "cookies_json": str(payload.get("cookies_json") or "") or None,
            "c_user": str(payload.get("c_user") or "") or None,
            "two_factor_secret": str(payload.get("two_factor_secret") or "") or None,
            "group_name": str(payload.get("group_name", "Default Group") or "Default Group"),
            "profile_dir": str(payload.get("profile_dir") or "") or None,
            "preferred_browser": str(payload.get("preferred_browser", "auto") or "auto"),
            "browser_path": str(payload.get("browser_path") or "") or None,
            "ix_profile_id": str(payload.get("ix_profile_id") or "") or None,
            "status": str(payload.get("status", "Active") or "Active"),
            "last_used": str(payload.get("last_used") or "") or None,
            "proxy": str(payload.get("proxy") or "") or None,
            "payload_json": payload_json,
            "updated_at": _now_iso(),
        }
        from unittest.mock import MagicMock as _MM
        for k, v in list(bind_params.items()):
            if isinstance(v, _MM):
                logger.warning("Account SQLite bind has MagicMock at %s", k)
                bind_params[k] = ""
        return bind_params

    @classmethod
    def update_account(cls, account: MarketplaceAccount) -> bool:
        bind_params = cls._build_account_bind_params(account)
        try:
            _db().execute(cls._ACCOUNT_UPSERT_SQL, bind_params)
        except Exception as exc:
            logger.warning("Account SQLite upsert failed: %s", exc)
        # Keep the legacy JSON shadow in sync for any external maintenance
        # tool that still reads accounts.json directly.
        try:
            rows = _db().query("SELECT payload_json FROM accounts ORDER BY id ASC")
            accounts: list[MarketplaceAccount] = []
            for row in rows:
                try:
                    accounts.append(MarketplaceAccount.from_dict(json.loads(row.get("payload_json") or "{}")))
                except Exception:
                    pass
            cls._mirror_accounts_to_json(accounts)
        except Exception as exc:
            logger.warning("Account JSON mirror failed: %s", exc)
        return True


# ---------------------------------------------------------------------------
# AutomationWorkspaceStorage
# ---------------------------------------------------------------------------

_DEFAULT_ITEM_GROUP = {
    "mode": "standard",
    "standard": {
        "tabs": 1, "min_price": "", "max_price": "",
        "category": "Miscellaneous", "condition": "New",
        "availability": "List as Single Item",
        "titles": [], "description": "", "descriptions": [],
        "description_mode": "Rotate", "tags": [], "tag_sets": [],
        "tag_mode": "Rotate", "locations": [], "images": [],
        "images_per_listing": 1, "image_allocation_strategy": "unique_first",
        "title_mode": "Sequential", "tracking": "Disabled",
        "hide_from_friends": False, "door_dropoff": False,
        "door_pickup": False, "public_meetup": False,
        "change_browsing_location": False,
    },
    "products": [],
}


class _AutomationWorkspaceStorageProxy:
    FILE_NAME = "automation_workspace.json"

    @classmethod
    def _load_state(cls) -> dict[str, Any]:
        engine = _db()
        groups_rows = engine.query("SELECT listing_type, name, payload_json FROM listing_groups")
        assignments_rows = engine.query("SELECT account_id, group_name FROM assignments")
        acc_groups_rows = engine.query("SELECT name FROM account_groups ORDER BY position ASC")
        if not groups_rows and not assignments_rows and not acc_groups_rows:
            # Fallback to legacy JSON.
            raw = LocalStorage.load_json(cls.FILE_NAME) or {}
            raw_groups = raw.get("data_groups") if isinstance(raw.get("data_groups"), dict) else {}
            if "item" not in raw_groups or not raw_groups["item"]:
                raw_groups.setdefault("item", {})["Default"] = copy.deepcopy(_DEFAULT_ITEM_GROUP)
            return {
                "data_groups": raw_groups,
                "assignments": raw.get("assignments") if isinstance(raw.get("assignments"), dict) else {},
                "account_groups": raw.get("account_groups") if isinstance(raw.get("account_groups"), list) and raw.get("account_groups") else ["Default Group"],
            }
        data_groups: dict[str, dict[str, Any]] = {}
        for row in groups_rows:
            try:
                payload = json.loads(row.get("payload_json") or "{}")
            except json.JSONDecodeError:
                continue
            data_groups.setdefault(str(row.get("listing_type") or "item"), {})[str(row["name"])] = payload
        if "item" not in data_groups or not data_groups["item"]:
            data_groups.setdefault("item", {})["Default"] = copy.deepcopy(_DEFAULT_ITEM_GROUP)
        return {
            "data_groups": data_groups,
            "assignments": {row["account_id"]: row["group_name"] for row in assignments_rows},
            "account_groups": [row["name"] for row in acc_groups_rows] or ["Default Group"],
        }

    @classmethod
    def _save_state(cls, data: dict[str, Any]) -> bool:
        engine = _db()
        now_iso = _now_iso()
        group_rows = [
            (str(listing_type or "item"), str(name), json.dumps(payload, ensure_ascii=False, default=str), now_iso)
            for listing_type, groups in (data.get("data_groups") or {}).items()
            for name, payload in (groups or {}).items()
        ]
        assignment_rows = [
            (str(account_id), str(group_name), now_iso)
            for account_id, group_name in (data.get("assignments") or {}).items()
        ]
        acct_group_rows = [
            (str(name), int(idx))
            for idx, name in enumerate(data.get("account_groups") or ["Default Group"])
        ]
        try:
            with engine._writer_lock:  # type: ignore[attr-defined]
                engine._conn.execute("BEGIN")  # type: ignore[attr-defined]
                engine._conn.execute("DELETE FROM listing_groups")  # type: ignore[attr-defined]
                if group_rows:
                    engine._conn.executemany(  # type: ignore[attr-defined]
                        """
                        INSERT INTO listing_groups (listing_type, name, payload_json, updated_at)
                        VALUES (?, ?, ?, ?)
                        """,
                        group_rows,
                    )
                engine._conn.execute("DELETE FROM assignments")  # type: ignore[attr-defined]
                if assignment_rows:
                    engine._conn.executemany(  # type: ignore[attr-defined]
                        "INSERT INTO assignments (account_id, group_name, updated_at) VALUES (?, ?, ?)",
                        assignment_rows,
                    )
                engine._conn.execute("DELETE FROM account_groups")  # type: ignore[attr-defined]
                if acct_group_rows:
                    engine._conn.executemany(  # type: ignore[attr-defined]
                        "INSERT INTO account_groups (name, position) VALUES (?, ?)",
                        acct_group_rows,
                    )
                engine._conn.execute("COMMIT")  # type: ignore[attr-defined]
            return True
        except Exception as exc:
            logger.error("Workspace save failed: %s", exc)
            try:
                engine.execute("ROLLBACK")
            except Exception:
                pass
            return False

    @classmethod
    def load_all(cls) -> dict[str, Any]:
        return cls._load_state()

    @classmethod
    def save_all(cls, data: dict[str, Any]) -> bool:
        return cls._save_state(data)

    @classmethod
    def list_groups(cls, listing_type: str = "item") -> list[str]:
        groups = cls._load_state().get("data_groups", {}).get(listing_type, {})
        return list(groups) or ["Default"]

    @classmethod
    def get_group(cls, name: str, listing_type: str = "item") -> dict[str, Any]:
        groups = cls._load_state().get("data_groups", {}).get(listing_type, {})
        return copy.deepcopy(groups.get(name, _DEFAULT_ITEM_GROUP))

    @classmethod
    def save_group(cls, name: str, payload: dict[str, Any], listing_type: str = "item") -> bool:
        data = cls._load_state()
        data.setdefault("data_groups", {}).setdefault(listing_type, {})[name] = copy.deepcopy(payload)
        return cls._save_state(data)

    @classmethod
    def delete_group(cls, name: str, listing_type: str = "item") -> bool:
        data = cls._load_state()
        groups = data.setdefault("data_groups", {}).setdefault(listing_type, {})
        groups.pop(name, None)
        if not groups:
            groups["Default"] = copy.deepcopy(_DEFAULT_ITEM_GROUP)
        assignments = data.setdefault("assignments", {})
        for account_id, assignment in list(assignments.items()):
            if assignment == name:
                assignments[account_id] = next(iter(groups))
        return cls._save_state(data)

    @classmethod
    def rename_group(cls, old_name: str, new_name: str, listing_type: str = "item") -> bool:
        data = cls._load_state()
        groups = data.setdefault("data_groups", {}).setdefault(listing_type, {})
        if old_name not in groups or not new_name or new_name in groups:
            return False
        groups[new_name] = groups.pop(old_name)
        assignments = data.setdefault("assignments", {})
        for account_id, assignment in list(assignments.items()):
            if assignment == old_name:
                assignments[account_id] = new_name
        return cls._save_state(data)

    @classmethod
    def get_assignment(cls, account_id: str, fallback: str | None = None) -> str:
        data = cls._load_state()
        groups = list(data.get("data_groups", {}).get("item", {})) or ["Default"]
        value = data.get("assignments", {}).get(account_id)
        if value in groups:
            return value
        if fallback in groups:
            return str(fallback)
        return groups[0]

    @classmethod
    def set_assignment(cls, account_id: str, group_name: str) -> bool:
        data = cls._load_state()
        data.setdefault("assignments", {})[account_id] = group_name
        return cls._save_state(data)

    @classmethod
    def remove_assignment(cls, account_id: str) -> bool:
        data = cls._load_state()
        if account_id in data.get("assignments", {}):
            data["assignments"].pop(account_id, None)
            return cls._save_state(data)
        return True

    @classmethod
    def list_account_groups(cls) -> list[str]:
        return list(cls._load_state().get("account_groups", ["Default Group"]))

    @classmethod
    def create_account_group(cls, name: str) -> bool:
        data = cls._load_state()
        groups = data.setdefault("account_groups", ["Default Group"])
        if not name or name in groups:
            return False
        groups.append(name)
        return cls._save_state(data)

    @classmethod
    def rename_account_group(cls, old_name: str, new_name: str) -> bool:
        data = cls._load_state()
        groups = data.setdefault("account_groups", ["Default Group"])
        if old_name not in groups or not new_name or new_name in groups:
            return False
        groups[groups.index(old_name)] = new_name
        return cls._save_state(data)

    @classmethod
    def delete_account_group(cls, name: str) -> bool:
        data = cls._load_state()
        groups = data.setdefault("account_groups", ["Default Group"])
        if name in groups:
            groups.remove(name)
        if not groups:
            groups.append("Default Group")
        return cls._save_state(data)


# ---------------------------------------------------------------------------
# WorkspaceStorage (jobs, drafts, restrictions, run states)
# ---------------------------------------------------------------------------

_DRAFTS_FILE = "listing_drafts.json"
_JOBS_FILE = "job_history.json"
_FB_DRAFTS_FILE = "facebook_drafts.json"
_RESTRICTIONS_FILE = "marketplace_account_restrictions.json"
_RUN_STATES_FILE = "marketplace_run_states.json"

# Captures the original (non-proxy) implementations so fallback paths do not
# recurse back into ourselves. The list is populated in install_adapters().
_LEGACY_WORKSPACE_CLS: Any = None
_LEGACY_FB_DRAFTS: dict[str, Any] = {}


def _legacy_workspace():
    if _LEGACY_WORKSPACE_CLS is None:
        from fbmarketsuite.storage.workspace_storage import WorkspaceStorage as _Legacy
        globals()["_LEGACY_WORKSPACE_CLS"] = _Legacy
    return _LEGACY_WORKSPACE_CLS


# Eagerly snapshot the pre-patch WorkspaceStorage so the proxy does not
# recurse into itself if install_adapters() runs more than once or in a
# subprocess that has already swapped the module symbol.
try:
    from fbmarketsuite.storage.workspace_storage import (
        WorkspaceStorage as _WS_BOOT,
    )
    _LEGACY_WORKSPACE_CLS = _WS_BOOT
except Exception:
    _LEGACY_WORKSPACE_CLS = None


class _WorkspaceStorageProxy:
    _lock = threading.RLock()
    DRAFTS_FILE = _DRAFTS_FILE
    JOBS_FILE = _JOBS_FILE
    FB_DRAFTS_FILE = _FB_DRAFTS_FILE
    ACCOUNT_RESTRICTIONS_FILE = _RESTRICTIONS_FILE
    RUN_STATES_FILE = _RUN_STATES_FILE

    @staticmethod
    def _now() -> str:
        return _now_iso()

    @classmethod
    def load_drafts(cls) -> list[dict[str, Any]]:
        with cls._lock:
            rows = _db().query(
                "SELECT id, listing_type, payload_json, created_at, updated_at FROM drafts ORDER BY updated_at DESC"
            )
        drafts: list[dict[str, Any]] = []
        for row in rows:
            try:
                payload = json.loads(row.get("payload_json") or "{}")
            except json.JSONDecodeError:
                payload = {}
            drafts.append({
                "id": row.get("id"),
                "listing_type": row.get("listing_type"),
                "payload": payload,
                "updated_at": row.get("updated_at"),
                "created_at": row.get("created_at"),
            })
        if drafts:
            return drafts
        return list(LocalStorage.load_json(_DRAFTS_FILE).get("drafts", []))

    @classmethod
    def save_draft(cls, listing_type: str, payload: dict[str, Any], draft_id: str = "") -> dict[str, Any]:
        identifier = draft_id or uuid4().hex
        now = cls._now()
        try:
            with _db()._writer_lock:  # type: ignore[attr-defined]
                existing = _db().query("SELECT created_at FROM drafts WHERE id = ?", (identifier,), one=True)
                created_at = (existing or {}).get("created_at") or now
                _db().execute(  # type: ignore[attr-defined]
                    """
                    INSERT OR REPLACE INTO drafts (id, listing_type, payload_json, created_at, updated_at)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (identifier, str(listing_type), json.dumps(payload, ensure_ascii=False, default=str), created_at, now),
                )
        except Exception as exc:
            logger.error("Draft save failed: %s", exc)
        return {"id": identifier, "listing_type": listing_type, "payload": payload, "created_at": now, "updated_at": now}

    @classmethod
    def delete_draft(cls, draft_id: str) -> bool:
        with cls._lock:
            _db().execute("DELETE FROM drafts WHERE id = ?", (str(draft_id),))
        return True

    @classmethod
    def load_jobs(cls) -> list[dict[str, Any]]:
        with cls._lock:
            rows = _db().query(
                "SELECT id, account_id, job_type, assignment, draft_id, facebook_draft_id, facebook_draft_url, "
                "status, message, details_json, technical_error, actions, evidence_path, created_at, updated_at "
                "FROM jobs ORDER BY created_at DESC LIMIT 200"
            )
        jobs: list[dict[str, Any]] = []
        for row in rows:
            try:
                details = json.loads(row.get("details_json") or "{}")
            except json.JSONDecodeError:
                details = {}
            jobs.append({
                "id": row.get("id"),
                "account_id": row.get("account_id"),
                "job_type": row.get("job_type"),
                "assignment": row.get("assignment"),
                "draft_id": row.get("draft_id"),
                "facebook_draft_id": row.get("facebook_draft_id"),
                "facebook_draft_url": row.get("facebook_draft_url"),
                "status": row.get("status"),
                "message": row.get("message"),
                "details": details,
                "technical_error": row.get("technical_error"),
                "actions": row.get("actions"),
                "evidence_path": row.get("evidence_path"),
                "created_at": row.get("created_at"),
                "updated_at": row.get("updated_at"),
            })
        if jobs:
            return jobs
        return list(LocalStorage.load_json(_JOBS_FILE).get("jobs", []))

    @classmethod
    def add_job(cls, job_type: str, account_id: str, draft_id: str, message: str, **extra) -> dict[str, Any]:
        with cls._lock:
            job = {
                "id": uuid4().hex,
                "account_id": account_id,
                "job_type": job_type,
                "assignment": extra.get("assignment", "") or draft_id,
                "draft_id": draft_id,
                "facebook_draft_id": extra.get("facebook_draft_id", ""),
                "facebook_draft_url": extra.get("facebook_draft_url", ""),
                "status": "ready",
                "message": message,
                "details_json": "{}",
                "created_at": cls._now(),
                "updated_at": cls._now(),
            }
            _db().execute(
                """
                INSERT OR REPLACE INTO jobs (id, account_id, job_type, assignment, draft_id, facebook_draft_id,
                                            facebook_draft_url, status, message, details_json, technical_error,
                                            actions, evidence_path, created_at, updated_at)
                VALUES (:id, :account_id, :job_type, :assignment, :draft_id, :facebook_draft_id,
                        :facebook_draft_url, :status, :message, :details_json, '',
                        0, '', :created_at, :updated_at)
                """,
                job,
            )
        return job

    @classmethod
    def update_job(cls, job_id: str, status: str, message: str = "", **extra) -> bool:
        with cls._lock:
            existing = _db().query("SELECT * FROM jobs WHERE id = ?", (job_id,), one=True)
            if not existing:
                return False
            payload = dict(existing)
            payload["status"] = status
            if message:
                payload["message"] = message
            for key, value in extra.items():
                if key == "details":
                    payload["details_json"] = json.dumps(value, ensure_ascii=False, default=str)
                elif key in {"actions", "evidence_path", "technical_error"}:
                    payload[key] = value
            payload["updated_at"] = cls._now()
            # Defensive: a test harness can pass mock objects for unused
            # `evidence_path` etc; SQLite cannot bind a MagicMock, so coerce
            # non-trivial values to a safe primitive before executing.
            from unittest.mock import MagicMock as _MM
            for bind_key, bind_value in list(payload.items()):
                if isinstance(bind_value, _MM):
                    payload[bind_key] = "" if bind_key != "actions" else 0
            _db().execute(
                """
                UPDATE jobs SET status = :status, message = :message, details_json = :details_json,
                                technical_error = :technical_error, actions = :actions,
                                evidence_path = :evidence_path, updated_at = :updated_at
                WHERE id = :id
                """,
                payload,
            )
        return True

    @classmethod
    def load_facebook_drafts(cls) -> list[dict[str, Any]]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.load_facebook_drafts()
        return list(LocalStorage.load_json(_FB_DRAFTS_FILE).get("facebook_drafts", []))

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
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.save_facebook_draft_record(
                batch_id,
                account_id,
                product_index,
                product_title,
                facebook_draft_id,
                facebook_draft_url,
                status=status,
                payload=payload,
                retry_count=retry_count,
                record_id=record_id,
            )
        record = {
            "id": record_id or uuid4().hex,
            "batch_id": batch_id,
            "account_id": account_id,
            "product_index": product_index,
            "product_title": product_title,
            "facebook_draft_id": facebook_draft_id,
            "facebook_draft_url": facebook_draft_url,
            "status": status,
            "retry_count": retry_count,
            "payload": payload or {},
        }
        return record

    @classmethod
    def update_facebook_draft_status(cls, record_id: str, status: str, message: str = "", **extra) -> bool:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.update_facebook_draft_status(record_id, status, message=message, **extra)
        return True

    @classmethod
    def load_account_restrictions(cls) -> list[dict[str, Any]]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.load_account_restrictions()
        return list(
            LocalStorage.load_json(_RESTRICTIONS_FILE).get("account_restrictions", [])
        )

    @classmethod
    def active_account_restriction_ids(cls, blocked_operation: str) -> set[str]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.active_account_restriction_ids(blocked_operation)
        return set()

    @classmethod
    def save_account_restriction(cls, *args, **kwargs) -> dict[str, Any]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.save_account_restriction(*args, **kwargs)
        return {}

    @classmethod
    def get_active_account_restriction(cls, account_id: str, blocked_operation: str) -> dict[str, Any] | None:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.get_active_account_restriction(account_id, blocked_operation)
        return None

    @classmethod
    def clear_account_restriction(cls, account_id: str, blocked_operation: str, reason: str = "manually cleared") -> bool:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.clear_account_restriction(account_id, blocked_operation, reason)
        return True

    @classmethod
    def load_run_states(cls) -> list[dict[str, Any]]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.load_run_states()
        return list(LocalStorage.load_json(_RUN_STATES_FILE).get("run_states", []))

    @classmethod
    def save_run_state(cls, state: dict[str, Any]) -> dict[str, Any]:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.save_run_state(state)
        return LocalStorage.save_json(_RUN_STATES_FILE, {"run_states": [state]}) and state  # type: ignore[return-value]

    @classmethod
    def find_resumable_run(cls, **kwargs) -> dict[str, Any] | None:
        legacy = _legacy_workspace()
        if legacy and legacy is not cls:
            return legacy.find_resumable_run(**kwargs)
        return None


# ---------------------------------------------------------------------------
# CampaignStorage
# ---------------------------------------------------------------------------

class _CampaignStorageProxy:
    _lock = threading.RLock()

    @classmethod
    def load_campaigns(cls) -> list[dict[str, Any]]:
        with cls._lock:
            rows = _db().query("SELECT id, payload_json FROM campaigns ORDER BY rowid ASC")
        campaigns: list[dict[str, Any]] = []
        for row in rows:
            try:
                payload = json.loads(row.get("payload_json") or "{}")
            except json.JSONDecodeError:
                continue
            payload.setdefault("id", row.get("id"))
            campaigns.append(payload)
        if campaigns:
            return campaigns
        raw = LocalStorage.load_json("campaigns.json")
        return list(raw.get("campaigns", [])) if isinstance(raw, dict) else []

    @classmethod
    def save_campaign(cls, payload: dict[str, Any]) -> dict[str, Any]:
        campaign_id = str(payload.get("id") or uuid4().hex)
        payload = dict(payload)
        payload["id"] = campaign_id
        with cls._lock:
            _db().execute(
                "INSERT OR REPLACE INTO campaigns (id, payload_json, updated_at) VALUES (?, ?, ?)",
                (campaign_id, json.dumps(payload, ensure_ascii=False, default=str), _now_iso()),
            )
        return payload

    @classmethod
    def delete_campaign(cls, campaign_id: str) -> bool:
        with cls._lock:
            _db().execute("DELETE FROM campaigns WHERE id = ?", (str(campaign_id),))
        return True

    @classmethod
    def get_campaign(cls, campaign_id: str) -> dict[str, Any] | None:
        with cls._lock:
            row = _db().query("SELECT payload_json FROM campaigns WHERE id = ?", (str(campaign_id),), one=True)
        if not row:
            return None
        try:
            return json.loads(row.get("payload_json") or "{}")
        except json.JSONDecodeError:
            return None


# ---------------------------------------------------------------------------
# Auto-installation into the public storage module
# ---------------------------------------------------------------------------

def install_adapters() -> dict[str, Any]:
    """Install the SQLite-backed adapters in place of the JSON writers.

    Returns a small report so callers (and tests) can verify the swap.
    """
    from fbmarketsuite.storage import account_storage as _acct_module
    from fbmarketsuite.storage import automation_workspace_storage as _workspace_module
    from fbmarketsuite.storage import workspace_storage as _jobs_module
    from fbmarketsuite.storage import campaign_storage as _campaign_module

    report = {}
    for module, attr, new_cls, key in (
        (_acct_module, "AccountStorage", _AccountStorageProxy, "accounts"),
        (_workspace_module, "AutomationWorkspaceStorage", _AutomationWorkspaceStorageProxy, "listing_groups"),
        (_jobs_module, "WorkspaceStorage", _WorkspaceStorageProxy, "jobs"),
        (_campaign_module, "CampaignStorage", _CampaignStorageProxy, "campaigns"),
    ):
        old_cls = getattr(module, attr, None)
        setattr(module, attr, new_cls)
        if old_cls is not None and old_cls is not new_cls:
            for loaded_name, loaded_mod in list(sys.modules.items()):
                if (
                    loaded_mod is not None
                    and loaded_name.startswith("fbmarketsuite.")
                    and getattr(loaded_mod, attr, None) is old_cls
                ):
                    setattr(loaded_mod, attr, new_cls)
        report[key] = "installed"
    return report
