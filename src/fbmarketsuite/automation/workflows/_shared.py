"""Shared types, diagnostics, and geo helpers for MarketplaceAutomationRunner."""

from __future__ import annotations

import hashlib
import json
import logging
import os
import random
import re
import time
import typing
from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import datetime, timezone
from difflib import SequenceMatcher
from enum import Enum
from pathlib import Path
from typing import Any
from urllib.error import URLError
from urllib.parse import parse_qs, unquote, urlencode, urljoin, urlparse, urlunparse
from urllib.request import urlopen
from uuid import uuid4

from fbmarketsuite.automation.allocator import (
    allocate_descriptions,
    allocate_images,
    allocate_locations,
    allocate_tags,
    parse_location_entries,
    scan_image_folder,
)
from fbmarketsuite.automation.draft_capture import SaveDraftCapture, listing_id_from_url
from fbmarketsuite.automation.registry import AutomationDefinition
from fbmarketsuite.automation.us_locations import (
    LEGAL_SUFFIX,
    STATE_CODES,
    STATE_NAMES,
    _state,
    normalize_us_location,
    smart_location_queries,
    state_token,
)
from fbmarketsuite.constants import get_user_data_dir
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.resource_scheduler import ResourceScheduler
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.utils.sanitizer import redact_sensitive_text

_log = logging.getLogger("fbmarketsuite.automation.runner")


def _dp_log(tag: str, message: str, **kv) -> None:
    """Emit a structured diagnostic log line.

    Format:  [TAG] message | key=value ...
    All values are coerced to str. Sensitive keys (cookie, token, password,
    secret, session, auth) are automatically redacted.
    """
    REDACT = {"cookie", "token", "password", "secret", "session", "auth"}
    def safe_value(key: str, value):
        lowered = key.casefold()
        if any(redacted in lowered for redacted in REDACT):
            return "<redacted>"
        if "url" in lowered or "href" in lowered:
            try:
                parsed = urlparse(str(value))
                allowed = {
                    name: values
                    for name, values in parse_qs(parsed.query).items()
                    if name in {"listing_id", "draft_id", "marketplace_listing_id"}
                }
                return urlunparse(parsed._replace(query=urlencode(allowed, doseq=True), fragment=""))
            except Exception:
                return "<invalid-url>"
        return value

    safe_kv = {key: safe_value(key, value) for key, value in kv.items()}
    suffix = " | " + "  ".join(f"{k}={v}" for k, v in safe_kv.items()) if safe_kv else ""
    _log.info("[%s] %s%s", tag, message, suffix)


def _execute_with_self_healing(action_name: str, fn: typing.Callable, max_attempts: int = 2, backoff_seconds: float = 2.0):
    """Executes an automation action with self-healing retry on transient DOM or network glitches."""
    last_err = None
    for attempt in range(1, max_attempts + 1):
        try:
            return fn()
        except Exception as exc:
            last_err = exc
            _dp_log("SELF_HEAL", f"Transient failure during {action_name} (attempt {attempt}/{max_attempts})", error=str(exc))
            if attempt < max_attempts:
                time.sleep(backoff_seconds * attempt)
    if last_err:
        raise last_err


