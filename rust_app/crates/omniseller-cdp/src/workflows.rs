use std::path::Path;
use std::sync::{Arc, OnceLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use rand::Rng;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tokio::sync::{Mutex, Semaphore};
use tokio::task::JoinSet;
use tokio_util::sync::CancellationToken;

use omniseller_core::constants::user_data_dir;
use omniseller_core::db::{Database, DecryptedAccount};
use omniseller_core::models::{AutomationState, ListingGroupSummary};

use crate::anti_detect::{generate_fingerprint, stealth_init_script};
use crate::browser::{
    close_browser_async, launch_account_browser, shared_browser_registry, BrowserWindowMode,
    LaunchedBrowser,
};
use crate::cdp::CdpSession;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WorkerFocusEvent {
    pub account_id: String,
    pub account_name: String,
    pub step: String,
    pub target_label: String,
    pub item_index: usize,
    pub item_total: usize,
    pub window_mode: String,
    pub timestamp_ms: u64,
}

type FocusCb = Arc<dyn Fn(WorkerFocusEvent) + Send + Sync>;

static FOCUS_LISTENER: OnceLock<std::sync::Mutex<Option<FocusCb>>> = OnceLock::new();

pub fn register_focus_listener<F>(cb: F)
where
    F: Fn(WorkerFocusEvent) + Send + Sync + 'static,
{
    let lock = FOCUS_LISTENER.get_or_init(|| std::sync::Mutex::new(None));
    if let Ok(mut guard) = lock.lock() {
        *guard = Some(Arc::new(cb));
    }
}

fn emit_worker_focus(
    account: &DecryptedAccount,
    step: &str,
    target_label: &str,
    item_index: usize,
    item_total: usize,
    window_mode: &str,
) {
    let Some(lock) = FOCUS_LISTENER.get() else {
        return;
    };
    let cb = lock.lock().ok().and_then(|g| g.clone());
    if let Some(f) = cb {
        let ts = SystemTime::now()
            .duration_since(UNIX_EPOCH)
            .map(|d| d.as_millis() as u64)
            .unwrap_or(0);
        f(WorkerFocusEvent {
            account_id: account.id.clone(),
            account_name: account.name.clone(),
            step: step.to_string(),
            target_label: target_label.to_string(),
            item_index,
            item_total,
            window_mode: window_mode.to_string(),
            timestamp_ms: ts,
        });
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ValidationCheckItem {
    pub category: String,
    pub name: String,
    pub status: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DryRunReport {
    pub valid: bool,
    pub total_checks: usize,
    pub passed_checks: usize,
    pub warning_checks: usize,
    pub error_checks: usize,
    pub items: Vec<ValidationCheckItem>,
    pub summary: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SyncSessionOutcome {
    pub ok: bool,
    pub c_user: String,
    pub cookies_json: String,
    pub status: String,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RecordedItemOutcome {
    pub account_id: String,
    pub product_index: i64,
    pub product_title: String,
    pub status: String,
    pub draft_url: String,
    pub failure_reason: String,
    pub account_status_update: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct MarketplaceBatchOutcome {
    pub state: AutomationState,
    pub items: Vec<RecordedItemOutcome>,
}

pub fn validate_dry_run(
    license_allowed: bool,
    license_message: &str,
    accounts: &[DecryptedAccount],
    group: Option<&ListingGroupSummary>,
    automation_key: &str,
) -> DryRunReport {
    let mut items = Vec::new();

    items.push(ValidationCheckItem {
        category: "License".into(),
        name: "Subscription Status".into(),
        status: if license_allowed { "passed" } else { "error" }.into(),
        message: if license_allowed {
            "Subscription active and device authorized.".into()
        } else {
            license_message.to_string()
        },
    });

    if accounts.is_empty() {
        items.push(ValidationCheckItem {
            category: "Accounts".into(),
            name: "Account Selection".into(),
            status: "error".into(),
            message: "No accounts selected for automation.".into(),
        });
    } else {
        items.push(ValidationCheckItem {
            category: "Accounts".into(),
            name: "Account Selection".into(),
            status: "passed".into(),
            message: format!("{} account(s) ready to post.", accounts.len()),
        });
        for acc in accounts {
            let blocked = matches!(
                acc.status.trim().to_ascii_lowercase().as_str(),
                "login required" | "checkpoint" | "restricted" | "suspended" | "disabled"
            );
            items.push(ValidationCheckItem {
                category: "Accounts".into(),
                name: format!("Account: {}", acc.name),
                status: if blocked { "error" } else { "passed" }.into(),
                message: if blocked {
                    format!("Account status '{}' blocks posting.", acc.status)
                } else {
                    format!(
                        "Session ready (proxy {}).",
                        if acc.proxy_enabled { "enabled" } else { "direct" }
                    )
                },
            });
        }
    }

    items.push(ValidationCheckItem {
        category: "Workflow".into(),
        name: "Execution Mode".into(),
        status: "passed".into(),
        message: format!("Engine mode '{automation_key}' configured."),
    });

    if !matches!(automation_key, "publish_drafts" | "renew" | "relist" | "warm_up") {
        match group {
            None => items.push(ValidationCheckItem {
                category: "Listings".into(),
                name: "Listing Group".into(),
                status: "error".into(),
                message: "Selected listing group was not found.".into(),
            }),
            Some(g) => {
                if g.title_count == 0 {
                    items.push(ValidationCheckItem {
                        category: "Listings".into(),
                        name: "Listing Payloads".into(),
                        status: "error".into(),
                        message: format!("Listing group '{}' has 0 titles or items.", g.name),
                    });
                } else {
                    items.push(ValidationCheckItem {
                        category: "Listings".into(),
                        name: "Listing Payloads".into(),
                        status: "passed".into(),
                        message: format!(
                            "{} item/title variation(s) verified in '{}'.",
                            g.title_count, g.name
                        ),
                    });
                }
            }
        }
    }

    let error_checks = items.iter().filter(|i| i.status == "error").count();
    let warning_checks = items.iter().filter(|i| i.status == "warning").count();
    let passed_checks = items.iter().filter(|i| i.status == "passed").count();
    DryRunReport {
        valid: error_checks == 0,
        total_checks: items.len(),
        passed_checks,
        warning_checks,
        error_checks,
        items,
        summary: if error_checks == 0 {
            "All safety checks passed. Ready to start posting.".to_string()
        } else {
            format!("Validation found {error_checks} error(s) and {warning_checks} warning(s).")
        },
    }
}

/// Shared CDP bootstrap used by every workflow:
/// 1) connects to the `about:blank` page target,
/// 2) installs `Emulation.setUserAgentOverride` (matching host Chromium version) + idempotent stealth JS,
/// 3) injects cookies before any target origin request if enabled,
/// 4) navigates to `target_url` and waits briefly for initial DOM readiness.
async fn prepare_cdp_session_with_cookies(
    browser: &LaunchedBrowser,
    account: &DecryptedAccount,
    target_url: &str,
    apply_saved_cookies: bool,
) -> Result<CdpSession, String> {
    let cdp = CdpSession::connect_page(browser.cdp_port).await?;
    let fp = generate_fingerprint(&account.id, false);
    let stealth = stealth_init_script(&fp);
    let ver = (!browser.browser_version.trim().is_empty()).then_some(browser.browser_version.as_str());
    cdp.apply_fingerprint_emulation(&fp, ver, &stealth).await;
    cdp.enable_low_ram_network_filter().await;

    if apply_saved_cookies && !account.cookies.trim().is_empty() {
        cdp.set_cookie_header(&account.cookies)
            .await
            .map_err(|e| format!("Cookie injection failed: {e}"))?;
    }

    cdp.navigate(target_url).await?;
    let _ = cdp
        .wait_for_selector(
            "[role=\"main\"] input, [role=\"main\"] textarea, [role=\"main\"], input, [role=\"textbox\"], [role=\"row\"], button[name=\"websubmit\"]",
            6000,
        )
        .await;
    Ok(cdp)
}

async fn prepare_cdp_session(
    browser: &LaunchedBrowser,
    account: &DecryptedAccount,
    target_url: &str,
) -> Result<CdpSession, String> {
    prepare_cdp_session_with_cookies(browser, account, target_url, true).await
}

async fn check_session_and_2fa(
    cdp: &CdpSession,
    account: &DecryptedAccount,
    target_url: &str,
) -> Result<(), (String, Option<String>)> {
    let probe_js = r#"(() => {
        const bodyTxt = (document.body?.innerText || '').toLowerCase();
        const restrictionHit = /(your account has been suspended|account restricted|we disabled your account|confirm your identity|security check)/i.test(bodyTxt);
        return {
            url: location.href,
            loginWall: !!document.querySelector('input[name="email"], input[name="pass"]'),
            twoFactorPrompt: !!document.querySelector('input[name="approvals_code"], input[autocomplete="one-time-code"]'),
            restrictionHit
        };
    })()"#;

    let mut dom_probe = cdp
        .evaluate_json(probe_js)
        .await
        .unwrap_or_else(|_| json!({}));

    if dom_probe.get("twoFactorPrompt").and_then(|v| v.as_bool()) == Some(true)
        && !account.two_factor_secret.trim().is_empty()
    {
        if let Ok((totp_code, _)) =
            omniseller_core::security::generate_totp_code(&account.two_factor_secret)
        {
            let focused = cdp
                .evaluate_json(
                    r#"(() => {
                        const box = document.querySelector('input[name="approvals_code"], input[autocomplete="one-time-code"]');
                        if (!box) return false;
                        box.focus();
                        box.value = '';
                        box.dispatchEvent(new Event('input', { bubbles: true }));
                        return true;
                    })()"#,
                )
                .await
                .unwrap_or(json!(false));
            if focused.as_bool() == Some(true) {
                let _ = cdp.insert_text(&totp_code).await;
                let _ = cdp
                    .evaluate_json(
                        r#"(() => {
                            const btn = document.querySelector('#checkpointSubmitButton, button[type="submit"], [role="button"][type="submit"]');
                            if (btn) btn.click();
                            return !!btn;
                        })()"#,
                    )
                    .await;
                let _ = cdp.press_enter().await;
                tokio::time::sleep(Duration::from_millis(2800)).await;
                let _ = cdp.navigate(target_url).await;
                let _ = cdp.wait_for_selector("[role=\"main\"], input", 2800).await;
                dom_probe = cdp
                    .evaluate_json(probe_js)
                    .await
                    .unwrap_or_else(|_| json!({}));
            }
        }
    }

    if dom_probe.get("restrictionHit").and_then(|v| v.as_bool()) == Some(true) {
        return Err((
            format!("{} shows Facebook account restriction or identity check.", account.name),
            Some("Restricted".to_string()),
        ));
    }

    if dom_probe.get("twoFactorPrompt").and_then(|v| v.as_bool()) == Some(true) {
        return Err((
            format!("{} is stopped at Facebook 2FA checkpoint.", account.name),
            Some("Checkpoint".to_string()),
        ));
    }

    if dom_probe.get("loginWall").and_then(|v| v.as_bool()) == Some(true) {
        return Err((
            format!("{} requires fresh Facebook login.", account.name),
            Some("Login Required".to_string()),
        ));
    }

    Ok(())
}

/// Launches the account's isolated Chromium profile (`about:blank`), applies stealth + optional saved cookies,
/// navigates to Marketplace, and extracts `c_user` & session cookies directly over WebSocket CDP.
pub async fn open_and_sync_account_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    apply_saved_cookies: bool,
) -> Result<(SyncSessionOutcome, LaunchedBrowser), String> {
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), false).await?;

    let sync_res: Result<SyncSessionOutcome, String> = async {
        let cdp = prepare_cdp_session_with_cookies(
            &browser,
            account,
            "https://www.facebook.com/marketplace/",
            apply_saved_cookies,
        )
        .await?;
        let (cookies_json, c_user) = cdp.extract_facebook_cookies().await?;
        let status = if c_user.is_empty() {
            "Login Required"
        } else {
            "Active"
        }
        .to_string();
        let message = if c_user.is_empty() {
            "Facebook opened cleanly. Sign in inside the window, then click Save Login."
                .to_string()
        } else {
            format!("Connected to Facebook cleanly (account verified).")
        };
        Ok(SyncSessionOutcome {
            ok: !c_user.is_empty(),
            c_user,
            cookies_json,
            status,
            message,
        })
    }
    .await;

    match sync_res {
        Ok(outcome) => Ok((outcome, browser)),
        Err(err) => {
            close_browser_async(browser).await;
            Err(err)
        }
    }
}

