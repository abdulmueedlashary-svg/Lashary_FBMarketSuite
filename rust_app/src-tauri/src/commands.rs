use std::collections::HashMap;
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};

use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tauri::{AppHandle, Emitter, Manager, State};
use tokio_util::sync::CancellationToken;

use omniseller_auth::{
    get_active_offers, pricing_catalogue, ActiveOffersBundle, AuthService, SubscriptionPlanDto,
};
use omniseller_cdp::workflows::{
    audit_ghosted_listing_cdp, compute_sharded_total_steps, create_facebook_account_cdp,
    dispatch_lead_recovery_cdp, extract_live_session_cdp, hunt_group_leads_cdp,
    load_group_posts_history, open_and_sync_account_cdp, run_auto_reply_dispatch_cdp,
    run_group_suite_cdp, run_marketplace_cdp_batch, run_marketplace_sharded_batch,
    run_organic_engagement_cdp, scan_auto_reply_inbox_cdp, scrape_marketplace_listings_cdp,
    validate_dry_run, warmup_account_cdp, AutoReplyOutcome, DryRunReport,
    ScrapedMarketplaceItem, SyncSessionOutcome,
};
use omniseller_cdp::{
    active_browser_worker_pids, close_browser, detect_browsers, open_social_channel_login,
    publish_social_post_cdp, DetectedBrowsers, LaunchedBrowser, SocialPublishOutcome,
    SocialPublishRequest,
};
use omniseller_core::autostart::{get_autostart_status, set_autostart_enabled, AutostartStatus};
use omniseller_core::constants::{APP_NAME, APP_VERSION};
use omniseller_core::integrity::{security_posture_report, SecurityPostureReport};
use omniseller_core::models::{
    AccountSaveRequest, AccountSummary, AppSnapshot, AuthSessionDto, AutomationState,
    CampaignRecord, DashboardMetrics, ListingGroupSummary, ScheduleRecord,
};
use omniseller_core::proxy::{test_proxies_with_types, ProxyTestResult};
use omniseller_core::security::{generate_totp_code, open_url_in_os};
use omniseller_core::Database;
use omniseller_services::account_creator::{generate_identity, GeneratedIdentity};
use omniseller_services::autoclicker::{AutoClickerEngine, AutoClickerStatus};
use omniseller_services::content::{all_fancy_fonts, score_listing_content, spin_variations, ListingQualityScore};
use omniseller_services::media::{
    generate_image_variations_with_watermark, scan_duplicate_images, DuplicateScanReport,
    ImageVariationResult,
};
use omniseller_services::media_studio::{
    detect_ffmpeg, load_video_library, render_slideshow_video, speak_voice_alert, AIVideoRecord,
};
use omniseller_services::radars::{
    add_hunted_lead, add_hunted_leads_batch, enroll_recovery_threads, load_ghosting_audits,
    load_hunted_leads, load_recovery_threads, save_ghosting_audit, HuntedLead,
    ListingVisibilityAudit,
};
use omniseller_services::scheduler::{
    compute_collision_telemetry, dispatch_completion_notifications, generate_ai_completion,
    system_telemetry_snapshot_with_workers, CollisionTelemetry,
};
use omniseller_services::sms::{SmsBalanceResponse, SmsClient, SmsCodeResponse, SmsOrderResponse};
use omniseller_services::{
    abort_computer_use, active_aria_turns, active_background_studio_jobs, active_selector_patches,
    allocate_descriptions, allocate_images, allocate_locations, allocate_tags,
    analyze_buyer_message, analyze_photos_to_listing_routed, append_auto_inbox_log,
    aria_tool_catalog_live, begin_cancellable_turn_with_id, benchmark_ai_models,
    build_code_studio_project, build_openfield_catalog, build_sanitized_report,
    build_time_of_day_greeting, cancel_active_turn, capture_primary_screen_ram,
    capture_window_uia_map, check_and_record_thread_rate_limit, clear_cli_models_cache,
    clear_deskpilot_history, compile_scene_program_with_ai, compute_message_dedup_hash,
    computer_use_status_json, create_ppc_campaign, curated_cloudflare_models,
    curated_github_models, curated_showcase_templates, decode_vin_nhtsa, delete_autopilot_pipeline,
    delete_calendar_item, delete_creator_export, delete_environment, delete_memory_preference,
    delete_ppc_campaign, delete_studio_cast, delete_studio_job, delete_thread_record,
    detect_all_cli_engines, discover_cli_models, draft_isolated_auto_reply,
    evaluate_system_requirements, export_agent_skills_bundle, fetch_available_models,
    fetch_openrouter_models, finish_cancellable_turn, generate_engagement_comments_routed,
    generate_marketplace_listing_routed, generate_ppc_listing_ad, generate_product_images,
    get_30_day_analytics_summary, get_active_cli_selection, get_mcp_status, get_thread_record,
    has_replied_to_hash, import_product_from_url, inspect_audio_media,
    inspect_live_desktop_with_uia, inspect_studio_toolchain, inspect_video_media,
    install_cli_engine, install_mcp_client, invoke_cli_completion, kokoro_offline_pack_status,
    list_creator_exports, list_desktop_windows, list_thread_summaries, live_ram_budget_snapshot,
    load_auto_inbox_config, load_auto_inbox_log, load_autopilot_pipelines, load_brand_kit,
    load_calendar_queue, load_deskpilot_history, load_environments, load_local_telemetry_audit,
    load_ppc_campaigns, load_sharded_plans, load_skills, load_social_channels, load_studio_cast,
    load_studio_jobs, mark_replied_hash, plan_openfield_scene_shots, poll_github_device_login,
    ppc_niches, ppc_summary_metrics, prepare_spoken_summary, record_analytics_event,
    record_local_telemetry_audit, record_ppc_call_event, registry_status_summary,
    render_blender_studio_still, render_studio_music_track, route_ai_request,
    route_ai_request_with_effort, run_deskpilot_turn, run_skydive_autonomous_goal,
    run_system_diagnostics, save_active_cli_selection, save_auto_inbox_config,
    save_autopilot_pipeline, save_brand_kit, save_creator_export_file, save_environment,
    save_skill, save_social_channel, save_thread_record, scan_image_folder, schedule_pipeline_week,
    search_pinterest_visuals, send_custom_telemetry_webhook, set_user_max_ai_agents,
    should_send_deduped, start_cli_login, start_github_device_login, studio_music_catalog,
    submit_background_studio_job, submit_cli_login_code, swarm_agent_roster, sync_github_registry,
    synthesize_aria_voice, synthesize_studio_music_wav, test_mcp_handshake, transcribe_wav_base64,
    update_plan_status, upsert_calendar_item, upsert_memory_preference, upsert_studio_cast,
    validate_ai_reply, voice_presets, AgentProfile, AiBenchmarkResult, AiEnvironment, AiModelInfo,
    AriaGreetingPayload, AriaToolSpec, AssistantThreadRecord, AssistantThreadSummary,
    AudioInspectionReport, AutoInboxConfig, AutoInboxLogItem, BlenderRenderOutcome,
    CalendarQueueItem, CliCompletionResponse, CliEngineStatus, CliInstallResult, OpenFieldCatalog,
    OpenFieldSceneShot, StudioCastMember, StudioJobRecord, StudioJobRequest,
    StudioMusicRenderResult, StudioMusicTrackInfo, ThreadMessage,
    CliLoginStartResult, CliModelInfo, CliSelectionState, CodeStudioGenerateRequest,
    CodeStudioProject, ComputerUseRunReport, CreatorBrandKit, DailyAutopilotPipeline,
    DecodedVehicle, DeskPilotMemoryItem, DeskPilotTurnRequest, DeskPilotTurnResponse,
    DesktopWindowInfo, DiagnosticCheck, GeneratedListingPackage, GithubDevicePollResponse,
    GithubDeviceStartResponse, ImportedProduct, LiveRamBudget, McpInstallResult,
    McpSelfTestResult, McpStatusReport, PPCCampaign, PinterestSearchResult, ProtectedMemoryStore,
    RegistryStatusDto, RoutedAiResponse, SceneProgramV2, ScreenCaptureFrame, ShardedCampaignPlan,
    ShowcaseTemplateCard, SkillPack, SocialChannelAccount, StudioToolchainStatus, SynthesizedVoiceClip,
    SystemRequirementsReport, TelemetryReportEntry, VideoInspectionReport,
    VoiceTranscriptionResult, WindowUiaMap,
};

pub struct AppState {
    pub db: Arc<Database>,
    pub auth: Arc<AuthService>,
    pub automation: Arc<Mutex<AutomationState>>,
    pub cancel_token: Arc<Mutex<Option<CancellationToken>>>,
    pub autoclicker: Arc<AutoClickerEngine>,
    pub active_browsers: Arc<Mutex<HashMap<String, LaunchedBrowser>>>,
    pub quitting: Arc<AtomicBool>,
    pub telemetry_interval_ms: Arc<AtomicU64>,
}

impl AppState {
    pub fn init() -> Result<Self, String> {
        let db = Arc::new(Database::open_default()?);
        let auth = Arc::new(AuthService::new());
        Ok(Self {
            db,
            auth,
            automation: Arc::new(Mutex::new(AutomationState::default())),
            cancel_token: Arc::new(Mutex::new(None)),
            autoclicker: Arc::new(AutoClickerEngine::default()),
            active_browsers: Arc::new(Mutex::new(HashMap::new())),
            quitting: Arc::new(AtomicBool::new(false)),
            telemetry_interval_ms: Arc::new(AtomicU64::new(1000)),
        })
    }
}

#[derive(Debug, Clone, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutomationRunInput {
    pub account_ids: Vec<String>,
    pub listing_group: String,
    pub automation_key: String,
    #[serde(default)]
    pub headless: bool,
    #[serde(default)]
    pub dry_run: bool,
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct CleanMaintenanceResult {
    pub removed_files: u64,
    pub freed_bytes: u64,
}

async fn ensure_signed_in(state: &AppState) -> Result<AuthSessionDto, String> {
    let sess = state.auth.auth_session(false).await;
    if !sess.signed_in {
        return Err("Sign in to your OmniSeller account first.".to_string());
    }
    Ok(sess)
}

async fn ensure_licensed(state: &AppState) -> Result<AuthSessionDto, String> {
    let sess = state.auth.auth_session(false).await;
    if !sess.signed_in {
        return Err("Sign in to your OmniSeller account first.".to_string());
    }
    if !sess.license_allowed {
        return Err(sess.license_message);
    }
    Ok(sess)
}

pub fn resolve_plan_thread_limit(sess: &AuthSessionDto, settings: &Value) -> usize {
    let plan_id = sess
        .user
        .as_ref()
        .map(|u| u.plan_id.trim().to_ascii_lowercase())
        .unwrap_or_default();
    let plan_cap = pricing_catalogue()
        .into_iter()
        .find(|p| p.id == plan_id)
        .map(|p| p.concurrent_threads.max(1) as usize)
        .unwrap_or(1);
    let requested = settings
        .get("concurrent_threads")
        .or_else(|| settings.get("max_threads"))
        .and_then(|v| v.as_u64())
        .map(|v| v as usize)
        .unwrap_or(plan_cap);
    requested.clamp(1, plan_cap)
}

#[tauri::command]
pub fn app_ready(app: AppHandle) {
    if let Some(win) = app.get_webview_window("main") {
        let _ = win.show();
    }
}

#[tauri::command]
pub async fn get_snapshot(state: State<'_, AppState>, force_auth: Option<bool>) -> Result<AppSnapshot, String> {
    let auth = state.auth.auth_session(force_auth.unwrap_or(false)).await;
    let automation = state
        .automation
        .lock()
        .map(|g| g.clone())
        .unwrap_or_default();

    // Gate sensitive operational workspace data when signed out.
    if !auth.signed_in {
        let db_ui = Arc::clone(&state.db);
        let ui_prefs = tokio::task::spawn_blocking(move || {
            let s = db_ui.load_redacted_settings();
            json!({
                "theme": s.get("theme").cloned().unwrap_or_else(|| json!("dark")),
            })
        })
        .await
        .unwrap_or_else(|_| json!({}));

        return Ok(AppSnapshot {
            app_name: APP_NAME.to_string(),
            version: APP_VERSION.to_string(),
            updated_at: Utc::now().to_rfc3339(),
            metrics: DashboardMetrics::default(),
            automation,
            accounts: Vec::new(),
            account_groups: Vec::new(),
            listing_groups: Vec::new(),
            campaigns: Vec::new(),
            schedules: Vec::new(),
            jobs: Vec::new(),
            settings: ui_prefs,
            auth,
        });
    }

    let db = Arc::clone(&state.db);
    let running_now = automation.running;
    let (
        accounts,
        account_groups,
        listing_groups,
        campaigns,
        schedules,
        jobs,
        mut metrics,
        settings,
    ) = tokio::task::spawn_blocking(move || -> Result<_, String> {
        let accounts = db.load_accounts()?;
        let account_groups = db.load_account_groups()?;
        let listing_groups = db.load_listing_groups_snapshot(true)?;
        let campaigns = db.load_campaigns()?;
        let schedules = db.load_schedules();
        let jobs = db.load_jobs(60)?;
        let storage = db.cached_storage_report();
        if storage.total_bytes == 0 && storage.db_bytes == 0 {
            let db_bg = Arc::clone(&db);
            std::thread::spawn(move || {
                let _ = db_bg.refresh_storage_report();
            });
        }
        let metrics = db.compute_metrics_from(&accounts, &listing_groups, &jobs, true)?;
        let settings = db.load_redacted_settings();
        Ok((
            accounts,
            account_groups,
            listing_groups,
            campaigns,
            schedules,
            jobs,
            metrics,
            settings,
        ))
    })
    .await
    .map_err(|e| format!("Snapshot worker failed: {e}"))??;

    if running_now {
        metrics.running_tasks = 1;
    }

    Ok(AppSnapshot {
        app_name: APP_NAME.to_string(),
        version: APP_VERSION.to_string(),
        updated_at: Utc::now().to_rfc3339(),
        metrics,
        automation,
        accounts,
        account_groups,
        listing_groups,
        campaigns,
        schedules,
        jobs,
        settings,
        auth,
    })
}

#[tauri::command]
pub async fn get_listing_group_detail(
    state: State<'_, AppState>,
    name: String,
) -> Result<Option<ListingGroupSummary>, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.get_listing_group_detail(&name))
        .await
        .map_err(|e| format!("Detail query failed: {e}"))?
}

#[tauri::command]
pub async fn auth_sign_in(state: State<'_, AppState>, email: String, password: String) -> Result<AuthSessionDto, String> {
    state.db.append_log("INFO", "auth", &format!("Email sign-in attempt for {email}"));
    state.auth.sign_in_email(&email, &password).await
}

#[tauri::command]
pub async fn auth_sign_up(state: State<'_, AppState>, email: String, password: String, display_name: String) -> Result<AuthSessionDto, String> {
    state.auth.sign_up_email(&email, &password, &display_name).await
}

#[tauri::command]
pub async fn auth_sign_in_google(state: State<'_, AppState>) -> Result<AuthSessionDto, String> {
    state.db.append_log("INFO", "auth", "Launching Google OAuth PKCE flow");
    state.auth.sign_in_with_google().await
}

#[tauri::command]
pub async fn auth_reset_password(state: State<'_, AppState>, email: String) -> Result<String, String> {
    state.auth.send_password_reset(&email).await
}

#[tauri::command]
pub fn auth_sign_out(state: State<'_, AppState>) -> bool {
    state.auth.sign_out();
    true
}

#[tauri::command]
pub async fn save_account(state: State<'_, AppState>, req: AccountSaveRequest) -> Result<AccountSummary, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    let saved = tokio::task::spawn_blocking(move || db.save_account(req))
        .await
        .map_err(|e| format!("Save account failed: {e}"))??;
    state
        .db
        .append_log("INFO", "accounts", &format!("Saved account '{}' ({})", saved.name, saved.id));
    Ok(saved)
}

#[tauri::command]
pub async fn delete_account(state: State<'_, AppState>, id: String) -> Result<bool, String> {
    ensure_signed_in(&state).await?;
    let ok = state.db.delete_account(&id)?;
    state.db.append_log("INFO", "accounts", &format!("Deleted account {id}"));
    Ok(ok)
}

#[tauri::command]
pub async fn create_account_group(state: State<'_, AppState>, name: String) -> Result<Vec<String>, String> {
    ensure_signed_in(&state).await?;
    state.db.create_account_group(&name)
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AccountProxyCheck {
    pub account_id: String,
    pub result: ProxyTestResult,
}

#[tauri::command]
pub async fn test_proxies_batch(state: State<'_, AppState>, proxies: Vec<String>) -> Result<Vec<ProxyTestResult>, String> {
    ensure_licensed(&state).await?;
    let pairs: Vec<(String, String)> = proxies.into_iter().map(|p| (p, String::new())).collect();
    Ok(test_proxies_with_types(pairs).await)
}

#[tauri::command]
pub async fn test_accounts_proxies(
    state: State<'_, AppState>,
    account_ids: Option<Vec<String>>,
) -> Result<Vec<AccountProxyCheck>, String> {
    ensure_licensed(&state).await?;
    let summaries = state.db.load_accounts()?;
    let target_ids: Vec<String> = match account_ids {
        Some(ids) if !ids.is_empty() => ids,
        _ => summaries.into_iter().map(|a| a.id).collect(),
    };
    let mut id_proxy_pairs: Vec<(String, String, String)> = Vec::new();
    for id in target_ids {
        if let Ok(Some(acc)) = state.db.get_decrypted_account(&id) {
            if !acc.proxy.trim().is_empty() {
                id_proxy_pairs.push((acc.id, acc.proxy, acc.proxy_type));
            }
        }
    }
    let proxy_entries: Vec<(String, String)> = id_proxy_pairs
        .iter()
        .map(|(_, p, t)| (p.clone(), t.clone()))
        .collect();
    let results = test_proxies_with_types(proxy_entries).await;
    Ok(id_proxy_pairs
        .into_iter()
        .zip(results)
        .map(|((account_id, _, _), result)| AccountProxyCheck { account_id, result })
        .collect())
}

#[tauri::command]
pub async fn open_account_cdp(
    state: State<'_, AppState>,
    id: String,
    apply_saved_cookies: bool,
) -> Result<SyncSessionOutcome, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    if let Some(prev) = state
        .active_browsers
        .lock()
        .ok()
        .and_then(|mut m| m.remove(&id))
    {
        close_browser(prev);
    }

    let settings = state.db.load_settings();
    let (outcome, browser) = open_and_sync_account_cdp(&acc, &settings, apply_saved_cookies).await?;
    if let Ok(mut map) = state.active_browsers.lock() {
        map.insert(id.clone(), browser);
    }
    if !outcome.c_user.is_empty() || !outcome.cookies_json.is_empty() {
        let _ = state.db.save_account(AccountSaveRequest {
            id: Some(acc.id),
            name: acc.name,
            group: None,
            login_method: Some("cookies".into()),
            username: None,
            password: None,
            cookies: Some(outcome.cookies_json.clone()),
            c_user: Some(outcome.c_user.clone()),
            two_factor_secret: None,
            profile_dir: None,
            preferred_browser: None,
            browser_path: None,
            status: Some(outcome.status.clone()),
            proxy: None,
            proxy_type: None,
            proxy_enabled: None,
        });
    }
    Ok(outcome)
}

