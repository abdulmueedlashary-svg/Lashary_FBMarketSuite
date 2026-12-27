#!/usr/bin/env python3
"""
Lashary FBMarketSuite — Firebase Cloud Account CLI Manager
Usage:
    python scripts/manage_firebase_account.py --list
    python scripts/manage_firebase_account.py --get user@example.com
    python scripts/manage_firebase_account.py --email user@example.com --status active
    python scripts/manage_firebase_account.py --email user@example.com --suspend "Terms violation"
    python scripts/manage_firebase_account.py --email user@example.com --unsuspend
    python scripts/manage_firebase_account.py --email user@example.com --extend-days 30
    python scripts/manage_firebase_account.py --email user@example.com --add-hwid LFM-XXXXXXXXXXXX
    python scripts/manage_firebase_account.py --email user@example.com --plan solo --seats 1
"""

import argparse
import json
import os
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure src is on python path
REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "src"))

from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.firebase.firestore_rest import FirestoreREST


def get_all_users(config: FirebaseConfig) -> List[Dict[str, Any]]:
    """Fetches all user documents from Firestore."""
    url = f"https://firestore.googleapis.com/v1/projects/{config.project_id}/databases/(default)/documents/users?pageSize=300"
    req = urllib.request.Request(url, method="GET")
    users = []
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            for doc in data.get("documents", []):
                uid = doc.get("name", "").split("/")[-1]
                fields = doc.get("fields", {})
                parsed = FirestoreREST._parse_firestore_fields(fields)
                parsed["uid"] = uid
                users.append(parsed)
    except Exception as e:
        print(f"[ERROR] Failed to fetch users: {e}", file=sys.stderr)
    return users


def find_user(config: FirebaseConfig, identifier: str) -> Optional[Dict[str, Any]]:
    """Finds user by email or UID."""
    ident = identifier.strip().lower()
    all_users = get_all_users(config)
    for u in all_users:
        if u.get("uid", "").lower() == ident or u.get("email", "").lower() == ident:
            return u
    return None


def update_user_fields(config: FirebaseConfig, uid: str, updates: Dict[str, Any]) -> bool:
    """Updates specific fields on a user document using Firestore updateMask."""
    if not updates:
        return True

    # Always stamp updatedAt
    updates["updatedAt"] = datetime.now(timezone.utc).isoformat()

    field_paths = "&".join(f"updateMask.fieldPaths={urllib.parse.quote(k)}" for k in updates.keys())
    url = f"https://firestore.googleapis.com/v1/projects/{config.project_id}/databases/(default)/documents/users/{uid}?{field_paths}"

    fs_fields = FirestoreREST._to_firestore_fields(updates)
    payload = json.dumps({"fields": fs_fields}).encode("utf-8")

    req = urllib.request.Request(
        url,
        data=payload,
        headers={"Content-Type": "application/json"},
        method="PATCH",
    )
    try:
        with urllib.request.urlopen(req, timeout=15):
            return True
    except urllib.error.HTTPError as e:
        err_body = e.read().decode("utf-8")
        print(f"[ERROR] Firestore update failed (HTTP {e.code}): {err_body}", file=sys.stderr)
        return False
    except Exception as e:
        print(f"[ERROR] Network error updating Firestore: {e}", file=sys.stderr)
        return False


def format_status(status: str, expires_at: Optional[str]) -> str:
    s = (status or "pending").lower()
    if s == "suspended":
        return "SUSPENDED"
    if expires_at:
        try:
            exp = datetime.fromisoformat(expires_at.replace("Z", "+00:00"))
            if datetime.now(timezone.utc) >= exp:
                return "EXPIRED"
        except Exception:
            pass
    return s.upper()


