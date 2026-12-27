"""Low-overhead, secret-free system telemetry for the Flutter dashboard."""

from __future__ import annotations

import csv
import ctypes
import os
import shutil
import subprocess
from fbmarketsuite.utils.silent_process import silent_run
import threading
import time
from pathlib import Path
from typing import Any


def _clamp_percent(value: float | int | None) -> float:
    try:
        return round(max(0.0, min(100.0, float(value or 0.0))), 1)
    except (TypeError, ValueError):
        return 0.0


class _FileTime(ctypes.Structure):
    _fields_ = [("low", ctypes.c_ulong), ("high", ctypes.c_ulong)]

    @property
    def value(self) -> int:
        return (int(self.high) << 32) | int(self.low)


class _MemoryStatus(ctypes.Structure):
    _fields_ = [
        ("length", ctypes.c_ulong),
        ("memory_load", ctypes.c_ulong),
        ("total_physical", ctypes.c_ulonglong),
        ("available_physical", ctypes.c_ulonglong),
        ("total_page_file", ctypes.c_ulonglong),
        ("available_page_file", ctypes.c_ulonglong),
        ("total_virtual", ctypes.c_ulonglong),
        ("available_virtual", ctypes.c_ulonglong),
        ("available_extended_virtual", ctypes.c_ulonglong),
    ]


class _ProcessMemoryCounters(ctypes.Structure):
    _fields_ = [
        ("cb", ctypes.c_ulong),
        ("page_fault_count", ctypes.c_ulong),
        ("peak_working_set_size", ctypes.c_size_t),
        ("working_set_size", ctypes.c_size_t),
        ("quota_peak_paged_pool_usage", ctypes.c_size_t),
        ("quota_paged_pool_usage", ctypes.c_size_t),
        ("quota_peak_non_paged_pool_usage", ctypes.c_size_t),
        ("quota_non_paged_pool_usage", ctypes.c_size_t),
        ("pagefile_usage", ctypes.c_size_t),
        ("peak_pagefile_usage", ctypes.c_size_t),
        ("private_usage", ctypes.c_size_t),
    ]


