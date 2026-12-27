"""Unit test suite for multi-candidate location failover, exact-first, and safe board skipping."""

import pytest
from unittest.mock import MagicMock, patch
from fbmarketsuite.automation.runner import MarketplaceAutomationRunner


def test_select_location_exact_location_accepted_first():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()
    matching_opt = MagicMock()

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=[field, matching_opt]), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=True):
        payload = {"location": "Dallas, TX", "locations": ["Dallas, TX", "Houston, TX"]}
        success = runner._select_location(page, "Dallas, TX", candidate_locations=payload["locations"], payload=payload)
        assert success is True
        assert payload["location"] == "Dallas, Texas"
        # First non-empty query typed must be normalized target with full state name
        non_empty = [c[0][0] for c in field.fill.call_args_list if c[0] and c[0][0]]
        assert non_empty[0] == "Dallas, Texas"


def test_select_location_fails_location1_clears_field_and_accepts_location2():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()
    matching_opt = MagicMock()

    calls_typed = []

    def mock_fill(text):
        calls_typed.append(text)
        return None

    field.fill.side_effect = mock_fill

    def mock_first_vis(locators):
        non_empty = [c for c in calls_typed if c]
        if non_empty and "Austin" in non_empty[-1]:
            # Austin is currently typed in field; return matching option
            return matching_opt
        # Otherwise, if field lookup
        if not non_empty:
            return field
        return None

    def mock_accepted(pg, fld, expected_city="", expected_state=""):
        if expected_city == "Austin":
            return True
        return False

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=mock_first_vis), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", side_effect=mock_accepted):

        payload = {
            "location": "UnmatchedCity, TX",
            "locations": ["UnmatchedCity, TX", "Austin, TX"]
        }
        success = runner._select_location(
            page,
            payload["location"],
            candidate_locations=payload["locations"],
            payload=payload
        )
        assert success is True
        # Verify payload was updated to Austin, Texas!
        assert payload["location"] == "Austin, Texas"
        # Verify Austin was attempted after UnmatchedCity failed
        assert any("Austin" in q for q in calls_typed)


def test_select_location_exhausts_all_and_never_forces_invalid():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=[field, None, None, None, None]), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=False):

        payload = {
            "location": "NonExistentCity1, TX",
            "locations": ["NonExistentCity1, TX", "NonExistentCity2, TX"]
        }
        success = runner._select_location(
            page,
            payload["location"],
            candidate_locations=payload["locations"],
            payload=payload
        )
        # Must fail cleanly and NOT apply any invalid location
        assert success is False
        # Last fill call must be "" (wiping the field clean)
        last_fill = field.fill.call_args_list[-1][0][0]
        assert last_fill == ""


def test_select_location_keyboard_rejection_clears_field_immediately():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()

    # Dropdown returns no clickable option, falling back to keyboard ArrowDown + Enter
    # But _wait_for_location_accepted returns False (wrong state suggestion)
    with patch.object(MarketplaceAutomationRunner, "_first_visible", return_value=field), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=False):

        payload = {"location": "Dallas, TX"}
        success = runner._select_location(page, "Dallas, TX", payload=payload)
        assert success is False
        # Field was wiped clean after failed keyboard selection
        last_fill = field.fill.call_args_list[-1][0][0]
        assert last_fill == ""


def test_extract_proxy_geo_hint():
    from fbmarketsuite.automation.runner import extract_proxy_geo_hint
    assert extract_proxy_geo_hint("residential.smartproxy.com:10001:user-region-US-st-tx:pass") == ("TX", "Texas")
    assert extract_proxy_geo_hint("tx.rotip.7vip.us.cc:20000:user:pass") == ("TX", "Texas")
    assert extract_proxy_geo_hint("http://user:pass@host:1080?state=FL") == ("FL", "Florida")
    assert extract_proxy_geo_hint("proxy-state-california:9999") == ("CA", "California")
    assert extract_proxy_geo_hint("") == ("", "")


def test_geo_proxy_alignment_prioritizes_proxy_state():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()
    matching_opt = MagicMock()

    # Mock an active request with proxy located in Florida (FL)
    mock_request = MagicMock()
    mock_request.account.proxy = "residential.7vip.us:1080:user-zone-custom-region-US-st-fl:secret"
    runner._current_request = mock_request

    calls_typed = []
    field.fill.side_effect = lambda text: calls_typed.append(text)

    def mock_first_vis(locators):
        non_empty = [c for c in calls_typed if c]
        if non_empty and "Orlando" in non_empty[-1]:
            return matching_opt
        if not non_empty:
            return field
        return None

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=mock_first_vis), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=True):
        payload = {
            "location": "Dallas, TX",
            "locations": ["Dallas, TX", "Orlando, FL"]
        }
        success = runner._select_location(page, "Dallas, TX", candidate_locations=payload["locations"], payload=payload)
        assert success is True
        # Verify Orlando, Florida was prioritized and accepted first due to FL proxy!
        assert payload["location"] == "Orlando, Florida"
        non_empty = [c for c in calls_typed if c]
        assert non_empty[0] == "Orlando, Florida"


def test_live_telemetry_reported_on_skip_and_switch():
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE2
    page = MagicMock()
    field = MagicMock()
    matching_opt = MagicMock()

    mock_request = MagicMock()
    status_messages = []
    mock_request.status_callback = lambda msg: status_messages.append(msg)
    mock_request.account.proxy = None
    runner._current_request = mock_request

    calls_typed = []
    field.fill.side_effect = lambda text: calls_typed.append(text)

    def mock_first_vis(locators):
        non_empty = [c for c in calls_typed if c]
        if non_empty and "Austin" in non_empty[-1]:
            return matching_opt
        if not non_empty:
            return field
        return None

    def mock_accepted(pg, fld, expected_city="", expected_state=""):
        return expected_city == "Austin"

    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=mock_first_vis), \
         patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", side_effect=mock_accepted):
        payload = {
            "location": "FailCity, TX",
            "locations": ["FailCity, TX", "Austin, TX"]
        }
        success = runner._select_location(page, payload["location"], candidate_locations=payload["locations"], payload=payload)
        assert success is True
        # Check telemetry messages
        assert any("Switched to board location 'Austin, Texas'" in m for m in status_messages)


def test_select_location_keyboard_acceptance_returns_true_without_clearing():
    """Keyboard ArrowDown+Enter acceptance must return True whether input_value is populated or empty."""
    for populated_value in ("Dallas, Texas", ""):
        runner = MarketplaceAutomationRunner()
        runner._current_phase = runner.PHASE2
        page = MagicMock()
        field = MagicMock()
        field.input_value.return_value = populated_value
        typed_values = []
        field.fill.side_effect = lambda text: typed_values.append(text)

        # Clicking option finds nothing -> triggers keyboard ArrowDown + Enter -> accepted
        def mock_first_vis(locators):
            if not typed_values:
                return field
            return None

        with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=mock_first_vis), \
             patch.object(MarketplaceAutomationRunner, "_wait_for_location_accepted", return_value=True):
            payload = {"location": "Dallas, TX"}
            success = runner._select_location(page, "Dallas, TX", payload=payload)

        assert success is True
        assert payload["location"] == "Dallas, Texas"
        assert payload["location_resolution_status"] == "VERIFIED"
        assert typed_values[-1] != "", "Accepted keyboard location must not be cleared after acceptance"