def main():
    parser = argparse.ArgumentParser(description="Lashary FBMarketSuite Firebase Account CLI")
    parser.add_argument("--list", action="store_true", help="List all accounts in Firestore")
    parser.add_argument("--get", metavar="IDENTIFIER", help="View full profile for email or UID")
    parser.add_argument("--email", metavar="EMAIL", help="Target user email or UID for modifications")
    parser.add_argument("--status", choices=["active", "pending", "suspended", "expired"], help="Set account status")
    parser.add_argument("--suspend", metavar="REASON", help="Suspend account with specific reason")
    parser.add_argument("--unsuspend", action="store_true", help="Unsuspend account (sets status=active and clears reason)")
    parser.add_argument("--extend-days", type=int, metavar="DAYS", help="Extend subscription expiry by N days from now")
    parser.add_argument("--set-expires", metavar="ISO_DATE", help="Set exact expiration date (e.g. 2026-12-31T23:59:59Z)")
    parser.add_argument("--add-hwid", metavar="HWID", help="Add hardware device ID to authorized devices")
    parser.add_argument("--remove-hwid", metavar="HWID", help="Remove hardware device ID")
    parser.add_argument("--clear-hwids", action="store_true", help="Clear all authorized hardware devices")
    parser.add_argument("--seats", type=int, metavar="SEATS", help="Set allowed seat limit (PCs)")
    parser.add_argument("--plan", metavar="PLAN_NAME", help="Set subscription plan (solo, team_3, team_6, team_10, business_25)")

    args = parser.parse_args()
    config = FirebaseConfig.load_from_env()

    if args.list:
        users = get_all_users(config)
        print(f"\nFound {len(users)} registered accounts in Firebase ({config.project_id}):\n")
        print(f"{'Email':<32} {'Status':<12} {'Plan':<10} {'Seats':<6} {'Expires At':<22} {'HWID Count'}")
        print("-" * 95)
        for u in users:
            email = u.get("email") or u.get("uid") or "N/A"
            status = format_status(u.get("status"), u.get("expiresAt"))
            plan = u.get("planName") or (u.get("plan", {}).get("plan_name") if isinstance(u.get("plan"), dict) else "Solo")
            seats = u.get("seatLimit", 0)
            exp = (u.get("expiresAt") or "None")[:19]
            devs = len(u.get("authorizedDeviceIds") or [])
            print(f"{email:<32} {status:<12} {str(plan):<10} {str(seats):<6} {exp:<22} {devs}")
        print()
        return

    if args.get:
        u = find_user(config, args.get)
        if not u:
            print(f"[NOT FOUND] No user matching '{args.get}' found.", file=sys.stderr)
            sys.exit(1)
        print(f"\nUser Profile: {u.get('email')} ({u.get('uid')})")
        print(json.dumps(u, indent=2))
        return

    target_id = args.email
    if not target_id:
        parser.print_help()
        sys.exit(0)

    u = find_user(config, target_id)
    if not u:
        print(f"[NOT FOUND] No user matching '{target_id}' found in Firestore.", file=sys.stderr)
        sys.exit(1)

    uid = u["uid"]
    email = u.get("email", uid)
    updates: Dict[str, Any] = {}

    if args.suspend:
        updates["status"] = "suspended"
        updates["suspensionReason"] = args.suspend.strip()
        print(f"[*] Suspending {email} with reason: '{args.suspend.strip()}'")

    if args.unsuspend:
        updates["status"] = "active"
        updates["suspensionReason"] = ""
        print(f"[*] Unsuspending {email} and setting status to 'active'")

    if args.status and not args.suspend and not args.unsuspend:
        updates["status"] = args.status
        print(f"[*] Setting status for {email} to '{args.status}'")

    if args.extend_days is not None:
        new_exp = (datetime.now(timezone.utc) + timedelta(days=args.extend_days)).isoformat()
        updates["expiresAt"] = new_exp
        if "status" not in updates and u.get("status") in ("expired", "pending"):
            updates["status"] = "active"
        print(f"[*] Extending subscription for {email} by {args.extend_days} days (Expires: {new_exp})")

    if args.set_expires:
        updates["expiresAt"] = args.set_expires.strip()
        print(f"[*] Setting expiration date for {email} to {args.set_expires.strip()}")

    current_devs = list(u.get("authorizedDeviceIds") or [])
    if args.clear_hwids:
        updates["authorizedDeviceIds"] = []
        print(f"[*] Cleared all authorized HWIDs for {email}")

    if args.add_hwid:
        hwid = args.add_hwid.strip().upper()
        if hwid not in current_devs:
            current_devs.append(hwid)
            updates["authorizedDeviceIds"] = current_devs
            print(f"[*] Added HWID {hwid} to {email}")
        else:
            print(f"[!] HWID {hwid} is already in authorized list.")

    if args.remove_hwid:
        hwid = args.remove_hwid.strip().upper()
        if hwid in current_devs:
            current_devs.remove(hwid)
            updates["authorizedDeviceIds"] = current_devs
            print(f"[*] Removed HWID {hwid} from {email}")

    if args.seats is not None:
        updates["seatLimit"] = int(args.seats)
        print(f"[*] Setting seat limit to {args.seats} for {email}")

    if args.plan:
        plan_name = args.plan.title()
        updates["plan"] = {
            "plan_id": args.plan.lower(),
            "plan_name": plan_name,
            "billing_cycle": u.get("billingCycle") or "monthly",
            "activated_at": datetime.now(timezone.utc).isoformat(),
        }
        print(f"[*] Setting plan to '{plan_name}' for {email}")

    if not updates:
        print("[!] No modifications specified. Use --help to view available options.")
        return

    ok = update_user_fields(config, uid, updates)
    if ok:
        print(f"[SUCCESS] Successfully updated account in Firebase Firestore: {email}")
        print(f"Updated fields: {list(updates.keys())}\n")
    else:
        print(f"[FAILURE] Could not update account in Firebase.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
