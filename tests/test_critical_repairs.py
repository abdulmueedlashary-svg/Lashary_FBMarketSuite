# Regression test suite for Lashary FBMarketSuite Critical Repairs
from __future__ import annotations

import json
from unittest.mock import MagicMock, patch
import pytest

from fbmarketsuite.utils.cookie_parser import (
    normalize_cookies_payload,
    inspect_cookies_payload,
    normalize_same_site,
    parse_cookie_expiration,
    extract_c_user_from_cookies,
)
from fbmarketsuite.models.marketplace_account import MarketplaceAccount
from fbmarketsuite.automation.registry import AUTOMATION_BY_KEY
from fbmarketsuite.automation.runner import AutomationRequest, MarketplaceAutomationRunner
from fbmarketsuite.ipc.flutter_host import FlutterApiService
from fbmarketsuite.ipc.automation_controller import FlutterAutomationController
from fbmarketsuite.storage.automation_workspace_storage import AutomationWorkspaceStorage
from fbmarketsuite.storage.account_storage import AccountStorage


# ==============================================================================
# TEST 1: Cookie Normalization (Cookie-Editor, Netscape, Header, Expiration, SameSite)
# ==============================================================================
def test_cookie_normalization_attributes():
    sample_json = json.dumps([
        {
            'name': 'c_user',
            'value': '100088990011223',
            'domain': 'facebook.com',
            'path': '/',
            'expirationDate': 1789000000.5,
            'sameSite': 'no_restriction',
            'secure': True,
            'httpOnly': True,
        },
        {
            'name': 'xs',
            'value': '42%3Asecret_session_value%3A2%3A1700000000',
            'domain': '.facebook.com',
            'path': '/',
            'expires': 1789000000,
            'sameSite': 'unspecified',
            'secure': True,
            'httponly': True,
        },
        {
            'name': 'datr',
            'value': 'datr_token_value',
            'domain': 'www.facebook.com',
            'path': '/',
            'sameSite': 'lax',
        }
    ])

    normalized = normalize_cookies_payload(sample_json)
    assert len(normalized) == 3
    by_name = {c['name']: c for c in normalized}

    # c_user
    assert by_name['c_user']['value'] == '100088990011223'
    assert by_name['c_user']['domain'] == '.facebook.com'
    assert by_name['c_user']['expires'] == 1789000000.5
    assert by_name['c_user']['sameSite'] == 'None'
    assert by_name['c_user']['secure'] is True
    assert by_name['c_user']['httpOnly'] is True

    # xs
    assert by_name['xs']['value'] == '42%3Asecret_session_value%3A2%3A1700000000'
    assert by_name['xs']['domain'] == '.facebook.com'
    assert by_name['xs']['expires'] == 1789000000.0
    assert by_name['xs'].get('sameSite') is None
    assert by_name['xs']['secure'] is True
    assert by_name['xs']['httpOnly'] is True

    # datr
    assert by_name['datr']['domain'] == '.facebook.com'
    assert by_name['datr']['sameSite'] == 'Lax'


def test_cookie_inspection_and_validation():
    valid_raw = json.dumps([
        {'name': 'c_user', 'value': '100099887766554', 'domain': '.facebook.com'},
        {'name': 'xs', 'value': 'xs_valid_token', 'domain': '.facebook.com'},
    ])
    ok, msg, count, c_user = inspect_cookies_payload(valid_raw)
    assert ok is True
    assert count == 2
    assert c_user == '100099887766554'

    # Missing xs
    missing_xs = json.dumps([{'name': 'c_user', 'value': '100099887766554'}])
    ok_no_xs, msg_no_xs, _, _ = inspect_cookies_payload(missing_xs)
    assert ok_no_xs is False
    assert 'xs' in msg_no_xs

    # Missing c_user
    missing_c_user = json.dumps([{'name': 'xs', 'value': 'some_token'}])
    ok_no_c, msg_no_c, _, _ = inspect_cookies_payload(missing_c_user)
    assert ok_no_c is False
    assert 'c_user' in msg_no_c


