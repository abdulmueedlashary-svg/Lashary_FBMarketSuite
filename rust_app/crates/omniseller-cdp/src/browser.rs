use std::collections::{HashMap, HashSet};
use std::fs;
use std::net::TcpListener;
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Duration;

use serde_json::{json, Value};

use omniseller_core::constants::{profiles_dir, shared_http_client};
use omniseller_core::db::DecryptedAccount;
use omniseller_core::proxy::parse_proxy;
use omniseller_core::LocalProxyBridge;

use crate::anti_detect::{generate_fingerprint, low_ram_chromium_args, quiet_chromium_args};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum BrowserWindowMode {
    VisibleBackground,
    VisibleSplit,
    Headless,
}

impl BrowserWindowMode {
    pub fn resolve(settings: &Value, headless_flag: bool) -> Self {
        if headless_flag {
            return Self::Headless;
        }
        match settings
            .get("browser_window_mode")
            .and_then(|v| v.as_str())
            .unwrap_or("visible_background")
            .trim()
            .to_ascii_lowercase()
            .as_str()
        {
            "headless" => Self::Headless,
            "visible_split" | "split" => Self::VisibleSplit,
            _ => Self::VisibleBackground,
        }
    }

    pub fn as_str(&self) -> &'static str {
        match self {
            Self::VisibleBackground => "visible_background",
            Self::VisibleSplit => "visible_split",
            Self::Headless => "headless",
        }
    }
}

static WINDOW_SLOT_COUNTER: AtomicUsize = AtomicUsize::new(0);

fn next_docked_window_rect(mode: BrowserWindowMode) -> (i32, i32, i32, i32) {
    let slot = WINDOW_SLOT_COUNTER.fetch_add(1, Ordering::Relaxed) % 4;
    match mode {
        BrowserWindowMode::VisibleSplit => {
            let col = (slot % 2) as i32;
            let row = (slot / 2) as i32;
            (24 + col * 680, 24 + row * 400, 670, 520)
        }
        _ => {
            let offset = (slot as i32) * 36;
            (48 + offset, 40 + offset, 1024, 720)
        }
    }
}

#[cfg(windows)]
fn dock_browser_window_no_activate(root_pid: u32, x: i32, y: i32, w: i32, h: i32) {
    use windows_sys::Win32::Foundation::{BOOL, HWND, LPARAM};
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        EnumWindows, GetWindowThreadProcessId, IsWindowVisible, SetWindowPos, ShowWindow,
        HWND_NOTOPMOST, SWP_NOACTIVATE, SW_SHOWNOACTIVATE,
    };

    struct FindCtx {
        pid: u32,
        found: HWND,
    }

    unsafe extern "system" fn enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
        let ctx = unsafe { &mut *(lparam as *mut FindCtx) };
        let mut proc_id: u32 = 0;
        unsafe {
            GetWindowThreadProcessId(hwnd, &mut proc_id);
        }
        if proc_id == ctx.pid && unsafe { IsWindowVisible(hwnd) } != 0 {
            ctx.found = hwnd;
            return 0;
        }
        1
    }

    std::thread::spawn(move || {
        for _ in 0..24 {
            std::thread::sleep(Duration::from_millis(120));
            let mut ctx = FindCtx {
                pid: root_pid,
                found: std::ptr::null_mut(),
            };
            unsafe {
                EnumWindows(Some(enum_proc), &mut ctx as *mut FindCtx as LPARAM);
            }
            if !ctx.found.is_null() {
                unsafe {
                    ShowWindow(ctx.found, SW_SHOWNOACTIVATE);
                    SetWindowPos(
                        ctx.found,
                        HWND_NOTOPMOST,
                        x,
                        y,
                        w,
                        h,
                        SWP_NOACTIVATE,
                    );
                }
                break;
            }
        }
    });
}

#[derive(Debug, Clone, serde::Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DetectedBrowsers {
    pub chrome: String,
    pub edge: String,
    pub ixbrowser: String,
}

