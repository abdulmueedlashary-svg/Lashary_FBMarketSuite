import unittest
import sys
from pathlib import Path

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from fbmarketsuite.licensing.plan_models import PlanRegistry, PlanTier


class TestPricingEngine(unittest.TestCase):

    def test_annual_discount_calculation(self):
        """Verifies 20% annual discount formula: monthly * 12 * 0.80."""
        monthly_price = 1600
        # 1600 * 12 * 0.80 = 15360
        annual_price = PlanRegistry.calculate_annual_price(monthly_price, discount_percent=20)
        self.assertEqual(annual_price, 15360)

        # Savings = 19200 - 15360 = 3840
        solo_tier = PlanRegistry.get_plan_by_id("solo")
        self.assertIsNotNone(solo_tier)
        self.assertEqual(solo_tier.annual_price_pkr, 15360)
        self.assertEqual(solo_tier.annual_savings_pkr, 3840)

    def test_tiered_plans(self):
        """Verifies initial commercial tier catalog."""
        plans = PlanRegistry.get_standard_plans()
        self.assertEqual(len(plans), 6)

        plan_ids = [p.id for p in plans]
        self.assertIn("solo", plan_ids)
        self.assertIn("team_3", plan_ids)
        self.assertIn("team_6", plan_ids)
        self.assertIn("team_10", plan_ids)
        self.assertIn("business_25", plan_ids)
        self.assertIn("enterprise", plan_ids)

        team_3 = PlanRegistry.get_plan_by_id("team_3")
        self.assertEqual(team_3.seats, 3)
        self.assertEqual(team_3.monthly_price_pkr, 4300)

        enterprise = PlanRegistry.get_plan_by_id("enterprise")
        self.assertTrue(enterprise.is_custom)


if __name__ == "__main__":
    unittest.main()
