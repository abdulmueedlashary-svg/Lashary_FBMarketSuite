"""Tests for ContentSpinnerService: Spintax spinning, fancy fonts, hashtags, and listing quality analysis."""

from fbmarketsuite.services.content_spinner_service import ContentSpinnerService


def test_spintax_spinning():
    template = "{Hello|Hi|Hey} {World|Friend}!"
    spun = ContentSpinnerService.spin(template)
    assert any(spun.startswith(prefix) for prefix in ("Hello", "Hi", "Hey"))
    assert any(spun.endswith(suffix) for suffix in ("World!", "Friend!"))


def test_spintax_generate_variations():
    template = "{Option 1|Option 2|Option 3} - {Alpha|Beta|Gamma}"
    variations = ContentSpinnerService.generate_variations(template, count=5)
    assert len(variations) >= 3
    assert len(set(variations)) == len(variations)


def test_fancy_font_conversion():
    text = "Sale 2026"
    bold = ContentSpinnerService.to_fancy_font(text, "bold")
    italic = ContentSpinnerService.to_fancy_font(text, "italic")
    mono = ContentSpinnerService.to_fancy_font(text, "monospace")

    assert bold != text
    assert italic != text
    assert mono != text
    assert len(bold) > 0


def test_generate_hashtags():
    tags = ContentSpinnerService.generate_hashtags("Leather Recliner Chair", "Furniture", limit=5)
    assert len(tags) > 0
    assert any("Leather" in t or "Recliner" in t or "Furniture" in t for t in tags)
    assert all(t.startswith("#") for t in tags)


def test_listing_quality_analysis():
    # Good listing
    good_payload = {
        "title": "Vintage Solid Wood Dining Table and 4 Chairs",
        "price": "250",
        "description": "Solid oak dining table in excellent condition. Dimensions are 60x36 inches. Local pickup only.",
        "images": ["img1.jpg", "img2.jpg"],
    }
    good_res = ContentSpinnerService.analyze_listing_quality(good_payload)
    assert good_res["score"] >= 80
    assert good_res["status"] in ("Excellent", "Good")

    # High risk / flagged listing
    flagged_payload = {
        "title": "Replica Watch",
        "price": "0",
        "description": "Cheap copy fake watch cashapp only",
        "images": [],
    }
    bad_res = ContentSpinnerService.analyze_listing_quality(flagged_payload)
    assert bad_res["score"] < 50
    assert len(bad_res["flags"]) > 0