/// Process-wide per-account mutex registry so concurrent launch/sync/automation operations
/// never collide on the same Chromium `--user-data-dir` profile lockfiles.
pub struct BrowserRegistry {
    locks: Mutex<HashMap<String, Arc<tokio::sync::Mutex<()>>>>,
}

impl Default for BrowserRegistry {
    fn default() -> Self {
        Self {
            locks: Mutex::new(HashMap::new()),
        }
    }
}

impl BrowserRegistry {
    pub async fn lock_account(&self, account_id: &str) -> tokio::sync::OwnedMutexGuard<()> {
        let key = account_id.trim().to_string();
        let entry = {
            let mut guard = self.locks.lock().unwrap_or_else(|e| e.into_inner());
            Arc::clone(
                guard
                    .entry(key)
                    .or_insert_with(|| Arc::new(tokio::sync::Mutex::new(()))),
            )
        };
        entry.lock_owned().await
    }
}

pub fn shared_browser_registry() -> &'static BrowserRegistry {
    static REG: OnceLock<BrowserRegistry> = OnceLock::new();
    REG.get_or_init(BrowserRegistry::default)
}

static TRACKED_WORKER_PIDS: OnceLock<Mutex<HashSet<u32>>> = OnceLock::new();

fn tracked_pids_lock() -> &'static Mutex<HashSet<u32>> {
    TRACKED_WORKER_PIDS.get_or_init(|| Mutex::new(HashSet::new()))
}

pub fn register_worker_pid(pid: u32) {
    if pid > 0 {
        if let Ok(mut guard) = tracked_pids_lock().lock() {
            guard.insert(pid);
        }
    }
}

pub fn unregister_worker_pid(pid: u32) {
    if pid > 0 {
        if let Ok(mut guard) = tracked_pids_lock().lock() {
            guard.remove(&pid);
        }
    }
}

/// Returns all currently tracked live Chromium/Edge root worker PIDs across both
/// persistent account sessions and active batch automation runners.
pub fn active_browser_worker_pids() -> Vec<u32> {
    tracked_pids_lock()
        .lock()
        .map(|g| g.iter().copied().collect())
        .unwrap_or_default()
}

pub struct LaunchedBrowser {
    pub account_id: String,
    pub cdp_port: u16,
    pub profile_path: PathBuf,
    pub executable: PathBuf,
    pub browser_version: String,
    pub ix_profile_id: Option<i64>,
    pub child: Option<Child>,
    pub proxy_bridge: Option<LocalProxyBridge>,
    #[cfg(windows)]
    job_handle: Option<isize>,
}

impl Drop for LaunchedBrowser {
    fn drop(&mut self) {
        if let Some(ref mut child) = self.child {
            unregister_worker_pid(child.id());
            let _ = child.kill();
            let _ = child.wait();
        }
        if let Some(bridge) = self.proxy_bridge.take() {
            bridge.shutdown();
        }
        #[cfg(windows)]
        if let Some(raw_job) = self.job_handle.take() {
            use windows_sys::Win32::Foundation::{CloseHandle, HANDLE};
            // SAFETY: Valid Win32 Job Object handle owned exclusively by this LaunchedBrowser.
            unsafe {
                let _ = CloseHandle(raw_job as HANDLE);
            }
        }
    }
}

