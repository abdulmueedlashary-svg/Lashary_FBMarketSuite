import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock, patch

src_path = Path(__file__).resolve().parent.parent / "src"
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QMessageBox, QPushButton, QScrollArea, QSplitter

from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.models.user import UserProfile
from fbmarketsuite.models.plan import SubscriptionPlan
from fbmarketsuite.licensing.account_status import AccountStatus
from fbmarketsuite.main import build_self_test_report
from fbmarketsuite.automation.registry import AUTOMATIONS, SUPPORTED_WORKFLOWS, AutomationDefinition, validate_registry
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner
from fbmarketsuite.services.browser_profiles import BrowserProfileService
from fbmarketsuite.services.system_diagnostics import SystemDiagnostics
from fbmarketsuite.storage.account_storage import AccountStorage
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.workspace_storage import WorkspaceStorage
from fbmarketsuite.storage.settings_storage import SettingsStorage
from fbmarketsuite.storage.database import Database
from fbmarketsuite.ui.core.automation_workspace_page import (
    AUTOMATION_TYPES,
    AutomationReadinessDialog,
    AutomationWorkspacePage,
    BatchAccountsPanel,
)
from fbmarketsuite.ui.core.settings_page import SettingsPage
from fbmarketsuite.ui.core.engagement_page import EngagementPage
from fbmarketsuite.ui.core.scrape_data_page import ScrapeDataPage
from fbmarketsuite.ui.core.item_data_dialog import ItemDataDialog
from fbmarketsuite.ui.core.how_to_use_page import GUIDES, UI_TEXT, GuideScreenshot, HowToUsePage
from fbmarketsuite.ui.core.legal_dialogs import ABOUT_TEXT, PRIVACY_TEXT, LegalDialog
from fbmarketsuite.ui.core.support_center_dialog import SupportCenterDialog
from fbmarketsuite.ui.core.listing_page import ListingPage
from fbmarketsuite.ui.shell.main_shell import MainShell
from fbmarketsuite.ui.shell.app_router import AppRouter
from fbmarketsuite.ui.themes.theme_manager import ThemeManager, ThemeMode


def test_account_secrets_are_encrypted_at_rest():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        account = MarketplaceAccount(
            id="secure-account",
            name="Secure Profile",
            password="PlainSecret123",
            cookies_json='{"c_user":"123"}',
        )
        assert AccountStorage.save_accounts([account])
        raw = (Path(temp_dir) / "accounts.json").read_text(encoding="utf-8")
        assert "PlainSecret123" not in raw
        assert '\"c_user\":\"123\"' not in raw
        restored = AccountStorage.load_accounts()[0]
        assert restored.password == "PlainSecret123"
        assert restored.cookies_json == '{"c_user":"123"}'
        Database.reset()


def test_listing_draft_and_job_history_roundtrip():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        draft = WorkspaceStorage.save_draft("item", {"title": "Test item", "price": "5000"})
        job = WorkspaceStorage.add_job("item", "account-1", draft["id"], "Ready")
        assert WorkspaceStorage.load_drafts()[0]["payload"]["title"] == "Test item"
        assert WorkspaceStorage.load_jobs()[0]["draft_id"] == draft["id"]
        assert job["status"] == "ready"
        Database.reset()


def test_main_shell_contains_real_workspace_pages():
    app = QApplication.instance() or QApplication([])
    shell = MainShell()
    assert shell.stack.count() == 12
    assert "guide" in shell.pages
    assert set(shell.pages) == {
        "dashboard", "accounts", "item", "vehicle", "property", "engagement", "scrape", "auto_reply", "tools", "jobs", "settings", "guide"
    }
    shell.show_page("vehicle")
    app.processEvents()
    assert shell.stack.currentWidget() is shell.pages["vehicle"]


