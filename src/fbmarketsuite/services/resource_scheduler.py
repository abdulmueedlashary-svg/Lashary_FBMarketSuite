"""Resource-aware concurrency limits for isolated browser automation."""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass


@dataclass(frozen=True)
class ResourcePlan:
    total_ram_gb: float
    available_ram_gb: float
    profile_slots: int
    review_tab_limit: int
    publish_slots: int = 1
    turbo_mode: bool = False


class ResourceScheduler:
    """Conservative and Turbo browser limits that keep Windows responsive.

    Listing preparation can use multiple profiles/tabs. Public publishing is
    intentionally serialized and is never scaled up as a function of RAM.
    When turbo_concurrency is enabled, lightweight Chrome flags and V8 limits
    permit 10+ concurrent drivers even on basic hardware.
    """

    PROFILE_RAM_MB = 1536
    RESERVED_RAM_MB = 4096

    LIGHTWEIGHT_PROFILE_RAM_MB = 512
    LIGHTWEIGHT_RESERVED_RAM_MB = 1536

    @staticmethod
    def memory_mb() -> tuple[int, int]:
        if platform.system() == "Windows":
            try:
                import ctypes

                class MemoryStatus(ctypes.Structure):
                    _fields_ = [
                        ("dwLength", ctypes.c_ulong),
                        ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong),
                        ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong),
                        ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong),
                        ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
                    ]

                status = MemoryStatus()
                status.dwLength = ctypes.sizeof(status)
                if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status)):
                    unit = 1024 * 1024
                    return int(status.ullTotalPhys / unit), int(status.ullAvailPhys / unit)
            except Exception:
                pass

        try:
            page_size = int(os.sysconf("SC_PAGE_SIZE"))
            total = int(os.sysconf("SC_PHYS_PAGES")) * page_size
            available = int(os.sysconf("SC_AVPHYS_PAGES")) * page_size
            unit = 1024 * 1024
            return int(total / unit), int(available / unit)
        except (AttributeError, OSError, ValueError):
            return 16 * 1024, 8 * 1024

    @classmethod
    def plan(
        cls,
        requested_profiles: int,
        memory: tuple[int, int] | None = None,
        turbo_concurrency: bool = False,
    ) -> ResourcePlan:
        total_mb, available_mb = memory or cls.memory_mb()
        total_gb = total_mb / 1024
        available_gb = available_mb / 1024

        if turbo_concurrency:
            # High-concurrency turbo mode for 10+ concurrent drivers
            tier_profiles = max(10, min(16, int(requested_profiles)))
            review_tabs = 25
            available_slots = max(1, (available_mb - cls.LIGHTWEIGHT_RESERVED_RAM_MB) // cls.LIGHTWEIGHT_PROFILE_RAM_MB)
            profile_slots = max(1, min(int(requested_profiles), tier_profiles, int(available_slots)))
            return ResourcePlan(
                total_ram_gb=round(total_gb, 1),
                available_ram_gb=round(available_gb, 1),
                profile_slots=profile_slots,
                review_tab_limit=review_tabs,
                publish_slots=1,
                turbo_mode=True,
            )

        if total_gb < 20:
            tier_profiles, review_tabs = 2, 10
        elif total_gb < 28:
            tier_profiles, review_tabs = 3, 15
        elif total_gb < 48:
            tier_profiles, review_tabs = 4, 20
        else:
            tier_profiles, review_tabs = 8, 20

        available_slots = max(1, (available_mb - cls.RESERVED_RAM_MB) // cls.PROFILE_RAM_MB)
        profile_slots = max(1, min(int(requested_profiles), tier_profiles, int(available_slots)))
        return ResourcePlan(
            total_ram_gb=round(total_gb, 1),
            available_ram_gb=round(available_gb, 1),
            profile_slots=profile_slots,
            review_tab_limit=review_tabs,
            publish_slots=1,
            turbo_mode=False,
        )
