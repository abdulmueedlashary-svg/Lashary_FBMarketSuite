mod commands;

use std::sync::atomic::Ordering;
use std::sync::Arc;
use std::time::Duration;

use chrono::{DateTime, Datelike, FixedOffset, Local};
use tauri::menu::{MenuBuilder, MenuItemBuilder};
use tauri::tray::{MouseButton, MouseButtonState, TrayIconBuilder, TrayIconEvent};
use tauri::{Emitter, Manager, RunEvent, WindowEvent};

use commands::AppState;

fn resolve_schedule_time(timezone: &str, now_local: DateTime<Local>) -> DateTime<FixedOffset> {
    let tz = timezone.trim().to_ascii_lowercase();
    if tz.is_empty() || tz == "local" {
        return now_local.fixed_offset();
    }
    let offset_mins: Option<i32> = match tz.as_str() {
        "utc" | "gmt" => Some(0),
        "america/new_york" | "est" | "us/eastern" => Some(-5 * 60),
        "edt" => Some(-4 * 60),
        "america/chicago" | "cst" | "us/central" => Some(-6 * 60),
        "cdt" => Some(-5 * 60),
        "america/denver" | "mst" | "us/mountain" => Some(-7 * 60),
        "mdt" => Some(-6 * 60),
        "america/los_angeles" | "pst" | "us/pacific" => Some(-8 * 60),
        "pdt" => Some(-7 * 60),
        "asia/karachi" | "pkt" => Some(5 * 60),
        "asia/dubai" | "gst" => Some(4 * 60),
        "europe/london" | "bst" => Some(60),
        other => {
            let trimmed = other.strip_prefix("utc").or_else(|| other.strip_prefix("gmt")).unwrap_or(other).trim();
            if let Some(sign) = trimmed.chars().next().filter(|c| *c == '+' || *c == '-') {
                let mult = if sign == '-' { -1 } else { 1 };
                let rest = &trimmed[1..];
                if let Some((hh, mm)) = rest.split_once(':') {
                    let h = hh.parse::<i32>().ok();
                    let m = mm.parse::<i32>().ok();
                    h.zip(m).map(|(hv, mv)| mult * (hv * 60 + mv))
                } else {
                    rest.parse::<i32>().ok().map(|hv| mult * hv * 60)
                }
            } else {
                None
            }
        }
    };
    if let Some(mins) = offset_mins {
        if let Some(fixed) = FixedOffset::east_opt(mins * 60) {
            return now_local.with_timezone(&fixed);
        }
    }
    now_local.fixed_offset()
}

fn bring_main_window_to_front(app: &tauri::AppHandle) {
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.unminimize();
        let _ = win.show();
        let _ = win.set_focus();
    }
}