def extract_proxy_geo_hint(proxy: str | dict | None) -> tuple[str, str]:
    """Extract (state_code, state_name) hint from proxy string or dictionary if present."""
    if not proxy:
        return ("", "")
    raw = ""
    if isinstance(proxy, dict):
        raw = " ".join(str(v) for v in proxy.values() if v)
    elif isinstance(proxy, str):
        raw = proxy
    if not raw:
        return ("", "")

    # 1. Patterns like state-tx, st-tx, region-tx, state=tx, st_tx, etc.
    for m in re.finditer(r"(?:st|state|region)[-_=\s]+([a-zA-Z]{2})\b", raw, re.I):
        code = m.group(1).upper()
        if code in STATE_NAMES:
            return code, STATE_NAMES[code]

    # 2. Full state name e.g. state-texas, region-california
    for m_full in re.finditer(r"(?:st|state|region)[-_=\s]+([a-zA-Z]{4,20})\b", raw, re.I):
        name_key = m_full.group(1).casefold()
        if name_key in STATE_CODES:
            c = STATE_CODES[name_key]
            return c, STATE_NAMES[c]

    # 3. Subdomain indicator e.g. tx.rotip..., fl.proxies..., etc.
    for m_sub in re.finditer(r"\b([a-zA-Z]{2})\.(?:rotip|proxies|smartproxy|iproyal|luminati|7vip|webshare)\b", raw, re.I):
        code = m_sub.group(1).upper()
        if code in STATE_NAMES:
            return code, STATE_NAMES[code]

    # 4. Key-value query parameters e.g. ?state=FL or &st=tx
    for m_kv in re.finditer(r"[?&;](?:st|state|region)=([a-zA-Z]{2})\b", raw, re.I):
        code = m_kv.group(1).upper()
        if code in STATE_NAMES:
            return code, STATE_NAMES[code]

    # 5. Hash tags or parentheses e.g. #NewYork, #NY, (NewYork), (NY), #Batavia,NY
    for m_tag in re.finditer(r"[#(]\s*([a-zA-Z\s,]+)\s*[#)]?", raw):
        candidate_str = m_tag.group(1).strip()
        parts = [p.strip() for p in candidate_str.split(",") if p.strip()]
        for p in parts:
            p_upper = p.upper()
            if p_upper in STATE_NAMES:
                return p_upper, STATE_NAMES[p_upper]
            p_clean = p.casefold().replace(" ", "").replace("_", "")
            for s_name, s_code in STATE_CODES.items():
                if s_name.replace(" ", "") == p_clean:
                    return s_code, STATE_NAMES[s_code]

    # 6. Colon-separated country/state tags e.g. 192.168.1.2:10000:US:NewYork or :NY
    parts = [p.strip() for p in raw.split(":") if p.strip()]
    if len(parts) >= 3:
        for part in parts[2:]:
            p_up = part.upper()
            if p_up in STATE_NAMES:
                return p_up, STATE_NAMES[p_up]
            p_clean = part.casefold().replace(" ", "").replace("_", "")
            for s_name, s_code in STATE_CODES.items():
                if s_name.replace(" ", "") == p_clean:
                    return s_code, STATE_NAMES[s_code]

    return ("", "")


@dataclass
class AutomationRequest:
    definition: AutomationDefinition
    account: MarketplaceAccount
    data_group_name: str
    data_group: dict
    settings: dict
    target_url_override: str = ""
    batch_id: str = ""
    status_callback: typing.Any = None
    is_cancelled: typing.Any = None
    draft_confirmation_callback: typing.Any = None
    draft_batch_confirmation_callback: typing.Any = None
    state_callback: typing.Any = None
    pause_gate: typing.Any = None


@dataclass
class AutomationResult:
    success: bool
    status: str
    message: str
    actions: int = 0
    evidence_path: str = ""
    details: dict = field(default_factory=dict)
    outcome: str = ""

    def __post_init__(self) -> None:
        if not self.outcome:
            self.outcome = RunOutcome.for_status(self.status, self.success).value
        self.details.setdefault("outcome", self.outcome)


class RunOutcome(str, Enum):
    PASS = "PASS"
    PARTIAL = "PARTIAL"
    FAILED_AUTOMATION = "FAILED_AUTOMATION"
    BLOCKED_RATE_LIMIT = "BLOCKED_RATE_LIMIT"
    BLOCKED_CHECKPOINT = "BLOCKED_CHECKPOINT"
    BLOCKED_SESSION = "BLOCKED_SESSION"
    CANCELLED = "CANCELLED"

    @classmethod
    def for_status(cls, status: str, success: bool) -> "RunOutcome":
        normalized = str(status or "").casefold()
        if normalized in {"rate_limited", "blocked_rate_limit"}:
            return cls.BLOCKED_RATE_LIMIT
        if normalized in {"checkpoint", "checkpoint_required", "blocked_checkpoint"}:
            return cls.BLOCKED_CHECKPOINT
        if normalized in {
            "login_required", "session_expired", "cookie_restore_failed",
            "profile_in_use", "profile_load_failed", "unknown_auth_state",
            "id_banned", "blocked_session",
        }:
            return cls.BLOCKED_SESSION
        if normalized in {"cancelled", "paused"}:
            return cls.CANCELLED
        if normalized in {"partial", "partial_failed"}:
            return cls.PARTIAL
        return cls.PASS if success else cls.FAILED_AUTOMATION

