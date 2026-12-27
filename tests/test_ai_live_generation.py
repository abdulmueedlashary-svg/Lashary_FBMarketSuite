import unittest
from unittest.mock import patch
from fbmarketsuite.services.ai_service import (
    AIService,
    AIServiceError,
    _clean_markdown_and_tags,
    _clean_single_title,
    _clean_single_tag,
)


class TestAiLiveGeneration(unittest.TestCase):
    """Tests for authentic real-time AI generation methods in AIService."""

    def test_clean_single_title_variations(self):
        self.assertEqual(_clean_single_title("1. **Solid Wood Dining Table**"), "Solid Wood Dining Table")
        self.assertEqual(_clean_single_title('"Ergonomic Office Chair"'), "Ergonomic Office Chair")
        self.assertEqual(_clean_single_title("- Like New iPhone 13 Pro Max -"), "Like New iPhone 13 Pro Max")
        self.assertEqual(_clean_single_title("Brand New Bicycle [Fast Pickup]"), "Brand New Bicycle [Fast Pickup]")

    def test_clean_single_tag_variations(self):
        self.assertEqual(_clean_single_tag("#furniture"), "furniture")
        self.assertEqual(_clean_single_tag("**sofa bed**"), "sofa bed")
        self.assertEqual(_clean_single_tag("  home decor,  "), "home decor")

    @patch.object(AIService, "is_configured", return_value=True)
    @patch.object(
        AIService,
        "generate",
        return_value=(
            "Brand New Solid Oak Dining Table\n"
            "Modern Wood Dining Table - Mint Condition\n"
            "Heavy Duty Oak Table (Fast Pickup)\n"
            "Rustic Kitchen Dining Table\n"
            "Solid Wood Dining Table - Must Go\n",
            "gemini-flash-latest",
            95,
        ),
    )
    def test_generate_seo_titles_configured(self, mock_gen, mock_cfg):
        result = AIService.generate_seo_titles(
            seed_title="Dining Table",
            category="Furniture",
            count=5,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["model"], "gemini-flash-latest")
        self.assertEqual(result["latency_ms"], 95)
        self.assertGreaterEqual(len(result["titles"]), 4)
        for title in result["titles"]:
            self.assertNotIn("*", title)
            self.assertNotIn("#", title)

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_seo_titles_unconfigured_fallback(self, mock_cfg):
        result = AIService.generate_seo_titles(
            seed_title="Gaming Monitor",
            category="Electronics",
            count=8,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["model"], "local_fallback")
        self.assertEqual(result["latency_ms"], 0)
        self.assertEqual(len(result["titles"]), 8)
        self.assertTrue(any("Gaming Monitor" in t for t in result["titles"]))

    @patch.object(AIService, "is_configured", return_value=True)
    @patch.object(
        AIService,
        "generate",
        return_value=(
            "Dallas, TX\n"
            "Houston, TX\n"
            "Miami, FL\n"
            "Atlanta, GA\n"
            "Phoenix, AZ\n",
            "gemini-flash-lite-latest",
            110,
        ),
    )
    def test_generate_ai_locations_configured(self, mock_gen, mock_cfg):
        result = AIService.generate_ai_locations(
            seed_title="Patio Furniture",
            category="Home & Garden",
            count=5,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["model"], "gemini-flash-lite-latest")
        self.assertEqual(result["latency_ms"], 110)
        self.assertGreaterEqual(len(result["locations"]), 4)
        for loc in result["locations"]:
            self.assertIn(",", loc)

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_ai_locations_unconfigured_fallback(self, mock_cfg):
        result = AIService.generate_ai_locations(
            seed_title="Patio Furniture",
            category="Home & Garden",
            count=6,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["model"], "local_fallback")
        self.assertEqual(len(result["locations"]), 6)
        for loc in result["locations"]:
            self.assertIn(",", loc)

    @patch.object(AIService, "is_configured", return_value=True)
    @patch.object(
        AIService,
        "generate",
        return_value=(
            '{\n'
            '  "titles": ["Brand New Electric Scooter", "Fast Foldable Commuter Scooter", "Top Rated Electric Scooter"],\n'
            '  "description": "Premium commuter scooter in box.\\n\\n• Up to 25mph speed\\n• Long range battery\\n• Folds in 3 seconds",\n'
            '  "tags": ["scooter", "electric scooter", "commuter", "escooter", "folding scooter"],\n'
            '  "locations": ["Los Angeles, CA", "San Diego, CA", "Austin, TX"],\n'
            '  "suggested_price": "299"\n'
            '}',
            "gemini-flash-latest",
            210,
        ),
    )
    def test_generate_full_listing_preview_configured(self, mock_gen, mock_cfg):
        result = AIService.generate_full_listing_preview(
            subject="Electric Scooter",
            category="Sporting Goods",
            condition="New",
            existing_desc="Brand new in packaging.",
            count=5,
        )
        self.assertTrue(result["ok"])
        self.assertEqual(result["model"], "gemini-flash-latest")
        self.assertEqual(result["latency_ms"], 210)
        self.assertEqual(len(result["titles"]), 3)
        self.assertEqual(result["titles"][0], "Brand New Electric Scooter")
        self.assertIn("• Up to 25mph speed", result["description"])
        self.assertNotIn("**", result["description"])
        self.assertIn("electric scooter", result["tags"])
        self.assertEqual(len(result["tags_list"]), 5)
        self.assertEqual(len(result["locations_list"]), 3)
        self.assertEqual(result["price"], "299")

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_full_listing_preview_unconfigured_raises(self, mock_cfg):
        with self.assertRaises(AIServiceError):
            AIService.generate_full_listing_preview(
                subject="Electric Scooter",
                category="Sporting Goods",
            )

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_seo_description_aliases(self, mock_cfg):
        desc1 = AIService.generate_seo_description(
            seed_title="Coffee Table",
            existing_desc="Smoke free home",
        )
        desc2 = AIService.generate_seo_description(
            seed_title="Coffee Table",
            existing_description="Smoke free home",
        )
        self.assertIn("•", desc1)
        self.assertIn("•", desc2)


if __name__ == "__main__":
    unittest.main()
