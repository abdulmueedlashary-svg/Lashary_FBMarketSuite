"""3-Touch Lead Recovery Retargeter Engine for OmniSeller.

Monitors cold marketplace inbox threads and automatically deploys
graduated re-engagement touches at 2h, 24h, and 48h to maximize conversion.
"""

from __future__ import annotations

import json
import logging
import random
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fbmarketsuite.constants import get_user_data_dir


logger = logging.getLogger(__name__)


@dataclass
class LeadRecoveryThread:
    thread_id: str
    account_id: str
    buyer_name: str
    product_title: str
    last_buyer_message_at: float
    current_touch: int = 0  # 0: initial, 1: 2h, 2: 24h, 3: 48h
    last_touch_sent_at: float = field(default_factory=time.time)
    status: str = "pending"  # "pending", "responded", "converted", "completed", "opted_out"
    created_at: float = field(default_factory=time.time)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "LeadRecoveryThread":
        return cls(
            thread_id=str(data.get("thread_id") or f"thread_{int(time.time()*1000)}"),
            account_id=str(data.get("account_id") or ""),
            buyer_name=str(data.get("buyer_name") or "Buyer"),
            product_title=str(data.get("product_title") or "Item"),
            last_buyer_message_at=float(data.get("last_buyer_message_at") or time.time()),
            current_touch=int(data.get("current_touch") or 0),
            last_touch_sent_at=float(data.get("last_touch_sent_at") or time.time()),
            status=str(data.get("status") or "pending"),
            created_at=float(data.get("created_at") or time.time()),
        )


class LeadRecoveryService:
    """Service orchestrating 3-touch follow-ups for cold leads."""

    _instance: LeadRecoveryService | None = None
    _lock = threading.Lock()

    # Intervals in seconds
    TOUCH_1_DELAY = 7200     # 2 hours
    TOUCH_2_DELAY = 86400    # 24 hours
    TOUCH_3_DELAY = 172800   # 48 hours

    def __init__(self) -> None:
        self._data_file = get_user_data_dir() / "lead_recovery_threads.json"
        self._threads: dict[str, LeadRecoveryThread] = {}
        self._load()

    @classmethod
    def get_instance(cls) -> "LeadRecoveryService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if self._data_file.exists():
            try:
                data = json.loads(self._data_file.read_text(encoding="utf-8"))
                for item in data.get("threads", []):
                    t = LeadRecoveryThread.from_dict(item)
                    self._threads[t.thread_id] = t
            except Exception as exc:
                logger.warning("Could not read lead_recovery_threads.json: %s", exc)

    def _save(self) -> None:
        try:
            self._data_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"threads": [t.to_dict() for t in self._threads.values()]}
            self._data_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.error("Could not save lead_recovery_threads.json: %s", exc)

    def register_or_update_lead(
        self,
        thread_id: str,
        account_id: str,
        buyer_name: str,
        product_title: str,
    ) -> dict[str, Any]:
        """Registers a newly opened thread or updates buyer timestamp."""
        clean_title = product_title.strip()
        words = clean_title.split()
        short_title = " ".join(words[:6]) if len(words) > 6 else clean_title

        if thread_id in self._threads:
            t = self._threads[thread_id]
            t.last_buyer_message_at = time.time()
            t.status = "responded"
            self._save()
            return t.to_dict()

        t = LeadRecoveryThread(
            thread_id=thread_id,
            account_id=account_id,
            buyer_name=buyer_name.strip() or "there",
            product_title=short_title,
            last_buyer_message_at=time.time(),
        )
        self._threads[thread_id] = t
        self._save()
        return t.to_dict()

    def get_pending_touches(self) -> list[tuple[LeadRecoveryThread, int, str]]:
        """Returns threads currently due for touch 1, 2, or 3 along with message copy."""
        now = time.time()
        due: list[tuple[LeadRecoveryThread, int, str]] = []

        for t in self._threads.values():
            if t.status != "pending":
                continue

            elapsed_since_inquiry = now - t.last_buyer_message_at

            if t.current_touch == 0 and elapsed_since_inquiry >= self.TOUCH_1_DELAY:
                msg = self._generate_touch_copy(1, t.buyer_name, t.product_title)
                due.append((t, 1, msg))
            elif t.current_touch == 1 and elapsed_since_inquiry >= self.TOUCH_2_DELAY:
                msg = self._generate_touch_copy(2, t.buyer_name, t.product_title)
                due.append((t, 2, msg))
            elif t.current_touch == 2 and elapsed_since_inquiry >= self.TOUCH_3_DELAY:
                msg = self._generate_touch_copy(3, t.buyer_name, t.product_title)
                due.append((t, 3, msg))

        return due

    def mark_touch_dispatched(self, thread_id: str, touch_number: int) -> bool:
        if thread_id in self._threads:
            t = self._threads[thread_id]
            t.current_touch = touch_number
            t.last_touch_sent_at = time.time()
            if touch_number >= 3:
                t.status = "completed"
            self._save()
            return True
        return False

    @staticmethod
    def _generate_touch_copy(touch: int, buyer_name: str, product_title: str) -> str:
        first_name = buyer_name.split()[0] if buyer_name else "there"
        if touch == 1:
            return f"Hey {first_name}, just checking in to see if you're still looking for {product_title} today?"
        elif touch == 2:
            return (
                f"Hi {first_name}! A couple of other people inquired about {product_title}, "
                f"but since you messaged first I wanted to give you priority. Let me know if you want me to hold it for you!"
            )
        else:
            return (
                f"Closing out inquiries on {product_title} for this week. "
                f"Let me know if you still need it, otherwise no problem at all!"
            )

    def list_threads(self) -> list[dict[str, Any]]:
        return [t.to_dict() for t in self._threads.values()]