/// Detects installed Chrome, Edge, and iXBrowser executables via Settings, Windows Registry,
/// and standard Program Files / LocalAppData installation directories.
pub fn detect_browsers(settings: &Value) -> DetectedBrowsers {
    let custom_chrome = settings
        .get("custom_chrome_path")
        .and_then(|v| v.as_str())
        .unwrap_or("");
    let custom_edge = settings
        .get("custom_edge_path")
        .and_then(|v| v.as_str())
        .unwrap_or("");
    let custom_ix = settings
        .get("custom_ixbrowser_path")
        .and_then(|v| v.as_str())
        .unwrap_or("");

    let local_app = std::env::var("LOCALAPPDATA").unwrap_or_default();
    let prog_files = std::env::var("PROGRAMFILES").unwrap_or_default();
    let prog_x86 = std::env::var("PROGRAMFILES(X86)").unwrap_or_default();
    let roots = [prog_files, prog_x86, local_app];

    let mut chrome_cands = vec![custom_chrome.to_string()];
    let mut edge_cands = vec![custom_edge.to_string()];
    let mut ix_cands = vec![custom_ix.to_string()];

    for root in roots.iter().filter(|r| !r.is_empty()) {
        chrome_cands.push(format!(r"{root}\Google\Chrome\Application\chrome.exe"));
        chrome_cands.push(format!(r"{root}\Google\Chrome Beta\Application\chrome.exe"));
        chrome_cands.push(format!(r"{root}\BraveSoftware\Brave-Browser\Application\brave.exe"));
        chrome_cands.push(format!(r"{root}\Chromium\Application\chrome.exe"));
        edge_cands.push(format!(r"{root}\Microsoft\Edge\Application\msedge.exe"));
        edge_cands.push(format!(r"{root}\Microsoft\EdgeCore\msedge.exe"));
        edge_cands.push(format!(r"{root}\Microsoft\Edge Beta\Application\msedge.exe"));
        ix_cands.push(format!(r"{root}\ixBrowser\ixBrowser.exe"));
        ix_cands.push(format!(r"{root}\Programs\ixBrowser\ixBrowser.exe"));
    }

    if let Some(reg_chrome) = query_app_path("chrome.exe") {
        chrome_cands.push(reg_chrome);
    }
    if let Some(reg_edge) = query_app_path("msedge.exe") {
        edge_cands.push(reg_edge);
    }

    let pick = |list: Vec<String>| -> String {
        list.into_iter()
            .map(|p| p.trim().trim_matches('"').to_string())
            .find(|p| !p.is_empty() && Path::new(p).is_file())
            .unwrap_or_default()
    };

    DetectedBrowsers {
        chrome: pick(chrome_cands),
        edge: pick(edge_cands),
        ixbrowser: pick(ix_cands),
    }
}

pub fn pick_browser_candidates(account: &DecryptedAccount, settings: &Value) -> Result<Vec<PathBuf>, String> {
    let mut out: Vec<PathBuf> = Vec::new();
    let push_unique = |list: &mut Vec<PathBuf>, p: &str| {
        let trimmed = p.trim();
        if !trimmed.is_empty() && Path::new(trimmed).is_file() {
            let pb = PathBuf::from(trimmed);
            if !list.iter().any(|x| x.to_string_lossy().eq_ignore_ascii_case(&pb.to_string_lossy())) {
                list.push(pb);
            }
        }
    };
    if !account.browser_path.trim().is_empty() {
        push_unique(&mut out, &account.browser_path);
    }
    let detected = detect_browsers(settings);
    let pref = account.preferred_browser.trim().to_ascii_lowercase();
    if pref == "edge" {
        push_unique(&mut out, &detected.edge);
        push_unique(&mut out, &detected.chrome);
    } else {
        push_unique(&mut out, &detected.chrome);
        push_unique(&mut out, &detected.edge);
    }
    if out.is_empty() {
        Err("No supported Chromium browser (Google Chrome, Microsoft Edge, or Brave) was found on this PC. Install Chrome or Edge and retry.".to_string())
    } else {
        Ok(out)
    }
}

pub fn pick_browser_executable(account: &DecryptedAccount, settings: &Value) -> Result<PathBuf, String> {
    pick_browser_candidates(account, settings)?
        .into_iter()
        .next()
        .ok_or_else(|| "No supported Chromium browser (Chrome/Edge) was found on this system.".to_string())
}

