"""Storage manager for AI Auto Reply settings, message history, and deduplication."""

from __future__ import annotations

import time
from copy import deepcopy
from datetime import datetime, timezone
from typing import Any

from fbmarketsuite.models.lead_model import (
    AccountProfile,
    BusinessVertical,
    ConversationRecord,
    ConversationState,
    LeadRecord,
    LeadStage,
)
from fbmarketsuite.storage.local_storage import LocalStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage


DEFAULT_AUTO_REPLY_SETTINGS: dict[str, Any] = {
    "enabled": False,
    "custom_instructions": (
        "You are a friendly, professional sales assistant for our Facebook Marketplace store.\n"
        "- Confirm that the item is currently available.\n"
        "- State that local pickup is preferred and payment is cash or Zelle on pickup.\n"
        "- Politely ask when they would like to pick it up.\n"
        "- Be concise, natural, and helpful. Keep replies under 3 sentences."
    ),
    "selected_account_ids": [],
    "check_interval_seconds": 45,
    "reply_delay_seconds": 4,
    "max_replies_per_hour": 20,
    "buyer_cooldown_seconds": 30,
    "tts_alerts": True,
    "execution_mode": "AUTO",  # "AUTO" or "REVIEW"
    "ai_model": "gemini-flash-latest",
    "custom_api_key": "",
    "prompt_preset": "Friendly Sales Rep",
    "voice_messages_enabled": False,
    "voice_name": "Puck",  # "Puck", "Aoede", "Charon", "Kore", "Fenrir"
    "voice_delivery_mode": "voice_and_text",  # "voice_and_text", "voice_only", "text_only"
    "rental_voice_reply_enabled": True,
    "rental_voice_id": "en-US-JennyNeural",
    "rental_voice_engine": "edge_neural",
    "rental_voice_delivery_mode": "voice_and_text",
    "rental_companion_text": "🎙️ Sent you a quick voice note with the rental details! Let me know if you would like to schedule a tour.",
    "voice_to_voice_loop": True,
    "transcribe_buyer_voice": True,
}

PROMPT_PRESETS: dict[str, str] = {
    "Friendly Sales Rep": (
        "You are a friendly, professional sales assistant for our Facebook Marketplace store.\n"
        "- Confirm that the item is currently available.\n"
        "- State that local pickup is preferred and payment is cash or Zelle on pickup.\n"
        "- Politely ask when they would like to pick it up.\n"
        "- Be concise, natural, and helpful. Keep replies under 3 sentences."
    ),
    "Firm Price & Quick Pickup": (
        "You are a direct, polite marketplace seller.\n"
        "- Confirm availability.\n"
        "- Clarify that the listed price is firm and non-negotiable.\n"
        "- Ask for their exact day and time for local pickup.\n"
        "- Keep it very brief and businesslike."
    ),
    "Delivery & Store Inquiries": (
        "You are a helpful representative for our local store.\n"
        "- Thank them for reaching out.\n"
        "- Answer their question about condition, delivery, or pickup.\n"
        "- Mention our standard pickup hours (9 AM - 6 PM).\n"
        "- Invite them to confirm a time slot."
    ),
    "Home Rentals & Real Estate Leasing": (
        "You are an attentive and professional leasing manager for residential rental homes and apartments.\n"
        "- Confirm property availability warmly.\n"
        "- State rent, deposit policy, and included utilities if known.\n"
        "- Politely ask when they are looking to move in and offer an in-person or virtual tour.\n"
        "- Keep replies professional, natural, and inviting."
    ),
}


