"""Tests for ImageVariationService: EXIF stripping, hash mutation, batch generation, duplicate detection."""

import hashlib
import tempfile
from pathlib import Path
from PIL import Image

from fbmarketsuite.services.image_variation_service import ImageVariationService


def _create_dummy_image(path: Path, color=(200, 100, 50), size=(200, 200)) -> Path:
    img = Image.new("RGB", size, color=color)
    img.save(path, quality=95)
    return path


def test_image_variation_service_availability():
    assert ImageVariationService.is_pil_available() is True


def test_strip_exif_creates_clean_image(tmp_path):
    src = _create_dummy_image(tmp_path / "test.jpg")
    out = tmp_path / "clean.jpg"
    res = ImageVariationService.strip_exif(src, out)
    assert res.is_file()
    assert res.stat().st_size > 0


def test_dhash_calculation_and_hamming_distance(tmp_path):
    img1 = _create_dummy_image(tmp_path / "img1.jpg", color=(255, 0, 0))
    img2 = _create_dummy_image(tmp_path / "img2.jpg", color=(255, 0, 0))
    img3 = _create_dummy_image(tmp_path / "img3.jpg", color=(0, 255, 0))

    h1 = ImageVariationService.calculate_dhash(img1)
    h2 = ImageVariationService.calculate_dhash(img2)
    assert h1 == h2
    assert ImageVariationService.hamming_distance(h1, h2) == 0
    assert ImageVariationService.are_images_duplicate(img1, img2) is True


def test_generate_unique_variation_produces_distinct_hash(tmp_path):
    src = _create_dummy_image(tmp_path / "source.jpg", size=(300, 300))
    v1 = tmp_path / "var1.jpg"
    v2 = tmp_path / "var2.jpg"

    ImageVariationService.generate_unique_variation(src, v1, seed=42)
    ImageVariationService.generate_unique_variation(src, v2, seed=99)

    assert v1.is_file()
    assert v2.is_file()

    # Both variations must have distinct file content (SHA-256)
    with open(v1, "rb") as f1, open(v2, "rb") as f2:
        assert hashlib.sha256(f1.read()).hexdigest() != hashlib.sha256(f2.read()).hexdigest()


def test_batch_variations_generation(tmp_path):
    src = _create_dummy_image(tmp_path / "product.jpg", size=(250, 250))
    out_dir = tmp_path / "variants"

    results = ImageVariationService.generate_batch_variations(src, out_dir, count=5)
    assert len(results) == 5
    for r in results:
        assert r.is_file()


def _create_pattern_image(path: Path, pattern: str = "h", size=(200, 200)) -> Path:
    img = Image.new("RGB", size, color=(255, 255, 255))
    pixels = img.load()
    if pattern == "h":
        for y in range(size[1]):
            if (y // 10) % 2 == 0:
                for x in range(size[0]):
                    pixels[x, y] = (0, 0, 0)
    else:
        for x in range(size[0]):
            if (x // 10) % 2 == 0:
                for y in range(size[1]):
                    pixels[x, y] = (0, 0, 0)
    img.save(path, quality=95)
    return path


def test_scan_for_duplicates(tmp_path):
    img1 = _create_pattern_image(tmp_path / "a.jpg", pattern="h")
    img2 = _create_pattern_image(tmp_path / "b.jpg", pattern="h")
    img3 = _create_pattern_image(tmp_path / "c.jpg", pattern="v")

    clusters = ImageVariationService.scan_for_duplicates([img1, img2, img3])
    assert len(clusters) == 1
    lead_file = list(clusters.keys())[0]
    assert len(clusters[lead_file]) == 2

