"""
Canonical Registered Device Seat Data Model (`users/{uid}/devices/{deviceId}`)
"""

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Dict, Any


@dataclass
class RegisteredDevice:
    """
    Represents an activated device seat document under `users/{uid}/devices/{deviceId}`.
    Device name represents computer hardware brand/type (e.g., "Windows Workstation"),
    never the OS username.
    """
    device_id: str
    device_name: str
    os_version: str
    registered_at: str
    last_seen_at: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "deviceId": self.device_id,
            "deviceName": self.device_name,
            "osVersion": self.os_version,
            "registeredAt": self.registered_at,
            "lastSeenAt": self.last_seen_at,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "RegisteredDevice":
        now_iso = datetime.now(timezone.utc).isoformat()
        return cls(
            device_id=data.get("deviceId") or data.get("device_id", ""),
            device_name=data.get("deviceName") or data.get("device_name", "Windows PC"),
            os_version=data.get("osVersion") or data.get("os_version", "Windows"),
            registered_at=data.get("registeredAt") or data.get("registered_at", now_iso),
            last_seen_at=data.get("lastSeenAt") or data.get("last_seen_at", now_iso),
        )