pub fn allocate_cdp_port() -> Result<u16, String> {
    let listener = TcpListener::bind("127.0.0.1:0")
        .map_err(|e| format!("Failed allocating loopback CDP port: {e}"))?;
    Ok(listener.local_addr().map_err(|e| e.to_string())?.port())
}

#[cfg(windows)]
fn attach_kill_on_close_job(child: &Child) -> Option<isize> {
    use std::os::windows::io::AsRawHandle;
    use windows_sys::Win32::Foundation::{CloseHandle, HANDLE};
    use windows_sys::Win32::System::JobObjects::{
        AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
        SetInformationJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
        JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
    };

    // SAFETY: Creates an anonymous Win32 Job Object and assigns the child process so parent crashes
    // automatically terminate the entire Chromium process tree.
    unsafe {
        let job = CreateJobObjectW(std::ptr::null(), std::ptr::null());
        if job.is_null() {
            return None;
        }
        let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
        info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        let ok_info = SetInformationJobObject(
            job,
            JobObjectExtendedLimitInformation,
            &info as *const _ as *const _,
            std::mem::size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
        );
        let proc_handle = child.as_raw_handle() as HANDLE;
        let ok_assign = if ok_info != 0 {
            AssignProcessToJobObject(job, proc_handle)
        } else {
            0
        };
        if ok_info == 0 || ok_assign == 0 {
            let _ = CloseHandle(job);
            return None;
        }
        Some(job as isize)
    }
}