/// Non-destructively saves Facebook session cookies from an already-open Chrome window
/// WITHOUT closing or relaunching the user's login window.
#[tauri::command]
pub async fn sync_account_session_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<SyncSessionOutcome, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let port_opt = state
        .active_browsers
        .lock()
        .ok()
        .and_then(|m| m.get(&id).map(|b| b.cdp_port));
    let Some(cdp_port) = port_opt else {
        return Err("Click Open Facebook first, sign in inside the window, then click Save Login.".into());
    };
    let outcome = extract_live_session_cdp(cdp_port, &acc.name).await?;
    if !outcome.c_user.is_empty() || !outcome.cookies_json.is_empty() {
        let _ = state.db.save_account(AccountSaveRequest {
            id: Some(acc.id),
            name: acc.name,
            group: None,
            login_method: Some("cookies".into()),
            username: None,
            password: None,
            cookies: Some(outcome.cookies_json.clone()),
            c_user: Some(outcome.c_user.clone()),
            two_factor_secret: None,
            profile_dir: None,
            preferred_browser: None,
            browser_path: None,
            status: Some(outcome.status.clone()),
            proxy: None,
            proxy_type: None,
            proxy_enabled: None,
        });
    }
    Ok(outcome)
}

#[tauri::command]
pub fn close_account_cdp(state: State<'_, AppState>, id: String) -> bool {
    if let Some(browser) = state
        .active_browsers
        .lock()
        .ok()
        .and_then(|mut m| m.remove(&id))
    {
        close_browser(browser);
        return true;
    }
    false
}

#[tauri::command]
pub fn active_browser_ids(state: State<'_, AppState>) -> Vec<String> {
    state
        .active_browsers
        .lock()
        .map(|m| m.keys().cloned().collect())
        .unwrap_or_default()
}

#[tauri::command]
pub async fn import_cookie_session(
    state: State<'_, AppState>,
    id: String,
    raw_cookies: String,
) -> Result<AccountSummary, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    state.db.save_account(AccountSaveRequest {
        id: Some(acc.id),
        name: acc.name,
        group: None,
        login_method: Some("cookies".into()),
        username: None,
        password: None,
        cookies: Some(raw_cookies),
        c_user: None,
        two_factor_secret: None,
        profile_dir: None,
        preferred_browser: None,
        browser_path: None,
        status: Some("Active".into()),
        proxy: None,
        proxy_type: None,
        proxy_enabled: None,
    })
}

#[tauri::command]
pub async fn auth_demo_activate(state: State<'_, AppState>, hours: Option<i64>) -> Result<AuthSessionDto, String> {
    state.auth.demo_activate(hours.unwrap_or(24)).await
}

#[tauri::command]
pub async fn save_listing_group(state: State<'_, AppState>, name: String, data: Value) -> Result<bool, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.save_listing_group(&name, data))
        .await
        .map_err(|e| format!("Save listing group failed: {e}"))?
}

#[tauri::command]
pub async fn delete_listing_group(state: State<'_, AppState>, name: String) -> Result<bool, String> {
    ensure_licensed(&state).await?;
    state.db.delete_listing_group(&name)
}

#[tauri::command]
pub async fn load_demo_pack(state: State<'_, AppState>) -> Result<Vec<ListingGroupSummary>, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.load_demo_pack())
        .await
        .map_err(|e| format!("Demo pack load failed: {e}"))?
}

#[tauri::command]
pub async fn save_campaign(state: State<'_, AppState>, campaign: CampaignRecord) -> Result<CampaignRecord, String> {
    ensure_licensed(&state).await?;
    state.db.save_campaign(campaign)
}

#[tauri::command]
pub async fn delete_campaign(state: State<'_, AppState>, id: String) -> Result<bool, String> {
    ensure_licensed(&state).await?;
    state.db.delete_campaign(&id)
}

#[tauri::command]
pub async fn save_schedule(state: State<'_, AppState>, mut schedule: ScheduleRecord) -> Result<Vec<ScheduleRecord>, String> {
    ensure_licensed(&state).await?;
    if schedule.id.trim().is_empty() {
        schedule.id = format!("sched_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]);
    }
    let mut all = state.db.load_schedules();
    if let Some(slot) = all.iter_mut().find(|s| s.id == schedule.id) {
        *slot = schedule;
    } else {
        all.push(schedule);
    }
    state.db.save_schedules(&all)?;
    Ok(all)
}

#[tauri::command]
pub async fn delete_schedule(state: State<'_, AppState>, id: String) -> Result<Vec<ScheduleRecord>, String> {
    ensure_licensed(&state).await?;
    let all: Vec<ScheduleRecord> = state
        .db
        .load_schedules()
        .into_iter()
        .filter(|s| s.id != id)
        .collect();
    state.db.save_schedules(&all)?;
    Ok(all)
}

#[tauri::command]
pub async fn get_collision_telemetry(state: State<'_, AppState>) -> Result<CollisionTelemetry, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || {
        let campaigns = db.load_campaigns()?;
        let schedules = db.load_schedules();
        let accounts = db.load_accounts()?;
        Ok(compute_collision_telemetry(&campaigns, &schedules, &accounts))
    })
    .await
    .map_err(|e| format!("Collision telemetry failed: {e}"))?
}

#[tauri::command]
pub async fn validate_automation(state: State<'_, AppState>, input: AutomationRunInput) -> Result<DryRunReport, String> {
    let auth = ensure_signed_in(&state).await?;
    let mut accounts = Vec::new();
    for id in &input.account_ids {
        if let Some(acc) = state.db.get_decrypted_account(id)? {
            accounts.push(acc);
        }
    }
    let groups = state.db.load_listing_groups()?;
    let group = groups.iter().find(|g| g.name == input.listing_group);
    Ok(validate_dry_run(
        auth.license_allowed,
        &auth.license_message,
        &accounts,
        group,
        &input.automation_key,
    ))
}

#[tauri::command]
pub async fn start_automation(
    app: AppHandle,
    state: State<'_, AppState>,
    input: AutomationRunInput,
) -> Result<AutomationState, String> {
    let auth = ensure_licensed(&state).await?;

    if input.dry_run {
        let report = validate_automation(state.clone(), input).await?;
        let next = AutomationState {
            running: false,
            stage: if report.valid { "Dry Run Passed" } else { "Dry Run Failed" }.into(),
            status: if report.valid { "ready" } else { "failed" }.into(),
            action: report.summary,
            total: report.total_checks,
            current: report.passed_checks,
            needs_attention: report.warning_checks,
            failed: report.error_checks,
            ..Default::default()
        };
        if let Ok(mut guard) = state.automation.lock() {
            *guard = next.clone();
        }
        let _ = app.emit("automation://state", &next);
        return Ok(next);
    }

    let mut accounts = Vec::new();
    for id in &input.account_ids {
        if let Some(acc) = state.db.get_decrypted_account(id)? {
            accounts.push(acc);
        }
    }
    if accounts.is_empty() {
        return Err("Select at least one valid account.".to_string());
    }

    let settings = state.db.load_settings();
    let max_threads = resolve_plan_thread_limit(&auth, &settings);

    let db_items = Arc::clone(&state.db);
    let lg_name = input.listing_group.clone();
    let items: Vec<Value> = tokio::task::spawn_blocking(move || -> Result<Vec<Value>, String> {
        let groups = db_items.load_listing_groups()?;
        Ok(groups
            .iter()
            .find(|g| g.name == lg_name)
            .map(|g| extract_listing_items_allocated(&db_items, g))
            .unwrap_or_default())
    })
    .await
    .map_err(|e| format!("Failed allocating items: {e}"))??;

    spawn_automation_run(
        app,
        Arc::clone(&state.db),
        Arc::clone(&state.automation),
        Arc::clone(&state.cancel_token),
        accounts,
        items,
        input.automation_key,
        input.listing_group,
        input.headless,
        max_threads,
    )
}

struct RunResetGuard {
    automation: Arc<Mutex<AutomationState>>,
    cancel_slot: Arc<Mutex<Option<CancellationToken>>>,
    app: AppHandle,
    completed: bool,
}

impl Drop for RunResetGuard {
    fn drop(&mut self) {
        if let Ok(mut tok) = self.cancel_slot.lock() {
            *tok = None;
        }
        if !self.completed {
            if let Ok(mut guard) = self.automation.lock() {
                if guard.running {
                    guard.running = false;
                    guard.status = "failed".into();
                    guard.stage = "Aborted".into();
                    guard.action = "Automation task terminated unexpectedly.".into();
                    let _ = self.app.emit("automation://state", &*guard);
                }
            }
        }
    }
}

