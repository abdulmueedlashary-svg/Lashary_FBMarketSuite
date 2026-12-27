"""Persistent schedule storage and next-run calculations."""

from __future__ import annotations

import re
from copy import deepcopy
from datetime import datetime, timezone, timedelta
from typing import Any
from uuid import uuid4

try:
    from zoneinfo import ZoneInfo
except ImportError:
    ZoneInfo = None  # type: ignore[assignment, misc]

from fbmarketsuite.storage.local_storage import LocalStorage

_KNOWN_TZ_OFFSETS: dict[str, int] = {
    "UTC": 0,
    "GMT": 0,
    "Z": 0,
    "EST": -5,
    "EDT": -4,
    "CST": -6,
    "CDT": -5,
    "MST": -7,
    "MDT": -6,
    "PST": -8,
    "PDT": -7,
    "BST": 1,
    "CET": 1,
    "CEST": 2,
    "PKT": 5,
    "IST": 5.5,  # type: ignore[dict-item]
    "AMERICA/NEW_YORK": -4,  # Standard summer EDT
    "AMERICA/CHICAGO": -5,
    "AMERICA/DENVER": -6,
    "AMERICA/LOS_ANGELES": -7,
    "EUROPE/LONDON": 1,
    "ASIA/KARACHI": 5,
    "ASIA/KOLKATA": 5.5,  # type: ignore[dict-item]
    "ASIA/DUBAI": 4,
}


def parse_timezone(tz_name: str | None) -> timezone:
    if not tz_name or not tz_name.strip():
        return timezone.utc
    cleaned = tz_name.strip()

    # Try ZoneInfo first if tzdata happens to be installed
    if ZoneInfo is not None:
        try:
            return ZoneInfo(cleaned)  # type: ignore[return-value]
        except Exception:
            pass

    key = cleaned.upper().replace(" ", "_")
    if key in _KNOWN_TZ_OFFSETS:
        offset_val = _KNOWN_TZ_OFFSETS[key]
        return timezone(timedelta(hours=offset_val))

    # Try UTC+X or UTC-X or +HH:MM or -HH:MM
    match = re.search(r"([+-])(\d{1,2})(?::(\d{2}))?", cleaned)
    if match:
        sign = -1 if match.group(1) == "-" else 1
        hours = int(match.group(2))
        mins = int(match.group(3) or 0)
        return timezone(timedelta(minutes=sign * (hours * 60 + mins)))

    return timezone.utc


