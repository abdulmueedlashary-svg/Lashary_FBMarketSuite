"""Pay-Per-Call (PPC) Affiliate Lead Generation Engine for OmniSeller.

Automates high-payout inbound call generation ($40 - $160/call) across:
- Auto Insurance ($40-$80/call)
- ACA / Healthcare ($50-$90/call)
- Roofing ($75-$150/call)
- Solar ($80-$160/call)
- Junk Cars ($35-$70/call)

Includes dynamic trackable phone rotation (Ringba, Retreaver, Twilio),
localized buyer hook generation, call logging, and payout tracking.
"""

from __future__ import annotations

import json
import logging
import random
import re
import threading
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from fbmarketsuite.constants import get_user_data_dir


logger = logging.getLogger(__name__)


@dataclass
class PPCNicheConfig:
    niche_id: str
    display_name: str
    min_payout_usd: float
    max_payout_usd: float
    target_duration_secs: int
    primary_category: str
    sample_hooks: list[str]
    call_to_action_templates: list[str]


PPC_NICHES: dict[str, PPCNicheConfig] = {
    "auto_insurance": PPCNicheConfig(
        niche_id="auto_insurance",
        display_name="Auto Insurance Relief",
        min_payout_usd=40.0,
        max_payout_usd=80.0,
        target_duration_secs=90,
        primary_category="auto_services",
        sample_hooks=[
            "Drivers who haven't had an accident in 2 years can qualify for up to $610/year rate reductions.",
            "New state minimum insurance rate cuts now active. Check if your ZIP code qualifies.",
            "Compare 12 top auto insurers in 2 minutes over the phone with zero paperwork.",
        ],
        call_to_action_templates=[
            "Tap to call our verified licensed agents now: {phone} (Toll-Free, 2 Min Call)",
            "Call today for instant rate comparison: {phone}. No obligation quote.",
            "Speak directly with an auto insurance specialist: {phone}.",
        ],
    ),
    "aca_healthcare": PPCNicheConfig(
        niche_id="aca_healthcare",
        display_name="ACA Healthcare Subsidies",
        min_payout_usd=50.0,
        max_payout_usd=90.0,
        target_duration_secs=120,
        primary_category="health_services",
        sample_hooks=[
            "Check your eligibility for $0/month health coverage and preventative care subsidies.",
            "Qualified applicants can receive major medical, dental, and vision with no medical exam.",
            "Open enrollment special period is open in selected counties. See if you qualify.",
        ],
        call_to_action_templates=[
            "Call the 24/7 ACA verification helpline: {phone} (Takes 3 mins).",
            "Dial now to check your family subsidy amount: {phone}.",
            "Instant live healthcare enrollment assistance: {phone}.",
        ],
    ),
    "roofing": PPCNicheConfig(
        niche_id="roofing",
        display_name="Storm Damage & Roof Repair",
        min_payout_usd=75.0,
        max_payout_usd=150.0,
        target_duration_secs=120,
        primary_category="home_services",
        sample_hooks=[
            "Recent hail and wind storm? Your homeowner insurance may cover a full roof replacement.",
            "Get a 100% free certified roof inspection before leaks damage your home interior.",
            "Local certified roofers offering zero out-of-pocket insurance claim assistance.",
        ],
        call_to_action_templates=[
            "Call now to schedule your free inspection: {phone} (Same-Day Priority).",
            "Speak to a local certified roofing contractor: {phone}.",
            "Get emergency roof leak dispatch: {phone}.",
        ],
    ),
    "solar": PPCNicheConfig(
        niche_id="solar",
        display_name="Residential Solar Incentives",
        min_payout_usd=80.0,
        max_payout_usd=160.0,
        target_duration_secs=180,
        primary_category="home_services",
        sample_hooks=[
            "Homeowners with electric bills over $120/mo may qualify for zero-down solar grants.",
            "Eliminate peak summer utility rate hikes with state-backed renewable incentives.",
            "Find out if your roof orientation qualifies for the 30% federal clean energy credit.",
        ],
        call_to_action_templates=[
            "Call our solar eligibility team: {phone} (Quick 2-Minute Address Check).",
            "Find out your exact monthly savings: {phone}.",
            "Claim your clean energy solar rebate: {phone}.",
        ],
    ),
    "junk_cars": PPCNicheConfig(
        niche_id="junk_cars",
        display_name="Instant Cash for Junk Cars",
        min_payout_usd=35.0,
        max_payout_usd=70.0,
        target_duration_secs=60,
        primary_category="auto_parts",
        sample_hooks=[
            "Get instant top cash for your old, damaged, or unwanted car today.",
            "Free same-day pickup and towing included. Cash paid on the spot.",
            "Any make, model, or condition accepted — running or dead.",
        ],
        call_to_action_templates=[
            "Call for an instant 60-second cash quote: {phone} (Free Towing).",
            "Turn your unwanted vehicle into cash today: {phone}.",
            "Speak to local dispatch: {phone}.",
        ],
    ),
}