/// Non-destructively extracts live Facebook cookies from an ALREADY-OPEN browser window
/// without closing or relaunching Chrome.
pub async fn extract_live_session_cdp(
    cdp_port: u16,
    account_name: &str,
) -> Result<SyncSessionOutcome, String> {
    let cdp = CdpSession::connect_page(cdp_port).await?;
    let (cookies_json, c_user) = cdp.extract_facebook_cookies().await?;
    let status = if c_user.is_empty() {
        "Login Required"
    } else {
        "Active"
    }
    .to_string();
    let message = if c_user.is_empty() {
        format!("Not signed in yet for {account_name}. Finish signing in to Facebook inside the open window, then click Save Login again.")
    } else {
        format!("Saved active Facebook session for {account_name}.")
    };
    Ok(SyncSessionOutcome {
        ok: !c_user.is_empty(),
        c_user,
        cookies_json,
        status,
        message,
    })
}

pub fn target_marketplace_url(mode: &str) -> String {
    use omniseller_core::vault::{reveal, VaultKey};
    match mode {
        "vehicle" => reveal(VaultKey::FbCreateVehicleUrl).to_string(),
        "property" | "rental" => reveal(VaultKey::FbCreateRentalUrl).to_string(),
        "publish_drafts" | "delete_drafts" => {
            let base = reveal(VaultKey::FbSellingUrl).to_string();
            if base.contains('?') {
                format!("{base}&state=DRAFT")
            } else {
                format!("{base}?state=DRAFT")
            }
        }
        "renew" | "relist" | "delete_and_relist" | "delete_all" => {
            reveal(VaultKey::FbSellingUrl).to_string()
        }
        _ => reveal(VaultKey::FbCreateItemUrl).to_string(),
    }
}

pub fn is_draft_only_mode(mode: &str) -> bool {
    matches!(mode, "DRAFTS" | "create_drafts")
}

pub fn build_fill_payload(item: &Value, mode: &str) -> Value {
    let location = item
        .get("location")
        .and_then(|v| v.as_str())
        .or_else(|| {
            item.get("locations")
                .and_then(|v| v.as_array())
                .and_then(|a| a.first())
                .and_then(|v| v.as_str())
        })
        .unwrap_or("");
    let tags: Vec<String> = item
        .get("tags")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(|s| s.trim().trim_start_matches('#').to_string()))
                .filter(|s| !s.is_empty())
                .take(20)
                .collect()
        })
        .unwrap_or_default();
    let get_s = |k1: &str, k2: &str| -> String {
        item.get(k1)
            .or_else(|| item.get(k2))
            .and_then(|v| v.as_str())
            .unwrap_or("")
            .to_string()
    };
    let get_b = |k1: &str, k2: &str| -> bool {
        item.get(k1)
            .or_else(|| item.get(k2))
            .and_then(|v| v.as_bool())
            .unwrap_or(false)
    };
    json!({
        "title": item.get("title").and_then(|v| v.as_str()).unwrap_or("Listing"),
        "price": item.get("price").and_then(|v| v.as_str()).unwrap_or(""),
        "description": item.get("description").and_then(|v| v.as_str()).unwrap_or(""),
        "location": location,
        "category": item.get("category").and_then(|v| v.as_str()).unwrap_or(""),
        "condition": item.get("condition").and_then(|v| v.as_str()).unwrap_or("New"),
        "brand": get_s("brand", "brand"),
        "sku": get_s("sku", "sku"),
        "hideFromFriends": get_b("hide_from_friends", "hideFromFriends"),
        "crossPostGroups": item.get("cross_post_groups").or_else(|| item.get("crossPostGroups")).and_then(|v| v.as_u64()).unwrap_or(0).min(20),
        "tags": tags,
        "mode": mode,
        "draftOnly": is_draft_only_mode(mode),
        "vin": get_s("vin", "vin"),
        "year": get_s("year", "year"),
        "make": get_s("make", "make"),
        "model": get_s("model", "model"),
        "mileage": get_s("mileage", "mileage"),
        "bodyStyle": get_s("body_style", "bodyStyle"),
        "fuelType": get_s("fuel_type", "fuelType"),
        "transmission": get_s("transmission", "transmission"),
        "exteriorColor": get_s("exterior_color", "exteriorColor"),
        "interiorColor": get_s("interior_color", "interiorColor"),
        "titleStatus": get_s("title_status", "titleStatus"),
        "beds": get_s("beds", "beds"),
        "baths": get_s("baths", "baths"),
        "sqFt": get_s("sq_ft", "sqFt"),
        "homeType": get_s("home_type", "homeType"),
        "saleOrRent": get_s("sale_or_rent", "saleOrRent"),
        "laundry": get_s("laundry", "laundry"),
        "parking": get_s("parking", "parking"),
        "petFriendly": get_b("pet_friendly", "petFriendly"),
        "servicePhone": get_s("service_phone", "servicePhone")
    })
}

async fn cancellable_sleep(ms: u64, cancel_token: &CancellationToken) -> bool {
    if ms == 0 {
        return !cancel_token.is_cancelled();
    }
    tokio::select! {
        _ = tokio::time::sleep(Duration::from_millis(ms)) => !cancel_token.is_cancelled(),
        _ = cancel_token.cancelled() => false,
    }
}

/// Executes Marketplace batch publishing/drafting across one or more accounts concurrently
/// up to `concurrent_threads` bounded by a Tokio `Semaphore`, with instant `CancellationToken` support,
/// SQLite location resolution caching, inter-listing anti-spam delay, and verified draft URL capture.
pub async fn run_marketplace_cdp_batch<F>(
    accounts: &[DecryptedAccount],
    settings: &Value,
    items: &[Value],
    mode: &str,
    headless: bool,
    concurrent_threads: usize,
    db: Option<Arc<Database>>,
    on_progress: F,
    cancel_token: CancellationToken,
) -> MarketplaceBatchOutcome
where
    F: Fn(&AutomationState) + Send + Sync + 'static,
{
    let shards: Vec<(DecryptedAccount, Vec<Value>)> = accounts
        .iter()
        .cloned()
        .map(|acc| (acc, items.to_vec()))
        .collect();
    run_marketplace_sharded_batch(
        shards,
        settings,
        mode,
        headless,
        concurrent_threads,
        db,
        on_progress,
        cancel_token,
    )
    .await
}

/// Computes exact total steps across isolated per-account shards (sum of shard lengths, NOT N * total).
pub fn compute_sharded_total_steps(shards: &[(DecryptedAccount, Vec<Value>)]) -> usize {
    shards.iter().map(|(_, list)| list.len().max(1)).sum::<usize>().max(1)
}

