"""Native Windows Auto Clicker Engine for Lashary FBMarketSuite.

Zero external dependencies - uses native Windows ctypes user32 APIs.
Supports:
- Modes: 'cursor' (current mouse position) or 'coordinates' (targeted coordinates list)
- Actions: 'left', 'double', 'right', 'middle'
- High-precision interval with anti-detection human delay & pixel jitter
- Thread-safe start, stop, toggle, status and coordinate grabber
"""

from __future__ import annotations

import ctypes
from ctypes import wintypes
import logging
import random
import threading
import time
from typing import Any, List, Optional, Tuple

logger = logging.getLogger("fbmarketsuite.automation.auto_clicker")

# Windows user32 mouse flags
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_RIGHTDOWN = 0x0008
MOUSEEVENTF_RIGHTUP = 0x0010
MOUSEEVENTF_MIDDLEDOWN = 0x0020
MOUSEEVENTF_MIDDLEUP = 0x0040


class _POINT(ctypes.Structure):
    _fields_ = [("x", wintypes.LONG), ("y", wintypes.LONG)]


def get_current_cursor() -> Tuple[int, int]:
    """Get the current screen coordinate of the mouse pointer."""
    try:
        pt = _POINT()
        if ctypes.windll.user32.GetCursorPos(ctypes.byref(pt)):
            return int(pt.x), int(pt.y)
    except Exception as exc:
        logger.debug("GetCursorPos failed: %s", exc)
    return (0, 0)


def set_cursor_pos(x: int, y: int) -> bool:
    """Move cursor to target screen coordinate."""
    try:
        return bool(ctypes.windll.user32.SetCursorPos(int(x), int(y)))
    except Exception as exc:
        logger.debug("SetCursorPos failed: %s", exc)
        return False

def smooth_mouse_move(start_x: int, start_y: int, end_x: int, end_y: int, steps: int = 12) -> None:
    """Move cursor between coordinates using human-like cubic bezier curvature."""
    if steps <= 1 or (start_x == end_x and start_y == end_y):
        set_cursor_pos(end_x, end_y)
        return

    ctrl_x = (start_x + end_x) / 2.0 + random.uniform(-12, 12)
    ctrl_y = (start_y + end_y) / 2.0 + random.uniform(-12, 12)

    for i in range(1, steps + 1):
        t = i / steps
        inv_t = 1.0 - t
        cur_x = int(inv_t * inv_t * start_x + 2 * inv_t * t * ctrl_x + t * t * end_x)
        cur_y = int(inv_t * inv_t * start_y + 2 * inv_t * t * ctrl_y + t * t * end_y)
        set_cursor_pos(cur_x, cur_y)
        time.sleep(random.uniform(0.003, 0.007))



def _send_mouse_action(action: str, x: Optional[int] = None, y: Optional[int] = None) -> None:
    """Execute a single or double mouse action via user32.mouse_event."""
    try:
        if x is not None and y is not None:
            set_cursor_pos(x, y)

        action_norm = action.strip().lower()

        if action_norm in ("left", "click"):
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.028))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

        elif action_norm in ("double", "double_click"):
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.025))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)
            time.sleep(random.uniform(0.040, 0.070))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.025))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

        elif action_norm in ("right", "right_click"):
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTDOWN, 0, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.028))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_RIGHTUP, 0, 0, 0, 0)

        elif action_norm in ("middle", "middle_click"):
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_MIDDLEDOWN, 0, 0, 0, 0)
            time.sleep(random.uniform(0.012, 0.028))
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_MIDDLEUP, 0, 0, 0, 0)

        else:
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTDOWN, 0, 0, 0, 0)
            time.sleep(0.015)
            ctypes.windll.user32.mouse_event(MOUSEEVENTF_LEFTUP, 0, 0, 0, 0)

    except Exception as exc:
        logger.error("Failed executing mouse action %s: %s", action, exc)