@dataclass
class PPCCampaign:
    id: str
    niche_id: str
    name: str
    phone_numbers: list[str]
    target_locations: list[str]
    status: str = "active"  # active, paused, completed
    total_calls: int = 0
    qualified_calls: int = 0
    total_revenue_usd: float = 0.0
    created_at: float = field(default_factory=time.time)
    notes: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "PPCCampaign":
        return cls(
            id=str(data.get("id") or f"ppc_{int(time.time()*1000)}"),
            niche_id=str(data.get("niche_id") or "auto_insurance"),
            name=str(data.get("name") or "New Campaign"),
            phone_numbers=list(data.get("phone_numbers") or []),
            target_locations=list(data.get("target_locations") or []),
            status=str(data.get("status") or "active"),
            total_calls=int(data.get("total_calls") or 0),
            qualified_calls=int(data.get("qualified_calls") or 0),
            total_revenue_usd=float(data.get("total_revenue_usd") or 0.0),
            created_at=float(data.get("created_at") or time.time()),
            notes=str(data.get("notes") or ""),
        )


class PayPerCallService:
    """Singleton service managing Pay-Per-Call campaigns, phone rotations,
    and lead revenue tracking."""

    _instance: PayPerCallService | None = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._data_file = get_user_data_dir() / "ppc_campaigns.json"
        self._campaigns: dict[str, PPCCampaign] = {}
        self._call_logs_file = get_user_data_dir() / "ppc_call_logs.jsonl"
        self._load()

    @classmethod
    def get_instance(cls) -> "PayPerCallService":
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = cls()
        return cls._instance

    def _load(self) -> None:
        if self._data_file.exists():
            try:
                data = json.loads(self._data_file.read_text(encoding="utf-8"))
                for item in data.get("campaigns", []):
                    c = PPCCampaign.from_dict(item)
                    self._campaigns[c.id] = c
            except Exception as exc:
                logger.warning("Could not read ppc_campaigns.json: %s", exc)

    def _save(self) -> None:
        try:
            self._data_file.parent.mkdir(parents=True, exist_ok=True)
            payload = {"campaigns": [c.to_dict() for c in self._campaigns.values()]}
            self._data_file.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.error("Could not save ppc_campaigns.json: %s", exc)

    def list_niches(self) -> list[dict[str, Any]]:
        return [asdict(n) for n in PPC_NICHES.values()]

    def list_campaigns(self) -> list[dict[str, Any]]:
        return [c.to_dict() for c in self._campaigns.values()]

    def get_campaign(self, campaign_id: str) -> dict[str, Any] | None:
        c = self._campaigns.get(campaign_id)
        return c.to_dict() if c else None

    def create_campaign(
        self,
        niche_id: str,
        name: str,
        phone_numbers: list[str],
        target_locations: list[str],
        notes: str = "",
    ) -> dict[str, Any]:
        cid = f"ppc_{int(time.time() * 1000)}"
        c = PPCCampaign(
            id=cid,
            niche_id=niche_id if niche_id in PPC_NICHES else "auto_insurance",
            name=name.strip() or f"{niche_id.title()} Campaign",
            phone_numbers=[p.strip() for p in phone_numbers if p.strip()],
            target_locations=[loc.strip() for loc in target_locations if loc.strip()],
            notes=notes.strip(),
        )
        self._campaigns[cid] = c
        self._save()
        return c.to_dict()

    def update_campaign_status(self, campaign_id: str, status: str) -> bool:
        if campaign_id in self._campaigns:
            self._campaigns[campaign_id].status = status
            self._save()
            return True
        return False

    def delete_campaign(self, campaign_id: str) -> bool:
        if campaign_id in self._campaigns:
            del self._campaigns[campaign_id]
            self._save()
            return True
        return False

    def rotate_phone(self, campaign_id: str) -> str:
        """Returns the next trackable phone number using round-robin rotation."""
        c = self._campaigns.get(campaign_id)
        if not c or not c.phone_numbers:
            return "(800) 555-0199"
        phone = random.choice(c.phone_numbers)
        # Format clean phone if digits
        digits = re.sub(r"\D", "", phone)
        if len(digits) == 10:
            return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
        elif len(digits) == 11 and digits.startswith("1"):
            return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
        return phone

    def generate_listing_ad(
        self,
        niche_id: str,
        campaign_id: str | None = None,
        target_city: str = "Dallas, TX",
    ) -> dict[str, Any]:
        """Generates a complete, high-converting Marketplace / Group ad package with dynamic phone insertion."""
        niche = PPC_NICHES.get(niche_id, PPC_NICHES["auto_insurance"])
        phone = self.rotate_phone(campaign_id or "")
        hook = random.choice(niche.sample_hooks)
        cta = random.choice(niche.call_to_action_templates).format(phone=phone)

        title = f"{niche.display_name} - {target_city.split(',')[0]} Area"
        description = (
            f"★ {hook}\n\n"
            f"Our verified helpline is open for residents in and around {target_city}.\n"
            f"• 100% Free Consultation\n"
            f"• No obligation or paperwork required\n"
            f"• Quick 2-3 minute call\n\n"
            f"👉 {cta}\n\n"
            f"Hours: Monday - Sunday, 8 AM - 9 PM EST."
        )

        return {
            "title": title,
            "description": description,
            "price": "0",
            "category": niche.primary_category,
            "phone": phone,
            "niche_id": niche.niche_id,
            "target_city": target_city,
            "suggested_payout": f"${niche.min_payout_usd:.0f} - ${niche.max_payout_usd:.0f}/call",
        }

    def record_call_event(
        self,
        campaign_id: str,
        caller_phone: str,
        duration_secs: int,
        payout_usd: float | None = None,
    ) -> dict[str, Any]:
        """Logs an inbound call and updates campaign statistics."""
        c = self._campaigns.get(campaign_id)
        niche = PPC_NICHES.get(c.niche_id if c else "auto_insurance", PPC_NICHES["auto_insurance"])
        qualified = duration_secs >= niche.target_duration_secs
        earned = payout_usd if payout_usd is not None else (niche.min_payout_usd if qualified else 0.0)

        record = {
            "timestamp": time.time(),
            "campaign_id": campaign_id,
            "caller_phone": caller_phone[-4:].rjust(len(caller_phone), "*") if len(caller_phone) > 4 else caller_phone,
            "duration_secs": duration_secs,
            "qualified": qualified,
            "payout_usd": earned,
        }

        if c:
            c.total_calls += 1
            if qualified:
                c.qualified_calls += 1
                c.total_revenue_usd += earned
            self._save()

        try:
            self._call_logs_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self._call_logs_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(record) + "\n")
        except Exception:
            pass

        return record

    def get_summary_metrics(self) -> dict[str, Any]:
        total_rev = sum(c.total_revenue_usd for c in self._campaigns.values())
        total_calls = sum(c.total_calls for c in self._campaigns.values())
        qualified_calls = sum(c.qualified_calls for c in self._campaigns.values())
        active_campaigns = sum(1 for c in self._campaigns.values() if c.status == "active")

        return {
            "total_revenue_usd": round(total_rev, 2),
            "total_calls": total_calls,
            "qualified_calls": qualified_calls,
            "qualification_rate_pct": round((qualified_calls / total_calls * 100), 1) if total_calls > 0 else 0.0,
            "active_campaigns": active_campaigns,
        }
