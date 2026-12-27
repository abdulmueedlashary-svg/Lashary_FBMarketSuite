"""Lead intelligence, buyer intent parsing, contact extraction, and response validation."""

from __future__ import annotations

import logging
import re
from typing import Any

from fbmarketsuite.models.lead_model import (
    AccountProfile,
    BuyerIntent,
    LeadStage,
)

_log = logging.getLogger("fbmarketsuite.services.lead_intelligence_service")


class LeadIntelligenceService:
    """Core intelligence engine for analyzing buyer conversations and validating responses."""

    DEFAULT_ESCALATION_KEYWORDS = [
        "refund",
        "complaint",
        "scam",
        "fraud",
        "police",
        "lawyer",
        "attorney",
        "fake",
        "damaged",
        "broken",
        "cheated",
        "rip off",
        "report you",
        "stolen",
        "illegal",
        "harassment",
        "dispute",
    ]

    PHONE_REGEX_PATTERNS = [
        # Pakistan format: 0300-1234567, 0321 1234567, +923001234567
        re.compile(r"(?:(?:\+92|92|0)?3\d{2}[- ]?\d{7})\b"),
        # US/Canada/UK format: (555) 234-5678, +1-555-234-5678, 555-234-5678, 555.234.5678
        re.compile(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b"),
        # International generalized: +44 7911 123456, +971 50 123 4567
        re.compile(r"\+\d{1,4}[-.\s]?(?:\(?\d{1,4}\)?[-.\s]?)?\d{3,4}[-.\s]?\d{3,4}\b"),
        # 10-11 consecutive digits: 03001234567 or 1234567890
        re.compile(r"\b(?:\d{10,11})\b"),
    ]

    EMAIL_REGEX = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b")

    @classmethod
    def check_human_escalation(
        cls, message_text: str, custom_keywords: list[str] | None = None
    ) -> tuple[bool, str]:
        """Detect if conversation requires human takeover (complaints, anger, legal/fraud)."""
        msg_clean = message_text.casefold()
        keywords = list(custom_keywords or cls.DEFAULT_ESCALATION_KEYWORDS)

        for kw in keywords:
            kw_clean = kw.strip().casefold()
            if kw_clean and kw_clean in msg_clean:
                return True, f"Escalation keyword detected: '{kw}'"

        # Check for angry customer hostility
        if any(term in msg_clean for term in ("shut up", "idiot", "sue you", "bad seller", "liar", "thief")):
            return True, "Hostile or angry buyer tone detected"

        return False, ""

    @classmethod
    def classify_intent(cls, message_text: str, conversation_history: list[dict] | None = None) -> str:
        """Classify buyer's primary intent from latest message and context."""
        msg = message_text.casefold().strip()

        # 1. Escalation check
        is_esc, _ = cls.check_human_escalation(msg)
        if is_esc:
            return BuyerIntent.ESCALATION.value

        # 2. Phone / Call request
        if any(
            phrase in msg
            for phrase in (
                "call me",
                "can you call",
                "what's your number",
                "whats your number",
                "give me your number",
                "send your number",
                "your contact",
                "contact number",
                "whatsapp number",
                "text me",
                "phone number",
                "reach you on",
            )
        ) or any(pat.search(msg) for pat in cls.PHONE_REGEX_PATTERNS):
            return BuyerIntent.PHONE_CALL.value

        # 3. Price / Negotiation
        if any(
            phrase in msg
            for phrase in (
                "lowest price",
                "bottom dollar",
                "best price",
                "least you take",
                "lowest you can do",
                "any discount",
                "negotiable",
                "will you take",
                "can you do $",
                "give it for",
                "reduce the price",
                "last price",
            )
        ) or re.search(r"\b(?:take|offer)\s*\$?\d+", msg):
            return BuyerIntent.PRICE_NEGOTIATION.value

        # 4. Delivery / Shipping
        if any(
            phrase in msg
            for phrase in (
                "deliver",
                "delivery",
                "can you ship",
                "shipping",
                "drop off",
                "courier",
                "post it",
                "send to my address",
            )
        ):
            return BuyerIntent.DELIVERY_SHIPPING.value

        # 5. Location / Pickup
        if any(
            phrase in msg
            for phrase in (
                "where are you located",
                "where located",
                "your location",
                "what is the address",
                "whats the address",
                "pick up location",
                "pickup address",
                "where can i pick",
                "what city",
                "which area",
                "where to meet",
                "can i come now",
                "where can we meet",
            )
        ):
            return BuyerIntent.LOCATION_PICKUP.value

        # 6. Availability check
        if any(
            phrase in msg
            for phrase in (
                "is this available",
                "is it available",
                "still available",
                "still have this",
                "is this still for sale",
                "available today",
                "do you still have",
                "is this item available",
            )
        ):
            return BuyerIntent.AVAILABILITY.value

        # 7. Condition / More photos
        if any(
            phrase in msg
            for phrase in (
                "more pictures",
                "more photos",
                "any scratches",
                "working condition",
                "condition of",
                "send pics",
                "any flaws",
                "original box",
                "how old is it",
                "receipt",
            )
        ):
            return BuyerIntent.CONDITION_PHOTOS.value

        # 8. Vertical-specific queries (rentals, specs, services)
        if any(
            phrase in msg
            for phrase in (
                "deposit",
                "rent per month",
                "utilities included",
                "room available",
                "flat available",
                "mileage",
                "warranty",
                "service cost",
                "estimate",
            )
        ):
            return BuyerIntent.VERTICAL_SPECIFIC.value

        return BuyerIntent.GENERAL.value

    @classmethod
    def extract_contact_info(cls, message_text: str, all_messages: list[dict] | None = None) -> dict[str, str]:
        """Extract voluntary buyer contact details (phone, email, preferred method)."""
        combined_text = message_text
        if all_messages:
            combined_text = " \n ".join(
                str(m.get("text", "")) for m in all_messages if m.get("role") == "user"
            )

        extracted: dict[str, str] = {
            "phone": "",
            "email": "",
            "preferred_contact": "Marketplace Chat",
        }

        # Check for phone numbers
        for pat in cls.PHONE_REGEX_PATTERNS:
            match = pat.search(combined_text)
            if match:
                phone_raw = match.group(0).strip()
                # Exclude simple prices like 1000 or years like 2024 if misidentified
                digits_only = re.sub(r"\D", "", phone_raw)
                if len(digits_only) >= 7 and not (len(digits_only) == 4 and digits_only.startswith("20")):
                    extracted["phone"] = phone_raw
                    break

        # Check for email
        email_match = cls.EMAIL_REGEX.search(combined_text)
        if email_match:
            extracted["email"] = email_match.group(0).strip()

        # Determine preferred contact method
        text_lower = combined_text.casefold()
        if "whatsapp" in text_lower:
            extracted["preferred_contact"] = "WhatsApp"
        elif "call" in text_lower:
            extracted["preferred_contact"] = "Phone Call"
        elif "text" in text_lower or "sms" in text_lower:
            extracted["preferred_contact"] = "SMS Text"
        elif extracted["phone"]:
            extracted["preferred_contact"] = "Phone"
        elif extracted["email"]:
            extracted["preferred_contact"] = "Email"

        return extracted

    @classmethod
    def detect_lead_stage(
        cls,
        intent: str,
        contact_info: dict[str, str],
        escalation_found: bool,
        message_text: str,
    ) -> str:
        """Classify lead status in the sales funnel."""
        if escalation_found:
            return LeadStage.HUMAN_REVIEW.value

        if contact_info.get("phone") or intent == BuyerIntent.PHONE_CALL.value:
            return LeadStage.HIGH_INTENT.value

        if intent in (
            BuyerIntent.PRICE_NEGOTIATION.value,
            BuyerIntent.DELIVERY_SHIPPING.value,
            BuyerIntent.LOCATION_PICKUP.value,
            BuyerIntent.VERTICAL_SPECIFIC.value,
        ):
            return LeadStage.QUALIFIED.value

        if intent in (BuyerIntent.AVAILABILITY.value, BuyerIntent.CONDITION_PHOTOS.value):
            return LeadStage.INTERESTED.value

        msg_lower = message_text.casefold()
        if any(term in msg_lower for term in ("not interested", "nevermind", "pass on this", "too far", "scam")):
            return LeadStage.NOT_A_LEAD.value

        return LeadStage.NEW.value

    @classmethod
    def analyze_conversation(
        cls,
        latest_message: str,
        messages: list[dict[str, str]],
        account_profile: AccountProfile | None = None,
    ) -> dict[str, Any]:
        """Perform comprehensive conversation audit."""
        esc_keywords = account_profile.escalation_keywords if account_profile else None
        is_escalated, esc_reason = cls.check_human_escalation(latest_message, esc_keywords)
        intent = cls.classify_intent(latest_message, messages)
        contact_info = cls.extract_contact_info(latest_message, messages)
        lead_stage = cls.detect_lead_stage(intent, contact_info, is_escalated, latest_message)

        call_requested = intent == BuyerIntent.PHONE_CALL.value or bool(contact_info.get("phone"))

        return {
            "intent": intent,
            "lead_score": lead_stage,
            "contact_info": contact_info,
            "is_escalated": is_escalated,
            "escalation_reason": esc_reason,
            "call_requested": call_requested,
        }

    @classmethod
    def validate_response(
        cls,
        response_text: str,
        account_profile: AccountProfile | None = None,
        listing_context: dict[str, Any] | None = None,
    ) -> tuple[bool, str]:
        """Verify AI response adheres strictly to account configuration and anti-hallucination policies."""
        if not response_text or not response_text.strip():
            return False, "Generated response is empty."

        clean_resp = response_text.strip()
        resp_lower = clean_resp.casefold()

        # 1. Anti-hallucination phone check
        # If response contains a phone number, it MUST match the account's configured phone.
        for pat in cls.PHONE_REGEX_PATTERNS:
            match = pat.search(clean_resp)
            if match:
                found_phone = match.group(0).strip()
                configured_phone = account_profile.phone.strip() if account_profile else ""
                found_digits = re.sub(r"\D", "", found_phone)
                conf_digits = re.sub(r"\D", "", configured_phone)
                # If digits don't match configured phone, reject hallucinated phone
                if len(found_digits) >= 7 and (not conf_digits or found_digits not in conf_digits):
                    _log.warning("Validation rejected hallucinated phone: %s (allowed: %s)", found_phone, configured_phone)
                    return False, f"Hallucinated phone number '{found_phone}' does not match account configuration."

        # 2. Delivery policy check
        if account_profile and account_profile.delivery_policy == "PICKUP_ONLY":
            if any(
                claim in resp_lower
                for claim in ("yes i can deliver", "i deliver for free", "i will ship it", "can deliver to your house")
            ):
                return False, "Response promises delivery when account is configured for Local Pickup Only."

        # 3. Price policy check
        if account_profile and account_profile.price_policy == "FIRM":
            if any(
                claim in resp_lower
                for claim in ("i can do 50%", "how about half price", "i will reduce it heavily")
            ):
                return False, "Response offers unapproved price discounts on a Firm Price account."

        # 4. Length check (Enforce 1-3 concise sentences)
        sentences = [s.strip() for s in re.split(r"[.!?]+", clean_resp) if s.strip()]
        if len(sentences) > 4 and len(clean_resp) > 360:
            # Cleanly shorten to first 3 sentences
            shortened = ". ".join(sentences[:3]) + "."
            return True, shortened

        return True, clean_resp
