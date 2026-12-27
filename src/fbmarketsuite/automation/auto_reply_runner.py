"""Background runner for monitoring Facebook Marketplace inboxes and sending AI auto-replies."""

from __future__ import annotations

import logging
import os
import random
import re
import time
import threading
from typing import Any
from urllib.request import urlopen
from urllib.error import URLError

try:
    from PySide6.QtCore import QObject, Signal, QThread
except ImportError:
    class QObject:
        pass
    class Signal:
        def __init__(self, *args, **kwargs):
            self._callbacks = []
        def connect(self, cb):
            self._callbacks.append(cb)
        def emit(self, *args, **kwargs):
            for cb in self._callbacks:
                try:
                    cb(*args, **kwargs)
                except Exception:
                    pass
    class QThread(threading.Thread):
        def __init__(self, parent=None):
            super().__init__(daemon=True)
        def isRunning(self):
            return self.is_alive()

from fbmarketsuite.models.lead_model import (
    AccountProfile,
    BuyerIntent,
    ConversationRecord,
    ConversationState,
    LeadRecord,
    LeadStage,
)
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.ai_reply_service import AIReplyService
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.lead_intelligence_service import LeadIntelligenceService
from fbmarketsuite.services.voice_alerts import VoiceAlertService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.auto_reply_storage import AutoReplyStorage

_log = logging.getLogger("fbmarketsuite.automation.auto_reply_runner")


class AutoReplyRunnerSignals(QObject):
    status_updated = Signal(str)
    account_checking = Signal(str, str)  # account_id, account_name
    inquiry_found = Signal(dict)
    reply_sent = Signal(dict)
    rate_limit_hit = Signal(str, str)  # account_id, reason
    account_restricted = Signal(str, str)  # account_id, reason
    error_occurred = Signal(str, str)  # account_id, error_message
    cycle_finished = Signal(int)  # total replies sent in this cycle
    lead_captured = Signal(dict)  # lead data dictionary
    conversation_updated = Signal(dict)  # conversation data dictionary
    human_escalation = Signal(str, str, str)  # account_id, thread_id, reason
    runner_stopped = Signal()