# ==============================================================================
# TEST 2: Post-Cookie Navigation / Active Session Reload Sequence
# ==============================================================================
def test_post_cookie_navigation_sequence():
    definition = AUTOMATION_BY_KEY['old_listings']
    account = MarketplaceAccount(
        id='acc-cookie-test',
        name='Test Cookie Acc',
        cookies_json=json.dumps([
            {'name': 'c_user', 'value': '100012345678901', 'domain': '.facebook.com'},
            {'name': 'xs', 'value': 'xs_test', 'domain': '.facebook.com'},
        ])
    )
    group = {'mode': 'products', 'products': [{'title': 'Test Item', 'price': '10'}]}
    req = AutomationRequest(definition, account, 'Default', group, {})

    runner = MarketplaceAutomationRunner()
    mock_browser = MagicMock()
    mock_context = MagicMock()
    mock_page = MagicMock()
    mock_browser.contexts = [mock_context]
    mock_context.pages = [mock_page]
    mock_context.cookies.return_value = []

    nav_calls = []
    def mock_safe_goto(page, url, **kwargs):
        nav_calls.append(url)
        return True

    with patch.object(runner, '_preflight', return_value=None),\
         patch('fbmarketsuite.services.browser_profiles.BrowserProfileService.launch_for_automation', return_value=(True, 'http://127.0.0.1:9222', 'ok')),\
         patch.object(runner, '_wait_for_endpoint', return_value=True),\
         patch('playwright.sync_api.sync_playwright') as mock_pw,\
         patch.object(runner, '_safe_goto_with_retry', side_effect=mock_safe_goto),\
         patch.object(runner, '_account_restriction', return_value=None),\
         patch.object(runner, '_authentication_state', return_value=runner.AUTHENTICATED),\
         patch.object(runner, '_login_required', return_value=False),\
         patch.object(runner, '_execute', return_value=MagicMock(success=True, status='completed', message='done', details={}, evidence_path='')):

        mock_playwright = MagicMock()
        mock_pw.return_value.__enter__.return_value = mock_playwright
        mock_playwright.chromium.connect_over_cdp.return_value = mock_browser
        result = runner.run(req)

        mock_context.add_cookies.assert_called_once()
        assert len(nav_calls) >= 1
        assert result.success is True


# ==============================================================================
# TEST 3: Batch of 50 Continuity (One Unresolved Item Does Not Break Items 11-50)
# ==============================================================================
def test_batch_of_50_continuity_without_premature_termination():
    payloads = [{'title': f'Product {i+1}', 'price': '10', '_listing_kind': 'item'} for i in range(50)]
    group = {'mode': 'products', 'products': payloads}

    definition = AUTOMATION_BY_KEY['create_drafts']
    account = MarketplaceAccount(id='acc-batch-50', name='Batch Account')
    req = AutomationRequest(definition, account, 'Batch Group', group, {'automation_execution_mode': 'DRAFTS'})

    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()

    def mock_fill_worker(worker_page, request, payload, record, batch_id, index):
        if index == 9:
            record['status'] = 'DRAFT_SAVE_FAILED'
            return 0, None, 'DRAFT_SAVE_FAILED', 'Simulated save error on item 10'
        record['status'] = 'DRAFT_READY'
        return 1, MagicMock(), 'FILLED', 'Saved'

    def fast_capture(capture):
        capture.result.listing_id = "draft-id"
        capture.result.confidence = "high"
        capture.result.reason = "test"
        return capture

    with patch.object(runner, '_wait_for_listing_form', return_value=True), \
         patch.object(runner, '_fill_listing', return_value=(5, [])), \
         patch.object(runner, '_wait_for_draft_button_ready', return_value=MagicMock()), \
         patch.object(runner, '_account_restriction', return_value=None), \
         patch.object(runner, '_dismiss_safe_overlays', return_value=None), \
         patch.object(runner, '_open_marketplace_drafts_view', return_value=True), \
         patch.object(runner, '_collect_all_draft_cards_info', return_value={}), \
         patch.object(runner, '_open_draft_creation_worker', return_value=MagicMock()), \
         patch.object(runner, '_fill_draft_creation_worker', side_effect=mock_fill_worker), \
         patch.object(runner, '_close_draft_creation_worker'), \
         patch('fbmarketsuite.automation.runner.SaveDraftCapture', lambda *a, **kw: fast_capture(MagicMock())):

        result = runner._run_two_phase_drafts(
            mock_page, req, payloads, 'https://www.facebook.com/marketplace/create/item', 'batch-50-run', 'DRAFTS'
        )

        assert result.details['requested'] == 50
        assert result.details['drafts_saved'] == 49
        assert result.details['draft_save_failed'] == 1
        assert len(result.details['draft_records']) == 50
        ready_indices = {int(r['product_index']) for r in result.details['draft_records'] if r.get('status') == 'DRAFT_READY'}
        assert len(ready_indices) == 49
        assert 9 not in ready_indices