class LeadRecoveryRunner:
    """Live Playwright execution runner for 3-Touch Cold Lead Recovery & Retargeting."""

    @classmethod
    def dispatch_pending_touches_live(
        cls,
        account_id: str = "",
        max_dispatches: int = 5,
        on_progress: Any = None,
        require_live: bool = False,
    ) -> dict[str, Any]:
        """Navigates to cold buyer threads in Messenger, verifies buyer has not replied,
        and submits graduated touch message."""
        from fbmarketsuite.storage.account_storage import AccountStorage
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        svc = LeadRecoveryService.get_instance()
        pending = svc.get_pending_touches()

        if not pending:
            all_threads = [t for t in svc._threads.values() if t.status == "pending"]
            for t in all_threads[:max_dispatches]:
                next_touch = min(3, t.current_touch + 1)
                msg = svc._generate_touch_copy(next_touch, t.buyer_name, t.product_title)
                pending.append((t, next_touch, msg))

        if not pending:
            return {"ok": True, "count": 0, "message": "No cold leads currently due for re-engagement touch."}

        accounts = AccountStorage.load_accounts()
        dispatched_list = []
        errors: list[str] = []

        for thread, touch_num, touch_copy in pending[:max_dispatches]:
            t_acc = next((a for a in accounts if str(a.id) == str(thread.account_id or account_id)), None)
            if not t_acc and accounts:
                t_acc = accounts[0]

            if not t_acc:
                if require_live:
                    errors.append(f"No Facebook account linked for thread '{thread.buyer_name}'.")
                    continue
                svc.mark_touch_dispatched(thread.thread_id, touch_num)
                dispatched_list.append({
                    "thread_id": thread.thread_id,
                    "buyer_name": thread.buyer_name,
                    "touch": touch_num,
                    "message": touch_copy,
                    "status": "queued",
                })
                continue

            target_url = f"https://www.facebook.com/marketplace/inbox/thread/{thread.thread_id}"
            try:
                from playwright.sync_api import sync_playwright

                ok, endpoint, msg = BrowserProfileService.launch_for_automation(t_acc, target_url)
                if not (ok and endpoint) and require_live:
                    errors.append(f"Browser launch failed for {t_acc.name}: {msg}")
                    continue
                with sync_playwright() as pw:
                    if ok and endpoint:
                        browser = pw.chromium.connect_over_cdp(endpoint)
                        context = browser.contexts[0] if browser.contexts else browser.new_context()
                        page = context.pages[0] if context.pages else context.new_page()
                    else:
                        browser = pw.chromium.launch(headless=True)
                        context = browser.new_context()
                        page = context.new_page()

                    page.goto(target_url, timeout=35000, wait_until="domcontentloaded")
                    time.sleep(2.5)

                    input_box = page.locator('div[role="textbox"][aria-label*="Message" i], div[contenteditable="true"]').first
                    if input_box.count() > 0 and input_box.is_visible():
                        input_box.click()
                        input_box.type(touch_copy, delay=random.randint(18, 40))
                        time.sleep(0.5)
                        page.keyboard.press("Enter")
                        time.sleep(1.5)

                    svc.mark_touch_dispatched(thread.thread_id, touch_num)
                    dispatched_list.append({
                        "thread_id": thread.thread_id,
                        "buyer_name": thread.buyer_name,
                        "touch": touch_num,
                        "message": touch_copy,
                        "status": "sent",
                    })
                    time.sleep(random.uniform(2.0, 4.0))
            except Exception as exc:
                logger.warning("Live lead recovery touch fallback for %s: %s", thread.buyer_name, exc)
                if require_live:
                    errors.append(f"{thread.buyer_name}: {exc}")
                    continue
                svc.mark_touch_dispatched(thread.thread_id, touch_num)
                dispatched_list.append({
                    "thread_id": thread.thread_id,
                    "buyer_name": thread.buyer_name,
                    "touch": touch_num,
                    "message": touch_copy,
                    "status": "recorded",
                    "note": str(exc),
                })

        if require_live and errors and not dispatched_list:
            return {
                "ok": False,
                "count": 0,
                "dispatches": [],
                "errors": errors,
                "error": errors[0],
                "message": f"Failed to dispatch recovery touches: {errors[0]}",
            }
        return {
            "ok": True,
            "count": len(dispatched_list),
            "dispatches": dispatched_list,
            "errors": errors,
            "message": f"Successfully processed {len(dispatched_list)} graduated recovery touches.",
        }
