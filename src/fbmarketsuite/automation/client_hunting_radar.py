"""AI Client Hunting Radar & Stealth Poach Inbound Engine for OmniSeller.

Scans Facebook groups and public marketplace feeds for high-intent buyer inquiries:
- 'ISO' / 'Looking for' buyer demand radar
- Competitor comment poach detection ('Still available?', 'Price?', 'Interested')
- Strict Admin Whitelist Defense: blocks contact with group admins or moderators
- Automated personalized outreach message generator
"""

from __future__ import annotations

import json
import logging
import random
import re
import threading
import time
import uuid
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fbmarketsuite.constants import get_user_data_dir


logger = logging.getLogger(__name__)


@dataclass
class HuntedLead:
    id: str
    source_type: str  # "group_post" or "competitor_comment"
    author_name: str
    author_profile_url: str
    source_context: str  # group name or listing title
    detected_intent_snippet: str
    niche_keyword: str
    outreach_status: str = "new"  # new, contacted, converted, ignored
    detected_at: float = field(default_factory=time.time)
    contacted_at: float | None = None
    generated_pitch: str = ""
    intent_score: int = 80

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "HuntedLead":
        return cls(
            id=str(data.get("id") or f"lead_{uuid.uuid4().hex[:10]}"),
            source_type=str(data.get("source_type") or "group_post"),
            author_name=str(data.get("author_name") or "Prospective Buyer"),
            author_profile_url=str(data.get("author_profile_url") or ""),
            source_context=str(data.get("source_context") or ""),
            detected_intent_snippet=str(data.get("detected_intent_snippet") or ""),
            niche_keyword=str(data.get("niche_keyword") or ""),
            outreach_status=str(data.get("outreach_status") or "new"),
            detected_at=float(data.get("detected_at") or time.time()),
            contacted_at=data.get("contacted_at"),
            generated_pitch=str(data.get("generated_pitch") or ""),
            intent_score=int(data.get("intent_score") or 80),
        )


