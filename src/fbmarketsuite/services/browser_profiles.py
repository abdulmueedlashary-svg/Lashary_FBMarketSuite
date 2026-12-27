"""Automatic and manual browser-profile launching, including iXBrowser."""

from __future__ import annotations

import json
import hashlib
import logging
import os
import socket
import sqlite3
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set, Tuple, Union
from urllib.error import HTTPError, URLError
from urllib.request import urlopen, Request


class QProcess:
    """Reliable cross-environment detached browser process spawner."""

    @staticmethod
    def startDetached(executable: str, args: list[str]) -> bool:
        try:
            flags = 0
            if os.name == "nt":
                if hasattr(subprocess, "DETACHED_PROCESS"):
                    flags |= subprocess.DETACHED_PROCESS
                if hasattr(subprocess, "CREATE_NEW_PROCESS_GROUP"):
                    flags |= subprocess.CREATE_NEW_PROCESS_GROUP
            subprocess.Popen(
                [str(executable), *(str(a) for a in args)],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
            return True
        except Exception as exc:
            logging.getLogger(__name__).warning("Could not launch detached process %s: %s", executable, exc)
            return False

from fbmarketsuite.constants import get_profiles_dir
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.utils.proxy_parser import get_active_proxy_dict, format_chromium_args, parse_proxy
from fbmarketsuite.utils.silent_process import silent_run


class BrowserProfileService:
    MARKETPLACE_URL = "https://www.facebook.com/marketplace/"
    IX_API_BASE = "http://127.0.0.1:53200/api/v2"
    PROFILE_OWNER_MARKER = ".lashary_profile_owner"
    COOKIES_HASH_MARKER = ".lashary_cookies_hash"
    _launch_lock = threading.RLock()
    _last_launch_time: float = 0.0
    _allocated_ports_lock = threading.Lock()
    _recently_allocated_ports: dict[int, float] = {}

    @classmethod
    def _throttle_concurrency_spawner(cls, min_interval: float = 0.25) -> None:
        """Stagger simultaneous multi-browser burst launches without slowing single launches."""
        with cls._launch_lock:
            now = time.time()
            elapsed = now - cls._last_launch_time
            if cls._last_launch_time > 0 and elapsed < min_interval:
                time.sleep(min_interval - elapsed)
            cls._last_launch_time = time.time()

    @classmethod
    def resolve_account_proxy(cls, account: MarketplaceAccount, settings: dict) -> Optional[dict]:
        """Resolves active proxy dict for an account, checking account.proxy first, then global settings, then Windows system proxy."""
        if getattr(account, "proxy", None) and getattr(account, "proxy_enabled", True) is not False:
            try:
                p_type = getattr(account, "proxy_type", "SOCKS5") or "SOCKS5"
                account_proxy = parse_proxy(str(account.proxy).strip(), default_type=p_type)
                if account_proxy and account_proxy.get("host"):
                    return account_proxy
            except Exception:
                pass
        global_proxy = get_active_proxy_dict(settings)
        if global_proxy and global_proxy.get("host"):
            return global_proxy
        try:
            from fbmarketsuite.utils.proxy_parser import get_windows_system_proxy
            win_proxy = get_windows_system_proxy()
            if win_proxy and win_proxy.get("host"):
                return win_proxy
        except Exception:
            pass
        return None

    @staticmethod
    def _process_started(result) -> bool:
        """PySide returns either bool or (bool, pid), depending on its binding version."""
        return bool(result[0]) if isinstance(result, tuple) else bool(result)

    @classmethod
    def _registry_app_path(cls, exe_name: str) -> str:
        if os.name != "nt":
            return ""
        try:
            import winreg
            subkey = rf"Software\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}"
            for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
                try:
                    with winreg.OpenKey(hive, subkey) as key:
                        val, _ = winreg.QueryValueEx(key, "")
                        if val and Path(str(val).strip('"')).is_file():
                            return str(val).strip('"')
                except OSError:
                    continue
        except Exception:
            pass
        return ""

    @classmethod
    def detected_browsers(cls) -> dict[str, str]:
        settings = SettingsStorage.load_settings()
        local_app_data = os.environ.get("LOCALAPPDATA", "")
        program_files = [
            os.environ.get("PROGRAMFILES", ""),
            os.environ.get("PROGRAMFILES(X86)", ""),
            local_app_data,
        ]
        candidates = {
            "chrome": [
                settings.get("custom_chrome_path", ""),
                *[str(Path(root) / "Google/Chrome/Application/chrome.exe") for root in program_files if root],
                cls._registry_app_path("chrome.exe"),
            ],
            "edge": [
                settings.get("custom_edge_path", ""),
                *[str(Path(root) / "Microsoft/Edge/Application/msedge.exe") for root in program_files if root],
                *[str(Path(root) / "Microsoft/EdgeCore/msedge.exe") for root in program_files if root],
                cls._registry_app_path("msedge.exe"),
            ],
            "ixbrowser": [
                settings.get("custom_ixbrowser_path", ""),
                str(Path(local_app_data) / "ixBrowser/ixBrowser.exe") if local_app_data else "",
                str(Path(local_app_data) / "Programs/ixBrowser/ixBrowser.exe") if local_app_data else "",
                *[str(Path(root) / relative) for root in program_files if root for relative in (
                    "ixBrowser/ixBrowser.exe",
                    "iXBrowser/iXBrowser.exe",
                    "IXSpy/ixBrowser/ixBrowser.exe",
                )],
            ],
        }
        for root in program_files:
            if root:
                try:
                    candidates["edge"].extend(str(path) for path in Path(root).glob("Microsoft/EdgeCore/*/msedge.exe"))
                except Exception:
                    pass
        found = {}
        for browser, paths in candidates.items():
            found_path = next((path for path in paths if path and Path(path).is_file()), "")
            if found_path:
                found[browser] = found_path
        return found

    @classmethod
    def find_browser(cls, preference: str = "auto", manual_path: str = "") -> tuple[str, str]:
        if manual_path and Path(manual_path).is_file():
            return "manual", manual_path
        found = cls.detected_browsers()
        if preference in ("chrome", "edge") and preference in found:
            return preference, found[preference]
        if preference == "manual":
            return "", ""
        for browser in ("chrome", "edge"):
            if browser in found:
                return browser, found[browser]
        return "", ""

    @classmethod
    def ensure_profile_dir(cls, account: MarketplaceAccount) -> Path:
        path = Path(account.profile_dir) if account.profile_dir else get_profiles_dir() / account.id
        path.mkdir(parents=True, exist_ok=True)
        marker = path / cls.PROFILE_OWNER_MARKER
        expected_owner = str(account.id or "").strip()
        if not expected_owner:
            raise OSError("The saved account has no stable profile ID.")
        try:
            current_owner = marker.read_text(encoding="utf-8").strip() if marker.is_file() else ""
        except OSError as exc:
            raise OSError(f"The browser profile ownership marker could not be read: {exc}") from exc
        if current_owner and current_owner != expected_owner:
            raise OSError("PROFILE_MAPPING_ERROR: this browser profile belongs to another saved account.")
        if not current_owner:
            try:
                marker.write_text(expected_owner, encoding="utf-8")
            except OSError as exc:
                raise OSError(f"The browser profile ownership marker could not be saved: {exc}") from exc
        account.profile_dir = str(path)
        return path

    @staticmethod
    def safe_profile_id(account: MarketplaceAccount) -> str:
        """Return a log-safe identifier without exposing the local profile path."""
        return hashlib.sha256(str(account.id or "missing").encode("utf-8")).hexdigest()[:12]

    @staticmethod
    def _sanitize_playwright_cookie(cookie: dict) -> dict:
        """Sanitize a cookie dictionary to strictly adhere to Playwright add_cookies specs."""
        item: dict[str, Any] = {
            "name": str(cookie["name"]).strip(),
            "value": str(cookie.get("value", "")),
            "domain": str(cookie.get("domain", ".facebook.com")).strip(),
            "path": str(cookie.get("path", "/")).strip() or "/",
        }
        if not item["domain"].startswith(".") and "." in item["domain"]:
            item["domain"] = "." + item["domain"]
        expires = cookie.get("expires")
        if expires not in (None, -1, ""):
            try:
                exp_val = float(expires)
                if exp_val > 1e11:  # Milliseconds timestamp
                    exp_val /= 1000.0
                if exp_val > 0:
                    item["expires"] = exp_val
            except (TypeError, ValueError):
                pass
        if "httpOnly" in cookie:
            item["httpOnly"] = bool(cookie["httpOnly"])
        if "secure" in cookie:
            item["secure"] = bool(cookie["secure"])
        same_site = str(cookie.get("sameSite", "")).strip().capitalize()
        if same_site in {"Strict", "Lax", "None"}:
            item["sameSite"] = same_site
        elif str(cookie.get("sameSite", "")).strip().lower() in {"no_restriction", "unspecified"}:
            item["sameSite"] = "None"
        return item

    @classmethod
    def restorable_cookies(cls, raw: str | None, *, now: float | None = None) -> tuple[list[dict], dict]:
        """Return non-expired Facebook auth cookies sanitized for Playwright plus metadata."""
        timestamp = time.time() if now is None else float(now)
        parsed = cls.parse_cookies_payload(raw)
        usable: list[dict] = []
        expired = 0
        for cookie in parsed:
            expires = cookie.get("expires")
            if expires not in (None, -1, ""):
                try:
                    exp_val = float(expires)
                    if exp_val > 1e11:
                        exp_val /= 1000.0
                    if exp_val <= timestamp:
                        expired += 1
                        continue
                except (TypeError, ValueError):
                    pass
            sanitized = cls._sanitize_playwright_cookie(cookie)
            usable.append(sanitized)
        names = {str(item.get("name", "")) for item in usable}
        complete = {"c_user", "xs"}.issubset(names)
        return usable if complete else [], {
            "available": bool(parsed),
            "cookie_count": len(parsed),
            "usable_count": len(usable),
            "expired_count": expired,
            "complete_auth_set": complete,
        }

    @classmethod
    def close_account_browser(cls, account: MarketplaceAccount) -> None:
        """Cleanly and immediately terminates any active Chromium process for this account profile."""
        try:
            profile_dir = cls.account_profile_dir(account)
            (profile_dir / ".lashary_automation_endpoint").unlink(missing_ok=True)
            cls.kill_stale_profile_processes(profile_dir)
        except Exception:
            pass

    @classmethod
    def close_all_automation_browsers(cls) -> None:
        """Cleanly terminates all active automation browser processes."""
        try:
            base_dir = get_profiles_dir()
            if base_dir.exists():
                for profile in base_dir.iterdir():
                    if profile.is_dir():
                        cls.kill_stale_profile_processes(profile)
        except Exception:
            pass

    @classmethod
    def kill_stale_profile_processes(cls, profile: Path) -> None:
        """Terminate orphaned or hung Chromium processes holding locks on this profile folder."""
        target = os.path.normcase(os.path.normpath(str(profile.resolve(strict=False))))
        psutil_ok = False
        killed_any = False
        try:
            import psutil
            for process in psutil.process_iter(["cmdline", "pid"]):
                try:
                    arguments = process.info.get("cmdline") or []
                    for index, argument in enumerate(arguments):
                        value = str(argument)
                        candidate = ""
                        if value.startswith("--user-data-dir="):
                            candidate = value.split("=", 1)[1]
                        elif value == "--user-data-dir" and index + 1 < len(arguments):
                            candidate = str(arguments[index + 1])
                        if candidate:
                            resolved = os.path.normcase(os.path.normpath(str(Path(candidate).resolve(strict=False))))
                            if resolved == target:
                                logging.getLogger(__name__).info("Terminating stale Chromium process %s for profile %s", process.pid, profile.name)
                                process.terminate()
                                killed_any = True
                                try:
                                    process.wait(timeout=2.0)
                                except Exception:
                                    process.kill()
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    continue
            psutil_ok = True
        except Exception:
            pass
        # Windows native targeted fallback only when psutil scan did not complete
        if os.name == "nt" and not psutil_ok:
            try:
                import base64
                import subprocess

                ps_cmd = (
                    "$t = $env:LASHARY_TARGET_PROFILE; "
                    "if ($t) { Get-CimInstance Win32_Process | "
                    "Where-Object { $_.CommandLine -and $_.CommandLine.IndexOf($t, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 } | "
                    "ForEach-Object { Stop-Process -Id $_.ProcessId -Force } }"
                )
                encoded_ps = base64.b64encode(ps_cmd.encode("utf-16le")).decode("ascii")
                env = dict(os.environ)
                env["LASHARY_TARGET_PROFILE"] = str(profile)
                flags = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
                silent_run(
                    ["powershell", "-NoProfile", "-NonInteractive", "-EncodedCommand", encoded_ps],
                    capture_output=True,
                    timeout=5,
                    env=env,
                    creationflags=flags,
                )
                time.sleep(0.3)
            except Exception:
                pass
        elif killed_any:
            time.sleep(0.1)
        # Remove leftover lock files
        for target_dir in (profile, profile / "Default"):
            for lockfile in ("SingletonLock", "SingletonCookie", "SingletonSocket", "LOCK", ".lashary_automation_endpoint"):
                try:
                    (target_dir / lockfile).unlink(missing_ok=True)
                except Exception:
                    pass

    @staticmethod
    def _profile_in_use(profile: Path) -> bool:
        """Detect an active Chromium process using this exact persistent profile."""
        target = os.path.normcase(os.path.normpath(str(profile.resolve(strict=False))))
        try:
            import psutil

            for process in psutil.process_iter(["cmdline"]):
                try:
                    arguments = process.info.get("cmdline") or []
                except (psutil.AccessDenied, psutil.NoSuchProcess):
                    continue
                for index, argument in enumerate(arguments):
                    value = str(argument)
                    candidate = ""
                    if value.startswith("--user-data-dir="):
                        candidate = value.split("=", 1)[1]
                    elif value == "--user-data-dir" and index + 1 < len(arguments):
                        candidate = str(arguments[index + 1])
                    if candidate:
                        resolved = os.path.normcase(os.path.normpath(str(Path(candidate).resolve(strict=False))))
                        if resolved == target:
                            return True
        except (ImportError, OSError):
            pass
        # Fallback: check if Chromium lockfile is locked by another process
        for lf in ("lockfile", "SingletonLock"):
            target_file = profile / lf
            if target_file.exists():
                try:
                    with open(target_file, "a"):
                        pass
                except (PermissionError, OSError):
                    return True
        return False

    @staticmethod
    def _merge_json_file(path: Path, update) -> None:
        """Safely updates a Chromium JSON settings file without deleting login state."""
        try:
            data = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}
        except (OSError, ValueError, json.JSONDecodeError):
            data = {}
        if not isinstance(data, dict):
            data = {}
        update(data)
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_suffix(path.suffix + ".lashary-tmp")
        temporary.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
        temporary.replace(path)

    @staticmethod
    def _decode_cookie_value(value: Any) -> str:
        """One-shot URL-decode of a Facebook cookie value.

        Facebook stores cookies like ``xs=38%3AX1oXoQXgmfCaAg%3A2%3A...`` but
        the server expects the decoded form. Playwright passes the value
        through to Facebook unchanged, so we decode once on the way in to
        keep the session "logged in" instead of being rejected.
        """
        if value is None:
            return ""
        text = str(value)
        if "%" not in text:
            return text
        try:
            from urllib.parse import unquote
            decoded = unquote(text)
        except Exception:
            return text
        # Only accept the decode if it actually changed something; otherwise
        # leave the value alone to avoid mangling already-decoded secrets.
        return decoded if decoded != text else text

    @staticmethod
    def parse_cookies_payload(raw: str | None) -> list[dict]:
        """Universal parser supporting JSON, Base64, Cookie-Editor, Netscape, and Header strings."""
        if not raw:
            return []
        text = str(raw).strip()
        if not text:
            return []

        # Strip standard curl/HTTP header prefixes
        if text.lower().startswith("cookie:"):
            text = text[7:].strip()

        # Handle Base64-encoded cookie dumps
        if text.startswith("eyJ") or (len(text) > 32 and not text.startswith(("[", "{")) and "\t" not in text and ";" not in text):
            try:
                import base64
                decoded = base64.b64decode(text.encode("utf-8")).decode("utf-8", errors="ignore").strip()
                if decoded.startswith(("[", "{")):
                    text = decoded
            except Exception:
                pass

        parsed = None
        try:
            parsed = json.loads(text)
        except (json.JSONDecodeError, TypeError):
            # Attempt single-quote JSON or python dict parsing
            try:
                import ast
                parsed = ast.literal_eval(text)
            except Exception:
                parsed = None

        cookies: list[dict] = []
        if isinstance(parsed, list):
            cookies = [item for item in parsed if isinstance(item, dict)]
        elif isinstance(parsed, dict) and isinstance(parsed.get("cookies"), list):
            cookies = [item for item in parsed["cookies"] if isinstance(item, dict)]
        elif isinstance(parsed, dict):
            cookies = [
                {
                    "name": str(name),
                    "value": BrowserProfileService._decode_cookie_value(value),
                    "domain": ".facebook.com",
                    "path": "/",
                }
                for name, value in parsed.items()
                if isinstance(value, (str, int, float))
            ]
        else:
            # Parse line-based or semicolon-delimited cookie strings
            for line in text.splitlines():
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                if "\t" in line:
                    parts = line.split("\t")
                    if len(parts) >= 7:
                        domain, flag, path, secure, expiration, name, value = parts[:7]
                        val = BrowserProfileService._decode_cookie_value(value)
                        c_dict: dict[str, Any] = {
                            "name": name.strip(),
                            "value": val,
                            "domain": domain.strip() if "." in domain.strip() else ".facebook.com",
                            "path": path.strip() or "/",
                        }
                        if expiration not in (None, "", "0", "-1"):
                            try:
                                c_dict["expires"] = float(expiration)
                            except (TypeError, ValueError):
                                pass
                        cookies.append(c_dict)
                elif ";" in line:
                    for part in line.split(";"):
                        if "=" not in part:
                            continue
                        name, value = part.split("=", 1)
                        if name.strip():
                            cookies.append({
                                "name": name.strip(),
                                "value": BrowserProfileService._decode_cookie_value(value),
                                "domain": ".facebook.com",
                                "path": "/",
                            })
                elif "=" in line:
                    name, value = line.split("=", 1)
                    if name.strip():
                        cookies.append({
                            "name": name.strip(),
                            "value": BrowserProfileService._decode_cookie_value(value),
                            "domain": ".facebook.com",
                            "path": "/",
                        })

        valid_domains = {
            "facebook.com", ".facebook.com", "www.facebook.com", ".www.facebook.com",
            "m.facebook.com", ".m.facebook.com", "web.facebook.com", ".web.facebook.com",
            "touch.facebook.com", ".touch.facebook.com", "fb.com", ".fb.com",
            "messenger.com", ".messenger.com", "instagram.com", ".instagram.com"
        }

        normalized_by_name: dict[str, dict] = {}
        for item in cookies:
            if not isinstance(item, dict) or not item.get("name"):
                continue
            name = str(item["name"]).strip()
            if not name:
                continue

            raw_domain = str(item.get("domain", ".facebook.com")).lower().strip()
            # Clean protocol or port prefixes
            if raw_domain.startswith("http://"):
                raw_domain = raw_domain[7:]
            elif raw_domain.startswith("https://"):
                raw_domain = raw_domain[8:]
            if ":" in raw_domain:
                raw_domain = raw_domain.split(":", 1)[0]
            if raw_domain in {"", "none", "null", "undefined", "localhost"}:
                raw_domain = ".facebook.com"

            domain = raw_domain
            if domain not in valid_domains and not domain.endswith(".facebook.com") and not domain.endswith("facebook.com"):
                # If foreign domain but contains auth cookies, default to .facebook.com
                if name in {"c_user", "xs", "fr", "sb", "datr", "csm", "presence", "wd", "locale"}:
                    domain = ".facebook.com"
                else:
                    continue

            if not domain.startswith("."):
                domain = "." + domain

            val = str(item.get("value", ""))
            cookie: dict[str, Any] = {
                "name": name,
                "value": val,
                "domain": domain,
                "path": str(item.get("path", "/")).strip() or "/",
            }

            # Map expirationDate (Cookie-Editor format) to expires
            exp = item.get("expires")
            if exp in (None, -1, ""):
                exp = item.get("expirationDate")
            if exp not in (None, -1, ""):
                try:
                    exp_num = float(exp)
                    if exp_num > 1e11:  # ms to s
                        exp_num /= 1000.0
                    cookie["expires"] = exp_num
                except (TypeError, ValueError):
                    pass

            if "httpOnly" in item:
                cookie["httpOnly"] = bool(item["httpOnly"])
            if "secure" in item:
                cookie["secure"] = bool(item["secure"])
            if "sameSite" in item:
                cookie["sameSite"] = item["sameSite"]

            normalized_by_name[name] = cookie

        return list(normalized_by_name.values())

    @classmethod
    def inspect_cookies_payload(cls, raw: str | None) -> tuple[bool, str, int, str | None]:
        cookies = cls.parse_cookies_payload(raw)
        if not cookies:
            return False, "No valid Facebook cookies were found.", 0, None
        names = {item["name"] for item in cookies}
        c_user = next((item["value"] for item in cookies if item["name"] == "c_user"), None)
        if not c_user:
            return False, f"The c_user cookie is missing ({len(cookies)} cookies found). Export a complete signed-in Facebook session.", len(cookies), None
        if "xs" not in names:
            return False, f"The xs cookie is missing (c_user={c_user} found). This cookie set cannot authenticate alone.", len(cookies), c_user
        return True, f"Ready: {len(cookies)} valid cookies found for Facebook account ID {c_user}.", len(cookies), c_user

    @staticmethod
    def effective_login_method(account: MarketplaceAccount) -> str:
        requested = (account.login_method or "auto").lower()
        if requested != "auto":
            return requested
        if account.cookies_json:
            return "cookies"
        if account.username and account.password:
            return "credentials"
        return "browser"

    @classmethod
    def sync_account_cookies(cls, account: MarketplaceAccount, cookies: list[dict] | str) -> bool:
        """Synchronize fresh/rotated session cookies from a live browser into storage and profile marker.
        
        Guarantees that cookies are only persisted if valid Facebook authentication tokens
        (specifically c_user and xs) are present, preventing accidental session wipes.
        """
        if not cookies:
            return False
        
        parsed = cls.parse_cookies_payload(cookies)
        if not parsed:
            return False
            
        names = {c.get("name") for c in parsed}
        c_user = next((c.get("value") for c in parsed if c.get("name") == "c_user"), None)
        if not c_user or "xs" not in names:
            return False
            
        new_json = json.dumps(parsed)
        
        # Check if identical to existing
        if account.cookies_json == new_json and str(account.c_user or "") == str(c_user):
            return True
            
        account.cookies_json = new_json
        account.c_user = str(c_user)
        if account.status in {"Needs attention", "Login needs attention", "Check login details", "Signed out"}:
            account.status = "Ready"
            
        try:
            from fbmarketsuite.storage.account_storage import AccountStorage
            AccountStorage.update_account(account)
        except Exception as exc:
            logging.getLogger(__name__).warning("Could not persist synchronized cookies for %s: %s", account.id, exc)
            
        # Update hash marker on profile to prevent overwriting live cookies on next launch
        try:
            profile = cls.ensure_profile_dir(account)
            hash_val = hashlib.sha256(new_json.encode("utf-8")).hexdigest()
            (profile / cls.COOKIES_HASH_MARKER).write_text(hash_val, encoding="utf-8")
        except Exception:
            pass
            
        logging.getLogger(__name__).info(
            "Cookie synchronization complete for %s (c_user=%s, %d cookies)",
            account.name or account.id, c_user, len(parsed)
        )
        return True

    @classmethod
    def inject_cookies_to_profile(cls, account: MarketplaceAccount, profile: Path, force: bool = False) -> None:
        if not account.cookies_json:
            return
        parsed_cookies = cls.parse_cookies_payload(account.cookies_json)
        if not parsed_cookies:
            return
        
        cookie_db_path = profile / "Default" / "Network" / "Cookies"
        hash_file = profile / cls.COOKIES_HASH_MARKER
        current_hash = hashlib.sha256(account.cookies_json.encode("utf-8")).hexdigest()
        
        if not force:
            # Check 1: If hash file matches current cookies_json, skip injection to avoid overwriting live rotated cookies
            if hash_file.exists():
                try:
                    if hash_file.read_text(encoding="utf-8").strip() == current_hash:
                        return
                except Exception:
                    pass
            
            # Check 2: If cookie DB already exists and contains active auth cookies, don't overwrite unless forced
            if cookie_db_path.is_file():
                try:
                    conn = sqlite3.connect(str(cookie_db_path))
                    cur = conn.cursor()
                    cur.execute("SELECT count(DISTINCT name) FROM cookies WHERE name IN ('c_user', 'xs') AND host_key LIKE '%facebook.com%'")
                    row = cur.fetchone()
                    conn.close()
                    if row and row[0] >= 2:
                        # Existing valid session already in SQLite DB; write hash so we don't re-check repeatedly
                        try:
                            hash_file.write_text(current_hash, encoding="utf-8")
                        except Exception:
                            pass
                        return
                except Exception:
                    pass
        
        try:
            cookie_db_path.parent.mkdir(parents=True, exist_ok=True)
            conn = sqlite3.connect(str(cookie_db_path))
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS cookies (
                    creation_utc INTEGER NOT NULL,
                    host_key TEXT NOT NULL,
                    top_frame_site_key TEXT NOT NULL DEFAULT '',
                    name TEXT NOT NULL,
                    value TEXT NOT NULL,
                    encrypted_value BLOB DEFAULT '',
                    path TEXT NOT NULL,
                    expires_utc INTEGER NOT NULL,
                    is_secure INTEGER NOT NULL,
                    is_httponly INTEGER NOT NULL,
                    samesite INTEGER NOT NULL DEFAULT -1,
                    source_scheme INTEGER NOT NULL DEFAULT 1,
                    source_port INTEGER NOT NULL DEFAULT -1,
                    is_same_party INTEGER NOT NULL DEFAULT 0,
                    last_access_utc INTEGER NOT NULL DEFAULT 0,
                    last_update_utc INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY (host_key, name, path)
                )
            """)
            now_epoch = int((time.time() + 11644473600) * 1000000)
            for c in parsed_cookies:
                domain = c.get("domain", ".facebook.com")
                name = c.get("name", "")
                val = c.get("value", "")
                path = c.get("path", "/")
                if not name:
                    continue
                exp = int((c.get("expires", time.time() + 86400 * 365) + 11644473600) * 1000000)
                is_secure = 1 if c.get("secure", True) else 0
                is_httponly = 1 if c.get("httpOnly", False) else 0
                cursor.execute("""
                    INSERT OR REPLACE INTO cookies 
                    (creation_utc, host_key, top_frame_site_key, name, value, encrypted_value, path, expires_utc, is_secure, is_httponly, samesite, source_scheme, source_port, is_same_party, last_access_utc, last_update_utc)
                    VALUES (?, ?, '', ?, ?, X'', ?, ?, ?, ?, -1, 1, -1, 0, ?, ?)
                """, (now_epoch, domain, name, val, path, exp, is_secure, is_httponly, now_epoch, now_epoch))
            conn.commit()
            conn.close()
            try:
                hash_file.write_text(current_hash, encoding="utf-8")
            except Exception:
                pass
        except Exception:
            pass

    @classmethod
    def prepare_chromium_profile(cls, account: MarketplaceAccount, profile: Path) -> tuple[bool, str]:
        """Prepares a quiet, named profile while preserving Facebook cookies and history."""
        display = (account.sub_name or "").strip()
        if not display or display.casefold() == "default":
            display = (account.name or account.c_user or account.id[:6]).strip()
        try:
            from fbmarketsuite.storage.account_storage import AccountStorage
            account_ids = [item.id for item in AccountStorage.load_accounts()]
            ordinal = account_ids.index(account.id) + 1 if account.id in account_ids else 1
        except Exception:
            ordinal = 1
        profile_name = f"Lashary FB {ordinal} • {display}"[:48]
        try:
            def preferences(data: dict) -> None:
                data["credentials_enable_service"] = False
                data["credentials_enable_autosignin"] = False
                data.setdefault("profile", {})["password_manager_enabled"] = False
                data["profile"]["name"] = profile_name
                content = data["profile"].setdefault("default_content_setting_values", {})
                content["notifications"] = 2
                data.setdefault("browser", {})["check_default_browser"] = False
                data.setdefault("intl", {})["accept_languages"] = "en-US,en"
                data.setdefault("intl", {})["selected_languages"] = "en-US,en"

            def local_state(data: dict) -> None:
                cache = data.setdefault("profile", {}).setdefault("info_cache", {})
                cache.setdefault("Default", {})["name"] = profile_name
                cache["Default"]["is_using_default_name"] = False

            cls._merge_json_file(profile / "Default" / "Preferences", preferences)
            cls._merge_json_file(profile / "Local State", local_state)
            if account.cookies_json:
                cls.inject_cookies_to_profile(account, profile)
            return True, f"Profile prepared as {profile_name}."
        except OSError as exc:
            return False, f"The browser profile could not be prepared: {exc}"

    @classmethod
    def ensure_proxy_extension(cls, profile: Path, active_proxy: dict | None) -> list[str]:
        if not active_proxy or not active_proxy.get("host"):
            return []
        user = active_proxy.get("user", "").strip()
        pwd = active_proxy.get("pass", "").strip()
        if not user:
            return []
        
        ext_dir = profile / "lashary_proxy_ext"
        try:
            ext_dir.mkdir(parents=True, exist_ok=True)
            scheme = "socks5" if active_proxy.get("type", "SOCKS5") == "SOCKS5" else "http"
            host = active_proxy["host"]
            port = active_proxy["port"]
            
            manifest = {
                "version": "1.0.0",
                "manifest_version": 3,
                "name": "Lashary Proxy Auth Extension",
                "permissions": ["proxy", "webRequest", "webRequestAuthProvider"],
                "host_permissions": ["<all_urls>"],
                "background": {"service_worker": "bg.js"}
            }
            (ext_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
            
            bg_js = (
                "const config = {\n"
                '  mode: "fixed_servers",\n'
                "  rules: {\n"
                "    singleProxy: {\n"
                f"      scheme: {json.dumps(str(scheme))},\n"
                f"      host: {json.dumps(str(host))},\n"
                f"      port: {int(port)}\n"
                "    },\n"
                '    bypassList: ["localhost", "127.0.0.1"]\n'
                "  }\n"
                "};\n\n"
                'chrome.proxy.settings.set({ value: config, scope: "regular" }, () => {});\n\n'
                "chrome.webRequest.onAuthRequired.addListener(\n"
                "  (details) => {\n"
                "    return {\n"
                "      authCredentials: {\n"
                f"        username: {json.dumps(str(user))},\n"
                f"        password: {json.dumps(str(pwd))}\n"
                "      }\n"
                "    };\n"
                "  },\n"
                '  { urls: ["<all_urls>"] },\n'
                '  ["blocking"]\n'
                ");\n"
            )
            (ext_dir / "bg.js").write_text(bg_js, encoding="utf-8")
            return [f"--load-extension={ext_dir}"]
        except Exception:
            return []

    @classmethod
    def bring_browser_to_foreground(cls, profile: Path | None = None) -> bool:
        """Bring Chrome/Edge window to front on the user's desktop."""
        if os.environ.get("PYTEST_CURRENT_TEST"):
            return True
        if os.name != "nt":
            return False
        try:
            import ctypes
            user32 = getattr(ctypes, "windll", None)
            if not user32 or not hasattr(user32, "user32"):
                return False
            u32 = user32.user32
            target_pids: set[int] = set()
            if profile:
                try:
                    import psutil
                    target_str = os.path.normcase(os.path.normpath(str(profile.resolve(strict=False))))
                    for p in psutil.process_iter(["cmdline", "pid"]):
                        try:
                            args = p.info.get("cmdline") or []
                            for a in args:
                                if target_str in os.path.normcase(str(a)):
                                    target_pids.add(p.pid)
                        except Exception:
                            pass
                except Exception:
                    pass

            def enum_cb(hwnd, extra):
                try:
                    if u32.IsWindowVisible(hwnd):
                        pid = ctypes.c_ulong()
                        u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                        if not target_pids or pid.value in target_pids:
                            title_len = u32.GetWindowTextLengthW(hwnd)
                            if title_len > 0:
                                buff = ctypes.create_unicode_buffer(title_len + 1)
                                u32.GetWindowTextW(hwnd, buff, title_len + 1)
                                title = buff.value
                                if any(k in title for k in ("Chrome", "Edge", "Facebook", "Marketplace")):
                                    u32.ShowWindow(hwnd, 9)  # SW_RESTORE
                                    u32.SetForegroundWindow(hwnd)
                                    u32.BringWindowToTop(hwnd)
                except Exception:
                    pass
                return True

            WNDENUMPROC = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_int, ctypes.c_int)
            u32.EnumWindows(WNDENUMPROC(enum_cb), 0)
            return True
        except Exception:
            return False

    @staticmethod
    def _quiet_chromium_args() -> list[str]:
        return [
            "--start-maximized",
            "--no-first-run",
            "--no-default-browser-check",
            "--disable-notifications",
            "--disable-save-password-bubble",
            "--disable-search-engine-choice-screen",
            "--disable-features=PasswordManagerOnboarding,AutofillServerCommunication,OptimizationHints,Translate,MediaRouter,DialMediaRouteProvider",
            "--disable-background-networking",
            "--disable-component-update",
            "--disable-domain-reliability",
            "--disable-client-side-phishing-detection",
            "--disable-default-apps",
            "--disable-hang-monitor",
            "--disable-popup-blocking",
            "--disable-prompt-on-repost",
            "--disable-sync",
            "--disable-renderer-backgrounding",
            "--disable-backgrounding-occluded-windows",
            "--disable-background-timer-throttling",
            "--disable-ipc-flooding-protection",
            "--metrics-recording-only",
            "--safebrowsing-disable-auto-update",
            "--password-store=basic",
            "--use-mock-keychain",
            "--disk-cache-size=524288000",
            "--media-cache-size=52428800",
            "--enable-tcp-fastopen",
            "--no-pings",
            "--lang=en-US",
            "--accept-lang=en-US,en;q=0.9",
            "--disable-blink-features=AutomationControlled",
            "--enforce-webrtc-ip-permission-check",
            "--force-webrtc-ip-handling-policy=default_public_interface_only",
            "--proxy-bypass-list=<-loopback>;127.0.0.1;localhost;<local>",
        ]

    @classmethod
    def _wait_for_cdp_ready(cls, port: int, timeout: float = 2.0) -> bool:
        """Fast non-blocking poll (35ms interval) until the local CDP port accepts TCP connections."""
        if os.environ.get("PYTEST_CURRENT_TEST") or port <= 0:
            return True
        deadline = time.monotonic() + max(0.1, timeout)
        while time.monotonic() < deadline:
            try:
                with socket.create_connection(("127.0.0.1", port), timeout=0.12):
                    return True
            except OSError:
                time.sleep(0.035)
        return False

    @staticmethod
    def _clean_stale_lockfiles(profile: Path) -> None:
        """Remove orphaned SingletonLock files when no live process owns the profile."""
        for target_dir in (profile, profile / "Default"):
            for lockfile in ("SingletonLock", "SingletonCookie", "SingletonSocket", "LOCK"):
                try:
                    (target_dir / lockfile).unlink(missing_ok=True)
                except Exception:
                    pass

    @classmethod
    def _ix_request(cls, action: str, payload: dict) -> tuple[bool, dict | str]:
        body = json.dumps(payload).encode("utf-8")
        request = Request(
            f"{cls.IX_API_BASE}/{action}",
            data=body,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=2.0) as response:
                result = json.loads(response.read().decode("utf-8"))
        except (HTTPError, URLError, TimeoutError, OSError, ValueError) as exc:
            return False, str(exc)
        error = result.get("error", {})
        if error.get("code") != 0:
            return False, error.get("message", "iXBrowser returned an unknown error.")
        return True, result.get("data", {})

    @classmethod
    def find_ix_profile(cls, account: MarketplaceAccount) -> tuple[bool, str]:
        if account.ix_profile_id:
            return True, account.ix_profile_id
        ok, data = cls._ix_request("profile-list", {"name": account.name, "page": 1, "limit": 50})
        if not ok:
            return False, str(data)
        profiles = data.get("data", []) if isinstance(data, dict) else []
        exact = next((item for item in profiles if item.get("name", "").casefold() == account.name.casefold()), None)
        if not exact and len(profiles) == 1:
            exact = profiles[0]
        if exact:
            account.ix_profile_id = str(exact.get("profile_id"))
            return True, account.ix_profile_id
        return False, "No matching iXBrowser profile was found. Add its Profile ID in the account editor."

    @classmethod
    def launch_ixbrowser(cls, account: MarketplaceAccount, url: str) -> tuple[bool, str]:
        ok, profile_id = cls.find_ix_profile(account)
        if not ok:
            ix_path = cls.detected_browsers().get("ixbrowser", "")
            if ix_path and cls._process_started(QProcess.startDetached(ix_path, [])):
                return False, "iXBrowser was started. Sign in, enable its Local API, then click Open again."
            return False, profile_id
        ok, result = cls._ix_request(
            "profile-open",
            {
                "profile_id": int(profile_id),
                "load_extensions": True,
                "load_profile_info_page": False,
                "cookies_backup": True,
                "args": ["--disable-extension-welcome-page", url],
            },
        )
        if ok:
            return True, f"Opened iXBrowser profile {profile_id}."
        return False, f"iXBrowser could not open the profile: {result}"

    @classmethod
    def _free_local_port(cls) -> int:
        with cls._allocated_ports_lock:
            now = time.time()
            expired = [p for p, t in cls._recently_allocated_ports.items() if now - t > 30.0]
            for p in expired:
                cls._recently_allocated_ports.pop(p, None)

            port = 0
            for _ in range(30):
                with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                    sock.bind(("127.0.0.1", 0))
                    cand = int(sock.getsockname()[1])
                if cand not in cls._recently_allocated_ports:
                    port = cand
                    break
            if not port:
                port = cand
            cls._recently_allocated_ports[port] = now
            return port

    @staticmethod
    def _remembered_endpoint(profile: Path) -> str:
        marker = profile / ".lashary_automation_endpoint"
        try:
            endpoint = marker.read_text(encoding="utf-8").strip()
            if not endpoint.startswith("http://127.0.0.1:"):
                return ""
            import http.client
            from urllib.parse import urlparse
            parsed = urlparse(endpoint)
            conn = http.client.HTTPConnection(parsed.hostname or "127.0.0.1", parsed.port or 80, timeout=0.6)
            try:
                conn.request("GET", "/json/version")
                resp = conn.getresponse()
                if resp.status == 200:
                    return endpoint
            finally:
                conn.close()
            return ""
        except Exception:
            return ""

    @classmethod
    def launch_for_automation(cls, account: MarketplaceAccount, url: str) -> tuple[bool, str, str]:
        """Starts an isolated browser with a loopback-only automation endpoint."""
        preference = (account.preferred_browser or "auto").lower()
        if preference == "ixbrowser":
            ok, profile_id = cls.find_ix_profile(account)
            if not ok:
                return False, "", profile_id
            ok, result = cls._ix_request(
                "profile-open",
                {
                    "profile_id": int(profile_id),
                    "load_extensions": True,
                    "load_profile_info_page": False,
                    "cookies_backup": True,
                    "args": [url],
                },
            )
            if not ok or not isinstance(result, dict):
                return False, "", f"iXBrowser could not expose its automation endpoint: {result}"
            endpoint = result.get("debugging_address") or result.get("debuggingAddress") or ""
            if endpoint and not endpoint.startswith(("http://", "https://")):
                endpoint = f"http://{endpoint}"
            return (True, endpoint, "iXBrowser profile opened.") if endpoint else (
                False,
                "",
                "iXBrowser opened but did not return a debugging address. Enable its Local API.",
            )

        browser_name, browser_path = cls.find_browser(preference, account.browser_path or "")
        if not browser_path:
            return False, "", "No automation-compatible Chrome or Edge installation was detected."
        try:
            profile = cls.ensure_profile_dir(account)
        except OSError as exc:
            return False, "", f"The isolated profile folder is unavailable: {exc}"

        # Fast-path: if this profile is already open with a responsive CDP endpoint, reuse it in ~5ms!
        existing_endpoint = cls._remembered_endpoint(profile)
        if existing_endpoint:
            return True, existing_endpoint, f"{browser_name.title()} automation workspace reused."

        if cls._profile_in_use(profile):
            return False, "", f"PROFILE_IN_USE: The profile at '{profile}' is already in use by another browser process."
        cls._clean_stale_lockfiles(profile)
        (profile / ".lashary_automation_endpoint").unlink(missing_ok=True)
        prepared, message = cls.prepare_chromium_profile(account, profile)
        if not prepared:
            return False, "", message
        with cls._launch_lock:
            cls._throttle_concurrency_spawner(min_interval=0.25)
            port = cls._free_local_port()
            settings = SettingsStorage.load_settings()
            active_proxy = cls.resolve_account_proxy(account, settings)
            proxy_args = format_chromium_args(active_proxy)
            ext_args = [] if proxy_args else cls.ensure_proxy_extension(profile, active_proxy)

            emulation = getattr(account, "emulation_mode", "desktop") or settings.get("default_emulation_mode", "desktop")
            is_mobile = str(emulation).lower() in ("mobile", "mobile_turbo")
            from fbmarketsuite.services.anti_detect_service import AntiDetectService
            rotate_fp = bool(settings.get("rotate_fingerprint_per_run", False))
            fp = AntiDetectService.get_account_fingerprint(
                account.id or account.account_name,
                rotate=rotate_fp,
                is_mobile=is_mobile,
            )

            fp_args = [
                f"--user-agent={fp.user_agent}",
                f"--window-size={fp.screen_width},{fp.screen_height}",
            ]
            if is_mobile:
                fp_args.extend([
                    "--touch-events=enabled",
                    "--enable-features=OverlayScrollbar",
                    "--force-device-scale-factor=3",
                ])

            args = [
                f"--user-data-dir={profile}",
                f"--remote-debugging-port={port}",
                "--remote-debugging-address=127.0.0.1",
                *proxy_args,
                *ext_args,
                *cls._quiet_chromium_args(),
                *fp_args,
                "--new-window",
                url,
            ]
            try:
                started = cls._process_started(QProcess.startDetached(browser_path, args))
            except OSError as exc:
                return False, "", f"Windows could not start {browser_name}: {exc}"
            if not started:
                return False, "", f"{browser_name.title()} could not be started. Close any existing window using this account profile."
            cls._wait_for_cdp_ready(port, timeout=2.0)
            try:
                (profile / ".lashary_automation_endpoint").write_text(
                    f"http://127.0.0.1:{port}", encoding="utf-8"
                )
            except OSError:
                pass
            return True, f"http://127.0.0.1:{port}", f"{browser_name.title()} automation workspace opened."

    @classmethod
    def _bg_autologin(cls, account: MarketplaceAccount, endpoint: str):
        try:
            from urllib.parse import urlparse
            parsed_ep = urlparse(endpoint)
            if parsed_ep.port:
                cls._wait_for_cdp_ready(int(parsed_ep.port), timeout=4.0)
        except Exception:
            time.sleep(0.25)
        try:
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser = pw.chromium.connect_over_cdp(endpoint)
                if not browser.contexts:
                    return
                context = browser.contexts[0]
                page = context.pages[-1] if context.pages else context.new_page()
                page.set_default_timeout(5000)

                try:
                    cdp = context.new_cdp_session(page)
                    cdp.send("Emulation.setTimezoneOverride", {"timezoneId": "America/New_York"})
                    cdp.send("Emulation.setLocaleOverride", {"locale": "en_US"})
                    emulation = getattr(account, "emulation_mode", "desktop") or "desktop"
                    if str(emulation).lower() in ("mobile", "mobile_turbo"):
                        cdp.send("Emulation.setTouchEmulationEnabled", {"enabled": True, "maxTouchPoints": 5})
                        cdp.send("Emulation.setEmitTouchEventsForMouse", {"enabled": True, "configuration": "mobile"})
                        cdp.send("Emulation.setDeviceMetricsOverride", {
                            "width": 393,
                            "height": 852,
                            "deviceScaleFactor": 3.0,
                            "mobile": True,
                        })
                except Exception:
                    pass

                method = cls.effective_login_method(account)

                # Check if browser already has active auth cookies
                try:
                    live_cookies = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                except Exception:
                    live_cookies = []
                has_live_auth = any(c.get("name") in ("c_user", "xs") for c in live_cookies)

                # Inject cookies live into active session via CDP ONLY IF NOT ALREADY AUTHENTICATED.
                if method == "cookies" and account.cookies_json and not has_live_auth:
                    cookies = cls.parse_cookies_payload(account.cookies_json)
                    if cookies:
                        try:
                            context.add_cookies(cookies)
                            page.reload()
                            page.wait_for_timeout(1200)
                        except Exception as exc:
                            logging.getLogger(__name__).warning("Cookie sign-in failed for account %s: %s", account.id, exc)

                # Fill credentials if login form is visible
                if method == "credentials" and account.username and account.password and not has_live_auth:
                    deadline = time.time() + 15.0
                    while time.time() < deadline:
                        email_elem = page.locator('input[name="email"], input[id="email"], input[type="email"], input[placeholder*="Email" i], input[placeholder*="phone" i]').first
                        pass_elem = page.locator('input[name="pass"], input[id="pass"], input[type="password"]').first

                        if email_elem.is_visible(timeout=1000) or pass_elem.is_visible(timeout=1000):
                            if email_elem.is_visible():
                                email_elem.fill(account.username)
                                page.wait_for_timeout(200)
                            if pass_elem.is_visible():
                                pass_elem.fill(account.password)
                                page.wait_for_timeout(200)

                            login_btn = page.locator('button[name="login"], button[type="submit"], [role="button"]:has-text("Log In"), button:has-text("Log In")').first
                            if login_btn.is_visible():
                                login_btn.click()
                                page.wait_for_timeout(3000)

                                current = page.url.lower()
                                checkpoint = any(token in current for token in ("checkpoint", "two_step_verification", "login/identify"))
                                login_visible = page.locator('input[name="email"], input[name="pass"]').first.is_visible(timeout=1000)
                                if checkpoint:
                                    account.status = "Needs verification"
                                elif not login_visible:
                                    saved_cookies = context.cookies()
                                    if saved_cookies:
                                        cls.sync_account_cookies(account, saved_cookies)
                                    account.status = "Signed in"
                                else:
                                    account.status = "Check login details"
                                from fbmarketsuite.storage.account_storage import AccountStorage
                                AccountStorage.update_account(account)
                            break
                        page.wait_for_timeout(400)

                # Continuous Session Harvester Loop:
                # Harvest refreshed / rotated cookies or manual logins while the browser is open (up to 5 min)
                watcher_deadline = time.time() + 300.0
                while time.time() < watcher_deadline:
                    try:
                        if not browser.is_connected() or not context.pages:
                            break
                        fresh = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                        if fresh and any(c.get("name") in ("c_user", "xs") for c in fresh):
                            cls.sync_account_cookies(account, fresh)
                    except Exception:
                        break
                    time.sleep(10.0)
        except Exception as exc:
            logging.getLogger(__name__).debug("Background session helper ended for account %s: %s", account.id, exc)

    @classmethod
    def launch(cls, account: MarketplaceAccount, url: str = MARKETPLACE_URL) -> tuple[bool, str]:
        preference = (account.preferred_browser or "auto").lower()
        if preference == "ixbrowser":
            return cls.launch_ixbrowser(account, url)

        browser_name, browser_path = cls.find_browser(preference, account.browser_path or "")
        if not browser_path:
            return False, "No supported browser was detected. Choose Chrome, Edge, or iXBrowser manually."
        try:
            profile = cls.ensure_profile_dir(account)
        except PermissionError:
            return False, "Windows blocked access to the browser-profile folder. Run System Check in Settings."
        except OSError as exc:
            return False, f"The browser-profile folder could not be prepared: {exc}"

        # Persist profile_dir and clear any transient status block so automation is ready
        try:
            if not os.environ.get("PYTEST_CURRENT_TEST"):
                from fbmarketsuite.storage.account_storage import AccountStorage
                if str(account.status or "").strip().casefold() == "login needs attention":
                    account.status = "Ready"
                AccountStorage.update_account(account)
        except Exception:
            pass

        label = "custom browser" if browser_name == "manual" else browser_name.title()
        existing_endpoint = cls._remembered_endpoint(profile)
        if existing_endpoint:
            cls.bring_browser_to_foreground(profile)
            threading.Thread(
                target=cls._bg_autologin,
                args=(account, existing_endpoint),
                daemon=True,
            ).start()
            return True, f"Opened {account.name} in active {label} window."

        if not cls._profile_in_use(profile):
            cls._clean_stale_lockfiles(profile)

        prepared, message = cls.prepare_chromium_profile(account, profile)
        if not prepared:
            return False, message
        with cls._launch_lock:
            cls._throttle_concurrency_spawner(min_interval=0.20)
            port = cls._free_local_port()
            settings = SettingsStorage.load_settings()
            active_proxy = cls.resolve_account_proxy(account, settings)
            proxy_args = format_chromium_args(active_proxy)
            ext_args = [] if proxy_args else cls.ensure_proxy_extension(profile, active_proxy)
            args = [
                f"--user-data-dir={profile}",
                f"--remote-debugging-port={port}",
                "--remote-debugging-address=127.0.0.1",
                *proxy_args,
                *ext_args,
                *cls._quiet_chromium_args(),
                "--new-window",
                url,
            ]
            try:
                started = cls._process_started(QProcess.startDetached(browser_path, args))
            except OSError as exc:
                return False, f"Windows could not start the browser: {exc}"
            if started:
                try:
                    (profile / ".lashary_automation_endpoint").write_text(
                        f"http://127.0.0.1:{port}", encoding="utf-8"
                    )
                except OSError:
                    pass
                cls._wait_for_cdp_ready(port, timeout=2.0)
                cls.bring_browser_to_foreground(profile)
                threading.Thread(
                    target=cls._bg_autologin,
                    args=(account, f"http://127.0.0.1:{port}"),
                    daemon=True,
                ).start()
                return True, f"Opened {account.name} automatically in {label}."
        return False, "The selected browser could not be started. Check its path and Windows security notification."

    @classmethod
    def extract_active_session_cookies(cls, account: MarketplaceAccount) -> tuple[bool, str, list[dict]]:
        """Connect to an open browser profile endpoint via CDP to extract live Facebook cookies."""
        try:
            profile = cls.ensure_profile_dir(account)
            endpoint = cls._remembered_endpoint(profile)
            if not endpoint:
                return False, "Browser is not open with an active automation endpoint. Launch the profile first.", []
            from playwright.sync_api import sync_playwright
            with sync_playwright() as pw:
                browser = pw.chromium.connect_over_cdp(endpoint)
                if not browser.contexts:
                    return False, "No browser context found.", []
                context = browser.contexts[0]
                try:
                    cookies = context.cookies(["https://www.facebook.com", "https://facebook.com"])
                except Exception:
                    cookies = context.cookies()
                if not cookies:
                    return False, "No cookies found in the active browser session.", []
                names = {c.get("name") for c in cookies}
                c_user = next((c.get("value") for c in cookies if c.get("name") == "c_user"), None)
                if not c_user or "xs" not in names:
                    return False, "Facebook session cookies (c_user/xs) are not yet set. Log in to Facebook first.", cookies
                cls.sync_account_cookies(account, cookies)
                account.status = "Signed in"
                try:
                    from fbmarketsuite.storage.account_storage import AccountStorage
                    AccountStorage.update_account(account)
                except Exception:
                    pass
                return True, f"Synchronized {len(cookies)} live cookies for Facebook user {c_user}.", cookies
        except Exception as exc:
            return False, f"Could not extract cookies from active browser: {exc}", []

    @classmethod
    def launch_manual(cls, account: MarketplaceAccount, executable: str, url: str = MARKETPLACE_URL) -> tuple[bool, str]:
        if not executable or not Path(executable).is_file():
            return False, "Select a valid browser executable."
        account.preferred_browser = "manual"
        account.browser_path = executable
        return cls.launch(account, url)


