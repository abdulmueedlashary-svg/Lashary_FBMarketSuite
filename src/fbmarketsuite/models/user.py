"""
User Profile Data Model for Lashary FBMarketSuite (Spark Mode)
"""

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.models.plan import SubscriptionPlan


PLACEHOLDER_DEVICE_ID = "ADD_DEVICE_ID_HERE"
DEVICE_ID_REGEX = re.compile(r"^LFM-[A-Fa-f0-9]{16}$", re.IGNORECASE)


@dataclass
class UserProfile:
    """
    Represents the authenticated user profile document (`users/{uid}`).
    
    Zero-Cost Spark Mode:
    Owner activates accounts and manages device approvals manually in Firebase Console.
    Authorized devices are stored in `authorizedDeviceIds: array<string>`.
    """
    uid: str
    email: str
    display_name: str
    email_verified: bool = False
    status: AccountStatus = AccountStatus.PENDING
    seat_limit: int = 0
    billing_cycle: Optional[str] = None
    plan: Optional[SubscriptionPlan] = None
    authorized_device_ids: List[str] = field(default_factory=lambda: [PLACEHOLDER_DEVICE_ID])
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    expires_at: Optional[str] = None
    suspension_reason: Optional[str] = None

    def is_subscription_expired(self, now: Optional[datetime] = None) -> bool:
        """Determines whether the user's subscription or trial has elapsed."""
        if self.status == AccountStatus.EXPIRED:
            return True
        if not self.expires_at:
            return False
        try:
            clean_str = str(self.expires_at).strip().replace("Z", "+00:00")
            exp_dt = datetime.fromisoformat(clean_str)
            if exp_dt.tzinfo is None:
                exp_dt = exp_dt.replace(tzinfo=timezone.utc)
            current_time = (now or datetime.now(timezone.utc)).astimezone(timezone.utc)
            return current_time >= exp_dt
        except Exception:
            return False

    @property
    def effective_status(self) -> AccountStatus:
        """Authoritative lifecycle status factoring in expiration timestamps."""
        if self.status == AccountStatus.SUSPENDED:
            return AccountStatus.SUSPENDED
        if self.is_subscription_expired():
            return AccountStatus.EXPIRED
        return self.status

    @property
    def is_access_allowed(self) -> bool:
        """True only if status is ACTIVE and subscription has not expired."""
        return self.effective_status == AccountStatus.ACTIVE

    @property
    def friendly_account_id(self) -> str:
        """Returns short display account ID (e.g. ACC-8F2A...)."""
        prefix = self.uid[:8].upper() if self.uid else "00000000"
        return f"ACC-{prefix}"

    def get_valid_authorized_device_ids(self) -> List[str]:
        """
        Returns ONLY valid hardware device IDs (matching LFM-XXXXXXXXXXXX).
        Filters out ADD_DEVICE_ID_HERE and invalid placeholders.
        """
        valid = []
        for dev_id in self.authorized_device_ids:
            if not dev_id:
                continue
            cleaned = str(dev_id).strip().upper()
            if (
                cleaned
                and cleaned != PLACEHOLDER_DEVICE_ID.upper()
                and DEVICE_ID_REGEX.match(cleaned)
                and cleaned not in valid
            ):
                valid.append(cleaned)
        return valid

    def get_effective_authorized_device_ids(self) -> List[str]:
        """Returns the authorized IDs that fit inside the purchased seat limit."""
        valid_devs = self.get_valid_authorized_device_ids()
        try:
            limit = max(0, int(self.seat_limit))
        except (TypeError, ValueError):
            limit = 0
        effective_limit = max(limit, len(valid_devs)) if limit == 0 and valid_devs else limit
        return valid_devs[:effective_limit]

    def is_device_authorized(self, current_device_id: str) -> bool:
        """
        Validates if current machine ID is present in valid authorized devices array
        and does not exceed seatLimit.
        """
        if not current_device_id or current_device_id == PLACEHOLDER_DEVICE_ID:
            return False

        normalized_current = str(current_device_id).strip().upper()
        effective_ids = [d.strip().upper() for d in self.get_effective_authorized_device_ids()]
        return normalized_current in effective_ids

    def to_initial_pending_dict(self) -> Dict[str, Any]:
        """Strict dictionary for initial client account creation under users/{uid}."""
        now_iso = datetime.now(timezone.utc).isoformat()
        return {
            "uid": self.uid,
            "email": self.email,
            "displayName": self.display_name,
            "emailVerified": self.email_verified,
            "status": "pending",
            "seatLimit": 0,
            "billingCycle": None,
            "plan": None,
            "subscription": None,
            "authorizedDeviceIds": [PLACEHOLDER_DEVICE_ID],
            "createdAt": now_iso,
            "updatedAt": now_iso,
        }

    def to_dict(self) -> Dict[str, Any]:
        """Serializes complete UserProfile for persistent local cache and IPC."""
        return {
            "uid": self.uid,
            "email": self.email,
            "displayName": self.display_name,
            "emailVerified": self.email_verified,
            "status": str(self.status.value if hasattr(self.status, 'value') else self.status),
            "seatLimit": self.seat_limit,
            "billingCycle": self.billing_cycle,
            "plan": self.plan.to_dict() if self.plan and hasattr(self.plan, 'to_dict') else None,
            "authorizedDeviceIds": list(self.authorized_device_ids),
            "createdAt": self.created_at,
            "updatedAt": self.updated_at,
            "expiresAt": self.expires_at,
            "suspensionReason": self.suspension_reason,
        }

    def to_harmless_client_update_dict(self) -> Dict[str, Any]:
        """Strict allowlist dictionary for customer profile updates."""
        now_iso = datetime.now(timezone.utc).isoformat()
        return {
            "displayName": self.display_name,
            "updatedAt": now_iso,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "UserProfile":
        """Constructs UserProfile from Firestore dictionary."""
        raw_status = data.get("status")
        if not raw_status and (data.get("isActive") is True or data.get("is_active") is True):
            raw_status = "active"
        status_val = AccountStatus.from_string(raw_status or "pending")
        plan_data = data.get("plan")
        plan_obj = SubscriptionPlan.from_dict(plan_data) if isinstance(plan_data, dict) else None
        
        dev_ids = data.get("authorizedDeviceIds") or data.get("authorized_device_ids")
        if not dev_ids and isinstance(data.get("devices"), list):
            dev_ids = [
                d.get("deviceId") or d.get("device_id") or d.get("id")
                for d in data["devices"]
                if isinstance(d, dict) and (d.get("deviceId") or d.get("device_id") or d.get("id"))
            ]
        if not isinstance(dev_ids, list):
            dev_ids = [PLACEHOLDER_DEVICE_ID]

        expires_val = (
            data.get("expiresAt")
            or data.get("expires_at")
            or (plan_obj.expires_at if plan_obj else None)
            or (data.get("subscription", {}).get("expiresAt") if isinstance(data.get("subscription"), dict) else None)
        )
        suspension_reason = (
            data.get("suspensionReason")
            or data.get("suspension_reason")
            or data.get("reason")
            or data.get("cause")
            or None
        )

        email_verified = data.get("emailVerified", data.get("email_verified"))
        if email_verified is None:
            email_verified = (status_val == AccountStatus.ACTIVE)

        user = cls(
            uid=data.get("uid", ""),
            email=data.get("email", ""),
            display_name=data.get("displayName") or data.get("email", "").split("@")[0],
            email_verified=bool(email_verified),
            status=status_val,
            seat_limit=data.get("seatLimit", 0),
            billing_cycle=data.get("billingCycle"),
            plan=plan_obj,
            authorized_device_ids=dev_ids,
            created_at=data.get("createdAt"),
            updated_at=data.get("updatedAt"),
            expires_at=expires_val,
            suspension_reason=str(suspension_reason).strip() if suspension_reason else None,
        )
        if user.is_subscription_expired():
            user.status = AccountStatus.EXPIRED
        return user