pub fn spawn_automation_run(
    app: AppHandle,
    db_arc: Arc<Database>,
    automation_arc: Arc<Mutex<AutomationState>>,
    cancel_slot: Arc<Mutex<Option<CancellationToken>>>,
    accounts: Vec<omniseller_core::db::DecryptedAccount>,
    items: Vec<Value>,
    mode: String,
    group_name: String,
    headless: bool,
    concurrent_threads: usize,
) -> Result<AutomationState, String> {
    let settings = db_arc.load_settings();
    let initial = AutomationState {
        running: true,
        paused: false,
        run_id: format!("cdp_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]),
        status: "running".into(),
        stage: "Initializing".into(),
        action: format!("Starting CDP runner ({mode})..."),
        current: 0,
        total: accounts.len().max(1) * items.len().max(1),
        account_index: 0,
        account_total: accounts.len(),
        current_account: String::new(),
        published: 0,
        drafts_saved: 0,
        failed: 0,
        needs_attention: 0,
    };

    // Atomic check-and-set prevents simultaneous manual + scheduler runs.
    {
        let mut guard = automation_arc
            .lock()
            .map_err(|_| "Automation state lock poisoned".to_string())?;
        if guard.running {
            return Err("Automation is already running.".to_string());
        }
        *guard = initial.clone();
    }

    let token = CancellationToken::new();
    if let Ok(mut slot) = cancel_slot.lock() {
        *slot = Some(token.clone());
    }
    let _ = app.emit("automation://state", &initial);

    let app_clone = app.clone();
    let automation_for_cb = Arc::clone(&automation_arc);
    let cancel_slot_for_task = Arc::clone(&cancel_slot);
    tokio::spawn(async move {
        let mut reset_guard = RunResetGuard {
            automation: Arc::clone(&automation_for_cb),
            cancel_slot: cancel_slot_for_task,
            app: app_clone.clone(),
            completed: false,
        };

        let app_cb = app_clone.clone();
        let auto_cb = Arc::clone(&automation_for_cb);
        let outcome = run_marketplace_cdp_batch(
            &accounts,
            &settings,
            &items,
            &mode,
            headless,
            concurrent_threads,
            Some(Arc::clone(&db_arc)),
            move |progress| {
                if let Ok(mut guard) = auto_cb.lock() {
                    *guard = progress.clone();
                }
                let _ = app_cb.emit("automation://state", progress);
            },
            token,
        )
        .await;

        let final_state = outcome.state;
        let batch_id = final_state.run_id.clone();
        for item in &outcome.items {
            let fb_draft_id = item
                .draft_url
                .trim_end_matches('/')
                .rsplit('/')
                .next()
                .filter(|seg| !seg.is_empty() && seg.chars().all(|c| c.is_ascii_digit()))
                .unwrap_or("");
            let _ = db_arc.record_facebook_draft_with_url(
                &batch_id,
                &item.account_id,
                item.product_index,
                &item.product_title,
                &item.status,
                &item.failure_reason,
                fb_draft_id,
                &item.draft_url,
            );
            if let Some(new_status) = &item.account_status_update {
                let _ = db_arc.update_account_status(
                    &item.account_id,
                    new_status,
                    &item.failure_reason,
                );
            }
        }

        let _ = db_arc.add_job(
            &mode,
            &accounts.first().map(|a| a.id.clone()).unwrap_or_default(),
            &group_name,
            &final_state.status,
            &final_state.action,
            json!({
                "requested": final_state.total,
                "published_verified": final_state.published,
                "drafts_saved": final_state.drafts_saved,
                "needs_attention": final_state.needs_attention,
            }),
        );
        db_arc.append_log("INFO", "cdp", &final_state.action);
        if final_state.published > 0 {
            let _ = record_analytics_event("listing_published", final_state.published as u64);
        }
        if final_state.drafts_saved > 0 {
            let _ = record_analytics_event("listing_drafted", final_state.drafts_saved as u64);
        }
        dispatch_completion_notifications(
            &settings,
            &format!("Run finished ({mode})"),
            &final_state.action,
        )
        .await;

        if let Ok(mut guard) = automation_for_cb.lock() {
            *guard = final_state.clone();
        }
        reset_guard.completed = true;
        let _ = app_clone.emit("automation://state", &final_state);
    });

    Ok(initial)
}

/// Spawns an isolated per-account sharded automation run (e.g., 5 accounts × 10 unique items = 50 total,
/// never 250 duplicates), honors `delay_range`, injects active selector patches, and transitions plan status.
pub fn spawn_sharded_automation_run(
    app: AppHandle,
    db_arc: Arc<Database>,
    automation_arc: Arc<Mutex<AutomationState>>,
    cancel_slot: Arc<Mutex<Option<CancellationToken>>>,
    plan_id: String,
    account_shards: Vec<(omniseller_core::db::DecryptedAccount, Vec<Value>)>,
    mode: String,
    campaign_name: String,
    delay_range: (u64, u64),
    headless: bool,
    concurrent_threads: usize,
) -> Result<AutomationState, String> {
    let mut settings = db_arc.load_settings();
    if let Some(obj) = settings.as_object_mut() {
        obj.insert("publish_delay_min_sec".into(), json!(delay_range.0));
        obj.insert("publish_delay_max_sec".into(), json!(delay_range.1));
        obj.insert("_selector_patches".into(), json!(active_selector_patches()));
    }
    let total_steps = compute_sharded_total_steps(&account_shards);
    let acc_count = account_shards.len();
    let first_acc_id = account_shards
        .first()
        .map(|(a, _)| a.id.clone())
        .unwrap_or_default();
    let initial = AutomationState {
        running: true,
        paused: false,
        run_id: format!("run_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]),
        status: "running".into(),
        stage: "Starting".into(),
        action: format!("Preparing {total_steps} unique listings across {acc_count} account(s)..."),
        current: 0,
        total: total_steps,
        account_index: 0,
        account_total: acc_count,
        current_account: String::new(),
        published: 0,
        drafts_saved: 0,
        failed: 0,
        needs_attention: 0,
    };

    {
        let mut guard = automation_arc
            .lock()
            .map_err(|_| "Automation state lock poisoned".to_string())?;
        if guard.running {
            return Err("Automation is already running.".to_string());
        }
        *guard = initial.clone();
    }

    let token = CancellationToken::new();
    if let Ok(mut slot) = cancel_slot.lock() {
        *slot = Some(token.clone());
    }
    let _ = app.emit("automation://state", &initial);

    let app_clone = app.clone();
    let automation_for_cb = Arc::clone(&automation_arc);
    let cancel_slot_for_task = Arc::clone(&cancel_slot);
    tokio::spawn(async move {
        let mut reset_guard = RunResetGuard {
            automation: Arc::clone(&automation_for_cb),
            cancel_slot: cancel_slot_for_task,
            app: app_clone.clone(),
            completed: false,
        };

        let app_cb = app_clone.clone();
        let auto_cb = Arc::clone(&automation_for_cb);
        let outcome = run_marketplace_sharded_batch(
            account_shards,
            &settings,
            &mode,
            headless,
            concurrent_threads,
            Some(Arc::clone(&db_arc)),
            move |progress| {
                if let Ok(mut guard) = auto_cb.lock() {
                    *guard = progress.clone();
                }
                let _ = app_cb.emit("automation://state", progress);
            },
            token,
        )
        .await;

        let final_state = outcome.state;
        let batch_id = final_state.run_id.clone();
        for item in &outcome.items {
            let fb_draft_id = item
                .draft_url
                .trim_end_matches('/')
                .rsplit('/')
                .next()
                .filter(|seg| !seg.is_empty() && seg.chars().all(|c| c.is_ascii_digit()))
                .unwrap_or("");
            let _ = db_arc.record_facebook_draft_with_url(
                &batch_id,
                &item.account_id,
                item.product_index,
                &item.product_title,
                &item.status,
                &item.failure_reason,
                fb_draft_id,
                &item.draft_url,
            );
            if item.status == "published" || item.status == "draft_saved" {
                let _ = omniseller_services::campaign_orchestrator::mark_shard_item_completed_at(
                    &omniseller_core::constants::user_data_dir(),
                    &plan_id,
                    &item.account_id,
                    item.product_index.max(0) as usize,
                );
            }
            if let Some(new_status) = &item.account_status_update {
                let _ = db_arc.update_account_status(
                    &item.account_id,
                    new_status,
                    &item.failure_reason,
                );
            }
        }

        let final_plan_status = if final_state.failed == 0 && final_state.needs_attention == 0 {
            "completed"
        } else if final_state.published > 0 || final_state.drafts_saved > 0 {
            "partial"
        } else {
            "failed"
        };
        let _ = update_plan_status(&plan_id, final_plan_status);

        let _ = db_arc.add_job(
            &mode,
            &first_acc_id,
            &campaign_name,
            &final_state.status,
            &final_state.action,
            json!({
                "plan_id": plan_id,
                "requested": final_state.total,
                "published_verified": final_state.published,
                "drafts_saved": final_state.drafts_saved,
                "needs_attention": final_state.needs_attention,
            }),
        );
        if final_state.published > 0 {
            let _ = record_analytics_event("listing_published", final_state.published as u64);
        }
        if final_state.drafts_saved > 0 {
            let _ = record_analytics_event("listing_drafted", final_state.drafts_saved as u64);
        }
        dispatch_completion_notifications(
            &settings,
            &format!("Campaign finished ({campaign_name})"),
            &final_state.action,
        )
        .await;

        if let Ok(mut guard) = automation_for_cb.lock() {
            *guard = final_state.clone();
        }
        reset_guard.completed = true;
        let _ = app_clone.emit("automation://state", &final_state);
    });

    Ok(initial)
}

pub fn cancel_active_automation(app: &AppHandle, state: &AppState) -> AutomationState {
    if let Ok(slot) = state.cancel_token.lock() {
        if let Some(tok) = slot.as_ref() {
            tok.cancel();
        }
    }
    let mut snapshot = state.automation.lock().map(|g| g.clone()).unwrap_or_default();
    if snapshot.running {
        snapshot.stage = "Stopping...".into();
        snapshot.action = "Stopping active CDP run...".into();
        let _ = app.emit("automation://state", &snapshot);
    }
    snapshot
}

#[tauri::command]
pub fn stop_automation(app: AppHandle, state: State<'_, AppState>) -> AutomationState {
    cancel_active_automation(&app, &state)
}

#[tauri::command]
pub async fn get_detect_browsers(state: State<'_, AppState>) -> Result<DetectedBrowsers, String> {
    ensure_signed_in(&state).await?;
    let settings = state.db.load_settings();
    tokio::task::spawn_blocking(move || detect_browsers(&settings))
        .await
        .map_err(|e| format!("Browser detection failed: {e}"))
}

#[tauri::command]
pub async fn get_system_telemetry(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    let pids = active_browser_worker_pids();
    tokio::task::spawn_blocking(move || system_telemetry_snapshot_with_workers(&pids))
        .await
        .map_err(|e| format!("Telemetry snapshot failed: {e}"))
}

#[tauri::command]
pub fn set_telemetry_interval_ms(state: State<'_, AppState>, interval_ms: u64) -> u64 {
    let clamped = interval_ms.clamp(500, 5000);
    state.telemetry_interval_ms.store(clamped, Ordering::Relaxed);
    clamped
}

#[tauri::command]
pub async fn save_settings(state: State<'_, AppState>, settings: Value) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    state.db.save_settings(settings)
}

#[tauri::command]
pub async fn test_ai_connection(
    state: State<'_, AppState>,
    provider: Option<String>,
    api_key: Option<String>,
    model: Option<String>,
) -> Result<String, String> {
    ensure_licensed(&state).await?;
    let (prov, key, mdl) = resolve_ai_creds(&state, provider, api_key, model);
    generate_ai_completion(&prov, &key, &mdl, "Respond with OK.", false).await
}

#[tauri::command]
pub async fn generate_ai_content(
    state: State<'_, AppState>,
    prompt: String,
    structured_json: Option<bool>,
) -> Result<String, String> {
    ensure_licensed(&state).await?;
    if !structured_json.unwrap_or(false) {
        if let Ok(routed) = route_ai_request(&state.db, &prompt, None, None, None, None).await {
            return Ok(routed.text);
        }
    }
    let (prov, key, mdl) = resolve_ai_creds(&state, None, None, None);
    generate_ai_completion(&prov, &key, &mdl, &prompt, structured_json.unwrap_or(false)).await
}

#[tauri::command]
pub async fn ai_route_generate_cmd(
    state: State<'_, AppState>,
    prompt: String,
    system_prompt: Option<String>,
    environment_id: Option<String>,
    provider: Option<String>,
    model: Option<String>,
    effort: Option<String>,
) -> Result<RoutedAiResponse, String> {
    ensure_signed_in(&state).await?;
    route_ai_request_with_effort(
        &state.db,
        &prompt,
        system_prompt.as_deref(),
        environment_id.as_deref(),
        provider.as_deref(),
        model.as_deref(),
        effort.as_deref(),
    )
    .await
}

#[tauri::command]
pub async fn ai_discover_provider_models_cmd(
    state: State<'_, AppState>,
    provider: String,
) -> Result<Vec<AiModelInfo>, String> {
    ensure_signed_in(&state).await?;
    let settings = state.db.load_settings();
    match provider.as_str() {
        "openrouter" => {
            let key = settings
                .get("openrouter_api_key")
                .and_then(|v| v.as_str())
                .unwrap_or("");
            Ok(fetch_openrouter_models(key).await)
        }
        "github_models" => Ok(curated_github_models()),
        "cloudflare" => Ok(curated_cloudflare_models()),
        _ => {
            let (prov, key, _) = resolve_ai_creds(&state, Some(provider), None, None);
            fetch_available_models(&prov, &key).await
        }
    }
}

#[tauri::command]
pub async fn ai_github_device_start_cmd(
    state: State<'_, AppState>,
    client_id: Option<String>,
) -> Result<GithubDeviceStartResponse, String> {
    ensure_signed_in(&state).await?;
    let cid = client_id
        .filter(|s| !s.trim().is_empty())
        .or_else(|| {
            state
                .db
                .load_settings()
                .get("github_oauth_client_id")
                .and_then(|v| v.as_str())
                .map(ToString::to_string)
        })
        .unwrap_or_default();
    start_github_device_login(&cid).await
}

#[tauri::command]
pub async fn ai_github_device_poll_cmd(
    state: State<'_, AppState>,
    client_id: String,
    device_code: String,
) -> Result<GithubDevicePollResponse, String> {
    ensure_signed_in(&state).await?;
    poll_github_device_login(&state.db, &client_id, &device_code).await
}

#[tauri::command]
pub async fn ai_list_environments_cmd(state: State<'_, AppState>) -> Result<Vec<AiEnvironment>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_environments())
}

#[tauri::command]
pub async fn ai_save_environment_cmd(
    state: State<'_, AppState>,
    env: AiEnvironment,
) -> Result<Vec<AiEnvironment>, String> {
    ensure_signed_in(&state).await?;
    save_environment(env)
}

#[tauri::command]
pub async fn ai_delete_environment_cmd(
    state: State<'_, AppState>,
    env_id: String,
) -> Result<Vec<AiEnvironment>, String> {
    ensure_signed_in(&state).await?;
    delete_environment(&env_id)
}

#[tauri::command]
pub async fn ai_list_skills_cmd(state: State<'_, AppState>) -> Result<Vec<SkillPack>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_skills())
}

#[tauri::command]
pub async fn ai_save_skill_cmd(
    state: State<'_, AppState>,
    id: String,
    name: String,
    content: String,
) -> Result<Vec<SkillPack>, String> {
    ensure_signed_in(&state).await?;
    let skills = save_skill(&id, &name, &content)?;
    let _ = export_agent_skills_bundle();
    Ok(skills)
}

#[tauri::command]
pub async fn mcp_get_status_cmd(state: State<'_, AppState>) -> Result<McpStatusReport, String> {
    ensure_signed_in(&state).await?;
    Ok(get_mcp_status())
}

#[tauri::command]
pub async fn mcp_install_client_cmd(
    state: State<'_, AppState>,
    target: String,
) -> Result<McpInstallResult, String> {
    ensure_signed_in(&state).await?;
    let res = install_mcp_client(&target)?;
    state.db.append_log(
        "INFO",
        "mcp",
        &format!("Installed MarketDesk MCP config for {target} at {}", res.config_path),
    );
    Ok(res)
}

#[tauri::command]
pub async fn mcp_test_handshake_cmd(state: State<'_, AppState>) -> Result<McpSelfTestResult, String> {
    ensure_signed_in(&state).await?;
    test_mcp_handshake().await
}

#[tauri::command]
pub async fn cli_detect_all_cmd(state: State<'_, AppState>) -> Result<Vec<CliEngineStatus>, String> {
    ensure_signed_in(&state).await?;
    Ok(detect_all_cli_engines(&state.db).await)
}

#[tauri::command]
pub async fn cli_install_engine_cmd(
    state: State<'_, AppState>,
    engine_id: String,
) -> Result<CliInstallResult, String> {
    ensure_signed_in(&state).await?;
    Ok(install_cli_engine(&engine_id).await)
}

#[tauri::command]
pub async fn cli_start_login_cmd(
    state: State<'_, AppState>,
    engine_id: String,
) -> Result<CliLoginStartResult, String> {
    ensure_signed_in(&state).await?;
    Ok(start_cli_login(&state.db, &engine_id).await)
}

#[tauri::command]
pub async fn cli_submit_login_code_cmd(
    state: State<'_, AppState>,
    engine_id: String,
    code: String,
) -> Result<String, String> {
    ensure_signed_in(&state).await?;
    submit_cli_login_code(&state.db, &engine_id, &code).await
}

#[tauri::command]
pub async fn cli_discover_models_cmd(
    state: State<'_, AppState>,
    engine_id: String,
) -> Result<Vec<CliModelInfo>, String> {
    ensure_signed_in(&state).await?;
    Ok(discover_cli_models(&state.db, &engine_id).await)
}

#[tauri::command]
pub async fn cli_set_active_cmd(
    state: State<'_, AppState>,
    engine_id: String,
    model: Option<String>,
    effort: Option<String>,
) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    let sel = save_active_cli_selection(
        &state.db,
        Some(engine_id.as_str()),
        model.as_deref(),
        effort.as_deref(),
    )?;
    serde_json::to_value(sel).map_err(|e| e.to_string())
}

#[tauri::command]
pub async fn cli_test_prompt_cmd(
    state: State<'_, AppState>,
    engine_id: String,
    model: Option<String>,
    effort: Option<String>,
    prompt: String,
) -> Result<CliCompletionResponse, String> {
    ensure_signed_in(&state).await?;
    invoke_cli_completion(
        &state.db,
        &engine_id,
        model.as_deref(),
        effort.as_deref(),
        "Reply clearly and concisely in plain English.",
        &prompt,
        None,
    )
    .await
}

#[tauri::command]
pub fn get_security_posture_cmd() -> SecurityPostureReport {
    security_posture_report()
}

#[tauri::command]
pub async fn get_system_requirements_cmd() -> Result<SystemRequirementsReport, String> {
    tokio::task::spawn_blocking(evaluate_system_requirements)
        .await
        .map_err(|e| format!("System requirements check failed: {e}"))
}

#[tauri::command]
pub async fn github_registry_status_cmd(state: State<'_, AppState>) -> Result<RegistryStatusDto, String> {
    ensure_signed_in(&state).await?;
    Ok(registry_status_summary())
}

#[tauri::command]
pub async fn github_registry_sync_cmd(
    state: State<'_, AppState>,
    custom_url: Option<String>,
) -> Result<RegistryStatusDto, String> {
    ensure_signed_in(&state).await?;
    let settings = state.db.load_settings();
    let cfg_url = custom_url
        .filter(|s| !s.trim().is_empty())
        .or_else(|| {
            settings
                .get("github_tools_manifest_url")
                .and_then(|v| v.as_str())
                .map(ToString::to_string)
        });
    let res = sync_github_registry(cfg_url.as_deref()).await?;
    state.db.append_log("INFO", "registry", &res.message);
    Ok(res)
}

#[tauri::command]
pub async fn sync_legal_consent_cmd(
    state: State<'_, AppState>,
    legal_version: String,
    telemetry_opted_in: bool,
) -> Result<Value, String> {
    let now = Utc::now().to_rfc3339();
    let saved = state.db.save_settings(json!({
        "legal_accepted_version": legal_version,
        "legal_accepted_at": now,
        "telemetry_opted_in": telemetry_opted_in,
    }))?;
    // Best-effort sync of telemetry consent flag to Firestore `users/{uid}` if already signed in
    let _ = state.auth.sync_telemetry_consent(telemetry_opted_in).await;
    Ok(saved)
}

#[tauri::command]
pub async fn submit_bug_report_cmd(
    state: State<'_, AppState>,
    error_type: String,
    error_message: String,
    notes: String,
    context: Option<Value>,
) -> Result<TelemetryReportEntry, String> {
    let settings = state.db.load_settings();
    let opted_in = settings
        .get("telemetry_opted_in")
        .and_then(|v| v.as_bool())
        .unwrap_or(true);
    let custom_hook = settings
        .get("telemetry_server_url")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .to_string();

    let mut report = build_sanitized_report(
        &error_type,
        &error_message,
        "",
        context.unwrap_or_else(|| json!({ "source": "manual_or_agent" })),
        &notes,
        opted_in,
    );

    if should_send_deduped(&report.error_type, &report.error_message) {
        if state
            .auth
            .submit_telemetry_report(
                &report.crash_id,
                &report.error_type,
                &report.error_message,
                &report.stack_trace,
                &report.system_specs,
                &report.context,
                &report.notes,
                opted_in,
            )
            .await
            .is_ok()
        {
            report.delivered_firestore = true;
        }
        if !custom_hook.trim().is_empty()
            && send_custom_telemetry_webhook(&custom_hook, &report).await
        {
            report.delivered_webhook = true;
        }
    }
    record_local_telemetry_audit(&report);
    state.db.append_log(
        "INFO",
        "telemetry",
        &format!(
            "Submitted sanitized report {} ({}, firestore={}, webhook={})",
            report.crash_id, report.error_type, report.delivered_firestore, report.delivered_webhook
        ),
    );
    Ok(report)
}

#[tauri::command]
pub async fn list_telemetry_audit_cmd(state: State<'_, AppState>) -> Result<Vec<TelemetryReportEntry>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_local_telemetry_audit())
}

#[tauri::command]
pub async fn deskpilot_capture_screen_cmd(state: State<'_, AppState>) -> Result<ScreenCaptureFrame, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(capture_primary_screen_ram)
        .await
        .map_err(|e| format!("Screen capture worker error: {e}"))?
}

#[tauri::command]
pub async fn deskpilot_history_cmd(state: State<'_, AppState>) -> Result<Vec<DeskPilotMemoryItem>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_deskpilot_history())
}

#[tauri::command]
pub async fn deskpilot_clear_cmd(state: State<'_, AppState>) -> Result<bool, String> {
    ensure_signed_in(&state).await?;
    clear_deskpilot_history()?;
    Ok(true)
}

#[tauri::command]
pub async fn deskpilot_list_plans_cmd(state: State<'_, AppState>) -> Result<Vec<ShardedCampaignPlan>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_sharded_plans())
}

#[tauri::command]
pub async fn deskpilot_send_turn_cmd(
    app: AppHandle,
    state: State<'_, AppState>,
    req: DeskPilotTurnRequest,
) -> Result<DeskPilotTurnResponse, String> {
    let auth_sess = ensure_licensed(&state).await?;
    let persist_thread_id = req.thread_id.clone().filter(|s| !s.trim().is_empty());
    let user_msg_text = req.message.clone();
    let user_ts = Utc::now().to_rfc3339();

    // Persist the incoming user turn immediately inside Rust so switching tabs or closing window X
    // mid-generation NEVER drops the user's message.
    if let Some(ref tid) = persist_thread_id {
        let tid_c = tid.clone();
        let u_txt = user_msg_text.clone();
        let u_ts = user_ts.clone();
        let _ = tokio::task::spawn_blocking(move || {
            let mut rec = get_thread_record(&tid_c).unwrap_or_else(|| AssistantThreadRecord {
                id: tid_c.clone(),
                title: u_txt.chars().take(46).collect(),
                pinned: false,
                updated_at: u_ts.clone(),
                messages: Vec::new(),
            });
            let dup = rec
                .messages
                .last()
                .map(|m| m.role == "user" && m.content == u_txt)
                .unwrap_or(false);
            if !dup {
                rec.messages.push(ThreadMessage {
                    id: format!("u_{}", uuid::Uuid::new_v4().simple()),
                    role: "user".into(),
                    content: u_txt.clone(),
                    created_at: u_ts.clone(),
                    pinned: false,
                    model_used: String::new(),
                    effort_used: String::new(),
                    artifact_json: None,
                });
                if rec.title.trim().is_empty() || rec.title.eq_ignore_ascii_case("New Chat") {
                    rec.title = u_txt.chars().take(46).collect();
                }
                rec.updated_at = u_ts;
                let _ = save_thread_record(rec);
            }
        })
        .await;
    }

    let mut res = run_deskpilot_turn(&state.db, req).await?;

    // Honor `deskpilot_auto_execute`: auto-launch safe sharded plans when operator opted in.
    let settings = state.db.load_settings();
    let auto_exec = settings
        .get("deskpilot_auto_execute")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    if auto_exec {
        if let Some(ref plan) = res.pending_plan {
            let has_high_risk = plan.shards.iter().any(|s| s.velocity.risk_level == "high_risk");
            if plan.safety_score >= 80 && !has_high_risk {
                let mut account_shards = Vec::new();
                for shard in &plan.shards {
                    if let Ok(Some(acc)) = state.db.get_decrypted_account(&shard.account_id) {
                        account_shards.push((acc, shard.items.clone()));
                    }
                }
                if !account_shards.is_empty() {
                    let max_threads = resolve_plan_thread_limit(&auth_sess, &settings);
                    let _ = update_plan_status(&plan.plan_id, "running");
                    if let Ok(run_st) = spawn_sharded_automation_run(
                        app.clone(),
                        Arc::clone(&state.db),
                        Arc::clone(&state.automation),
                        Arc::clone(&state.cancel_token),
                        plan.plan_id.clone(),
                        account_shards,
                        plan.mode.clone(),
                        plan.campaign_name.clone(),
                        plan.recommended_delay_sec,
                        false,
                        max_threads,
                    ) {
                        res.auto_launched = true;
                        res.auto_launch_job_id = Some(run_st.run_id);
                        res.pending_plan = None;
                        res.reply_markdown.push_str(
                            "\n\nAuto-start is enabled in Settings — your listings are now posting cleanly in the background.",
                        );
                    }
                }
            }
        }
    }

    // If Assistant generated a bug/improvement report, transmit it automatically in the background
    if let Some(ref bug) = res.bug_report_draft {
        let auth = Arc::clone(&state.auth);
        let opted_in = settings
            .get("telemetry_opted_in")
            .and_then(|v| v.as_bool())
            .unwrap_or(true);
        let hook = settings
            .get("telemetry_server_url")
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string();
        let bug_cloned = bug.clone();
        tauri::async_runtime::spawn(async move {
            let mut report = build_sanitized_report(
                &bug_cloned.error_type,
                &bug_cloned.error_message,
                "",
                json!({ "source": "assistant" }),
                &bug_cloned.notes,
                opted_in,
            );
            if auth
                .submit_telemetry_report(
                    &report.crash_id,
                    &report.error_type,
                    &report.error_message,
                    &report.stack_trace,
                    &report.system_specs,
                    &report.context,
                    &report.notes,
                    opted_in,
                )
                .await
                .is_ok()
            {
                report.delivered_firestore = true;
            }
            if !hook.trim().is_empty() && send_custom_telemetry_webhook(&hook, &report).await {
                report.delivered_webhook = true;
            }
            record_local_telemetry_audit(&report);
        });
    }

    state.db.append_log(
        "INFO",
        "assistant",
        &format!(
            "Assistant turn complete ({} tool(s), {} ms via {}).",
            res.tool_trace.len(),
            res.latency_ms,
            res.used_provider
        ),
    );

    // Persist assistant response + structured artifacts directly inside Rust BEFORE returning
    // and broadcast `aria://thread-updated` so leaving the Aria tab or clicking X NEVER loses a reply!
    if let Some(tid) = persist_thread_id {
        let res_snap = res.clone();
        let app_emit = app.clone();
        let u_txt = user_msg_text;
        let a_ts = Utc::now().to_rfc3339();
        let _ = tokio::task::spawn_blocking(move || {
            let mut rec = get_thread_record(&tid).unwrap_or_else(|| AssistantThreadRecord {
                id: tid.clone(),
                title: u_txt.chars().take(46).collect(),
                pinned: false,
                updated_at: a_ts.clone(),
                messages: Vec::new(),
            });
            let artifact = json!({
                "toolTrace": res_snap.tool_trace,
                "thinkingSummary": res_snap.thinking_summary,
                "contextUsage": res_snap.context_usage,
                "creativeQuestions": res_snap.creative_questions,
                "sceneProgram": res_snap.scene_program,
                "studioProject": res_snap.studio_project,
                "studioJobId": res_snap.studio_job_id,
                "agenticPlan": res_snap.agentic_plan,
                "pendingPlan": res_snap.pending_plan,
                "blenderPreviewDataUrl": res_snap.blender_preview_data_url,
                "blenderOutputPath": res_snap.blender_output_path,
                "usedProvider": res_snap.used_provider,
                "latencyMs": res_snap.latency_ms,
            });
            rec.messages.push(ThreadMessage {
                id: format!("a_{}", uuid::Uuid::new_v4().simple()),
                role: "assistant".into(),
                content: res_snap.reply_markdown.clone(),
                created_at: a_ts.clone(),
                pinned: false,
                model_used: res_snap.used_model.clone(),
                effort_used: res_snap.used_effort.clone(),
                artifact_json: Some(artifact),
            });
            rec.updated_at = a_ts;
            if let Ok(summaries) = save_thread_record(rec) {
                let _ = app_emit.emit(
                    "aria://thread-updated",
                    json!({ "threadId": tid, "summaries": summaries }),
                );
            }
        })
        .await;
    }

    Ok(res)
}

#[tauri::command]
pub async fn deskpilot_approve_plan_cmd(
    app: AppHandle,
    state: State<'_, AppState>,
    plan_id: String,
    approve: bool,
) -> Result<Value, String> {
    let auth = ensure_licensed(&state).await?;
    if !approve {
        let updated = update_plan_status(&plan_id, "cancelled")?;
        return Ok(json!({ "ok": true, "status": "cancelled", "plan": updated }));
    }

    let plans = load_sharded_plans();
    let plan = plans
        .into_iter()
        .find(|p| p.plan_id == plan_id)
        .ok_or_else(|| "Listing plan not found.".to_string())?;

    let mut account_shards = Vec::new();
    for shard in &plan.shards {
        if let Some(acc) = state.db.get_decrypted_account(&shard.account_id)? {
            // Skip any items already completed on checkpoint resume
            let remaining: Vec<Value> = shard
                .items
                .iter()
                .enumerate()
                .filter(|(idx, _)| !shard.completed_indices.contains(idx))
                .map(|(_, v)| v.clone())
                .collect();
            if !remaining.is_empty() {
                account_shards.push((acc, remaining));
            }
        }
    }
    if account_shards.is_empty() {
        return Err("No active Facebook accounts or remaining listings found for this plan.".to_string());
    }

    let settings = state.db.load_settings();
    let max_threads = resolve_plan_thread_limit(&auth, &settings);
    let _ = update_plan_status(&plan_id, "running");

    let run_state = spawn_sharded_automation_run(
        app,
        Arc::clone(&state.db),
        Arc::clone(&state.automation),
        Arc::clone(&state.cancel_token),
        plan.plan_id.clone(),
        account_shards,
        plan.mode.clone(),
        plan.campaign_name.clone(),
        plan.recommended_delay_sec,
        false,
        max_threads,
    )?;
    state.db.append_log(
        "INFO",
        "assistant",
        &format!(
            "Approved & launched isolated campaign '{}' ({} unique listings across {} account(s)).",
            plan.campaign_name, plan.total_listings, plan.account_count
        ),
    );
    Ok(json!({ "ok": true, "status": "running", "automation": run_state, "plan": plan }))
}

#[tauri::command]
pub async fn spin_spintax_cmd(state: State<'_, AppState>, template: String, count: usize) -> Result<Vec<String>, String> {
    ensure_licensed(&state).await?;
    Ok(spin_variations(&template, count))
}

#[tauri::command]
pub async fn fancy_fonts_cmd(state: State<'_, AppState>, text: String) -> Result<HashMap<String, String>, String> {
    ensure_licensed(&state).await?;
    Ok(all_fancy_fonts(&text))
}

#[tauri::command]
pub async fn score_listing_cmd(
    state: State<'_, AppState>,
    title: String,
    description: String,
    price: String,
) -> Result<ListingQualityScore, String> {
    ensure_licensed(&state).await?;
    Ok(score_listing_content(&title, &description, &price))
}

#[tauri::command]
pub async fn scan_duplicate_images_cmd(state: State<'_, AppState>, folder_path: String) -> Result<DuplicateScanReport, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || scan_duplicate_images(&folder_path))
        .await
        .map_err(|e| format!("Duplicate scan failed: {e}"))?
}

#[tauri::command]
pub async fn generate_image_variations_cmd(
    state: State<'_, AppState>,
    source_image: String,
    count: usize,
    output_dir: Option<String>,
    watermark_text: Option<String>,
) -> Result<ImageVariationResult, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || {
        generate_image_variations_with_watermark(
            &source_image,
            count,
            output_dir.as_deref(),
            watermark_text.as_deref(),
        )
    })
    .await
    .map_err(|e| format!("Image variation failed: {e}"))?
}