# ==============================================================================
# TEST 4: No Hidden Limit of 10 When automation_max_actions Is Missing
# ==============================================================================
def test_no_hidden_limit_of_10():
    payloads = [{'title': f'Product {i+1}', 'price': '10'} for i in range(50)]
    group = {'mode': 'products', 'products': payloads}

    definition = AUTOMATION_BY_KEY['old_listings']
    account = MarketplaceAccount(id='acc-no-limit', name='Account')
    req = AutomationRequest(definition, account, 'Group50', group, {})

    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()

    with patch.object(runner, '_create_workflow') as mock_create:
        mock_create.return_value = MagicMock(success=True, status='completed')
        runner._execute(mock_page, req)

        mock_create.assert_called_once()
        args, kwargs = mock_create.call_args
        limit_passed = args[3]
        assert limit_passed == 50


# ==============================================================================
# TEST 5: Explicit Group Selection Priority in Automation Controller
# ==============================================================================
def test_explicit_group_selection_priority():
    AutomationWorkspaceStorage.save_group('OldAssignedGroup', {'mode': 'products', 'products': [{'title': f'Old {i}'} for i in range(10)]})
    AutomationWorkspaceStorage.save_group('NewExplicitGroup', {'mode': 'products', 'products': [{'title': f'New {i}'} for i in range(50)]})

    acc = MarketplaceAccount(id='acc-group-prio', name='Prio Account', group_name='Default Group')
    AccountStorage.add_account(acc)
    AutomationWorkspaceStorage.set_assignment(acc.id, 'OldAssignedGroup')

    controller = FlutterAutomationController()
    captured_requests = []

    def mock_runner_run(request):
        captured_requests.append(request)
        return MagicMock(success=True, status='completed', message='All 50 completed', details={'requested': 50, 'published_verified': 50}, actions=50, evidence_path='')

    with patch('fbmarketsuite.ipc.automation_controller.MarketplaceAutomationRunner.run', side_effect=mock_runner_run):
        controller._run_batch([acc], AUTOMATION_BY_KEY['old_listings'], 'NewExplicitGroup', {'automation_execution_mode': 'AUTOMATIC'}, 'prio-run')

        assert len(captured_requests) == 1
        req = captured_requests[0]
        assert req.data_group_name == 'NewExplicitGroup'
        assert len(req.data_group.get('products', [])) == 50


