"""
Security & Financial Guard for Proxy Connections.

Enforces absolute zero-purchase, zero-order, and zero-session-mutation invariants:
1. Blocks any automated purchase, order, or renewal attempts across all proxy workflows.
2. Prevents username or session ID mutations that could trigger paid IP reallocations on upstream gateways (e.g. 7-11 Proxy, Bright Data).
3. Provides anti-duplicate throttling so identical user actions cannot trigger duplicate connection storms.
"""

from __future__ import annotations

import logging
import threading
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class ProxySecurityViolation(PermissionError):
    """Raised when an illegal purchase, order, or credential mutation is attempted."""


class ProxyPurchaseGuard:
    """Singleton guard preventing automated purchases, IP allocations, or duplicate storms."""

    _instance: Optional[ProxyPurchaseGuard] = None
    _lock = threading.Lock()

    def __init__(self):
        self._recent_attempts: Dict[str, float] = {}
        self._cleanup_lock = threading.Lock()

    @classmethod
    def get_instance(cls) -> ProxyPurchaseGuard:
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
            return cls._instance

    @staticmethod
    def assert_zero_purchase_policy(action_name: str = "proxy_operation") -> None:
        """Enforces that automated purchasing or IP allocation is strictly prohibited.
        
        This software operates purely with customer-owned, pre-configured proxies.
        Under no circumstances is any module permitted to trigger payment, purchase,
        or automated quota draws.
        """
        disallowed_actions = {
            "purchase", "buy", "order", "renew_ip", "add_ip", "allocate_new_ip",
            "buy_residential", "deduct_balance", "auto_order"
        }
        lowered = action_name.strip().lower()
        for disallowed in disallowed_actions:
            if disallowed in lowered:
                msg = f"SECURITY VIOLATION: Automated proxy purchase/allocation is strictly prohibited: {action_name}"
                logger.critical(msg)
                raise ProxySecurityViolation(msg)

    @classmethod
    def assert_credential_immutability(cls, original_user: str, candidate_user: str) -> None:
        """Ensures the proxy username is never modified or stripped to force new IP allocations."""
        if original_user != candidate_user:
            msg = (
                f"SECURITY VIOLATION: Proxy username mutation detected! "
                f"Original: '{original_user}' vs Mutated: '{candidate_user}'. "
                f"Mutating proxy usernames on residential gateways causes unauthorized IP reallocations."
            )
            logger.critical(msg)
            raise ProxySecurityViolation(msg)

    def check_and_record_connection_attempt(self, host: str, port: int, min_interval_seconds: float = 0.2) -> bool:
        """Prevents rapid-fire duplicate connection storms to the exact same proxy target.
        
        Returns True if the connection attempt is allowed, False if throttled as a duplicate storm.
        """
        key = f"{host}:{port}"
        now = time.monotonic()
        with self._cleanup_lock:
            last = self._recent_attempts.get(key, 0.0)
            if now - last < min_interval_seconds:
                logger.warning("Throttled duplicate proxy connection attempt to %s within %.2fs", key, min_interval_seconds)
                return False
            self._recent_attempts[key] = now
            # Prune entries older than 60s
            if len(self._recent_attempts) > 200:
                self._recent_attempts = {k: v for k, v in self._recent_attempts.items() if now - v < 60.0}
            return True
