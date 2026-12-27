"""Reconcile a draft-only batch from a previously captured read-only inventory."""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from fbmarketsuite.automation.runner import MarketplaceAutomationRunner
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage


def normalized_payload(payload: dict) -> dict:
    ignored = {"_listing_index", "location", "locations"}
    return {key: value for key, value in payload.items() if key not in ignored}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--batch", required=True)
    parser.add_argument("--inventory-log", type=Path, required=True)
    options = parser.parse_args()

    text = options.inventory_log.read_text(encoding="utf-8")
    ids = re.findall(r"^CARD index=\d+ id=(\d+)\b", text, flags=re.MULTILINE)
    if not ids or len(ids) != len(set(ids)):
        raise RuntimeError("Inventory contains no IDs or duplicate IDs")

    records = sorted(
        (rec for rec in WorkspaceStorage.load_facebook_drafts() if rec.get("batch_id") == options.batch),
        key=lambda rec: int(rec.get("product_index", 0)),
    )
    if len(records) != len(ids):
        raise RuntimeError(f"Count mismatch: records={len(records)} inventory={len(ids)}")
    if any(rec.get("status") != "DRAFT_SAVED_ID_UNRESOLVED" for rec in records):
        raise RuntimeError("Batch includes a record that is not unresolved")
    baseline = normalized_payload(dict(records[0].get("payload") or {}))
    if any(normalized_payload(dict(rec.get("payload") or {})) != baseline for rec in records[1:]):
        raise RuntimeError("Payloads differ beyond deferred location fields")

    # Facebook displays newest first; the batch records are ordered oldest first.
    for record, draft_id in zip(records, reversed(ids)):
        draft_url = MarketplaceAutomationRunner.BASE_URL + f"/marketplace/edit/?listing_id={draft_id}"
        ok = WorkspaceStorage.update_facebook_draft_status(
            record["id"],
            "DRAFT_SAVED_ID_CAPTURED",
            message="Exact ID reconciled from visible Facebook Draft card inventory",
            facebook_draft_id=draft_id,
            facebook_draft_url=draft_url,
            capture_confidence="high",
            capture_reason="unique visible draft-card ID; chronological reconciliation",
        )
        if not ok:
            raise RuntimeError(f"Could not update product index {record.get('product_index')}")

    print(f"RECONCILED batch={options.batch} count={len(records)}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
