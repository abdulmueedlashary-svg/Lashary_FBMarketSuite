"""Tests for BulkCatalogService: CSV parsing, delimiters, import/export, templates."""

from pathlib import Path

from fbmarketsuite.services.bulk_catalog_service import BulkCatalogService
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage


def test_detect_delimiter():
    csv_sample = "Title,Price,Category\nPhone,100,Tech\nSofa,200,Home"
    assert BulkCatalogService.detect_delimiter(csv_sample) == ","

    tsv_sample = "Title\tPrice\tCategory\nPhone\t100\tTech\nSofa\t200\tHome"
    assert BulkCatalogService.detect_delimiter(tsv_sample) == "\t"

    semi_sample = "Title;Price;Category\nPhone;100;Tech\nSofa;200;Home"
    assert BulkCatalogService.detect_delimiter(semi_sample) == ";"


def test_parse_csv_data_with_header_aliases():
    raw = """product_name,sale_price,product_description,locations,keywords
MacBook Pro M3,1800,Excellent laptop,"Seattle, WA; Redmond, WA","apple, laptop, m3"
Gaming Chair,150,Ergonomic high back,"Austin, TX","chair, gaming"
"""
    records = BulkCatalogService.parse_csv_data(raw)
    assert len(records) == 2
    assert records[0]["title"] == "MacBook Pro M3"
    assert records[0]["price"] == "1800"
    assert records[0]["description"] == "Excellent laptop"
    assert len(records[0]["locations"]) == 2
    assert "apple" in records[0]["tags"]


def test_import_and_export_roundtrip(tmp_path):
    csv_file = tmp_path / "catalog.csv"
    csv_file.write_text(
        "Title,Price,Category,Condition,Description,Location,Images,Tags\n"
        "Sony WH-1000XM5,300,Electronics,New,Noise cancelling headphones,Miami, FL,img1.jpg; img2.jpg,sony, audio\n",
        encoding="utf-8",
    )

    ok, msg, count = BulkCatalogService.import_catalog_file(
        csv_file, group_name="Test Import Group", listing_type="item"
    )
    assert ok is True
    assert count == 1

    group = AutomationWorkspaceStorage.get_group("Test Import Group", "item")
    assert len(group["products"]) == 1
    assert group["products"][0]["title"] == "Sony WH-1000XM5"

    export_file = tmp_path / "exported.csv"
    exp_ok, exp_msg, exp_count = BulkCatalogService.export_catalog_file(
        export_file, group_name="Test Import Group", listing_type="item"
    )
    assert exp_ok is True
    assert exp_count == 1
    assert export_file.is_file()
    assert "Sony WH-1000XM5" in export_file.read_text(encoding="utf-8")


def test_generate_csv_template(tmp_path):
    template = tmp_path / "sample_template.csv"
    res = BulkCatalogService.generate_csv_template(template)
    assert res.is_file()
    text = res.read_text(encoding="utf-8")
    assert "Title,Price,Category" in text
    assert "iPhone 15" in text
