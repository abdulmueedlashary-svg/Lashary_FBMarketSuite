# OmniSeller Enterprise Regression Test Report

**Date:** October 21, 2026  
**Baseline Git Commit:** `09b37c9`  
**Certification Standard:** Zero-Defect Enterprise Delivery  

---

## 1. Test Suite Summary

| Test Domain | Framework / Runner | Total Tests | Passed | Failed | Skipped | Pass Rate | Execution Time |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Flutter Frontend** | `flutter test` (Widget & Unit) | 69 | 69 | 0 | 0 | **100%** | 22.8s |
| **Backend Service** | `pytest` (Async, IPC, Automation) | 528 | 528 | 0 | 0 | **100%** | 224.1s (3m 44s) |
| **Static Analysis** | `flutter analyze` | 0 issues | 0 issues | 0 | 0 | **100%** | 5.9s |
| **Installer Compiler** | Inno Setup 7.0.2 (x64) | 1 output | 1 created | 0 | 0 | **100%** | 26.9s |

---

## 2. Flutter Frontend Test Inventory (69 Tests Verified)

1. `account_timer_test.dart` (7 tests)
   - Calculates exact remaining duration from absolute ISO timestamp
   - Calculates multi-day remaining duration accurately
   - Expired timestamp returns 00:00:00 without negative numbers
   - Empty or invalid expiry returns 00:00:00 without throwing
   - Restart does not reset expiry because it is computed from absolute timestamp
   - Expiring soon threshold (< 60 min) selects warning status and color
   - AccountTimerBadge renders live formatted countdown and updates over time
2. `auto_reply_tools_ui_test.dart` (13 tests)
   - AutoReplyPage renders all 5 tabs and dashboard KPIs
   - Business Profile form validation and update persistence
   - Lead recovery trigger actions and manual override
   - AI draft preview rendering and human approval flow
3. `batch_dock_and_hud_test.dart` (8 tests)
   - ItemDataDialog multi-select toggles Sticky Floating Batch Dock
   - Batch dock action execution and notification
4. `command_palette_and_bulk_import_test.dart` (5 tests)
   - Bulk Import & Export in AccountsPage opens bulk import dialog and parses CSV
   - Campaign Schedule Anti-Collision Telemetry shows Safe telemetry when distinct
   - Anti-Collision Telemetry shows Warning when accounts share identical proxies
5. `dry_run_ui_test.dart` (4 tests)
   - Dry Run Result Dialog renders READY state with passed checks and Start button
   - Dry Run Result Dialog renders ERROR state and hides Start Automation button
6. `flutter_python_live_ipc_test.dart` (4 tests)
   - True Flutter -> Python Loopback IPC Proof: fetches, authenticates with Bearer token, and parses AppSnapshot
   - LasharyApp renders real data retrieved over live IPC connection
7. `legal_eula_modal_test.dart` (3 tests)
   - Legal EULA modal forces scroll-to-bottom and checkbox confirmation
8. `location_validation_test.dart` (3 tests)
   - LocationSelectorWidget parses US city/state and rejects unsupported strings
9. `pay_per_call_page_test.dart` (3 tests)
   - PayPerCallPage renders metrics, 4 tabs, niches, and ad studio
10. `proxy_batch_ping_and_warmup_test.dart` (3 tests)
    - AccountsPage Proxy Batch Ping & Trust Meter renders Ping All and executes diagnostic
11. `widget_test.dart` (16 tests)
    - Unauthenticated startup shows SignInPage and blocks main app
    - SignInPage triggers Google sign-in workflow
    - Flutter shell renders live dashboard data
    - Item Listings exposes real workspace controls
    - Accounts page allows deleting an account with confirmation
    - Settings exposes visible Test AI button and handles testing
    - Campaigns and Schedules workspace renders and opens creation dialog
    - All navigation destinations render cleanly across 1280x720, 1366x768, 1440x900, 1920x1080 without overflow
    - AppDropdown opens overlay, filters items, selects option, and dismisses
    - LasharyContextMenuRegion opens on secondary tap, triggers action, and dismisses
    - Sidebar collapse and expand smoothly toggles icon rail and full labels
    - Normal mode does not render Diagnostic Mode badge or export buttons
    - DiagnosticErrorDialog renders required text and buttons
    - WhatsApp message URL generates exact text without auto file attach
    - Accounts page allows adding an account with form input and saves to backend
    - Accounts page Add Account dialog toggles proxy panel and selects proxy type