/// Launches iXBrowser profile via local API (`http://127.0.0.1:53200/api/v2`) or Chromium/Edge
/// with isolated `--user-data-dir`, CDP remote debugging port (`about:blank` first for zero pre-stealth leak),
/// Job Object cleanup, and fail-closed proxy bridging.
pub async fn launch_account_browser(
    account: &DecryptedAccount,
    settings: &Value,
    target_url: Option<&str>,
    headless: bool,
) -> Result<LaunchedBrowser, String> {
    if account.preferred_browser.trim().eq_ignore_ascii_case("ixbrowser") {
        return try_launch_ixbrowser(account, target_url).await.map_err(|e| {
            format!("iXBrowser launch failed for '{}': {e}", account.name)
        });
    }

    let candidates = pick_browser_candidates(account, settings)?;
    let folder_name = if account.profile_dir.trim().is_empty() {
        format!("profile_{}", account.id)
    } else {
        account.profile_dir.trim().to_string()
    };

    let p = Path::new(&folder_name);
    let base_profile_path = if p.is_absolute() {
        p.to_path_buf()
    } else {
        profiles_dir().join(folder_name)
    };

    let mut last_err = String::new();
    // Try primary profile first, then automatic fresh fallback profile + next Chromium browser (Chrome -> Edge)
    // so locked profiles or Chrome glitches never block Facebook automation.
    let mut attempts: Vec<(PathBuf, PathBuf)> = Vec::new();
    for exe in &candidates {
        attempts.push((exe.clone(), base_profile_path.clone()));
    }
    if let Some(first_exe) = candidates.first() {
        let recovery_dir = profiles_dir().join(format!(
            "profile_{}_session",
            account.id.chars().filter(|c| c.is_ascii_alphanumeric() || *c == '_' || *c == '-').collect::<String>()
        ));
        attempts.push((first_exe.clone(), recovery_dir));
    }

    for (attempt_idx, (executable, profile_path)) in attempts.into_iter().enumerate() {
        if let Err(e) = fs::create_dir_all(&profile_path) {
            last_err = format!("Failed creating profile dir: {e}");
            continue;
        }
        // Clear stale Chromium lockfiles before launch.
        for lock_name in ["SingletonLock", "SingletonSocket", "SingletonCookie", "lockfile"] {
            let _ = fs::remove_file(profile_path.join(lock_name));
        }

        let fp = generate_fingerprint(&account.id, false);
        let cdp_port = allocate_cdp_port()?;
        let win_mode = BrowserWindowMode::resolve(settings, headless);
        let low_ram = settings
            .get("low_ram_mode")
            .and_then(|v| v.as_bool())
            .unwrap_or(true);
        let (wx, wy, ww, wh) = next_docked_window_rect(win_mode);

        let mut args = vec![
            format!("--user-data-dir={}", profile_path.display()),
            format!("--remote-debugging-port={cdp_port}"),
            "--remote-debugging-address=127.0.0.1".to_string(),
            "--remote-allow-origins=*".to_string(),
            "--disable-background-networking".to_string(),
            "--proxy-bypass-list=127.0.0.1;localhost;::1".to_string(),
        ];
        args.extend(quiet_chromium_args(&fp));
        args.extend(low_ram_chromium_args(low_ram));

        if win_mode == BrowserWindowMode::Headless {
            args.push("--headless=new".to_string());
        } else {
            args.push(format!("--window-position={wx},{wy}"));
            args.push(format!("--window-size={ww},{wh}"));
        }

        let mut proxy_bridge: Option<LocalProxyBridge> = None;
        if account.proxy_enabled && !account.proxy.trim().is_empty() {
            let parsed = parse_proxy(&account.proxy, &account.proxy_type).ok_or_else(|| {
                format!(
                    "Invalid proxy configuration for '{}' ({}). Refusing direct connection.",
                    account.name, account.proxy_type
                )
            })?;
            if parsed.is_authenticated || parsed.proxy_type == "SOCKS5" {
                let bridge = LocalProxyBridge::start(parsed).await.map_err(|e| {
                    format!(
                        "Proxy tunnel failed for '{}' ({}): {e}. Refusing direct connection.",
                        account.name, account.proxy_type
                    )
                })?;
                args.push(format!("--proxy-server={}", bridge.browser_proxy_arg()));
                proxy_bridge = Some(bridge);
            } else {
                args.push(format!("--proxy-server={}", parsed.server));
            }
        }

        // Default to about:blank so stealth scripts + Client Hints + cookies install BEFORE Facebook ever loads.
        let initial_url = target_url
            .map(str::trim)
            .filter(|u| !u.is_empty())
            .unwrap_or("about:blank");
        args.push(initial_url.to_string());

        let mut cmd = Command::new(&executable);
        cmd.args(&args)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null());

        #[cfg(windows)]
        {
            use std::os::windows::process::CommandExt;
            const CREATE_NO_WINDOW: u32 = 0x0800_0000;
            const CREATE_NEW_PROCESS_GROUP: u32 = 0x0000_0200;
            if win_mode == BrowserWindowMode::Headless {
                cmd.creation_flags(CREATE_NO_WINDOW | CREATE_NEW_PROCESS_GROUP);
            } else {
                cmd.creation_flags(CREATE_NEW_PROCESS_GROUP);
            }
        }

        let child = match cmd.spawn() {
            Ok(c) => c,
            Err(e) => {
                if let Some(b) = proxy_bridge {
                    b.shutdown();
                }
                last_err = format!("Failed launching browser {}: {e}", executable.display());
                continue;
            }
        };
        let child_pid = child.id();
        register_worker_pid(child_pid);

        #[cfg(windows)]
        if win_mode != BrowserWindowMode::Headless {
            dock_browser_window_no_activate(child_pid, wx, wy, ww, wh);
        }

        #[cfg(windows)]
        let job_handle = attach_kill_on_close_job(&child);

        let mut launched = LaunchedBrowser {
            account_id: account.id.clone(),
            cdp_port,
            profile_path,
            executable: executable.clone(),
            browser_version: String::new(),
            ix_profile_id: None,
            child: Some(child),
            proxy_bridge,
            #[cfg(windows)]
            job_handle,
        };

        let wait_secs = if attempt_idx == 0 { 22 } else { 18 };
        match wait_for_cdp_endpoint_checked(cdp_port, Duration::from_secs(wait_secs), launched.child.as_mut()).await {
            Ok(version_info) => {
                launched.browser_version = version_info
                    .get("Browser")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                return Ok(launched);
            }
            Err(err) => {
                close_browser(launched);
                last_err = format!("{} ({err})", executable.file_name().and_then(|s| s.to_str()).unwrap_or("browser"));
            }
        }
    }

    Err(format!(
        "Could not open a Chromium CDP session after automatic Chrome/Edge fallback: {last_err}"
    ))
}

