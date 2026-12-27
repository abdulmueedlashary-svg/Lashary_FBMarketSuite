"""
Commercial Plan Models & Pricing Calculations for OmniSeller by Lashary Softwares
Mass-Market Adoption Moat: $5-$10 USD / Rs. 1,600-2,500 PKR
UNLIMITED ACCOUNTS ON ALL TIERS. Gated strictly by PC Seats & Concurrent Threads.
"""

from dataclasses import dataclass
from typing import Optional, Dict, List
from fbmarketsuite.constants import BASE_SOLO_MONTHLY_PKR, ANNUAL_DISCOUNT_PERCENT


@dataclass
class PlanTier:
    """Represents a subscription plan tier."""
    id: str
    name: str
    seats: int
    monthly_price_pkr: int
    annual_price_pkr: int
    description: str
    is_custom: bool = False
    concurrent_threads: int = 1
    monthly_price_usd: int = 5
    annual_price_usd: int = 48
    unlimited_accounts: bool = True

    @property
    def annual_savings_pkr(self) -> int:
        """Calculates total PKR saved per year with annual billing."""
        full_year_monthly = self.monthly_price_pkr * 12
        return full_year_monthly - self.annual_price_pkr

    @property
    def annual_savings_usd(self) -> int:
        """Calculates total USD saved per year with annual billing."""
        full_year_monthly = self.monthly_price_usd * 12
        return full_year_monthly - self.annual_price_usd


class PlanRegistry:
    """Centralized catalog of subscription plans and dynamic pricing calculations."""

    @staticmethod
    def calculate_annual_price(monthly_price: int, discount_percent: int = ANNUAL_DISCOUNT_PERCENT) -> int:
        """Applies annual discount formula: monthly * 12 * (1 - discount_percent/100)."""
        full_price = monthly_price * 12
        discounted = full_price * (1.0 - (discount_percent / 100.0))
        return int(round(discounted))

    @classmethod
    def get_mass_market_plans(cls) -> List[PlanTier]:
        """Returns the 4 canonical OmniSeller mass-market adoption plans."""
        return [
            PlanTier(
                id="starter",
                name="Starter (Solo)",
                seats=1,
                concurrent_threads=1,
                monthly_price_usd=5,
                annual_price_usd=48,
                monthly_price_pkr=BASE_SOLO_MONTHLY_PKR, # Rs. 1,600 PKR
                annual_price_pkr=cls.calculate_annual_price(BASE_SOLO_MONTHLY_PKR),
                description="Mass-market single operator setup. Unlimited accounts, 1 PC seat, 1 concurrent runner.",
            ),
            PlanTier(
                id="pro",
                name="Professional",
                seats=3,
                concurrent_threads=3,
                monthly_price_usd=10,
                annual_price_usd=96,
                monthly_price_pkr=2500, # Rs. 2,500 PKR
                annual_price_pkr=cls.calculate_annual_price(2500),
                description="High-velocity growth tier. Unlimited accounts, 3 PC seats, 3 concurrent runners.",
            ),
            PlanTier(
                id="elite",
                name="Elite Enterprise",
                seats=6,
                concurrent_threads=8,
                monthly_price_usd=19,
                annual_price_usd=180,
                monthly_price_pkr=4500, # Rs. 4,500 PKR
                annual_price_pkr=cls.calculate_annual_price(4500),
                description="Commercial power user fleet. Unlimited accounts, 6 PC seats, 8 concurrent runners.",
            ),
            PlanTier(
                id="agency",
                name="Agency Fleet",
                seats=15,
                concurrent_threads=25,
                monthly_price_usd=39,
                annual_price_usd=370,
                monthly_price_pkr=8500, # Rs. 8,500 PKR
                annual_price_pkr=cls.calculate_annual_price(8500),
                description="Full agency scale. Unlimited accounts, 15 PC seats, 25 concurrent runners.",
            ),
        ]

    @classmethod
    def get_standard_plans(cls) -> List[PlanTier]:
        """Returns standard commercial plans preserving backward compatibility for existing accounts."""
        solo_monthly = BASE_SOLO_MONTHLY_PKR
        solo_annual = cls.calculate_annual_price(solo_monthly)

        return [
            PlanTier(
                id="solo",
                name="Solo",
                seats=1,
                concurrent_threads=1,
                monthly_price_usd=5,
                annual_price_usd=48,
                monthly_price_pkr=solo_monthly,
                annual_price_pkr=solo_annual,
                description="Ideal for single operators running 1 PC. Unlimited account imports."
            ),
            PlanTier(
                id="team_3",
                name="Team 3",
                seats=3,
                concurrent_threads=3,
                monthly_price_usd=10,
                annual_price_usd=96,
                monthly_price_pkr=4300,
                annual_price_pkr=cls.calculate_annual_price(4300),
                description="Designed for small teams managing up to 3 PCs."
            ),
            PlanTier(
                id="team_6",
                name="Team 6",
                seats=6,
                concurrent_threads=8,
                monthly_price_usd=19,
                annual_price_usd=180,
                monthly_price_pkr=8100,
                annual_price_pkr=cls.calculate_annual_price(8100),
                description="Growing agencies running up to 6 PCs."
            ),
            PlanTier(
                id="team_10",
                name="Team 10",
                seats=10,
                concurrent_threads=15,
                monthly_price_usd=29,
                annual_price_usd=280,
                monthly_price_pkr=12800,
                annual_price_pkr=cls.calculate_annual_price(12800),
                description="Established operations managing up to 10 PCs."
            ),
            PlanTier(
                id="business_25",
                name="Business 25",
                seats=25,
                concurrent_threads=25,
                monthly_price_usd=69,
                annual_price_usd=660,
                monthly_price_pkr=28000,
                annual_price_pkr=cls.calculate_annual_price(28000),
                description="High-volume businesses running up to 25 PCs."
            ),
            PlanTier(
                id="enterprise",
                name="Enterprise",
                seats=50,
                concurrent_threads=100,
                monthly_price_usd=0,
                annual_price_usd=0,
                monthly_price_pkr=0,
                annual_price_pkr=0,
                description="Custom solution for 50 to 100+ seats.",
                is_custom=True
            ),
        ]

    @classmethod
    def get_plan_by_id(cls, plan_id: str) -> Optional[PlanTier]:
        """Look up a plan tier by ID across mass-market and standard tiers with aliases."""
        clean_id = str(plan_id or "").strip().lower()
        alias_map = {
            "starter": "solo",
            "pro": "team_3",
            "elite": "team_6",
            "agency": "team_10",
        }
        # Check mass-market canonicals first
        for p in cls.get_mass_market_plans():
            if p.id == clean_id:
                return p
        # Check standard plans
        for p in cls.get_standard_plans():
            if p.id == clean_id:
                return p
        # Check aliases
        resolved = alias_map.get(clean_id)
        if resolved:
            for p in cls.get_standard_plans():
                if p.id == resolved:
                    return p
        return None
