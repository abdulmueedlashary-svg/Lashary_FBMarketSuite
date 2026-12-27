"""
Privacy-Conscious Device Identification & Seat Limit Enforcement Service
"""

import hashlib
import os
import platform
import subprocess
import uuid
from typing import Any, Dict, List, Optional, Tuple


class DeviceService:
    """Generates privacy-preserving machine hashes and validates seat limits."""

    NAMESPACE = "com.lashary.fbmarketsuite.device.v1"
    _cached_raw_uuid: Optional[str] = None

    @classmethod
    def get_raw_system_uuid(cls) -> str:
        """Retrieves system UUID using platform commands (Windows WMI/CIM/Reg or fallback)."""
        if cls._cached_raw_uuid and not os.environ.get("PYTEST_CURRENT_TEST"):
            return cls._cached_raw_uuid
        if platform.system() == "Windows":
            # 1. Try standard native winreg on Cryptography MachineGuid (Instant in-process C Win32 API, 0 console windows)
            try:
                import winreg
                key = winreg.OpenKey(
                    winreg.HKEY_LOCAL_MACHINE,
                    r"SOFTWARE\Microsoft\Cryptography",
                    0,
                    winreg.KEY_READ | winreg.KEY_WOW64_64KEY,
                )
                guid, _ = winreg.QueryValueEx(key, "MachineGuid")
                winreg.CloseKey(key)
                if guid and len(str(guid).strip()) > 8:
                    res = str(guid).strip()
                    cls._cached_raw_uuid = res
                    return res
            except Exception:
                pass

            # Setup silent startup info & creation flags for fallback subprocesses
            no_window = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)
            startup_info = subprocess.STARTUPINFO()
            startup_info.dwFlags |= getattr(subprocess, "STARTF_USESHOWWINDOW", 0x00000001)
            startup_info.wShowWindow = getattr(subprocess, "SW_HIDE", 0)

            # 2. Try reg query on Cryptography MachineGuid (silent, no window)
            try:
                output = subprocess.check_output(
                    'reg query "HKLM\\SOFTWARE\\Microsoft\\Cryptography" /v MachineGuid',
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=4,
                    creationflags=no_window,
                    startupinfo=startup_info,
                )
                for line in output.splitlines():
                    if "MachineGuid" in line:
                        parts = line.strip().split()
                        if len(parts) >= 3:
                            return parts[-1]
            except Exception:
                pass

            # 3. Try PowerShell Get-CimInstance on MachineGuid
            try:
                ps_guid = subprocess.check_output(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", "(Get-ItemProperty 'HKLM:\\SOFTWARE\\Microsoft\\Cryptography').MachineGuid"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=4,
                    creationflags=no_window,
                    startupinfo=startup_info,
                ).strip()
                if ps_guid and len(ps_guid) > 8:
                    return ps_guid
            except Exception:
                pass

            # 4. Try PowerShell Get-CimInstance on Win32_ComputerSystemProduct (Motherboard UUID)
            try:
                output = subprocess.check_output(
                    ["powershell", "-NoProfile", "-NonInteractive", "-Command", "(Get-CimInstance -ClassName Win32_ComputerSystemProduct).UUID"],
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=4,
                    creationflags=no_window,
                    startupinfo=startup_info,
                ).strip()
                if output and "ffffffff" not in output.lower() and "none" not in output.lower() and len(output) > 8:
                    return output
            except Exception:
                pass

            # 5. Try wmic csproduct get uuid (silent, no window)
            try:
                output = subprocess.check_output(
                    "wmic csproduct get uuid",
                    stderr=subprocess.DEVNULL,
                    text=True,
                    timeout=4,
                    creationflags=no_window,
                    startupinfo=startup_info,
                )
                lines = [line.strip() for line in output.splitlines() if line.strip()]
                if len(lines) >= 2 and lines[1] and "ffffffff" not in lines[1].lower() and "none" not in lines[1].lower():
                    return lines[1]
            except Exception:
                pass

        # Fallback to node uuid
        return str(uuid.getnode())

    @classmethod
    def generate_device_id(cls) -> str:
        """
        Generates a privacy-conscious device identifier bound cryptographically to this physical PC.
        Derives a one-way SHA-256 hash from live raw machine UUID and application namespace.
        Output format: LFM-<16-HEX-CHARACTERS>
        
        ANTI-SPOOFING ENFORCEMENT:
        Never blindly trusts cached device.json. Validates that cached ID matches the
        actual live hardware hash of the executing system. Prevents copying device.json across PCs.
        """
        raw_uuid = cls.get_raw_system_uuid()
        combined = f"{cls.NAMESPACE}:{raw_uuid}".encode("utf-8")
        hash_digest = hashlib.sha256(combined).hexdigest().upper()
        live_device_id = f"LFM-{hash_digest[:16]}"
        hw_hash = hashlib.sha256(raw_uuid.encode("utf-8")).hexdigest()

        try:
            from fbmarketsuite.constants import get_user_data_dir
            import json
            cache_file = get_user_data_dir() / "device.json"
            if cache_file.is_file():
                try:
                    data = json.loads(cache_file.read_text(encoding="utf-8"))
                    cached_id = str(data.get("device_id") or "").strip()
                    cached_hw = str(data.get("hw_fingerprint") or "").strip()
                    # Only accept cache if it matches the genuine live hardware fingerprint
                    if cached_id == live_device_id and (not cached_hw or cached_hw == hw_hash):
                        return live_device_id
                except Exception:
                    pass
        except Exception:
            cache_file = None

        if cache_file is not None:
            try:
                cache_file.parent.mkdir(parents=True, exist_ok=True)
                import json
                cache_file.write_text(
                    json.dumps({
                        "device_id": live_device_id,
                        "hw_fingerprint": hw_hash,
                        "verified": True
                    }, indent=2),
                    encoding="utf-8"
                )
            except Exception:
                pass

        return live_device_id

    _cached_device_info: Optional[Dict[str, str]] = None

    @classmethod
    def get_device_info(cls) -> Dict[str, str]:
        """Returns privacy-conscious telemetry info for seat registration display (no OS username)."""
        if cls._cached_device_info is not None:
            return cls._cached_device_info

        device_id = cls.generate_device_id()
        os_version = f"{platform.system()} {platform.release()} ({platform.machine()})"
        device_name = f"{platform.system()} Workstation"
        
        info = {
            "device_id": device_id,
            "short_device_id": device_id[:12],
            "device_name": device_name,
            "os_version": os_version,
            "architecture": platform.machine()
        }
        cls._cached_device_info = info
        return info

    @classmethod
    def validate_seat_availability(
        cls,
        registered_devices: Any,
        seat_limit: int,
        current_device_id: str
    ) -> Tuple[bool, str]:
        """
        Validates if current device is registered or if a new seat is available.
        Supports both list of device dicts and list of device ID strings.
        
        Returns:
            (is_allowed: bool, reason: str)
        """
        if not registered_devices:
            dev_list = []
        elif isinstance(registered_devices, list):
            dev_list = registered_devices
        else:
            dev_list = [registered_devices]

        # Extract normalized device ID strings
        normalized_ids = []
        for dev in dev_list:
            if isinstance(dev, dict):
                dev_id = dev.get("deviceId") or dev.get("device_id") or ""
            else:
                dev_id = str(dev or "").strip()
            if dev_id and dev_id != "ADD_DEVICE_ID_HERE" and dev_id not in normalized_ids:
                normalized_ids.append(dev_id)

        # Check if already registered
        if current_device_id in normalized_ids:
            return True, "Device registered."

        if seat_limit <= 0:
            return False, "Account pending activation. Seat limit is 0."

        current_count = len(normalized_ids)
        if current_count < seat_limit:
            return True, f"Seat available ({current_count + 1}/{seat_limit})."

        return False, (
            f"Seat limit reached ({current_count}/{seat_limit}). "
            "Please upgrade your plan or request device seat reset from support."
        )