def test_requested_listing_speed_modes_are_advertised():
    names = {definition.name for definition in AUTOMATIONS}
    assert "FB Old Account Fast Listings" in names
    assert "FB New ID Slow Listings" in names
    assert "FB AI Fast Listings" in names
    assert "Draft Publisher with AI" not in names
    assert "Ads Multiplier" not in names
    assert "FB Profile Updater" not in names


def test_item_data_workspace_does_not_offer_unsupported_in_stock_control():
    app = QApplication.instance() or QApplication([])
    dialog = ItemDataDialog("Default")
    assert "in_stock" not in dialog.standard_options
    assert "in_stock" not in dialog.product_options
    dialog.close()


def test_item_data_workspace_reflows_product_editor_at_narrow_width():
    app = QApplication.instance() or QApplication([])
    dialog = ItemDataDialog("Default")
    dialog.resize(780, 620)
    dialog.show()
    app.processEvents()
    assert dialog.product_splitter.orientation() == Qt.Vertical
    assert dialog.description.geometry().bottom() < dialog.locations.geometry().top()
    dialog.close()


def test_page_switches_render_without_full_page_graphics_effects():
    app = QApplication.instance() or QApplication([])
    shell = MainShell()
    shell.resize(1280, 820)
    shell.show()
    for key in shell.PAGE_KEYS:
        shell.show_page(key)
        app.processEvents()
        page = shell.pages[key]
        assert shell.stack.currentWidget() is page
        assert page.graphicsEffect() is None
        assert page.isVisible()
    from fbmarketsuite.constants import APP_VERSION
    assert shell.brand_label.text() == f"OMNISELLER\nBY LASHARY\nv{APP_VERSION}"
    shell.close()


def test_sidebar_can_be_reopened_in_narrow_side_by_side_layout():
    app = QApplication.instance() or QApplication([])
    shell = MainShell()
    shell.resize(840, 760)
    shell.show()
    app.processEvents()
    assert not shell.sidebar.isVisible()
    shell._toggle_sidebar()
    app.processEvents()
    assert shell._sidebar_expanded
    assert shell.sidebar.isVisible()
    shell.close()


def test_active_session_routes_to_separate_responsive_workspace_window():
    app = QApplication.instance() or QApplication([])
    ThemeManager.get_instance().apply_theme(app, ThemeMode.DARK)
    with patch("fbmarketsuite.ui.shell.app_router.TokenManager.get_session", return_value={}):
        router = AppRouter()
    router.resize(1280, 820)
    router.show()
    profile = UserProfile(
        uid="active-user",
        email="active@example.com",
        display_name="Active User",
        email_verified=True,
        status=AccountStatus.ACTIVE,
        seat_limit=1,
        billing_cycle="monthly",
        plan=SubscriptionPlan("solo", "Solo", "monthly"),
        authorized_device_ids=[router.current_device_id],
    )
    router.route_user_state(profile, "")
    app.processEvents()
    assert router.isHidden()
    assert router.main_shell.isVisible()
    assert router.main_shell.minimumWidth() in (960, 1040)
    router.main_shell.close()
    router.close()


def test_automatic_browser_detection_prefers_chrome_then_edge():
    with patch.object(
        BrowserProfileService,
        "detected_browsers",
        return_value={"chrome": "C:/Chrome/chrome.exe", "edge": "C:/Edge/msedge.exe"},
    ):
        assert BrowserProfileService.find_browser("auto") == ("chrome", "C:/Chrome/chrome.exe")
        assert BrowserProfileService.find_browser("edge") == ("edge", "C:/Edge/msedge.exe")


def test_detached_process_result_is_checked_correctly():
    assert BrowserProfileService._process_started((True, 1234))
    assert not BrowserProfileService._process_started((False, -1))
    assert BrowserProfileService._process_started(True)
    assert not BrowserProfileService._process_started(False)


