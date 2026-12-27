"""Bounded, one-shot capture of a Marketplace draft identity with correlation tracking."""

from __future__ import annotations

import json
import re
import time
from dataclasses import dataclass, field
from typing import Any
from urllib.parse import parse_qs, urlparse


SEMANTIC_ID_KEYS = {"listing_id", "draft_id", "marketplace_listing_id"}


def listing_id_from_url(url: str) -> str:
    """Return an exact numeric Marketplace listing identifier from a URL."""
    try:
        parsed = urlparse(str(url or ""))
        query = parse_qs(parsed.query)
        for key in ("listing_id", "draft_id", "marketplace_listing_id"):
            values = query.get(key, [])
            if len(values) == 1 and values[0].isdigit():
                return values[0]
        parts = [part for part in parsed.path.split("/") if part]
        if len(parts) >= 3 and parts[-2] in {"edit", "drafts"} and parts[-1].isdigit():
            return parts[-1]
    except (TypeError, ValueError):
        return ""
    return ""


def _semantic_ids(value: Any, path: tuple[str, ...] = ()) -> list[tuple[str, str]]:
    found: list[tuple[str, str]] = []
    if isinstance(value, dict):
        for key, child in value.items():
            child_path = (*path, str(key))
            if str(key).casefold() in SEMANTIC_ID_KEYS:
                candidate = str(child or "")
                if candidate.isdigit() and 8 <= len(candidate) <= 24:
                    found.append((candidate, ".".join(child_path)))
            found.extend(_semantic_ids(child, child_path))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            found.extend(_semantic_ids(child, (*path, str(index))))
    return found


@dataclass
class DraftCaptureResult:
    listing_id: str = ""
    confidence: str = "none"
    reason: str = "no high-confidence Marketplace draft identity observed"
    operation: str = ""
    candidate_ids: tuple[str, ...] = ()


@dataclass
class SaveDraftCapture:
    """Attach for one Save Draft transaction and detach in all outcomes."""

    page: Any
    result: DraftCaptureResult = field(default_factory=DraftCaptureResult)
    job_id: str = ""
    listing_id: str = ""
    product_index: int = 0
    product_title: str = ""
    state: str = "QUEUED"
    _attached: bool = False
    _evidence: list[tuple[str, str, str]] = field(default_factory=list)

    def __enter__(self) -> "SaveDraftCapture":
        self.page.on("response", self._on_response)
        self._attached = True
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        try:
            if self._attached:
                remove_listener = getattr(self.page, "remove_listener", None)
                if not callable(remove_listener):
                    remove_listener = getattr(self.page, "off", None)
                if not callable(remove_listener):
                    raise RuntimeError("Page does not support response-listener removal")
                remove_listener("response", self._on_response)
        finally:
            self._attached = False
            self._resolve()

    @property
    def attached(self) -> bool:
        return self._attached

    @property
    def has_candidate_evidence(self) -> bool:
        return bool(self._evidence)

    def observe_url(self, url: str) -> None:
        candidate = listing_id_from_url(url)
        if candidate:
            self._evidence.append((candidate, "post_save_url", "url"))

    def check_toast_confirmed(self) -> bool:
        """Check if Facebook's 'Draft saved' confirmation toast or notification is visible."""
        try:
            toast = self.page.locator('[role="alert"], div[aria-live="polite"]').filter(
                has_text=re.compile(r"(Draft\s*saved|draft\s*has\s*been\s*saved|Saved\s*as\s*draft)", re.I)
            ).first
            if toast and toast.is_visible(timeout=100):
                return True
        except Exception:
            pass
        return False

    @staticmethod
    def _operation_name(response: Any) -> str:
        request = getattr(response, "request", None)
        try:
            data = request.post_data_json if request else None
            if callable(data):
                data = data()
            if isinstance(data, dict):
                return str(
                    data.get("fb_api_req_friendly_name")
                    or data.get("operationName")
                    or data.get("doc_id")
                    or ""
                )[:120]
        except Exception:
            return ""
        return ""

    def _on_response(self, response: Any) -> None:
        try:
            if int(getattr(response, "status", 0) or 0) not in range(200, 300):
                return
            url = str(getattr(response, "url", "") or "")
            operation = self._operation_name(response)
            context = f"{url} {operation}".casefold()
            is_marketplace = "marketplace" in context
            is_save_operation = any(word in context for word in ("create", "save", "draft"))
            if not (is_marketplace and is_save_operation):
                return
            try:
                payload = response.json()
            except Exception:
                raw = response.text()
                if not raw or len(raw) > 500_000:
                    return
                payload = json.loads(raw)
            for candidate, semantic_path in _semantic_ids(payload):
                self._evidence.append((candidate, semantic_path, operation))
        except Exception:
            return

    def wait_for_draft_id(self, timeout_seconds: float = 6.0, poll_interval_ms: int = 50) -> DraftCaptureResult:
        """Wait reactively until draft ID is captured from GraphQL response or URL, or timeout expires."""
        timeout = max(0.2, float(timeout_seconds))
        deadline = time.monotonic() + timeout
        max_iterations = max(1, int((timeout * 1000) / max(10, poll_interval_ms)))
        iterations = 0
        while time.monotonic() < deadline and iterations < max_iterations:
            iterations += 1
            try:
                current_url = str(getattr(self.page, "url", "") or "")
                if current_url:
                    self.observe_url(current_url)
            except Exception:
                pass

            self._resolve()
            if self.result.listing_id and self.result.confidence == "high":
                return self.result

            try:
                if hasattr(self.page, "wait_for_timeout"):
                    self.page.wait_for_timeout(poll_interval_ms)
                else:
                    time.sleep(poll_interval_ms / 1000.0)
            except Exception:
                break

        self._resolve()
        return self.result

    def _resolve(self) -> None:
        by_id: dict[str, list[tuple[str, str]]] = {}
        for candidate, reason, operation in self._evidence:
            by_id.setdefault(candidate, []).append((reason, operation))
        ids = tuple(sorted(by_id))
        if len(ids) != 1:
            self.result = DraftCaptureResult(
                confidence="ambiguous" if ids else "none",
                reason=(
                    "multiple semantically valid IDs observed during one save"
                    if ids
                    else "no high-confidence Marketplace draft identity observed"
                ),
                candidate_ids=ids,
            )
            return
        listing_id = ids[0]
        evidence = by_id[listing_id]
        reason, operation = evidence[0]
        self.result = DraftCaptureResult(
            listing_id=listing_id,
            confidence="high",
            reason=reason,
            operation=operation,
            candidate_ids=ids,
        )
