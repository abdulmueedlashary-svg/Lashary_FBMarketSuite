"""
Subscription Plan Model
"""

from dataclasses import dataclass
from typing import Dict, Any, Optional


@dataclass
class SubscriptionPlan:
    """Represents user's active plan subscription status."""
    plan_id: str
    plan_name: str
    billing_cycle: str  # "monthly" or "annual"
    activated_at: Optional[str] = None
    expires_at: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "plan_id": self.plan_id,
            "plan_name": self.plan_name,
            "billing_cycle": self.billing_cycle,
            "activated_at": self.activated_at,
            "expires_at": self.expires_at,
        }

    @classmethod
    def from_dict(cls, data: Any) -> "SubscriptionPlan":
        if not data:
            return cls(plan_id="solo", plan_name="Solo", billing_cycle="monthly")
        if isinstance(data, str):
            p_id = data.strip().lower()
            return cls(
                plan_id=p_id or "solo",
                plan_name=p_id.title() if p_id else "Solo",
                billing_cycle="monthly"
            )
        if isinstance(data, dict):
            p_id = str(data.get("plan_id") or data.get("planId") or data.get("id") or "solo").strip().lower()
            p_name = str(data.get("plan_name") or data.get("planName") or data.get("name") or p_id.title())
            b_cycle = str(data.get("billing_cycle") or data.get("billingCycle") or "monthly").strip().lower()
            act_at = data.get("activated_at") or data.get("activatedAt")
            exp_at = data.get("expires_at") or data.get("expiresAt")
            return cls(
                plan_id=p_id,
                plan_name=p_name,
                billing_cycle=b_cycle,
                activated_at=act_at,
                expires_at=exp_at,
            )
        return cls(plan_id="solo", plan_name="Solo", billing_cycle="monthly")