/// Executes isolated per-account listing shards concurrently so each account publishes ONLY
/// its own assigned unique listings (e.g. 5 accounts × 10 items = 50 unique listings, never 250).
pub async fn run_marketplace_sharded_batch<F>(
    account_shards: Vec<(DecryptedAccount, Vec<Value>)>,
    settings: &Value,
    mode: &str,
    headless: bool,
    concurrent_threads: usize,
    db: Option<Arc<Database>>,
    on_progress: F,
    cancel_token: CancellationToken,
) -> MarketplaceBatchOutcome
where
    F: Fn(&AutomationState) + Send + Sync + 'static,
{
    let total_steps = compute_sharded_total_steps(&account_shards);
    let account_count = account_shards.len();
    let initial_state = AutomationState {
        running: true,
        paused: false,
        run_id: format!(
            "run_{}",
            account_shards
                .first()
                .map(|(a, _)| a.id.as_str())
                .unwrap_or("batch")
        ),
        status: "running".to_string(),
        stage: "Starting Browser".to_string(),
        action: format!("Preparing {total_steps} listing(s)..."),
        current: 0,
        total: total_steps,
        account_index: 0,
        account_total: account_count,
        current_account: String::new(),
        published: 0,
        drafts_saved: 0,
        failed: 0,
        needs_attention: 0,
    };

    let cb = Arc::new(on_progress);
    cb(&initial_state);

    let shared_state = Arc::new(Mutex::new(initial_state));
    let recorded_items = Arc::new(Mutex::new(Vec::<RecordedItemOutcome>::new()));
    let max_threads = concurrent_threads.clamp(1, 30).min(account_count.max(1));
    let semaphore = Arc::new(Semaphore::new(max_threads));

    let min_delay_sec = settings
        .get("publish_delay_min_sec")
        .and_then(|v| v.as_u64())
        .unwrap_or(2)
        .min(60);
    let max_delay_sec = settings
        .get("publish_delay_max_sec")
        .and_then(|v| v.as_u64())
        .unwrap_or(5)
        .max(min_delay_sec)
        .min(120);

    let mut join_set = JoinSet::new();

    for (acc_idx, (account, items_owned)) in account_shards.into_iter().enumerate() {
        let sem = Arc::clone(&semaphore);
        let state_arc = Arc::clone(&shared_state);
        let items_arc = Arc::clone(&recorded_items);
        let cb_clone = Arc::clone(&cb);
        let db_opt = db.clone();
        let settings_owned = settings.clone();
        let mode_owned = mode.to_string();
        let token = cancel_token.clone();

        join_set.spawn(async move {
            let permit = tokio::select! {
                _ = token.cancelled() => return,
                res = sem.acquire_owned() => match res {
                    Ok(p) => p,
                    Err(_) => return,
                }
            };
            let _permit = permit;
            if token.is_cancelled() {
                return;
            }

            // Serialize same-account Chromium profile access globally across commands.
            let _acc_lock = shared_browser_registry().lock_account(&account.id).await;

            {
                let mut st = state_arc.lock().await;
                st.account_index = acc_idx + 1;
                st.current_account = account.name.clone();
                st.stage = "Connecting CDP".into();
                st.action = format!("Launching Chromium CDP for {}...", account.name);
                cb_clone(&st);
            }

            let win_mode = BrowserWindowMode::resolve(&settings_owned, headless).as_str();
            let target_url_owned = target_marketplace_url(&mode_owned);
            let target_url = target_url_owned.as_str();
            let mut browser = match launch_account_browser(
                &account,
                &settings_owned,
                Some("about:blank"),
                headless,
            )
            .await
            {
                Ok(b) => b,
                Err(err) => {
                    let count = items_owned.len().max(1);
                    {
                        let mut st = state_arc.lock().await;
                        st.failed += count;
                        st.current += count;
                        st.action = format!("{}: {err}", account.name);
                        cb_clone(&st);
                    }
                    items_arc.lock().await.push(RecordedItemOutcome {
                        account_id: account.id.clone(),
                        product_index: 0,
                        product_title: mode_owned.clone(),
                        status: "failed".into(),
                        draft_url: String::new(),
                        failure_reason: err,
                        account_status_update: None,
                    });
                    return;
                }
            };

            let acc_outcome: Result<(), (String, Option<String>)> = async {
                let mut cdp = prepare_cdp_session(&browser, &account, target_url)
                    .await
                    .map_err(|e| (e, None))?;
                let mut crash_recoveries: u32 = 0;

                check_session_and_2fa(&cdp, &account, target_url).await?;

                if matches!(
                    mode_owned.as_str(),
                    "publish_drafts" | "renew" | "delete_drafts" | "delete_all" | "relist" | "delete_and_relist"
                ) {
                    let target_count = if items_owned.is_empty() { 15 } else { items_owned.len() };
                    let action_verb = match mode_owned.as_str() {
                        "publish_drafts" => "publish",
                        "renew" => "renew",
                        "relist" | "delete_and_relist" => "relist",
                        "delete_drafts" | "delete_all" => "delete",
                        _ => "delete",
                    };
                    emit_worker_focus(&account, "Selling Queue", action_verb, 1, target_count, win_mode);
                    cdp.update_focus_hud(&account.name, "Selling Queue", action_verb, Some("[role=\"main\"]"), 1, target_count).await;
                    {
                        let mut st = state_arc.lock().await;
                        st.stage = format!("Updating Selling Queue ({action_verb})");
                        st.action = format!(
                            "[{}] Checking your listings for {} action(s)...",
                            account.name, action_verb
                        );
                        cb_clone(&st);
                    }

                    let manage_args =
                        serde_json::to_string(&json!({ "verb": action_verb, "limit": target_count }))
                            .unwrap_or_else(|_| "{}".into());
                    let outcome = cdp
                        .evaluate_json(&format!(
                            r#"(async () => {{
                                const args = {manage_args};
                                const sleep = (ms) => new Promise(r => setTimeout(r, ms));
                                const root = document.querySelector('[role="main"]') || document;
                                const rx = args.verb === 'publish'
                                    ? /\b(publish|finish listing)\b/i
                                    : args.verb === 'renew'
                                        ? /\b(renew|mark available)\b/i
                                        : args.verb === 'relist'
                                            ? /\b(delete\s*&?\s*relist|relist|renew)\b/i
                                            : /\b(delete|remove)\b/i;
                                const confirmModal = async () => {{
                                    await sleep(350);
                                    const dlg = document.querySelector('[role="dialog"]');
                                    if (!dlg) return;
                                    const okBtn = Array.from(dlg.querySelectorAll('[role="button"], button'))
                                        .find(b => /\b(confirm|delete\s*&?\s*relist|delete|relist|publish|renew)\b/i.test(b.innerText || '') && b.getAttribute('aria-disabled') !== 'true' && !b.disabled);
                                    if (okBtn) {{ okBtn.click(); await sleep(400); }}
                                }};
                                let acted = 0;
                                const directBtns = Array.from(root.querySelectorAll('[role="button"], button'))
                                    .filter(b => rx.test(b.innerText || '') && b.getAttribute('aria-disabled') !== 'true' && !b.disabled);
                                for (const btn of directBtns.slice(0, args.limit)) {{
                                    btn.scrollIntoView({{ block: 'center' }});
                                    btn.click();
                                    await confirmModal();
                                    acted++;
                                    await sleep(550);
                                }}
                                if (acted < args.limit && (args.verb === 'renew' || args.verb === 'relist' || args.verb === 'delete')) {{
                                    const moreBtns = Array.from(root.querySelectorAll('[role="button"][aria-label*="More" i], button[aria-label*="More" i]')).slice(0, args.limit - acted);
                                    for (const more of moreBtns) {{
                                        more.scrollIntoView({{ block: 'center' }});
                                        more.click();
                                        await sleep(320);
                                        const menuItem = Array.from(document.querySelectorAll('[role="menuitem"], [role="menu"] [role="button"]'))
                                            .find(m => rx.test(m.innerText || ''));
                                        if (menuItem) {{
                                            menuItem.click();
                                            await confirmModal();
                                            acted++;
                                            await sleep(550);
                                        }} else {{
                                            document.body.click();
                                            await sleep(150);
                                        }}
                                    }}
                                }}
                                return {{ matched: directBtns.length, acted }};
                            }})()"#
                        ))
                        .await
                        .unwrap_or_else(|_| json!({ "matched": 0, "acted": 0 }));

                    let acted = outcome.get("acted").and_then(|v| v.as_u64()).unwrap_or(0) as usize;
                    {
                        let mut st = state_arc.lock().await;
                        st.current += target_count;
                        if acted > 0 {
                            st.published += acted;
                            st.action = format!(
                                "[{}] Executed {acted} '{action_verb}' action(s) via CDP.",
                                account.name
                            );
                        } else {
                            st.needs_attention += 1;
                            st.action = format!(
                                "[{}] No enabled '{action_verb}' buttons found on /marketplace/you/selling.",
                                account.name
                            );
                        }
                        cb_clone(&st);
                    }
                    items_arc.lock().await.push(RecordedItemOutcome {
                        account_id: account.id.clone(),
                        product_index: 0,
                        product_title: format!("Selling Queue ({action_verb})"),
                        status: if acted > 0 { "published" } else { "needs_attention" }.into(),
                        draft_url: omniseller_core::vault::reveal(omniseller_core::vault::VaultKey::FbSellingUrl).to_string(),
                        failure_reason: if acted > 0 {
                            String::new()
                        } else {
                            format!("No enabled '{action_verb}' buttons found on /marketplace/you/selling.")
                        },
                        account_status_update: None,
                    });
                    return Ok(());
                }

                let step_items = if items_owned.is_empty() {
                    vec![json!({ "title": "Marketplace Check" })]
                } else {
                    items_owned.clone()
                };
                let step_total = step_items.len();

                for (idx, item) in step_items.iter().enumerate() {
                    if token.is_cancelled() {
                        break;
                    }

                    // Auto-recover if Chromium crashed or dropped its CDP WebSocket mid-batch.
                    if !cdp.is_alive() {
                        if crash_recoveries >= 2 {
                            return Err(("Chromium browser disconnected repeatedly after 2 auto-recoveries.".into(), None));
                        }
                        crash_recoveries += 1;
                        emit_worker_focus(&account, "Auto-Recovery", "Relaunching Chrome", idx + 1, step_total, win_mode);
                        let old = std::mem::replace(
                            &mut browser,
                            launch_account_browser(&account, &settings_owned, Some("about:blank"), headless)
                                .await
                                .map_err(|e| (format!("Browser crash recovery failed: {e}"), None))?,
                        );
                        close_browser_async(old).await;
                        cdp = prepare_cdp_session(&browser, &account, target_url)
                            .await
                            .map_err(|e| (format!("Recovered CDP reconnect failed: {e}"), None))?;
                        check_session_and_2fa(&cdp, &account, target_url).await?;
                    }

                    if idx > 0 {
                        if idx % 8 == 0 {
                            let _ = cdp.navigate("about:blank").await;
                            cdp.purge_memory().await;
                        }
                        let wait_sec = if max_delay_sec > min_delay_sec {
                            rand::rng().random_range(min_delay_sec..=max_delay_sec)
                        } else {
                            min_delay_sec
                        };
                        if !cancellable_sleep(wait_sec * 1000, &token).await {
                            break;
                        }
                        if let Err(err) = cdp.navigate(target_url).await {
                            if crash_recoveries < 2 {
                                crash_recoveries += 1;
                                let old = std::mem::replace(
                                    &mut browser,
                                    launch_account_browser(&account, &settings_owned, Some("about:blank"), headless)
                                        .await
                                        .map_err(|e| (format!("Recovery launch failed: {e}"), None))?,
                                );
                                close_browser_async(old).await;
                                cdp = prepare_cdp_session(&browser, &account, target_url)
                                    .await
                                    .map_err(|e| (e, None))?;
                                check_session_and_2fa(&cdp, &account, target_url).await?;
                            } else {
                                return Err((err, None));
                            }
                        }
                        let _ = cdp.wait_for_selector("[role=\"main\"] input, textarea", 2600).await;
                    }

                    let mut payload = build_fill_payload(item, &mode_owned);
                    let raw_location = payload
                        .get("location")
                        .and_then(|v| v.as_str())
                        .unwrap_or("")
                        .to_string();
                    let resolved_loc = db_opt
                        .as_ref()
                        .and_then(|d| d.get_cached_facebook_resolution("", &raw_location))
                        .unwrap_or_else(|| raw_location.clone());
                    let title = payload
                        .get("title")
                        .and_then(|v| v.as_str())
                        .unwrap_or("Listing")
                        .to_string();
                    emit_worker_focus(&account, "Form & Location", &title, idx + 1, step_total, win_mode);
                    cdp.update_focus_hud(&account.name, "Filling Form", &title, Some("[role=\"main\"] input"), idx + 1, step_total).await;
                    if !resolved_loc.is_empty() {
                        payload["location"] = json!(resolved_loc);
                    }
                    let photo_cap = if matches!(mode_owned.as_str(), "vehicle" | "property" | "rental") {
                        20usize
                    } else {
                        10usize
                    };
                    let images: Vec<String> = item
                        .get("images")
                        .and_then(|v| v.as_array())
                        .map(|arr| {
                            arr.iter()
                                .filter_map(|x| x.as_str().map(ToString::to_string))
                                .filter(|p| Path::new(p).is_file())
                                .take(photo_cap)
                                .collect()
                        })
                        .unwrap_or_default();

                    emit_worker_focus(&account, "Uploading Media", &title, idx + 1, step_total, win_mode);
                    cdp.update_focus_hud(&account.name, "Uploading Media", &title, Some("input[type=\"file\"]"), idx + 1, step_total).await;
                    {
                        let mut st = state_arc.lock().await;
                        st.stage = "Filling Form & Uploading Photos".into();
                        st.action = format!("[{}] Filling '{title}'...", account.name);
                        cb_clone(&st);
                    }

                    let mut photo_upload_settled = images.is_empty();
                    if !images.is_empty() {
                        let mut uploaded = false;
                        for sel in [
                            "input[type=\"file\"][accept*=\"image\"]",
                            "input[type=\"file\"][accept*=\"media\"]",
                            "input[type=\"file\"]",
                        ] {
                            if let Ok(true) = cdp.set_file_input_files(sel, &images).await {
                                uploaded = true;
                                break;
                            }
                        }
                        if !uploaded {
                            let mut st = state_arc.lock().await;
                            st.needs_attention += 1;
                            st.action = format!("[{}] Photo upload control not found.", account.name);
                            cb_clone(&st);
                        } else {
                            {
                                let mut st = state_arc.lock().await;
                                st.stage = "Uploading Photos".into();
                                cb_clone(&st);
                            }
                            let mut retried_upload = false;
                            for attempt in 0..20u32 {
                                if !cancellable_sleep(450, &token).await {
                                    break;
                                }
                                let settle = cdp
                                    .evaluate_json(
                                        r#"(() => {
                                            const root = document.querySelector('[role="main"]') || document;
                                            const thumbEls = root.querySelectorAll(
                                                'div[aria-label*="image" i], div[role="img"][aria-label*="photo" i], img[src^="blob:"], img[src^="data:image"], img[src*="fbcdn.net"], [aria-label*="Remove photo" i], [aria-label*="Delete photo" i], [aria-label*="Edit photo" i]'
                                            );
                                            return {
                                                thumbs: thumbEls.length,
                                                progress: root.querySelectorAll('[role="progressbar"], div[aria-busy="true"]').length
                                            };
                                        })()"#,
                                    )
                                    .await
                                    .unwrap_or_else(|_| json!({}));
                                let thumbs = settle.get("thumbs").and_then(|v| v.as_u64()).unwrap_or(0);
                                let prog = settle.get("progress").and_then(|v| v.as_u64()).unwrap_or(0);
                                if thumbs > 0 && prog == 0 {
                                    photo_upload_settled = true;
                                    break;
                                }
                                if attempt == 10 && thumbs == 0 && !retried_upload {
                                    retried_upload = true;
                                    let _ = cdp.set_file_input_files("input[type=\"file\"]", &images).await;
                                }
                                // If upload was accepted cleanly and no spinner remains after 16 polls, proceed rather than falsely aborting.
                                if attempt >= 16 && prog == 0 {
                                    photo_upload_settled = true;
                                    break;
                                }
                            }
                        }
                    }

                    if !images.is_empty() && !photo_upload_settled {
                        let mut st = state_arc.lock().await;
                        st.needs_attention += 1;
                        st.current += 1;
                        st.action = format!("[{}] Skipped '{title}' because photos did not finish uploading.", account.name);
                        cb_clone(&st);
                        items_arc.lock().await.push(RecordedItemOutcome {
                            account_id: account.id.clone(),
                            product_index: idx as i64,
                            product_title: title.clone(),
                            status: "needs_attention".into(),
                            draft_url: String::new(),
                            failure_reason: "Photos did not finish uploading before submit.".into(),
                            account_status_update: None,
                        });
                        continue;
                    }

                    let fill_payload = serde_json::to_string(&payload).unwrap_or_else(|_| "{}".into());
                    let fill_script = format!(
                        r#"(async () => {{
                            const data = {fill_payload};
                            const main = document.querySelector('[role="main"]') || document;
                            const sleep = (ms) => new Promise(r => setTimeout(r, ms));
                            const labelText = (el) => ((el.getAttribute('aria-label') || el.getAttribute('placeholder') || '') + ' ' + (el.closest('label')?.innerText || '')).trim();
                            const setVal = (el, val) => {{
                                if (!el || !val) return false;
                                el.scrollIntoView({{ block: 'center' }});
                                el.focus();
                                const proto = el.tagName === 'TEXTAREA' ? HTMLTextAreaElement.prototype : HTMLInputElement.prototype;
                                const nativeSetter = Object.getOwnPropertyDescriptor(proto, 'value')?.set;
                                const prev = el.value;
                                if (nativeSetter) {{
                                    nativeSetter.call(el, val);
                                }} else {{
                                    el.value = val;
                                }}
                                if (el._valueTracker && typeof el._valueTracker.setValue === 'function') {{
                                    el._valueTracker.setValue(prev === val ? '' : prev);
                                }}
                                try {{
                                    el.dispatchEvent(new InputEvent('input', {{ bubbles: true, data: val, inputType: 'insertText' }}));
                                }} catch (e) {{
                                    el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                                }}
                                el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                                return true;
                            }};
                            const findInputByLabel = (rx, excludeRx) => {{
                                return Array.from(main.querySelectorAll('input, textarea')).find(n => {{
                                    if (n.type === 'file' || n.type === 'hidden') return false;
                                    const txt = labelText(n);
                                    if (excludeRx && excludeRx.test(txt)) return false;
                                    return rx.test(txt);
                                }});
                            }};
                            const selectCombo = async (rx, targetText) => {{
                                if (!targetText) return false;
                                const trigger = Array.from(main.querySelectorAll('[role="combobox"], [aria-haspopup="listbox"], label'))
                                    .find(n => rx.test(n.getAttribute('aria-label') || n.innerText || ''));
                                if (!trigger) return false;
                                trigger.click();
                                for (let w = 0; w < 6; w++) {{
                                    await sleep(160);
                                    const opts = Array.from(document.querySelectorAll('[role="option"], [role="listbox"] [role="menuitem"], [role="listbox"] li'));
                                    if (opts.length > 0) {{
                                        const needle = targetText.toLowerCase();
                                        const hit = opts.find(o => (o.innerText || '').toLowerCase().includes(needle)) || opts[0];
                                        if (hit) {{ hit.click(); return true; }}
                                    }}
                                }}
                                return false;
                            }};

                            const fallbackInputs = Array.from(main.querySelectorAll('input[type="text"], input:not([type])'))
                                .filter(n => !/search|city|location|zip|tag/i.test(labelText(n)));
                            const titleInput = findInputByLabel(/^(title|listing\s*title|what\s*are\s*you\s*selling)/i) || fallbackInputs[0];
                            const priceInput = findInputByLabel(/^price/i) || fallbackInputs[1];
                            const descInput = findInputByLabel(/description/i) || main.querySelector('textarea');

                            let filled = 0;
                            if (titleInput && data.title && setVal(titleInput, data.title)) filled++;
                            if (priceInput && data.price && setVal(priceInput, data.price)) filled++;
                            if (descInput && data.description && setVal(descInput, data.description)) filled++;

                            if (await selectCombo(/category/i, data.category)) filled++;
                            if (await selectCombo(/condition/i, data.condition)) filled++;
                            if (data.brand) {{
                                const br = findInputByLabel(/^brand/i); if (setVal(br, data.brand)) filled++;
                            }}
                            if (data.sku) {{
                                const sk = findInputByLabel(/sku/i); if (setVal(sk, data.sku)) filled++;
                            }}
                            if (data.hideFromFriends) {{
                                const hff = Array.from(main.querySelectorAll('[role="switch"], input[type="checkbox"]'))
                                    .find(el => /hide\s*from\s*friends/i.test(labelText(el) + ' ' + (el.parentElement?.innerText || '')));
                                if (hff && hff.getAttribute('aria-checked') !== 'true' && !hff.checked) hff.click();
                            }}

                            if (data.mode === 'vehicle') {{
                                await selectCombo(/vehicle\s*type/i, 'Car/Truck');
                                const yr = findInputByLabel(/year/i); if (setVal(yr, data.year)) filled++;
                                const mk = findInputByLabel(/make/i); if (setVal(mk, data.make)) filled++;
                                const md = findInputByLabel(/model/i); if (setVal(md, data.model)) filled++;
                                const ml = findInputByLabel(/mileage/i); if (setVal(ml, data.mileage)) filled++;
                                await selectCombo(/body\s*style/i, data.bodyStyle);
                                await selectCombo(/fuel\s*type/i, data.fuelType);
                                await selectCombo(/transmission/i, data.transmission);
                                await selectCombo(/exterior\s*color/i, data.exteriorColor);
                                await selectCombo(/interior\s*color/i, data.interiorColor);
                                await selectCombo(/(clean\s*title|title\s*status|vehicle\s*condition)/i, data.titleStatus);
                            }}
                            if (data.mode === 'property' || data.mode === 'rental') {{
                                await selectCombo(/(for\s*rent|for\s*sale|listing\s*type)/i, data.saleOrRent || 'For rent');
                                await selectCombo(/(home\s*type|property\s*type|rental\s*type)/i, data.homeType);
                                const bd = findInputByLabel(/bedroom|beds/i); if (setVal(bd, data.beds)) filled++;
                                const bt = findInputByLabel(/bathroom|baths/i); if (setVal(bt, data.baths)) filled++;
                                const sf = findInputByLabel(/square\s*feet|sq\.?\s*ft/i); if (setVal(sf, data.sqFt)) filled++;
                                await selectCombo(/laundry/i, data.laundry);
                                await selectCombo(/parking/i, data.parking);
                            }}
                            if (data.mode === 'service' && data.servicePhone && descInput && !descInput.value.includes(data.servicePhone)) {{
                                setVal(descInput, (descInput.value + '\nCall or Text: ' + data.servicePhone).trim());
                            }}

                            // Fill tags BEFORE location so typing tags never blurs the city autocomplete menu!
                            if (Array.isArray(data.tags) && data.tags.length > 0) {{
                                const tagInput = findInputByLabel(/product\s*tags|tags/i);
                                if (tagInput) {{
                                    for (const t of data.tags.slice(0, 20)) {{
                                        setVal(tagInput, t);
                                        tagInput.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'Enter', code: 'Enter', keyCode: 13, which: 13, bubbles: true }}));
                                        await sleep(60);
                                    }}
                                    filled++;
                                }}
                            }}

                            const locInput = findInputByLabel(/location|city|neighborhood/i);
                            if (locInput && data.location && setVal(locInput, data.location)) filled++;
                            return {{ filled, hasLocInput: !!locInput }};
                        }})()"#
                    );
                    if let Err(err) = cdp.evaluate_json(&fill_script).await {
                        let mut st = state_arc.lock().await;
                        st.failed += 1;
                        st.current += 1;
                        st.action = format!("[{}] Form injection failed: {err}", account.name);
                        cb_clone(&st);
                        items_arc.lock().await.push(RecordedItemOutcome {
                            account_id: account.id.clone(),
                            product_index: idx as i64,
                            product_title: title.clone(),
                            status: "failed".into(),
                            draft_url: String::new(),
                            failure_reason: err,
                            account_status_update: None,
                        });
                        continue;
                    }

                    emit_worker_focus(&account, "Form & Location", &resolved_loc, idx + 1, step_total, win_mode);
                    cdp.update_focus_hud(&account.name, "Form Filled", &title, Some("[role=\"main\"] input"), idx + 1, step_total).await;
                    if !resolved_loc.is_empty() {
                        let loc_needle = serde_json::to_string(
                            resolved_loc.split(',').next().unwrap_or(&resolved_loc).trim().to_ascii_lowercase().as_str()
                        ).unwrap_or_else(|_| "\"\"".into());
                        let _ = cdp
                            .wait_for_selector(
                                "[role=\"listbox\"] [role=\"option\"], ul[role=\"listbox\"] li, div[role=\"option\"]",
                                2800,
                            )
                            .await;
                        let loc_check = cdp
                            .evaluate_json(&format!(
                                r#"(() => {{
                                    const needle = {loc_needle};
                                    const opts = Array.from(document.querySelectorAll('[role="listbox"] [role="option"], ul[role="listbox"] li, div[role="option"]'))
                                        .filter(o => o.offsetParent !== null);
                                    const hit = opts.find(o => needle && (o.innerText || '').toLowerCase().includes(needle)) || opts[0];
                                    let selectedText = '';
                                    if (hit) {{
                                        selectedText = (hit.innerText || '').split('\n')[0].trim();
                                        hit.click();
                                    }}
                                    const main = document.querySelector('[role="main"]') || document;
                                    const locInput = Array.from(main.querySelectorAll('input')).find(i =>
                                        /location|city/i.test(i.getAttribute('aria-label') || i.getAttribute('placeholder') || '')
                                    );
                                    const bodyErr = /please enter a valid location/i.test(main.innerText || '');
                                    return {{ clicked: !!hit, selectedText, value: locInput ? locInput.value : '', bodyErr }};
                                }})()"#
                            ))
                            .await
                            .unwrap_or_else(|_| json!({}));

                        let clicked_loc = loc_check
                            .get("selectedText")
                            .and_then(|v| v.as_str())
                            .map(str::trim)
                            .filter(|s| !s.is_empty());
                        if let (Some(database), Some(sel_txt)) = (&db_opt, clicked_loc) {
                            let _ = database.save_cached_facebook_resolution("", &raw_location, sel_txt, sel_txt);
                        }
                        if loc_check.get("bodyErr").and_then(|v| v.as_bool()) == Some(true) {
                            // One clean retry focusing location and picking first matching suggestion
                            tokio::time::sleep(Duration::from_millis(550)).await;
                            let _ = cdp.evaluate_json(
                                r#"(() => {
                                    const opts = Array.from(document.querySelectorAll('[role="listbox"] [role="option"], ul[role="listbox"] li, div[role="option"]')).filter(o => o.offsetParent !== null);
                                    if (opts[0]) { opts[0].click(); return true; }
                                    return false;
                                })()"#
                            ).await;
                        }
                    }

                    // Advance multi-step wizard (including optional Buy/Sell group cross-posting) and verify outcome.
                    emit_worker_focus(&account, if is_draft_only_mode(&mode_owned) { "Saving Draft" } else { "Publishing" }, &title, idx + 1, step_total, win_mode);
                    cdp.update_focus_hud(&account.name, if is_draft_only_mode(&mode_owned) { "Saving Draft" } else { "Publishing" }, &title, Some("[role=\"button\"]"), idx + 1, step_total).await;
                    let cross_post_groups = payload.get("crossPostGroups").and_then(|v| v.as_u64()).unwrap_or(0);
                    {
                        let mut st = state_arc.lock().await;
                        st.stage = if is_draft_only_mode(&mode_owned) {
                            "Saving Draft"
                        } else {
                            "Submitting Listing"
                        }
                        .into();
                        cb_clone(&st);
                    }
                    let draft_only = is_draft_only_mode(&mode_owned);
                    let mut submit_outcome = json!({
                        "submitted": false,
                        "kind": "none",
                        "reason": "No action button found"
                    });

                    for _step in 0..3 {
                        if token.is_cancelled() {
                            break;
                        }
                        let sub_args = serde_json::to_string(&json!({
                            "draftOnly": draft_only,
                            "crossPostGroups": cross_post_groups
                        }))
                        .unwrap_or_else(|_| "{}".into());
                        let step_res = cdp
                            .evaluate_json(&format!(
                                r#"(() => {{
                                    const args = {sub_args};
                                    const dialogTxt = Array.from(document.querySelectorAll('div[role="dialog"], div[role="alertdialog"], [role="alert"]'))
                                        .map(d => (d.innerText || '').trim()).join(' ').toLowerCase();
                                    if (/(account restricted|suspended|disabled|checkpoint|locked)/i.test(dialogTxt)) {{
                                        return {{ submitted: false, safetyHalt: true, reason: 'Account safety restriction dialog detected' }};
                                    }}
                                    const dismissBtn = Array.from(document.querySelectorAll('div[role="dialog"] [role="button"], div[role="dialog"] button'))
                                        .find(b => /^(ok|got it|close|dismiss|try again|retry)$/i.test((b.innerText || '').trim()));
                                    if (dismissBtn) dismissBtn.click();

                                    // If on "List in more places" step, check up to crossPostGroups local Buy/Sell groups.
                                    if (!args.draftOnly && args.crossPostGroups > 0 && /list\s+in\s+more\s+places/i.test(document.body?.innerText || '')) {{
                                        const boxes = Array.from(document.querySelectorAll('[role="checkbox"], input[type="checkbox"]'))
                                            .filter(c => c.getAttribute('aria-checked') !== 'true' && !c.checked && c.offsetParent !== null);
                                        for (const box of boxes.slice(0, args.crossPostGroups)) {{
                                            box.click();
                                        }}
                                    }}

                                    const isVisible = (el) => {{
                                        if (!el) return false;
                                        const rect = el.getBoundingClientRect();
                                        return rect.width > 4 && rect.height > 4;
                                    }};
                                    const buttons = Array.from(document.querySelectorAll('[role="button"], button'))
                                        .filter(b => b.getAttribute('aria-disabled') !== 'true' && !b.disabled && isVisible(b));
                                    const draftBtn = buttons.find(b => /save\s*(as\s*)?draft/i.test(b.innerText || b.getAttribute('aria-label') || ''));
                                    const pubBtn = buttons.find(b => /^(publish|post\s*listing)$/i.test((b.innerText || b.getAttribute('aria-label') || '').trim()));
                                    const nextBtn = buttons.find(b => /^next$/i.test((b.innerText || b.getAttribute('aria-label') || '').trim()));
                                    if (args.draftOnly && draftBtn) {{
                                        draftBtn.click();
                                        return {{ submitted: true, kind: 'draft', label: draftBtn.innerText.trim() }};
                                    }}
                                    if (!args.draftOnly && pubBtn) {{
                                        pubBtn.click();
                                        return {{ submitted: true, kind: 'publish', label: pubBtn.innerText.trim() }};
                                    }}
                                    if (nextBtn) {{
                                        nextBtn.click();
                                        return {{ advanced: true, submitted: false }};
                                    }}
                                    if (draftBtn) {{
                                        draftBtn.click();
                                        return {{ submitted: true, kind: 'draft', label: draftBtn.innerText.trim() }};
                                    }}
                                    return {{ submitted: false, kind: 'none', reason: 'Draft/Publish button disabled or missing' }};
                                }})()"#
                            ))
                            .await
                            .unwrap_or_else(|e| json!({ "submitted": false, "reason": e }));

                        if step_res.get("safetyHalt").and_then(|v| v.as_bool()) == Some(true) {
                            submit_outcome = step_res;
                            break;
                        }
                        if step_res.get("submitted").and_then(|v| v.as_bool()) == Some(true) {
                            let _ = cdp
                                .wait_for_predicate(
                                    "location.href.includes('/marketplace/you/selling') || location.href.includes('/marketplace/item/') || !!document.querySelector('[role=\"alert\"]')",
                                    2200,
                                )
                                .await;
                            let post_check = cdp
                                .evaluate_json(
                                    r#"(() => {
                                        const alert = Array.from(document.querySelectorAll('[role="alert"], div[role="dialog"]'))
                                            .map(el => (el.innerText || '').trim())
                                            .find(t => /(couldn't publish|error|limit|something went wrong|restricted)/i.test(t)) || '';
                                        return { url: location.href, alert };
                                    })()"#,
                                )
                                .await
                                .unwrap_or_else(|_| json!({}));
                            submit_outcome = step_res;
                            submit_outcome["draftUrl"] = post_check["url"].clone();
                            if let Some(alert_msg) = post_check["alert"].as_str().filter(|s| !s.is_empty()) {
                                submit_outcome["submitted"] = json!(false);
                                submit_outcome["reason"] = json!(alert_msg);
                            }
                            break;
                        }
                        if step_res.get("advanced").and_then(|v| v.as_bool()) == Some(true) {
                            if !cancellable_sleep(700, &token).await {
                                break;
                            }
                            continue;
                        }
                        submit_outcome = step_res;
                        break;
                    }

                    if submit_outcome.get("safetyHalt").and_then(|v| v.as_bool()) == Some(true) {
                        let reason = submit_outcome["reason"]
                            .as_str()
                            .unwrap_or("Account safety restriction detected")
                            .to_string();
                        items_arc.lock().await.push(RecordedItemOutcome {
                            account_id: account.id.clone(),
                            product_index: idx as i64,
                            product_title: title.clone(),
                            status: "failed".into(),
                            draft_url: String::new(),
                            failure_reason: reason.clone(),
                            account_status_update: Some("Restricted".into()),
                        });
                        {
                            let mut st = state_arc.lock().await;
                            st.current += 1;
                            st.failed += 1;
                            st.needs_attention += 1;
                            st.action = format!("[{}] HALTED: {reason}", account.name);
                            cb_clone(&st);
                        }
                        return Err((reason, Some("Restricted".into())));
                    }

                    let submitted = submit_outcome
                        .get("submitted")
                        .and_then(|v| v.as_bool())
                        .unwrap_or(false);
                    let kind = submit_outcome
                        .get("kind")
                        .and_then(|v| v.as_str())
                        .unwrap_or("none");
                    let draft_url = submit_outcome
                        .get("draftUrl")
                        .and_then(|v| v.as_str())
                        .unwrap_or("")
                        .to_string();

                    {
                        let mut st = state_arc.lock().await;
                        st.current += 1;
                        if submitted && kind == "draft" {
                            st.drafts_saved += 1;
                            st.action = format!("[{}] Saved draft '{title}'.", account.name);
                        } else if submitted && kind == "publish" {
                            st.published += 1;
                            st.action = format!("[{}] Submitted publish for '{title}'.", account.name);
                        } else {
                            let reason = submit_outcome
                                .get("reason")
                                .and_then(|v| v.as_str())
                                .unwrap_or("Form incomplete or blocked by validation");
                            st.failed += 1;
                            st.action = format!("[{}] '{title}' not submitted: {reason}", account.name);
                        }
                        cb_clone(&st);
                    }

                    items_arc.lock().await.push(RecordedItemOutcome {
                        account_id: account.id.clone(),
                        product_index: idx as i64,
                        product_title: title,
                        status: if submitted && kind == "draft" {
                            "draft_saved"
                        } else if submitted && kind == "publish" {
                            "published"
                        } else {
                            "failed"
                        }
                        .into(),
                        draft_url,
                        failure_reason: if submitted {
                            String::new()
                        } else {
                            submit_outcome["reason"]
                                .as_str()
                                .unwrap_or("Form incomplete or blocked by validation")
                                .to_string()
                        },
                        account_status_update: None,
                    });
                }
                Ok(())
            }
            .await;

            close_browser_async(browser).await;

            if let Err((err, status_upd)) = acc_outcome {
                {
                    let mut st = state_arc.lock().await;
                    st.failed += 1;
                    st.needs_attention += usize::from(status_upd.is_some());
                    st.action = err.clone();
                    cb_clone(&st);
                }
                items_arc.lock().await.push(RecordedItemOutcome {
                    account_id: account.id.clone(),
                    product_index: 0,
                    product_title: mode_owned,
                    status: "failed".into(),
                    draft_url: String::new(),
                    failure_reason: err,
                    account_status_update: status_upd,
                });
            }
        });
    }

    while join_set.join_next().await.is_some() {}

    let mut final_state = shared_state.lock().await.clone();
    final_state.running = false;
    if cancel_token.is_cancelled() {
        final_state.status = "cancelled".into();
        final_state.stage = "Stopped".into();
        final_state.action = "Automation stopped by user.".into();
    } else if final_state.status == "running" {
        final_state.status = if final_state.failed > 0
            && final_state.published == 0
            && final_state.drafts_saved == 0
        {
            "failed".into()
        } else {
            "completed".into()
        };
        final_state.stage = "Completed".into();
    }
    cb(&final_state);

    let items_out = recorded_items.lock().await.clone();
    MarketplaceBatchOutcome {
        state: final_state,
        items: items_out,
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct InboxThread {
    pub buyer_name: String,
    pub snippet: String,
    pub listing_title: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutoReplyOutcome {
    pub ok: bool,
    pub threads_scanned: usize,
    pub threads: Vec<InboxThread>,
    pub message: String,
}

/// Scans Facebook Marketplace inbox over CDP in a single batched `Runtime.evaluate` call.
pub async fn scan_auto_reply_inbox_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    headless: bool,
) -> Result<AutoReplyOutcome, String> {
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<AutoReplyOutcome, String> = async {
        let cdp = prepare_cdp_session(&browser, account, "https://www.facebook.com/marketplace/inbox/")
            .await?;
        check_session_and_2fa(&cdp, account, "https://www.facebook.com/marketplace/inbox/")
            .await
            .map_err(|(m, _)| m)?;
        let _ = cdp
            .wait_for_selector(
                "[role=\"row\"], [role=\"listitem\"], [aria-label*=\"conversation\" i]",
                3000,
            )
            .await;

        let extracted = cdp
            .evaluate_json(
                r#"(() => {
                    const rows = Array.from(document.querySelectorAll('[role="row"], [role="listitem"], [aria-label*="conversation" i]'));
                    return rows.slice(0, 25).map(r => {
                        const text = (r.innerText || '').trim();
                        const lines = text.split('\n').map(s => s.trim()).filter(Boolean);
                        return {
                            buyerName: lines[0] || 'Buyer',
                            listingTitle: lines[1] || '',
                            snippet: lines.slice(2).join(' • ').slice(0, 180) || text.slice(0, 180)
                        };
                    }).filter(t => t.snippet.length > 0);
                })()"#,
            )
            .await
            .unwrap_or_else(|_| json!([]));

        let threads: Vec<InboxThread> = serde_json::from_value(extracted).unwrap_or_default();
        Ok(AutoReplyOutcome {
            ok: true,
            threads_scanned: threads.len(),
            threads,
            message: String::new(),
        })
    }
    .await;

    close_browser_async(browser).await;
    res.map(|mut o| {
        o.message = format!("Scanned {} Marketplace thread(s) via Rust CDP.", o.threads_scanned);
        o
    })
}