def test_ixbrowser_profile_is_opened_through_local_api():
    account = MarketplaceAccount(
        id="ix-account",
        name="iX Profile",
        preferred_browser="ixbrowser",
        ix_profile_id="1267",
    )
    with patch.object(BrowserProfileService, "_ix_request", return_value=(True, {"debugging_address": "127.0.0.1"})) as request:
        ok, message = BrowserProfileService.launch(account, "https://example.com")
    assert ok
    assert "1267" in message
    action, payload = request.call_args.args
    assert action == "profile-open"
    assert payload["profile_id"] == 1267
    assert "https://example.com" in payload["args"]


def test_automation_data_groups_and_assignments_roundtrip():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        payload = {"mode": "products", "standard": {}, "products": [{"title": "Chair"}]}
        assert AutomationWorkspaceStorage.save_group("Furniture", payload)
        assert "Furniture" in AutomationWorkspaceStorage.list_groups()
        assert AutomationWorkspaceStorage.set_assignment("account-1", "Furniture")
        assert AutomationWorkspaceStorage.get_assignment("account-1") == "Furniture"
        assert AutomationWorkspaceStorage.get_assignment("unassigned", "Furniture") == "Furniture"
        Database.reset()


def test_automation_workspace_contains_legacy_function_choices():
    app = QApplication.instance() or QApplication([])
    page = AutomationWorkspacePage()
    app.processEvents()
    assert page.automation_type.count() == len(AUTOMATION_TYPES)
    assert "Renew Listings" in AUTOMATION_TYPES
    assert page.login_tabs.count() == 3
    assert "Recommended" in page.login_tabs.tabText(0)
    assert page.saved_accounts.mode == "all"
    assert page.batch_cookies.table.columnCount() == 5
    assert [page.execution_mode.itemData(index) for index in range(page.execution_mode.count())] == [
        "DRAFT_PUBLISH", "DRAFTS", "REVIEW", "AUTOMATIC"
    ]
    assert page.execution_mode.currentData() == "DRAFT_PUBLISH"
    assert page.publish_strategy.currentData() == "batch"
    assert SettingsStorage.DEFAULT_SETTINGS["publish_strategy"] == "batch"
    assert SettingsStorage.DEFAULT_SETTINGS["automation_max_actions"] == 200


def test_product_folder_editor_adds_and_duplicates_products():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        app = QApplication.instance() or QApplication([])
        dialog = ItemDataDialog()
        dialog.mode.setCurrentIndex(1)
        dialog._add_product()
        dialog.p_title.setText("Test product")
        dialog._duplicate_product()
        app.processEvents()
        assert len(dialog.group_data["products"]) == 2
        assert dialog.mode.currentData() == "products"
        assert "Garden" in dialog.CATEGORIES
        assert dialog._category("Home & Garden") == "Garden"
        product_page = dialog.mode_stack.widget(1)
        assert product_page.findChild(QSplitter) is not None
        assert len(product_page.findChildren(QScrollArea)) >= 1
        dialog.close()
        Database.reset()


def test_how_to_use_guide_supports_requested_languages():
    app = QApplication.instance() or QApplication([])
    page = HowToUsePage()
    assert list(GUIDES) == ["English", "Hinglish", "اردو", "हिन्दी", "বাংলা"]
    assert all(len(steps) == 8 for steps in GUIDES.values())
    page.language.setCurrentText("Hinglish")
    page.next_step()
    app.processEvents()
    assert page.step == 1
    assert page.guide_title.text() == GUIDES["Hinglish"][1][0]
    assert isinstance(page.visual, GuideScreenshot)
    assert page.visual.scene == 1
    assert not page.visual.pixmap().isNull()
    assert page.quick_title.text() == UI_TEXT["Hinglish"]["quick_title"]
    assert page.page_title.text() == UI_TEXT["Hinglish"]["title"]


