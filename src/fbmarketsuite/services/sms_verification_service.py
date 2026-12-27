"""
SMS & OTP Verification Service

Provides automated number acquisition and real-time OTP retrieval for
resolving Facebook security checkpoints and phone verification prompts.
Supports SMSOTPs (https://api.smsotps.com) and standard SMS-Activate protocols.
"""

from __future__ import annotations

import json
import logging
import re
import time
from typing import Any, Dict, Optional, Tuple
import urllib.error
import urllib.parse
import urllib.request

from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.utils.sanitizer import redact_sensitive_text

logger = logging.getLogger(__name__)


class SMSOTPsClient:
    """Client for SMSOTPs (https://api.smsotps.com) REST API."""

    BASE_URL = "https://api.smsotps.com/api"

    def __init__(self, api_key: str, timeout: int = 15):
        self.api_key = api_key.strip()
        self.timeout = timeout

    def _request(
        self, endpoint: str, method: str = "GET", payload: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        url = f"{self.BASE_URL}/{endpoint.lstrip('/')}"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "Lashary-MarketSuite/1.1",
        }
        data = json.dumps(payload).encode("utf-8") if payload and method in ("POST", "PUT") else None
        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return json.loads(raw)
        except urllib.error.HTTPError as e:
            err_body = e.read().decode("utf-8", errors="ignore")
            safe_err = redact_sensitive_text(err_body)[:300]
            logger.warning("[SMSOTPs] HTTP %d: %s", e.code, safe_err)
            try:
                parsed = json.loads(err_body)
                return parsed
            except Exception:
                return {"status": "error", "message": f"HTTP {e.code}: {e.reason}"}
        except Exception as e:
            safe_msg = redact_sensitive_text(str(e))
            logger.error("[SMSOTPs] Network error on %s: %s", endpoint, safe_msg)
            return {"status": "error", "message": safe_msg}

    def get_balance(self) -> Tuple[bool, float, str]:
        """Queries the current user account balance."""
        res = self._request("user/balance")
        if res.get("status") == "success" or "balance" in res:
            balance = float(res.get("balance", res.get("data", {}).get("balance", 0.0)))
            return True, balance, "OK"
        res_profile = self._request("profile")
        if res_profile.get("status") == "success" or "balance" in str(res_profile):
            bal = float(res_profile.get("data", {}).get("balance", res_profile.get("balance", 0.0)))
            return True, bal, "OK"
        msg = res.get("message", res.get("error", "Unable to fetch balance"))
        return False, 0.0, str(msg)

    def order_number(self, service: str = "fb", country: str = "US") -> Tuple[bool, Optional[str], Optional[str], str]:
        """
        Orders a temporary phone number.
        Returns (success, order_id, phone_number, message).
        """
        payload = {
            "service": service.lower(),
            "country": country.upper(),
        }
        res = self._request("number/order", method="POST", payload=payload)
        data = res.get("data", res)
        if res.get("status") == "success" or "number" in data:
            order_id = str(data.get("id", data.get("order_id", "")))
            phone_num = str(data.get("number", data.get("phone", "")))
            if phone_num:
                clean_phone = re.sub(r"[^\d+]", "", phone_num)
                return True, order_id, clean_phone, "Number allocated"
        msg = res.get("message", res.get("error", "Failed to order number from SMSOTPs"))
        return False, None, None, str(msg)

    def check_sms(self, order_id: str) -> Tuple[bool, Optional[str], str]:
        """
        Checks if an SMS has arrived for the given order ID.
        Returns (has_code, otp_code, raw_sms_or_status).
        """
        res = self._request(f"number/order/{order_id}")
        data = res.get("data", res)
        sms_text = str(data.get("sms", data.get("message", data.get("text", ""))))
        code = str(data.get("code", data.get("otp", "")))
        
        if code and code.strip():
            return True, code.strip(), sms_text

        if sms_text:
            extracted = SMSVerificationService.extract_otp_from_text(sms_text)
            if extracted:
                return True, extracted, sms_text

        status = str(data.get("status", "WAITING"))
        return False, None, status

    def cancel_order(self, order_id: str) -> Tuple[bool, str]:
        """Cancels an order and releases number to trigger balance refund."""
        res = self._request("number/cancel", method="POST", payload={"id": order_id, "order_id": order_id})
        ok = res.get("status") in ("success", "ok") or bool(res.get("refunded", False))
        msg = res.get("message", "Cancelled" if ok else "Cancel failed")
        return ok, str(msg)

    def finish_order(self, order_id: str) -> Tuple[bool, str]:
        """Marks the activation finished after successful code verification."""
        res = self._request("number/finish", method="POST", payload={"id": order_id, "order_id": order_id})
        ok = res.get("status") in ("success", "ok")
        return ok, str(res.get("message", "Finished"))


