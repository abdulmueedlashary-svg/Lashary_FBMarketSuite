"""
Automated Crash Reporter, Hardware Diagnostics & Telemetry Engine for OmniSeller.
Captures anonymous crash logs, system specs (CPU, RAM, GPU, OS), and synchronizes
with Firebase Firestore /telemetry_crashes when telemetry opt-in is enabled.
"""

from __future__ import annotations

import ctypes
import json
import logging
import os
import platform
import sys
import threading
import traceback
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from uuid import uuid4

from fbmarketsuite.constants import APP_NAME, APP_VERSION, get_logs_dir
from fbmarketsuite.licensing.device_service import DeviceService
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.utils.sanitizer import redact_sensitive_text

logger = logging.getLogger("omniseller.telemetry")


class TelemetryService:
    """Enterprise diagnostic collector and crash telemetry dispatcher."""

    _installed: bool = False
    _lock = threading.Lock()

    @classmethod
    def get_system_specs(cls) -> Dict[str, Any]:
        """Collects anonymous hardware diagnostics for support and performance optimization."""
        ram_gb = 0.0
        try:
            if sys.platform == "win32":
                class MEMORYSTATUSEX(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]
                stat = MEMORYSTATUSEX()
                stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat)):
                    ram_gb = round(stat.ullTotalPhys / (1024 ** 3), 1)
        except Exception:
            ram_gb = 0.0

        cpu_cores = os.cpu_count() or 1
        dev_info = DeviceService.get_device_info()

        return {
            "app_name": APP_NAME,
            "app_version": APP_VERSION,
            "os_name": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "python_version": platform.python_version(),
            "cpu_cores": cpu_cores,
            "total_ram_gb": ram_gb,
            "short_device_id": dev_info.get("short_device_id", "ANON"),
        }

    @classmethod
    def is_telemetry_enabled(cls) -> bool:
        """Checks if the user gave consent for anonymous diagnostic telemetry."""
        try:
            settings = SettingsStorage.load_settings()
            return bool(settings.get("telemetry_opt_in", False))
        except Exception:
            return False

    @classmethod
    def record_crash(
        cls,
        error: Any,
        tb: Optional[Any] = None,
        context: Optional[Dict[str, Any]] = None,
        stack_trace: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Logs sanitized crash details locally and dispatches to Firestore if opt-in is active."""
        if isinstance(error, BaseException):
            err_type = type(error).__name__
            err_msg = str(error)
            stack = "".join(traceback.format_exception(type(error), error, tb or error.__traceback__))
        else:
            err_type = "ExplicitError"
            err_msg = str(error)
            supplied_stack = str(stack_trace or "").strip()
            stack = supplied_stack or "".join(traceback.format_stack())

        safe_context: Dict[str, Any] = {}
        for k, v in (context or {}).items():
            if isinstance(v, str):
                safe_context[str(k)] = redact_sensitive_text(v, redact_paths=True)[:400]
            else:
                safe_context[str(k)] = v

        payload = {
            "crash_id": uuid4().hex,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "error_type": err_type,
            "error_message": redact_sensitive_text(err_msg, redact_paths=True)[:500],
            "stack_trace": redact_sensitive_text(stack, redact_paths=True)[:6000],
            "context": safe_context,
            "system": cls.get_system_specs(),
            "telemetry_opted_in": cls.is_telemetry_enabled(),
        }

        # 1. Always record to local crash log
        cls._write_local_log(payload)

        # 2. Dispatch to cloud asynchronously if enabled
        if payload["telemetry_opted_in"]:
            threading.Thread(
                target=cls._dispatch_to_firestore,
                args=(payload,),
                name="telemetry-sync-thread",
                daemon=True,
            ).start()

        return payload

    @classmethod
    def _write_local_log(cls, payload: Dict[str, Any]) -> None:
        """Appends crash entry to logs/crashes.jsonl."""
        try:
            log_dir = get_logs_dir()
            log_dir.mkdir(parents=True, exist_ok=True)
            crash_file = log_dir / "crashes.jsonl"
            with crash_file.open("a", encoding="utf-8") as f:
                f.write(json.dumps(payload) + "\n")
        except Exception as e:
            logger.debug("Failed to write local crash log: %s", e)

    @classmethod
    def _dispatch_to_firestore(cls, payload: Dict[str, Any]) -> None:
        """Pushes sanitized crash report to Firebase Firestore in spark mode."""
        try:
            from fbmarketsuite.firebase.firebase_config import FirebaseConfig
            from fbmarketsuite.firebase.firestore_rest import FirestoreREST
            from fbmarketsuite.firebase.token_manager import TokenManager

            config = FirebaseConfig.from_env()
            if config.is_mock:
                return

            client = FirestoreREST(config)
            session = TokenManager.get_session()
            token = session.get("id_token") or ""
            if not token:
                return

            # Prepare firestore fields
            fields = client._to_firestore_fields({
                "crashId": payload["crash_id"],
                "timestamp": payload["timestamp"],
                "errorType": payload["error_type"],
                "errorMessage": payload["error_message"],
                "stackTrace": payload["stack_trace"],
                "systemSpecs": payload["system"],
            })

            import urllib.request
            doc_id = payload["crash_id"]
            url = f"{client.BASE_URL}/{config.project_id}/databases/(default)/documents/telemetry_crashes?documentId={doc_id}"
            headers = {"Content-Type": "application/json"}
            headers["Authorization"] = f"Bearer {token}"

            req = urllib.request.Request(
                url,
                data=json.dumps({"fields": fields}).encode("utf-8"),
                headers=headers,
                method="POST",
            )
            with client._urlopen(req, timeout=8):
                pass
        except Exception as e:
            logger.debug("Telemetry dispatch error: %s", e)

    @classmethod
    def get_local_crashes(cls, limit: int = 50) -> List[Dict[str, Any]]:
        """Reads recent crash records from disk."""
        crash_file = get_logs_dir() / "crashes.jsonl"
        if not crash_file.is_file():
            return []
        records = []
        try:
            with crash_file.open("r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        records.append(json.loads(line))
        except Exception:
            pass
        return records[-limit:]

    @classmethod
    def install_global_hooks(cls) -> None:
        """Installs unhandled exception hooks on sys and threading."""
        with cls._lock:
            if cls._installed:
                return
            cls._installed = True

            orig_sys_hook = sys.excepthook

            def _sys_hook(exctype, value, tb):
                try:
                    cls.record_crash(value, tb, {"source": "sys.excepthook"})
                except Exception:
                    pass
                if orig_sys_hook:
                    orig_sys_hook(exctype, value, tb)

            sys.excepthook = _sys_hook

            if hasattr(threading, "excepthook"):
                orig_thread_hook = threading.excepthook

                def _thread_hook(args):
                    try:
                        cls.record_crash(
                            args.exc_value,
                            args.exc_traceback,
                            {"source": "threading.excepthook", "thread": args.thread.name},
                        )
                    except Exception:
                        pass
                    if orig_thread_hook:
                        orig_thread_hook(args)

                threading.excepthook = _thread_hook