def test_how_to_use_guide_switches_layout_for_narrow_windows():
    app = QApplication.instance() or QApplication([])
    page = HowToUsePage()
    page.resize(820, 760)
    page.show()
    app.processEvents()
    assert page.guide_splitter.orientation() == Qt.Vertical
    page.resize(1280, 820)
    app.processEvents()
    assert page.guide_splitter.orientation() == Qt.Horizontal
    page.close()


def test_support_center_uses_named_contacts_and_four_social_actions():
    app = QApplication.instance() or QApplication([])
    dialog = SupportCenterDialog(UserProfile("uid", "customer@example.com", "Customer"))
    labels = [button.text() for button in dialog.findChildren(QPushButton)]
    assert "Contact Abdul Mueed Lashary" in labels
    assert "Contact Aswad Ammar Lashary" in labels
    assert {"Facebook", "Instagram", "TikTok", "YouTube"}.issubset(labels)
    assert {"About this app", "Privacy policy"}.issubset(labels)
    assert all("admin" not in label.lower() for label in labels)
    dialog.close()


def test_automation_pause_button_controls_shared_runner_gate():
    app = QApplication.instance() or QApplication([])
    page = AutomationWorkspacePage()
    page._active_runs = 1
    page.pause_button.setEnabled(True)
    page.toggle_pause()
    assert page._automation_paused is True
    assert not page._pause_gate.is_set()
    assert page.pause_button.text() == "Resume"
    page.toggle_pause()
    assert page._automation_paused is False
    assert page._pause_gate.is_set()
    assert page.pause_button.text() == "Pause"
    page.close()


def test_account_batch_rows_remain_readable_and_action_column_is_stable():
    app = QApplication.instance() or QApplication([])
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        AccountStorage.save_accounts([
            MarketplaceAccount("sample", "Sample", username="sample@example.com", group_name="Default Group")
        ])
        panel = BatchAccountsPanel("all")
        app.processEvents()
        assert panel.table.rowCount() == 1
        assert panel.table.rowHeight(0) >= 48
        assert panel.table.minimumHeight() >= 150
        # One compact menu replaces three buttons so narrow windows do not
        # draw Copy/Open/Remove on top of each other.
        assert panel.table.columnWidth(4) <= 160
        assert panel.table.cellWidget(0, 4).text() == "Manage"
        panel.close()
        Database.reset()


def test_settings_legal_notices_cover_privacy_and_independence():
    app = QApplication.instance() or QApplication([])
    dialog = LegalDialog("Privacy Policy", PRIVACY_TEXT)
    assert "Windows DPAPI" in PRIVACY_TEXT
    assert "one-way SHA-256" in PRIVACY_TEXT
    assert "not affiliated" in PRIVACY_TEXT
    assert "v1.0 does not call" in ABOUT_TEXT
    dialog.close()


def test_vehicle_and_property_preflight_use_structured_required_fields():
    definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
    account = MarketplaceAccount(id="structured", name="Structured")
    with TemporaryDirectory() as temp_dir:
        image = Path(temp_dir) / "listing.png"
        image.write_bytes(b"image")
        vehicle = AutomationRequest(
            definition,
            account,
            "Vehicle",
            {"mode": "products", "products": [{
                "_listing_kind": "vehicle", "title": "Car", "price": "1000",
                "vehicle_type": "Car/Truck", "year": "2022", "make": "Toyota",
                "model": "Corolla", "images": [str(image)],
            }]},
            {},
        )
        property_request = AutomationRequest(
            definition,
            account,
            "Property",
            {"mode": "products", "products": [{
                "_listing_kind": "property", "title": "Home", "price": "50000",
                "home_type": "House", "bedrooms": "3", "bathrooms": "2",
                "address": "1 Test Street", "images": [str(image)],
            }]},
            {},
        )
        assert MarketplaceAutomationRunner._preflight(vehicle) is None
        assert MarketplaceAutomationRunner._preflight(property_request) is None