class AutoClickerEngine:
    """Thread-safe background clicker with humanized anti-detection jitter."""

    def __init__(self) -> None:
        self._lock = threading.RLock()
        self._thread: Optional[threading.Thread] = None
        self._stop_event = threading.Event()
        self._clicks_count: int = 0
        self._start_time: float = 0.0
        self._is_active: bool = False
        self._current_config: dict[str, Any] = {
            "mode": "cursor",
            "action": "left",
            "interval_ms": 100,
            "jitter_enabled": True,
            "jitter_percent": 15,
            "pixel_jitter_px": 2,
            "repeat_count": 0,
            "targets": [],
        }

    @property
    def is_active(self) -> bool:
        with self._lock:
            return self._is_active

    def get_status(self) -> dict[str, Any]:
        with self._lock:
            cur_x, cur_y = get_current_cursor()
            elapsed = time.time() - self._start_time if self._is_active else 0.0
            return {
                "active": self._is_active,
                "clicks_count": self._clicks_count,
                "elapsed_seconds": round(elapsed, 1),
                "cursor": {"x": cur_x, "y": cur_y},
                "config": dict(self._current_config),
            }

    def start(
        self,
        mode: str = "cursor",
        action: str = "left",
        interval_ms: int = 100,
        jitter_enabled: bool = True,
        jitter_percent: int = 15,
        pixel_jitter_px: int = 2,
        repeat_count: int = 0,
        targets: Optional[List[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        """Start the auto-clicker loop in background thread."""
        with self._lock:
            if self._is_active:
                return {"ok": False, "message": "Auto Clicker is already running.", "status": self.get_status()}

            self._current_config = {
                "mode": mode.lower(),
                "action": action.lower(),
                "interval_ms": max(10, int(interval_ms)),
                "jitter_enabled": bool(jitter_enabled),
                "jitter_percent": max(0, min(50, int(jitter_percent))),
                "pixel_jitter_px": max(0, min(10, int(pixel_jitter_px))),
                "repeat_count": max(0, int(repeat_count)),
                "targets": list(targets or []),
            }

            self._stop_event.clear()
            self._clicks_count = 0
            self._start_time = time.time()
            self._is_active = True

            self._thread = threading.Thread(
                target=self._run_loop,
                name="LasharyAutoClicker",
                daemon=True,
            )
            self._thread.start()
            logger.info("Auto Clicker started in mode '%s' (interval=%dms)", mode, interval_ms)
            return {"ok": True, "message": "Auto Clicker started.", "status": self.get_status()}

    def stop(self) -> dict[str, Any]:
        """Signal clicker thread to stop immediately."""
        with self._lock:
            if not self._is_active:
                return {"ok": True, "message": "Auto Clicker is not running.", "status": self.get_status()}

            self._stop_event.set()
            self._is_active = False

        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)

        logger.info("Auto Clicker stopped. Total clicks: %d", self._clicks_count)
        return {"ok": True, "message": "Auto Clicker stopped.", "status": self.get_status()}

    def toggle(self, **kwargs: Any) -> dict[str, Any]:
        """Toggle active state on or off."""
        if self.is_active:
            return self.stop()
        return self.start(**kwargs)

    def _run_loop(self) -> None:
        cfg = self._current_config
        mode = cfg["mode"]
        default_action = cfg["action"]
        base_interval_sec = cfg["interval_ms"] / 1000.0
        jitter_on = cfg["jitter_enabled"]
        jitter_pct = cfg["jitter_percent"] / 100.0
        pixel_jitter = cfg["pixel_jitter_px"]
        max_repeats = cfg["repeat_count"]
        targets = cfg["targets"]

        clicks = 0

        try:
            while not self._stop_event.is_set():
                if max_repeats > 0 and clicks >= max_repeats:
                    logger.info("Auto Clicker reached target repeat count: %d", max_repeats)
                    break

                if mode == "coordinates" and targets:
                    for target in targets:
                        if self._stop_event.is_set():
                            break
                        tx = int(target.get("x", 0))
                        ty = int(target.get("y", 0))
                        t_action = target.get("action", default_action)
                        t_delay = target.get("delay_ms", cfg["interval_ms"]) / 1000.0

                        if jitter_on and pixel_jitter > 0:
                            tx += random.randint(-pixel_jitter, pixel_jitter)
                            ty += random.randint(-pixel_jitter, pixel_jitter)

                        cx, cy = get_current_cursor()
                        if cx != tx or cy != ty:
                            smooth_mouse_move(cx, cy, tx, ty, steps=10)

                        _send_mouse_action(t_action, tx, ty)
                        clicks += 1
                        with self._lock:
                            self._clicks_count = clicks

                        actual_delay = t_delay
                        if jitter_on and jitter_pct > 0:
                            variation = t_delay * random.uniform(-jitter_pct, jitter_pct)
                            actual_delay = max(0.005, t_delay + variation)

                        self._sleep_interruptible(actual_delay)
                else:
                    tx, ty = None, None
                    if jitter_on and pixel_jitter > 0:
                        cx, cy = get_current_cursor()
                        tx = cx + random.randint(-pixel_jitter, pixel_jitter)
                        ty = cy + random.randint(-pixel_jitter, pixel_jitter)

                    _send_mouse_action(default_action, tx, ty)
                    clicks += 1
                    with self._lock:
                        self._clicks_count = clicks

                    actual_delay = base_interval_sec
                    if jitter_on and jitter_pct > 0:
                        variation = base_interval_sec * random.uniform(-jitter_pct, jitter_pct)
                        actual_delay = max(0.005, base_interval_sec + variation)

                    self._sleep_interruptible(actual_delay)

        except Exception as exc:
            logger.error("Auto Clicker loop crashed: %s", exc, exc_info=True)
        finally:
            with self._lock:
                self._is_active = False
            logger.debug("Auto Clicker thread terminated.")

    def _sleep_interruptible(self, duration_sec: float) -> None:
        end_time = time.perf_counter() + duration_sec
        while not self._stop_event.is_set():
            remaining = end_time - time.perf_counter()
            if remaining <= 0:
                break
            time.sleep(min(0.01, remaining))


# Global singleton instance
AUTO_CLICKER = AutoClickerEngine()