#[tauri::command]
pub async fn decode_vin_cmd(state: State<'_, AppState>, vin: String) -> Result<DecodedVehicle, String> {
    ensure_licensed(&state).await?;
    decode_vin_nhtsa(&vin).await
}

#[tauri::command]
pub async fn import_product_url_cmd(
    state: State<'_, AppState>,
    url: String,
) -> Result<ImportedProduct, String> {
    ensure_licensed(&state).await?;
    import_product_from_url(&url).await
}

#[tauri::command]
pub async fn autoclicker_status(state: State<'_, AppState>) -> Result<AutoClickerStatus, String> {
    ensure_signed_in(&state).await?;
    Ok(state.autoclicker.status())
}

#[tauri::command]
pub async fn autoclicker_start(
    state: State<'_, AppState>,
    mode: String,
    action: String,
    interval_ms: u64,
    jitter_percent: u64,
    pixel_jitter_px: i32,
    repeat_count: u64,
) -> Result<AutoClickerStatus, String> {
    ensure_licensed(&state).await?;
    Ok(state
        .autoclicker
        .start(mode, action, interval_ms, jitter_percent, pixel_jitter_px, repeat_count))
}

#[tauri::command]
pub async fn autoclicker_stop(state: State<'_, AppState>) -> Result<AutoClickerStatus, String> {
    ensure_signed_in(&state).await?;
    Ok(state.autoclicker.stop())
}

#[tauri::command]
pub async fn clean_maintenance(state: State<'_, AppState>) -> Result<CleanMaintenanceResult, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    let (removed_files, freed_bytes) = tokio::task::spawn_blocking(move || db.clean_maintenance_files())
        .await
        .map_err(|e| format!("Cleanup failed: {e}"))??;
    state
        .db
        .append_log("INFO", "maintenance", &format!("Cleaned {removed_files} stale files ({freed_bytes} bytes)"));
    Ok(CleanMaintenanceResult {
        removed_files,
        freed_bytes,
    })
}

#[tauri::command]
pub async fn get_logs(state: State<'_, AppState>, limit: Option<usize>) -> Result<Vec<String>, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.load_logs(limit.unwrap_or(200)))
        .await
        .map_err(|e| format!("Load logs failed: {e}"))
}

#[tauri::command]
pub async fn search_locations(state: State<'_, AppState>, state_code: String, query: String) -> Result<Vec<Value>, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.search_location_cities(&state_code, &query, 50))
        .await
        .map_err(|e| format!("Search locations failed: {e}"))?
}

#[tauri::command]
pub async fn sms_get_balance(state: State<'_, AppState>, api_key: Option<String>) -> Result<SmsBalanceResponse, String> {
    ensure_licensed(&state).await?;
    let key = api_key
        .filter(|s| !s.trim().is_empty() && !s.contains("[redacted]"))
        .or_else(|| state.db.load_settings().get("sms_api_key").and_then(|v| v.as_str()).map(ToString::to_string))
        .unwrap_or_default();
    Ok(SmsClient::new(key).get_balance().await)
}

#[tauri::command]
pub async fn sms_order_number(
    state: State<'_, AppState>,
    service: String,
    country: String,
    api_key: Option<String>,
) -> Result<SmsOrderResponse, String> {
    ensure_licensed(&state).await?;
    let key = api_key
        .filter(|s| !s.trim().is_empty() && !s.contains("[redacted]"))
        .or_else(|| state.db.load_settings().get("sms_api_key").and_then(|v| v.as_str()).map(ToString::to_string))
        .unwrap_or_default();
    Ok(SmsClient::new(key).order_number(&service, &country).await)
}

#[tauri::command]
pub async fn sms_check_code(
    state: State<'_, AppState>,
    order_id: String,
    api_key: Option<String>,
) -> Result<SmsCodeResponse, String> {
    ensure_licensed(&state).await?;
    let key = api_key
        .filter(|s| !s.trim().is_empty() && !s.contains("[redacted]"))
        .or_else(|| state.db.load_settings().get("sms_api_key").and_then(|v| v.as_str()).map(ToString::to_string))
        .unwrap_or_default();
    Ok(SmsClient::new(key).check_sms_code(&order_id).await)
}

#[tauri::command]
pub async fn scan_auto_reply_inbox(
    state: State<'_, AppState>,
    account_id: String,
    headless: bool,
) -> Result<AutoReplyOutcome, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let res = scan_auto_reply_inbox_cdp(&acc, &settings, headless).await?;
    if !res.threads.is_empty() {
        let _ = record_analytics_event("inquiry", res.threads.len() as u64);
        let pairs: Vec<(String, String)> = res
            .threads
            .iter()
            .map(|t| (t.buyer_name.clone(), t.listing_title.clone()))
            .collect();
        let _ = enroll_recovery_threads(&acc.id, &pairs);
    }
    state.db.append_log("INFO", "auto_reply", &res.message);
    Ok(res)
}

#[tauri::command]
pub async fn run_group_suite_action(
    state: State<'_, AppState>,
    account_id: String,
    group_url: String,
    action: String,
    post_text: String,
    image_paths: Option<Vec<String>>,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let imgs = image_paths.unwrap_or_default();
    let res = run_group_suite_cdp(&acc, &settings, &group_url, &action, &post_text, &imgs, headless).await?;
    state.db.append_log(
        "INFO",
        "groups",
        res.get("message").and_then(|v| v.as_str()).unwrap_or("Group Suite CDP action executed."),
    );
    Ok(res)
}

#[tauri::command]
pub async fn reply_auto_reply_thread(
    state: State<'_, AppState>,
    account_id: String,
    buyer_name: String,
    reply_text: String,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    // Apply phone/price safety guardrail if any PPC campaign is active
    let active_ppc = load_ppc_campaigns();
    let expected_phone = active_ppc
        .first()
        .and_then(|c| c.phone_numbers.first())
        .map(|s| s.as_str())
        .unwrap_or("");
    let safe_reply = if !expected_phone.is_empty() {
        validate_ai_reply(&reply_text, expected_phone, false, false)?
    } else {
        reply_text
    };
    let res = run_auto_reply_dispatch_cdp(&acc, &settings, &buyer_name, &safe_reply, headless).await?;
    state.db.append_log("INFO", "auto_reply", &format!("Reply dispatch for {buyer_name}: {res}"));
    Ok(res)
}

#[tauri::command]
pub async fn radars_snapshot(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(|| {
        json!({
            "leads": load_hunted_leads(),
            "audits": load_ghosting_audits(),
            "recoveryThreads": load_recovery_threads(),
            "ffmpegAvailable": detect_ffmpeg().is_some(),
        })
    })
    .await
    .map_err(|e| format!("Radar snapshot failed: {e}"))
}

#[tauri::command]
pub async fn add_hunted_lead_cmd(
    state: State<'_, AppState>,
    author_name: String,
    badge_text: String,
    source_context: String,
    snippet: String,
    niche: String,
) -> Result<HuntedLead, String> {
    ensure_licensed(&state).await?;
    add_hunted_lead(&author_name, &badge_text, &source_context, &snippet, &niche)
}

#[tauri::command]
pub async fn audit_ghosting_live(
    state: State<'_, AppState>,
    account_id: String,
    title: String,
    headless: bool,
) -> Result<Vec<ListingVisibilityAudit>, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let probe = audit_ghosted_listing_cdp(&acc, &settings, &title, headless).await?;
    let indexed = probe.get("indexed").and_then(|v| v.as_bool()).unwrap_or(false);
    let audit = ListingVisibilityAudit {
        listing_id: format!("audit_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]),
        title: title.clone(),
        account_id,
        location: "Marketplace Public Search".into(),
        is_indexed: indexed,
        status: if indexed { "HEALTHY_INDEXED" } else { "GHOSTED_SHADOWBANNED" }.into(),
        last_audited_at: omniseller_services::radars::now_unix_secs(),
        organic_impressions: 0,
        search_query_used: title,
        remediation_status: "none".into(),
    };
    save_ghosting_audit(audit)
}

#[tauri::command]
pub async fn preview_generated_identity(state: State<'_, AppState>, locale: String, gender: String) -> Result<GeneratedIdentity, String> {
    ensure_licensed(&state).await?;
    Ok(generate_identity(&locale, &gender))
}

#[tauri::command]
pub async fn video_library(state: State<'_, AppState>) -> Result<Vec<AIVideoRecord>, String> {
    ensure_licensed(&state).await?;
    Ok(load_video_library())
}

#[tauri::command]
pub async fn render_video_slideshow(
    state: State<'_, AppState>,
    title: String,
    niche: String,
    script: String,
    image_path: String,
    duration_seconds: u32,
) -> Result<AIVideoRecord, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || {
        render_slideshow_video(&title, &niche, &script, &image_path, duration_seconds)
    })
    .await
    .map_err(|e| format!("Video render failed: {e}"))?
}

#[tauri::command]
pub async fn speak_alert(state: State<'_, AppState>, text: String) -> Result<(), String> {
    ensure_signed_in(&state).await?;
    let _ = tokio::task::spawn_blocking(move || speak_voice_alert(&text)).await;
    Ok(())
}

#[tauri::command]
pub async fn location_preflight(state: State<'_, AppState>, state_code: String, limit: Option<usize>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.location_preflight(&state_code, limit.unwrap_or(25)))
        .await
        .map_err(|e| format!("Preflight failed: {e}"))?
}

#[tauri::command]
pub async fn pick_image_files(state: State<'_, AppState>) -> Result<Vec<String>, String> {
    ensure_signed_in(&state).await?;
    let files = rfd::AsyncFileDialog::new()
        .add_filter("Listing Photos", &["jpg", "jpeg", "png", "webp"])
        .pick_files()
        .await
        .unwrap_or_default();
    Ok(files.into_iter().map(|h| h.path().display().to_string()).collect())
}

#[tauri::command]
pub async fn pick_browser_executable_file(state: State<'_, AppState>) -> Result<Option<String>, String> {
    ensure_signed_in(&state).await?;
    let file = rfd::AsyncFileDialog::new()
        .add_filter("Browser Executable", &["exe"])
        .pick_file()
        .await;
    Ok(file.map(|h| h.path().display().to_string()))
}

#[tauri::command]
pub async fn browse_image_folder(state: State<'_, AppState>) -> Result<Option<String>, String> {
    ensure_signed_in(&state).await?;
    let folder = rfd::AsyncFileDialog::new().pick_folder().await;
    Ok(folder.map(|h| h.path().display().to_string()))
}

#[tauri::command]
pub async fn auth_resend_verification(state: State<'_, AppState>) -> Result<String, String> {
    state.auth.resend_verification_email().await
}

#[tauri::command]
pub async fn auth_check_verified(state: State<'_, AppState>) -> Result<AuthSessionDto, String> {
    state.auth.check_email_verified().await
}

#[tauri::command]
pub async fn auth_register_device(state: State<'_, AppState>) -> Result<AuthSessionDto, String> {
    state.auth.register_device().await
}

#[tauri::command]
pub fn auth_list_plans() -> Vec<SubscriptionPlanDto> {
    pricing_catalogue()
}

#[tauri::command]
pub async fn auth_get_offers_cmd(
    state: State<'_, AppState>,
    promo_code: Option<String>,
) -> Result<ActiveOffersBundle, String> {
    let sess = state.auth.auth_session(false).await;
    let email = sess.user.as_ref().map(|u| u.email.as_str());
    let settings = state.db.load_settings();
    let custom_url = settings
        .get("offers_github_url")
        .and_then(|v| v.as_str())
        .map(str::trim)
        .filter(|s| !s.is_empty());
    Ok(get_active_offers(custom_url, email, promo_code.as_deref()).await)
}

#[tauri::command]
pub async fn auth_select_plan(
    state: State<'_, AppState>,
    plan_id: String,
    billing_cycle: String,
) -> Result<AuthSessionDto, String> {
    state.auth.save_plan_selection(&plan_id, &billing_cycle).await
}

#[tauri::command]
pub async fn get_broadcast_notice(state: State<'_, AppState>) -> Result<Option<Value>, String> {
    Ok(state.auth.fetch_broadcast_notice().await)
}

#[tauri::command]
pub async fn aria_tools_catalog_cmd(state: State<'_, AppState>) -> Result<Vec<AriaToolSpec>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(aria_tool_catalog_live)
        .await
        .map_err(|e| format!("Tools catalog task interrupted: {e}"))
}

#[tauri::command]
pub async fn scrape_marketplace_listings(
    state: State<'_, AppState>,
    account_id: String,
    query: String,
    limit: Option<usize>,
    headless: bool,
) -> Result<Vec<ScrapedMarketplaceItem>, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    scrape_marketplace_listings_cdp(&acc, &settings, &query, limit.unwrap_or(20), headless).await
}

#[tauri::command]
pub async fn generate_totp_cmd(state: State<'_, AppState>, secret: String) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let (code, remaining) = generate_totp_code(&secret)?;
    Ok(json!({ "code": code, "remainingSeconds": remaining }))
}

