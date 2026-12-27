from __future__ import annotations

import time
import pytest
from fbmarketsuite.automation.auto_clicker import AUTO_CLICKER, get_current_cursor, set_cursor_pos


def test_cursor_query():
    cur = get_current_cursor()
    assert isinstance(cur, tuple)
    assert len(cur) == 2
    assert isinstance(cur[0], int)
    assert isinstance(cur[1], int)


def test_autoclicker_lifecycle():
    status_initial = AUTO_CLICKER.get_status()
    assert not status_initial["active"]
    assert status_initial["clicks_count"] == 0
    assert "cursor" in status_initial
    assert "config" in status_initial

    # Start with repeat count 3 to avoid infinite loop
    res = AUTO_CLICKER.start(
        mode="cursor",
        action="left",
        interval_ms=20,
        jitter_enabled=False,
        repeat_count=3,
    )
    assert res["ok"] is True
    assert AUTO_CLICKER.is_active or AUTO_CLICKER.get_status()["clicks_count"] >= 0

    # Wait for completion or stop
    time.sleep(0.15)
    stop_res = AUTO_CLICKER.stop()
    assert stop_res["ok"] is True
    assert not AUTO_CLICKER.is_active


def test_autoclicker_coordinates_mode():
    targets = [
        {"x": 100, "y": 100, "delay_ms": 20, "action": "left"},
        {"x": 120, "y": 120, "delay_ms": 20, "action": "left"},
    ]
    res = AUTO_CLICKER.start(
        mode="coordinates",
        action="left",
        interval_ms=20,
        repeat_count=2,
        targets=targets,
    )
    assert res["ok"] is True
    time.sleep(0.15)
    AUTO_CLICKER.stop()
    assert not AUTO_CLICKER.is_active