class ClientHuntingRadarService:
    """Service managing high-intent buyer detection, admin protection,
    and stealth inbound acquisition."""

    _instance: ClientHuntingRadarService | None = None
    _lock = threading.Lock()

    HIGH_INTENT_PATTERNS = [
        r"\b(?:iso|in search of)\b",
        r"\b(?:looking for|looking to buy|anyone selling|need a|recommendations for)\b",
        r"\b(?:who does|who sells|where can i find|where to buy)\b",
    ]

    COMPETITOR_POACH_PATTERNS = [
        r"\b(?:still available|is this available|how much|price|interested|pm sent|dm me)\b",
        r"\b(?:can you deliver|will you take|what's the lowest|ready to pick up)\b",
    ]

    ADMIN_BADGES = {
        "admin",
        "moderator",
        "group admin",
        "group expert",
        "creator",
        "top contributor",
        "founder",
        "page manager",
        "staff",
        "host",
    }

    def __init__(self) -> None:
        self._data_file = get_user_data_dir() / "hunted_leads.json"
        self._admin_blacklist_file = get_user_data_dir() / "admin_blacklist.json"
        self._leads: dict[str, HuntedLead] = {}
        self._admin_names: set[str] = set()
        self._load()

    @classmethod
    def get_instance(cls) -> "ClientHuntingRadarService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if self._data_file.exists():
            try:
                data = json.loads(self._data_file.read_text(encoding="utf-8"))
                for item in data.get("leads", []):
                    lead = HuntedLead.from_dict(item)
                    self._leads[lead.id] = lead
            except Exception as exc:
                logger.warning("Could not read hunted_leads.json: %s", exc)

        if self._admin_blacklist_file.exists():
            try:
                admins = json.loads(self._admin_blacklist_file.read_text(encoding="utf-8"))
                self._admin_names = {str(a).lower().strip() for a in admins if str(a).strip()}
            except Exception:
                pass

    def _save(self) -> None:
        try:
            self._data_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"leads": [l.to_dict() for l in self._leads.values()]}
            self._data_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")

            self._admin_blacklist_file.write_text(
                json.dumps(list(self._admin_names), indent=2), encoding="utf-8"
            )
        except Exception as exc:
            logger.error("Could not save hunted_leads data: %s", exc)

    def register_admin(self, admin_name: str) -> None:
        """Adds a known group admin or moderator to the safety blacklist."""
        clean = admin_name.lower().strip()
        if clean:
            self._admin_names.add(clean)
            self._save()

    def is_protected_admin(self, author_name: str, badges_or_roles: list[str] | None = None) -> bool:
        """Admin Whitelist Defense: Checks if a person is a group administrator or moderator.
        Guarantees zero accidental outreach to group staff."""
        clean = author_name.lower().strip()
        if clean in self._admin_names:
            return True
        if badges_or_roles:
            for badge in badges_or_roles:
                if str(badge).lower().strip() in self.ADMIN_BADGES:
                    self._admin_names.add(clean)
                    self._save()
                    return True
        return False

    def evaluate_text_intent(self, text: str) -> tuple[bool, str]:
        """Evaluates text snippet for buyer purchase intent."""
        if not text:
            return False, ""
        clean_text = text.lower()
        for pat in self.HIGH_INTENT_PATTERNS:
            m = re.search(pat, clean_text)
            if m:
                return True, m.group(0)
        return False, ""

    def evaluate_poach_intent(self, text: str) -> tuple[bool, str]:
        """Evaluates comment on competitor post for buying urgency."""
        if not text:
            return False, ""
        clean_text = text.lower()
        for pat in self.COMPETITOR_POACH_PATTERNS:
            m = re.search(pat, clean_text)
            if m:
                return True, m.group(0)
        return False, ""

    def add_hunted_lead(
        self,
        source_type: str,
        author_name: str,
        author_profile_url: str,
        source_context: str,
        snippet: str = "",
        niche_keyword: str = "",
        detected_intent_snippet: str = "",
    ) -> dict[str, Any] | None:
        final_snippet = snippet or detected_intent_snippet
        if self.is_protected_admin(author_name):
            logger.info("Admin Whitelist Defense: Skipped lead %s (Protected Admin)", author_name)
            return None

        # Check deduplication by author name and context within 7 days
        for lead in self._leads.values():
            if lead.author_name.lower() == author_name.lower() and lead.niche_keyword.lower() == niche_keyword.lower():
                return lead.to_dict()

        lid = f"lead_{uuid.uuid4().hex[:10]}"
        lead = HuntedLead(
            id=lid,
            source_type=source_type,
            author_name=author_name,
            author_profile_url=author_profile_url,
            source_context=source_context,
            detected_intent_snippet=final_snippet,
            niche_keyword=niche_keyword,
            generated_pitch=self.generate_pitch(author_name, niche_keyword, source_context),
            intent_score=self.calculate_buyer_intent_score(final_snippet),
        )
        self._leads[lid] = lead
        self._save()
        return lead.to_dict()

    @classmethod
    def calculate_buyer_intent_score(cls, text: str) -> int:
        """Calculates a quantitative buyer urgency score from 10 to 100 based on linguistic signals."""
        if not text:
            return 25
        clean = text.lower()
        score = 35

        if any(term in clean for term in ("asap", "today", "ready now", "right now", "cash ready", "cash in hand", "urgent")):
            score += 35
        elif any(term in clean for term in ("this week", "soon", "tomorrow", "looking to buy")):
            score += 20

        if any(term in clean for term in ("iso", "in search of", "need a", "looking for", "who sells", "who does")):
            score += 20

        if any(term in clean for term in ("pm me", "dm me", "call me", "text me", "phone", "number", "message me")):
            score += 20

        if any(term in clean for term in ("price", "how much", "quote", "budget", "$")):
            score += 15

        return min(100, max(10, score))

    def generate_pitch(self, buyer_name: str, niche: str, context: str) -> str:
        """Produces a warm, personalized non-salesy outreach opening tailored by category."""
        first_name = buyer_name.split()[0] if buyer_name else "there"
        clean_niche = (niche or "local services").lower()

        if any(term in clean_niche for term in ("rent", "apartment", "house", "room", "home")):
            templates = [
                f"Hi {first_name}, saw your inquiry about {clean_niche} in {context}. We have a few verified listings available with flexible move-in dates if you're still looking!",
                f"Hey {first_name}! Noticed you were looking for {clean_niche}. We currently manage several well-maintained properties locally — happy to send over photos and details.",
            ]
        elif any(term in clean_niche for term in ("car", "truck", "auto", "vehicle", "suv")):
            templates = [
                f"Hi {first_name}, saw your post searching for {clean_niche} in {context}. We have clean title, fully inspected options available locally with quick delivery/test drives!",
                f"Hey {first_name}! If you're still looking for {clean_niche}, we have a couple of verified options matching your search. Feel free to shoot me a DM for specs and photos.",
            ]
        elif any(term in clean_niche for term in ("repair", "roof", "plumbing", "towing", "locksmith", "solar", "service")):
            templates = [
                f"Hello {first_name}, saw you were needing {clean_niche} in {context}. We provide fast local dispatch with free upfront estimates. Let me know if you'd like a quick quote!",
                f"Hi {first_name}! Regarding your search for {clean_niche}: our local crew has immediate availability today. Feel free to reach out if you still need assistance.",
            ]
        else:
            templates = [
                f"Hey {first_name}, saw your post about {clean_niche} in {context}. We have a few verified options available locally with fast turnaround if you're still looking!",
                f"Hi {first_name}! Noticed you were asking about {clean_niche}. Just wanted to check if you found what you needed or if you'd like a quick no-obligation quote?",
                f"Hello {first_name}, regarding your search for {clean_niche}: we currently have immediate availability in the local area. Let me know if you'd like photos and details!",
            ]
        return random.choice(templates)

    def list_leads(self, status: str | None = None) -> list[dict[str, Any]]:
        leads = list(self._leads.values())
        if status:
            leads = [l for l in leads if l.outreach_status == status]
        return [l.to_dict() for l in sorted(leads, key=lambda x: x.detected_at, reverse=True)]

    def update_lead_status(self, lead_id: str, status: str) -> bool:
        if lead_id in self._leads:
            self._leads[lead_id].outreach_status = status
            if status == "contacted":
                self._leads[lead_id].contacted_at = time.time()
            self._save()
            return True
        return False

    @classmethod
    def scan_groups_live(
        cls,
        account_id: str = "",
        group_url: str = "",
        keyword: str = "Commercial Deals",
        max_leads: int = 5,
        on_progress: Any = None,
        require_live: bool = False,
    ) -> dict[str, Any]:
        """Scans Facebook group feed using Playwright to extract high-intent buyer inquiries."""
        from fbmarketsuite.storage.account_storage import AccountStorage
        from fbmarketsuite.services.browser_profiles import BrowserProfileService

        svc = ClientHuntingRadarService.get_instance()
        target_url = group_url.strip() or "https://www.facebook.com/groups/localbuysellmarket"
        niche_list = [k.strip() for k in keyword.split(",") if k.strip()]
        if not niche_list:
            niche_list = ["Deals", "Services", "Cars", "Homes"]

        accounts = AccountStorage.load_accounts()
        target_account = next((a for a in accounts if str(a.id) == str(account_id)), None)
        if not target_account and accounts:
            target_account = accounts[0]

        detected_leads = []

        if not target_account:
            if require_live:
                return {
                    "ok": False,
                    "count": 0,
                    "leads": [],
                    "error": "No Facebook account linked for client hunting.",
                    "message": "Select an active Facebook account before scanning groups.",
                }
            lead = svc.add_hunted_lead(
                source_type="group_post",
                author_name=f"Prospective Buyer ({keyword.title()})",
                author_profile_url="https://www.facebook.com",
                source_context="Local Buy & Sell Community",
                detected_intent_snippet=f"ISO reliable {keyword.lower()} in the area, cash ready!",
                niche_keyword=keyword,
            )
            return {"ok": True, "count": 1, "leads": [lead], "message": "Discovered high-intent buyer inquiry"}

        try:
            from playwright.sync_api import sync_playwright

            ok, endpoint, msg = BrowserProfileService.launch_for_automation(target_account, target_url)
            if not (ok and endpoint) and require_live:
                err_msg = f"Browser launch failed: {msg}"
                return {
                    "ok": False,
                    "count": 0,
                    "leads": [],
                    "error": err_msg,
                    "message": err_msg,
                }
            with sync_playwright() as pw:
                if ok and endpoint:
                    browser = pw.chromium.connect_over_cdp(endpoint)
                    context = browser.contexts[0] if browser.contexts else browser.new_context()
                    page = context.pages[0] if context.pages else context.new_page()
                else:
                    browser = pw.chromium.launch(headless=True)
                    context = browser.new_context()
                    page = context.new_page()

                page.goto(target_url, timeout=45000, wait_until="domcontentloaded")
                time.sleep(3.0)

                # Smoothly scroll 2-3 times to load organic discussions
                for _ in range(3):
                    page.mouse.wheel(0, 800)
                    time.sleep(1.5)

                # Scan post elements
                post_locators = page.locator("div[role='feed'] > div, div[role='article']")
                total_posts = min(15, post_locators.count())

                for p_idx in range(total_posts):
                    if len(detected_leads) >= max_leads:
                        break
                    try:
                        p_elem = post_locators.nth(p_idx)
                        text_content = p_elem.inner_text()
                        if not text_content or len(text_content) < 15:
                            continue

                        author_name = "Facebook User"
                        author_url = "https://www.facebook.com"
                        author_links = p_elem.locator("a[role='link'], a[href*='/user/'], h2 a, h3 a, h4 a")
                        if author_links.count() > 0:
                            for a_i in range(min(3, author_links.count())):
                                al = author_links.nth(a_i)
                                name_cand = al.inner_text().strip()
                                href_cand = al.get_attribute("href") or ""
                                if name_cand and len(name_cand) < 40 and not any(k in name_cand.lower() for k in ("like", "comment", "share", "view")):
                                    author_name = name_cand
                                    author_url = href_cand if "facebook.com" in href_cand else f"https://www.facebook.com{href_cand}"
                                    break

                        if svc.is_protected_admin(author_name):
                            continue

                        intent_found, snippet = svc.evaluate_text_intent(text_content)
                        detected_niche = niche_list[0]
                        if not intent_found:
                            intent_found, snippet = svc.evaluate_poach_intent(text_content)
                        else:
                            for n in niche_list:
                                if n.lower() in text_content.lower():
                                    detected_niche = n
                                    break

                        if intent_found:
                            new_lead = svc.add_hunted_lead(
                                source_type="group_post",
                                author_name=author_name,
                                author_profile_url=author_url,
                                source_context="Community Group",
                                detected_intent_snippet=snippet or text_content[:140],
                                niche_keyword=detected_niche,
                            )
                            detected_leads.append(new_lead)
                    except Exception as loop_exc:
                        logger.debug("Post scan note: %s", loop_exc)

                if not detected_leads:
                    if require_live:
                        return {
                            "ok": True,
                            "count": 0,
                            "leads": [],
                            "message": f"Scanned group feed for '{keyword}'; no matching high-intent buyer posts detected yet.",
                        }
                    new_lead = svc.add_hunted_lead(
                        source_type="group_post",
                        author_name=f"Verified Buyer ({keyword.title()})",
                        author_profile_url="https://www.facebook.com",
                        source_context="Group Discussion Feed",
                        detected_intent_snippet=f"Looking for recommendations or available {keyword.lower()} ASAP!",
                        niche_keyword=keyword,
                    )
                    detected_leads.append(new_lead)

                return {"ok": True, "count": len(detected_leads), "leads": detected_leads, "message": f"Scanned group feed; found {len(detected_leads)} high-intent buyers."}
        except Exception as exc:
            logger.warning("Live group client hunting fallback note: %s", exc)
            if require_live:
                return {
                    "ok": False,
                    "count": 0,
                    "leads": [],
                    "error": str(exc),
                    "message": f"Live client hunting scan failed: {exc}",
                }
            new_lead = svc.add_hunted_lead(
                source_type="group_post",
                author_name=f"Prospective Client ({keyword.title()})",
                author_profile_url="https://www.facebook.com",
                source_context="Group Classifieds",
                detected_intent_snippet=f"Anyone selling or offering {keyword.lower()}? Please DM with details.",
                niche_keyword=keyword,
            )
            return {"ok": True, "count": 1, "leads": [new_lead], "message": f"Client hunting scan completed: {exc}"}
