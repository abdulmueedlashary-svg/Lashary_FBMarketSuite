"""1-Click CSV & Excel Bulk Catalog Importer, Exporter, and Validator."""

from __future__ import annotations

import csv
import io
import os
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage, DEFAULT_ITEM_GROUP
from fbmarketsuite.utils.path_safety import validate_local_path


class BulkCatalogService:
    """Enterprise-grade bulk product importer/exporter for CSV, TSV, and spreadsheet files."""

    HEADER_ALIASES = {
        "title": ["title", "product_title", "product_name", "name", "item_name", "item_title", "listing_title", "headline"],
        "price": ["price", "product_price", "cost", "amount", "sale_price"],
        "category": ["category", "product_category", "department", "cat"],
        "condition": ["condition", "product_condition", "item_condition", "quality"],
        "description": ["description", "desc", "body", "details", "product_description"],
        "location": ["location", "locations", "city", "zip", "zipcode", "postal_code", "area"],
        "images": ["images", "image", "photos", "photo", "image_paths", "image_folder", "img"],
        "tags": ["tags", "tag", "keywords", "hashtags"],
    }

    @classmethod
    def _normalize_header(cls, header: str) -> Optional[str]:
        cleaned = str(header or "").strip().lower().replace(" ", "_").replace("-", "_")
        for canon, aliases in cls.HEADER_ALIASES.items():
            if cleaned in aliases or any(cleaned == a for a in aliases):
                return canon
        return None

    @classmethod
    def detect_delimiter(cls, sample_text: str) -> str:
        """Auto-detect comma, semicolon, tab, or pipe delimiter."""
        candidates = [",", ";", "\t", "|"]
        lines = [l for l in sample_text.splitlines() if l.strip()][:5]
        if not lines:
            return ","
        best_delim = ","
        best_count = -1
        for delim in candidates:
            counts = [l.count(delim) for l in lines]
            if counts and counts[0] > 0 and len(set(counts)) == 1:
                # Consistent delimiter count across rows
                return delim
            avg_count = sum(counts) / len(counts) if counts else 0
            if avg_count > best_count:
                best_count = avg_count
                best_delim = delim
        return best_delim

    @classmethod
    def parse_csv_data(cls, content: str) -> List[Dict[str, Any]]:
        """Parses CSV/TSV content string into structured product records."""
        if not content.strip():
            return []

        delimiter = cls.detect_delimiter(content)
        f = io.StringIO(content.strip())
        reader = csv.reader(f, delimiter=delimiter)
        try:
            raw_headers = next(reader)
        except StopIteration:
            return []

        mapping = {}
        for idx, h in enumerate(raw_headers):
            canon = cls._normalize_header(h)
            if canon:
                mapping[idx] = canon

        records = []
        for row in reader:
            if not row or not any(str(c).strip() for c in row):
                continue
            item: Dict[str, Any] = {
                "title": "",
                "price": "0",
                "category": "Miscellaneous",
                "condition": "New",
                "description": "",
                "locations": [],
                "images": [],
                "tags": [],
            }
            for idx, val in enumerate(row):
                if idx in mapping:
                    field = mapping[idx]
                    val_str = str(val).strip()
                    if field in ("location", "locations"):
                        item["location"] = val_str
                        item["locations"] = [loc.strip() for loc in val_str.split(";") if loc.strip()] if ";" in val_str else [val_str]
                    elif field == "images":
                        # Support semicolon/comma separated paths or folder paths
                        if os.path.isdir(val_str):
                            p = Path(val_str)
                            item["images"] = [
                                str(img) for img in p.glob("*.*")
                                if img.suffix.lower() in {".jpg", ".jpeg", ".png", ".webp"}
                            ]
                        else:
                            parts = [img.strip() for img in val_str.replace(";", ",").split(",") if img.strip()]
                            item["images"] = parts
                    elif field == "tags":
                        item["tags"] = [t.strip().lstrip("#") for t in val_str.replace(";", ",").split(",") if t.strip()]
                    else:
                        item[field] = val_str

            if item["title"]:
                records.append(item)

        return records

    @classmethod
    def parse_catalog_data(
        cls,
        raw_data: str = "",
        *,
        file_path: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Parses CSV/TSV raw string or validated catalog file into structured API response."""
        content = raw_data
        target_path_raw = str(file_path or "").strip()
        if not target_path_raw and raw_data and "\n" not in raw_data and "\r" not in raw_data and "," not in raw_data and "\t" not in raw_data:
            maybe = raw_data.strip()
            if maybe.lower().endswith((".csv", ".tsv", ".txt")) or ".." in maybe or maybe.startswith(("\\\\", "//")):
                target_path_raw = maybe

        if target_path_raw:
            validated = validate_local_path(
                target_path_raw,
                label="Catalog file",
                allowed_extensions=(".csv", ".tsv", ".txt"),
            )
            assert validated is not None
            if not validated.is_file():
                raise ValueError(f"Catalog file not found: {validated.name}")
            content = validated.read_text(encoding="utf-8-sig", errors="replace")

        records = cls.parse_csv_data(content)
        return {
            "ok": True,
            "total_rows": len(records),
            "imported": len(records),
            "items": records,
            "products": records,
        }

    @classmethod
    def import_catalog_file(
        cls,
        file_path: Union[str, Path],
        group_name: str = "Imported Catalog",
        listing_type: str = "item",
    ) -> Tuple[bool, str, int]:
        """Imports CSV/TSV catalog file and creates or updates a data group."""
        p = Path(file_path)
        if not p.is_file():
            return False, f"File not found: {file_path}", 0

        try:
            raw_text = p.read_text(encoding="utf-8-sig", errors="replace")
            records = cls.parse_csv_data(raw_text)
            if not records:
                return False, "No valid product rows with titles found in file.", 0

            # Structure into automation group
            group_payload = {
                "mode": "products",
                "products": records,
                "standard": {
                    "tabs": 1,
                    "min_price": "",
                    "max_price": "",
                    "category": records[0].get("category", "Miscellaneous"),
                    "condition": records[0].get("condition", "New"),
                    "titles": [r["title"] for r in records],
                    "description": records[0].get("description", ""),
                    "descriptions": [r["description"] for r in records if r.get("description")],
                    "locations": records[0].get("locations", []),
                    "images": records[0].get("images", []),
                    "tags": records[0].get("tags", []),
                },
            }

            AutomationWorkspaceStorage.save_group(group_name, group_payload, listing_type)
            return True, f"Successfully imported {len(records)} products into group '{group_name}'.", len(records)
        except Exception as exc:
            return False, f"Import error: {exc}", 0

    @classmethod
    def export_catalog_file(
        cls,
        output_path: Union[str, Path],
        group_name: str = "Default",
        listing_type: str = "item",
    ) -> Tuple[bool, str, int]:
        """Exports an existing product group to a standard CSV file."""
        out_p = Path(output_path)
        group = AutomationWorkspaceStorage.get_group(group_name, listing_type)
        products = group.get("products", [])

        if not products and group.get("standard", {}).get("titles"):
            # Synthesize from standard mode
            std = group["standard"]
            titles = std.get("titles", [])
            products = [
                {
                    "title": t,
                    "price": std.get("min_price", "0"),
                    "category": std.get("category", "Miscellaneous"),
                    "condition": std.get("condition", "New"),
                    "description": std.get("description", ""),
                    "locations": std.get("locations", []),
                    "images": std.get("images", []),
                    "tags": std.get("tags", []),
                }
                for t in titles
            ]

        if not products:
            return False, f"No products found in group '{group_name}' to export.", 0

        out_p.parent.mkdir(parents=True, exist_ok=True)
        with open(out_p, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Title", "Price", "Category", "Condition", "Description", "Location", "Images", "Tags"])
            for p in products:
                loc_str = "; ".join(p.get("locations", [])) if isinstance(p.get("locations"), list) else str(p.get("locations", ""))
                img_str = "; ".join(p.get("images", [])) if isinstance(p.get("images"), list) else str(p.get("images", ""))
                tags_str = "; ".join(p.get("tags", [])) if isinstance(p.get("tags"), list) else str(p.get("tags", ""))
                writer.writerow([
                    p.get("title", ""),
                    p.get("price", "0"),
                    p.get("category", "Miscellaneous"),
                    p.get("condition", "New"),
                    p.get("description", ""),
                    loc_str,
                    img_str,
                    tags_str,
                ])

        return True, f"Exported {len(products)} products to {out_p.name}", len(products)

    @classmethod
    def generate_csv_template(cls, output_path: Union[str, Path]) -> Path:
        """Generate a starter template CSV with clear sample records."""
        out_p = Path(output_path)
        out_p.parent.mkdir(parents=True, exist_ok=True)
        with open(out_p, "w", newline="", encoding="utf-8-sig") as f:
            writer = csv.writer(f)
            writer.writerow(["Title", "Price", "Category", "Condition", "Description", "Location", "Images", "Tags"])
            writer.writerow([
                "Apple iPhone 15 Pro Max 256GB Natural Titanium",
                "950",
                "Cell Phones & Accessories",
                "New",
                "Brand new sealed in box with original warranty. Cash or Zelle upon pickup.",
                "Los Angeles, CA; New York, NY",
                "C:/Photos/iphone1.jpg; C:/Photos/iphone2.jpg",
                "iphone, apple, smartphone, tech",
            ])
            writer.writerow([
                "Modern Velvet L-Shape Sectional Sofa",
                "450",
                "Furniture",
                "New",
                "Comfortable 3-seater corner sectional sofa with high density foam cushions. Same day pickup available.",
                "Houston, TX; Dallas, TX",
                "C:/Photos/sofa1.jpg",
                "sofa, couch, furniture, livingroom",
            ])
        return out_p
