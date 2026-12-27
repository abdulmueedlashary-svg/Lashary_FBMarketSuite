"""Unit tests for FB Auto-Delete & Relist (Mutated) workflow."""

from unittest.mock import MagicMock, patch
from fbmarketsuite.automation.registry import AUTOMATION_BY_KEY, SUPPORTED_WORKFLOWS, validate_registry
from fbmarketsuite.automation.runner import AutomationRequest, AutomationResult, MarketplaceAutomationRunner


def test_registry_has_delete_and_relist():
    assert "delete_and_relist" in SUPPORTED_WORKFLOWS
    assert "delete_and_relist" in AUTOMATION_BY_KEY
    definition = AUTOMATION_BY_KEY["delete_and_relist"]
    assert definition.workflow == "delete_and_relist"
    assert definition.destructive is True
    assert definition.requires_data is True
    assert validate_registry() == []


def test_delete_and_relist_workflow_mutation(tmp_path):
    runner = MarketplaceAutomationRunner()
    fake_img = tmp_path / "product.jpg"
    fake_img.write_text("dummy-image-content")

    sample_product = {
        "title": "{Affordable|Premium} Modern {Desk|Table}",
        "description": "{Brand new|Lightly used} condition. {Must pick up|Delivery available}.",
        "images": [str(fake_img)],
        "price": "150",
    }
    data_group = {"mode": "products", "products": [sample_product]}

    request = MagicMock(spec=AutomationRequest)
    request.data_group = data_group
    request.account = MagicMock(id="acc_test_123")
    request.settings = {}

    page = MagicMock()

    with patch.object(runner, "_safe_goto_with_retry") as mock_goto, \
         patch.object(runner, "_action_workflow") as mock_action, \
         patch.object(runner, "_create_workflow") as mock_create, \
         patch("fbmarketsuite.services.image_variation_service.ImageVariationService.generate_unique_variation") as mock_var:

        mock_create.return_value = AutomationResult(True, "completed", "Relist success", actions=1)

        res = runner._delete_and_relist_workflow(page, request, automatic=True, limit=1)

        assert res.success is True
        mock_action.assert_called_once()
        mock_create.assert_called_once()

        # Verify mutated payload was created and passed to _create_workflow
        called_req = mock_create.call_args[0][1]
        rel_products = called_req.data_group["products"]
        assert len(rel_products) == 1
        spun_title = rel_products[0]["title"]
        assert "{" not in spun_title and "}" not in spun_title
        assert any(word in spun_title for word in ["Affordable", "Premium"])
        assert any(word in spun_title for word in ["Desk", "Table"])


def test_action_workflow_skips_cards_without_action_menu_item():
    """Strategy 2 must check subsequent 3-dot menus instead of aborting on the first card."""
    from types import SimpleNamespace

    runner = MarketplaceAutomationRunner()
    runner._active_speed_profile = "thunder"
    page = MagicMock()
    req = MagicMock()
    req.definition = SimpleNamespace(key="renew", name="Renew")
    req.settings = {}
    req.is_cancelled = lambda: False

    first_menu = MagicMock()
    first_menu.is_visible.return_value = True
    second_menu = MagicMock()
    second_menu.is_visible.return_value = True

    menu_locator = MagicMock()
    menu_locator.count.return_value = 2
    menu_locator.nth.side_effect = lambda idx: first_menu if idx == 0 else second_menu
    page.locator.return_value = menu_locator

    renew_item = MagicMock()
    # Calls per attempt/menu: Strategy 1 has 2 patterns returning None;
    # card 0 Strategy 2 checks 2 patterns returning None -> card 1 returns renew_item on first pattern.
    side_effects = [None, None, None, None, renew_item]

    with patch.object(runner, "_safe_goto_with_retry"), \
         patch.object(runner, "_dismiss_open_dialogs"), \
         patch.object(runner, "_wait_if_paused", return_value=True), \
         patch.object(runner, "_report_status"), \
         patch.object(runner, "_report_state"), \
         patch.object(runner, "_first_visible", side_effect=side_effects):
        res = runner._action_workflow(page, req, True, 1)

    assert res.success is True
    assert res.actions == 1
    first_menu.click.assert_called_once()
    second_menu.click.assert_called_once()
    renew_item.click.assert_called_once()