def test_vehicle_and_property_pages_offer_real_runner_action():
    app = QApplication.instance() or QApplication([])
    for kind in ("vehicle", "property"):
        page = ListingPage(kind)
        assert page.run_button.text() == "Run listing automation"
        assert page.run_button.isEnabled()


def test_all_advertised_automations_have_supported_runner_routes():
    assert len(AUTOMATIONS) == 18
    assert len({definition.key for definition in AUTOMATIONS}) == 18
    assert len({definition.name for definition in AUTOMATIONS}) == 18
    assert not validate_registry()
    assert {definition.workflow for definition in AUTOMATIONS} <= SUPPORTED_WORKFLOWS


def test_failed_account_cannot_be_reported_as_all_accounts_finished():
    app = QApplication.instance() or QApplication([])
    page = AutomationWorkspacePage()
    definition = next(item for item in AUTOMATIONS if item.key == "old_listings")
    request = AutomationRequest(
        definition, MarketplaceAccount(id="failed", name="Failed account"), "Default", {}, {}
    )
    page._batch_results = [(request, AutomationResult(False, "data_required", "Listing data is missing."))]
    voice = MagicMock()
    with patch("fbmarketsuite.ui.core.automation_workspace_page.VoiceAlertService.get_instance", return_value=voice), patch.object(
        QMessageBox, "exec", return_value=QMessageBox.Ok
    ):
        page._show_batch_summary()
    assert any(call.args[0] == "error" for call in voice.notify.call_args_list)
    assert not any(call.args[0] == "completion" for call in voice.notify.call_args_list)
    assert page._batch_results == []
    page.close()


def test_half_second_publish_wait_survives_settings_reload():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        app = QApplication.instance() or QApplication([])
        first = SettingsPage()
        first.batch_delay.setValue(0.5)
        first.save()
        first.close()
        second = SettingsPage()
        assert second.batch_delay.value() == 0.5
        second.close()
        Database.reset()


def test_runner_cookie_parser_supports_json_and_header_strings():
    as_json = MarketplaceAutomationRunner._cookie_payload(
        '[{"name":"c_user","value":"123","domain":".facebook.com"}]'
    )
    as_header = MarketplaceAutomationRunner._cookie_payload("c_user=123; xs=abc")
    assert as_json[0]["name"] == "c_user"
    assert [item["name"] for item in as_header] == ["c_user", "xs"]
    assert all(item["domain"] == ".facebook.com" for item in as_header)


def test_empty_standard_group_is_not_runnable_listing_data():
    payloads = MarketplaceAutomationRunner._payloads({"mode": "standard", "standard": {"titles": []}})
    assert not any(item.get("title") for item in payloads)


def test_standard_tabs_repeat_titles_in_sequence():
    payloads = MarketplaceAutomationRunner._payloads({
        "mode": "standard",
        "standard": {"tabs": 5, "titles": ["One", "Two"], "min_price": "10"},
    })
    assert [item["title"] for item in payloads] == ["One", "Two", "One", "Two", "One"]


def test_listing_locations_rotate_across_requested_tabs():
    payloads = MarketplaceAutomationRunner._payloads({
        "mode": "standard",
        "standard": {"tabs": 4, "titles": ["One"], "locations": ["Alaska", "Ohio"]},
    })
    assert [item["location"] for item in payloads] == ["Alaska", "Ohio", "Alaska", "Ohio"]


def test_state_location_uses_first_matching_city_suggestion():
    page = MagicMock()
    field = MagicMock()
    field.input_value.return_value = "Anchorage, Alaska"
    option = MagicMock()
    runner = MarketplaceAutomationRunner()
    runner._current_phase = runner.PHASE_AUTOMATIC
    with patch.object(MarketplaceAutomationRunner, "_first_visible", side_effect=[field, option]), patch.object(
        MarketplaceAutomationRunner, "_facebook_location_accepted", return_value=True
    ):
        assert runner._select_location(page, "Alaska")
    field.fill.assert_any_call("Alaska")
    # A Playwright trial click validates hit-testing without dispatching the
    # option; exactly one subsequent call is the real selection.
    assert option.click.call_count == 2
    assert option.click.call_args_list[0].kwargs["trial"] is True
    assert "trial" not in option.click.call_args_list[1].kwargs