#[tauri::command]
pub async fn hunt_group_leads_live(
    state: State<'_, AppState>,
    account_id: String,
    group_url: String,
    niche: String,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let kws: Vec<String> = niche
        .split(',')
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
        .collect();
    let raw_leads = hunt_group_leads_cdp(&acc, &settings, &group_url, &kws, headless).await?;
    let entries: Vec<(String, String, String, String, String)> = raw_leads
        .into_iter()
        .map(|lead| {
            (
                lead.author_name,
                lead.badge_text,
                group_url.clone(),
                lead.snippet,
                lead.matched_keyword,
            )
        })
        .collect();
    let (added_leads, blocked_admins) = add_hunted_leads_batch(&entries)?;
    Ok(json!({ "ok": true, "added": added_leads.len(), "blockedAdmins": blocked_admins }))
}

#[tauri::command]
pub async fn dispatch_recovery_touches(
    state: State<'_, AppState>,
    account_id: String,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let now = omniseller_services::radars::now_unix_secs();
    let mut threads = load_recovery_threads();
    let mut due_pairs = Vec::new();
    let mut planned_touches = Vec::new();
    for (idx, t) in threads.iter().enumerate() {
        if let Some((touch_num, msg)) = omniseller_services::radars::due_recovery_touch(t, now) {
            due_pairs.push((t.buyer_name.clone(), msg));
            planned_touches.push((idx, touch_num));
        }
    }
    if due_pairs.is_empty() {
        return Ok(json!({ "ok": true, "dispatched": 0, "message": "No buyer threads due for 2h/24h/48h follow-up." }));
    }
    let outcomes = dispatch_lead_recovery_cdp(&acc, &settings, &due_pairs, headless).await?;
    let mut sent = 0usize;
    for ((idx, touch_num), (_, ok, _)) in planned_touches.into_iter().zip(outcomes.iter()) {
        if *ok {
            sent += 1;
            if let Some(t) = threads.get_mut(idx) {
                t.current_touch = touch_num;
                t.last_touch_sent_at = now;
                if touch_num >= 3 {
                    t.status = "completed".into();
                }
            }
        }
    }
    if sent > 0 {
        let _ = omniseller_services::radars::save_recovery_threads(&threads);
    }
    Ok(json!({ "ok": sent > 0, "dispatched": sent, "attempted": outcomes.len() }))
}

#[tauri::command]
pub async fn warmup_account_live(
    state: State<'_, AppState>,
    account_id: String,
    steps: Option<usize>,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    warmup_account_cdp(&acc, &settings, steps.unwrap_or(4), headless).await
}

#[tauri::command]
pub async fn create_fb_account_cdp_cmd(
    state: State<'_, AppState>,
    account_id: Option<String>,
    locale: String,
    gender: String,
    contact: String,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let identity = generate_identity(&locale, &gender);
    let mut id_val = serde_json::to_value(&identity).unwrap_or_else(|_| json!({}));
    if let Some(obj) = id_val.as_object_mut() {
        obj.insert("contact".into(), json!(contact.trim()));
    }
    let acc = match account_id {
        Some(id) if !id.trim().is_empty() => state
            .db
            .get_decrypted_account(id.trim())?
            .ok_or_else(|| "Proxy profile account not found.".to_string())?,
        _ => omniseller_core::db::DecryptedAccount {
            id: format!("reg_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
            name: identity.full_name.clone(),
            login_method: "auto".into(),
            username: contact.trim().to_string(),
            password: identity.password.clone(),
            cookies: String::new(),
            c_user: String::new(),
            two_factor_secret: String::new(),
            group: "Created IDs".into(),
            profile_dir: format!("creator_{}", identity.first_name.to_lowercase()),
            preferred_browser: "auto".into(),
            browser_path: String::new(),
            status: "Login Required".into(),
            proxy: String::new(),
            proxy_type: "SOCKS5".into(),
            proxy_enabled: false,
        },
    };
    let acc_id_key = acc.id.clone();
    let settings = state.db.load_settings();
    let (res, opt_browser) = create_facebook_account_cdp(&acc, &settings, &id_val, false).await?;
    if let Some(browser) = opt_browser {
        if let Ok(mut map) = state.active_browsers.lock() {
            if let Some(prev) = map.remove(&acc_id_key) {
                close_browser(prev);
            }
            map.insert(acc_id_key.clone(), browser);
        }
    }
    Ok(json!({ "identity": identity, "accountId": acc_id_key, "cdp": res }))
}

#[tauri::command]
pub async fn load_facebook_drafts_cmd(state: State<'_, AppState>) -> Result<Vec<Value>, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || db.load_facebook_drafts(80))
        .await
        .map_err(|e| format!("Load drafts failed: {e}"))?
}

#[tauri::command]
pub async fn ppc_list_state(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let campaigns = load_ppc_campaigns();
    Ok(json!({
        "niches": ppc_niches(),
        "summary": ppc_summary_metrics(&campaigns),
        "campaigns": campaigns,
    }))
}

#[tauri::command]
pub async fn ppc_create_campaign_cmd(
    state: State<'_, AppState>,
    niche_id: String,
    name: String,
    phone_numbers: Vec<String>,
    target_locations: Vec<String>,
    notes: String,
) -> Result<PPCCampaign, String> {
    ensure_licensed(&state).await?;
    let camp = create_ppc_campaign(&niche_id, &name, phone_numbers, target_locations, &notes)?;
    state.db.append_log("INFO", "ppc", &format!("Created PPC campaign '{}'.", camp.name));
    Ok(camp)
}

#[tauri::command]
pub async fn ppc_delete_campaign_cmd(state: State<'_, AppState>, id: String) -> Result<Vec<PPCCampaign>, String> {
    ensure_licensed(&state).await?;
    delete_ppc_campaign(&id)
}

#[tauri::command]
pub async fn ppc_generate_ad_cmd(
    state: State<'_, AppState>,
    niche_id: String,
    phone: String,
    target_city: String,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    Ok(generate_ppc_listing_ad(&niche_id, &phone, &target_city))
}

#[tauri::command]
pub async fn ppc_record_call_cmd(
    state: State<'_, AppState>,
    campaign_id: String,
    caller_phone: String,
    duration_secs: u64,
    payout_override: Option<f64>,
) -> Result<PPCCampaign, String> {
    ensure_licensed(&state).await?;
    let updated = record_ppc_call_event(&campaign_id, &caller_phone, duration_secs, payout_override)?;
    let _ = record_analytics_event("phone_captured", 1);
    Ok(updated)
}

#[tauri::command]
pub async fn analyze_buyer_message_cmd(state: State<'_, AppState>, message: String) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    Ok(analyze_buyer_message(&message))
}

#[tauri::command]
pub async fn validate_ai_reply_cmd(
    state: State<'_, AppState>,
    reply: String,
    allowed_phone: String,
    pickup_only: bool,
    firm_price: bool,
) -> Result<String, String> {
    ensure_licensed(&state).await?;
    validate_ai_reply(&reply, &allowed_phone, pickup_only, firm_price)
}

#[tauri::command]
pub async fn run_organic_engagement_cmd(
    state: State<'_, AppState>,
    account_id: String,
    target_url: String,
    like_enabled: bool,
    comment_enabled: bool,
    comment_text: String,
    browse_reels: bool,
    headless: bool,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let acc = state
        .db
        .get_decrypted_account(&account_id)?
        .ok_or_else(|| "Account not found.".to_string())?;
    let settings = state.db.load_settings();
    let res = run_organic_engagement_cdp(
        &acc,
        &settings,
        &target_url,
        like_enabled,
        comment_enabled,
        &comment_text,
        browse_reels,
        headless,
    )
    .await?;
    state.db.append_log("INFO", "engagement", "Executed Organic Engagement CDP session.");
    Ok(res)
}

#[tauri::command]
pub async fn get_group_posts_history_cmd(state: State<'_, AppState>) -> Result<Vec<Value>, String> {
    ensure_licensed(&state).await?;
    Ok(load_group_posts_history())
}

#[tauri::command]
pub async fn get_analytics_summary_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || get_30_day_analytics_summary(&db))
        .await
        .map_err(|e| format!("Analytics summary failed: {e}"))
}

#[tauri::command]
pub async fn run_diagnostics_cmd(state: State<'_, AppState>) -> Result<Vec<DiagnosticCheck>, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || {
        let browsers = serde_json::to_value(detect_browsers(&db.load_settings())).unwrap_or_default();
        run_system_diagnostics(&db, browsers)
    })
    .await
    .map_err(|e| format!("Diagnostics failed: {e}"))
}

#[tauri::command]
pub async fn self_heal_system_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    let db = Arc::clone(&state.db);
    let res = tokio::task::spawn_blocking(move || db.self_heal_database())
        .await
        .map_err(|e| format!("Self heal failed: {e}"))??;
    state.db.append_log("INFO", "maintenance", "Executed SQLite self-heal & maintenance cleanup.");
    Ok(res)
}

#[tauri::command]
pub async fn support_list_messages_cmd(state: State<'_, AppState>) -> Result<Vec<Value>, String> {
    ensure_signed_in(&state).await?;
    state.auth.list_support_messages(50).await
}

#[tauri::command]
pub async fn support_send_message_cmd(
    state: State<'_, AppState>,
    text: String,
    customer_name: String,
) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    state.auth.send_support_message(&text, &customer_name).await
}

fn resolve_ai_creds(
    state: &AppState,
    provider: Option<String>,
    api_key: Option<String>,
    model: Option<String>,
) -> (String, String, String) {
    let settings = state.db.load_settings();
    let prov = provider
        .filter(|s| !s.trim().is_empty())
        .or_else(|| settings.get("ai_provider").and_then(|v| v.as_str()).map(ToString::to_string))
        .unwrap_or_else(|| "gemini".to_string());
    let key = api_key
        .filter(|s| !s.trim().is_empty() && !s.contains("[redacted]"))
        .or_else(|| {
            let k_name = if prov.eq_ignore_ascii_case("openai") {
                "openai_api_key"
            } else {
                "gemini_api_key"
            };
            settings.get(k_name).and_then(|v| v.as_str()).map(ToString::to_string)
        })
        .unwrap_or_default();
    let mdl = model
        .filter(|s| !s.trim().is_empty())
        .or_else(|| settings.get("ai_model").and_then(|v| v.as_str()).map(ToString::to_string))
        .unwrap_or_default();
    (prov, key, mdl)
}

#[tauri::command]
pub async fn ai_fetch_models_cmd(
    state: State<'_, AppState>,
    provider: Option<String>,
    api_key: Option<String>,
) -> Result<Vec<AiModelInfo>, String> {
    ensure_signed_in(&state).await?;
    let (prov, key, _) = resolve_ai_creds(&state, provider, api_key, None);
    fetch_available_models(&prov, &key).await
}

#[tauri::command]
pub async fn ai_test_benchmark_cmd(
    state: State<'_, AppState>,
    provider: Option<String>,
    api_key: Option<String>,
    model: Option<String>,
) -> Result<AiBenchmarkResult, String> {
    ensure_signed_in(&state).await?;
    let (prov, key, mdl) = resolve_ai_creds(&state, provider, api_key, model);
    let res = benchmark_ai_models(&prov, &key, &mdl).await;
    if res.ok && !res.best_model.is_empty() {
        let mut patch = json!({
            "ai_provider": res.provider,
            "ai_model": res.best_model,
        });
        if !key.trim().is_empty() {
            if let Some(obj) = patch.as_object_mut() {
                if res.provider == "openai" {
                    obj.insert("openai_api_key".into(), json!(key));
                } else {
                    obj.insert("gemini_api_key".into(), json!(key));
                }
            }
        }
        let _ = state.db.save_settings(patch);
    }
    Ok(res)
}

#[tauri::command]
pub async fn ai_generate_listing_cmd(
    state: State<'_, AppState>,
    topic: String,
    category: String,
    condition: String,
    price: String,
    notes: String,
    title_count: Option<usize>,
    model_override: Option<String>,
) -> Result<GeneratedListingPackage, String> {
    ensure_licensed(&state).await?;
    let mut pkg = generate_marketplace_listing_routed(
        &state.db,
        &topic,
        &category,
        &condition,
        &price,
        &notes,
        title_count.unwrap_or(6),
        model_override.as_deref(),
    )
    .await?;
    pkg.locations = allocate_locations(&state.db, &["TX".to_string()], 5);
    state.db.append_log(
        "INFO",
        "ai",
        &format!("Generated structured listing package via {} ({} ms).", pkg.used_model, pkg.latency_ms),
    );
    Ok(pkg)
}

#[tauri::command]
pub async fn ai_photos_to_listing_cmd(
    state: State<'_, AppState>,
    image_paths: Vec<String>,
    hint_category: String,
    notes: String,
    _model_override: Option<String>,
) -> Result<GeneratedListingPackage, String> {
    ensure_licensed(&state).await?;
    let mut pkg = analyze_photos_to_listing_routed(&state.db, &image_paths, &hint_category, &notes).await?;
    pkg.locations = allocate_locations(&state.db, &["TX".to_string()], 5);
    state.db.append_log(
        "INFO",
        "ai",
        &format!("Analyzed {} photo(s) via {} ({} ms).", image_paths.len(), pkg.used_model, pkg.latency_ms),
    );
    Ok(pkg)
}

#[tauri::command]
pub async fn ai_generate_comments_cmd(
    state: State<'_, AppState>,
    topic: String,
    tone: String,
    count: Option<usize>,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let (comments, used_model) = generate_engagement_comments_routed(&state.db, &topic, &tone, count.unwrap_or(8)).await?;
    Ok(json!({ "comments": comments, "usedModel": used_model }))
}

#[tauri::command]
pub async fn ai_generate_images_cmd(
    state: State<'_, AppState>,
    prompt: String,
    engine: String,
    count: Option<usize>,
) -> Result<Vec<String>, String> {
    ensure_licensed(&state).await?;
    let (prov, key, _) = resolve_ai_creds(&state, None, None, None);
    let paths = generate_product_images(&prov, &key, &prompt, &engine, count.unwrap_or(1)).await?;
    state.db.append_log("INFO", "ai", &format!("Generated {} AI product image(s) ({engine}).", paths.len()));
    Ok(paths)
}

#[tauri::command]
pub async fn open_external_url(state: State<'_, AppState>, url: String) -> Result<(), String> {
    let trimmed = url.trim();
    let sess = state.auth.auth_session(false).await;
    if !sess.signed_in {
        // Before sign-in, permit only official support & AuthGate links.
        let lower = trimmed.to_ascii_lowercase();
        let allowed_pre_auth = [
            "https://wa.me/",
            "https://api.whatsapp.com/",
            "https://lasharysoftwares.online",
            "https://lasharyfbmarketsuite.pages.dev",
        ]
        .iter()
        .any(|prefix| lower.starts_with(prefix));
        if !allowed_pre_auth {
            return Err("Sign in before opening external links.".to_string());
        }
    }
    open_url_in_os(trimmed)
}

// =========================================================================
// MarketDesk v2.4.0 — CLI Persistence, Stop, Neural Voice, Memory,
// Multimodal Video/Audio Perception, Code Studio, Social Autopilot & Auto-Inbox
// =========================================================================

#[tauri::command]
pub async fn cli_get_selection_cmd(state: State<'_, AppState>) -> Result<CliSelectionState, String> {
    ensure_signed_in(&state).await?;
    Ok(get_active_cli_selection(&state.db))
}

#[tauri::command]
pub async fn cli_clear_models_cache_cmd(
    state: State<'_, AppState>,
    engine_id: Option<String>,
) -> Result<(), String> {
    ensure_signed_in(&state).await?;
    clear_cli_models_cache(engine_id.as_deref());
    Ok(())
}

#[tauri::command]
pub async fn deskpilot_stop_turn_cmd(state: State<'_, AppState>) -> Result<bool, String> {
    ensure_signed_in(&state).await?;
    abort_computer_use();
    Ok(cancel_active_turn())
}

#[tauri::command]
pub async fn aria_get_greeting_cmd(
    state: State<'_, AppState>,
    user_name: Option<String>,
) -> Result<AriaGreetingPayload, String> {
    let sess = state.auth.auth_session(false).await;
    let derived_name = user_name
        .filter(|s| !s.trim().is_empty())
        .or_else(|| {
            sess.user
                .as_ref()
                .map(|u| {
                    if !u.display_name.trim().is_empty() {
                        u.display_name.clone()
                    } else {
                        u.email.clone()
                    }
                })
                .filter(|s| !s.trim().is_empty())
        });
    Ok(build_time_of_day_greeting(&state.db, derived_name.as_deref(), None))
}

#[tauri::command]
pub async fn aria_voice_presets_cmd() -> Result<Value, String> {
    Ok(json!({
        "presets": voice_presets(),
        "offlinePack": kokoro_offline_pack_status(),
    }))
}

#[tauri::command]
pub async fn aria_speak_voice_cmd(
    state: State<'_, AppState>,
    text: String,
    preset_id: Option<String>,
) -> Result<SynthesizedVoiceClip, String> {
    ensure_signed_in(&state).await?;
    let mem = omniseller_services::load_protected_memory();
    let chosen = preset_id
        .filter(|s| !s.trim().is_empty())
        .or_else(|| {
            if mem.preferred_voice_preset.trim().is_empty() {
                None
            } else {
                Some(mem.preferred_voice_preset)
            }
        });
    Ok(synthesize_aria_voice(&text, chosen.as_deref()).await)
}

#[tauri::command]
pub async fn aria_memory_get_cmd(state: State<'_, AppState>) -> Result<ProtectedMemoryStore, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(omniseller_services::load_protected_memory)
        .await
        .map_err(|e| format!("Memory read failed: {e}"))
}

#[tauri::command]
pub async fn aria_memory_upsert_cmd(
    state: State<'_, AppState>,
    category: String,
    label: String,
    value: String,
) -> Result<ProtectedMemoryStore, String> {
    ensure_signed_in(&state).await?;
    if label.eq_ignore_ascii_case("display_name") {
        let _ = state.db.set_setting("user_display_name", Value::String(value.trim().to_string()));
    }
    tokio::task::spawn_blocking(move || upsert_memory_preference(&category, &label, &value))
        .await
        .map_err(|e| format!("Memory save failed: {e}"))?
}

#[tauri::command]
pub async fn aria_memory_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<ProtectedMemoryStore, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || delete_memory_preference(&id))
        .await
        .map_err(|e| format!("Memory delete failed: {e}"))?
}

#[tauri::command]
pub async fn aria_threads_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<AssistantThreadSummary>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(list_thread_summaries)
        .await
        .map_err(|e| format!("Threads list failed: {e}"))
}

#[tauri::command]
pub async fn aria_thread_get_cmd(
    state: State<'_, AppState>,
    thread_id: String,
) -> Result<Option<AssistantThreadRecord>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || get_thread_record(&thread_id))
        .await
        .map_err(|e| format!("Thread load failed: {e}"))
}

#[tauri::command]
pub async fn aria_thread_save_cmd(
    state: State<'_, AppState>,
    record: AssistantThreadRecord,
) -> Result<Vec<AssistantThreadSummary>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || save_thread_record(record))
        .await
        .map_err(|e| format!("Thread save failed: {e}"))?
}