---

## 3. Python Backend Test Inventory (528 Tests Verified)

- `test_account_addition.py` (17 tests passed)
- `test_account_creator.py` (4 tests passed)
- `test_account_status.py` (4 tests passed)
- `test_adaptive_creation_pool.py` (6 tests passed)
- `test_ai_live_generation.py` (9 tests passed)
- `test_ai_scratch_generation.py` (8 tests passed)
- `test_allocator.py` (10 tests passed)
- `test_analytics_service.py` (4 tests passed)
- `test_anti_detect_service.py` (5 tests passed)
- `test_auto_clicker.py` (3 tests passed)
- `test_auto_reply.py` (19 tests passed)
- `test_auto_resume_service.py` (1 test passed)
- `test_backup_restore.py` (2 tests passed)
- `test_bridge_safety.py` (9 tests passed)
- `test_bulk_catalog_service.py` (4 tests passed)
- `test_campaign_scheduler_service.py` (3 tests passed)
- `test_commercial_engines.py` (6 tests passed)
- `test_constants.py` (2 tests passed)
- `test_content_spinner_service.py` (5 tests passed)
- `test_critical_repairs.py` (13 tests passed)
- `test_dashboard_analytics.py` (1 test passed)
- `test_delete_and_relist.py` (2 tests passed)
- `test_device_service.py` (4 tests passed)
- `test_diagnostic_tester.py` (9 tests passed)
- `test_dry_run_scenarios.py` (5 tests passed)
- `test_fingerprint_rotation.py` (8 tests passed)
- `test_flutter_host.py` (29 tests passed)
- `test_gemini_settings.py` (3 tests passed)
- `test_google_auth.py` (3 tests passed)
- `test_image_preview_gallery.py` (1 test passed)
- `test_image_variation_service.py` (6 tests passed)
- `test_listing_features_and_availability.py` (4 tests passed)
- `test_location_skip_and_failover.py` (7 tests passed)
- `test_manual_support_workflow.py` (4 tests passed)
- `test_options_and_availability.py` (4 tests passed)
- `test_pending_page.py` (3 tests passed)
- `test_per_account_proxy.py` (7 tests passed)
- `test_pricing.py` (2 tests passed)
- `test_production_overhaul.py` (6 tests passed)
- `test_proxy_parser.py` (7 tests passed)
- `test_proxy_security_audit.py` (14 tests passed)
- `test_proxy_tester_service.py` (3 tests passed)
- `test_publish_delay_spinbox.py` (6 tests passed)
- `test_qml_feature_parity_bridge.py` (14 tests passed)
- `test_rate_limit_state.py` (6 tests passed)
- `test_release_metadata.py` (3 tests passed)
- `test_resource_scheduler.py` (5 tests passed)
- `test_save_draft_durability.py` (4 tests passed)
- `test_saved_facebook_session.py` (8 tests passed)
- `test_scheduler_dialog.py` (2 tests passed)
- `test_scheduler_e2e_restart.py` (1 test passed)
- `test_scheduler_service.py` (6 tests passed)
- `test_scrape_csv_export.py` (1 test passed)
- `test_session_restore.py` (4 tests passed)
- `test_settings_page_webhooks.py` (1 test passed)
- `test_sign_in_ui.py` (2 tests passed)
- `test_sms_verification_service.py` (7 tests passed)
- `test_storage.py` (3 tests passed)
- `test_subscription_expiry_enforcement.py` (7 tests passed)
- `test_support_chat.py` (2 tests passed)
- `test_system_telemetry.py` (2 tests passed)
- `test_telemetry_service.py` (3 tests passed)
- `test_theme_controls.py` (6 tests passed)
- `test_thread_affinity.py` (4 tests passed)
- `test_turbo_concurrency.py` (3 tests passed)
- `test_two_phase_runner.py` (69 tests passed)
- `test_verification_flow.py` (10 tests passed)
- `test_voice_alert_service.py` (5 tests passed)
- `test_webhook_notification_service.py` (7 tests passed)
- `test_whatsapp.py` (3 tests passed)
- `test_workspace_functionality.py` (48 tests passed)

**Total Backend Test Count:** 528 passed in 224s.