/// Executes a live Group Suite CDP action (`join`, `visit`, `post`, `bump`) with composer-before-upload
/// photo ordering, trusted keyboard Enter dispatch, and persisted post history.
pub async fn run_group_suite_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    group_url: &str,
    action: &str,
    post_text: &str,
    image_paths: &[String],
    headless: bool,
) -> Result<Value, String> {
    let clean_url = group_url.trim();
    if !clean_url.starts_with("https://") {
        return Err("Provide a valid https://www.facebook.com/groups/... URL.".to_string());
    }
    let valid_images: Vec<String> = image_paths
        .iter()
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty() && Path::new(s).is_file())
        .take(10)
        .collect();

    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session(&browser, account, clean_url).await?;
        check_session_and_2fa(&cdp, account, clean_url)
            .await
            .map_err(|(e, _)| e)?;

        if action == "post" {
            // Open composer dialog BEFORE uploading files so dialog's hidden <input type="file"> is mounted.
            let opened = cdp
                .evaluate_json(
                    r#"(() => {
                        const trigger = Array.from(document.querySelectorAll('[role="button"], [role="textbox"]'))
                            .find(b => /(write something|create a public post|what are you selling|sell something|what's on your mind)/i.test(b.innerText || b.getAttribute('aria-label') || ''));
                        if (trigger) { trigger.click(); return true; }
                        return false;
                    })()"#,
                )
                .await
                .unwrap_or(json!(false));

            if opened.as_bool() == Some(true) {
                let _ = cdp
                    .wait_for_selector(
                        "[role=\"dialog\"] [role=\"textbox\"][contenteditable=\"true\"], [role=\"textbox\"][contenteditable=\"true\"]",
                        2800,
                    )
                    .await;
            }
            if !valid_images.is_empty() {
                if let Ok(true) = cdp
                    .set_file_input_files(
                        "[role=\"dialog\"] input[type=\"file\"], input[type=\"file\"]",
                        &valid_images,
                    )
                    .await
                {
                    for _ in 0..12 {
                        tokio::time::sleep(Duration::from_millis(400)).await;
                        let ready = cdp
                            .evaluate_json(
                                r#"(() => {
                                    const dlg = document.querySelector('[role="dialog"]') || document;
                                    const thumbs = dlg.querySelectorAll('img[src^="blob:"], div[role="img"][aria-label*="photo" i]').length;
                                    const busy = dlg.querySelectorAll('[role="progressbar"], [aria-busy="true"]').length;
                                    return thumbs > 0 && busy === 0;
                                })()"#,
                            )
                            .await
                            .unwrap_or(json!(false));
                        if ready.as_bool() == Some(true) {
                            break;
                        }
                    }
                }
            }
        }

        let payload_json = serde_json::to_string(&json!({ "action": action, "text": post_text }))
            .unwrap_or_else(|_| "{}".into());

        if action == "bump" {
            let focused = cdp
                .evaluate_json(
                    r#"(() => {
                        const box = document.querySelector('[role="textbox"][aria-label*="Comment" i], [role="textbox"][contenteditable="true"]');
                        if (!box) return false;
                        box.scrollIntoView({ block: 'center' });
                        box.click();
                        box.focus();
                        return true;
                    })()"#,
                )
                .await
                .unwrap_or(json!(false));
            if focused.as_bool() != Some(true) {
                return Ok(json!({
                    "ok": false,
                    "details": { "action": "bump", "executed": false, "reason": "No comment box visible" },
                    "message": "No group comment box was found to bump."
                }));
            }
            let text_to_send = if post_text.trim().is_empty() {
                "Still available!"
            } else {
                post_text.trim()
            };
            cdp.insert_text(text_to_send).await?;
            cdp.press_enter().await?;
            tokio::time::sleep(Duration::from_millis(500)).await;
            return Ok(json!({
                "ok": true,
                "details": { "action": "bump", "executed": true },
                "message": format!("Executed Group Suite 'bump' on {clean_url} via Rust CDP.")
            }));
        }

        let probe = cdp
            .evaluate_json(&format!(
                r#"(async () => {{
                    const sleep = (ms) => new Promise(r => setTimeout(r, ms));
                    const req = {payload_json};
                    const title = document.title;
                    const joinBtn = Array.from(document.querySelectorAll('[role="button"], button'))
                        .find(b => /join group|^join$/i.test((b.innerText || b.getAttribute('aria-label') || '').trim()));
                    if (req.action === 'join' && joinBtn) {{
                        joinBtn.click();
                        await sleep(650);
                        const dlg = document.querySelector('div[role="dialog"]');
                        if (dlg) {{
                            dlg.querySelectorAll('textarea, input[type="text"]').forEach(el => {{
                                el.value = 'Interested in buying and selling locally cleanly.';
                                el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                            }});
                            dlg.querySelectorAll('[role="checkbox"], input[type="checkbox"]').forEach(cb => cb.click());
                            const sub = Array.from(dlg.querySelectorAll('[role="button"], button'))
                                .find(b => /submit/i.test(b.innerText || '') && b.getAttribute('aria-disabled') !== 'true');
                            if (sub) sub.click();
                        }}
                        return {{ url: location.href, title, action: 'join', executed: true }};
                    }}
                    if (req.action === 'post') {{
                        const editor = document.querySelector('[role="dialog"] [role="textbox"][contenteditable="true"], [role="textbox"][contenteditable="true"]');
                        if (!editor) return {{ url: location.href, title, action: 'post', executed: false, reason: 'Composer not found' }};
                        editor.focus();
                        document.execCommand('insertText', false, req.text || '');
                        editor.dispatchEvent(new Event('input', {{ bubbles: true }}));
                        const postBtn = Array.from(document.querySelectorAll('[role="dialog"] [role="button"], [aria-label="Post"], button'))
                            .find(b => /^(post|publish)$/i.test((b.innerText || b.getAttribute('aria-label') || '').trim()) && b.getAttribute('aria-disabled') !== 'true' && !b.disabled);
                        if (postBtn) {{
                            postBtn.click();
                            return {{ url: location.href, title, action: 'post', executed: true }};
                        }}
                        return {{ url: location.href, title, action: 'post', executed: false, reason: 'Post button unavailable' }};
                    }}
                    return {{ url: location.href, title, joinButtonFound: !!joinBtn, action: req.action, executed: true }};
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!({}));
        let ok = probe.get("executed").and_then(|v| v.as_bool()).unwrap_or(false);
        if ok && action == "post" {
            tokio::time::sleep(Duration::from_millis(650)).await;
            record_group_post_history(&account.id, clean_url, post_text);
        }
        Ok(json!({
            "ok": ok,
            "details": probe,
            "message": format!("Executed Group Suite '{action}' on {clean_url} via Rust CDP.")
        }))
    }
    .await;

    close_browser_async(browser).await;
    res
}