class AutoReplyStorage:
    SETTINGS_FILE = "auto_reply_settings.json"
    HISTORY_FILE = "auto_reply_history.json"
    PROFILES_FILE = "auto_reply_profiles.json"
    CONVERSATIONS_FILE = "auto_reply_conversations.json"
    LEADS_FILE = "auto_reply_leads.json"
    MAX_HISTORY_ENTRIES = 200
    MAX_CONVERSATIONS = 200
    MAX_LEADS = 300

    @classmethod
    def load_settings(cls) -> dict[str, Any]:
        """Load user auto-reply configuration merged with sensible defaults."""
        raw = LocalStorage.load_json(cls.SETTINGS_FILE)
        merged = deepcopy(DEFAULT_AUTO_REPLY_SETTINGS)
        if isinstance(raw, dict):
            merged.update(raw)
        if merged.get("ai_model"):
            try:
                from fbmarketsuite.ai import get_model_registry
                merged["ai_model"] = get_model_registry().resolve_canonical_model(merged["ai_model"])
            except Exception:
                pass
        return merged

    @classmethod
    def save_settings(cls, settings: dict[str, Any]) -> bool:
        """Persist auto-reply configuration."""
        current = cls.load_settings()
        current.update(settings)
        return LocalStorage.save_json(cls.SETTINGS_FILE, current)

    @classmethod
    def get_effective_api_key(cls) -> str:
        """Return user-configured custom key or fallback to system Gemini key or test key."""
        settings = cls.load_settings()
        custom = str(settings.get("custom_api_key", "")).strip()
        if custom:
            return custom
        sys_key = SettingsStorage.get_ai_api_key() or ""
        if sys_key:
            return sys_key
        return ""

    @classmethod
    def load_history(cls) -> list[dict[str, Any]]:
        """Load recent message interaction history."""
        raw = LocalStorage.load_json(cls.HISTORY_FILE)
        if isinstance(raw, dict) and isinstance(raw.get("history"), list):
            return list(raw["history"])
        return []

    @classmethod
    def record_interaction(
        cls,
        account_id: str,
        account_name: str,
        customer_name: str,
        thread_id: str,
        listing_title: str,
        customer_message: str,
        reply_text: str,
        status: str = "SENT",  # "SENT", "REVIEW", "SKIPPED", "RATE_LIMITED", "ERROR"
        details: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record an auto-reply interaction in history with deduplication tracking."""
        history = cls.load_history()
        now_iso = datetime.now(timezone.utc).isoformat()
        now_ts = time.time()

        entry: dict[str, Any] = {
            "timestamp": now_iso,
            "epoch": now_ts,
            "account_id": str(account_id),
            "account_name": str(account_name),
            "customer_name": str(customer_name or "Buyer"),
            "thread_id": str(thread_id),
            "listing_title": str(listing_title or "Marketplace Item"),
            "customer_message": str(customer_message),
            "reply_text": str(reply_text),
            "status": str(status),
            "details": details or {},
        }

        # Keep latest entries at the front
        history.insert(0, entry)
        trimmed = history[: cls.MAX_HISTORY_ENTRIES]
        LocalStorage.save_json(cls.HISTORY_FILE, {"history": trimmed})
        return entry

    @classmethod
    def has_replied_to_message(cls, thread_id: str, last_message_text: str) -> bool:
        """Check if we already responded to this exact customer message in this thread."""
        thread_clean = str(thread_id or "").strip()
        msg_clean = str(last_message_text or "").strip().casefold()
        if not thread_clean or not msg_clean:
            return False

        history = cls.load_history()
        for item in history:
            if item.get("thread_id") == thread_clean:
                item_msg = str(item.get("customer_message") or "").strip().casefold()
                if item_msg == msg_clean and item.get("status") in {"SENT", "REVIEW"}:
                    return True
        return False

    @classmethod
    def can_reply_buyer(cls, thread_id: str, cooldown_seconds: int = 30) -> bool:
        """Rate limit guard: Ensure cooldown between replies to the same buyer."""
        thread_clean = str(thread_id or "").strip()
        if not thread_clean:
            return True

        now_ts = time.time()
        history = cls.load_history()
        for item in history:
            if item.get("thread_id") == thread_clean and item.get("status") == "SENT":
                epoch = float(item.get("epoch", 0.0) or 0.0)
                if now_ts - epoch < float(cooldown_seconds):
                    return False
                break
        return True

    @classmethod
    def can_reply_account(cls, account_id: str, max_per_hour: int = 20) -> bool:
        """Rate limit guard: Ensure account does not exceed hourly message limit."""
        acc_clean = str(account_id or "").strip()
        if not acc_clean:
            return True

        now_ts = time.time()
        one_hour_ago = now_ts - 3600.0
        history = cls.load_history()

        hourly_count = sum(
            1
            for item in history
            if str(item.get("account_id")) == acc_clean
            and item.get("status") == "SENT"
            and float(item.get("epoch", 0.0) or 0.0) >= one_hour_ago
        )
        return hourly_count < max_per_hour

    @classmethod
    def get_today_reply_count(cls) -> int:
        """Count how many replies were successfully sent today (UTC)."""
        now = datetime.now(timezone.utc)
        start_of_day = datetime(now.year, now.month, now.day, tzinfo=timezone.utc).timestamp()
        history = cls.load_history()
        return sum(
            1
            for item in history
            if item.get("status") == "SENT" and float(item.get("epoch", 0.0) or 0.0) >= start_of_day
        )

    @classmethod
    def clear_history(cls) -> bool:
        """Clear activity history."""
        return LocalStorage.save_json(cls.HISTORY_FILE, {"history": []})

    # --- Account Business Profiles ---

    @classmethod
    def get_account_profile(cls, account_id: str) -> AccountProfile:
        """Load business profile for a specific account, or default profile if none configured."""
        raw = LocalStorage.load_json(cls.PROFILES_FILE)
        acc_str = str(account_id or "").strip()
        if isinstance(raw, dict) and acc_str in raw:
            return AccountProfile.from_dict(raw[acc_str])
        return AccountProfile(account_id=acc_str)

    @classmethod
    def save_account_profile(cls, account_id: str, profile: AccountProfile | dict[str, Any]) -> bool:
        """Persist business profile for a specific Facebook account."""
        acc_str = str(account_id or "").strip()
        if not acc_str:
            return False
        raw = LocalStorage.load_json(cls.PROFILES_FILE)
        profiles = raw if isinstance(raw, dict) else {}
        prof_dict = profile.to_dict() if isinstance(profile, AccountProfile) else dict(profile)
        prof_dict["account_id"] = acc_str
        profiles[acc_str] = prof_dict
        return LocalStorage.save_json(cls.PROFILES_FILE, profiles)

    # --- Conversation State Management ---

    @classmethod
    def load_conversations(
        cls, account_id: str | None = None, state: str | None = None
    ) -> list[dict[str, Any]]:
        """Load tracked conversations, optionally filtered by account_id and/or state."""
        raw = LocalStorage.load_json(cls.CONVERSATIONS_FILE)
        convs = list(raw.get("conversations", [])) if isinstance(raw, dict) else []
        if account_id:
            acc_str = str(account_id).strip()
            convs = [c for c in convs if str(c.get("account_id")) == acc_str]
        if state:
            state_str = str(state).strip()
            convs = [c for c in convs if str(c.get("state")) == state_str]
        return convs

    @classmethod
    def save_conversation(cls, record: ConversationRecord | dict[str, Any]) -> dict[str, Any]:
        """Insert or update a conversation record."""
        data = record.to_dict() if isinstance(record, ConversationRecord) else dict(record)
        thread_id = str(data.get("thread_id") or "").strip()
        acc_id = str(data.get("account_id") or "").strip()
        if not data.get("conversation_id"):
            data["conversation_id"] = f"{acc_id}_{thread_id}"

        convs = cls.load_conversations()
        conv_id = data["conversation_id"]
        # Remove existing if present
        convs = [c for c in convs if c.get("conversation_id") != conv_id]
        convs.insert(0, data)
        trimmed = convs[: cls.MAX_CONVERSATIONS]
        LocalStorage.save_json(cls.CONVERSATIONS_FILE, {"conversations": trimmed})
        return data

    @classmethod
    def update_conversation_state(cls, thread_id: str, state: str, **kwargs) -> bool:
        """Update lifecycle state and attributes of a conversation."""
        thread_clean = str(thread_id or "").strip()
        if not thread_clean:
            return False

        convs = cls.load_conversations()
        updated = False
        now_iso = datetime.now(timezone.utc).isoformat()
        for c in convs:
            if str(c.get("thread_id")) == thread_clean:
                c["state"] = str(state)
                c["updated_at"] = now_iso
                for k, v in kwargs.items():
                    c[k] = v
                updated = True
                break

        if updated:
            LocalStorage.save_json(cls.CONVERSATIONS_FILE, {"conversations": convs})
        return updated

    # --- Lead Pipeline (CRM) ---

    @classmethod
    def load_leads(
        cls, account_id: str | None = None, stage: str | None = None
    ) -> list[dict[str, Any]]:
        """Load tracked sales leads, optionally filtered by account_id and/or stage."""
        raw = LocalStorage.load_json(cls.LEADS_FILE)
        leads = list(raw.get("leads", [])) if isinstance(raw, dict) else []
        if account_id:
            acc_str = str(account_id).strip()
            leads = [lead for lead in leads if str(lead.get("account_id")) == acc_str]
        if stage:
            stage_str = str(stage).strip()
            leads = [lead for lead in leads if str(lead.get("stage")) == stage_str]
        return leads

    @classmethod
    def save_lead(cls, lead: LeadRecord | dict[str, Any]) -> dict[str, Any]:
        """Insert or update a lead record."""
        data = lead.to_dict() if isinstance(lead, LeadRecord) else dict(lead)
        if not data.get("lead_id"):
            conv_id = data.get("conversation_id") or "lead"
            data["lead_id"] = f"lead_{conv_id}"

        leads = cls.load_leads()
        lead_id = data["lead_id"]
        leads = [item for item in leads if item.get("lead_id") != lead_id]
        leads.insert(0, data)
        trimmed = leads[: cls.MAX_LEADS]
        LocalStorage.save_json(cls.LEADS_FILE, {"leads": trimmed})
        return data

    @classmethod
    def update_lead_stage(cls, lead_id: str, stage: str, notes: str = "") -> bool:
        """Update lead pipeline stage and notes."""
        lid_clean = str(lead_id or "").strip()
        if not lid_clean:
            return False

        leads = cls.load_leads()
        updated = False
        now_iso = datetime.now(timezone.utc).isoformat()
        for lead in leads:
            if str(lead.get("lead_id")) == lid_clean:
                lead["stage"] = str(stage)
                lead["updated_at"] = now_iso
                if notes:
                    lead["notes"] = notes
                updated = True
                break

        if updated:
            LocalStorage.save_json(cls.LEADS_FILE, {"leads": leads})
        return updated

    # --- Dashboard Metrics Aggregation ---

    @classmethod
    def get_dashboard_metrics(cls, account_id: str | None = None) -> dict[str, int]:
        """Aggregate real-time metrics across conversations, leads, and history."""
        acc_filter = str(account_id).strip() if account_id and str(account_id).strip() != "ALL" else None

        now = datetime.now(timezone.utc)
        start_of_day = datetime(now.year, now.month, now.day, tzinfo=timezone.utc).timestamp()

        history = cls.load_history()
        conversations = cls.load_conversations(account_id=acc_filter)
        leads = cls.load_leads(account_id=acc_filter)

        if acc_filter:
            history = [h for h in history if str(h.get("account_id")) == acc_filter]

        messages_today = sum(
            1 for h in history if float(h.get("epoch", 0.0) or 0.0) >= start_of_day
        )
        ai_replies_today = sum(
            1 for h in history if h.get("status") == "SENT" and float(h.get("epoch", 0.0) or 0.0) >= start_of_day
        )
        failed_replies = sum(
            1 for h in history if h.get("status") in ("ERROR", "FAILED")
        )

        active_conversations = len([
            c for c in conversations if c.get("state") not in (ConversationState.SENT.value, "CLOSED", "NOT_A_LEAD")
        ]) or len(conversations)

        human_review = sum(
            1 for c in conversations if c.get("state") == ConversationState.HUMAN_REVIEW.value
        )
        qualified_leads = sum(
            1 for lead in leads if lead.get("stage") == LeadStage.QUALIFIED.value
        )
        high_intent_leads = sum(
            1 for lead in leads if lead.get("stage") == LeadStage.HIGH_INTENT.value
        )
        calls_requested = sum(
            1 for lead in leads if lead.get("intent") == "PHONE_CALL" or "Call" in str(lead.get("preferred_contact", ""))
        )
        contacts_captured = sum(
            1 for lead in leads if lead.get("phone") or lead.get("email")
        )

        return {
            "active_conversations": active_conversations,
            "messages_today": messages_today,
            "ai_replies_today": ai_replies_today,
            "human_review": human_review,
            "qualified_leads": qualified_leads,
            "high_intent_leads": high_intent_leads,
            "calls_requested": calls_requested,
            "contacts_captured": contacts_captured,
            "failed_replies": failed_replies,
        }

