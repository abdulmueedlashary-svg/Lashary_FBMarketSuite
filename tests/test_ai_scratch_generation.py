import unittest
from unittest.mock import patch
from fbmarketsuite.services.ai_service import (
    AIService,
    AIServiceError,
    _clean_markdown_and_tags,
    _clean_single_title,
    _clean_single_tag,
)


class TestAiScratchGeneration(unittest.TestCase):
    def test_clean_markdown_and_tags(self):
        messy_text = (
            "### Brand New Dining Table\n\n"
            "**Features:**\n"
            "* Solid oak wood construction\n"
            "- Seats up to 6 people comfortably\n"
            "+ Scratch resistant finish\n\n"
            "Great price for #furniture #homedecor #dining\n\n"
            "Tags: dining table, oak wood, home goods, chair set"
        )
        cleaned = _clean_markdown_and_tags(messy_text)
        self.assertNotIn("**", cleaned)
        self.assertNotIn("###", cleaned)
        self.assertNotIn("#furniture", cleaned)
        self.assertNotIn("Tags: dining table", cleaned)
        self.assertIn("• Solid oak wood construction", cleaned)
        self.assertIn("• Seats up to 6 people comfortably", cleaned)
        self.assertIn("• Scratch resistant finish", cleaned)

    def test_clean_single_title(self):
        self.assertEqual(_clean_single_title('1. **Vintage Leather Sofa**'), "Vintage Leather Sofa")
        self.assertEqual(_clean_single_title('"Heavy Duty Power Drill"'), "Heavy Duty Power Drill")

    def test_clean_single_tag(self):
        self.assertEqual(_clean_single_tag('#DiningTable*'), "diningtable")
        self.assertEqual(_clean_single_tag('  **power tools**  '), "power tools")

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_scratch_raises_when_unconfigured(self, _mock_cfg):
        with self.assertRaises(AIServiceError):
            AIService.generate_listing_from_scratch(category="Household")

    @patch.object(AIService, "is_configured", return_value=True)
    @patch.object(
        AIService,
        "generate",
        return_value=(
            '{\n'
            '  "titles": ["Modern Solid Wood Coffee Table", "Rustic Oak Living Room Coffee Table"],\n'
            '  "description": "Handcrafted coffee table.\\n\\n• Solid oak construction\\n• Waterproof finish",\n'
            '  "tags": ["coffee table", "living room", "oak table", "wood furniture"],\n'
            '  "locations": ["Dallas, TX", "Austin, TX", "Houston, TX"],\n'
            '  "suggested_price": "85"\n'
            '}',
            "gemini-2.0-flash",
            120,
        ),
    )
    def test_generate_scratch_parses_json(self, _mock_gen, _mock_cfg):
        result = AIService.generate_listing_from_scratch(
            category="Furniture",
            keyword="Coffee Table",
            seed_title="Solid Wood Table",
            seed_description="Rustic table with shelf",
        )
        self.assertTrue(result["ok"])
        self.assertEqual(len(result["titles"]), 2)
        self.assertEqual(result["title"], "Modern Solid Wood Coffee Table")
        self.assertIn("• Solid oak construction", result["description"])
        self.assertIn("coffee table", result["tags"])
        self.assertEqual(result["price"], "85")

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_20_variations_fallback(self, _mock_cfg):
        base_item = {
            "title": "Air Fryer 6Qt",
            "description": "High quality air fryer in great condition.",
            "category": "Appliances",
            "condition": "New",
            "price": "60",
            "images": ["C:/photos/img1.jpg", "C:/photos/img2.jpg"],
        }
        res = AIService.generate_20_variations(base_item, total_count=20)
        self.assertTrue(res["ok"])
        self.assertEqual(res["count"], 20)
        self.assertEqual(len(res["products"]), 20)
        self.assertEqual(len(res["titles"]), 20)
        self.assertEqual(len(res["descriptions"]), 20)
        self.assertEqual(len(res["locations"]), 20)
        self.assertGreaterEqual(len(set(res["titles"])), 15)
        self.assertEqual(res["standard"]["tabs_to_open"], 20)
        self.assertEqual(len(res["standard"]["titles"]), 20)


    @patch.object(AIService, "is_configured", return_value=False)
    def test_fulfill_all_from_first(self, _mock_cfg):
        products = [
            {
                "title": "Master Gaming Chair",
                "description": "Ergonomic gaming chair.\n\n• Lumbar support\n• 360 swivel",
                "category": "Furniture",
                "condition": "New",
                "price": "120",
                "availability": "List as In Stock",
                "tags": "gaming chair, ergonomic, desk chair",
                "locations": "Dallas, TX",
                "images": ["C:/photos/f1/img1.jpg"],
            },
            {
                "title": "Folder 2",
                "description": "",
                "category": "",
                "condition": "",
                "price": "",
                "availability": "",
                "tags": "",
                "locations": "",
                "images": ["C:/photos/f2/imgA.jpg", "C:/photos/f2/imgB.jpg"],
            },
            {
                "title": "Folder 3",
                "description": "",
                "category": "",
                "condition": "",
                "price": "",
                "availability": "",
                "tags": "",
                "locations": "",
                "images": ["C:/photos/f3/imgZ.jpg"],
            },
        ]

        fulfilled = AIService.fulfill_all_from_first(products)
        self.assertEqual(len(fulfilled), 3)
        # Master should remain intact
        self.assertEqual(fulfilled[0]["title"], "Master Gaming Chair")
        self.assertEqual(fulfilled[0]["images"], ["C:/photos/f1/img1.jpg"])
        
        # Product 2 and 3 should have images preserved
        self.assertEqual(fulfilled[1]["images"], ["C:/photos/f2/imgA.jpg", "C:/photos/f2/imgB.jpg"])
        self.assertEqual(fulfilled[2]["images"], ["C:/photos/f3/imgZ.jpg"])
        
        # Product 2 and 3 should inherit Category, Condition, Price, Availability
        self.assertEqual(fulfilled[1]["category"], "Furniture")
        self.assertEqual(fulfilled[1]["condition"], "New")
        self.assertEqual(fulfilled[1]["price"], "120")
        self.assertEqual(fulfilled[1]["availability"], "List as In Stock")
        
        # Product 2 and 3 should have unique non-empty titles and descriptions
        self.assertIn("Gaming Chair", fulfilled[1]["title"])
        self.assertIn("•", fulfilled[1]["description"])
        self.assertTrue(len(fulfilled[1]["locations"]) > 0)
        self.assertNotEqual(fulfilled[1]["locations"], fulfilled[2]["locations"])

    @patch.object(AIService, "is_configured", return_value=False)
    def test_generate_seo_title_and_tags_and_description(self, _mock_cfg):
        title = AIService.generate_seo_title("Modern Sofa", "Furniture")
        self.assertTrue(len(title) > 5)
        self.assertNotIn("*", title)
        self.assertNotIn("#", title)

        tags = AIService.generate_seo_tags_list("Modern Sofa", "Furniture")
        self.assertEqual(len(tags), 20)
        for tag in tags:
            self.assertNotIn("#", tag)
            self.assertNotIn("*", tag)

        desc = AIService.generate_seo_description("Modern Sofa", "Furniture", "New")
        self.assertIn("•", desc)
        self.assertNotIn("*", desc)
        self.assertNotIn("#", desc)

if __name__ == "__main__":
    unittest.main()