def test_selected_listing_toggle_is_applied_and_verified():
    page = MagicMock()
    control = MagicMock()
    control.get_attribute.side_effect = ["false", "true"]
    with patch.object(MarketplaceAutomationRunner, "_first_visible", return_value=control):
        assert MarketplaceAutomationRunner._set_toggle(page, True, "Public meetup")
    control.click.assert_called_once()


def test_review_mode_prepares_every_requested_listing_tab():
    definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="multi-tab", name="Multi Tab"),
        "Fifteen",
        {
            "mode": "standard",
            "standard": {
                "tabs": 15,
                "titles": ["One"],
                "min_price": "10",
                "category": "Garden",
                "condition": "New",
            },
        },
        {"automation_execution_mode": "REVIEW", "automation_max_actions": 15},
    )
    first_page = MagicMock()
    first_page.context.new_page.side_effect = [MagicMock() for _ in range(14)]
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_wait_for_listing_form", return_value=True
    ), patch.object(runner, "_fill_listing", return_value=(4, [])), patch.object(
        runner, "_wait_for_next_ready", return_value=True
    ):
        result = runner._create_workflow(first_page, request, False, 15)
    assert result.success
    assert result.status == "review_required"
    assert result.details["prepared"] == 15
    assert first_page.context.new_page.call_count == 14


def test_listing_batch_continues_after_one_tab_field_failure():
    definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="continue", name="Continue"),
        "Three",
        {
            "mode": "standard",
            "standard": {"tabs": 3, "titles": ["One"], "min_price": "10"},
        },
        {"automation_execution_mode": "REVIEW", "automation_max_actions": 3},
    )
    first_page = MagicMock()
    first_page.context.new_page.side_effect = [MagicMock(), MagicMock()]
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_dismiss_safe_overlays"), patch.object(
        runner, "_wait_for_listing_form", return_value=True
    ), patch.object(
        runner, "_fill_listing", side_effect=[(3, ["Location"]), (4, []), (4, [])]
    ) as fill, patch.object(runner, "_wait_for_next_ready", return_value=True):
        result = runner._create_workflow(first_page, request, False, 3)
    assert result.success
    assert result.status == "review_required"
    assert result.details["prepared"] == 2
    assert result.details["requested"] == 3
    assert fill.call_count == 3


def test_listing_preflight_fails_before_opening_browser():
    definition = next(item for item in AUTOMATIONS if item.workflow == "create_listing")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="missing-data", name="Missing Data"),
        "Empty",
        {"mode": "standard", "standard": {"titles": []}},
        {},
    )
    with patch.object(BrowserProfileService, "launch_for_automation") as launch:
        result = MarketplaceAutomationRunner().run(request)
    assert result.status == "data_required"
    assert "Empty" in result.message
    launch.assert_not_called()


def test_browser_profile_preparation_disables_interrupting_prompts():
    with TemporaryDirectory() as temp_dir:
        profile = Path(temp_dir)
        account = MarketplaceAccount(id="profile", name="FB 1")
        ok, message = BrowserProfileService.prepare_chromium_profile(account, profile)
        assert ok
        assert "Lashary" in message
        prefs = json.loads((profile / "Default" / "Preferences").read_text(encoding="utf-8"))
        assert prefs["credentials_enable_service"] is False
        assert prefs["profile"]["password_manager_enabled"] is False
        assert prefs["profile"]["default_content_setting_values"]["notifications"] == 2


