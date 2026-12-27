"""Persistent campaign workspace storage."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from fbmarketsuite.storage.local_storage import LocalStorage


class CampaignStorage:
    FILE_NAME = "campaigns.json"

    @classmethod
    def load_campaigns(cls) -> list[dict[str, Any]]:
        raw = LocalStorage.load_json(cls.FILE_NAME)
        items = raw.get("campaigns", [])
        if not isinstance(items, list):
            return []
        return [dict(item) for item in items if isinstance(item, dict)]

    @classmethod
    def save_campaigns(cls, campaigns: list[dict[str, Any]]) -> bool:
        return LocalStorage.save_json(cls.FILE_NAME, {"campaigns": campaigns})

    @classmethod
    def get_campaign(cls, campaign_id: str) -> dict[str, Any] | None:
        for item in cls.load_campaigns():
            if str(item.get("id")) == str(campaign_id):
                return deepcopy(item)
        return None

    @classmethod
    def save_campaign(cls, payload: dict[str, Any]) -> dict[str, Any]:
        campaigns = cls.load_campaigns()
        cid = str(payload.get("id") or "").strip() or uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        existing_index = next((i for i, c in enumerate(campaigns) if str(c.get("id")) == cid), None)

        record = {
            "id": cid,
            "name": str(payload.get("name") or "New Campaign").strip()[:100],
            "mode": str(payload.get("mode") or "old_listings").strip(),
            "account_ids": [str(a).strip() for a in list(payload.get("account_ids") or payload.get("accountIds") or []) if str(a).strip()],
            "group_name": str(payload.get("group_name") or payload.get("groupName") or "Default").strip()[:80],
            "locations": [str(loc).strip() for loc in list(payload.get("locations") or []) if str(loc).strip()],
            "enabled": payload.get("enabled", True) is not False,
            "status": str(payload.get("status") or "Idle")[:40],
            "last_run": str(payload.get("last_run") or payload.get("lastRun") or "")[:40],
            "next_run": str(payload.get("next_run") or payload.get("nextRun") or "")[:40],
            "success_count": int(payload.get("success_count", payload.get("successCount", 0)) or 0),
            "failure_count": int(payload.get("failure_count", payload.get("failureCount", 0)) or 0),
            "attention_count": int(payload.get("attention_count", payload.get("attentionCount", 0)) or 0),
            "created_at": str(payload.get("created_at") or now)[:40],
            "updated_at": now[:40],
        }

        if existing_index is not None:
            campaigns[existing_index] = record
        else:
            campaigns.append(record)

        cls.save_campaigns(campaigns)
        return record

    @classmethod
    def delete_campaign(cls, campaign_id: str) -> bool:
        campaigns = cls.load_campaigns()
        remaining = [c for c in campaigns if str(c.get("id")) != str(campaign_id)]
        if len(remaining) == len(campaigns):
            return False
        return cls.save_campaigns(remaining)
