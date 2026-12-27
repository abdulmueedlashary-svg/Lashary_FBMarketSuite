"""
Account Lifecycle Status Enums & State Transition Rules
"""

from enum import Enum, auto


class AccountStatus(Enum):
    """
    Lifecycle statuses for customer accounts in Lashary FBMarketSuite.
    
    Transitions:
    - NOT_AUTHENTICATED: User is not logged in.
    - EMAIL_UNVERIFIED: Authenticated, but email address is unverified.
    - PENDING: Email verified, waiting for admin activation or manual payment.
    - ACTIVE: Subscription active, full application feature set unlocked.
    - SUSPENDED: Account suspended by administrator (violates terms or revoked).
    - EXPIRED: Paid subscription period has elapsed. Data preserved, automation locked.
    """
    NOT_AUTHENTICATED = "not_authenticated"
    EMAIL_UNVERIFIED = "email_unverified"
    PENDING = "pending"
    ACTIVE = "active"
    SUSPENDED = "suspended"
    EXPIRED = "expired"

    @classmethod
    def from_string(cls, status_str: str) -> "AccountStatus":
        """Converts string status from Firestore/API to AccountStatus enum safely."""
        if not status_str:
            return cls.PENDING
        normalized = str(status_str).strip().lower()
        if normalized in ("active", "enabled", "approved", "trial", "activated", "verified", "live", "valid"):
            return cls.ACTIVE
        if normalized in ("pending", "waiting", "unapproved", "inactive", "new"):
            return cls.PENDING
        if normalized in ("suspended", "banned", "blocked", "revoked", "disabled"):
            return cls.SUSPENDED
        if normalized in ("expired", "lapsed", "cancelled", "canceled"):
            return cls.EXPIRED
        for item in cls:
            if item.value == normalized:
                return item
        return cls.PENDING

    @property
    def is_feature_access_allowed(self) -> bool:
        """Determines if application automation features should be unlocked."""
        return self == AccountStatus.ACTIVE

    @property
    def requires_activation_page(self) -> bool:
        """Determines if user should be redirected to WhatsApp activation page."""
        return self == AccountStatus.PENDING

    @property
    def requires_renewal_page(self) -> bool:
        """Determines if user should be redirected to subscription renewal page."""
        return self == AccountStatus.EXPIRED

    @property
    def is_suspended(self) -> bool:
        """Determines if account access is completely disabled."""
        return self == AccountStatus.SUSPENDED