def test_confirmed_destructive_runner_is_not_silently_changed_to_review_mode():
    definition = next(item for item in AUTOMATIONS if item.destructive)
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="delete", name="Delete"),
        "Default",
        {},
        {"allow_destructive_automation": False},
    )
    runner = MarketplaceAutomationRunner()
    expected = AutomationResult(True, "completed", "Deleted")
    with patch.object(runner, "_action_workflow", return_value=expected) as action:
        result = runner._execute(MagicMock(), request)
    assert result is expected
    assert action.call_args.args[2] is True


def test_facebook_restriction_screen_reports_id_banned():
    page = MagicMock()
    page.url = "https://www.facebook.com/checkpoint/disabled"
    page.locator.return_value.inner_text.return_value = "Your account has been disabled"
    result = MarketplaceAutomationRunner._account_restriction(page)
    assert result is not None
    assert result.status == "id_banned"
    assert "ID banned" in result.message


def test_facebook_listing_frequency_limit_reports_rate_limited():
    page = MagicMock()
    page.url = "https://www.facebook.com/marketplace/create/item"
    page.locator.return_value.inner_text.return_value = (
        "You are not able to create new listings right now. "
        "We limit how often sellers can post."
    )
    result = MarketplaceAutomationRunner._account_restriction(
        page, MarketplaceAutomationRunner.PHASE1
    )
    assert result is not None
    assert result.status == "rate_limited"
    assert result.details["rate_limited"] is True


def test_listing_frequency_copy_is_not_mislabeled_outside_draft_creation():
    page = MagicMock()
    page.url = "https://www.facebook.com/marketplace/you/selling"
    page.locator.return_value.inner_text.return_value = (
        "You are not able to create new listings right now. "
        "We limit how often sellers can post."
    )
    assert MarketplaceAutomationRunner._account_restriction(
        page, MarketplaceAutomationRunner.PHASE2
    ) is None


def test_delete_runner_opens_more_menu_and_confirms_hidden_delete_action():
    definition = next(item for item in AUTOMATIONS if item.key == "delete_all")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="delete-menu", name="Delete Menu"),
        "Default",
        {},
        {},
    )
    page = MagicMock()
    menu = MagicMock()
    menu.is_visible.return_value = True
    menu_locator = MagicMock()
    menu_locator.count.return_value = 1
    menu_locator.nth.return_value = menu
    empty_locator = MagicMock()
    empty_locator.count.return_value = 0
    page.get_by_role.return_value = menu_locator
    page.locator.return_value = empty_locator
    delete_action = MagicMock()
    confirm = MagicMock()
    runner = MarketplaceAutomationRunner()
    with patch.object(runner, "_first_visible", side_effect=[delete_action, confirm]):
        result = runner._delete_from_listing_menus(page, request, 10)
    assert result.success
    assert result.status == "completed"
    assert result.actions == 1
    menu.click.assert_called_once()
    delete_action.click.assert_called_once()
    confirm.click.assert_called_once()


def test_readiness_dialog_lists_every_automation():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.storage.local_storage.get_user_data_dir", return_value=Path(temp_dir)
    ):
        app = QApplication.instance() or QApplication([])
        dialog = AutomationReadinessDialog("Default")
        app.processEvents()
        assert dialog.table.rowCount() == len(AUTOMATIONS)
        results = [dialog.table.item(row, 3).text() for row in range(dialog.table.rowCount())]
        assert set(results) == {"Live check required"}
        dialog.close()
        Database.reset()


def test_engagement_and_scrape_pages_reject_unrelated_urls():
    assert EngagementPage._valid_facebook_url("https://www.facebook.com/share/test")
    assert not EngagementPage._valid_facebook_url("https://example.com/post")
    assert ScrapeDataPage._valid_marketplace_url("https://www.facebook.com/marketplace/item/123")
    assert not ScrapeDataPage._valid_marketplace_url("https://www.facebook.com/profile/123")


