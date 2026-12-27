"""
Local Encrypted & JSON Storage Service for Lashary FBMarketSuite
"""

import json
import os
import platform
import re
import tempfile
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from fbmarketsuite.constants import get_user_data_dir


class LocalStorage:
    """Manages file persistence and Windows DPAPI credential encryption."""

    last_error = ""
    _decrypt_cache: Dict[str, str] = {}
    _backup_meta_cache: Dict[str, tuple[int, int, Dict[str, Any]]] = {}

    @classmethod
    def encrypt_data(cls, raw_data: str) -> str:
        """Encrypts string using Windows DPAPI or base64 fallback."""
        if not raw_data:
            return ""
        if str(raw_data).startswith("dpapi:") or str(raw_data).startswith("base64:"):
            return str(raw_data)

        if platform.system() == "Windows":
            try:
                import ctypes
                from ctypes import wintypes

                class DATA_BLOB(ctypes.Structure):
                    _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

                raw_bytes = raw_data.encode('utf-8')
                pDataIn = DATA_BLOB()
                pDataIn.cbData = len(raw_bytes)
                pDataIn.pbData = ctypes.cast(ctypes.create_string_buffer(raw_bytes, len(raw_bytes)), ctypes.POINTER(ctypes.c_char))

                pDataOut = DATA_BLOB()
                # CRYPTPROTECT_UI_FORBIDDEN = 0x1
                # szDataDescr = "LasharyFBMS"
                szDescr = ctypes.c_wchar_p("LasharyFBMS")
                if ctypes.windll.crypt32.CryptProtectData(
                    ctypes.byref(pDataIn), szDescr, None, None, None, 0x1, ctypes.byref(pDataOut)
                ):
                    buf = ctypes.string_at(pDataOut.pbData, pDataOut.cbData)
                    ctypes.windll.kernel32.LocalFree(pDataOut.pbData)
                    import base64
                    return "dpapi:" + base64.b64encode(buf).decode('utf-8')
            except Exception as exc:
                cls.last_error = f"Windows could not protect saved login data: {exc}"
                logging.getLogger(__name__).error(cls.last_error)
                raise RuntimeError(cls.last_error) from exc

            cls.last_error = "Windows could not protect saved login data."
            raise RuntimeError(cls.last_error)

        import base64
        return "base64:" + base64.b64encode(raw_data.encode('utf-8')).decode('utf-8')

    @classmethod
    def decrypt_data(cls, encrypted_str: str) -> str:
        """Decrypts string using Windows DPAPI or base64 fallback, handling nested encryptions cleanly."""
        if not encrypted_str:
            return ""

        raw_key = str(encrypted_str)
        cached = cls._decrypt_cache.get(raw_key)
        if cached is not None:
            return cached

        cur = raw_key
        # Unwrap up to 5 nested levels if previously double-encrypted
        for _ in range(5):
            if not (cur.startswith("dpapi:") or cur.startswith("base64:")):
                break
            encoding = "legacy"
            if cur.startswith("dpapi:"):
                encoding = "dpapi"
                payload_str = cur[6:]
            elif cur.startswith("base64:"):
                encoding = "base64"
                payload_str = cur[7:]
            else:
                payload_str = cur

            try:
                import base64
                raw_bytes = base64.b64decode(payload_str.encode('utf-8'))
            except Exception:
                break

            decrypted_text = ""
            if platform.system() == "Windows" and encoding != "base64":
                try:
                    import ctypes
                    from ctypes import wintypes

                    class DATA_BLOB(ctypes.Structure):
                        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

                    pDataIn = DATA_BLOB()
                    pDataIn.cbData = len(raw_bytes)
                    pDataIn.pbData = ctypes.cast(ctypes.create_string_buffer(raw_bytes, len(raw_bytes)), ctypes.POINTER(ctypes.c_char))

                    pDataOut = DATA_BLOB()
                    if ctypes.windll.crypt32.CryptUnprotectData(
                        ctypes.byref(pDataIn), None, None, None, None, 0, ctypes.byref(pDataOut)
                    ):
                        buf = ctypes.string_at(pDataOut.pbData, pDataOut.cbData)
                        ctypes.windll.kernel32.LocalFree(pDataOut.pbData)
                        decrypted_text = buf.decode('utf-8')
                except Exception:
                    pass

                if not decrypted_text:
                    # A DPAPI record must pass Windows integrity validation.
                    return ""
            if not decrypted_text:
                try:
                    decrypted_text = raw_bytes.decode('utf-8')
                except Exception:
                    break

            cur = decrypted_text

        if cur and cur != raw_key:
            if len(cls._decrypt_cache) >= 1024:
                cls._decrypt_cache.clear()
            cls._decrypt_cache[raw_key] = cur
        return cur

    @classmethod
    def save_json(cls, filename: str, data: Dict[str, Any]) -> bool:
        """Atomically saves JSON so an interrupted write cannot corrupt existing data."""
        temporary_path: Optional[Path] = None
        try:
            file_path = get_user_data_dir() / filename
            with tempfile.NamedTemporaryFile(
                mode="w", encoding="utf-8", suffix=".tmp", dir=file_path.parent, delete=False
            ) as handle:
                json.dump(data, handle, indent=2, ensure_ascii=False)
                handle.flush()
                os.fsync(handle.fileno())
                temporary_path = Path(handle.name)
            os.replace(temporary_path, file_path)
            cls.last_error = ""
            return True
        except (OSError, TypeError, ValueError) as exc:
            cls.last_error = str(exc)
            logging.getLogger(__name__).error("Could not save %s: %s", filename, exc)
            if temporary_path and temporary_path.exists():
                try:
                    temporary_path.unlink()
                except OSError:
                    pass
            return False

    @classmethod
    def load_json(cls, filename: str) -> Dict[str, Any]:
        """Loads dictionary from JSON file in local data directory."""
        file_path = get_user_data_dir() / filename
        if not file_path.exists():
            return {}
        try:
            with open(file_path, "r", encoding="utf-8") as f:
                return json.load(f)
        except (OSError, json.JSONDecodeError, TypeError) as exc:
            cls.last_error = str(exc)
            logging.getLogger(__name__).warning("Could not load %s: %s", filename, exc)
            return {}

    @classmethod
    def get_backup_dir(cls) -> Path:
        b_dir = get_user_data_dir() / "backups"
        b_dir.mkdir(parents=True, exist_ok=True)
        return b_dir

    @classmethod
    def _backup_path(cls, backup_id: str) -> Path:
        if not re.fullmatch(r"[A-Za-z0-9_ -]{1,160}", backup_id) or not backup_id.strip():
            raise ValueError("Invalid backup identifier.")
        base = get_user_data_dir().resolve()
        directory = cls.get_backup_dir()
        if directory.resolve() != base / "backups":
            raise ValueError("Invalid backup directory.")
        path = directory / f"{backup_id}.json"
        if path.resolve() != base / "backups" / path.name or path.is_symlink():
            raise ValueError("Invalid backup path.")
        return path

    @classmethod
    def create_backup(cls, tag: str = "manual") -> Dict[str, Any]:
        """Creates a safe local snapshot of non-secret user data (campaigns, schedules, workspace, settings)."""
        import time
        from datetime import datetime, timezone

        now_iso = datetime.now(timezone.utc).isoformat()
        if not re.fullmatch(r"[A-Za-z0-9_ -]{1,64}", tag) or not tag.strip():
            return {"ok": False, "error": "Invalid backup label."}
        backup_id = f"backup_{time.time_ns()}_{tag.strip()}"
        try:
            backup_file = cls._backup_path(backup_id)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}

        # Load non-secret stores
        campaigns = cls.load_json("campaigns.json")
        schedules = cls.load_json("schedules.json")
        workspace = cls.load_json("automation_workspace.json")
        settings = cls.load_json("settings.json")

        # Strip any secret or sensitive credentials before backing up
        from fbmarketsuite.storage.settings_storage import SettingsStorage

        shareable = SettingsStorage.backup_keys()
        clean_settings = {key: value for key, value in settings.items() if key in shareable}

        payload = {
            "backup_id": backup_id,
            "created_at": now_iso,
            "tag": tag,
            "campaigns": campaigns,
            "schedules": schedules,
            "workspace": workspace,
            "settings": clean_settings,
        }

        try:
            with open(backup_file, "w", encoding="utf-8") as f:
                json.dump(payload, f, indent=2, ensure_ascii=False)
            return {
                "ok": True,
                "backup_id": backup_id,
                "created_at": now_iso,
                "file": str(backup_file),
            }
        except Exception as exc:
            return {"ok": False, "error": str(exc)}

    @classmethod
    def list_backups(cls) -> list[Dict[str, Any]]:
        """Lists available safe backups ordered newest first with mtime metadata caching."""
        results = []
        paths_With_stats = []
        for path in cls.get_backup_dir().glob("*.json"):
            try:
                st = cls._backup_path(path.stem).stat()
                paths_With_stats.append((path, st))
            except (OSError, ValueError):
                continue
        paths_With_stats.sort(key=lambda item: item[1].st_mtime, reverse=True)
        for path, st in paths_With_stats:
            cache_key = str(path)
            cached = cls._backup_meta_cache.get(cache_key)
            if cached and cached[0] == st.st_mtime_ns and cached[1] == st.st_size:
                results.append(dict(cached[2]))
                continue
            try:
                data = json.loads(path.read_text(encoding="utf-8"))
                entry = {
                    "id": data.get("backup_id", path.stem),
                    "createdAt": data.get("created_at", ""),
                    "tag": data.get("tag", "manual"),
                    "sizeBytes": st.st_size,
                }
                cls._backup_meta_cache[cache_key] = (st.st_mtime_ns, st.st_size, entry)
                results.append(dict(entry))
            except Exception:
                continue
        return results

    @classmethod
    def restore_backup(cls, backup_id: str) -> Dict[str, Any]:
        """Safely restores campaigns, schedules, workspace, and settings from a backup."""
        try:
            backup_file = cls._backup_path(backup_id)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        if not backup_file.is_file():
            return {"ok": False, "error": "Backup file not found."}
        try:
            data = json.loads(backup_file.read_text(encoding="utf-8"))
            if "campaigns" in data and isinstance(data["campaigns"], dict):
                cls.save_json("campaigns.json", data["campaigns"])
            if "schedules" in data and isinstance(data["schedules"], dict):
                cls.save_json("schedules.json", data["schedules"])
            if "workspace" in data and isinstance(data["workspace"], dict):
                cls.save_json("automation_workspace.json", data["workspace"])
            if "settings" in data and isinstance(data["settings"], dict):
                from fbmarketsuite.storage.settings_storage import SettingsStorage

                restored = {
                    key: value for key, value in data["settings"].items()
                    if key in SettingsStorage.backup_keys()
                }
                if restored:
                    SettingsStorage.save_settings(restored)
            return {"ok": True, "backup_id": backup_id}
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
