import os
import time
from pathlib import Path
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QAbstractSpinBox, QApplication

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.storage_maintenance import StorageMaintenance
from fbmarketsuite.ui.core.account_manager_page import AccountDialog
from fbmarketsuite.ui.core.automation_workspace_page import AutomationWorkspacePage
from fbmarketsuite.ui.core.settings_page import SettingsPage
from fbmarketsuite.ui.core.support_center_dialog import SupportCenterDialog
from fbmarketsuite.ui.shell.main_shell import MainShell
from fbmarketsuite.models.user import UserProfile


def _app():
    return QApplication.instance() or QApplication([])


def test_cookie_parser_preserves_opaque_values_and_rejects_foreign_domains():
    cookies = BrowserProfileService.parse_cookies_payload(
        '[{"name":"xs","value":"35%3Aabc%3A2","domain":"facebook.com"},'
        '{"name":"bad","value":"x","domain":"example.com"}]'
    )
    assert cookies == [{"name": "xs", "value": "35%3Aabc%3A2", "domain": ".facebook.com", "path": "/"}]


def test_cookie_inspection_and_automatic_login_choice():
    ok, message, count, user_id = BrowserProfileService.inspect_cookies_payload("c_user=123; xs=abc")
    assert ok and count == 2 and user_id == "123" and "Ready" in message
    account = MarketplaceAccount(id="a", name="A", login_method="auto", cookies_json="c_user=123; xs=abc")
    assert BrowserProfileService.effective_login_method(account) == "cookies"
    account.cookies_json = None
    account.username = "person@example.com"
    account.password = "secret"
    assert BrowserProfileService.effective_login_method(account) == "credentials"


def test_storage_cleanup_only_removes_old_atomic_temp_files(tmp_path, monkeypatch):
    import fbmarketsuite.services.storage_maintenance as module
    monkeypatch.setattr(module, "get_user_data_dir", lambda: tmp_path)
    old = tmp_path / "tmp-old.tmp"
    saved = tmp_path / "accounts.json"
    recent = tmp_path / "tmp-new.tmp"
    old.write_text("old")
    saved.write_text("saved")
    recent.write_text("new")
    stale = time.time() - 48 * 3600
    os.utime(old, (stale, stale))
    removed, _freed = StorageMaintenance.cleanup_stale_temporary_files(24)
    assert removed == 1
    assert not old.exists()
    assert saved.exists() and recent.exists()


def test_overhauled_dialogs_build_and_use_safe_defaults():
    _app()
    account = AccountDialog()
    assert account.login_method.currentData() == "auto"
    assert account.group.isEditable()
    settings = SettingsPage()
    assert settings.tabs.count() == 5
    assert settings.tabs.tabText(2) == "Notifications"
    assert settings.batch_delay.minimum() == 0.5
    assert settings.batch_delay.maximum() == 2.0
    assert settings.batch_delay.buttonSymbols() == QAbstractSpinBox.NoButtons
    support = SupportCenterDialog(UserProfile("1", "user@example.com", "User"))
    assert support.minimumWidth() <= 620
    account.close(); settings.close(); support.close()


def test_main_shell_owns_the_support_drawer_used_by_contact_buttons():
    _app()
    shell = MainShell()
    assert shell.side_support is not None
    assert shell.side_support.parentWidget() is shell
    shell.close()


def test_publish_batches_use_one_complete_account_at_a_time():
    plan = SimpleNamespace(profile_slots=5)
    assert AutomationWorkspacePage._account_slots_for_mode("DRAFT_PUBLISH", plan) == 1
    assert AutomationWorkspacePage._account_slots_for_mode("AUTOMATIC", plan) == 1
    assert AutomationWorkspacePage._account_slots_for_mode("DRAFT_PUBLISH", plan, "batch") == 5
    assert AutomationWorkspacePage._account_slots_for_mode("AUTOMATIC", plan, "batch") == 5
    assert AutomationWorkspacePage._account_slots_for_mode("REVIEW", plan) == 5