# ==============================================================================
# TEST 6: Decouple Phase 1 from Phase 2 (47 Ready Drafts Proceed to Phase 2)
# ==============================================================================
def test_partial_phase1_records_continue_into_phase2():
    payloads = [{'title': f'Item {i+1}', 'price': '10'} for i in range(50)]
    group = {'mode': 'products', 'products': payloads}

    definition = AUTOMATION_BY_KEY['old_listings']
    account = MarketplaceAccount(id='acc-phase2-decoupled', name='Decoupled Account')
    req = AutomationRequest(definition, account, 'Group50', group, {'automation_execution_mode': 'DRAFT_PUBLISH', 'publish_strategy': 'sequential'})

    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()

    def mock_fill_worker(worker_page, request, payload, record, batch_id, index):
        if index in {5, 15, 25}:
            record['status'] = 'DRAFT_SAVE_FAILED'
            return 0, None, 'DRAFT_SAVE_FAILED', 'Failed save'
        record['status'] = 'DRAFT_READY'
        draft_btn = MagicMock()
        return 1, draft_btn, 'FILLED', 'Saved'

    opened_tabs = []
    def mock_open_edit_queue(selling_page, records, request):
        opened_tabs.extend(records)
        return [(r, MagicMock()) for r in records]

    def fast_capture(capture):
        capture.result.listing_id = "draft-id"
        capture.result.confidence = "high"
        capture.result.reason = "test"
        return capture

    with patch.object(runner, '_wait_for_listing_form', return_value=True), \
         patch.object(runner, '_fill_listing', return_value=(5, [])), \
         patch.object(runner, '_wait_for_draft_button_ready', return_value=MagicMock()), \
         patch.object(runner, '_account_restriction', return_value=None), \
         patch.object(runner, '_dismiss_safe_overlays', return_value=None), \
         patch.object(runner, '_open_marketplace_drafts_view', return_value=True), \
         patch.object(runner, '_collect_all_draft_cards_info', return_value={}), \
         patch.object(runner, '_open_draft_creation_worker', return_value=MagicMock()), \
         patch.object(runner, '_fill_draft_creation_worker', side_effect=mock_fill_worker), \
         patch.object(runner, '_close_draft_creation_worker'), \
         patch.object(runner, '_open_draft_edit_queue', side_effect=mock_open_edit_queue), \
         patch.object(runner, '_apply_saved_draft_location_phase2', return_value=True), \
         patch.object(runner, '_location_matches_payload', return_value=True), \
         patch.object(runner, '_publish_saved_draft_phase2', return_value=True), \
         patch.object(runner, '_check_immediate_publish_confirmation', return_value={'confirmed': True, 'listing_id': '12345'}), \
         patch('fbmarketsuite.automation.runner.SaveDraftCapture', lambda *a, **kw: fast_capture(MagicMock())):

        result = runner._run_two_phase_drafts(
            mock_page, req, payloads, 'https://www.facebook.com/marketplace/create/item', 'decoupled-run', 'DRAFT_PUBLISH'
        )

        assert len(opened_tabs) == 47
        assert result.details['phase2_published'] == 47
        assert result.details['phase1_failed'] == 3
        assert result.status == 'partial_failed'
        assert result.success is False


# ==============================================================================
# TEST 7: Truthful Terminal State on Partial Success (45 Published, 5 Failed/Attention)
# ==============================================================================
def test_truthful_terminal_state_partial():
    controller = FlutterAutomationController()
    acc = MarketplaceAccount(id='acc-truthful-1', name='Account 1')

    mock_result = MagicMock()
    mock_result.success = False
    mock_result.status = 'partial_failed'
    mock_result.message = '45 of 50 listings published. 5 need attention.'
    mock_result.details = {
        'requested': 50,
        'published_verified': 45,
        'drafts_saved': 47,
        'publish_failed': 2,
        'draft_save_failed': 3,
        'needs_attention': 5,
        'failures': [{'item': 1}, {'item': 2}, {'item': 3}, {'item': 4}, {'item': 5}],
    }

    with patch('fbmarketsuite.ipc.automation_controller.MarketplaceAutomationRunner.run', return_value=mock_result):
        controller._run_batch([acc], AUTOMATION_BY_KEY['old_listings'], 'Group50', {}, 'run-partial')
        state = controller.snapshot()

        assert state['status'] == 'partial_failed'
        assert '45/50 published' in state['stage']
        assert '45/50 published — 5 failed' in state['action']
        assert state['published'] == 45
        assert state['failed'] == 5