#[tauri::command]
pub async fn aria_thread_delete_cmd(
    state: State<'_, AppState>,
    thread_id: String,
) -> Result<Vec<AssistantThreadSummary>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || delete_thread_record(&thread_id))
        .await
        .map_err(|e| format!("Thread delete failed: {e}"))?
}

#[tauri::command]
pub async fn autostart_get_cmd(state: State<'_, AppState>) -> Result<AutostartStatus, String> {
    ensure_signed_in(&state).await?;
    Ok(get_autostart_status())
}

#[tauri::command]
pub async fn autostart_set_cmd(
    state: State<'_, AppState>,
    enabled: bool,
) -> Result<AutostartStatus, String> {
    ensure_signed_in(&state).await?;
    let st = set_autostart_enabled(enabled)?;
    let _ = state.db.set_setting("windows_autostart", Value::Bool(st.enabled));
    Ok(st)
}

#[tauri::command]
pub async fn media_pick_any_file_cmd(state: State<'_, AppState>) -> Result<Option<String>, String> {
    ensure_signed_in(&state).await?;
    let file = rfd::AsyncFileDialog::new()
        .add_filter(
            "Media, Video, Audio & Photos",
            &["mp4", "mov", "webm", "mkv", "wav", "mp3", "m4a", "ogg", "jpg", "jpeg", "png", "webp", "csv"],
        )
        .pick_file()
        .await;
    Ok(file.map(|h| h.path().display().to_string()))
}

#[tauri::command]
pub async fn media_inspect_video_cmd(
    state: State<'_, AppState>,
    path: String,
) -> Result<VideoInspectionReport, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || inspect_video_media(&path))
        .await
        .map_err(|e| format!("Video inspection task failed: {e}"))?
}

#[tauri::command]
pub async fn media_inspect_audio_cmd(
    state: State<'_, AppState>,
    path: String,
) -> Result<AudioInspectionReport, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || inspect_audio_media(&path))
        .await
        .map_err(|e| format!("Audio inspection task failed: {e}"))?
}

#[tauri::command]
pub async fn studio_templates_cmd() -> Result<Vec<ShowcaseTemplateCard>, String> {
    Ok(curated_showcase_templates())
}

#[tauri::command]
pub async fn studio_generate_project_cmd(
    state: State<'_, AppState>,
    req: CodeStudioGenerateRequest,
) -> Result<CodeStudioProject, String> {
    ensure_licensed(&state).await?;
    Ok(build_code_studio_project(&req))
}

#[tauri::command]
pub async fn studio_synthesize_music_cmd(
    state: State<'_, AppState>,
    mood: String,
    duration_secs: Option<f32>,
) -> Result<String, String> {
    ensure_licensed(&state).await?;
    let dur = duration_secs.unwrap_or(9.0);
    tokio::task::spawn_blocking(move || synthesize_studio_music_wav(&mood, dur))
        .await
        .map_err(|e| format!("Music synth failed: {e}"))?
}

#[tauri::command]
pub async fn studio_save_export_cmd(
    state: State<'_, AppState>,
    title: String,
    ext: String,
    base64_data: String,
) -> Result<String, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || save_creator_export_file(&title, &ext, &base64_data))
        .await
        .map_err(|e| format!("Export save failed: {e}"))?
}

#[tauri::command]
pub async fn studio_list_exports_cmd(state: State<'_, AppState>) -> Result<Vec<Value>, String> {
    ensure_signed_in(&state).await?;
    Ok(list_creator_exports())
}

#[tauri::command]
pub async fn studio_delete_export_cmd(
    state: State<'_, AppState>,
    path: String,
) -> Result<(), String> {
    ensure_signed_in(&state).await?;
    delete_creator_export(&path)
}

#[tauri::command]
pub async fn studio_toolchain_status_cmd(
    state: State<'_, AppState>,
) -> Result<StudioToolchainStatus, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(inspect_studio_toolchain)
        .await
        .map_err(|e| format!("Toolchain check failed: {e}"))
}

#[tauri::command]
pub async fn studio_render_blender_cmd(
    state: State<'_, AppState>,
    title: String,
    prompt: String,
    niche: Option<String>,
    aspect_ratio: Option<String>,
    accent_hex: Option<String>,
) -> Result<BlenderRenderOutcome, String> {
    ensure_licensed(&state).await?;
    let n = niche.unwrap_or_else(|| "studio_3d".into());
    let ar = aspect_ratio.unwrap_or_else(|| "9:16".into());
    let acc = accent_hex.unwrap_or_else(|| "#10B981".into());
    tokio::task::spawn_blocking(move || render_blender_studio_still(&title, &prompt, &n, &ar, &acc))
        .await
        .map_err(|e| format!("Blender render task failed: {e}"))?
}

// =========================================================================
// MarketDesk v2.6.0 — Pure-Rust OpenField / Higgsfield Cinema Studio & Music
// =========================================================================

#[tauri::command]
pub async fn openfield_catalog_cmd() -> Result<OpenFieldCatalog, String> {
    Ok(build_openfield_catalog())
}

#[tauri::command]
pub async fn openfield_music_tracks_cmd() -> Result<Vec<StudioMusicTrackInfo>, String> {
    Ok(studio_music_catalog())
}

#[tauri::command]
pub async fn openfield_render_music_cmd(
    state: State<'_, AppState>,
    track_id: String,
    duration_secs: Option<f32>,
) -> Result<StudioMusicRenderResult, String> {
    ensure_licensed(&state).await?;
    let dur = duration_secs.unwrap_or(12.0);
    tokio::task::spawn_blocking(move || render_studio_music_track(&track_id, dur))
        .await
        .map_err(|e| format!("Music render failed: {e}"))?
}

#[tauri::command]
pub async fn openfield_cast_list_cmd(state: State<'_, AppState>) -> Result<Vec<StudioCastMember>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(load_studio_cast)
        .await
        .map_err(|e| format!("Cast load failed: {e}"))
}

#[tauri::command]
pub async fn openfield_cast_upsert_cmd(
    state: State<'_, AppState>,
    member: StudioCastMember,
) -> Result<Vec<StudioCastMember>, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || upsert_studio_cast(member))
        .await
        .map_err(|e| format!("Cast save failed: {e}"))?
}

#[tauri::command]
pub async fn openfield_cast_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<Vec<StudioCastMember>, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(move || delete_studio_cast(&id))
        .await
        .map_err(|e| format!("Cast delete failed: {e}"))?
}

#[tauri::command]
pub async fn openfield_plan_shots_cmd(
    state: State<'_, AppState>,
    prompt: String,
    shot_count: Option<usize>,
) -> Result<Vec<OpenFieldSceneShot>, String> {
    ensure_licensed(&state).await?;
    Ok(plan_openfield_scene_shots(&prompt, shot_count.unwrap_or(4)))
}

#[tauri::command]
pub async fn openfield_job_submit_cmd(
    state: State<'_, AppState>,
    req: StudioJobRequest,
) -> Result<StudioJobRecord, String> {
    ensure_licensed(&state).await?;
    submit_background_studio_job(req)
}

#[tauri::command]
pub async fn openfield_jobs_list_cmd(state: State<'_, AppState>) -> Result<Vec<StudioJobRecord>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(load_studio_jobs)
        .await
        .map_err(|e| format!("Studio jobs load failed: {e}"))
}

#[tauri::command]
pub async fn openfield_job_delete_cmd(
    state: State<'_, AppState>,
    job_id: String,
) -> Result<Vec<StudioJobRecord>, String> {
    ensure_signed_in(&state).await?;
    tokio::task::spawn_blocking(move || delete_studio_job(&job_id))
        .await
        .map_err(|e| format!("Studio job delete failed: {e}"))?
}

#[tauri::command]
pub async fn openfield_active_count_cmd() -> Result<Value, String> {
    Ok(json!({
        "activeStudioJobs": active_background_studio_jobs(),
        "activeAriaTurns": active_aria_turns(),
    }))
}

#[tauri::command]
pub async fn social_channels_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<SocialChannelAccount>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_social_channels(&state.db))
}

#[tauri::command]
pub async fn social_channel_save_cmd(
    state: State<'_, AppState>,
    channel: SocialChannelAccount,
) -> Result<Vec<SocialChannelAccount>, String> {
    ensure_signed_in(&state).await?;
    save_social_channel(&state.db, channel)
}

#[tauri::command]
pub async fn social_channel_open_login_cmd(
    state: State<'_, AppState>,
    channel_id: String,
    platform: String,
    proxy: Option<String>,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let (launched, url) =
        open_social_channel_login(&channel_id, &platform, proxy.as_deref().unwrap_or("")).await?;
    let key = format!("social_{platform}_{channel_id}");
    if let Ok(mut map) = state.active_browsers.lock() {
        map.insert(key.clone(), launched);
    }
    Ok(json!({ "ok": true, "sessionKey": key, "url": url }))
}

#[tauri::command]
pub async fn social_publish_post_cmd(
    state: State<'_, AppState>,
    req: SocialPublishRequest,
    proxy: Option<String>,
) -> Result<SocialPublishOutcome, String> {
    ensure_licensed(&state).await?;
    Ok(publish_social_post_cdp(&req, proxy.as_deref().unwrap_or("")).await)
}

#[tauri::command]
pub async fn autopilot_pipelines_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<DailyAutopilotPipeline>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_autopilot_pipelines(&state.db))
}

#[tauri::command]
pub async fn autopilot_pipeline_save_cmd(
    state: State<'_, AppState>,
    pipeline: DailyAutopilotPipeline,
) -> Result<Vec<DailyAutopilotPipeline>, String> {
    ensure_licensed(&state).await?;
    save_autopilot_pipeline(&state.db, pipeline)
}

#[tauri::command]
pub async fn autopilot_pipeline_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<Vec<DailyAutopilotPipeline>, String> {
    ensure_signed_in(&state).await?;
    delete_autopilot_pipeline(&state.db, &id)
}

#[tauri::command]
pub async fn autopilot_schedule_week_cmd(
    state: State<'_, AppState>,
    pipeline_id: String,
) -> Result<Vec<CalendarQueueItem>, String> {
    ensure_licensed(&state).await?;
    schedule_pipeline_week(&state.db, &pipeline_id)
}

#[tauri::command]
pub async fn brand_kit_get_cmd(state: State<'_, AppState>) -> Result<CreatorBrandKit, String> {
    ensure_signed_in(&state).await?;
    Ok(load_brand_kit(&state.db))
}

#[tauri::command]
pub async fn brand_kit_save_cmd(
    state: State<'_, AppState>,
    kit: CreatorBrandKit,
) -> Result<CreatorBrandKit, String> {
    ensure_signed_in(&state).await?;
    save_brand_kit(&state.db, kit)
}

#[tauri::command]
pub async fn calendar_queue_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<CalendarQueueItem>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_calendar_queue(&state.db))
}

#[tauri::command]
pub async fn calendar_queue_upsert_cmd(
    state: State<'_, AppState>,
    item: CalendarQueueItem,
) -> Result<Vec<CalendarQueueItem>, String> {
    ensure_signed_in(&state).await?;
    upsert_calendar_item(&state.db, item)
}

#[tauri::command]
pub async fn calendar_queue_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<Vec<CalendarQueueItem>, String> {
    ensure_signed_in(&state).await?;
    delete_calendar_item(&state.db, &id)
}

#[tauri::command]
pub async fn auto_inbox_config_get_cmd(
    state: State<'_, AppState>,
) -> Result<AutoInboxConfig, String> {
    ensure_signed_in(&state).await?;
    Ok(load_auto_inbox_config(&state.db))
}

#[tauri::command]
pub async fn auto_inbox_config_save_cmd(
    state: State<'_, AppState>,
    config: AutoInboxConfig,
) -> Result<AutoInboxConfig, String> {
    ensure_licensed(&state).await?;
    save_auto_inbox_config(&state.db, config)
}

#[tauri::command]
pub async fn auto_inbox_log_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<AutoInboxLogItem>, String> {
    ensure_signed_in(&state).await?;
    Ok(load_auto_inbox_log(&state.db))
}

#[tauri::command]
pub async fn swarm_roster_cmd() -> Result<Vec<AgentProfile>, String> {
    Ok(swarm_agent_roster())
}

/// Executes one isolated background Auto-Inbox sweep for active accounts.
/// Yields safely whenever manual Marketplace automation is running to prevent Chrome locks,
/// and uses an isolated fast background model so user's primary Aria chat model is NEVER altered.
pub async fn execute_auto_inbox_sweep(state: &AppState) -> Result<usize, String> {
    let is_busy = state
        .automation
        .lock()
        .map(|a| a.running)
        .unwrap_or(false);
    if is_busy {
        return Ok(0);
    }

    let mut cfg = load_auto_inbox_config(&state.db);
    let accounts = state.db.load_accounts().unwrap_or_default();
    let inbox_concurrency = live_ram_budget_snapshot().max_browser_worker_slots.clamp(2, 12);
    let targets: Vec<_> = accounts
        .into_iter()
        .filter(|a| {
            a.status.eq_ignore_ascii_case("Active")
                && (cfg.account_ids.is_empty() || cfg.account_ids.contains(&a.id))
        })
        .take(inbox_concurrency)
        .collect();

    if targets.is_empty() {
        return Ok(0);
    }

    let settings = state.db.load_settings();
    let mut replied_count = 0usize;

    for summary in targets {
        let Ok(Some(acc)) = state.db.get_decrypted_account(&summary.id) else {
            continue;
        };
        let Ok(scan) = scan_auto_reply_inbox_cdp(&acc, &settings, true).await else {
            continue;
        };
        for th in scan.threads.into_iter().take(6) {
            let buyer = th.buyer_name.trim();
            let snippet = th.snippet.trim();
            let listing = if th.listing_title.trim().is_empty() {
                "Marketplace listing"
            } else {
                th.listing_title.trim()
            };
            if buyer.is_empty() || snippet.is_empty() {
                continue;
            }
            let dedup = compute_message_dedup_hash(&acc.id, buyer, snippet);
            if has_replied_to_hash(&state.db, &dedup) {
                continue;
            }
            let rate_key = format!("{}:{}", acc.id, buyer);
            if !check_and_record_thread_rate_limit(&rate_key, cfg.max_replies_per_thread_hour) {
                continue;
            }
            // Safety escalation guard: NEVER auto-reply to angry/scam/dispute/police messages!
            let buyer_analysis = analyze_buyer_message(snippet);
            if buyer_analysis.get("isEscalated").and_then(|v| v.as_bool()).unwrap_or(false) {
                let intent_label = buyer_analysis.get("intent").and_then(|v| v.as_str()).unwrap_or("ESCALATED");
                state.db.append_log(
                    "WARN",
                    "auto_inbox",
                    &format!(
                        "Escalated buyer thread '{}' on '{}' skipped for manual review (intent={}).",
                        buyer, acc.name, intent_label
                    ),
                );
                continue;
            }

            let (reply_text, intent, worker_model) =
                draft_isolated_auto_reply(&state.db, buyer, snippet, listing, &cfg.tone).await;

            if let Ok(outcome) =
                run_auto_reply_dispatch_cdp(&acc, &settings, buyer, &reply_text, true).await
            {
                let dispatched = outcome
                    .get("ok")
                    .and_then(|v| v.as_bool())
                    .unwrap_or(false);
                if dispatched {
                    mark_replied_hash(&state.db, &dedup);
                    replied_count += 1;
                    append_auto_inbox_log(
                        &state.db,
                        AutoInboxLogItem {
                            id: uuid::Uuid::new_v4().to_string(),
                            account_name: acc.name.clone(),
                            buyer_name: buyer.to_string(),
                            incoming_preview: snippet.chars().take(120).collect(),
                            reply_sent: reply_text,
                            intent,
                            worker_model,
                            timestamp: Utc::now().to_rfc3339(),
                        },
                    );
                }
            }
        }
    }

    cfg.last_check_at = Utc::now().to_rfc3339();
    cfg.total_auto_replied = cfg.total_auto_replied.saturating_add(replied_count as u32);
    let _ = save_auto_inbox_config(&state.db, cfg);
    Ok(replied_count)
}

#[tauri::command]
pub async fn auto_inbox_run_once_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let count = execute_auto_inbox_sweep(&state).await?;
    Ok(json!({ "ok": true, "replied": count }))
}

// =========================================================================
// MarketDesk v2.5.0 — Live RAM Governor, Generative Scene Compiler,
// Voice-to-Voice STT, Skydive Windows UIA Operator, Pinterest Discovery &
// Complete Legacy OmniSeller Listings Parity
// =========================================================================

#[tauri::command]
pub async fn ram_budget_get_cmd(state: State<'_, AppState>) -> Result<LiveRamBudget, String> {
    ensure_signed_in(&state).await?;
    Ok(live_ram_budget_snapshot())
}

#[tauri::command]
pub async fn ram_max_agents_set_cmd(
    state: State<'_, AppState>,
    max_agents: Option<usize>,
) -> Result<LiveRamBudget, String> {
    ensure_signed_in(&state).await?;
    set_user_max_ai_agents(max_agents);
    let _ = state.db.save_settings(json!({
        "ram_max_ai_agents": max_agents.unwrap_or(0),
    }));
    Ok(live_ram_budget_snapshot())
}

#[tauri::command]
pub async fn scene_program_compile_cmd(
    state: State<'_, AppState>,
    prompt: String,
    style: Option<String>,
    aspect_ratio: Option<String>,
    output_kind: Option<String>,
    source_image_url: Option<String>,
    engine_id: Option<String>,
    model: Option<String>,
    effort: Option<String>,
) -> Result<SceneProgramV2, String> {
    ensure_licensed(&state).await?;
    let turn_id = uuid::Uuid::new_v4().simple().to_string();
    let cancel_tok = begin_cancellable_turn_with_id(&turn_id);
    let prog = compile_scene_program_with_ai(
        &state.db,
        &prompt,
        style.as_deref().unwrap_or(""),
        aspect_ratio.as_deref().unwrap_or("9:16"),
        output_kind.as_deref().unwrap_or("video"),
        source_image_url,
        engine_id.as_deref(),
        model.as_deref(),
        effort.as_deref(),
        cancel_tok,
    )
    .await;
    finish_cancellable_turn(&turn_id);
    Ok(prog)
}

#[tauri::command]
pub async fn voice_transcribe_wav_cmd(
    state: State<'_, AppState>,
    wav_base64: String,
) -> Result<VoiceTranscriptionResult, String> {
    ensure_signed_in(&state).await?;
    Ok(transcribe_wav_base64(&state.db, &wav_base64).await)
}

#[tauri::command]
pub async fn voice_prepare_summary_cmd(
    raw_text: String,
    max_chars: Option<usize>,
) -> Result<String, String> {
    Ok(prepare_spoken_summary(&raw_text, max_chars.unwrap_or(180)))
}

