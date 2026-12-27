"""Unit test suite for the v3.5 Allocator Engine (Images, Descriptions, Tags)."""

import pytest
from pathlib import Path
from tempfile import TemporaryDirectory

from fbmarketsuite.automation.allocator import (
    allocate_images,
    allocate_descriptions,
    allocate_tags,
    scan_image_folder,
)


def test_matrix_a_15_listings_50_images_1_each_unique():
    pool = [f"image_{i:02d}.jpg" for i in range(1, 51)]
    result = allocate_images(pool, listing_count=15, images_per_listing=1)
    assert len(result) == 15
    flat = [img for sub in result for img in sub]
    assert len(flat) == 15
    assert len(set(flat)) == 15
    assert flat == pool[:15]


def test_matrix_b_20_listings_15_images_1_each_unique_first():
    pool = [f"image_{i:02d}.jpg" for i in range(1, 16)]
    result = allocate_images(pool, listing_count=20, images_per_listing=1)
    assert len(result) == 20
    flat = [img for sub in result for img in sub]
    assert len(flat) == 20
    # First 15 must be 100% unique (all 15 pool images consumed)
    assert len(set(flat[:15])) == 15
    assert flat[:15] == pool
    # Remaining 5 are wrap-arounds
    assert flat[15:] == pool[:5]


def test_matrix_c_20_listings_25_images_1_each_unique():
    pool = [f"image_{i:02d}.jpg" for i in range(1, 26)]
    result = allocate_images(pool, listing_count=20, images_per_listing=1)
    assert len(result) == 20
    flat = [img for sub in result for img in sub]
    assert len(flat) == 20
    assert len(set(flat)) == 20
    assert flat == pool[:20]


def test_matrix_d_10_listings_30_images_3_each_maximum_uniqueness():
    pool = [f"image_{i:02d}.jpg" for i in range(1, 31)]
    result = allocate_images(pool, listing_count=10, images_per_listing=3)
    assert len(result) == 10
    flat = [img for sub in result for img in sub]
    assert len(flat) == 30
    assert len(set(flat)) == 30
    assert result[0] == ["image_01.jpg", "image_02.jpg", "image_03.jpg"]
    assert result[1] == ["image_04.jpg", "image_05.jpg", "image_06.jpg"]
    assert result[9] == ["image_28.jpg", "image_29.jpg", "image_30.jpg"]


def test_matrix_e_10_listings_15_images_3_each():
    pool = [f"image_{i:02d}.jpg" for i in range(1, 16)]
    result = allocate_images(pool, listing_count=10, images_per_listing=3)
    assert len(result) == 10
    flat = [img for sub in result for img in sub]
    assert len(flat) == 30
    # All 15 images must be used in the first 15 slots
    assert len(set(flat[:15])) == 15
    # Each individual listing has 3 distinct images
    for listing in result:
        assert len(listing) == 3
        assert len(set(listing)) == 3


def test_matrix_f_pool_expansion_recomputation_removes_duplication():
    # Initial state: 20 listings, 15 images -> unavoidable 5 duplicates
    initial_pool = [f"image_{i:02d}.jpg" for i in range(1, 16)]
    initial_alloc = allocate_images(initial_pool, listing_count=20, images_per_listing=1)
    flat_initial = [img for sub in initial_alloc for img in sub]
    assert len(set(flat_initial)) == 15

    # 10 additional images imported -> 25 total images
    expanded_pool = initial_pool + [f"image_{i:02d}.jpg" for i in range(16, 26)]
    expanded_alloc = allocate_images(expanded_pool, listing_count=20, images_per_listing=1)
    flat_expanded = [img for sub in expanded_alloc for img in sub]
    assert len(flat_expanded) == 20
    # Duplication is completely eliminated
    assert len(set(flat_expanded)) == 20


def test_multi_descriptions_allocation():
    descriptions = ["Description Alpha", "Description Beta", "Description Gamma"]
    # Rotate / Sequential
    result = allocate_descriptions(descriptions, listing_count=5, strategy="Rotate")
    assert result == [
        "Description Alpha", "Description Beta", "Description Gamma",
        "Description Alpha", "Description Beta"
    ]

    # Per-listing
    result_per = allocate_descriptions(descriptions, fallback_description="Fallback", listing_count=5, strategy="Per-listing")
    assert result_per == [
        "Description Alpha", "Description Beta", "Description Gamma",
        "Fallback", "Fallback"
    ]

    # Empty descriptions fallback
    result_empty = allocate_descriptions([], fallback_description="Default Desc", listing_count=3)
    assert result_empty == ["Default Desc", "Default Desc", "Default Desc"]


def test_multi_tags_allocation():
    tags = ["electronics,gadgets,tech", "home,kitchen,decor"]
    # Rotate
    result = allocate_tags(tags, listing_count=3, strategy="Rotate")
    assert result == [
        ["electronics", "gadgets", "tech"],
        ["home", "kitchen", "decor"],
        ["electronics", "gadgets", "tech"]
    ]

    # All combined
    result_all = allocate_tags(tags, listing_count=2, strategy="All")
    assert result_all == [
        ["electronics", "gadgets", "tech", "home", "kitchen", "decor"],
        ["electronics", "gadgets", "tech", "home", "kitchen", "decor"]
    ]

    # String input (should never split into characters)
    str_tags = "rental, apartment, 1 bedroom, 1 bathroom"
    result_str = allocate_tags(str_tags, listing_count=2, strategy="Rotate")
    assert result_str == [
        ["rental", "apartment", "1 bedroom", "1 bathroom"],
        ["rental", "apartment", "1 bedroom", "1 bathroom"]
    ]


def test_scan_image_folder():
    with TemporaryDirectory() as tmp:
        p = Path(tmp)
        (p / "sub").mkdir()
        (p / "img1.png").write_text("fake")
        (p / "img2.JPG").write_text("fake")
        (p / "sub" / "img3.webp").write_text("fake")
        (p / "notes.txt").write_text("ignore")

        images = scan_image_folder(p)
        assert len(images) == 3
        assert all(img.endswith((".png", ".JPG", ".webp")) for img in images)


def test_allocate_images_all_in_each_mode():
    pool = ["img1.jpg", "img2.jpg", "img3.jpg", "img4.jpg"]
    # 5 listings, all should get the entire pool of 4 images
    for strat in ["all_in_each", "all", "All Photos in Every Ad", "all in each", "ALL"]:
        allocations = allocate_images(pool, listing_count=5, strategy=strat)
        assert len(allocations) == 5
        for alloc in allocations:
            assert alloc == pool

    # Empty pool returns empty lists
    empty_alloc = allocate_images([], listing_count=3, strategy="all_in_each")
    assert empty_alloc == [[], [], []]

    # Zero listings returns empty list
    zero_alloc = allocate_images(pool, listing_count=0, strategy="all_in_each")
    assert zero_alloc == []