class SchedulerStorage:
    FILE_NAME = "schedules.json"

    @classmethod
    def load_schedules(cls) -> list[dict[str, Any]]:
        raw = LocalStorage.load_json(cls.FILE_NAME)
        items = raw.get("schedules", [])
        if not isinstance(items, list):
            return []
        return [dict(item) for item in items if isinstance(item, dict)]

    @classmethod
    def save_schedules(cls, schedules: list[dict[str, Any]]) -> bool:
        return LocalStorage.save_json(cls.FILE_NAME, {"schedules": schedules})

    @classmethod
    def get_schedule(cls, schedule_id: str) -> dict[str, Any] | None:
        for item in cls.load_schedules():
            if str(item.get("id")) == str(schedule_id):
                return deepcopy(item)
        return None

    @classmethod
    def compute_next_run(cls, record: dict[str, Any], reference_time: datetime | None = None) -> str:
        if not record.get("enabled", True):
            existing_next = str(record.get("next_run") or "").strip()
            if existing_next and existing_next not in {"Configured", "Not set"}:
                return existing_next
            return "Disabled"

        schedule_type = str(record.get("schedule_type") or record.get("scheduleType") or "daily").casefold()
        target_time = str(record.get("target_time") or record.get("targetTime") or "09:00").strip()
        tz_str = str(record.get("timezone") or "UTC").strip()
        tz = parse_timezone(tz_str)

        now = reference_time or datetime.now(timezone.utc)
        if now.tzinfo is None:
            now = now.replace(tzinfo=timezone.utc)
        now_in_tz = now.astimezone(tz)

        try:
            hour, minute = (int(p) for p in target_time.split(":")[:2])
        except Exception:
            hour, minute = 9, 0

        if schedule_type == "once":
            target_date = str(record.get("target_date") or record.get("targetDate") or "").strip()
            if not target_date:
                return "Not set"
            try:
                target_dt = datetime.fromisoformat(f"{target_date}T{hour:02d}:{minute:02d}:00").replace(tzinfo=tz)
                target_dt_utc = target_dt.astimezone(timezone.utc)
                if target_dt_utc < now:
                    return "Past"
                return target_dt_utc.isoformat()
            except Exception:
                return target_date

        elif schedule_type == "daily":
            candidate = now_in_tz.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now_in_tz:
                candidate += timedelta(days=1)
            return candidate.astimezone(timezone.utc).isoformat()

        elif schedule_type == "weekly":
            weekdays = list(record.get("weekdays") or [0])  # 0=Monday, 6=Sunday
            int_weekdays = []
            for w in weekdays:
                try:
                    int_weekdays.append(int(w))
                except Exception:
                    pass
            if not int_weekdays:
                int_weekdays = [0]

            for day_offset in range(8):
                candidate = (now_in_tz + timedelta(days=day_offset)).replace(hour=hour, minute=minute, second=0, microsecond=0)
                if candidate.weekday() in int_weekdays and candidate > now_in_tz:
                    return candidate.astimezone(timezone.utc).isoformat()
            return (now_in_tz + timedelta(days=1)).astimezone(timezone.utc).isoformat()

        return "Configured"

    @classmethod
    def save_schedule(cls, payload: dict[str, Any], reference_time: datetime | None = None) -> dict[str, Any]:
        schedules = cls.load_schedules()
        sid = str(payload.get("id") or "").strip() or uuid4().hex
        now = datetime.now(timezone.utc).isoformat()
        existing_index = next((i for i, s in enumerate(schedules) if str(s.get("id")) == sid), None)

        record = {
            "id": sid,
            "name": str(payload.get("name") or "New Schedule").strip()[:100],
            "campaign_id": str(payload.get("campaign_id") or payload.get("campaignId") or "").strip()[:80],
            "schedule_type": str(payload.get("schedule_type") or payload.get("scheduleType") or "daily").strip()[:30],
            "target_date": str(payload.get("target_date") or payload.get("targetDate") or "")[:30],
            "target_time": str(payload.get("target_time") or payload.get("targetTime") or "09:00").strip()[:10],
            "weekdays": list(payload.get("weekdays") or []),
            "timezone": str(payload.get("timezone") or "UTC").strip()[:40],
            "enabled": payload.get("enabled", True) is not False,
            "last_run": str(payload.get("last_run") or payload.get("lastRun") or "")[:40],
            "last_result": str(payload.get("last_result") or payload.get("lastResult") or "")[:100],
            "last_error": str(payload.get("last_error") or payload.get("lastError") or "")[:200],
            "last_occurrence_id": str(payload.get("last_occurrence_id") or payload.get("lastOccurrenceId") or "")[:120],
            "created_at": str(payload.get("created_at") or now)[:40],
            "updated_at": now[:40],
        }

        explicit_next = payload.get("next_run") or payload.get("nextRun")
        if explicit_next and str(explicit_next).strip():
            record["next_run"] = str(explicit_next).strip()
        else:
            record["next_run"] = cls.compute_next_run(record, reference_time=reference_time)

        if existing_index is not None:
            schedules[existing_index] = record
        else:
            schedules.append(record)

        cls.save_schedules(schedules)
        return record

    @classmethod
    def delete_schedule(cls, schedule_id: str) -> bool:
        schedules = cls.load_schedules()
        remaining = [s for s in schedules if str(s.get("id")) != str(schedule_id)]
        if len(remaining) == len(schedules):
            return False
        return cls.save_schedules(remaining)