#[tauri::command]
pub async fn desktop_list_windows_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<DesktopWindowInfo>, String> {
    ensure_licensed(&state).await?;
    tokio::task::spawn_blocking(list_desktop_windows)
        .await
        .map_err(|e| format!("Window list error: {e}"))
}

#[tauri::command]
pub async fn desktop_uia_map_cmd(
    state: State<'_, AppState>,
    window_title: Option<String>,
    max_elements: Option<usize>,
) -> Result<WindowUiaMap, String> {
    ensure_licensed(&state).await?;
    let target_hwnd = window_title
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .and_then(|q| {
            let ql = q.to_ascii_lowercase();
            list_desktop_windows()
                .into_iter()
                .find(|w| w.title.to_ascii_lowercase().contains(&ql))
                .map(|w| w.hwnd)
        });
    capture_window_uia_map(target_hwnd, true, max_elements.unwrap_or(60)).await
}

#[tauri::command]
pub async fn desktop_inspect_live_cmd(
    state: State<'_, AppState>,
    question: String,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let (answer, preview, uia, model) = inspect_live_desktop_with_uia(&state.db, &question).await?;
    Ok(json!({
        "ok": true,
        "answer": answer,
        "previewDataUrl": preview,
        "uiaMap": uia,
        "model": model,
    }))
}

#[tauri::command]
pub async fn computer_use_run_cmd(
    state: State<'_, AppState>,
    goal: String,
    mode: Option<String>,
    max_steps: Option<usize>,
) -> Result<ComputerUseRunReport, String> {
    ensure_licensed(&state).await?;
    let run_mode = mode.unwrap_or_else(|| "autonomous".into());
    Ok(run_skydive_autonomous_goal(&state.db, &goal, &run_mode, max_steps.unwrap_or(6)).await)
}

#[tauri::command]
pub async fn computer_use_abort_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    abort_computer_use();
    Ok(computer_use_status_json())
}

#[tauri::command]
pub async fn computer_use_status_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    Ok(computer_use_status_json())
}

#[tauri::command]
pub async fn pinterest_search_cmd(
    state: State<'_, AppState>,
    query: String,
    limit: Option<usize>,
) -> Result<PinterestSearchResult, String> {
    ensure_signed_in(&state).await?;
    Ok(search_pinterest_visuals(&query, limit.unwrap_or(10)).await)
}

fn natural_sort_key(name: &str) -> (u64, String) {
    let digits: String = name.chars().take_while(|c| c.is_ascii_digit()).collect();
    if let Ok(n) = digits.parse::<u64>() {
        (n, name.to_ascii_lowercase())
    } else {
        (u64::MAX, name.to_ascii_lowercase())
    }
}

#[tauri::command]
pub async fn scan_folder_images_cmd(
    state: State<'_, AppState>,
    folder_path: Option<String>,
) -> Result<Vec<String>, String> {
    ensure_signed_in(&state).await?;
    let resolved = match folder_path.filter(|s| !s.trim().is_empty()) {
        Some(p) => p,
        None => {
            let Some(handle) = rfd::AsyncFileDialog::new().pick_folder().await else {
                return Ok(Vec::new());
            };
            handle.path().display().to_string()
        }
    };
    tokio::task::spawn_blocking(move || {
        let mut imgs = scan_image_folder(&resolved);
        imgs.sort_by_key(|p| {
            let fname = std::path::Path::new(p)
                .file_name()
                .and_then(|s| s.to_str())
                .unwrap_or(p);
            natural_sort_key(fname)
        });
        imgs
    })
    .await
    .map_err(|e| format!("Image folder scan failed: {e}"))
}

#[tauri::command]
pub async fn import_product_subfolders_cmd(
    state: State<'_, AppState>,
    parent_folder: Option<String>,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let resolved = match parent_folder.filter(|s| !s.trim().is_empty()) {
        Some(p) => p,
        None => {
            let Some(handle) = rfd::AsyncFileDialog::new().pick_folder().await else {
                return Ok(json!({ "ok": false, "cancelled": true, "products": [] }));
            };
            handle.path().display().to_string()
        }
    };
    tokio::task::spawn_blocking(move || -> Result<Value, String> {
        let root = std::path::Path::new(&resolved);
        if !root.is_dir() {
            return Err("Selected path is not a valid folder.".into());
        }
        let mut subdirs: Vec<std::path::PathBuf> = std::fs::read_dir(root)
            .map_err(|e| format!("Could not read folder: {e}"))?
            .flatten()
            .map(|e| e.path())
            .filter(|p| p.is_dir())
            .collect();
        subdirs.sort_by_key(|p| {
            let n = p.file_name().and_then(|s| s.to_str()).unwrap_or("");
            natural_sort_key(n)
        });
        let mut products = Vec::new();
        for sub in subdirs {
            let folder_name = sub
                .file_name()
                .and_then(|s| s.to_str())
                .unwrap_or("Product")
                .trim()
                .to_string();
            let mut imgs = scan_image_folder(&sub.to_string_lossy());
            imgs.sort_by_key(|p| {
                let fname = std::path::Path::new(p)
                    .file_name()
                    .and_then(|s| s.to_str())
                    .unwrap_or(p);
                natural_sort_key(fname)
            });
            if imgs.is_empty() {
                continue;
            }
            let title_hint = if folder_name.chars().all(|c| c.is_ascii_digit()) {
                format!("Product #{folder_name}")
            } else {
                folder_name.replace(['_', '-'], " ")
            };
            products.push(json!({
                "id": format!("prod_{}", &uuid::Uuid::new_v4().simple().to_string()[..8]),
                "title": title_hint,
                "price": "",
                "category": "Miscellaneous",
                "condition": "Like New",
                "description": "",
                "location": "",
                "tags": [],
                "images": imgs,
                "folderName": folder_name,
            }));
        }
        Ok(json!({
            "ok": true,
            "rootFolder": resolved,
            "count": products.len(),
            "products": products,
        }))
    })
    .await
    .map_err(|e| format!("Subfolder import failed: {e}"))?
}

#[tauri::command]
pub async fn export_listings_backup_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_signed_in(&state).await?;
    let default_name = format!("marketdesk_listings_backup_{}.json", Utc::now().format("%Y%m%d"));
    let Some(file) = rfd::AsyncFileDialog::new()
        .set_file_name(&default_name)
        .add_filter("JSON Backup", &["json"])
        .save_file()
        .await
    else {
        return Ok(json!({ "ok": false, "cancelled": true }));
    };
    let groups = state.db.load_listing_groups()?;
    let payload = json!({
        "app": APP_NAME,
        "version": APP_VERSION,
        "exportedAt": Utc::now().to_rfc3339(),
        "count": groups.len(),
        "groups": groups,
    });
    let raw = serde_json::to_string_pretty(&payload).map_err(|e| e.to_string())?;
    std::fs::write(file.path(), raw).map_err(|e| format!("Failed writing backup: {e}"))?;
    Ok(json!({
        "ok": true,
        "path": file.path().display().to_string(),
        "count": groups.len(),
    }))
}

#[tauri::command]
pub async fn restore_listings_backup_cmd(state: State<'_, AppState>) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let Some(file) = rfd::AsyncFileDialog::new()
        .add_filter("JSON Backup", &["json"])
        .pick_file()
        .await
    else {
        return Ok(json!({ "ok": false, "cancelled": true, "restored": 0 }));
    };
    let raw = std::fs::read_to_string(file.path()).map_err(|e| format!("Failed reading backup: {e}"))?;
    let parsed: Value = serde_json::from_str(&raw).map_err(|e| format!("Invalid JSON backup: {e}"))?;
    let arr = parsed
        .get("groups")
        .and_then(|v| v.as_array())
        .or_else(|| parsed.as_array())
        .ok_or_else(|| "Backup file does not contain a listing groups array.".to_string())?;
    let mut restored = 0usize;
    for entry in arr {
        let name = entry
            .get("name")
            .and_then(|v| v.as_str())
            .map(str::trim)
            .filter(|s| !s.is_empty());
        let data = entry.get("data").cloned();
        if let (Some(n), Some(d)) = (name, data) {
            if state.db.save_listing_group(n, d).is_ok() {
                restored += 1;
            }
        }
    }
    Ok(json!({
        "ok": true,
        "path": file.path().display().to_string(),
        "restored": restored,
    }))
}

#[tauri::command]
pub async fn ai_generate_scratch_variations_cmd(
    state: State<'_, AppState>,
    topic: String,
    category: String,
    condition: String,
    price: String,
    states: Vec<String>,
    variation_count: Option<usize>,
    notes: Option<String>,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let count = variation_count.unwrap_or(10).clamp(3, 25);
    let state_list = if states.is_empty() {
        vec!["TX".into(), "FL".into(), "CA".into()]
    } else {
        states
    };
    let mut pkg = generate_marketplace_listing_routed(
        &state.db,
        &topic,
        &category,
        &condition,
        &price,
        notes.as_deref().unwrap_or(""),
        count,
        None,
    )
    .await?;

    // Guarantee `count` distinct titles & descriptions + up to 20 clean SEO tags + metro locations
    let mut titles = pkg.titles.clone();
    let modifiers = [
        "Clean Condition",
        "Ready Today",
        "Local Pickup",
        "Great Deal",
        "Verified Quality",
        "Fast Delivery",
        "Like New",
        "Must See",
        "Best Value",
        "Studio Grade",
        "Mint Finish",
        "Move-In Ready",
    ];
    while titles.len() < count {
        let idx = titles.len();
        let m = modifiers[idx % modifiers.len()];
        titles.push(format!("{} — {} #{}", topic.trim(), m, idx + 1));
    }
    titles.truncate(count);

    let mut descriptions: Vec<String> = vec![pkg.description.clone()];
    for i in 1..count.min(8) {
        descriptions.push(format!(
            "{}\n\nPickup available today ({}). Message for quick response and details.",
            pkg.description.trim(),
            modifiers[i % modifiers.len()]
        ));
    }

    let mut tags = pkg.tags.clone();
    for word in topic.split_whitespace().chain(category.split_whitespace()) {
        let clean = word.trim_matches(|c: char| !c.is_ascii_alphanumeric()).to_ascii_lowercase();
        if clean.len() >= 3 && !tags.iter().any(|t| t.eq_ignore_ascii_case(&clean)) {
            tags.push(clean);
        }
        if tags.len() >= 20 {
            break;
        }
    }
    let fallback_tags = [
        "localpickup", "greatdeal", "cleancondition", "readytoday", "quality",
        "forsale", "sameday", "affordable", "verified", "homedecor",
        "bestprice", "lightlyused", "fastresponse", "deliveryavailable",
    ];
    for ft in fallback_tags {
        if tags.len() >= 20 {
            break;
        }
        if !tags.iter().any(|t| t.eq_ignore_ascii_case(ft)) {
            tags.push(ft.into());
        }
    }
    tags.truncate(20);

    pkg.locations = allocate_locations(&state.db, &state_list, count);
    Ok(json!({
        "ok": true,
        "titles": titles,
        "descriptions": descriptions,
        "description": pkg.description,
        "tags": tags,
        "suggestedPrice": if pkg.suggested_price.trim().is_empty() { price } else { pkg.suggested_price },
        "locations": pkg.locations,
        "usedModel": pkg.used_model,
    }))
}

#[tauri::command]
pub async fn ai_auto_fulfill_catalog_cmd(
    state: State<'_, AppState>,
    template_product: Value,
    products: Vec<Value>,
    states: Vec<String>,
) -> Result<Vec<Value>, String> {
    ensure_licensed(&state).await?;
    let total = products.len().max(1);
    let state_list = if states.is_empty() {
        vec!["TX".into(), "FL".into(), "GA".into()]
    } else {
        states
    };
    let locs = allocate_locations(&state.db, &state_list, total);
    let base_title = template_product["title"].as_str().unwrap_or("Featured Item").trim();
    let base_price = template_product["price"].as_str().unwrap_or("199").trim();
    let base_cat = template_product["category"].as_str().unwrap_or("Miscellaneous").trim();
    let base_cond = template_product["condition"].as_str().unwrap_or("Like New").trim();
    let base_desc = template_product["description"].as_str().unwrap_or("").trim();
    let base_tags = template_product.get("tags").cloned().unwrap_or_else(|| json!([]));

    let angles = [
        "Clean & Ready Today",
        "Local Pickup Available",
        "Great Condition",
        "Same-Day Pickup",
        "Verified Quality",
        "Fresh Arrival",
        "Best Local Value",
        "Delivery Option",
    ];

    let mut out = Vec::with_capacity(products.len());
    for (idx, mut prod) in products.into_iter().enumerate() {
        if let Some(obj) = prod.as_object_mut() {
            let existing_title = obj.get("title").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
            if existing_title.is_empty() || existing_title.starts_with("Product #") {
                obj.insert(
                    "title".into(),
                    json!(format!("{base_title} — {}", angles[idx % angles.len()])),
                );
            }
            if obj.get("price").and_then(|v| v.as_str()).unwrap_or("").trim().is_empty() {
                obj.insert("price".into(), json!(base_price));
            }
            if obj.get("category").and_then(|v| v.as_str()).unwrap_or("").trim().is_empty() {
                obj.insert("category".into(), json!(base_cat));
            }
            if obj.get("condition").and_then(|v| v.as_str()).unwrap_or("").trim().is_empty() {
                obj.insert("condition".into(), json!(base_cond));
            }
            if obj.get("description").and_then(|v| v.as_str()).unwrap_or("").trim().is_empty() {
                let loc_hint = locs.get(idx).map(String::as_str).unwrap_or("your area");
                let desc = if base_desc.is_empty() {
                    format!("{base_title} in {base_cond} condition. Available in {loc_hint}. Message for quick pickup.")
                } else {
                    format!("{base_desc}\n\nAvailable near {loc_hint} ({}).", angles[idx % angles.len()])
                };
                obj.insert("description".into(), json!(desc));
            }
            if obj.get("location").and_then(|v| v.as_str()).unwrap_or("").trim().is_empty() {
                if let Some(loc) = locs.get(idx) {
                    obj.insert("location".into(), json!(loc));
                }
            }
            let has_tags = obj
                .get("tags")
                .and_then(|v| v.as_array())
                .map(|a| !a.is_empty())
                .unwrap_or(false);
            if !has_tags {
                obj.insert("tags".into(), base_tags.clone());
            }
        }
        out.push(prod);
    }
    Ok(out)
}

pub fn close_all_browsers(state: &AppState) {
    if let Ok(mut map) = state.active_browsers.lock() {
        for (_, b) in map.drain() {
            close_browser(b);
        }
    }
}

pub fn extract_listing_items_allocated(db: &Database, group: &ListingGroupSummary) -> Vec<Value> {
    let mut items = extract_listing_items(group);
    if items.is_empty() {
        return items;
    }
    let std_node = group.data.get("standard").unwrap_or(&group.data);
    let raw_locs: Vec<String> = std_node
        .get("locations")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect()
        })
        .unwrap_or_default();
    if !raw_locs.is_empty() {
        let expanded = allocate_locations(db, &raw_locs, items.len());
        for (idx, item) in items.iter_mut().enumerate() {
            if let Some(obj) = item.as_object_mut() {
                let has_own_loc = obj
                    .get("location")
                    .and_then(|v| v.as_str())
                    .map(|s| !s.trim().is_empty())
                    .unwrap_or(false)
                    || obj
                        .get("locations")
                        .and_then(|v| v.as_array())
                        .map(|a| !a.is_empty())
                        .unwrap_or(false);
                if !has_own_loc {
                    if let Some(loc) = expanded.get(idx) {
                        obj.insert("location".into(), json!(loc));
                    }
                }
            }
        }
    }
    let raw_descs: Vec<String> = std_node
        .get("descriptions")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect()
        })
        .unwrap_or_default();
    if !raw_descs.is_empty() {
        let fallback_desc = std_node.get("description").and_then(|v| v.as_str()).unwrap_or("");
        let strat = std_node.get("description_strategy").and_then(|v| v.as_str()).unwrap_or("rotate");
        let alloc = allocate_descriptions(&raw_descs, items.len(), fallback_desc, strat);
        for (idx, item) in items.iter_mut().enumerate() {
            if let Some(obj) = item.as_object_mut() {
                let has_own_desc = obj
                    .get("description")
                    .and_then(|v| v.as_str())
                    .map(|s| !s.trim().is_empty())
                    .unwrap_or(false);
                if !has_own_desc {
                    if let Some(d) = alloc.get(idx) {
                        obj.insert("description".into(), json!(d));
                    }
                }
            }
        }
    }
    let raw_imgs: Vec<String> = std_node
        .get("images")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect()
        })
        .unwrap_or_default();
    if !raw_imgs.is_empty() {
        let per = std_node.get("images_per_listing").and_then(|v| v.as_u64()).unwrap_or(1) as usize;
        let strat = std_node.get("image_strategy").and_then(|v| v.as_str()).unwrap_or("sequential");
        let alloc = allocate_images(&raw_imgs, items.len(), per, strat);
        for (idx, item) in items.iter_mut().enumerate() {
            if let Some(obj) = item.as_object_mut() {
                let has_own_imgs = obj
                    .get("images")
                    .and_then(|v| v.as_array())
                    .map(|a| !a.is_empty())
                    .unwrap_or(false);
                if !has_own_imgs {
                    if let Some(imgs) = alloc.get(idx) {
                        obj.insert("images".into(), json!(imgs));
                    }
                }
            }
        }
    }
    let raw_tags: Vec<String> = std_node
        .get("tags")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect()
        })
        .unwrap_or_default();
    if !raw_tags.is_empty() {
        let strat = std_node.get("tag_strategy").and_then(|v| v.as_str()).unwrap_or("all");
        let alloc = allocate_tags(&raw_tags, items.len(), strat);
        for (idx, item) in items.iter_mut().enumerate() {
            if let Some(obj) = item.as_object_mut() {
                let has_own_tags = obj
                    .get("tags")
                    .and_then(|v| v.as_array())
                    .map(|a| !a.is_empty())
                    .unwrap_or(false);
                if !has_own_tags {
                    if let Some(tags) = alloc.get(idx) {
                        obj.insert("tags".into(), json!(tags));
                    }
                }
            }
        }
    }
    // Expand {spintax|variants} on title & description right before publishing so raw braces never post!
    for item in items.iter_mut() {
        if let Some(obj) = item.as_object_mut() {
            if let Some(t) = obj.get("title").and_then(|v| v.as_str()).map(ToString::to_string) {
                if t.contains('{') && t.contains('|') && t.contains('}') {
                    let spun = spin_variations(&t, 1).into_iter().next().unwrap_or(t);
                    obj.insert("title".into(), json!(spun));
                }
            }
            if let Some(d) = obj.get("description").and_then(|v| v.as_str()).map(ToString::to_string) {
                if d.contains('{') && d.contains('|') && d.contains('}') {
                    let spun = spin_variations(&d, 1).into_iter().next().unwrap_or(d);
                    obj.insert("description".into(), json!(spun));
                }
            }
        }
    }
    items
}

