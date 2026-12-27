"""Create a deterministic 20-item synthetic QA group locked to Review mode."""

from __future__ import annotations

from copy import deepcopy

from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage


GROUP_NAME = "QA 20 Distinct - REVIEW ONLY"

LOCATIONS = [
    "Philadelphia, Pennsylvania", "Pittsburgh, Pennsylvania",
    "Allentown, Pennsylvania", "Reading City, Pennsylvania",
    "Erie, Pennsylvania", "Upper Darby, Pennsylvania",
    "Scranton, Pennsylvania", "Lower Merion, Pennsylvania",
    "Bensalem, Pennsylvania", "Abington, Pennsylvania",
    "Bethlehem, Pennsylvania", "Lancaster City, Pennsylvania",
    "Lower Paxton, Pennsylvania", "Bristol Township, Pennsylvania",
    "Millcreek Township, Pennsylvania", "Haverford, Pennsylvania",
    "Harrisburg, Pennsylvania", "Middletown Township, Pennsylvania",
    "York City, Pennsylvania", "Wilkes-Barre City, Pennsylvania",
]

PRODUCTS = [
    ("Desk Lamp", 24), ("Coffee Table", 85), ("Bookshelf", 72),
    ("Office Chair", 110), ("Floor Mirror", 64), ("Storage Cabinet", 95),
    ("Bedside Table", 49), ("Area Rug", 58), ("Wall Clock", 29),
    ("Kitchen Cart", 89), ("Shoe Rack", 38), ("Bar Stool Pair", 76),
    ("TV Stand", 120), ("Coat Rack", 34), ("Table Fan", 27),
    ("Plant Stand", 31), ("Laundry Hamper", 26), ("Entryway Bench", 105),
    ("Reading Chair", 135), ("Drawer Organizer Set", 22),
]


def main() -> None:
    source = AutomationWorkspaceStorage.get_group("Default")
    source_products = list(source.get("products") or [])
    template = deepcopy(source_products[0]) if source_products else {}
    images = list(template.get("images") or source.get("standard", {}).get("images") or [])
    products = []
    for index, ((name, price), location) in enumerate(zip(PRODUCTS, LOCATIONS), start=1):
        products.append({
            **template,
            "title": f"TEST ONLY - {name} QA {index:02d}",
            "price": str(price),
            "category": "Household",
            "condition": "New",
            "description": (
                f"Synthetic workflow fixture {index:02d}. TEST ONLY - DO NOT PUBLISH. "
                "Used to validate form filling, tab preparation, and resource scheduling."
            ),
            "location": location,
            "locations": [location],
            "images": images,
            "_listing_kind": "item",
            "_listing_index": index - 1,
            "_test_only": True,
        })
    payload = {
        "_test_only": True,
        "mode": "products",
        "standard": deepcopy(source.get("standard") or {}),
        "products": products,
    }
    if not AutomationWorkspaceStorage.save_group(GROUP_NAME, payload):
        raise RuntimeError("Could not save QA group")
    batch_names = []
    for batch_index, start in enumerate((0, 10), start=1):
        batch_name = f"QA Distinct - Batch {batch_index} of 2 - REVIEW ONLY"
        batch_payload = deepcopy(payload)
        batch_payload["products"] = deepcopy(products[start:start + 10])
        if not AutomationWorkspaceStorage.save_group(batch_name, batch_payload):
            raise RuntimeError(f"Could not save QA batch {batch_index}")
        batch_names.append(batch_name)
    print(
        f"created_group={GROUP_NAME!r} products={len(products)} review_only=True "
        f"batches={batch_names!r}"
    )


if __name__ == "__main__":
    main()