class SMSActivateGenericClient:
    """Client for services implementing the standard SMS-Activate HTTP protocol."""

    def __init__(self, base_url: str, api_key: str, timeout: int = 15):
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key.strip()
        self.timeout = timeout

    def _get(self, params: Dict[str, str]) -> str:
        all_params = {"api_key": self.api_key}
        all_params.update(params)
        qs = urllib.parse.urlencode(all_params)
        url = f"{self.base_url}/stubs/handler_api.php?{qs}"
        req = urllib.request.Request(url, headers={"User-Agent": "Lashary-MarketSuite/1.1"})
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return resp.read().decode("utf-8").strip()

    def get_balance(self) -> Tuple[bool, float, str]:
        try:
            res = self._get({"action": "getBalance"})
            if res.startswith("ACCESS_BALANCE:"):
                val = float(res.split(":", 1)[1])
                return True, val, "OK"
            return False, 0.0, res
        except Exception as e:
            return False, 0.0, redact_sensitive_text(str(e))

    def order_number(self, service: str = "fb", country: str = "0") -> Tuple[bool, Optional[str], Optional[str], str]:
        try:
            res = self._get({"action": "getNumber", "service": service, "country": country})
            if res.startswith("ACCESS_NUMBER:"):
                parts = res.split(":")
                order_id = parts[1]
                phone = parts[2]
                return True, order_id, phone, "Number allocated"
            return False, None, None, res
        except Exception as e:
            return False, None, None, redact_sensitive_text(str(e))

    def check_sms(self, order_id: str) -> Tuple[bool, Optional[str], str]:
        try:
            res = self._get({"action": "getStatus", "id": order_id})
            if res.startswith("STATUS_OK:"):
                code = res.split(":", 1)[1].strip()
                return True, code, res
            return False, None, res
        except Exception as e:
            return False, None, redact_sensitive_text(str(e))

    def cancel_order(self, order_id: str) -> Tuple[bool, str]:
        try:
            res = self._get({"action": "setStatus", "status": "8", "id": order_id})
            return res == "ACCESS_CANCEL", res
        except Exception as e:
            return False, redact_sensitive_text(str(e))

    def finish_order(self, order_id: str) -> Tuple[bool, str]:
        try:
            res = self._get({"action": "setStatus", "status": "6", "id": order_id})
            return res == "ACCESS_ACTIVATION", res
        except Exception as e:
            return False, redact_sensitive_text(str(e))