fn record_group_post_history(account_id: &str, group_url: &str, post_text: &str) {
    let dir = user_data_dir();
    let _ = std::fs::create_dir_all(&dir);
    let path = dir.join("group_posts.json");
    let mut posts: Vec<Value> = std::fs::read_to_string(&path)
        .ok()
        .and_then(|r| serde_json::from_str::<Value>(&r).ok())
        .and_then(|v| v.get("posts").and_then(|a| a.as_array()).cloned())
        .unwrap_or_default();
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0);
    posts.insert(
        0,
        json!({
            "id": format!("gp_{}", (now * 1000.0) as u64),
            "account_id": account_id,
            "group_url": group_url,
            "post_text": post_text,
            "posted_at": now,
            "last_bumped_at": now,
            "bump_count": 0,
            "status": "active",
        }),
    );
    let tmp = dir.join(format!("group_posts.{}.tmp", std::process::id()));
    if let Ok(body) = serde_json::to_string_pretty(&json!({ "posts": posts })) {
        if std::fs::write(&tmp, body).is_ok() {
            let _ = std::fs::rename(&tmp, &path);
        }
    }
}

pub fn load_group_posts_history() -> Vec<Value> {
    let path = user_data_dir().join("group_posts.json");
    std::fs::read_to_string(&path)
        .ok()
        .and_then(|r| serde_json::from_str::<Value>(&r).ok())
        .and_then(|v| v.get("posts").and_then(|a| a.as_array()).cloned())
        .unwrap_or_default()
}

