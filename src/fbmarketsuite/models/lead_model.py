"""Data models and enums for AI Auto-Reply & Lead Intelligence."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class BuyerIntent(str, Enum):
    AVAILABILITY = "AVAILABILITY"
    DELIVERY_SHIPPING = "DELIVERY_SHIPPING"
    PRICE_NEGOTIATION = "PRICE_NEGOTIATION"
    LOCATION_PICKUP = "LOCATION_PICKUP"
    PHONE_CALL = "PHONE_CALL"
    CONDITION_PHOTOS = "CONDITION_PHOTOS"
    VERTICAL_SPECIFIC = "VERTICAL_SPECIFIC"
    GENERAL = "GENERAL"
    ESCALATION = "ESCALATION"


class LeadStage(str, Enum):
    NEW = "NEW"
    INTERESTED = "INTERESTED"
    QUALIFIED = "QUALIFIED"
    HIGH_INTENT = "HIGH INTENT"
    CONTACTED = "CONTACTED"
    CLOSED = "CLOSED"
    NOT_A_LEAD = "NOT A LEAD"
    HUMAN_REVIEW = "HUMAN REVIEW"


class ConversationState(str, Enum):
    NEW_MESSAGE = "NEW_MESSAGE"
    READING = "READING"
    ANALYZING = "ANALYZING"
    GENERATING = "GENERATING"
    VALIDATING = "VALIDATING"
    READY_TO_SEND = "READY_TO_SEND"
    SENT = "SENT"
    FAILED = "FAILED"
    HUMAN_REVIEW = "HUMAN_REVIEW"
    FOLLOW_UP = "FOLLOW_UP"


class BusinessVertical(str, Enum):
    ROOM_RENTAL = "Room Rental"
    PROPERTY = "Property"
    ECOMMERCE = "E-commerce"
    FURNITURE = "Furniture"
    ELECTRONICS = "Electronics"
    LOCAL_SERVICES = "Local Services"
    VEHICLES = "Vehicles"
    LEAD_GENERATION = "Lead Generation"
    B2B = "B2B"
    GENERAL = "General / Retail"


@dataclass
class AccountProfile:
    account_id: str
    business_name: str = ""
    vertical: str = BusinessVertical.GENERAL.value
    location: str = ""
    phone: str = ""
    email: str = ""
    preferred_cta: str = "CALL_WHATSAPP"  # "CALL_WHATSAPP", "MESSAGE", "SCHEDULE_PICKUP", "VISIT_STORE"
    tone: str = "Friendly"  # "Professional", "Friendly", "Concise", "Warm", "Sales-focused", "Local business"
    delivery_policy: str = "PICKUP_ONLY"  # "PICKUP_ONLY", "DELIVERY_AVAILABLE", "DELIVERY_FEE"
    delivery_details: str = ""
    price_policy: str = "FIRM"  # "FIRM", "NEGOTIABLE"
    max_discount: str = ""  # e.g. "10%" or "$15"
    fallback_action: str = "ASK_CLARIFICATION"  # "ASK_CLARIFICATION" or "HUMAN_REVIEW"
    custom_rules: str = ""
    escalation_keywords: list[str] = field(
        default_factory=lambda: [
            "refund",
            "complaint",
            "scam",
            "fraud",
            "police",
            "lawyer",
            "attorney",
            "broken",
            "fake",
            "damaged",
            "manager",
            "cheated",
        ]
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "account_id": self.account_id,
            "business_name": self.business_name,
            "vertical": self.vertical,
            "location": self.location,
            "phone": self.phone,
            "email": self.email,
            "preferred_cta": self.preferred_cta,
            "tone": self.tone,
            "delivery_policy": self.delivery_policy,
            "delivery_details": self.delivery_details,
            "price_policy": self.price_policy,
            "max_discount": self.max_discount,
            "fallback_action": self.fallback_action,
            "custom_rules": self.custom_rules,
            "escalation_keywords": list(self.escalation_keywords),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> AccountProfile:
        if not isinstance(data, dict):
            data = {}
        return cls(
            account_id=str(data.get("account_id", "")),
            business_name=str(data.get("business_name", "")),
            vertical=str(data.get("vertical", BusinessVertical.GENERAL.value)),
            location=str(data.get("location", "")),
            phone=str(data.get("phone", "")),
            email=str(data.get("email", "")),
            preferred_cta=str(data.get("preferred_cta", "CALL_WHATSAPP")),
            tone=str(data.get("tone", "Friendly")),
            delivery_policy=str(data.get("delivery_policy", "PICKUP_ONLY")),
            delivery_details=str(data.get("delivery_details", "")),
            price_policy=str(data.get("price_policy", "FIRM")),
            max_discount=str(data.get("max_discount", "")),
            fallback_action=str(data.get("fallback_action", "ASK_CLARIFICATION")),
            custom_rules=str(data.get("custom_rules", "")),
            escalation_keywords=list(data.get("escalation_keywords") or []),
        )


@dataclass
class LeadRecord:
    lead_id: str
    conversation_id: str
    account_id: str
    account_name: str
    customer_name: str
    phone: str = ""
    email: str = ""
    preferred_contact: str = "Marketplace Chat"
    listing_title: str = ""
    vertical: str = BusinessVertical.GENERAL.value
    stage: str = LeadStage.NEW.value
    intent: str = BuyerIntent.GENERAL.value
    notes: str = ""
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "lead_id": self.lead_id,
            "conversation_id": self.conversation_id,
            "account_id": self.account_id,
            "account_name": self.account_name,
            "customer_name": self.customer_name,
            "phone": self.phone,
            "email": self.email,
            "preferred_contact": self.preferred_contact,
            "listing_title": self.listing_title,
            "vertical": self.vertical,
            "stage": self.stage,
            "intent": self.intent,
            "notes": self.notes,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> LeadRecord:
        if not isinstance(data, dict):
            data = {}
        return cls(
            lead_id=str(data.get("lead_id", "")),
            conversation_id=str(data.get("conversation_id", "")),
            account_id=str(data.get("account_id", "")),
            account_name=str(data.get("account_name", "")),
            customer_name=str(data.get("customer_name", "Buyer")),
            phone=str(data.get("phone", "")),
            email=str(data.get("email", "")),
            preferred_contact=str(data.get("preferred_contact", "Marketplace Chat")),
            listing_title=str(data.get("listing_title", "")),
            vertical=str(data.get("vertical", BusinessVertical.GENERAL.value)),
            stage=str(data.get("stage", LeadStage.NEW.value)),
            intent=str(data.get("intent", BuyerIntent.GENERAL.value)),
            notes=str(data.get("notes", "")),
            created_at=str(data.get("created_at", datetime.now(timezone.utc).isoformat())),
            updated_at=str(data.get("updated_at", datetime.now(timezone.utc).isoformat())),
        )


@dataclass
class ConversationRecord:
    conversation_id: str
    thread_id: str
    account_id: str
    account_name: str
    customer_name: str
    listing_title: str
    listing_price: str = ""
    latest_message: str = ""
    intent: str = BuyerIntent.GENERAL.value
    lead_score: str = LeadStage.NEW.value
    state: str = ConversationState.NEW_MESSAGE.value
    ai_draft: str = ""
    last_reply_sent: str = ""
    captured_contact: dict[str, str] = field(default_factory=dict)
    ai_paused: bool = False
    updated_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())

    def to_dict(self) -> dict[str, Any]:
        return {
            "conversation_id": self.conversation_id,
            "thread_id": self.thread_id,
            "account_id": self.account_id,
            "account_name": self.account_name,
            "customer_name": self.customer_name,
            "listing_title": self.listing_title,
            "listing_price": self.listing_price,
            "latest_message": self.latest_message,
            "intent": self.intent,
            "lead_score": self.lead_score,
            "state": self.state,
            "ai_draft": self.ai_draft,
            "last_reply_sent": self.last_reply_sent,
            "captured_contact": dict(self.captured_contact),
            "ai_paused": self.ai_paused,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> ConversationRecord:
        if not isinstance(data, dict):
            data = {}
        return cls(
            conversation_id=str(data.get("conversation_id", "")),
            thread_id=str(data.get("thread_id", "")),
            account_id=str(data.get("account_id", "")),
            account_name=str(data.get("account_name", "")),
            customer_name=str(data.get("customer_name", "Buyer")),
            listing_title=str(data.get("listing_title", "")),
            listing_price=str(data.get("listing_price", "")),
            latest_message=str(data.get("latest_message", "")),
            intent=str(data.get("intent", BuyerIntent.GENERAL.value)),
            lead_score=str(data.get("lead_score", LeadStage.NEW.value)),
            state=str(data.get("state", ConversationState.NEW_MESSAGE.value)),
            ai_draft=str(data.get("ai_draft", "")),
            last_reply_sent=str(data.get("last_reply_sent", "")),
            captured_contact=dict(data.get("captured_contact") or {}),
            ai_paused=bool(data.get("ai_paused", False)),
            updated_at=str(data.get("updated_at", datetime.now(timezone.utc).isoformat())),
        )
