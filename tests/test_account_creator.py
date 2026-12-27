from __future__ import annotations

import pytest
from fbmarketsuite.automation.account_creator import (
    ACCOUNT_CREATOR,
    generate_random_profile,
    generate_strong_password,
)


def test_strong_password_generator():
    pwd = generate_strong_password(14)
    assert len(pwd) == 14
    assert any(c.isupper() for c in pwd)
    assert any(c.islower() for c in pwd)
    assert any(c.isdigit() for c in pwd)
    assert any(c in "!@#$%&*" for c in pwd)


def test_random_profile_us():
    p = generate_random_profile("US", "female")
    assert p["gender"] == "female"
    assert len(p["first_name"]) > 1
    assert len(p["last_name"]) > 1
    assert 1980 <= p["dob_year"] <= 2005
    assert 1 <= p["dob_month"] <= 12
    assert 1 <= p["dob_day"] <= 28
    assert len(p["password"]) >= 12
    assert p["locale"] == "US"


def test_random_profile_germany():
    p = generate_random_profile("DE", "male")
    assert p["gender"] == "male"
    assert len(p["first_name"]) > 1
    assert len(p["last_name"]) > 1
    assert p["locale"] == "DE"


def test_account_creator_state():
    state = ACCOUNT_CREATOR.get_state()
    assert "running" in state
    assert "step" in state
    assert "progress" in state
    assert "logs" in state
    assert "last_result" in state
    assert not state["running"]
