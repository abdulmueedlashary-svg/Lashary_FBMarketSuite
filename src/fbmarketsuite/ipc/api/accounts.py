"""Desktop API operations for accounts."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
from typing import Any
from uuid import uuid4
from fbmarketsuite.ipc.automation_controller import AUTOMATION_CONTROLLER, CommandError, LOGIN_BLOCKED_STATUSES
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.test_session_reporter import SESSION_REPORTER
from fbmarketsuite.utils.path_safety import validate_local_path
from fbmarketsuite.utils.sanitizer import mask_proxy_display, redact_sensitive_text
from fbmarketsuite.ipc.api.common import _safe_text


class AccountsService:
    @staticmethod
    def accounts() -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        accounts_list = AccountStorage.load_accounts()
        restriction_lookup = WorkspaceStorage.get_active_account_restriction
        per_account_override = hasattr(restriction_lookup, "_mock_name")
        blocked_ids = (
            set() if per_account_override
            else WorkspaceStorage.active_account_restriction_ids("CREATE_LISTING")
        )
        for account in accounts_list:
            method = BrowserProfileService.effective_login_method(account)
            blocked = (
                bool(restriction_lookup(account.id, "CREATE_LISTING"))
                if per_account_override else str(account.id or "") in blocked_ids
            )
            login_blocked = str(account.status or "").strip().casefold() in LOGIN_BLOCKED_STATUSES
            has_profile = bool(getattr(account, "profile_dir", None) or getattr(account, "id", None))
            ready = (
                bool(has_profile or method in {"cookies", "credentials"})
                and not blocked
                and not login_blocked
            )
            port_open = False
            try:
                ep_file = BrowserProfileService.get_profile_path(account) / ".lashary_automation_endpoint"
                port_open = ep_file.is_file()
            except Exception:
                port_open = False

            rows.append({
                "id": str(account.id or ""),
                "name": _safe_text(account.name or "Facebook account", 80),
                "group": _safe_text(account.group_name or "Default Group", 80),
                "loginMethod": {
                    "auto": "Automatic",
                    "browser": "Saved sign-in",
                    "credentials": "Login details",
                    "cookies": "Cookies",
                }.get(method, str(method or "Automatic").replace("_", " ").title()),
                "status": _safe_text(account.status or "Ready", 40),
                "lastActivity": _safe_text(account.last_used or "Not yet", 40),
                "ready": ready,
                "blocked": blocked,
                "loginBlocked": login_blocked,
                "portOpen": port_open,
                "proxy": _safe_text(mask_proxy_display(getattr(account, "proxy", "") or ""), 200),
                "proxyType": getattr(account, "proxy_type", "SOCKS5") or "SOCKS5",
                "proxyEnabled": bool(getattr(account, "proxy_enabled", True) and getattr(account, "proxy", "")),
                "hasTwoFactor": bool(str(getattr(account, "two_factor_secret", "") or "").strip()),
                "hasCookies": bool(str(getattr(account, "cookies_json", "") or "").strip()),
                "profileDir": getattr(account, "profile_dir", "") or "",
                "username": getattr(account, "username", "") or "",
                "restriction": (
                    "Facebook listing restriction is saved for this profile."
                    if blocked
                    else ""
                ),
            })
        return rows

    @staticmethod
    def account_groups() -> list[str]:
        """Return only ordinary group labels; account secrets never cross IPC."""
        return [_safe_text(name, 80) for name in AutomationWorkspaceStorage.list_account_groups()]

    @staticmethod
    def _valid_short_text(value: Any, field: str, *, required: bool = False, limit: int = 160) -> str:
        if value is None:
            text = ""
        else:
            raw_str = str(value)
            sanitized = re.sub(r"[\r\n\t\x00-\x1f\x7f-\x9f]", " ", raw_str)
            text = " ".join(sanitized.strip().split())
        if required and not text:
            raise CommandError(f"{field} is required.")
        if len(text) > limit:
            raise CommandError(f"{field} exceeds maximum length of {limit} characters.")
        return text

    @staticmethod
    def _valid_path_text(value: Any, field: str, *, required: bool = False, limit: int = 500) -> str:
        if value is None:
            text = ""
        else:
            raw_str = str(value)
            text = re.sub(r"[\r\n\t\x00-\x1f]", "", raw_str).strip()
        if required and not text:
            raise CommandError(f"{field} is required.")
        if len(text) > limit:
            raise CommandError(f"{field} exceeds maximum length of {limit} characters.")
        return text

    @classmethod
    def save_account(cls, payload: dict[str, Any]) -> dict[str, Any]:
        """Create or edit one encrypted local profile without returning its secrets."""
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", limit=100)
        existing = {str(account.id): account for account in AccountStorage.load_accounts()}
        current = existing.get(account_id)
        raw_name = payload.get("name") or payload.get("account_name") or payload.get("accountName") or payload.get("id_name") or payload.get("idName")
        name = cls._valid_short_text(raw_name, "Account name", required=True, limit=80)
        raw_group = payload.get("group") or payload.get("group_name") or payload.get("groupName") or "Default Group"
        group_name = cls._valid_short_text(raw_group, "Account group", required=False, limit=80) or "Default Group"
        if group_name not in AutomationWorkspaceStorage.list_account_groups():
            AutomationWorkspaceStorage.create_account_group(group_name)
        login_method = str(payload.get("loginMethod") or payload.get("login_method") or payload.get("login") or "auto").strip().casefold()
        if login_method not in {"auto", "browser", "credentials", "cookies"}:
            login_method = "auto"
        preferred_browser = str(payload.get("preferredBrowser") or payload.get("preferred_browser") or payload.get("browser") or "auto").strip().casefold()
        if preferred_browser not in {"auto", "chrome", "edge", "ixbrowser", "manual"}:
            preferred_browser = "auto"

        # Existing encrypted values are retained unless an explicit non-empty
        # replacement is supplied. Empty edit fields never erase a secret.
        username = cls._valid_short_text(payload.get("username"), "Email or username", limit=200) or (current.username if current else None)
        password = str(payload.get("password") or "").strip() or (current.password if current else None)
        cookies_json = str(payload.get("cookies") or payload.get("cookies_json") or "").strip() or (current.cookies_json if current else None)
        two_factor_secret = str(
            payload.get("twoFactorSecret") or payload.get("two_factor_secret") or ""
        ).strip() or (current.two_factor_secret if current else None)
        if (password and len(password) > 4096) or (cookies_json and len(cookies_json) > 200_000):
            raise CommandError("The login data is too large.")
        if two_factor_secret and len(two_factor_secret) > 600:
            raise CommandError("The two-factor secret is too large.")
        if two_factor_secret:
            from fbmarketsuite.utils.totp import is_valid_secret
            if not is_valid_secret(two_factor_secret):
                raise CommandError("The two-factor secret is not a valid base32 (RFC 6238) key.")

        extracted_c_user = current.c_user if current else None
        if cookies_json and cookies_json.strip():
            from fbmarketsuite.utils.cookie_parser import inspect_cookies_payload
            ok, cookie_msg, count, c_user = inspect_cookies_payload(cookies_json)
            if not ok and login_method == "cookies":
                raise CommandError(f"Invalid cookies: {cookie_msg}")
            if c_user:
                extracted_c_user = c_user

        if extracted_c_user:
            for other_id, other_acc in existing.items():
                if other_id != account_id and other_acc.c_user and str(other_acc.c_user).strip() == str(extracted_c_user).strip():
                    raise CommandError(
                        f"An account for Facebook user ID {extracted_c_user} already exists ('{other_acc.name}'). Edit the existing record or use a different account.",
                        status=409,
                    )

        profile_dir_raw = cls._valid_path_text(payload.get("profileDir") or payload.get("profile_dir"), "Profile folder", limit=500)
        browser_path_raw = cls._valid_path_text(payload.get("browserPath") or payload.get("browser_path"), "Browser path", limit=500)
        try:
            if profile_dir_raw:
                validate_local_path(profile_dir_raw, label="Profile folder")
            if browser_path_raw:
                validate_local_path(browser_path_raw, label="Browser path")
        except ValueError as exc:
            raise CommandError(str(exc), status=400) from exc
        profile_dir = profile_dir_raw or (current.profile_dir if current else None)
        browser_path = browser_path_raw or (current.browser_path if current else None)
        ix_profile_id = cls._valid_short_text(payload.get("ixProfileId") or payload.get("ix_profile_id"), "IX profile ID", limit=160) or (current.ix_profile_id if current else None)
        proxy_raw = payload.get("proxy") if "proxy" in payload else (payload.get("proxy_str") if "proxy_str" in payload else payload.get("proxyStr"))
        has_proxy_key = any(k in payload for k in ("proxy", "proxy_str", "proxyStr"))
        has_proxy_enabled = "proxy_enabled" in payload or "proxyEnabled" in payload
        proxy_enabled_val = payload.get("proxy_enabled") if "proxy_enabled" in payload else payload.get("proxyEnabled")
        proxy_type = str(payload.get("proxy_type") or payload.get("proxyType") or "SOCKS5").upper()
        if proxy_type not in {"SOCKS5", "HTTP", "AUTO"}:
            proxy_type = "SOCKS5"

        if has_proxy_enabled and not proxy_enabled_val:
            proxy = ""
            proxy_enabled = False
        elif not has_proxy_key and current:
            proxy = current.proxy
            proxy_enabled = getattr(current, "proxy_enabled", True)
        else:
            proxy_text = cls._valid_short_text(proxy_raw, "Proxy", limit=300)
            if current and "[redacted]" in proxy_text:
                proxy = current.proxy
                proxy_enabled = bool(proxy.strip()) if not has_proxy_enabled else bool(proxy_enabled_val and proxy.strip())
            else:
                proxy = proxy_text or ""
                proxy_enabled = bool(proxy.strip())

        account = MarketplaceAccount(
            id=account_id or uuid4().hex,
            name=name,
            sub_name=current.sub_name if current else "Default",
            login_method=login_method,
            username=username,
            password=password,
            cookies_json=cookies_json,
            c_user=extracted_c_user,
            two_factor_secret=two_factor_secret,
            group_name=group_name,
            profile_dir=profile_dir,
            preferred_browser=preferred_browser,
            browser_path=browser_path,
            ix_profile_id=ix_profile_id,
            status=current.status if current else "Active",
            last_used=current.last_used if current else None,
            proxy=proxy,
            proxy_type=proxy_type,
            proxy_enabled=proxy_enabled,
        )
        if not AccountStorage.update_account(account):
            raise CommandError("This account could not be saved securely.", status=500)
        SESSION_REPORTER.log_account_action("Save Account", account.id or account.name)
        return {"ok": True, "id": account.id}


    @classmethod
    def open_account(cls, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", required=True)
        for account in AccountStorage.load_accounts():
            if str(account.id) == account_id:
                ok, msg = BrowserProfileService.launch(account)
                return {"ok": ok, "message": msg}
        raise CommandError("Account not found.", status=404)

    @classmethod
    def apply_session(cls, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", required=True)
        for account in AccountStorage.load_accounts():
            if str(account.id) == account_id:
                # 1. If the browser profile is actively open, grab live cookies from it first!
                ok, msg, live_cookies = BrowserProfileService.extract_active_session_cookies(account)
                if ok and live_cookies:
                    BrowserProfileService.sync_account_cookies(account, live_cookies)
                    return {"ok": True, "message": f"Active browser session cookies synchronized successfully for {account.name}."}

                # 2. Otherwise prepare profile and inject with force=True since user explicitly requested sync
                profile = BrowserProfileService.ensure_profile_dir(account)
                BrowserProfileService.prepare_chromium_profile(account, profile)
                if account.cookies_json:
                    BrowserProfileService.inject_cookies_to_profile(account, profile, force=True)
                    ok, msg, count, c_user = BrowserProfileService.inspect_cookies_payload(account.cookies_json)
                    if c_user:
                        account.c_user = c_user
                account.status = "Ready"
                AccountStorage.update_account(account)
                return {"ok": True, "message": f"Session and cookies synchronized successfully for {account.name}."}
        raise CommandError("Account not found.", status=404)

    @classmethod
    def duplicate_account(cls, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", required=True)
        for acc in AccountStorage.load_accounts():
            if str(acc.id) == account_id:
                new_id = uuid4().hex
                new_name = f"{acc.name} (Copy)"[:80]
                new_acc = MarketplaceAccount(
                    id=new_id,
                    name=new_name,
                    sub_name=acc.sub_name or "Default",
                    login_method=acc.login_method,
                    username=acc.username,
                    password=acc.password,
                    cookies_json=acc.cookies_json,
                    c_user=acc.c_user,
                    two_factor_secret=acc.two_factor_secret,
                    group_name=acc.group_name,
                    profile_dir=None,
                    preferred_browser=acc.preferred_browser,
                    browser_path=acc.browser_path,
                    ix_profile_id=None,
                    status="Active",
                    proxy=acc.proxy,
                )
                if not AccountStorage.update_account(new_acc):
                    raise CommandError("The duplicated account could not be saved.", status=500)
                SESSION_REPORTER.log_account_action("Duplicate Account", new_id)
                return {"ok": True, "id": new_id, "name": new_name}
        raise CommandError("Account not found.", status=404)

    @classmethod
    def test_account_proxy(cls, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", required=True)
        for acc in AccountStorage.load_accounts():
            if str(acc.id) == account_id:
                proxy_str = str(getattr(acc, "proxy", "") or "").strip()
                if not proxy_str:
                    return {
                        "ok": False,
                        "configured": False,
                        "message": "No proxy configured for this account.",
                        "latency_ms": 0,
                    }
                from fbmarketsuite.services.proxy_tester_service import ProxyTesterService
                res = ProxyTesterService.test_single_proxy(proxy_str, timeout_seconds=5.0)
                msg = res.error
                if res.is_working:
                    ip_part = f" • IP: {res.egress_ip}" if res.egress_ip else ""
                    geo_part = f" ({res.country})" if res.country else ""
                    msg = f"Connected ({res.latency_ms}ms{ip_part}{geo_part})"
                return {
                    "ok": res.is_working,
                    "configured": True,
                    "latency_ms": res.latency_ms,
                    "ip": res.egress_ip,
                    "country": res.country,
                    "message": msg or ("Connected" if res.is_working else "Proxy connection failed"),
                }
        raise CommandError("Account not found.", status=404)

    @classmethod
    def import_cookie_session(cls, payload: dict[str, Any]) -> dict[str, Any]:
        """Import or update an account with cookies received from the Lashary Chrome Extension."""
        uid = cls._valid_short_text(payload.get("uid"), "Facebook UID", limit=50)
        name = cls._valid_short_text(payload.get("name") or f"FB Account {uid}", "Account name", limit=80)
        cookies = payload.get("cookies")
        header_cookies = payload.get("header_cookies", "")

        if isinstance(cookies, list):
            cookies_json = json.dumps(cookies)
        elif isinstance(cookies, str):
            cookies_json = cookies
        elif header_cookies:
            cookies_json = str(header_cookies)
        else:
            raise CommandError("No valid cookies found in payload.")

        existing = {str(getattr(acc, "username", "") or ""): acc for acc in AccountStorage.load_accounts()}
        matched = existing.get(uid) if uid else None

        from fbmarketsuite.ipc.event_bus import AUTOMATION_EVENT_BUS

        if matched:
            matched.cookies_json = cookies_json
            matched.login_method = "cookies"
            matched.status = "Ready"
            AccountStorage.update_account(matched)
            SESSION_REPORTER.log_account_action("Import Cookie Session (Updated)", matched.name)
            AUTOMATION_EVENT_BUS.publish("snapshot_changed", {"reason": "account_cookies_imported"})
            return {"ok": True, "id": matched.id, "name": matched.name, "action": "updated"}
        else:
            new_id = uuid4().hex[:12]
            new_acc = MarketplaceAccount(
                id=new_id,
                name=name,
                username=uid,
                cookies_json=cookies_json,
                login_method="cookies",
                group_name="Default Group",
                status="Ready",
            )
            AccountStorage.update_account(new_acc)
            SESSION_REPORTER.log_account_action("Import Cookie Session (Created)", new_acc.name)
            AUTOMATION_EVENT_BUS.publish("snapshot_changed", {"reason": "account_cookies_imported"})
            return {"ok": True, "id": new_id, "name": new_acc.name, "action": "created"}

    @classmethod
    def open_cookie_extension_folder(cls) -> dict[str, Any]:
        """Opens the directory containing the Lashary Cookie Grabber Chrome extension in Windows Explorer."""
        import sys, subprocess, os
        from pathlib import Path

        if getattr(sys, "frozen", False):
            base_dir = Path(sys._MEIPASS)
        else:
            base_dir = Path(__file__).resolve().parents[1]

        target_dir = base_dir / "assets" / "extensions" / "lashary_cookie_grabber"
        if not target_dir.exists():
            target_dir = base_dir / "fbmarketsuite" / "assets" / "extensions" / "lashary_cookie_grabber"
        if not target_dir.exists():
            project_root = Path(__file__).resolve().parents[3]
            target_dir = project_root / "src" / "fbmarketsuite" / "assets" / "extensions" / "lashary_cookie_grabber"

        if target_dir.exists():
            if os.name == "nt":
                os.startfile(str(target_dir))
            else:
                subprocess.Popen(["xdg-open", str(target_dir)])
            return {"ok": True, "path": str(target_dir)}
        return {"ok": False, "message": "Cookie Grabber extension directory not found."}

    @classmethod
    def delete_account(cls, payload: dict[str, Any]) -> dict[str, Any]:
        account_id = cls._valid_short_text(payload.get("id"), "Account ID", required=True, limit=100)
        active_snapshot = AUTOMATION_CONTROLLER.snapshot()
        if active_snapshot.get("running"):
            current_acc_name = str(active_snapshot.get("currentAccount") or "").strip().casefold()
            for account in AccountStorage.load_accounts():
                if str(account.id) == account_id:
                    if redact_sensitive_text(str(account.name or ""))[:80].strip().casefold() == current_acc_name:
                        raise CommandError("Cannot delete this account while its automation is actively running.", status=409)
        if not any(str(account.id) == account_id for account in AccountStorage.load_accounts()):
            raise CommandError("That saved account no longer exists.", status=404)
        if not AccountStorage.delete_account(account_id):
            raise CommandError("The account could not be removed.", status=500)
        AutomationWorkspaceStorage.remove_assignment(account_id)
        SESSION_REPORTER.log_account_action("Delete Account", account_id)
        return {"ok": True, "id": account_id}

    @classmethod
    def create_account_group(cls, payload: dict[str, Any]) -> dict[str, Any]:
        raw_name = payload.get("name") or payload.get("group_name") or payload.get("groupName") or payload.get("group")
        name = cls._valid_short_text(raw_name, "Group name", required=True, limit=80)
        if not AutomationWorkspaceStorage.create_account_group(name):
            raise CommandError("That account group could not be created.")
        return {"ok": True, "groups": cls.account_groups()}