# ==============================================================================
# TEST 8: Full Success Terminal State (50 of 50 Published)
# ==============================================================================
def test_truthful_terminal_state_full_success():
    controller = FlutterAutomationController()
    acc = MarketplaceAccount(id='acc-full-success', name='Account Full')

    mock_result = MagicMock()
    mock_result.success = True
    mock_result.status = 'completed'
    mock_result.message = '50 of 50 listings published.'
    mock_result.details = {
        'requested': 50,
        'published_verified': 50,
        'drafts_saved': 50,
        'publish_failed': 0,
        'needs_attention': 0,
    }

    with patch('fbmarketsuite.ipc.automation_controller.MarketplaceAutomationRunner.run', return_value=mock_result):
        controller._run_batch([acc], AUTOMATION_BY_KEY['old_listings'], 'Group50', {}, 'run-full')
        state = controller.snapshot()

        assert state['status'] == 'completed'
        assert state['stage'] == 'Finished'
        assert 'All 50/50 listings published successfully' in state['action']
        assert state['published'] == 50
        assert state['failed'] == 0


# ==============================================================================
# TEST 9: User Cancellation Handling
# ==============================================================================
def test_cancellation_state_truthfulness():
    controller = FlutterAutomationController()
    acc = MarketplaceAccount(id='acc-cancel', name='Account Cancel')

    mock_result = MagicMock()
    mock_result.success = False
    mock_result.status = 'cancelled'
    mock_result.message = 'Automation cancelled by user.'
    mock_result.details = {
        'requested': 50,
        'published_verified': 12,
        'publish_failed': 0,
        'needs_attention': 0,
    }

    def mock_cancel_run(request):
        controller._cancel_event.set()
        return mock_result

    with patch('fbmarketsuite.ipc.automation_controller.MarketplaceAutomationRunner.run', side_effect=mock_cancel_run):
        controller._run_batch([acc], AUTOMATION_BY_KEY['old_listings'], 'Group50', {}, 'run-cancel')
        state = controller.snapshot()

        assert state['status'] == 'cancelled'
        assert state['stage'] == 'Cancelled'
        assert 'Automation cancelled by user (12/50 published)' in state['action']


