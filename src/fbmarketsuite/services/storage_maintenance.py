"""Storage reporting and conservative cleanup for disposable app files."""

from __future__ import annotations

import os
import time
from dataclasses import dataclass
from pathlib import Path

from fbmarketsuite.constants import get_user_data_dir


@dataclass(frozen=True)
class StorageReport:
    total_bytes: int
    profiles_bytes: int
    evidence_bytes: int
    logs_bytes: int
    temporary_bytes: int
    temporary_files: int

    @staticmethod
    def display_size(value: int) -> str:
        if value >= 1024 ** 3:
            return f"{value / (1024 ** 3):.1f} GB"
        if value >= 1024 ** 2:
            return f"{value / (1024 ** 2):.1f} MB"
        return f"{value / 1024:.1f} KB"


class StorageMaintenance:
    """Only removes files that the app can safely recreate."""

    CACHE_NAMES = {"Cache", "Code Cache", "GPUCache", "DawnCache", "GrShaderCache"}

    @classmethod
    def _size(cls, path: Path) -> int:
        if not path.exists():
            return 0
        if path.is_file():
            try:
                return path.stat().st_size
            except OSError:
                return 0
        total = 0
        stack = [os.fspath(path)]
        while stack:
            current = stack.pop()
            try:
                with os.scandir(current) as entries:
                    for entry in entries:
                        try:
                            if entry.is_file(follow_symlinks=False):
                                total += entry.stat(follow_symlinks=False).st_size
                            elif entry.is_dir(follow_symlinks=False):
                                stack.append(entry.path)
                        except OSError:
                            pass
            except OSError:
                pass
        return total

    @classmethod
    def report(cls) -> StorageReport:
        root = get_user_data_dir()
        if not root.exists():
            return StorageReport(
                total_bytes=0,
                profiles_bytes=0,
                evidence_bytes=0,
                logs_bytes=0,
                temporary_bytes=0,
                temporary_files=0,
            )

        total_bytes = 0
        profiles_bytes = 0
        evidence_bytes = 0
        logs_bytes = 0
        temporary_bytes = 0
        temporary_files = 0

        try:
            with os.scandir(root) as entries:
                for entry in entries:
                    try:
                        is_tmp = entry.name.startswith("tmp") and entry.name.endswith(".tmp")
                        if entry.is_file(follow_symlinks=False):
                            size = entry.stat(follow_symlinks=False).st_size
                            total_bytes += size
                            if is_tmp:
                                temporary_bytes += size
                                temporary_files += 1
                        elif entry.is_dir(follow_symlinks=False):
                            sub_bytes = cls._size(Path(entry.path))
                            total_bytes += sub_bytes
                            if entry.name == "profiles":
                                profiles_bytes = sub_bytes
                            elif entry.name == "automation_evidence":
                                evidence_bytes = sub_bytes
                            elif entry.name == "logs":
                                logs_bytes = sub_bytes
                            if is_tmp:
                                temporary_bytes += sub_bytes
                                temporary_files += 1
                    except OSError:
                        pass
        except OSError:
            pass

        return StorageReport(
            total_bytes=total_bytes,
            profiles_bytes=profiles_bytes,
            evidence_bytes=evidence_bytes,
            logs_bytes=logs_bytes,
            temporary_bytes=temporary_bytes,
            temporary_files=temporary_files,
        )

    @classmethod
    def cleanup_stale_temporary_files(cls, older_than_hours: int = 24) -> tuple[int, int]:
        """Remove abandoned atomic-write files, never saved JSON or profiles."""
        cutoff = time.time() - max(1, older_than_hours) * 3600
        removed = freed = 0
        for path in get_user_data_dir().glob("tmp*.tmp"):
            try:
                if path.is_file() and path.stat().st_mtime < cutoff:
                    size = path.stat().st_size
                    path.unlink()
                    removed += 1
                    freed += size
            except OSError:
                pass
        return removed, freed

    @classmethod
    def clear_browser_caches(cls) -> tuple[int, int]:
        """Clear recreateable Chromium caches while preserving cookies and sessions."""
        profiles = get_user_data_dir() / "profiles"
        targets = [p for p in profiles.rglob("*") if p.is_dir() and p.name in cls.CACHE_NAMES]
        files = freed = 0
        for target in targets:
            for path in sorted(target.rglob("*"), reverse=True):
                try:
                    if path.is_file():
                        freed += path.stat().st_size
                        path.unlink()
                        files += 1
                    elif path.is_dir():
                        path.rmdir()
                except OSError:
                    pass
            try:
                target.rmdir()
            except OSError:
                pass
        return files, freed
