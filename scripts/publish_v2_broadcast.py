"""Publish official v2.0 broadcast announcement to local storage and Cloud Firestore."""

import json
import urllib.request
import urllib.error
from datetime import datetime, timezone
from pathlib import Path
import sys

REPO_ROOT = Path("G:/Saas Softwares/Lashary_FBMarketSuite")
sys.path.insert(0, str(REPO_ROOT / "src"))

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.firestore_rest import FirestoreREST
from fbmarketsuite.storage.local_storage import LocalStorage

BROADCAST_PAYLOAD = {
    "id": "broadcast-v2-production",
    "title": "⚡ OmniSeller v2.0 Released: 50x Thunder Blast & AI Video Studio",
    "message": "Upgrade to v2.0 now! 1 Facebook ID published in ~1 minute, AI Video Studio with Veo 3, Group Suite with 4h bumps, and Voice-to-Voice Rental Replies.",
    "type": "announcement",
    "targetVersion": "2.0.0",
    "downloadUrl": "https://lasharysoftwares.online/downloads/OmniSeller_v2.0_x64_Setup.exe",
    "actionText": "Download v2.0 Setup",
    "mandatory": False,
    "active": True,
    "author": "Lashary Softwares",
    "createdAt": datetime.now(timezone.utc).isoformat(),
    "updatedAt": datetime.now(timezone.utc).isoformat(),
}

def publish_local():
    """Saves broadcast to local cache so apps read it offline or before first sync."""
    data_dir = REPO_ROOT / "data"
    data_dir.mkdir(parents=True, exist_ok=True)
    (data_dir / "broadcast_cache.json").write_text(json.dumps(BROADCAST_PAYLOAD, indent=2), encoding="utf-8")
    
    # Also save via LocalStorage
    LocalStorage.save_json("broadcast_cache.json", BROADCAST_PAYLOAD)
    print("Local broadcast_cache.json saved successfully!")

def publish_firestore():
    """Attempts to write directly to Firestore broadcasts/latest."""
    cfg = FirebaseConfig.load_from_env()
    fs_fields = FirestoreREST._to_firestore_fields(BROADCAST_PAYLOAD)
    payload_bytes = json.dumps({"fields": fs_fields}).encode("utf-8")
    
    url = f"https://firestore.googleapis.com/v1/projects/{cfg.project_id}/databases/(default)/documents/broadcasts/latest"
    req = urllib.request.Request(
        url,
        data=payload_bytes,
        headers={"Content-Type": "application/json"},
        method="PATCH"
    )
    
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            print(f"Cloud Firestore updated successfully: {data.get('name')}")
    except urllib.error.HTTPError as e:
        err = e.read().decode("utf-8")
        print(f"Firestore update response (HTTP {e.code}): {err}")
    except Exception as e:
        print(f"Firestore connection result: {e}")

if __name__ == "__main__":
    publish_local()
    publish_firestore()