/// Runs organic social engagement actions (Feed scroll + Like/Comment, Reels viewing, or targeted post engagement).
pub async fn run_organic_engagement_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    target_url: &str,
    like_enabled: bool,
    comment_enabled: bool,
    comment_text: &str,
    browse_reels: bool,
    headless: bool,
) -> Result<Value, String> {
    let start_url = if target_url.trim().starts_with("https://") {
        target_url.trim()
    } else {
        "https://www.facebook.com/"
    };
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session(&browser, account, start_url).await?;
        check_session_and_2fa(&cdp, account, start_url)
            .await
            .map_err(|(m, _)| m)?;
        let args = serde_json::to_string(&json!({
            "like": like_enabled,
            "comment": comment_enabled && !comment_text.trim().is_empty(),
        }))
        .unwrap_or_else(|_| "{}".into());

        let feed_res = cdp
            .evaluate_json(&format!(
                r#"(() => {{
                    const cfg = {args};
                    window.scrollBy({{ top: 450, behavior: 'smooth' }});
                    let liked = false;
                    let commentFocused = false;
                    if (cfg.like) {{
                        const btn = document.querySelector('div[role="button"][aria-label="Like" i], div[role="button"][aria-label="Like this post" i]');
                        if (btn && btn.getAttribute('aria-pressed') !== 'true') {{ btn.click(); liked = true; }}
                    }}
                    if (cfg.comment) {{
                        const box = document.querySelector('[aria-label*="Write a comment" i], [aria-label*="Leave a comment" i], div[role="textbox"]');
                        if (box) {{
                            box.scrollIntoView({{ block: 'center' }});
                            box.click();
                            box.focus();
                            commentFocused = true;
                        }}
                    }}
                    return {{ url: location.href, liked, commentFocused }};
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!({}));

        let mut commented = false;
        if comment_enabled
            && !comment_text.trim().is_empty()
            && feed_res.get("commentFocused").and_then(|v| v.as_bool()) == Some(true)
        {
            cdp.insert_text(comment_text.trim()).await?;
            cdp.press_enter().await?;
            commented = true;
            tokio::time::sleep(Duration::from_millis(500)).await;
        }

        let mut reels_watched = 0u32;
        if browse_reels {
            let _ = cdp.navigate("https://www.facebook.com/reel/").await;
            for _ in 0..2 {
                tokio::time::sleep(Duration::from_millis(1400)).await;
                let _ = cdp
                    .evaluate_json(
                        r#"(() => {
                            const next = document.querySelector('[aria-label="Next card" i], [aria-label="Next reel" i], [aria-label="Next" i]');
                            if (next) next.click();
                            return true;
                        })()"#,
                    )
                    .await;
                reels_watched += 1;
            }
        }
        Ok(json!({
            "ok": true,
            "feed": {
                "url": feed_res["url"],
                "liked": feed_res["liked"],
                "commented": commented,
            },
            "reelsWatched": reels_watched
        }))
    }
    .await;

    close_browser_async(browser).await;
    res
}