# ==============================================================================
# TEST 10: No Duplicate Publish Retry on Unconfirmed Listing
# ==============================================================================
def test_no_duplicate_publish_retry_on_unconfirmed():
    payloads = [{'title': 'Item 1', 'price': '10'}]
    group = {'mode': 'products', 'products': payloads}

    definition = AUTOMATION_BY_KEY['old_listings']
    account = MarketplaceAccount(id='acc-no-dup', name='No Dup Acc')
    req = AutomationRequest(definition, account, 'Group1', group, {'automation_execution_mode': 'DRAFT_PUBLISH'})

    runner = MarketplaceAutomationRunner()
    mock_page = MagicMock()
    mock_edit_page = MagicMock()

    publish_clicks = []
    def mock_publish(page):
        publish_clicks.append(1)
        return True

    def mock_fill_worker(worker_page, request, payload, record, batch_id, index):
        record['status'] = 'DRAFT_READY'
        draft_btn = MagicMock()
        return 1, draft_btn, 'FILLED', 'Saved'

    def mock_open_edit_queue(selling_page, records, request):
        return [(r, mock_edit_page) for r in records]

    def fast_capture(capture):
        capture.result.listing_id = "draft-id"
        capture.result.confidence = "high"
        capture.result.reason = "test"
        return capture

    with patch.object(runner, '_wait_for_listing_form', return_value=True), \
         patch.object(runner, '_fill_listing', return_value=(5, [])), \
         patch.object(runner, '_wait_for_draft_button_ready', return_value=MagicMock()), \
         patch.object(runner, '_account_restriction', return_value=None), \
         patch.object(runner, '_dismiss_safe_overlays', return_value=None), \
         patch.object(runner, '_open_marketplace_drafts_view', return_value=True), \
         patch.object(runner, '_collect_all_draft_cards_info', return_value={}), \
         patch.object(runner, '_open_draft_creation_worker', return_value=MagicMock()), \
         patch.object(runner, '_fill_draft_creation_worker', side_effect=mock_fill_worker), \
         patch.object(runner, '_close_draft_creation_worker'), \
         patch.object(runner, '_open_draft_edit_queue', side_effect=mock_open_edit_queue), \
         patch.object(runner, '_apply_saved_draft_location_phase2', return_value=True), \
         patch.object(runner, '_location_matches_payload', return_value=True), \
         patch.object(runner, '_publish_saved_draft_phase2', side_effect=mock_publish), \
         patch.object(runner, '_check_immediate_publish_confirmation', return_value={'confirmed': False}), \
         patch.object(runner, '_poll_publish_settlement', return_value=set()), \
         patch('fbmarketsuite.automation.runner.SaveDraftCapture', lambda *a, **kw: fast_capture(MagicMock())):

        result = runner._run_two_phase_drafts(
            mock_page, req, payloads, 'https://www.facebook.com/marketplace/create/item', 'no-dup-run', 'DRAFT_PUBLISH'
        )

        assert len(publish_clicks) == 1
        assert result.details['publish_unconfirmed'] == 1
        assert result.details.get('published_verified', 0) == 0
        assert result.status == 'partial_failed'


# ==============================================================================
# TEST 11: Stale Historical Job Normalization on Snapshot / Startup
# ==============================================================================
def test_stale_historical_jobs_normalized_to_incomplete_on_snapshot():
    with patch('fbmarketsuite.storage.workspace_storage.WorkspaceStorage.load_jobs', return_value=[
        {'id': 'job-old-1', 'job_type': 'create_drafts', 'status': 'running', 'message': 'Running...'},
        {'id': 'job-old-2', 'job_type': 'create_drafts', 'status': 'ready', 'message': ''},
        {'id': 'job-old-3', 'job_type': 'create_drafts', 'status': 'completed', 'message': 'Done'}
    ]):
        from fbmarketsuite.ipc.flutter_host import FlutterApiService
        dashboard = FlutterApiService.dashboard()
        assert dashboard['metrics']['runningTasks'] == 0

        jobs = FlutterApiService.jobs()
        job1 = next(j for j in jobs if j['id'] == 'job-old-1')
        job2 = next(j for j in jobs if j['id'] == 'job-old-2')
        job3 = next(j for j in jobs if j['id'] == 'job-old-3')

        assert job1['status'] == 'Incomplete'
        assert 'Interrupted' in job1['message']
        assert job2['status'] == 'Incomplete'
        assert job3['status'] == 'Completed'


def test_active_in_process_job_retains_running_state():
    with patch('fbmarketsuite.storage.workspace_storage.WorkspaceStorage.load_jobs', return_value=[
        {'id': 'job-active-1', 'job_type': 'create_drafts', 'status': 'running', 'message': 'Processing'}
    ]), patch('fbmarketsuite.ipc.flutter_host.AUTOMATION_CONTROLLER.snapshot', return_value={
        'running': True, 'job_id': 'job-active-1', 'stage': 'Drafts'
    }):
        from fbmarketsuite.ipc.flutter_host import FlutterApiService
        dashboard = FlutterApiService.dashboard()
        assert dashboard['metrics']['runningTasks'] == 1

        jobs = FlutterApiService.jobs()
        assert jobs[0]['status'] == 'Running'
        assert jobs[0]['message'] == 'Processing'

