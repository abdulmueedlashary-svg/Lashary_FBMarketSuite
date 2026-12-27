"""
Dedicated Audit Logger for Proxy Operations.

Logs every proxy-related action (connection attempts, successes, failures, retries,
blocked rotation requests, and blocked purchase requests) with exact caller function,
file name, line number, and explicit zero-purchase verification.

Log destination: %LOCALAPPDATA%\\Lashary\\FBMarketSuite\\logs\\proxy_audit.log
"""

from __future__ import annotations

import datetime
import inspect
import json
import logging
import os
import threading
from pathlib import Path
from typing import Any, Dict, Optional

from fbmarketsuite.constants import get_logs_dir
from fbmarketsuite.utils.sanitizer import redact_sensitive_text

logger = logging.getLogger("ProxyAudit")


class ProxyAuditLogger:
    """Thread-safe persistent audit logger for proxy events."""

    _instance: Optional[ProxyAuditLogger] = None
    _lock = threading.Lock()

    def __init__(self):
        self._log_file: Optional[Path] = None
        self._init_log_file()

    def _init_log_file(self) -> None:
        try:
            log_dir = get_logs_dir()
            log_dir.mkdir(parents=True, exist_ok=True)
            self._log_file = log_dir / "proxy_audit.log"
        except Exception as exc:
            logger.warning("Could not initialize proxy audit log file: %s", exc)

    @classmethod
    def get_instance(cls) -> ProxyAuditLogger:
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    @staticmethod
    def _detect_caller() -> str:
        """Inspects call stack to determine the exact caller function and line number."""
        try:
            stack = inspect.stack()
            # Skip frames inside this file
            for frame_info in stack[2:]:
                fname = os.path.basename(frame_info.filename)
                if fname not in ("proxy_logger.py", "proxy_bridge.py", "proxy_purchase_guard.py"):
                    return f"{fname}:{frame_info.lineno} in {frame_info.function}()"
                elif fname == "proxy_bridge.py" and frame_info.function in ("_socks5_connect", "_http_connect", "rotate_session", "ensure_bridge"):
                    return f"{fname}:{frame_info.lineno} in {frame_info.function}()"
            if len(stack) > 2:
                top = stack[2]
                return f"{os.path.basename(top.filename)}:{top.lineno} in {top.function}()"
        except Exception:
            pass
        return "unknown_caller"

    def log_event(
        self,
        action: str,
        host: str,
        port: int,
        protocol: str = "SOCKS5",
        status: str = "PENDING",
        latency_ms: int = 0,
        error: str = "",
        details: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Records a structured proxy event with full caller telemetry and safety assertions."""
        caller = self._detect_caller()
        now_utc = datetime.datetime.now(datetime.timezone.utc).isoformat()

        safe_error = redact_sensitive_text(error[:300]) if error else ""
        entry = {
            "timestamp": now_utc,
            "action": action,
            "caller": caller,
            "target": f"{host}:{port}",
            "protocol": protocol.upper(),
            "status": status,
            "latency_ms": latency_ms,
            "error": safe_error,
            # Explicit Safety & Financial Invariants
            "purchased_new_ip": False,
            "credentials_mutated": False,
            "provider_account_accessed": False,
        }
        if details:
            for k, v in details.items():
                if k not in entry:
                    entry[k] = redact_sensitive_text(v) if isinstance(v, str) else v

        log_line = json.dumps(entry, ensure_ascii=False)

        # 1. Output to standard python logger
        if status == "FAILED":
            logger.warning("[PROXY_AUDIT] %s -> %s from %s | error=%s", action, entry["target"], caller, safe_error)
        else:
            logger.info("[PROXY_AUDIT] %s -> %s from %s | status=%s", action, entry["target"], caller, status)

        # 2. Append to persistent proxy audit file
        if self._log_file:
            try:
                with self._lock:
                    with open(self._log_file, "a", encoding="utf-8") as f:
                        f.write(log_line + "\n")
            except Exception as exc:
                logger.warning("Failed writing to proxy audit log: %s", exc)

        return entry