pub async fn wait_for_cdp_endpoint(port: u16, timeout: Duration) -> Result<Value, String> {
    wait_for_cdp_endpoint_checked(port, timeout, None).await
}

async fn wait_for_cdp_endpoint_checked(
    port: u16,
    timeout: Duration,
    mut child: Option<&mut Child>,
) -> Result<Value, String> {
    let client = shared_http_client();
    let url = format!("http://127.0.0.1:{port}/json/version");
    let deadline = tokio::time::Instant::now() + timeout;
    let started = tokio::time::Instant::now();

    loop {
        if let Ok(resp) = client
            .get(&url)
            .timeout(Duration::from_secs(2))
            .send()
            .await
        {
            if resp.status().is_success() {
                if let Ok(val) = resp.json::<Value>().await {
                    return Ok(val);
                }
            }
        }
        // Detect early child termination (e.g. locked profile handed off to a non-CDP browser instance).
        if started.elapsed() > Duration::from_millis(600) {
            if let Some(ref mut ch) = child {
                if let Ok(Some(status)) = ch.try_wait() {
                    // Check one last time in case Chromium spawned a detached broker that bound the port.
                    if let Ok(resp) = client.get(&url).timeout(Duration::from_secs(1)).send().await {
                        if resp.status().is_success() {
                            if let Ok(val) = resp.json::<Value>().await {
                                return Ok(val);
                            }
                        }
                    }
                    return Err(format!(
                        "Browser exited early ({status}) before opening CDP port {port} (profile may be locked)."
                    ));
                }
            }
        }
        if tokio::time::Instant::now() >= deadline {
            return Err(format!("Timed out waiting for Chrome CDP endpoint on port {port}."));
        }
        tokio::time::sleep(Duration::from_millis(140)).await;
    }
}

pub fn close_browser(mut browser: LaunchedBrowser) {
    if let Some(pid) = browser.ix_profile_id.take() {
        if let Ok(handle) = tokio::runtime::Handle::try_current() {
            handle.spawn(async move {
                let _ = close_ixbrowser_profile(pid).await;
            });
        }
    }
    if let Some(mut child) = browser.child.take() {
        unregister_worker_pid(child.id());
        let _ = child.kill();
        let _ = child.wait();
    }
    if let Some(bridge) = browser.proxy_bridge.take() {
        bridge.shutdown();
    }
    // Remaining Drop closes job_handle cleanly.
}

pub async fn close_browser_async(mut browser: LaunchedBrowser) {
    if let Some(pid) = browser.ix_profile_id.take() {
        let _ = close_ixbrowser_profile(pid).await;
    }
    close_browser(browser);
}

#[cfg(windows)]
fn query_app_path(exe_name: &str) -> Option<String> {
    use winreg::enums::{HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE};
    use winreg::RegKey;

    let subkey = format!(r"Software\Microsoft\Windows\CurrentVersion\App Paths\{exe_name}");
    for hive in [HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE] {
        if let Ok(key) = RegKey::predef(hive).open_subkey(&subkey) {
            if let Ok(val) = key.get_value::<String, _>("") {
                let cleaned = val.trim().trim_matches('"').to_string();
                if Path::new(&cleaned).is_file() {
                    return Some(cleaned);
                }
            }
        }
    }
    None
}

#[cfg(not(windows))]
fn query_app_path(_exe_name: &str) -> Option<String> {
    None
}