async fn send_reply_on_open_cdp(
    cdp: &CdpSession,
    buyer_name: &str,
    reply_text: &str,
) -> Result<Value, String> {
    let args = serde_json::to_string(&json!({ "buyer": buyer_name.trim() }))
        .unwrap_or_else(|_| "{}".into());
    let clicked = cdp
        .evaluate_json(&format!(
            r#"(() => {{
                const args = {args};
                const needle = args.buyer.toLowerCase();
                const rows = Array.from(document.querySelectorAll('[role="row"], [role="listitem"], [aria-label*="conversation" i]'));
                const match = rows.find(r => (r.innerText || '').toLowerCase().includes(needle));
                if (!match) return false;
                match.scrollIntoView({{ block: 'center' }});
                match.click();
                return true;
            }})()"#
        ))
        .await
        .unwrap_or(json!(false));

    if clicked.as_bool() != Some(true) {
        return Ok(json!({ "dispatched": false, "reason": "Buyer thread not visible" }));
    }

    let box_ready = cdp
        .wait_for_selector(
            "[role=\"textbox\"][contenteditable=\"true\"], textarea[aria-label*=\"Message\" i]",
            2800,
        )
        .await
        .unwrap_or(false);
    if !box_ready {
        return Ok(json!({ "dispatched": false, "reason": "Reply composer did not open" }));
    }

    let focused = cdp
        .evaluate_json(
            r#"(() => {
                const box = document.querySelector('[role="textbox"][contenteditable="true"], textarea[aria-label*="Message" i]');
                if (!box) return false;
                box.click();
                box.focus();
                return true;
            })()"#,
        )
        .await
        .unwrap_or(json!(false));
    if focused.as_bool() != Some(true) {
        return Ok(json!({ "dispatched": false, "reason": "Could not focus reply composer" }));
    }

    cdp.insert_text(reply_text.trim()).await?;
    cdp.press_enter().await?;
    tokio::time::sleep(Duration::from_millis(400)).await;
    Ok(json!({ "dispatched": true, "buyer": buyer_name.trim() }))
}

/// Opens a Marketplace inbox thread via CDP, inserts `reply_text`, and sends trusted Enter.
pub async fn run_auto_reply_dispatch_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    buyer_name: &str,
    reply_text: &str,
    headless: bool,
) -> Result<Value, String> {
    if buyer_name.trim().is_empty() || reply_text.trim().is_empty() {
        return Err("Buyer name and reply message are required.".to_string());
    }
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session(&browser, account, "https://www.facebook.com/marketplace/inbox/")
            .await?;
        check_session_and_2fa(&cdp, account, "https://www.facebook.com/marketplace/inbox/")
            .await
            .map_err(|(m, _)| m)?;
        let outcome = send_reply_on_open_cdp(&cdp, buyer_name, reply_text).await?;
        Ok(json!({
            "ok": outcome.get("dispatched").and_then(|v| v.as_bool()).unwrap_or(false),
            "details": outcome
        }))
    }
    .await;

    close_browser_async(browser).await;
    res
}

/// Checks whether a listing title appears in public Facebook Marketplace listing result cards via CDP
/// (ignoring the search bar's own query string).
pub async fn audit_ghosted_listing_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    query_title: &str,
    headless: bool,
) -> Result<Value, String> {
    let encoded = urlencoding::encode(query_title.trim());
    let url = format!("https://www.facebook.com/marketplace/search/?query={encoded}");
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session(&browser, account, &url).await?;
        check_session_and_2fa(&cdp, account, &url)
            .await
            .map_err(|(m, _)| m)?;
        let _ = cdp
            .wait_for_selector("[role=\"main\"] a[href*=\"/marketplace/item/\"]", 2600)
            .await;
        let q_json = serde_json::to_string(&query_title.trim().to_ascii_lowercase())
            .unwrap_or_else(|_| "\"\"".into());
        let probe = cdp
            .evaluate_json(&format!(
                r#"(() => {{
                    const q = {q_json};
                    const needle = q.slice(0, Math.min(24, q.length));
                    const root = document.querySelector('[role="main"]') || document;
                    const cards = Array.from(root.querySelectorAll('a[href*="/marketplace/item/"]'));
                    const indexed = needle.length > 0 && cards.some(a => (a.innerText || '').toLowerCase().includes(needle));
                    return {{ indexed, cardCount: cards.length, url: location.href }};
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!({ "indexed": false, "cardCount": 0 }));
        let indexed = probe.get("indexed").and_then(|v| v.as_bool()).unwrap_or(false);
        Ok(json!({
            "indexed": indexed,
            "status": if indexed { "HEALTHY_INDEXED" } else { "GHOSTED_SHADOWBANNED" },
            "details": probe
        }))
    }
    .await;

    close_browser_async(browser).await;
    res
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScannedGroupLead {
    pub author_name: String,
    pub badge_text: String,
    pub snippet: String,
    pub matched_keyword: String,
}

/// Scans a Facebook Group feed over CDP for buyer-intent posts matching `niche_keywords`.
pub async fn hunt_group_leads_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    group_url: &str,
    niche_keywords: &[String],
    headless: bool,
) -> Result<Vec<ScannedGroupLead>, String> {
    let clean_url = group_url.trim();
    if !clean_url.starts_with("https://") {
        return Err("Provide a valid https://www.facebook.com/groups/... URL.".to_string());
    }
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Vec<ScannedGroupLead>, String> = async {
        let cdp = prepare_cdp_session(&browser, account, clean_url).await?;
        check_session_and_2fa(&cdp, account, clean_url)
            .await
            .map_err(|(m, _)| m)?;
        let _ = cdp.wait_for_selector("[role=\"article\"]", 2800).await;
        let kw_json = serde_json::to_string(&niche_keywords).unwrap_or_else(|_| "[]".into());
        let found = cdp
            .evaluate_json(&format!(
                r#"(() => {{
                    const kws = {kw_json}.map(k => k.toLowerCase()).filter(Boolean);
                    const posts = Array.from(document.querySelectorAll('[role="article"]')).slice(0, 25);
                    const leads = [];
                    for (const post of posts) {{
                        const text = (post.innerText || '').trim();
                        if (text.length < 15) continue;
                        const lines = text.split('\n').map(s => s.trim()).filter(Boolean);
                        const authorName = lines[0] || 'Member';
                        const badgeHit = lines.slice(1, 4).find(l => /(admin|moderator|group expert|top contributor)/i.test(l)) || '';
                        const lower = text.toLowerCase();
                        const kw = kws.find(k => lower.includes(k)) || '';
                        const intent = /(iso|looking for|wtb|anyone selling|need a)/i.test(lower);
                        if (kw || intent) {{
                            leads.push({{
                                authorName,
                                badgeText: badgeHit,
                                snippet: text.slice(0, 220),
                                matchedKeyword: kw || 'buyer_intent'
                            }});
                        }}
                    }}
                    return leads;
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!([]));
        Ok(serde_json::from_value(found).unwrap_or_default())
    }
    .await;

    close_browser_async(browser).await;
    res
}

/// Dispatches follow-up recovery messages inside Marketplace Inbox over ONE shared browser session
/// for `(buyer_name, message)` pairs.
pub async fn dispatch_lead_recovery_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    touches: &[(String, String)],
    headless: bool,
) -> Result<Vec<(String, bool, String)>, String> {
    if touches.is_empty() {
        return Ok(Vec::new());
    }
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Vec<(String, bool, String)>, String> = async {
        let cdp = prepare_cdp_session(&browser, account, "https://www.facebook.com/marketplace/inbox/")
            .await?;
        check_session_and_2fa(&cdp, account, "https://www.facebook.com/marketplace/inbox/")
            .await
            .map_err(|(m, _)| m)?;
        let mut results = Vec::with_capacity(touches.len());
        for (idx, (buyer, msg)) in touches.iter().enumerate() {
            if idx > 0 {
                tokio::time::sleep(Duration::from_millis(650)).await;
            }
            match send_reply_on_open_cdp(&cdp, buyer, msg).await {
                Ok(val) => {
                    let ok = val.get("dispatched").and_then(|v| v.as_bool()).unwrap_or(false);
                    results.push((buyer.clone(), ok, val.to_string()));
                }
                Err(err) => results.push((buyer.clone(), false, err)),
            }
        }
        Ok(results)
    }
    .await;

    close_browser_async(browser).await;
    res
}

