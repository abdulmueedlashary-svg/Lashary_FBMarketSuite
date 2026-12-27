"""Shared storage paths and response helpers."""

from __future__ import annotations

from typing import Any
from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.utils.sanitizer import redact_sensitive_text

STORAGE_DIR = get_user_data_dir() / "storage"


TERMINAL_SUCCESS = {"completed"}
NON_TERMINAL = {"ready", "running", "waiting", "queued"}


def _integer(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _published_count(details: dict[str, Any]) -> int:
    for key in (
        "published_verified",
        "listings_published",
        "publish_completed",
        "phase2_published",
        "phase3_published",
    ):
        if key in details:
            return _integer(details.get(key))
    return 0


def _attention_count(details: dict[str, Any]) -> int:
    explicit = _integer(details.get("needs_attention"))
    if explicit:
        return explicit
    return _integer(details.get("failed")) + _integer(details.get("unconfirmed"))


def _safe_text(value: Any, limit: int = 220) -> str:
    return redact_sensitive_text(str(value or ""))[:limit]