async fn try_launch_ixbrowser(account: &DecryptedAccount, target_url: Option<&str>) -> Result<LaunchedBrowser, String> {
    let client = shared_http_client();
    let list_resp: Value = client
        .post("http://127.0.0.1:53200/api/v2/profile-list")
        .timeout(Duration::from_secs(3))
        .json(&json!({ "name": account.name, "page": 1, "limit": 50 }))
        .send()
        .await
        .map_err(|e| format!("Local API offline on port 53200: {e}"))?
        .json()
        .await
        .map_err(|e| e.to_string())?;
    if list_resp.get("error").and_then(|e| e.get("code")).and_then(|v| v.as_i64()) != Some(0) {
        let msg = list_resp["error"]["message"].as_str().unwrap_or("profile-list failed");
        return Err(format!("iXBrowser API error: {msg}"));
    }
    let items = list_resp
        .get("data")
        .and_then(|d| d.get("data"))
        .and_then(|a| a.as_array())
        .ok_or_else(|| "No iXBrowser profile array returned".to_string())?;
    let matched = items
        .iter()
        .find(|it| {
            it.get("name")
                .and_then(|n| n.as_str())
                .is_some_and(|n| n.eq_ignore_ascii_case(account.name.trim()))
        })
        .or_else(|| if items.len() == 1 { items.first() } else { None })
        .ok_or_else(|| format!("Matching iXBrowser profile '{}' not found", account.name))?;
    let pid = matched
        .get("profile_id")
        .and_then(|v| v.as_i64())
        .ok_or_else(|| "Missing profile_id in iXBrowser response".to_string())?;
    let url = target_url
        .map(str::trim)
        .filter(|u| !u.is_empty())
        .unwrap_or("about:blank");
    let open_resp: Value = client
        .post("http://127.0.0.1:53200/api/v2/profile-open")
        .timeout(Duration::from_secs(6))
        .json(&json!({
            "profile_id": pid,
            "load_extensions": true,
            "load_profile_info_page": false,
            "cookies_backup": true,
            "args": ["--disable-extension-welcome-page", url],
        }))
        .send()
        .await
        .map_err(|e| e.to_string())?
        .json()
        .await
        .map_err(|e| e.to_string())?;
    if open_resp.get("error").and_then(|e| e.get("code")).and_then(|v| v.as_i64()).is_some_and(|c| c != 0) {
        let msg = open_resp["error"]["message"].as_str().unwrap_or("profile-open rejected");
        return Err(format!("iXBrowser profile-open error: {msg}"));
    }
    let addr = open_resp
        .get("data")
        .and_then(|d| d.get("debugging_address").or_else(|| d.get("debuggingAddress")))
        .and_then(|v| v.as_str())
        .ok_or_else(|| "Missing debugging_address from iXBrowser".to_string())?;
    let port_str = addr.rsplit(':').next().unwrap_or("0");
    let cdp_port: u16 = port_str.parse().map_err(|_| "Invalid iXBrowser debugging port".to_string())?;
    let ver = wait_for_cdp_endpoint(cdp_port, Duration::from_secs(8)).await?;
    Ok(LaunchedBrowser {
        account_id: account.id.clone(),
        cdp_port,
        profile_path: profiles_dir().join(format!("ix_{pid}")),
        executable: PathBuf::from("ixbrowser://local-api"),
        browser_version: ver.get("Browser").and_then(|v| v.as_str()).unwrap_or("").to_string(),
        ix_profile_id: Some(pid),
        child: None,
        proxy_bridge: None,
        #[cfg(windows)]
        job_handle: None,
    })
}

async fn close_ixbrowser_profile(profile_id: i64) -> Result<(), String> {
    shared_http_client()
        .post("http://127.0.0.1:53200/api/v2/profile-close")
        .timeout(Duration::from_secs(3))
        .json(&json!({ "profile_id": profile_id }))
        .send()
        .await
        .map_err(|e| e.to_string())?;
    Ok(())
}

#[allow(dead_code)]
pub type BrowserPool = HashMap<String, LaunchedBrowser>;