/// Runs organic browse + feed scroll warmup on Facebook to build session trust.
pub async fn warmup_account_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    steps: usize,
    headless: bool,
) -> Result<Value, String> {
    let rounds = steps.clamp(1, 12);
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session(&browser, account, "https://www.facebook.com/marketplace/")
            .await?;
        check_session_and_2fa(&cdp, account, "https://www.facebook.com/marketplace/")
            .await
            .map_err(|(m, _)| m)?;
        for step in 0..rounds {
            tokio::time::sleep(Duration::from_millis(650)).await;
            let y = 320 * (step + 1);
            let _ = cdp
                .evaluate_json(&format!(
                    "window.scrollBy({{ top: {y}, behavior: 'smooth' }}); ({step})"
                ))
                .await;
        }
        Ok(json!({ "ok": true, "accountId": account.id, "roundsCompleted": rounds }))
    }
    .await;

    close_browser_async(browser).await;
    res
}

/// Pre-fills Facebook's registration form (`https://www.facebook.com/r.php`) using generated identity fields.
/// When launched visibly (`headless == false`), hands back `Some(LaunchedBrowser)` so the user can complete OTP/email
/// confirmation in the live window without closing the browser prematurely.
pub async fn create_facebook_account_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    identity: &Value,
    headless: bool,
) -> Result<(Value, Option<LaunchedBrowser>), String> {
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Value, String> = async {
        let cdp = prepare_cdp_session_with_cookies(
            &browser,
            account,
            "https://www.facebook.com/r.php",
            false,
        )
        .await?;
        let _ = cdp.wait_for_selector("input[name=\"firstname\"]", 2800).await;
        let payload = serde_json::to_string(identity).unwrap_or_else(|_| "{}".into());
        let probe = cdp
            .evaluate_json(&format!(
                r#"(() => {{
                    const id = {payload};
                    const setInput = (sel, val) => {{
                        const el = document.querySelector(sel);
                        if (!el || !val) return false;
                        el.focus();
                        el.value = val;
                        el.dispatchEvent(new Event('input', {{ bubbles: true }}));
                        el.dispatchEvent(new Event('change', {{ bubbles: true }}));
                        return true;
                    }};
                    let filled = 0;
                    if (setInput('input[name="firstname"]', id.firstName)) filled++;
                    if (setInput('input[name="lastname"]', id.lastName)) filled++;
                    if (setInput('input[name="reg_email__"]', id.contact || '')) filled++;
                    setInput('input[name="reg_email_confirmation__"]', id.contact || '');
                    if (setInput('input[name="reg_passwd__"]', id.password)) filled++;
                    setInput('select[name="birthday_month"]', String(id.birthMonth || 6));
                    setInput('select[name="birthday_day"]', String(id.birthDay || 14));
                    setInput('select[name="birthday_year"]', String(id.birthYear || 1995));
                    const genderVal = (id.gender || '').toLowerCase() === 'female' ? '1' : '2';
                    const radio = document.querySelector(`input[name="sex"][value="${{genderVal}}"]`);
                    if (radio) radio.click();
                    return {{ url: location.href, filled, submitReady: !!document.querySelector('button[name="websubmit"]') }};
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!({}));
        let (cookies_json, c_user) = cdp.extract_facebook_cookies().await.unwrap_or_default();
        Ok(json!({
            "ok": true,
            "cUser": c_user,
            "hasCookies": !cookies_json.is_empty(),
            "details": probe,
        }))
    }
    .await;

    match res {
        Ok(val) => {
            if headless {
                close_browser_async(browser).await;
                Ok((val, None))
            } else {
                Ok((val, Some(browser)))
            }
        }
        Err(err) => {
            close_browser_async(browser).await;
            Err(err)
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScrapedMarketplaceItem {
    pub title: String,
    pub price: String,
    pub location: String,
    pub url: String,
}

/// Searches Facebook Marketplace over CDP and returns up to `limit` extracted item cards.
pub async fn scrape_marketplace_listings_cdp(
    account: &DecryptedAccount,
    settings: &Value,
    query: &str,
    limit: usize,
    headless: bool,
) -> Result<Vec<ScrapedMarketplaceItem>, String> {
    let clean_q = query.trim();
    if clean_q.is_empty() {
        return Err("Enter a search keyword to scrape Marketplace.".to_string());
    }
    let encoded = urlencoding::encode(clean_q);
    let url = format!("https://www.facebook.com/marketplace/search/?query={encoded}");
    let _acc_guard = shared_browser_registry().lock_account(&account.id).await;
    let browser =
        launch_account_browser(account, settings, Some("about:blank"), headless).await?;

    let res: Result<Vec<ScrapedMarketplaceItem>, String> = async {
        let cdp = prepare_cdp_session(&browser, account, &url).await?;
        check_session_and_2fa(&cdp, account, &url)
            .await
            .map_err(|(m, _)| m)?;
        let _ = cdp.wait_for_selector("a[href*=\"/marketplace/item/\"]", 3000).await;
        let max_items = limit.clamp(1, 50);
        let cards = cdp
            .evaluate_json(&format!(
                r#"(() => {{
                    const links = Array.from(document.querySelectorAll('a[href*="/marketplace/item/"]')).slice(0, {max_items});
                    return links.map(a => {{
                        const lines = (a.innerText || '').split('\n').map(s => s.trim()).filter(Boolean);
                        return {{
                            price: lines[0] || '',
                            title: lines[1] || lines[0] || 'Marketplace Item',
                            location: lines[2] || '',
                            url: a.href || ''
                        }};
                    }}).filter(i => i.title.length > 0);
                }})()"#
            ))
            .await
            .unwrap_or_else(|_| json!([]));
        Ok(serde_json::from_value(cards).unwrap_or_default())
    }
    .await;

    close_browser_async(browser).await;
    res
}

#[cfg(test)]
mod tests {
    use super::*;

    fn dummy_account(cookies: &str, proxy: &str) -> DecryptedAccount {
        DecryptedAccount {
            id: "acc_1".into(),
            name: "Dallas Store".into(),
            login_method: "cookies".into(),
            username: String::new(),
            password: String::new(),
            cookies: cookies.into(),
            c_user: "10001".into(),
            two_factor_secret: String::new(),
            group: "Default".into(),
            profile_dir: "p1".into(),
            preferred_browser: "auto".into(),
            browser_path: String::new(),
            status: "Active".into(),
            proxy: proxy.into(),
            proxy_type: "SOCKS5".into(),
            proxy_enabled: !proxy.is_empty(),
        }
    }

    #[test]
    fn routes_marketplace_urls_and_validates_dry_run() {
        assert_eq!(
            target_marketplace_url("vehicle"),
            "https://www.facebook.com/marketplace/create/vehicle"
        );
        assert_eq!(
            target_marketplace_url("property"),
            "https://www.facebook.com/marketplace/create/rental"
        );
        assert_eq!(
            target_marketplace_url("publish_drafts"),
            "https://www.facebook.com/marketplace/you/selling?state=DRAFT"
        );
        assert_eq!(
            target_marketplace_url("delete_drafts"),
            "https://www.facebook.com/marketplace/you/selling?state=DRAFT"
        );
        assert_eq!(
            target_marketplace_url("delete_all"),
            "https://www.facebook.com/marketplace/you/selling"
        );
        assert!(is_draft_only_mode("DRAFTS"));
        assert!(!is_draft_only_mode("thunder_fast_listings"));

        let item = json!({
            "title": "2022 Honda Civic",
            "price": "21500",
            "locations": ["Austin, TX"],
            "tags": ["#civic", "sedan"],
            "year": "2022",
            "make": "Honda",
            "model": "Civic"
        });
        let filled = build_fill_payload(&item, "vehicle");
        assert_eq!(filled["location"], "Austin, TX");
        assert_eq!(filled["make"], "Honda");
        assert_eq!(filled["tags"], json!(["civic", "sedan"]));

        let blocked =
            validate_dry_run(false, "License required", &[], None, "thunder_fast_listings");
        assert!(!blocked.valid);
        assert!(blocked.error_checks >= 3);

        let group = ListingGroupSummary {
            listing_type: "item".into(),
            name: "Main".into(),
            title_count: 2,
            description_present: true,
            location_count: 1,
            image_count: 0,
            updated_at: String::new(),
            data: json!({ "titles": ["Oak Table"], "locations": ["Dallas, TX"] }),
        };
        let ready = validate_dry_run(
            true,
            "",
            &[dummy_account("c_user=10001; xs=secret", "socks5://1.2.3.4:1080")],
            Some(&group),
            "thunder_fast_listings",
        );
        assert!(ready.valid);
        assert_eq!(ready.error_checks, 0);

        // Regression test: 5 accounts × 10 unique shard items must sum to 50 steps (NOT 250 duplicates!)
        let shards: Vec<(DecryptedAccount, Vec<Value>)> = (0..5)
            .map(|i| {
                let items: Vec<Value> = (0..10).map(|j| json!({ "title": format!("Item {i}-{j}") })).collect();
                (dummy_account("c_user=1; xs=2", ""), items)
            })
            .collect();
        assert_eq!(compute_sharded_total_steps(&shards), 50);
    }
}