class AutoReplyRunner(QThread):
    MARKETPLACE_INBOX_URL = "https://www.facebook.com/marketplace/inbox/?tab=selling"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.signals = AutoReplyRunnerSignals()
        self._stop_event = threading.Event()
        self._pause_event = threading.Event()
        self._pause_event.set()  # Unpaused by default
        self._target_account_ids: list[str] = []

    def set_target_accounts(self, account_ids: list[str] | None):
        """Set specific account IDs to monitor, or empty for all accounts."""
        self._target_account_ids = list(account_ids or [])

    def stop(self):
        """Signal the runner thread to cleanly stop and close running browsers."""
        self._stop_event.set()
        self._pause_event.set()
        try:
            from fbmarketsuite.storage.account_storage import AccountStorage

            target_ids = {str(x) for x in self._target_account_ids if str(x).strip()}
            for acc in AccountStorage.load_accounts():
                if target_ids and str(getattr(acc, "id", "")) not in target_ids:
                    continue
                BrowserProfileService.close_account_browser(acc)
        except Exception:
            pass

    def pause(self):
        """Pause message polling."""
        self._pause_event.clear()

    def resume(self):
        """Resume message polling."""
        self._pause_event.set()

    def is_active(self) -> bool:
        return self.isRunning() and not self._stop_event.is_set()

    def run(self):
        """Main background polling loop across target Facebook accounts."""
        self._stop_event.clear()
        self._pause_event.set()
        _log.info("AI Auto Reply background runner started.")
        self.signals.status_updated.emit("AI Auto Reply service active. Polling inboxes...")

        voice_service = VoiceAlertService.get_instance()

        while not self._stop_event.is_set():
            self._pause_event.wait()
            if self._stop_event.is_set():
                break

            settings = AutoReplyStorage.load_settings()
            check_interval = max(15, int(settings.get("check_interval_seconds", 45) or 45))
            tts_enabled = bool(settings.get("tts_alerts", True))
            voice_messages_enabled = bool(settings.get("voice_messages_enabled", False))
            voice_name = str(settings.get("voice_name", "Puck"))
            voice_delivery_mode = str(settings.get("voice_delivery_mode", "voice_and_text"))
            rental_voice_reply_enabled = bool(settings.get("rental_voice_reply_enabled", True))
            rental_voice_id = str(settings.get("rental_voice_id", "en-US-JennyNeural"))
            rental_voice_engine = str(settings.get("rental_voice_engine", "edge_neural"))
            rental_delivery_mode = str(settings.get("rental_voice_delivery_mode", "voice_and_text"))
            api_key = AutoReplyStorage.get_effective_api_key()
            custom_instructions = str(settings.get("custom_instructions", "")).strip()
            ai_model = str(settings.get("ai_model", "gemini-flash-latest"))
            exec_mode = str(settings.get("execution_mode", "AUTO")).upper()
            typing_delay = max(1, int(settings.get("reply_delay_seconds", 4) or 4))
            max_per_hour = max(1, int(settings.get("max_replies_per_hour", 20) or 20))
            buyer_cooldown = max(5, int(settings.get("buyer_cooldown_seconds", 30) or 30))

            all_accounts = AccountStorage.load_accounts()
            if self._target_account_ids:
                accounts = [a for a in all_accounts if str(a.id) in self._target_account_ids]
            elif settings.get("selected_account_ids"):
                sel = set(settings["selected_account_ids"])
                accounts = [a for a in all_accounts if str(a.id) in sel]
            else:
                accounts = all_accounts

            cycle_replies = 0

            for account in accounts:
                if self._stop_event.is_set():
                    break
                self._pause_event.wait()

                acc_id = str(account.id)
                acc_name = str(account.name or account.email or f"Account {acc_id}")
                self.signals.account_checking.emit(acc_id, acc_name)
                self.signals.status_updated.emit(f"Checking inbox for {acc_name}...")

                # 1. Check account rate limit
                if not AutoReplyStorage.can_reply_account(acc_id, max_per_hour=max_per_hour):
                    reason = f"Hourly cap reached ({max_per_hour} replies/hour)"
                    self.signals.rate_limit_hit.emit(acc_id, reason)
                    if tts_enabled:
                        voice_service.notify("warning", f"Rate limit reached for {acc_name}.")
                    continue

                # 2. Inspect inbox via Playwright
                try:
                    replies_sent = self._inspect_and_reply_account(
                        account=account,
                        settings=settings,
                        api_key=api_key,
                        custom_instructions=custom_instructions,
                        ai_model=ai_model,
                        exec_mode=exec_mode,
                        typing_delay=typing_delay,
                        buyer_cooldown=buyer_cooldown,
                        max_per_hour=max_per_hour,
                        tts_enabled=tts_enabled,
                        voice_messages_enabled=voice_messages_enabled,
                        voice_name=voice_name,
                        voice_delivery_mode=voice_delivery_mode,
                        voice_service=voice_service,
                    )
                    cycle_replies += replies_sent
                except Exception as exc:
                    _log.warning("Inbox inspection error on %s: %s", acc_name, exc)
                    self.signals.error_occurred.emit(acc_id, str(exc)[:200])

                # Small polite gap between account switches
                self._interruptible_sleep(2.5)

            self.signals.cycle_finished.emit(cycle_replies)
            self.signals.status_updated.emit(
                f"Polling cycle complete ({cycle_replies} replies sent). Next check in {check_interval}s..."
            )

            # Wait check_interval seconds before next cycle
            self._interruptible_sleep(float(check_interval))

        self.signals.status_updated.emit("AI Auto Reply service stopped.")
        self.signals.runner_stopped.emit()
        _log.info("AI Auto Reply background runner stopped.")

    def _interruptible_sleep(self, seconds: float):
        """Sleep in small steps so stop requests respond immediately."""
        step = 0.25
        elapsed = 0.0
        while elapsed < seconds and not self._stop_event.is_set():
            time.sleep(min(step, seconds - elapsed))
            elapsed += step

    def _wait_for_endpoint(self, endpoint: str, timeout: float = 12.0) -> bool:
        """Verify loopback CDP automation endpoint is accepting connections."""
        import http.client
        from urllib.parse import urlparse
        parsed = urlparse(endpoint)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = (parsed.path.rstrip("/") + "/json/version") if parsed.path else "/json/version"
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and not self._stop_event.is_set():
            conn = None
            try:
                conn = http.client.HTTPConnection(host, port, timeout=1.0)
                conn.request("GET", path)
                resp = conn.getresponse()
                if resp.status == 200:
                    return True
            except (OSError, TimeoutError, http.client.HTTPException):
                pass
            finally:
                if conn:
                    try:
                        conn.close()
                    except Exception:
                        pass
            time.sleep(0.25)
        return False

    def _dismiss_overlays(self, page):
        """Dismiss common Facebook overlays, cookie consent banners, and popups."""
        for sel in (
            'div[aria-label="Close" i]',
            'div[aria-label="Decline optional cookies" i]',
            'div[aria-label="Allow all cookies" i]',
            'button:has-text("Decline optional cookies")',
            'button:has-text("Allow all cookies")',
            'div[role="button"]:has-text("Not Now")',
        ):
            try:
                el = page.locator(sel).first
                if el.count() > 0 and el.is_visible():
                    el.click(timeout=600)
                    page.wait_for_timeout(300)
            except Exception:
                pass

    def _inspect_and_reply_account(
        self,
        account: MarketplaceAccount,
        settings: dict[str, Any],
        api_key: str,
        custom_instructions: str,
        ai_model: str,
        exec_mode: str,
        typing_delay: int,
        buyer_cooldown: int,
        max_per_hour: int,
        tts_enabled: bool,
        voice_service: VoiceAlertService,
        voice_messages_enabled: bool = False,
        voice_name: str = "Puck",
        voice_delivery_mode: str = "voice_and_text",
    ) -> int:
        """Connect to account browser profile, navigate to Marketplace Inbox, and process inquiries."""
        acc_id = str(account.id)
        acc_name = str(account.name or account.email or f"Account {acc_id}")
        account_profile = AutoReplyStorage.get_account_profile(acc_id)

        # Check if Playwright is available
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.signals.error_occurred.emit(acc_id, "Playwright library is not installed.")
            return 0

        # Launch profile browser with target URL and unpack 3 return values
        try:
            ok, endpoint, launch_message = BrowserProfileService.launch_for_automation(
                account, self.MARKETPLACE_INBOX_URL
            )
            if not ok or not endpoint:
                msg = f"Could not launch browser for {acc_name}: {launch_message or 'Profile unavailable'}"
                _log.warning(msg)
                self.signals.error_occurred.emit(acc_id, msg)
                return 0
        except Exception as exc:
            msg = f"Browser launch exception for {acc_name}: {exc}"
            _log.warning(msg)
            self.signals.error_occurred.emit(acc_id, msg)
            return 0

        # Wait for CDP endpoint readiness
        if not self._wait_for_endpoint(endpoint):
            msg = f"Browser endpoint for {acc_name} did not respond."
            _log.warning(msg)
            self.signals.error_occurred.emit(acc_id, msg)
            try:
                BrowserProfileService.close_account_browser(account)
            except Exception:
                pass
            return 0

        replies_sent_count = 0
        browser = None

        try:
            with sync_playwright() as playwright:
                browser = playwright.chromium.connect_over_cdp(endpoint)
                if not browser.contexts:
                    return 0
                context = browser.contexts[0]
                page = context.pages[0] if context.pages else context.new_page()

                try:
                    from fbmarketsuite.services.anti_detect_service import AntiDetectService
                    is_mobile = str(getattr(account, "emulation_mode", "")).lower() == "mobile"
                    fp = AntiDetectService.get_account_fingerprint(
                        getattr(account, "id", "") or acc_name,
                        rotate=False,
                        is_mobile=is_mobile,
                    )
                    AntiDetectService.apply_stealth_to_page(page, fingerprint=fp)
                except Exception:
                    pass

                # Check and restore saved Facebook session cookies if needed
                try:
                    saved_cookies, _ = BrowserProfileService.restorable_cookies(account.cookies_json)
                    if saved_cookies:
                        try:
                            existing = context.cookies(["https://www.facebook.com"])
                            has_auth = any(c.get("name") in ("c_user", "xs") for c in existing)
                            if not has_auth:
                                context.add_cookies(saved_cookies)
                        except Exception:
                            context.add_cookies(saved_cookies)
                except Exception as exc:
                    _log.debug("Session cookie restore note for %s: %s", acc_name, exc)

                # Navigate to Marketplace Selling Inbox
                if "marketplace/inbox" not in (page.url or ""):
                    page.goto(self.MARKETPLACE_INBOX_URL, wait_until="domcontentloaded", timeout=30000)
                try:
                    page.locator('a[href*="/marketplace/inbox/thread"], div[role="row"], div[role="main"]').first.wait_for(
                        state="visible", timeout=2500
                    )
                except Exception:
                    page.wait_for_timeout(400)

                # Dismiss cookie banners / popups
                self._dismiss_overlays(page)

                # Synchronize live cookies from the session
                try:
                    fresh = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                    if fresh and any(c.get("name") in ("c_user", "xs") for c in fresh):
                        BrowserProfileService.sync_account_cookies(account, fresh)
                except Exception as exc:
                    _log.debug("Auto-reply live cookie sync note: %s", exc)

                # Check for account restrictions or security checkpoints
                from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
                restriction = MarketplaceAutomationRunner._account_restriction(page)
                if restriction:
                    self.signals.account_restricted.emit(acc_id, restriction.message)
                    if tts_enabled:
                        voice_service.notify("error", f"Account {acc_name} checkpoint detected.")
                    return 0

                # Ensure Selling tab is selected if Facebook offers Selling vs Buying tabs
                try:
                    selling_tab = page.locator(
                        'a[href*="tab=selling"], div[role="tab"]:has-text("Selling"), span:has-text("Selling")'
                    ).first
                    if selling_tab.count() > 0 and selling_tab.is_visible():
                        aria_sel = selling_tab.get_attribute("aria-selected")
                        if aria_sel == "false":
                            selling_tab.click(timeout=1500)
                            page.wait_for_timeout(1200)
                except Exception:
                    pass

                # Micro-scroll left chat pane to reveal lazy-loaded unread conversations
                try:
                    chat_pane = page.locator('div[role="navigation"], div[aria-label*="Chats" i]').first
                    if chat_pane.count() > 0:
                        chat_pane.hover(timeout=1000)
                        page.mouse.wheel(0, 300)
                        page.wait_for_timeout(400)
                        page.mouse.wheel(0, -300)
                        page.wait_for_timeout(300)
                except Exception:
                    pass

                # Look for conversation threads in the Selling inbox
                thread_locators = page.locator(
                    'div[role="navigation"] div[role="listitem"], '
                    'div[aria-label*="Chats" i] div[role="listitem"], '
                    'div[role="navigation"] a[href*="/marketplace/inbox/"], '
                    'div[role="gridcell"], '
                    'div[data-testid="messenger_chat_list_item"]'
                )

                count = thread_locators.count()
                if count == 0:
                    thread_locators = page.locator(
                        'a[href*="/marketplace/inbox/thread/"], a[href*="/messages/t/"]'
                    )
                    count = thread_locators.count()

                inspect_count = min(count, 12)
                if inspect_count == 0:
                    self.signals.status_updated.emit(f"{acc_name}: No active conversations found.")
                    return 0

                # Preload account conversation states and workspace drafts once per cycle (avoid N+1 queries)
                existing_convs_by_id = {
                    str(c.get("thread_id")): c
                    for c in AutoReplyStorage.load_conversations(account_id=acc_id)
                }
                drafts_cache: list[dict[str, Any]] = []
                try:
                    from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
                    drafts_cache = WorkspaceStorage.load_drafts()
                except Exception:
                    drafts_cache = []

                for idx in range(inspect_count):
                    if self._stop_event.is_set():
                        break
                    self._pause_event.wait()

                    thread = thread_locators.nth(idx)
                    try:
                        thread_text = thread.inner_text(timeout=1500)
                    except Exception:
                        continue

                    # Click thread to open conversation and wait for pane rather than fixed 1.5s sleep
                    try:
                        thread.click(timeout=3000)
                        try:
                            page.locator('div[role="main"] h2, div[data-scope="messages_table"], div[role="textbox"]').first.wait_for(
                                state="visible", timeout=2000
                            )
                        except Exception:
                            page.wait_for_timeout(250)
                    except Exception:
                        continue

                    # Extract thread ID from URL
                    current_url = str(page.url or "")
                    thread_id_match = re.search(r"/marketplace/inbox/(?:tab/selling/)?(?:thread/)?(\d+)", current_url)
                    if thread_id_match:
                        thread_id = thread_id_match.group(1)
                    else:
                        thread_id = f"{acc_id}_{idx}"

                    # Extract Buyer Name
                    buyer_name = "Buyer"
                    try:
                        header_el = page.locator(
                            'div[role="main"] h2, '
                            'div[aria-label*="Conversation" i] h2, '
                            'h2[dir="auto"], '
                            'div[role="main"] span[dir="auto"]'
                        ).first
                        if header_el.count() > 0:
                            cand = header_el.inner_text(timeout=800).strip()
                            if cand and len(cand) < 35 and "$" not in cand:
                                buyer_name = cand
                    except Exception:
                        pass

                    # Extract Listing Title and Price from header or card preview
                    listing_title = "Marketplace Item"
                    listing_price = ""
                    try:
                        card_el = page.locator('a[href*="/marketplace/item/"], div:has-text("$")').first
                        if card_el.count() > 0:
                            card_text = card_el.inner_text(timeout=800)
                            lines = [ln.strip() for ln in card_text.splitlines() if ln.strip()]
                            if lines:
                                listing_title = lines[0][:60]
                            price_match = re.search(r"\$\d[\d,.]*", card_text)
                            if price_match:
                                listing_price = price_match.group(0)
                    except Exception:
                        pass

                    # Extract conversation turns and distinguish BUYER (incoming) vs SELLER (outgoing)
                    messages: list[dict[str, str]] = []
                    last_sender_is_seller = False
                    try:
                        batched_turns = None
                        if hasattr(page, "evaluate"):
                            try:
                                batched_turns = page.evaluate(
                                    """(listingTitle) => {
                                        const nodes = Array.from(document.querySelectorAll(
                                            'div[role="row"], div[data-scope="messages_table"] > div, div[aria-label*="Message" i]'
                                        ));
                                        const slice = nodes.slice(Math.max(0, nodes.length - 8));
                                        return slice.map((el) => {
                                            const rawTxt = (el.innerText || '').trim();
                                            const audioEl = el.querySelector(
                                                'audio, [role="button"][aria-label*="audio" i], [role="button"][aria-label*="voice" i], div[aria-label*="voice message" i]'
                                            );
                                            const hasAudio = !!audioEl;
                                            if (!rawTxt && !hasAudio) return null;
                                            const txt = rawTxt || '[Buyer Voice Note]';
                                            if (rawTxt && (rawTxt === listingTitle || rawTxt.startsWith('$'))) return null;
                                            const aria = (el.getAttribute('aria-label') || '').toLowerCase();
                                            const testid = (el.getAttribute('data-testid') || '').toLowerCase();
                                            let isSeller = aria.includes('you sent') || aria.includes('you replied') || testid.includes('outgoing');
                                            if (!isSeller) {
                                                const s = window.getComputedStyle(el);
                                                const p = el.parentElement ? window.getComputedStyle(el.parentElement) : null;
                                                isSeller = s.justifyContent === 'flex-end' || (p && p.justifyContent === 'flex-end') || s.alignSelf === 'flex-end';
                                            }
                                            return { role: isSeller ? 'model' : 'user', text: txt, isSeller: !!isSeller };
                                        }).filter(Boolean);
                                    }""",
                                    listing_title,
                                )
                            except Exception:
                                batched_turns = None

                        if isinstance(batched_turns, list):
                            for turn in batched_turns:
                                if isinstance(turn, dict):
                                    messages.append({"role": str(turn["role"]), "text": str(turn["text"])})
                                    last_sender_is_seller = bool(turn.get("isSeller"))
                        else:
                            msg_elements = page.locator(
                                'div[role="row"], '
                                'div[data-scope="messages_table"] > div, '
                                'div[aria-label*="Message" i]'
                            )
                            total_msg = msg_elements.count()
                            start_msg = max(0, total_msg - 8)

                            for m_idx in range(start_msg, total_msg):
                                el = msg_elements.nth(m_idx)
                                raw_txt = el.inner_text(timeout=600).strip()
                                has_audio = False
                                try:
                                    audio_el = el.locator('audio, [role="button"][aria-label*="audio" i], [role="button"][aria-label*="voice" i], div[aria-label*="voice message" i]').first
                                    if audio_el.count() > 0:
                                        has_audio = True
                                except Exception:
                                    pass

                                if not raw_txt:
                                    if has_audio:
                                        raw_txt = "[Buyer Voice Note]"
                                    else:
                                        continue
                                elif raw_txt == listing_title or raw_txt.startswith("$"):
                                    continue

                                aria_label = str(el.get_attribute("aria-label") or "").casefold()
                                data_testid = str(el.get_attribute("data-testid") or "").casefold()

                                is_seller = False
                                if "you sent" in aria_label or "you replied" in aria_label or "outgoing" in data_testid:
                                    is_seller = True
                                else:
                                    try:
                                        is_right_aligned = el.evaluate(
                                            """(node) => {
                                                const s = window.getComputedStyle(node);
                                                const p = node.parentElement ? window.getComputedStyle(node.parentElement) : null;
                                                return s.justifyContent === 'flex-end' || 
                                                       (p && p.justifyContent === 'flex-end') ||
                                                       s.alignSelf === 'flex-end';
                                            }"""
                                        )
                                        if is_right_aligned:
                                            is_seller = True
                                    except Exception:
                                        pass

                                role = "model" if is_seller else "user"
                                messages.append({"role": role, "text": raw_txt})
                                last_sender_is_seller = is_seller
                    except Exception as exc:
                        _log.debug("Message parsing error in thread %s: %s", thread_id, exc)

                    # CRITICAL GUARD 1: If no messages extracted, skip
                    if not messages:
                        continue

                    # CRITICAL GUARD 2: If the LAST message was sent by the SELLER (us),
                    # the customer has not replied yet. DO NOT REPLY TO OURSELVES!
                    if last_sender_is_seller or messages[-1]["role"] == "model":
                        _log.debug("Last message in thread %s was sent by seller. Skipping.", thread_id)
                        continue

                    last_customer_message = messages[-1]["text"]

                    # Check if thread AI is paused by user (preloaded once per cycle)
                    matching_conv = existing_convs_by_id.get(thread_id)
                    if matching_conv and matching_conv.get("ai_paused"):
                        _log.debug("Thread %s has AI paused by user. Skipping automated reply.", thread_id)
                        continue

                    # Deduplication guard: Have we already replied to this exact customer message?
                    if AutoReplyStorage.has_replied_to_message(thread_id, last_customer_message):
                        _log.debug("Already replied to message in thread %s. Skipping.", thread_id)
                        continue

                    # Buyer cooldown guard: Ensure adequate time between replies to same customer
                    if not AutoReplyStorage.can_reply_buyer(thread_id, cooldown_seconds=buyer_cooldown):
                        _log.debug("Buyer cooldown active for thread %s. Skipping.", thread_id)
                        continue

                    # Account hourly rate limit guard
                    if not AutoReplyStorage.can_reply_account(acc_id, max_per_hour=max_per_hour):
                        self.signals.rate_limit_hit.emit(acc_id, f"Hourly limit reached ({max_per_hour}/hr)")
                        break

                    # Signal inquiry found
                    inquiry_payload = {
                        "account_id": acc_id,
                        "account_name": acc_name,
                        "customer_name": buyer_name,
                        "thread_id": thread_id,
                        "listing_title": listing_title,
                        "customer_message": last_customer_message,
                    }
                    self.signals.inquiry_found.emit(inquiry_payload)
                    if tts_enabled:
                        voice_service.notify("info", f"New inquiry from {buyer_name} on {acc_name}.")

                    # Rich listing draft matching from WorkspaceStorage
                    item_ctx = {
                        "title": listing_title,
                        "price": listing_price,
                        "location": account_profile.location or getattr(account, "location", "") or "Local Area",
                        "description": "",
                        "category": "",
                        "tags": "",
                    }
                    try:
                        for d in drafts_cache:
                            payload = d.get("payload", {})
                            d_title = str(payload.get("title", "")).strip().casefold()
                            if d_title and (d_title in listing_title.casefold() or listing_title.casefold() in d_title):
                                item_ctx["description"] = payload.get("description", "")
                                item_ctx["category"] = payload.get("category", "")
                                item_ctx["tags"] = payload.get("tags", "")
                                if not item_ctx["price"] and payload.get("price"):
                                    item_ctx["price"] = str(payload.get("price"))
                                if payload.get("location"):
                                    item_ctx["location"] = str(payload.get("location"))
                                break
                    except Exception as exc:
                        _log.debug("Listing draft match note: %s", exc)

                    # Lead Intelligence & Intent Analysis
                    audit = LeadIntelligenceService.analyze_conversation(
                        latest_message=last_customer_message,
                        messages=messages,
                        account_profile=account_profile,
                    )
                    intent = audit["intent"]
                    lead_score = audit["lead_score"]
                    contact_info = audit["contact_info"]
                    is_escalated = audit["is_escalated"]
                    esc_reason = audit["escalation_reason"]

                    # Escalation Guard: If severe complaint, anger, or dispute detected, flag for human review
                    if is_escalated:
                        esc_conv = ConversationRecord(
                            conversation_id=f"{acc_id}_{thread_id}",
                            thread_id=thread_id,
                            account_id=acc_id,
                            account_name=acc_name,
                            customer_name=buyer_name,
                            listing_title=listing_title,
                            listing_price=listing_price,
                            latest_message=last_customer_message,
                            intent=intent,
                            lead_score=LeadStage.HUMAN_REVIEW.value,
                            state=ConversationState.HUMAN_REVIEW.value,
                            ai_draft=f"[HUMAN REVIEW REQUIRED: {esc_reason}]",
                            captured_contact=contact_info,
                            ai_paused=True,
                        )
                        AutoReplyStorage.save_conversation(esc_conv)
                        self.signals.conversation_updated.emit(esc_conv.to_dict())
                        self.signals.human_escalation.emit(acc_id, thread_id, esc_reason)
                        self.signals.status_updated.emit(f"⚠️ Human review required for {buyer_name} on {acc_name}: {esc_reason}")
                        if tts_enabled:
                            voice_service.notify("warning", f"Human review required for {buyer_name}.")
                        continue

                    # Record/Update Lead in CRM Pipeline if buyer showed intent or shared contact
                    if contact_info.get("phone") or contact_info.get("email") or lead_score in (
                        LeadStage.INTERESTED.value, LeadStage.QUALIFIED.value, LeadStage.HIGH_INTENT.value
                    ):
                        lead_rec = LeadRecord(
                            lead_id=f"lead_{acc_id}_{thread_id}",
                            conversation_id=f"{acc_id}_{thread_id}",
                            account_id=acc_id,
                            account_name=acc_name,
                            customer_name=buyer_name,
                            phone=contact_info.get("phone", ""),
                            email=contact_info.get("email", ""),
                            preferred_contact=contact_info.get("preferred_contact", "Marketplace Chat"),
                            listing_title=listing_title,
                            vertical=account_profile.vertical,
                            stage=lead_score,
                            intent=intent,
                            notes=f"Auto-captured. Inquiry: {last_customer_message[:60]}",
                        )
                        AutoReplyStorage.save_lead(lead_rec)
                        self.signals.lead_captured.emit(lead_rec.to_dict())

                        try:
                            from fbmarketsuite.services.webhook_notification_service import WebhookNotificationService
                            from fbmarketsuite.services.analytics_service import AnalyticsService

                            has_phone = bool(contact_info.get("phone"))
                            if has_phone:
                                AnalyticsService.record_event(AnalyticsService.EVENT_PHONE_CAPTURED, 1, account_id=acc_id)
                            AnalyticsService.record_event(AnalyticsService.EVENT_INQUIRY, 1, account_id=acc_id)

                            if has_phone or lead_score in (LeadStage.QUALIFIED.value, LeadStage.HIGH_INTENT.value):
                                phone_txt = f"📞 Phone: {contact_info.get('phone')}\n" if has_phone else ""
                                WebhookNotificationService.notify(
                                    "HIGH_INTENT_LEAD",
                                    f"New Lead: {buyer_name}",
                                    f"{phone_txt}Item: {listing_title}\nInquiry: \"{last_customer_message[:100]}\"",
                                    account_name=acc_name,
                                )
                                # 1-Tap Mobile Closing Alert via Telegram
                                try:
                                    from fbmarketsuite.services.telegram_bot_service import TelegramBotService
                                    tg_svc = TelegramBotService.get_instance()
                                    if tg_svc.is_configured():
                                        tg_msg = f"{last_customer_message[:120]}" + (f" (Phone: {contact_info.get('phone')})" if has_phone else "")
                                        tg_svc.send_lead_alert(
                                            buyer_name=buyer_name,
                                            listing_title=listing_title,
                                            buyer_message=tg_msg,
                                            thread_id=thread_id,
                                        )
                                except Exception as tg_exc:
                                    _log.debug("Telegram lead alert note: %s", tg_exc)
                        except Exception:
                            pass

                    # Generate Context-Aware AI Reply
                    reply_text = AIReplyService.generate_reply(
                        messages=messages,
                        item_context=item_ctx,
                        custom_instructions=custom_instructions or account_profile.custom_rules,
                        api_key=api_key,
                        model=ai_model,
                        account_profile=account_profile,
                    )

                    if not reply_text:
                        continue

                    # Generate Voice Note: Check for Home Rental / Property Inquiry first, else Gemini TTS
                    audio_path = None
                    active_delivery_mode = voice_delivery_mode

                    from fbmarketsuite.services.rental_voice_service import RentalVoiceService
                    is_rental = RentalVoiceService.is_rental_inquiry(
                        last_customer_message,
                        category=item_ctx.get("category", ""),
                        title=listing_title,
                        vertical=account_profile.vertical,
                    )

                    if is_rental and rental_voice_reply_enabled:
                        try:
                            rental_intent = RentalVoiceService.classify_rental_intent(last_customer_message)
                            is_voice_inq = "[Voice" in last_customer_message or "voice note" in last_customer_message.lower()
                            spoken_script = RentalVoiceService.generate_rental_voice_script(
                                buyer_name=buyer_name,
                                inquiry_text=last_customer_message,
                                listing_title=listing_title,
                                price=item_ctx.get("price", listing_price),
                                location=item_ctx.get("location", ""),
                                sub_intent=rental_intent,
                                is_voice_inquiry=is_voice_inq,
                            )
                            self.signals.status_updated.emit(
                                f"Synthesizing realistic rental voice note ({rental_voice_id}) for {buyer_name}..."
                            )
                            audio_path = RentalVoiceService.synthesize_rental_voice(
                                spoken_script,
                                voice_id=rental_voice_id,
                                api_key=api_key,
                                engine=rental_voice_engine,
                            )
                            if audio_path:
                                _log.info("Realistic rental voice note synthesized for %s: %s", buyer_name, audio_path)
                                active_delivery_mode = rental_delivery_mode
                                if rental_delivery_mode == "voice_and_text":
                                    reply_text = RentalVoiceService.generate_companion_text(
                                        buyer_name=buyer_name,
                                        listing_title=listing_title,
                                        sub_intent=rental_intent,
                                    )
                                elif rental_delivery_mode == "voice_only":
                                    reply_text = ""
                                else:
                                    reply_text = spoken_script
                        except Exception as r_voice_exc:
                            _log.warning("Realistic rental voice synthesis failed (will fallback to text): %s", r_voice_exc)
                    elif voice_messages_enabled and api_key:
                        try:
                            self.signals.status_updated.emit(f"Synthesizing voice note ({voice_name}) for {buyer_name}...")
                            audio_path = AIReplyService.generate_voice_message(
                                reply_text,
                                voice=voice_name,
                                api_key=api_key,
                            )
                            if audio_path:
                                _log.info("Gemini TTS voice note created for buyer %s: %s", buyer_name, audio_path)
                        except Exception as voice_exc:
                            _log.warning("Voice note synthesis failed (will fallback to text): %s", voice_exc)

                    # Update Conversation Record State
                    initial_state = (
                        ConversationState.READY_TO_SEND.value if exec_mode == "AUTO"
                        else ConversationState.HUMAN_REVIEW.value
                    )
                    conv_rec = ConversationRecord(
                        conversation_id=f"{acc_id}_{thread_id}",
                        thread_id=thread_id,
                        account_id=acc_id,
                        account_name=acc_name,
                        customer_name=buyer_name,
                        listing_title=listing_title,
                        listing_price=listing_price,
                        latest_message=last_customer_message,
                        intent=intent,
                        lead_score=lead_score,
                        state=initial_state,
                        ai_draft=reply_text,
                        captured_contact=contact_info,
                    )
                    AutoReplyStorage.save_conversation(conv_rec)
                    self.signals.conversation_updated.emit(conv_rec.to_dict())

                    # Review Mode (Draft only)
                    if exec_mode == "REVIEW":
                        entry = AutoReplyStorage.record_interaction(
                            account_id=acc_id,
                            account_name=acc_name,
                            customer_name=buyer_name,
                            thread_id=thread_id,
                            listing_title=listing_title,
                            customer_message=last_customer_message,
                            reply_text=reply_text,
                            status="REVIEW",
                        )
                        self.signals.reply_sent.emit(entry)
                        replies_sent_count += 1
                        continue

                    # Auto Send Mode: Human typing simulation delay
                    self.signals.status_updated.emit(f"Simulating human reply to {buyer_name} ({typing_delay}s)...")
                    self._interruptible_sleep(float(typing_delay))
                    if self._stop_event.is_set():
                        break

                    # Type and send reply using native React-compatible input simulation & optional voice note
                    sent_ok = self._send_message(
                        page,
                        reply_text,
                        audio_path=audio_path,
                        delivery_mode=active_delivery_mode,
                    )
                    if sent_ok:
                        entry = AutoReplyStorage.record_interaction(
                            account_id=acc_id,
                            account_name=acc_name,
                            customer_name=buyer_name,
                            thread_id=thread_id,
                            listing_title=listing_title,
                            customer_message=last_customer_message,
                            reply_text=reply_text,
                            status="SENT",
                        )
                        AutoReplyStorage.update_conversation_state(
                            thread_id,
                            ConversationState.SENT.value,
                            last_reply_sent=reply_text,
                        )
                        self.signals.reply_sent.emit(entry)
                        if tts_enabled:
                            voice_service.notify("completion", f"Replied to {buyer_name}.")
                        replies_sent_count += 1
                    else:
                        _log.warning("Failed to submit reply to %s on %s", buyer_name, acc_name)
                        AutoReplyStorage.record_interaction(
                            account_id=acc_id,
                            account_name=acc_name,
                            customer_name=buyer_name,
                            thread_id=thread_id,
                            listing_title=listing_title,
                            customer_message=last_customer_message,
                            reply_text=reply_text,
                            status="ERROR",
                        )
                        AutoReplyStorage.update_conversation_state(
                            thread_id,
                            ConversationState.FAILED.value,
                        )

                    # Polite gap between thread replies in the same account
                    self._interruptible_sleep(2.0)

        except Exception as exc:
            _log.warning("Playwright runner error on %s: %s", acc_name, exc)
            self.signals.error_occurred.emit(acc_id, str(exc)[:200])
        finally:
            try:
                if "browser" in locals() and browser is not None:
                    browser.close()
            except Exception:
                pass
            try:
                BrowserProfileService.close_account_browser(account)
            except Exception as close_exc:
                _log.debug("Error closing account browser for %s: %s", acc_name, close_exc)

        return replies_sent_count

    def _send_message(
        self,
        page,
        reply_text: str,
        audio_path: str | None = None,
        delivery_mode: str = "voice_and_text",
    ) -> bool:
        """Inject reply text and/or attach voice audio into Facebook message input and send."""
        try:
            # 1. If voice audio is provided, attach it via Facebook chat file input
            audio_attached = False
            if audio_path and os.path.isfile(audio_path):
                try:
                    for file_sel in (
                        'input[type="file"][accept*="audio" i]',
                        'input[type="file"][accept*="image" i]',
                        'input[type="file"]',
                    ):
                        cand = page.locator(file_sel).first
                        if cand.count() > 0:
                            cand.set_input_files(audio_path)
                            audio_attached = True
                            page.wait_for_timeout(350)
                            break
                    if not audio_attached:
                        attach_btn = page.locator(
                            'div[aria-label*="Attach" i], div[aria-label*="Add photo" i], svg[aria-label*="Attach" i]'
                        ).first
                        if attach_btn.count() > 0 and attach_btn.is_visible():
                            cand = page.locator('input[type="file"]').first
                            if cand.count() > 0:
                                cand.set_input_files(audio_path)
                                audio_attached = True
                                page.wait_for_timeout(350)
                except Exception as att_exc:
                    _log.debug("Audio attachment attempt note: %s", att_exc)

            input_box = None
            for selector in (
                'div[role="textbox"][aria-label*="Message" i]',
                'div[contenteditable="true"][role="textbox"]',
                'div[contenteditable="true"]',
                'div[aria-placeholder*="Message" i]',
            ):
                cand = page.locator(selector).first
                if cand.count() > 0 and cand.is_visible():
                    input_box = cand
                    break

            if not input_box and not audio_attached:
                _log.warning("Could not find chat message input box.")
                return False

            should_type_text = (delivery_mode != "voice_only" or not audio_attached) and bool(reply_text)

            if input_box and should_type_text:
                input_box.click(timeout=2000)
                page.wait_for_timeout(150)

                # Type text with humanized variable cadence to bypass bot heuristics
                page.keyboard.type(reply_text, delay=random.randint(18, 42))
                page.wait_for_timeout(200)

            # Submit via Enter
            page.keyboard.press("Enter")
            page.wait_for_timeout(450)

            # Fallback check: only click Send if message content was not cleared by Enter
            try:
                remaining_text = ""
                if input_box is not None:
                    try:
                        remaining_text = str(input_box.inner_text() or "").strip()
                    except Exception:
                        remaining_text = ""
                if remaining_text:
                    send_btn = page.locator(
                        'div[aria-label*="Send" i], svg[aria-label*="Send" i], div[aria-label*="Press Enter to send" i]'
                    ).first
                    if send_btn.count() > 0 and send_btn.is_visible():
                        send_btn.click(timeout=1000)
                        page.wait_for_timeout(400)
            except Exception:
                pass

            return True
        except Exception as exc:
            _log.warning("Could not submit auto-reply message: %s", exc)
            return False