class SMSVerificationService:
    """
    High-level verification engine that coordinates number acquisition,
    polling loops, and OTP extraction for Facebook accounts.
    """

    _instance: Optional[SMSVerificationService] = None

    @classmethod
    def get_instance(cls) -> SMSVerificationService:
        if cls._instance is None:
            cls._instance = SMSVerificationService()
        return cls._instance

    @staticmethod
    def extract_otp_from_text(text: str) -> Optional[str]:
        """
        Extracts a Facebook verification OTP code from incoming SMS text.
        Recognizes patterns like:
        - '123456 is your Facebook confirmation code'
        - 'FB-123456'
        - Standalone 5 to 8 digit numbers
        """
        if not text:
            return None
        fb_match = re.search(r"FB[- ]?(\d{5,8})", text, re.IGNORECASE)
        if fb_match:
            return fb_match.group(1)
        code_prefix = re.search(r"(\d{5,8})\s+(?:is\s+your|to\s+confirm|verification|code)", text, re.IGNORECASE)
        if code_prefix:
            return code_prefix.group(1)
        generic = re.findall(r"\b\d{5,8}\b", text)
        if generic:
            return generic[0]
        return None

    def get_client(self) -> Any:
        """Instantiates the appropriate client based on stored settings."""
        settings = SettingsStorage.load_settings()
        provider = settings.get("sms_provider", "smsotps").lower()
        api_key = SettingsStorage.get_sms_api_key() or ""

        if provider == "smsotps":
            return SMSOTPsClient(api_key=api_key)
        elif provider == "5sim":
            return SMSActivateGenericClient(base_url="https://5sim.net", api_key=api_key)
        elif provider == "daisysms":
            return SMSActivateGenericClient(base_url="https://daisysms.com", api_key=api_key)
        else:
            return SMSActivateGenericClient(base_url="https://api.sms-activate.org", api_key=api_key)

    def test_connection(self) -> Dict[str, Any]:
        """Tests connectivity and balance with the configured provider."""
        client = self.get_client()
        if not client.api_key:
            return {
                "success": False,
                "balance": 0.0,
                "message": "SMS API Key is not configured in Settings",
            }
        try:
            ok, balance, msg = client.get_balance()
            return {
                "success": ok,
                "balance": round(balance, 2) if ok else 0.0,
                "message": msg if not ok else f"Connected! Balance: ${balance:.2f} USD",
            }
        except Exception as e:
            return {"success": False, "balance": 0.0, "message": str(e)}

    def order_and_poll_otp(
        self,
        service: str = "fb",
        country: Optional[str] = None,
        timeout_seconds: Optional[int] = None,
        poll_interval_seconds: int = 3,
        on_phone_allocated: Optional[Any] = None,
    ) -> Tuple[bool, Optional[str], Optional[str], Optional[str], str]:
        """
        Orders a temporary phone number, calls on_phone_allocated callback,
        and polls until the OTP code is received or timeout is exceeded.
        
        Returns: (success, phone_number, otp_code, order_id, status_message)
        """
        settings = SettingsStorage.load_settings()
        effective_country = country or settings.get("sms_country", "US")
        effective_timeout = timeout_seconds or int(settings.get("sms_timeout_seconds", 120))
        client = self.get_client()

        if not client.api_key:
            return False, None, None, None, "SMS API key is not configured"

        ok, order_id, phone, order_msg = client.order_number(service=service, country=effective_country)
        if not ok or not order_id or not phone:
            return False, None, None, None, f"Failed to order number: {order_msg}"

        masked_phone = f"***{phone[-4:]}" if len(phone) >= 4 else "***"
        logger.info("[SMSVerification] Allocated number %s (Order #%s)", masked_phone, order_id)

        if on_phone_allocated and callable(on_phone_allocated):
            try:
                cb_ok = on_phone_allocated(phone)
                if cb_ok is False:
                    client.cancel_order(order_id)
                    return False, phone, None, order_id, "Form submission with number was aborted; refunded."
            except Exception as e:
                client.cancel_order(order_id)
                return False, phone, None, order_id, f"Error entering phone on Facebook: {e}"

        start_time = time.time()
        while time.time() - start_time < effective_timeout:
            time.sleep(poll_interval_seconds)
            has_sms, code, raw = client.check_sms(order_id)
            if has_sms and code:
                logger.info("[SMSVerification] Received OTP %s for order %s", code, order_id)
                client.finish_order(order_id)
                return True, phone, code, order_id, "OTP received successfully"

        logger.warning("[SMSVerification] Timed out waiting for OTP for %s. Cancelling for refund...", phone)
        client.cancel_order(order_id)
        return False, phone, None, order_id, f"Timed out after {effective_timeout}s without SMS; order cancelled for refund."