class SystemTelemetry:
    """Collects fast OS metrics synchronously and GPU data in the background."""

    _lock = threading.RLock()
    _last_cpu_times: tuple[int, int] | None = None
    _last_cpu_percent = 0.0
    _gpu_percent: float | None = None
    _gpu_sampled_at = 0.0
    _gpu_sampling = False
    _gpu_name = "Graphics adapter"
    _gpu_memory_bytes = 0
    _hardware_loaded = False

    @classmethod
    def _cpu_percent(cls) -> float:
        if os.name != "nt":
            return 0.0
        idle, kernel, user = _FileTime(), _FileTime(), _FileTime()
        try:
            if not ctypes.windll.kernel32.GetSystemTimes(
                ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user)
            ):
                return cls._last_cpu_percent
        except (AttributeError, OSError):
            return cls._last_cpu_percent
        current = (idle.value, kernel.value + user.value)
        with cls._lock:
            previous = cls._last_cpu_times
            cls._last_cpu_times = current
            if previous is None:
                return cls._last_cpu_percent
            idle_delta = max(0, current[0] - previous[0])
            total_delta = max(0, current[1] - previous[1])
            if total_delta:
                cls._last_cpu_percent = _clamp_percent(
                    100.0 * (total_delta - idle_delta) / total_delta
                )
            return cls._last_cpu_percent

    @staticmethod
    def _memory() -> tuple[int, int, float]:
        if os.name != "nt":
            return 0, 0, 0.0
        status = _MemoryStatus()
        status.length = ctypes.sizeof(status)
        try:
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                used = max(0, int(status.total_physical - status.available_physical))
                return used, int(status.total_physical), _clamp_percent(status.memory_load)
        except (AttributeError, OSError):
            pass
        return 0, 0, 0.0

    @staticmethod
    def _process_memory() -> int:
        if os.name != "nt":
            return 0
        counters = _ProcessMemoryCounters()
        counters.cb = ctypes.sizeof(counters)
        try:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
            psapi = ctypes.WinDLL("psapi", use_last_error=True)
            kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            psapi.GetProcessMemoryInfo.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(_ProcessMemoryCounters),
                ctypes.c_ulong,
            ]
            psapi.GetProcessMemoryInfo.restype = ctypes.c_int
            process = kernel32.GetCurrentProcess()
            if psapi.GetProcessMemoryInfo(
                process, ctypes.byref(counters), counters.cb
            ):
                return int(counters.working_set_size)
        except (AttributeError, OSError):
            pass
        return 0

    @classmethod
    def _load_hardware_names(cls) -> None:
        with cls._lock:
            if cls._hardware_loaded:
                return
            cls._hardware_loaded = True
        if os.name != "nt":
            return
        try:
            import winreg

            video_root = r"SYSTEM\CurrentControlSet\Control\Video"
            candidates: list[tuple[str, int]] = []
            with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, video_root) as root:
                for index in range(winreg.QueryInfoKey(root)[0]):
                    guid = winreg.EnumKey(root, index)
                    try:
                        with winreg.OpenKey(root, f"{guid}\\0000") as adapter:
                            name = ""
                            for key in ("HardwareInformation.AdapterString", "DriverDesc"):
                                try:
                                    raw_name = winreg.QueryValueEx(adapter, key)[0]
                                    if isinstance(raw_name, bytes):
                                        name = raw_name.decode(
                                            "utf-16-le", errors="ignore"
                                        ).split("\x00", 1)[0].strip()
                                    else:
                                        name = str(raw_name).strip()
                                except OSError:
                                    continue
                                if name:
                                    break
                            memory = 0
                            for key in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
                                try:
                                    memory = int(winreg.QueryValueEx(adapter, key)[0] or 0)
                                    if memory:
                                        break
                                except (OSError, TypeError, ValueError):
                                    continue
                            if name:
                                candidates.append((name, memory))
                    except OSError:
                        continue
            physical = [
                row for row in candidates
                if not any(word in row[0].casefold() for word in ("virtual", "parsec", "superdisplay", "remote"))
            ]
            if physical:
                name, memory = max(physical, key=lambda row: row[1])
                with cls._lock:
                    cls._gpu_name = name[:100]
                    cls._gpu_memory_bytes = max(0, memory)
        except (ImportError, OSError):
            return

    _gpu_temp: float | None = None
    _cpu_temp: float | None = None

    @classmethod
    def _sample_gpu(cls) -> None:
        try:
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            completed = silent_run(
                ["typeperf", r"\GPU Engine(*)\Utilization Percentage", "-sc", "1"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=5,
                check=False,
                creationflags=flags,
            )
            rows = list(csv.reader(line for line in completed.stdout.splitlines() if line.startswith('"')))
            percent: float | None = None
            if len(rows) >= 2 and len(rows[0]) == len(rows[-1]):
                headers, values = rows[0], rows[-1]
                selected = []
                for header, raw in zip(headers[1:], values[1:]):
                    if "engtype_3d" not in header.casefold():
                        continue
                    try:
                        selected.append(float(raw))
                    except ValueError:
                        continue
                if selected:
                    percent = _clamp_percent(sum(selected))
            
            # Best-effort GPU temperature via nvidia-smi if available
            gpu_temp: float | None = None
            try:
                nvsmi = silent_run(
                    ["nvidia-smi", "--query-gpu=temperature.gpu", "--format=csv,noheader,nounits"],
                    capture_output=True,
                    text=True,
                    timeout=3,
                    check=False,
                    creationflags=flags,
                )
                if nvsmi.returncode == 0 and nvsmi.stdout.strip():
                    val = float(nvsmi.stdout.strip().splitlines()[0].strip())
                    if 0 < val < 130:
                        gpu_temp = val
            except Exception:
                gpu_temp = None

            with cls._lock:
                cls._gpu_percent = percent
                cls._gpu_temp = gpu_temp
                cls._gpu_sampled_at = time.monotonic()
        except (OSError, subprocess.SubprocessError, ValueError):
            with cls._lock:
                cls._gpu_sampled_at = time.monotonic()
        finally:
            with cls._lock:
                cls._gpu_sampling = False

    @classmethod
    def _ensure_gpu_sample(cls) -> None:
        cls._load_hardware_names()
        with cls._lock:
            stale = time.monotonic() - cls._gpu_sampled_at >= 4.0
            if not stale or cls._gpu_sampling or os.name != "nt":
                return
            cls._gpu_sampling = True
        threading.Thread(
            target=cls._sample_gpu,
            name="flutter-gpu-telemetry",
            daemon=True,
        ).start()

    @classmethod
    def snapshot(cls) -> dict[str, Any]:
        cls._ensure_gpu_sample()
        ram_used, ram_total, ram_percent = cls._memory()
        try:
            disk = shutil.disk_usage(Path.home().anchor or Path.cwd().anchor)
            disk_used, disk_total = int(disk.used), int(disk.total)
            disk_percent = _clamp_percent(100.0 * disk_used / disk_total if disk_total else 0)
            available_storage = max(0, int(disk.free))
        except OSError:
            disk_used = disk_total = available_storage = 0
            disk_percent = 0.0
        with cls._lock:
            gpu_percent = cls._gpu_percent
            gpu_temp = cls._gpu_temp
            gpu_name = cls._gpu_name
            gpu_memory = cls._gpu_memory_bytes
            cpu_temp = cls._cpu_temp
        return {
            "cpuPercent": cls._cpu_percent(),
            "cpuTemp": cpu_temp,
            "cpuName": os.environ.get("PROCESSOR_IDENTIFIER", "Windows processor")[:120],
            "logicalProcessors": max(1, int(os.cpu_count() or 1)),
            "ramPercent": ram_percent,
            "ramUsedBytes": ram_used,
            "ramTotalBytes": ram_total,
            "diskPercent": disk_percent,
            "diskUsedBytes": disk_used,
            "diskTotalBytes": disk_total,
            "availableStorageBytes": available_storage,
            "processMemoryBytes": cls._process_memory(),
            "gpuAvailable": gpu_percent is not None,
            "gpuPercent": gpu_percent,
            "gpuTemp": gpu_temp,
            "gpuName": gpu_name,
            "gpuMemoryBytes": gpu_memory,
            "fanAvailable": False,
            "fanRpm": None,
            "fanStatus": "Hardware sensor access is not available",
            "backendStatus": "Connected",
            "browserRuntimeStatus": "Playwright Ready",
            "schedulerStatus": "Active",
            "sampledAt": time.time(),
        }