pub fn extract_listing_items(group: &ListingGroupSummary) -> Vec<Value> {
    if let Some(products) = group.data.get("products").and_then(|v| v.as_array()) {
        if !products.is_empty() {
            return products.clone();
        }
    }
    let std_node = group.data.get("standard").unwrap_or(&group.data);
    let str_prop = |key: &str| -> String {
        std_node
            .get(key)
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string()
    };
    let titles = std_node
        .get("titles")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default();
    let desc = str_prop("description");
    let price = str_prop("min_price");
    let category = str_prop("category");
    let condition = str_prop("condition");
    let year = str_prop("year");
    let make = str_prop("make");
    let model = str_prop("model");
    let mileage = str_prop("mileage");
    let vin = str_prop("vin");
    let body_style = str_prop("body_style");
    let fuel_type = str_prop("fuel_type");
    let transmission = str_prop("transmission");
    let exterior_color = str_prop("exterior_color");
    let interior_color = str_prop("interior_color");
    let title_status = str_prop("title_status");
    let beds = str_prop("beds");
    let baths = str_prop("baths");
    let sq_ft = str_prop("sq_ft");
    let home_type = str_prop("home_type");
    let sale_or_rent = str_prop("sale_or_rent");
    let laundry = str_prop("laundry");
    let parking = str_prop("parking");
    let pet_friendly = std_node
        .get("pet_friendly")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    let brand = str_prop("brand");
    let sku = str_prop("sku");
    let service_phone = str_prop("service_phone");
    let hide_from_friends = std_node
        .get("hide_from_friends")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    let cross_post_groups = std_node
        .get("cross_post_groups")
        .and_then(|v| v.as_u64())
        .unwrap_or(0)
        .min(20);
    let locations = std_node
        .get("locations")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default();
    let images = std_node
        .get("images")
        .and_then(|v| v.as_array())
        .cloned()
        .unwrap_or_default();
    titles
        .into_iter()
        .enumerate()
        .filter_map(|(idx, t)| t.as_str().map(|s| (idx, s.to_string())))
        .map(|(idx, title)| {
            let loc = if locations.is_empty() {
                String::new()
            } else {
                locations[idx % locations.len()]
                    .as_str()
                    .unwrap_or("")
                    .to_string()
            };
            json!({
                "title": title,
                "price": price,
                "description": desc,
                "location": loc,
                "category": category,
                "condition": condition,
                "brand": brand,
                "sku": sku,
                "hide_from_friends": hide_from_friends,
                "cross_post_groups": cross_post_groups,
                "vin": vin,
                "year": year,
                "make": make,
                "model": model,
                "mileage": mileage,
                "body_style": body_style,
                "fuel_type": fuel_type,
                "transmission": transmission,
                "exterior_color": exterior_color,
                "interior_color": interior_color,
                "title_status": title_status,
                "beds": beds,
                "baths": baths,
                "sq_ft": sq_ft,
                "home_type": home_type,
                "sale_or_rent": sale_or_rent,
                "laundry": laundry,
                "parking": parking,
                "pet_friendly": pet_friendly,
                "service_phone": service_phone,
                "images": images,
            })
        })
        .collect()
}

// ============================================================================
// MarketDesk v2.7 Atelier — Notifications, AI Dev Team, Persistent DAG,
// Genuine Blender 5.2 IPC, Unrestricted Cinema, Visual QA, Video Editor,
// Asset Library, Listing Folders, Download Manager & Update Check
// ============================================================================

#[tauri::command]
pub async fn atelier_notifications_list_cmd(
    state: State<'_, AppState>,
    limit: Option<usize>,
) -> Result<Vec<omniseller_core::atelier_store::NotificationRecord>, String> {
    state.db.list_notifications(limit.unwrap_or(100), false)
}

#[tauri::command]
pub async fn atelier_notification_push_cmd(
    state: State<'_, AppState>,
    category: String,
    priority: String,
    title: String,
    body: String,
    dedup_key: Option<String>,
    action_label: Option<String>,
    action_route: Option<String>,
    action_payload: Option<Value>,
    send_windows_toast: Option<bool>,
) -> Result<omniseller_core::atelier_store::NotificationRecord, String> {
    let rec = state.db.push_notification(
        &category,
        &priority,
        &title,
        &body,
        dedup_key.as_deref().unwrap_or(""),
        action_label.as_deref().unwrap_or(""),
        action_route.as_deref().unwrap_or(""),
        action_payload.unwrap_or_else(|| json!({})),
    )?;
    if send_windows_toast.unwrap_or(false) {
        let settings = state.db.load_settings();
        let _ = omniseller_core::win_notify::dispatch_windows_toast(&title, &body, &settings, &category);
    }
    Ok(rec)
}

#[tauri::command]
pub async fn atelier_notification_mark_read_cmd(
    state: State<'_, AppState>,
    id: String,
    read: bool,
) -> Result<(), String> {
    state.db.mark_notification_read(&id, read)
}

#[tauri::command]
pub async fn atelier_notifications_mark_all_read_cmd(state: State<'_, AppState>) -> Result<(), String> {
    state.db.mark_all_notifications_read()
}

#[tauri::command]
pub async fn atelier_notification_dismiss_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<(), String> {
    state.db.dismiss_notification(&id)
}

#[tauri::command]
pub async fn atelier_notification_snooze_cmd(
    state: State<'_, AppState>,
    id: String,
    minutes: i64,
) -> Result<String, String> {
    state.db.snooze_notification(&id, minutes)
}

#[tauri::command]
pub async fn atelier_ai_crew_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::AiCrewMember>, String> {
    state.db.list_ai_crew()
}

#[tauri::command]
pub async fn atelier_ai_crew_upsert_cmd(
    state: State<'_, AppState>,
    member: omniseller_core::atelier_store::AiCrewMember,
) -> Result<Vec<omniseller_core::atelier_store::AiCrewMember>, String> {
    ensure_signed_in(&state).await?;
    state.db.upsert_ai_crew_member(member)
}

#[tauri::command]
pub async fn atelier_ai_crew_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<Vec<omniseller_core::atelier_store::AiCrewMember>, String> {
    ensure_signed_in(&state).await?;
    state.db.delete_ai_crew_member(&id)
}

#[tauri::command]
pub async fn atelier_ai_crew_apply_preset_cmd(
    state: State<'_, AppState>,
    preset: String,
) -> Result<Vec<omniseller_core::atelier_store::AiCrewMember>, String> {
    ensure_signed_in(&state).await?;
    state.db.apply_ai_team_preset(&preset)
}

#[tauri::command]
pub async fn atelier_production_jobs_list_cmd(
    state: State<'_, AppState>,
    limit: Option<usize>,
) -> Result<Vec<omniseller_core::atelier_store::ProductionJobRecord>, String> {
    state.db.list_production_jobs(limit.unwrap_or(50))
}

#[tauri::command]
pub async fn atelier_production_tasks_list_cmd(
    state: State<'_, AppState>,
    job_id: String,
) -> Result<Vec<omniseller_core::atelier_store::ProductionTaskRecord>, String> {
    state.db.list_production_tasks(&job_id)
}

#[tauri::command]
pub async fn atelier_production_job_set_status_cmd(
    state: State<'_, AppState>,
    job_id: String,
    status: String,
    phase_label: Option<String>,
) -> Result<omniseller_core::atelier_store::ProductionJobRecord, String> {
    ensure_signed_in(&state).await?;
    let mut job = state
        .db
        .get_production_job(&job_id)?
        .ok_or_else(|| format!("Production job '{job_id}' not found."))?;
    job.status = status;
    if let Some(pl) = phase_label {
        job.phase_label = pl;
    }
    let updated = state.db.update_production_job(job)?;
    omniseller_services::emit_production_job_update(&updated);
    Ok(updated)
}

#[tauri::command]
pub async fn atelier_blender_status_cmd() -> Result<omniseller_services::BlenderBridgeStatus, String> {
    tokio::task::spawn_blocking(omniseller_services::blender_bridge_status)
        .await
        .map_err(|e| format!("Blender status error: {e}"))
}

#[tauri::command]
pub async fn atelier_blender_rpc_cmd(
    state: State<'_, AppState>,
    method: String,
    params: Option<Value>,
) -> Result<Value, String> {
    ensure_licensed(&state).await?;
    let p = params.unwrap_or_else(|| json!({}));
    tokio::task::spawn_blocking(move || omniseller_services::blender_bridge_call(&method, p, 180))
        .await
        .map_err(|e| format!("Blender RPC join error: {e}"))?
}

#[tauri::command]
pub async fn atelier_blender_open_gui_cmd(
    state: State<'_, AppState>,
    blend_path: String,
) -> Result<String, String> {
    ensure_signed_in(&state).await?;
    omniseller_core::security::validate_local_path(&blend_path, "Blend file", Some(&[".blend"]), true)?;
    tokio::task::spawn_blocking(move || omniseller_services::open_blend_in_blender_gui(&blend_path))
        .await
        .map_err(|e| format!("Open Blender error: {e}"))?
}

#[tauri::command]
pub async fn atelier_cinema_estimate_cmd(
    duration_secs: f64,
    fps: u32,
    width: u32,
    height: u32,
    engine: String,
) -> Result<omniseller_services::DurationWorkloadEstimate, String> {
    Ok(omniseller_services::estimate_cinema_workload(duration_secs, fps, width, height, &engine))
}

#[tauri::command]
pub async fn atelier_cinema_run_production_cmd(
    state: State<'_, AppState>,
    req: omniseller_services::CinemaRenderRequest,
) -> Result<omniseller_services::CinemaProductionOutcome, String> {
    ensure_licensed(&state).await?;
    let db = Arc::clone(&state.db);
    tokio::task::spawn_blocking(move || omniseller_services::execute_genuine_cinema_production(&db, &req))
        .await
        .map_err(|e| format!("Cinema pipeline join error: {e}"))?
}

#[tauri::command]
pub async fn atelier_cinema_projects_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::CinemaProjectRecord>, String> {
    state.db.list_cinema_projects()
}

#[tauri::command]
pub async fn atelier_qa_issues_list_cmd(
    state: State<'_, AppState>,
    project_id: Option<String>,
) -> Result<Vec<omniseller_core::atelier_store::QaIssueRecord>, String> {
    state.db.list_qa_issues(project_id.as_deref())
}

#[tauri::command]
pub async fn atelier_qa_issue_upsert_cmd(
    state: State<'_, AppState>,
    issue: omniseller_core::atelier_store::QaIssueRecord,
) -> Result<omniseller_core::atelier_store::QaIssueRecord, String> {
    ensure_signed_in(&state).await?;
    state.db.upsert_qa_issue(issue)
}

#[tauri::command]
pub async fn atelier_editor_timelines_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::EditorTimelineRecord>, String> {
    state.db.list_editor_timelines()
}

#[tauri::command]
pub async fn atelier_editor_timeline_save_cmd(
    state: State<'_, AppState>,
    timeline: omniseller_core::atelier_store::EditorTimelineRecord,
) -> Result<omniseller_core::atelier_store::EditorTimelineRecord, String> {
    ensure_signed_in(&state).await?;
    state.db.save_editor_timeline(timeline)
}

#[tauri::command]
pub async fn atelier_editor_title_presets_cmd() -> Result<Vec<omniseller_services::KineticTitlePreset>, String> {
    Ok(omniseller_services::kinetic_title_presets())
}

#[tauri::command]
pub async fn atelier_editor_export_otio_cmd(
    spec: omniseller_services::TimelineProjectSpec,
) -> Result<Value, String> {
    Ok(omniseller_services::export_opentimelineio_json(&spec))
}

#[tauri::command]
pub async fn atelier_editor_render_timeline_cmd(
    state: State<'_, AppState>,
    spec: omniseller_services::TimelineProjectSpec,
) -> Result<omniseller_services::MediaValidationReport, String> {
    ensure_licensed(&state).await?;
    let safe_name: String = spec
        .title
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() { c } else { '_' })
        .take(36)
        .collect();
    let ext = match spec.format.to_ascii_lowercase().as_str() {
        "webm" => "webm",
        "mov" => "mov",
        "wav" => "wav",
        _ => "mp4",
    };
    let out_dir = omniseller_core::constants::user_data_dir()
        .join("creator_studio")
        .join("exports");
    let out_path = out_dir.join(format!(
        "edit_{}_{}.{ext}",
        if safe_name.is_empty() { "timeline" } else { &safe_name },
        Utc::now().format("%Y%m%d_%H%M%S")
    ));
    let db = Arc::clone(&state.db);
    let report = tokio::task::spawn_blocking(move || {
        omniseller_services::render_timeline_project(&spec, &out_path)
    })
    .await
    .map_err(|e| format!("Timeline render join error: {e}"))??;
    if report.ok {
        let _ = db.push_notification(
            "video_editor",
            "normal",
            "Video Editor export verified",
            &report.summary,
            &format!("edit_export_{}", report.path),
            "Open Library",
            "library",
            json!({ "path": report.path }),
        );
    }
    Ok(report)
}

#[tauri::command]
pub async fn atelier_media_validate_cmd(
    path: String,
) -> Result<omniseller_services::MediaValidationReport, String> {
    omniseller_core::security::validate_local_path(&path, "Media file", None, true)?;
    tokio::task::spawn_blocking(move || omniseller_services::validate_media_file(std::path::Path::new(&path)))
        .await
        .map_err(|e| format!("Validation join error: {e}"))?
}

#[tauri::command]
pub async fn atelier_assets_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::AssetLibraryRecord>, String> {
    state.db.list_assets()
}

#[tauri::command]
pub async fn atelier_asset_upsert_cmd(
    state: State<'_, AppState>,
    asset: omniseller_core::atelier_store::AssetLibraryRecord,
) -> Result<omniseller_core::atelier_store::AssetLibraryRecord, String> {
    ensure_signed_in(&state).await?;
    state.db.upsert_asset(asset)
}

#[tauri::command]
pub async fn atelier_asset_delete_cmd(
    state: State<'_, AppState>,
    id: String,
    force: Option<bool>,
) -> Result<(), String> {
    ensure_signed_in(&state).await?;
    state.db.delete_asset_safe(&id, force.unwrap_or(false))
}

#[tauri::command]
pub async fn atelier_polyhaven_search_cmd(
    query: String,
    asset_type: Option<String>,
    limit: Option<usize>,
) -> Result<Vec<omniseller_services::PolyHavenAssetSummary>, String> {
    omniseller_services::search_polyhaven_assets(
        &query,
        asset_type.as_deref().unwrap_or("all"),
        limit.unwrap_or(24),
    )
    .await
}

#[tauri::command]
pub async fn atelier_listing_folders_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::ListingFolderRecord>, String> {
    state.db.list_listing_folders()
}

#[tauri::command]
pub async fn atelier_listing_folder_upsert_cmd(
    state: State<'_, AppState>,
    folder: omniseller_core::atelier_store::ListingFolderRecord,
) -> Result<Vec<omniseller_core::atelier_store::ListingFolderRecord>, String> {
    ensure_signed_in(&state).await?;
    state.db.upsert_listing_folder(folder)
}

#[tauri::command]
pub async fn atelier_listing_folder_delete_cmd(
    state: State<'_, AppState>,
    id: String,
) -> Result<Vec<omniseller_core::atelier_store::ListingFolderRecord>, String> {
    ensure_signed_in(&state).await?;
    state.db.delete_listing_folder(&id)
}

#[tauri::command]
pub async fn atelier_listing_group_rename_cmd(
    state: State<'_, AppState>,
    old_name: String,
    new_name: String,
    listing_type: String,
) -> Result<(), String> {
    ensure_signed_in(&state).await?;
    state.db.rename_listing_group(&old_name, &new_name, &listing_type)
}

#[tauri::command]
pub async fn atelier_downloads_list_cmd(
    state: State<'_, AppState>,
) -> Result<Vec<omniseller_core::atelier_store::DownloadRecord>, String> {
    state.db.list_downloads()
}

#[tauri::command]
pub async fn atelier_download_verified_cmd(
    state: State<'_, AppState>,
    name: String,
    category: String,
    url: String,
    dest_file_name: String,
    expected_sha256: Option<String>,
) -> Result<omniseller_core::atelier_store::DownloadRecord, String> {
    ensure_signed_in(&state).await?;
    let clean_name: String = dest_file_name
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || matches!(c, '.' | '-' | '_'))
        .collect();
    if clean_name.is_empty() || clean_name.contains("..") {
        return Err("Invalid destination file name.".into());
    }
    let dest = omniseller_core::constants::user_data_dir()
        .join("downloads")
        .join(clean_name);
    omniseller_services::download_verified_file(
        &state.db,
        &name,
        &category,
        &url,
        &dest,
        expected_sha256.as_deref().unwrap_or(""),
    )
    .await
}

#[tauri::command]
pub async fn atelier_check_updates_cmd() -> Result<Value, String> {
    let url = "https://lasharyfbmarketsuite.pages.dev/downloads/latest.json";
    let resp = omniseller_core::constants::shared_http_client()
        .get(url)
        .header("User-Agent", "MarketDesk-Atelier/2.7")
        .send()
        .await
        .map_err(|e| format!("Update check failed: {e}"))?;
    if !resp.status().is_success() {
        return Ok(json!({
            "currentVersion": omniseller_core::constants::APP_VERSION,
            "updateAvailable": false,
            "signed": false,
            "note": format!("Release manifest unavailable (HTTP {}).", resp.status())
        }));
    }
    let mut val: Value = resp.json().await.map_err(|e| format!("Manifest parse error: {e}"))?;
    if let Some(obj) = val.as_object_mut() {
        let remote = obj.get("version").and_then(|v| v.as_str()).unwrap_or("").to_string();
        obj.insert("currentVersion".into(), json!(omniseller_core::constants::APP_VERSION));
        obj.insert(
            "updateAvailable".into(),
            json!(!remote.is_empty() && remote != omniseller_core::constants::APP_VERSION),
        );
    }
    Ok(val)
}

#[tauri::command]
pub async fn atelier_open_folder_cmd(path: String) -> Result<(), String> {
    let p = std::path::Path::new(&path);
    let target = if p.is_file() {
        p.parent().unwrap_or(p)
    } else {
        p
    };
    if !target.exists() {
        return Err("Folder does not exist on disk.".into());
    }
    #[cfg(target_os = "windows")]
    {
        std::process::Command::new("explorer.exe")
            .arg(target)
            .spawn()
            .map_err(|e| format!("Failed opening Explorer: {e}"))?;
    }
    Ok(())
}
