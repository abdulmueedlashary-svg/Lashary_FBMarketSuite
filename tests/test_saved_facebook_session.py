from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

from fbmarketsuite.automation.registry import AutomationDefinition
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.storage_maintenance import StorageMaintenance


class FakePage:
    def __init__(self, url="about:blank"):
        self.url = url
        self.timeout = 0

    def set_default_timeout(self, value):
        self.timeout = value


class FakeContext:
    def __init__(self, cookies=None):
        self.pages = [FakePage()]
        self._cookies = list(cookies or [])
        self.added = []
        self.events = []

    def cookies(self, *_args):
        return list(self._cookies)

    def add_cookies(self, cookies):
        self.events.append("add_cookies")
        self.added.append(list(cookies))
        self._cookies.extend(cookies)


def request_for(account):
    definition = AutomationDefinition("session-test", "Session test", "open_only", "", "/marketplace/")
    return AutomationRequest(definition, account, "Default", {}, {})


def auth_cookies():
    return [
        {"name": "c_user", "value": "safe-test-id", "domain": ".facebook.com", "path": "/"},
        {"name": "xs", "value": "opaque-test-value", "domain": ".facebook.com", "path": "/"},
    ]


def test_existing_persistent_login_does_not_restore_or_request_manual_login():
    account = MarketplaceAccount(id="account-a", name="A", cookies_json="c_user=old; xs=old")
    context = FakeContext(auth_cookies())
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_safe_goto_with_retry"), patch.object(
        runner, "_authentication_state", return_value=runner.AUTHENTICATED
    ):
        _page, failure = runner._authenticated_page(context, request_for(account), "https://www.facebook.com/marketplace/")
    assert failure is None
    assert context.added == []


def test_valid_saved_cookies_restore_before_first_facebook_navigation():
    account = MarketplaceAccount(id="account-b", name="B", cookies_json="c_user=123; xs=valid")
    context = FakeContext()
    runner = MarketplaceAutomationRunner()

    def navigate(*_args, **_kwargs):
        context.events.append("navigate")

    with patch.object(runner, "_safe_goto_with_retry", side_effect=navigate), patch.object(
        runner, "_authentication_state", return_value=runner.AUTHENTICATED
    ):
        _page, failure = runner._authenticated_page(context, request_for(account), "https://www.facebook.com/marketplace/")
    assert failure is None
    assert context.events[:2] == ["add_cookies", "navigate"]
    assert len(context.added) == 1


def test_expired_saved_cookies_return_session_expired_without_login_loop():
    raw = '[{"name":"c_user","value":"123","domain":".facebook.com","expires":1},' \
          '{"name":"xs","value":"old","domain":".facebook.com","expires":1}]'
    account = MarketplaceAccount(id="account-c", name="C", cookies_json=raw)
    context = FakeContext()
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_safe_goto_with_retry") as navigate, patch.object(
        runner, "_authentication_state", return_value=runner.LOGIN_REQUIRED
    ):
        _page, failure = runner._authenticated_page(context, request_for(account), "https://www.facebook.com/marketplace/")
    assert failure.status == "session_expired"
    assert context.added == []
    assert navigate.call_count == 1


def test_wrong_profile_mapping_fails_safely():
    with TemporaryDirectory() as temporary:
        profile = Path(temporary) / "shared"
        first = MarketplaceAccount(id="owner-a", name="A", profile_dir=str(profile))
        second = MarketplaceAccount(id="owner-b", name="B", profile_dir=str(profile))
        BrowserProfileService.ensure_profile_dir(first)
        try:
            BrowserProfileService.ensure_profile_dir(second)
        except OSError as exc:
            assert "PROFILE_MAPPING_ERROR" in str(exc)
        else:
            raise AssertionError("A profile owned by another account was accepted")


def test_locked_profile_has_no_clean_profile_fallback():
    account = MarketplaceAccount(id="locked", name="Locked")
    with TemporaryDirectory() as temporary, patch.object(
        BrowserProfileService, "find_browser", return_value=("chrome", "C:/Chrome/chrome.exe")
    ), patch.object(
        BrowserProfileService, "ensure_profile_dir", return_value=Path(temporary)
    ), patch.object(
        BrowserProfileService, "_remembered_endpoint", return_value=""
    ), patch.object(
        BrowserProfileService, "_profile_in_use", return_value=True
    ), patch("fbmarketsuite.services.browser_profiles.QProcess.startDetached") as start:
        ok, endpoint, message = BrowserProfileService.launch_for_automation(account, "about:blank")
    assert not ok and not endpoint
    assert message.startswith("PROFILE_IN_USE")
    start.assert_not_called()


class SlowFacebookPage:
    def __init__(self):
        self.url = "https://www.facebook.com/marketplace/"
        self.step = 0

    def evaluate(self, _expression):
        return "loading" if self.step == 0 else "complete"

    def wait_for_timeout(self, _milliseconds):
        self.step += 1

    def locator(self, selector):
        page = self

        class Locator:
            def count(self):
                if 'input[name="email"]' in selector:
                    return 1 if page.step == 0 else 0
                return 0

            def nth(self, _index):
                return self

            def is_visible(self, timeout=0):
                return page.step == 0

        return Locator()


def test_slow_facebook_render_is_not_false_login_required():
    state = MarketplaceAutomationRunner._authentication_state(SlowFacebookPage(), timeout_seconds=1.5)
    assert state == MarketplaceAutomationRunner.AUTHENTICATED


def test_accounts_resolve_to_distinct_owned_profile_directories():
    with TemporaryDirectory() as temporary, patch(
        "fbmarketsuite.services.browser_profiles.get_profiles_dir", return_value=Path(temporary)
    ):
        first = MarketplaceAccount(id="account-a", name="A")
        second = MarketplaceAccount(id="account-b", name="B")
        first_path = BrowserProfileService.ensure_profile_dir(first)
        second_path = BrowserProfileService.ensure_profile_dir(second)
    assert first_path != second_path
    assert first_path.name == "account-a"
    assert second_path.name == "account-b"


def test_temporary_and_cache_cleanup_preserve_permanent_session_files():
    with TemporaryDirectory() as temporary, patch(
        "fbmarketsuite.services.storage_maintenance.get_user_data_dir", return_value=Path(temporary)
    ):
        profile = Path(temporary) / "profiles" / "account" / "Default" / "Network"
        profile.mkdir(parents=True)
        cookie_db = profile / "Cookies"
        cookie_db.write_bytes(b"persistent-session-test")
        cache = profile.parent / "Cache"
        cache.mkdir()
        (cache / "temporary.bin").write_bytes(b"cache")
        StorageMaintenance.clear_browser_caches()
        StorageMaintenance.cleanup_stale_temporary_files()
        assert cookie_db.read_bytes() == b"persistent-session-test"

