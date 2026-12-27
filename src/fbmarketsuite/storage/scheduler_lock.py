"""Cross-process single-instance lock for Scheduler execution.

Ensures that if multiple instances of the backend or GUI are launched, only one
active instance acquires the schedule execution lock. Standby instances safely
skip execution ticks without interfering with the primary instance.
"""

from __future__ import annotations

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def _is_process_alive(pid: int) -> bool:
    """Checks if a process with given PID is currently alive on Windows/POSIX."""
    if pid <= 0:
        return False
    if os.name == "nt":
        import ctypes
        PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
        SYNCHRONIZE = 0x00100000
        handle = ctypes.windll.kernel32.OpenProcess(
            PROCESS_QUERY_LIMITED_INFORMATION | SYNCHRONIZE, False, pid
        )
        if handle:
            ctypes.windll.kernel32.CloseHandle(handle)
            return True
        return False
    else:
        try:
            os.kill(pid, 0)
            return True
        except OSError:
            return False


class SchedulerProcessLock:
    """Inter-process lock backed by a lockfile and OS file locking."""

    default_lock_dir: Path | None = None

    def __init__(self, lock_dir: Path | None = None) -> None:
        if lock_dir is None:
            if SchedulerProcessLock.default_lock_dir is not None:
                lock_dir = SchedulerProcessLock.default_lock_dir
            else:
                from fbmarketsuite.constants import get_user_data_dir
                lock_dir = get_user_data_dir() / "storage"
        self.lock_dir = Path(lock_dir)
        self.lock_file_path = self.lock_dir / ".scheduler_process.lock"
        self._file_handle: Any = None
        self._is_locked = False

    @property
    def is_locked(self) -> bool:
        return self._is_locked

    def acquire(self) -> bool:
        """Attempts to acquire the lock non-blockingly. Returns True if acquired."""
        if self._is_locked:
            return True

        self.lock_dir.mkdir(parents=True, exist_ok=True)

        # Check if existing lock file belongs to a dead process
        if self.lock_file_path.is_file():
            try:
                content = self.lock_file_path.read_text(encoding="utf-8")
                data = json.loads(content)
                owner_pid = int(data.get("pid", 0))
                if owner_pid > 0 and not _is_process_alive(owner_pid):
                    logger.info(f"Removing stale scheduler lock from defunct PID {owner_pid}")
                    try:
                        self.lock_file_path.unlink(missing_ok=True)
                    except OSError:
                        pass
            except Exception:
                pass

        try:
            self._file_handle = open(self.lock_file_path, "a+b")
            if os.name == "nt":
                import msvcrt
                try:
                    self._file_handle.seek(0)
                    msvcrt.locking(self._file_handle.fileno(), msvcrt.LK_NBLCK, 1)
                except (OSError, IOError):
                    self._file_handle.close()
                    self._file_handle = None
                    self._is_locked = False
                    return False
            else:
                import fcntl
                try:
                    fcntl.flock(self._file_handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                except (OSError, IOError):
                    self._file_handle.close()
                    self._file_handle = None
                    self._is_locked = False
                    return False

            # Lock acquired! Record our metadata
            self._file_handle.seek(0)
            self._file_handle.truncate(0)
            payload = json.dumps({
                "pid": os.getpid(),
                "timestamp": time.time(),
                "started_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
            }).encode("utf-8")
            self._file_handle.write(payload)
            self._file_handle.flush()
            self._is_locked = True
            logger.info(f"SchedulerProcessLock acquired by PID {os.getpid()}")
            return True
        except Exception as exc:
            logger.warning(f"Could not acquire SchedulerProcessLock: {exc}")
            if self._file_handle:
                try:
                    self._file_handle.close()
                except Exception:
                    pass
                self._file_handle = None
            self._is_locked = False
            return False

    def release(self) -> None:
        """Releases the cross-process lock."""
        if not self._is_locked or not self._file_handle:
            self._is_locked = False
            return

        try:
            if os.name == "nt":
                import msvcrt
                try:
                    self._file_handle.seek(0)
                    msvcrt.locking(self._file_handle.fileno(), msvcrt.LK_UNLCK, 1)
                except Exception:
                    pass
            else:
                import fcntl
                try:
                    fcntl.flock(self._file_handle.fileno(), fcntl.LOCK_UN)
                except Exception:
                    pass

            self._file_handle.close()
        except Exception as exc:
            logger.warning(f"Error releasing SchedulerProcessLock: {exc}")
        finally:
            self._file_handle = None
            self._is_locked = False
            try:
                self.lock_file_path.unlink(missing_ok=True)
            except Exception:
                pass
            logger.info("SchedulerProcessLock released.")