pub fn run() {
    omniseller_core::integrity::apply_startup_hardening();
    let state = AppState::init().expect("Failed initializing MarketDesk Rust database/auth state");

    // Log unhandled panics into SQLite and record sanitized crash audit when telemetry is opted in.
    let db_panic = Arc::clone(&state.db);
    let default_hook = std::panic::take_hook();
    std::panic::set_hook(Box::new(move |info| {
        let msg = format!("Unhandled host panic: {info}");
        db_panic.append_log("ERROR", "panic", &msg);
        let opted_in = db_panic
            .load_settings()
            .get("telemetry_opted_in")
            .and_then(|v| v.as_bool())
            .unwrap_or(true);
        if opted_in {
            let report = omniseller_services::build_sanitized_report(
                "host_panic",
                &msg,
                "",
                serde_json::json!({ "source": "panic_hook" }),
                "Captured automatically on panic.",
                true,
            );
            omniseller_services::record_local_telemetry_audit(&report);
        }
        default_hook(info);
    }));

    tauri::Builder::default()
        .manage(state)
        .plugin(tauri_plugin_single_instance::init(|app, _args, _cwd| {
            bring_main_window_to_front(app);
        }))
        .setup(|app| {
            // System Tray icon with Show / Stop Active Run / Quit actions.
            let show_item = MenuItemBuilder::with_id("show", "Show MarketDesk").build(app)?;
            let stop_item = MenuItemBuilder::with_id("stop", "Stop Active Automation").build(app)?;
            let quit_item = MenuItemBuilder::with_id("quit", "Quit MarketDesk").build(app)?;
            let tray_menu = MenuBuilder::new(app)
                .items(&[&show_item, &stop_item, &quit_item])
                .build()?;

            let mut tray_builder = TrayIconBuilder::with_id("main-tray")
                .menu(&tray_menu)
                .tooltip("MarketDesk — Lashary Softwares")
                .show_menu_on_left_click(false)
                .on_menu_event(|app_handle, event| match event.id().as_ref() {
                    "show" => bring_main_window_to_front(app_handle),
                    "stop" => {
                        let st = app_handle.state::<AppState>();
                        let _ = commands::cancel_active_automation(app_handle, &st);
                    }
                    "quit" => {
                        let st = app_handle.state::<AppState>();
                        st.quitting.store(true, Ordering::SeqCst);
                        let _ = commands::cancel_active_automation(app_handle, &st);
                        st.autoclicker.stop();
                        commands::close_all_browsers(&st);
                        app_handle.exit(0);
                    }
                    _ => {}
                })
                .on_tray_icon_event(|tray, event| {
                    if let TrayIconEvent::Click {
                        button: MouseButton::Left,
                        button_state: MouseButtonState::Up,
                        ..
                    } = event
                    {
                        bring_main_window_to_front(tray.app_handle());
                    }
                });

            if let Some(icon) = app.default_window_icon().cloned() {
                tray_builder = tray_builder.icon(icon.clone());
                // Force-set the live window taskbar icon (WM_SETICON) so Windows never shows a stale icon!
                if let Some(win) = app.get_webview_window("main") {
                    let _ = win.set_icon(icon);
                }
            }
            let _ = tray_builder.build(app)?;

            // Forward live CDP worker focus events to the UI Dashboard Focus Strip.
            let focus_handle = app.handle().clone();
            omniseller_cdp::register_focus_listener(move |ev| {
                let _ = focus_handle.emit("automation://focus", ev);
            });

            // Forward live Ruflo Multi-Agent Cursor events (`Aria`, `Kira`, `Atlas`, `Milo`, `Nova`, `Sora`, `Vex`, `Kai`, `Lyra`, `Orin`).
            let cursor_handle = app.handle().clone();
            omniseller_services::register_swarm_cursor_listener(move |ev| {
                let _ = cursor_handle.emit("swarm://cursor", ev);
            });

            // Forward detached background OpenField Studio job updates (`studio://job-updated`).
            let studio_handle = app.handle().clone();
            omniseller_services::register_studio_job_listener(move |job| {
                let _ = studio_handle.emit("studio://job-updated", job);
            });

            // Forward persistent Atelier v2.7 Cinema/DAG Production job updates (`production://job-updated`).
            let prod_handle = app.handle().clone();
            omniseller_services::register_production_job_listener(move |job| {
                let _ = prod_handle.emit("production://job-updated", job);
            });

            // Recover any jobs interrupted by an unexpected crash or Windows restart into a safe resumable state.
            let st_init = app.state::<AppState>();
            if let Ok(recovered) = st_init.db.recover_interrupted_jobs_on_startup() {
                if recovered > 0 {
                    let _ = st_init.db.push_notification(
                        "rendering",
                        "high",
                        "Interrupted production recovered",
                        &format!("{recovered} production job(s) paused cleanly after restart and are ready to resume."),
                        "startup_job_recovery",
                        "Open Productions",
                        "active_productions",
                        serde_json::json!({ "recovered": recovered }),
                    );
                }
            }

            // Restore persisted window geometry safely clamped inside currently connected monitors (DPI/multi-monitor safe).
            if let Some(win) = app.get_webview_window("main") {
                let s = st_init.db.load_settings();
                if let (Some(w), Some(h)) = (
                    s.get("win_w").and_then(|v| v.as_u64()),
                    s.get("win_h").and_then(|v| v.as_u64()),
                ) {
                    let safe_w = (w as u32).clamp(1080, 3840);
                    let safe_h = (h as u32).clamp(680, 2160);
                    let _ = win.set_size(tauri::Size::Physical(tauri::PhysicalSize::new(safe_w, safe_h)));
                    if let (Some(x), Some(y)) = (
                        s.get("win_x").and_then(|v| v.as_i64()),
                        s.get("win_y").and_then(|v| v.as_i64()),
                    ) {
                        // Validate restored coordinates fall inside at least one currently connected monitor.
                        if let Ok(monitors) = win.available_monitors() {
                            let on_screen = monitors.iter().any(|m| {
                                let pos = m.position();
                                let sz = m.size();
                                x >= pos.x as i64 - 80
                                    && y >= pos.y as i64 - 40
                                    && x < (pos.x as i64 + sz.width as i64 - 160)
                                    && y < (pos.y as i64 + sz.height as i64 - 120)
                            });
                            if on_screen {
                                let _ = win.set_position(tauri::Position::Physical(tauri::PhysicalPosition::new(x as i32, y as i32)));
                            } else {
                                let _ = win.center();
                            }
                        }
                    }
                }
            }

            // Forward live Aria streaming tool/thinking step traces (`aria://turn-step`).
            let step_handle = app.handle().clone();
            omniseller_services::register_turn_step_listener(move |ev| {
                let _ = step_handle.emit("aria://turn-step", ev);
            });

            // Detect `--autostart` silent boot flag (starts cleanly in System Tray without flashing window).
            let launched_via_autostart = std::env::args().any(|a| a.eq_ignore_ascii_case("--autostart"));

            // Safety fallback to reveal main window unless started silently with Windows (`--autostart`).
            let show_handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                tokio::time::sleep(Duration::from_millis(900)).await;
                if let Some(win) = show_handle.get_webview_window("main") {
                    if !launched_via_autostart && !win.is_visible().unwrap_or(true) {
                        let _ = win.show();
                    }
                    if launched_via_autostart {
                        let _ = show_handle.emit("aria://autostart-ready", serde_json::json!({ "autostart": true }));
                    }
                }
            });

            // Isolated Background Auto-Inbox Supervisor (yields to active campaigns, isolated fast worker model).
            let inbox_handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                let mut tick = tokio::time::interval(Duration::from_secs(60));
                let mut minutes_elapsed: u32 = 0;
                loop {
                    tick.tick().await;
                    minutes_elapsed = minutes_elapsed.saturating_add(1);
                    let st = inbox_handle.state::<AppState>();
                    if st.quitting.load(Ordering::Acquire) {
                        break;
                    }
                    let cfg = omniseller_services::load_auto_inbox_config(&st.db);
                    if !cfg.enabled || minutes_elapsed < cfg.interval_minutes.max(2) {
                        continue;
                    }
                    minutes_elapsed = 0;
                    let sess = st.auth.auth_session(false).await;
                    if !sess.signed_in || !sess.license_allowed {
                        continue;
                    }
                    if let Ok(replied) = commands::execute_auto_inbox_sweep(&st).await {
                        if replied > 0 {
                            let _ = inbox_handle.emit(
                                "aria://auto-inbox-update",
                                serde_json::json!({ "replied": replied }),
                            );
                        }
                    }
                }
            });

            // Live OS & Chrome worker telemetry emitter (0.5s or 1.0s cadence, auto-paused while hidden in tray).
            let telemetry_handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                loop {
                    let st = telemetry_handle.state::<AppState>();
                    if st.quitting.load(Ordering::Acquire) {
                        break;
                    }
                    let interval_ms = st.telemetry_interval_ms.load(Ordering::Relaxed).clamp(500, 5000);
                    tokio::time::sleep(Duration::from_millis(interval_ms)).await;

                    let visible = telemetry_handle
                        .get_webview_window("main")
                        .map(|w| w.is_visible().unwrap_or(false) && !w.is_minimized().unwrap_or(false))
                        .unwrap_or(false);
                    if !visible {
                        continue;
                    }
                    let pids = omniseller_cdp::active_browser_worker_pids();
                    if let Ok(payload) = tokio::task::spawn_blocking(move || {
                        omniseller_services::scheduler::system_telemetry_snapshot_with_workers(&pids)
                    })
                    .await
                    {
                        let _ = telemetry_handle.emit("telemetry://system", payload);
                    }
                }
            });

            // Background Campaign Scheduler ticker (race-free single timestamp & atomic guard).
            let handle = app.handle().clone();
            tauri::async_runtime::spawn(async move {
                let mut ticker = tokio::time::interval(Duration::from_secs(30));
                loop {
                    ticker.tick().await;
                    let state = handle.state::<AppState>();
                    let schedules = state.db.load_schedules();
                    let now_local = Local::now();
                    let mut updated = false;
                    let mut next_schedules = schedules;

                    for sched in next_schedules.iter_mut() {
                        if !sched.enabled {
                            continue;
                        }
                        let sched_now = resolve_schedule_time(&sched.timezone, now_local);
                        let now_hhmm = sched_now.format("%H:%M").to_string();
                        let today = sched_now.format("%Y-%m-%d").to_string();
                        let weekday_num = sched_now.weekday().number_from_monday() as i32;

                        if !sched.target_date.trim().is_empty() && sched.target_date.trim() != today {
                            continue;
                        }
                        if sched.target_time.trim() != now_hhmm {
                            continue;
                        }
                        if sched.schedule_type != "once"
                            && !sched.weekdays.is_empty()
                            && !sched.weekdays.contains(&weekday_num)
                        {
                            continue;
                        }
                        if sched.last_run.starts_with(&today) {
                            continue;
                        }

                        let sess = state.auth.auth_session(false).await;
                        if !sess.signed_in || !sess.license_allowed {
                            sched.last_result = "Blocked: License required".into();
                            updated = true;
                            continue;
                        }

                        let db = Arc::clone(&state.db);
                        let camp_id = sched.campaign_id.clone();
                        let prep = tokio::task::spawn_blocking(move || -> Result<Option<_>, String> {
                            let camps = db.load_campaigns()?;
                            let Some(camp) = camps.into_iter().find(|c| c.id == camp_id && c.enabled) else {
                                return Ok(None);
                            };
                            let mut accs = Vec::new();
                            for id in &camp.account_ids {
                                if let Ok(Some(acc)) = db.get_decrypted_account(id) {
                                    accs.push(acc);
                                }
                            }
                            let groups = db.load_listing_groups()?;
                            let items = groups
                                .into_iter()
                                .find(|g| g.name == camp.group_name)
                                .map(|g| commands::extract_listing_items_allocated(&db, &g))
                                .unwrap_or_default();
                            Ok(Some((camp, accs, items)))
                        })
                        .await;

                        let Ok(Ok(Some((camp, accs, items)))) = prep else {
                            continue;
                        };
                        if accs.is_empty() {
                            sched.last_result = "Skipped: No valid accounts".into();
                            updated = true;
                            continue;
                        }

                        let settings = state.db.load_settings();
                        let threads = commands::resolve_plan_thread_limit(&sess, &settings);

                        match commands::spawn_automation_run(
                            handle.clone(),
                            Arc::clone(&state.db),
                            Arc::clone(&state.automation),
                            Arc::clone(&state.cancel_token),
                            accs,
                            items,
                            camp.mode.clone(),
                            camp.group_name.clone(),
                            true,
                            threads,
                        ) {
                            Ok(_) => {
                                sched.last_run = format!("{today}T{now_hhmm}:00");
                                if sched.schedule_type == "once" {
                                    sched.enabled = false;
                                }
                                sched.last_result = format!("Running {}", camp.name);
                                state.db.append_log(
                                    "INFO",
                                    "scheduler",
                                    &format!("Schedule '{}' launched campaign '{}'.", sched.name, camp.name),
                                );
                            }
                            Err(err) => {
                                sched.last_result = format!("Deferred: {err}");
                            }
                        }
                        updated = true;
                    }

                    if updated {
                        let _ = state.db.save_schedules(&next_schedules);
                    }
                }
            });
            Ok(())
        })
        .on_window_event(|window, event| {
            if window.label() == "main" {
                if let WindowEvent::CloseRequested { api, .. } = event {
                    let st = window.app_handle().state::<AppState>();
                    // Persist last valid window size & position cleanly before hide/close
                    if let (Ok(pos), Ok(size)) = (window.outer_position(), window.outer_size()) {
                        if size.width >= 800 && size.height >= 500 && pos.x > -10000 && pos.y > -10000 {
                            let _ = st.db.save_settings(serde_json::json!({
                                "win_x": pos.x,
                                "win_y": pos.y,
                                "win_w": size.width,
                                "win_h": size.height,
                            }));
                        }
                    }
                    let minimize = st
                        .db
                        .load_settings()
                        .get("minimize_to_tray")
                        .and_then(|v| v.as_bool())
                        .unwrap_or(true);
                    let background_work_active =
                        omniseller_services::active_background_studio_jobs() > 0
                            || omniseller_services::active_aria_turns() > 0
                            || st
                                .automation
                                .lock()
                                .map(|a| a.running)
                                .unwrap_or(false);
                    // Never kill an active video generation, Aria turn, or posting run on window X!
                    if (minimize || background_work_active) && !st.quitting.load(Ordering::Acquire) {
                        api.prevent_close();
                        let _ = window.hide();
                    }
                }
            }
        })
        .invoke_handler(tauri::generate_handler![
            commands::app_ready,
            commands::get_snapshot,
            commands::get_listing_group_detail,
            commands::auth_sign_in,
            commands::auth_sign_up,
            commands::auth_sign_in_google,
            commands::auth_reset_password,
            commands::auth_sign_out,
            commands::save_account,
            commands::delete_account,
            commands::create_account_group,
            commands::test_proxies_batch,
            commands::test_accounts_proxies,
            commands::open_account_cdp,
            commands::sync_account_session_cmd,
            commands::save_listing_group,
            commands::delete_listing_group,
            commands::load_demo_pack,
            commands::save_campaign,
            commands::delete_campaign,
            commands::save_schedule,
            commands::delete_schedule,
            commands::get_collision_telemetry,
            commands::validate_automation,
            commands::start_automation,
            commands::stop_automation,
            commands::get_detect_browsers,
            commands::get_system_telemetry,
            commands::set_telemetry_interval_ms,
            commands::save_settings,
            commands::test_ai_connection,
            commands::generate_ai_content,
            commands::spin_spintax_cmd,
            commands::fancy_fonts_cmd,
            commands::score_listing_cmd,
            commands::scan_duplicate_images_cmd,
            commands::generate_image_variations_cmd,
            commands::decode_vin_cmd,
            commands::import_product_url_cmd,
            commands::autoclicker_status,
            commands::autoclicker_start,
            commands::autoclicker_stop,
            commands::clean_maintenance,
            commands::get_logs,
            commands::search_locations,
            commands::sms_get_balance,
            commands::sms_order_number,
            commands::sms_check_code,
            commands::scan_auto_reply_inbox,
            commands::run_group_suite_action,
            commands::close_account_cdp,
            commands::active_browser_ids,
            commands::import_cookie_session,
            commands::auth_demo_activate,
            commands::reply_auto_reply_thread,
            commands::radars_snapshot,
            commands::add_hunted_lead_cmd,
            commands::audit_ghosting_live,
            commands::preview_generated_identity,
            commands::video_library,
            commands::render_video_slideshow,
            commands::speak_alert,
            commands::location_preflight,
            commands::pick_image_files,
            commands::pick_browser_executable_file,
            commands::browse_image_folder,
            commands::hunt_group_leads_live,
            commands::dispatch_recovery_touches,
            commands::warmup_account_live,
            commands::create_fb_account_cdp_cmd,
            commands::load_facebook_drafts_cmd,
            commands::auth_resend_verification,
            commands::auth_check_verified,
            commands::auth_register_device,
            commands::auth_list_plans,
            commands::auth_get_offers_cmd,
            commands::auth_select_plan,
            commands::get_broadcast_notice,
            commands::scrape_marketplace_listings,
            commands::generate_totp_cmd,
            commands::ppc_list_state,
            commands::ppc_create_campaign_cmd,
            commands::ppc_delete_campaign_cmd,
            commands::ppc_generate_ad_cmd,
            commands::ppc_record_call_cmd,
            commands::analyze_buyer_message_cmd,
            commands::validate_ai_reply_cmd,
            commands::run_organic_engagement_cmd,
            commands::get_group_posts_history_cmd,
            commands::get_analytics_summary_cmd,
            commands::run_diagnostics_cmd,
            commands::self_heal_system_cmd,
            commands::support_list_messages_cmd,
            commands::support_send_message_cmd,
            commands::ai_fetch_models_cmd,
            commands::ai_test_benchmark_cmd,
            commands::ai_generate_listing_cmd,
            commands::ai_photos_to_listing_cmd,
            commands::ai_generate_comments_cmd,
            commands::ai_generate_images_cmd,
            commands::ai_route_generate_cmd,
            commands::ai_discover_provider_models_cmd,
            commands::ai_github_device_start_cmd,
            commands::ai_github_device_poll_cmd,
            commands::ai_list_environments_cmd,
            commands::ai_save_environment_cmd,
            commands::ai_delete_environment_cmd,
            commands::ai_list_skills_cmd,
            commands::ai_save_skill_cmd,
            commands::mcp_get_status_cmd,
            commands::mcp_install_client_cmd,
            commands::mcp_test_handshake_cmd,
            commands::cli_detect_all_cmd,
            commands::cli_install_engine_cmd,
            commands::cli_start_login_cmd,
            commands::cli_submit_login_code_cmd,
            commands::cli_discover_models_cmd,
            commands::cli_set_active_cmd,
            commands::cli_test_prompt_cmd,
            commands::get_security_posture_cmd,
            commands::get_system_requirements_cmd,
            commands::github_registry_status_cmd,
            commands::github_registry_sync_cmd,
            commands::sync_legal_consent_cmd,
            commands::submit_bug_report_cmd,
            commands::list_telemetry_audit_cmd,
            commands::deskpilot_capture_screen_cmd,
            commands::deskpilot_history_cmd,
            commands::deskpilot_clear_cmd,
            commands::deskpilot_list_plans_cmd,
            commands::deskpilot_send_turn_cmd,
            commands::deskpilot_approve_plan_cmd,
            commands::deskpilot_stop_turn_cmd,
            commands::aria_tools_catalog_cmd,
            commands::cli_get_selection_cmd,
            commands::cli_clear_models_cache_cmd,
            commands::aria_get_greeting_cmd,
            commands::aria_voice_presets_cmd,
            commands::aria_speak_voice_cmd,
            commands::aria_memory_get_cmd,
            commands::aria_memory_upsert_cmd,
            commands::aria_memory_delete_cmd,
            commands::aria_threads_list_cmd,
            commands::aria_thread_get_cmd,
            commands::aria_thread_save_cmd,
            commands::aria_thread_delete_cmd,
            commands::autostart_get_cmd,
            commands::autostart_set_cmd,
            commands::media_pick_any_file_cmd,
            commands::media_inspect_video_cmd,
            commands::media_inspect_audio_cmd,
            commands::studio_templates_cmd,
            commands::studio_generate_project_cmd,
            commands::studio_synthesize_music_cmd,
            commands::studio_save_export_cmd,
            commands::studio_list_exports_cmd,
            commands::studio_delete_export_cmd,
            commands::studio_toolchain_status_cmd,
            commands::studio_render_blender_cmd,
            commands::openfield_catalog_cmd,
            commands::openfield_music_tracks_cmd,
            commands::openfield_render_music_cmd,
            commands::openfield_cast_list_cmd,
            commands::openfield_cast_upsert_cmd,
            commands::openfield_cast_delete_cmd,
            commands::openfield_plan_shots_cmd,
            commands::openfield_job_submit_cmd,
            commands::openfield_jobs_list_cmd,
            commands::openfield_job_delete_cmd,
            commands::openfield_active_count_cmd,
            commands::social_channels_list_cmd,
            commands::social_channel_save_cmd,
            commands::social_channel_open_login_cmd,
            commands::social_publish_post_cmd,
            commands::autopilot_pipelines_list_cmd,
            commands::autopilot_pipeline_save_cmd,
            commands::autopilot_pipeline_delete_cmd,
            commands::autopilot_schedule_week_cmd,
            commands::brand_kit_get_cmd,
            commands::brand_kit_save_cmd,
            commands::calendar_queue_list_cmd,
            commands::calendar_queue_upsert_cmd,
            commands::calendar_queue_delete_cmd,
            commands::auto_inbox_config_get_cmd,
            commands::auto_inbox_config_save_cmd,
            commands::auto_inbox_log_cmd,
            commands::auto_inbox_run_once_cmd,
            commands::swarm_roster_cmd,
            commands::ram_budget_get_cmd,
            commands::ram_max_agents_set_cmd,
            commands::scene_program_compile_cmd,
            commands::voice_transcribe_wav_cmd,
            commands::voice_prepare_summary_cmd,
            commands::desktop_list_windows_cmd,
            commands::desktop_uia_map_cmd,
            commands::desktop_inspect_live_cmd,
            commands::computer_use_run_cmd,
            commands::computer_use_abort_cmd,
            commands::computer_use_status_cmd,
            commands::pinterest_search_cmd,
            commands::scan_folder_images_cmd,
            commands::import_product_subfolders_cmd,
            commands::export_listings_backup_cmd,
            commands::restore_listings_backup_cmd,
            commands::ai_generate_scratch_variations_cmd,
            commands::ai_auto_fulfill_catalog_cmd,
            commands::open_external_url,
            commands::atelier_notifications_list_cmd,
            commands::atelier_notification_push_cmd,
            commands::atelier_notification_mark_read_cmd,
            commands::atelier_notifications_mark_all_read_cmd,
            commands::atelier_notification_dismiss_cmd,
            commands::atelier_notification_snooze_cmd,
            commands::atelier_ai_crew_list_cmd,
            commands::atelier_ai_crew_upsert_cmd,
            commands::atelier_ai_crew_delete_cmd,
            commands::atelier_ai_crew_apply_preset_cmd,
            commands::atelier_production_jobs_list_cmd,
            commands::atelier_production_tasks_list_cmd,
            commands::atelier_production_job_set_status_cmd,
            commands::atelier_blender_status_cmd,
            commands::atelier_blender_rpc_cmd,
            commands::atelier_blender_open_gui_cmd,
            commands::atelier_cinema_estimate_cmd,
            commands::atelier_cinema_run_production_cmd,
            commands::atelier_cinema_projects_list_cmd,
            commands::atelier_qa_issues_list_cmd,
            commands::atelier_qa_issue_upsert_cmd,
            commands::atelier_editor_timelines_list_cmd,
            commands::atelier_editor_timeline_save_cmd,
            commands::atelier_editor_title_presets_cmd,
            commands::atelier_editor_export_otio_cmd,
            commands::atelier_editor_render_timeline_cmd,
            commands::atelier_media_validate_cmd,
            commands::atelier_assets_list_cmd,
            commands::atelier_asset_upsert_cmd,
            commands::atelier_asset_delete_cmd,
            commands::atelier_polyhaven_search_cmd,
            commands::atelier_listing_folders_list_cmd,
            commands::atelier_listing_folder_upsert_cmd,
            commands::atelier_listing_folder_delete_cmd,
            commands::atelier_listing_group_rename_cmd,
            commands::atelier_downloads_list_cmd,
            commands::atelier_download_verified_cmd,
            commands::atelier_check_updates_cmd,
            commands::atelier_open_folder_cmd,
        ])
        .build(tauri::generate_context!())
        .expect("error while building MarketDesk Tauri application")
        .run(|app_handle, event| {
            if let RunEvent::Exit = event {
                let state = app_handle.state::<AppState>();
                state.quitting.store(true, Ordering::SeqCst);
                omniseller_services::abort_computer_use();
                omniseller_services::shutdown_blender_bridge();
                let _ = commands::cancel_active_automation(app_handle, &state);
                state.autoclicker.stop();
                commands::close_all_browsers(&state);
            }
        });
}