def test_engagement_review_prepares_comment_without_external_submission():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    like_button = MagicMock()
    comment_box = MagicMock()
    definition = AutomationDefinition("review-engagement", "Like & Comment", "engagement", "", "/")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="engagement", name="Engagement"),
        "Engagement",
        {"like_enabled": True, "comment_enabled": True, "comments": ["Looks good"]},
        {"automation_execution_mode": "REVIEW"},
    )
    with patch.object(runner, "_button", return_value=like_button), patch.object(
        runner, "_first_visible", return_value=comment_box
    ):
        result = runner._engagement_workflow(page, request, automatic=False)
    assert result.success
    assert result.status == "review_required"
    comment_box.fill.assert_called_once_with("Looks good")
    comment_box.press.assert_not_called()
    like_button.click.assert_not_called()


def test_scrape_runner_collects_selected_visible_fields():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    page.url = "https://www.facebook.com/marketplace/item/123"
    page.locator.return_value.inner_text.return_value = "Rs 1,500  Used - Good"
    page.title.return_value = "Example listing"
    definition = AutomationDefinition("scrape-test", "Scrape", "scrape_listing", "", "/marketplace/")
    request = AutomationRequest(
        definition,
        MarketplaceAccount(id="scrape", name="Scrape"),
        "Scrape",
        {"urls": [page.url], "fields": ["title", "price", "condition"]},
        {"automation_max_actions": 10},
    )
    with patch.object(runner, "_meta_content", return_value=""):
        result = runner._scrape_workflow(page, request)
    assert result.success
    assert result.details["rows"][0]["title"] == "Example listing"
    assert result.details["rows"][0]["price"] == "Rs 1,500"
    assert "Good" in result.details["rows"][0]["condition"]


def test_structured_vehicle_and_property_fillers_cover_required_controls():
    runner = MarketplaceAutomationRunner()
    page = MagicMock()
    with TemporaryDirectory() as temp_dir:
        photo = Path(temp_dir) / "photo.png"
        photo.write_bytes(b"image")
        vehicle = {
            "_listing_kind": "vehicle", "title": "Toyota Corolla", "price": "1000",
            "vehicle_type": "Car/Truck", "year": "2022", "make": "Toyota", "model": "Corolla",
            "locations": ["Multan"], "images": [str(photo)],
        }
        property_payload = {
            "_listing_kind": "property", "title": "Test home", "price": "50000",
            "home_type": "House", "bedrooms": "3", "bathrooms": "2", "address": "Test Street",
            "locations": ["Multan"], "images": [str(photo)],
        }
        with patch.object(MarketplaceAutomationRunner, "_fill", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_set_value", return_value=True
        ), patch.object(MarketplaceAutomationRunner, "_select_location", return_value=True), patch.object(
            MarketplaceAutomationRunner, "_expand_more_details"
        ):
            vehicle_actions, vehicle_missing = runner._fill_special_listing(page, vehicle, "vehicle")
            property_actions, property_missing = runner._fill_special_listing(page, property_payload, "property")
    assert vehicle_actions >= 8 and not vehicle_missing
    assert property_actions >= 8 and not property_missing


def test_build_self_test_never_returns_secrets():
    report = build_self_test_report()
    assert report["automation_routes"] == len(AUTOMATIONS)
    assert "api_key" not in report
    assert "token" not in report


def test_system_check_never_bypasses_windows_security():
    with TemporaryDirectory() as temp_dir, patch(
        "fbmarketsuite.services.system_diagnostics.get_user_data_dir", return_value=Path(temp_dir)
    ), patch.object(BrowserProfileService, "detected_browsers", return_value={"chrome": "C:/Chrome/chrome.exe"}):
        results = SystemDiagnostics.run()
    defender = next(result for result in results if result.name == "Windows Defender")
    smartscreen = next(result for result in results if result.name == "SmartScreen readiness")
    assert "No exclusion or bypass" in defender.message
    assert "code-sign" in smartscreen.message
