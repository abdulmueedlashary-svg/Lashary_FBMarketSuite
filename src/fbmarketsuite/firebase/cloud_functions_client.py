"""
Client Abstraction for Firebase Cloud Functions (`provisionUser` and `registerDevice`)
"""

import json
import urllib.request
import urllib.error
from typing import Dict, Any, Tuple, Optional
from fbmarketsuite.firebase.firebase_config import FirebaseConfig
from fbmarketsuite.licensing.device_service import DeviceService


class CloudFunctionsException(Exception):
    """Custom exception for Cloud Function execution errors."""
    def __init__(self, code: str, message: str):
        self.code = code
        self.message = message
        super().__init__(f"[{code}] {message}")


class CloudFunctionsClient:
    """Handles HTTPS Callable/REST execution for `provisionUser` and `registerDevice`."""

    def __init__(self, config: FirebaseConfig):
        self.config = config

    def _call_function(self, function_name: str, payload: Dict[str, Any], id_token: str) -> Dict[str, Any]:
        """Internal helper to execute HTTPS callable Cloud Function."""
        url = f"https://us-central1-{self.config.project_id}.cloudfunctions.net/{function_name}"
        data_bytes = json.dumps({"data": payload}).encode("utf-8")
        
        req = urllib.request.Request(
            url,
            data=data_bytes,
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {id_token}"
            },
            method="POST"
        )
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                body = resp.read().decode("utf-8")
                res_data = json.loads(body)
                return res_data.get("result", res_data)
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8")
            try:
                err_json = json.loads(body)
                error_info = err_json.get("error", {})
                code = error_info.get("status", str(e.code))
                msg = error_info.get("message", str(e))
                raise CloudFunctionsException(code, msg)
            except Exception:
                raise CloudFunctionsException(str(e.code), f"HTTP Error {e.code}: {e.reason}")
        except CloudFunctionsException:
            raise
        except Exception as e:
            raise CloudFunctionsException("NETWORK_ERROR", f"Network error calling {function_name}: {str(e)}")

    def provision_user(self, id_token: str, display_name: str) -> Tuple[bool, str]:
        """Calls provisionUser Cloud Function to initialize pending user profile."""
        if self.config.is_mock:
            return True, "Profile provisioned (Mock Dev Mode)."

        try:
            res = self._call_function("provisionUser", {"displayName": display_name}, id_token)
            msg = res.get("message", "User provisioned successfully.")
            return True, msg
        except CloudFunctionsException as e:
            return False, e.message
        except Exception as e:
            return False, str(e)

    def register_device(self, id_token: str, device_info: Optional[Dict[str, str]] = None) -> Tuple[bool, str, str]:
        """
        Calls registerDevice Cloud Function to transactionally register/update device seat.
        
        Returns:
            (success: bool, code/status: str, message: str)
        """
        info = device_info or DeviceService.get_device_info()
        dev_id = info.get("device_id", "")
        dev_name = info.get("device_name", "Windows Workstation")
        os_ver = info.get("os_version", "Windows")

        if self.config.is_mock:
            return True, "SUCCESS", f"Device {dev_id} registered (Mock Dev Mode)."

        payload = {
            "deviceId": dev_id,
            "deviceName": dev_name,
            "osVersion": os_ver
        }

        try:
            res = self._call_function("registerDevice", payload, id_token)
            msg = res.get("message", "Device registered successfully.")
            return True, "SUCCESS", msg
        except CloudFunctionsException as e:
            if e.code == "RESOURCE_EXHAUSTED" or "limit reached" in e.message.lower():
                return False, "SEAT_LIMIT_REACHED", e.message
            elif e.code == "PERMISSION_DENIED":
                if "expired" in e.message.lower():
                    return False, "SUBSCRIPTION_EXPIRED", e.message
                return False, "ACCOUNT_INACTIVE", e.message
            return False, e.code, e.message
