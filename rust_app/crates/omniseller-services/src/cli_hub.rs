use std::collections::{BTreeMap, HashMap};
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::process::Stdio;
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use flate2::read::DeflateDecoder;
use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::Value;
use tokio::io::{AsyncBufReadExt, AsyncWriteExt, BufReader};
use tokio::process::{ChildStdin, Command};
use tokio_util::sync::CancellationToken;

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::db::Database;

fn open_external_url(url: &str) -> Result<(), String> {
    let trimmed = url.trim();
    if !(trimmed.starts_with("https://") || trimmed.starts_with("http://")) {
        return Err("Only http/https links can be opened.".into());
    }
    omniseller_core::security::open_url_in_os(trimmed)
}

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

static PENDING_LOGIN_STDIN: OnceLock<Mutex<HashMap<String, ChildStdin>>> = OnceLock::new();
static ACTIVE_TURNS: OnceLock<Mutex<HashMap<String, CancellationToken>>> = OnceLock::new();
static CLI_MODELS_CACHE: OnceLock<Mutex<HashMap<String, (Instant, Vec<CliModelInfo>)>>> =
    OnceLock::new();
static LEARNED_VARIANT_CAPS: OnceLock<Mutex<HashMap<String, Vec<String>>>> = OnceLock::new();

fn login_stdin_map() -> &'static Mutex<HashMap<String, ChildStdin>> {
    PENDING_LOGIN_STDIN.get_or_init(|| Mutex::new(HashMap::new()))
}

fn active_turns_map() -> &'static Mutex<HashMap<String, CancellationToken>> {
    ACTIVE_TURNS.get_or_init(|| Mutex::new(HashMap::new()))
}

fn models_cache_map() -> &'static Mutex<HashMap<String, (Instant, Vec<CliModelInfo>)>> {
    CLI_MODELS_CACHE.get_or_init(|| Mutex::new(HashMap::new()))
}

fn learned_caps_map() -> &'static Mutex<HashMap<String, Vec<String>>> {
    LEARNED_VARIANT_CAPS.get_or_init(|| Mutex::new(HashMap::new()))
}

/// Registers a per-turn CancellationToken WITHOUT cancelling sibling concurrent swarm agents.
pub fn begin_cancellable_turn_with_id(turn_id: &str) -> CancellationToken {
    let token = CancellationToken::new();
    if let Ok(mut guard) = active_turns_map().lock() {
        // Prune already-cancelled stale entries before inserting
        guard.retain(|_, t| !t.is_cancelled());
        guard.insert(turn_id.to_string(), token.clone());
    }
    token
}

pub fn finish_cancellable_turn(turn_id: &str) {
    if let Ok(mut guard) = active_turns_map().lock() {
        guard.remove(turn_id);
    }
}

/// Backward-compatible single-call helper creating a unique turn token.
pub fn begin_cancellable_turn() -> CancellationToken {
    let id = uuid::Uuid::new_v4().simple().to_string();
    begin_cancellable_turn_with_id(&id)
}

/// Cancels a specific active turn by ID.
pub fn cancel_turn(turn_id: &str) -> bool {
    if let Ok(mut guard) = active_turns_map().lock() {
        if let Some(tok) = guard.remove(turn_id) {
            tok.cancel();
            return true;
        }
    }
    false
}

/// Cancels ALL currently running CLI generation or multi-agent swarm turns immediately (Stop button).
pub fn cancel_active_turn() -> bool {
    if let Ok(mut guard) = active_turns_map().lock() {
        if guard.is_empty() {
            return false;
        }
        for (_, tok) in guard.drain() {
            tok.cancel();
        }
        return true;
    }
    false
}

pub fn clear_cli_models_cache(engine_id: Option<&str>) {
    if let Ok(mut m) = models_cache_map().lock() {
        if let Some(id) = engine_id {
            m.remove(id);
        } else {
            m.clear();
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliSelectionState {
    pub engine_id: String,
    pub model: String,
    pub effort: String,
    #[serde(default)]
    pub model_efforts: HashMap<String, String>,
}

pub fn get_active_cli_selection(db: &Database) -> CliSelectionState {
    let engine_id = active_cli_engine_id(db);
    let model = db
        .get_setting("cli_active_model")
        .ok()
        .flatten()
        .and_then(|v| v.as_str().map(|s| s.trim().to_string()))
        .unwrap_or_default();
    let model_efforts: HashMap<String, String> = db
        .get_setting("cli_model_efforts")
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default();
    let effort = model_efforts
        .get(&model)
        .cloned()
        .or_else(|| {
            db.get_setting("cli_active_effort")
                .ok()
                .flatten()
                .and_then(|v| v.as_str().map(|s| s.trim().to_ascii_lowercase()))
        })
        .unwrap_or_default();
    CliSelectionState {
        engine_id,
        model,
        effort,
        model_efforts,
    }
}

pub fn save_active_cli_selection(
    db: &Database,
    engine_id: Option<&str>,
    model: Option<&str>,
    effort: Option<&str>,
) -> Result<CliSelectionState, String> {
    if let Some(eng) = engine_id.map(str::trim).filter(|s| !s.is_empty()) {
        db.set_setting("cli_active_engine", Value::String(eng.to_ascii_lowercase()))?;
        db.set_setting("local_cli_tool", Value::String(eng.to_ascii_lowercase()))?;
        db.set_setting("local_cli_enabled", Value::Bool(true))?;
        db.set_setting("ai_setup_completed", Value::Bool(true))?;
    }
    let resolved_model = if let Some(m) = model.map(str::trim).filter(|s| !s.is_empty()) {
        db.set_setting("cli_active_model", Value::String(m.to_string()))?;
        m.to_string()
    } else {
        db.get_setting("cli_active_model")
            .ok()
            .flatten()
            .and_then(|v| v.as_str().map(|s| s.trim().to_string()))
            .unwrap_or_default()
    };
    if let Some(eff) = effort.map(str::trim).filter(|s| !s.is_empty()) {
        let lower_eff = eff.to_ascii_lowercase();
        db.set_setting("cli_active_effort", Value::String(lower_eff.clone()))?;
        if !resolved_model.is_empty() {
            let mut map: HashMap<String, String> = db
                .get_setting("cli_model_efforts")
                .ok()
                .flatten()
                .and_then(|v| serde_json::from_value(v).ok())
                .unwrap_or_default();
            map.insert(resolved_model, lower_eff);
            if let Ok(val) = serde_json::to_value(&map) {
                let _ = db.set_setting("cli_model_efforts", val);
            }
        }
    }
    Ok(get_active_cli_selection(db))
}

#[cfg(target_os = "windows")]
struct ScopedWinJobObject {
    handle: windows_sys::Win32::Foundation::HANDLE,
}

#[cfg(target_os = "windows")]
unsafe impl Send for ScopedWinJobObject {}

#[cfg(target_os = "windows")]
impl ScopedWinJobObject {
    fn attach_pid(pid: u32) -> Option<Self> {
        use std::mem::size_of;
        use std::ptr::null;
        use windows_sys::Win32::Foundation::CloseHandle;
        use windows_sys::Win32::System::JobObjects::{
            AssignProcessToJobObject, CreateJobObjectW, JobObjectExtendedLimitInformation,
            SetInformationJobObject, JOBOBJECT_EXTENDED_LIMIT_INFORMATION,
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE,
        };
        use windows_sys::Win32::System::Threading::{
            OpenProcess, PROCESS_SET_QUOTA, PROCESS_TERMINATE,
        };
        unsafe {
            let job = CreateJobObjectW(null(), null());
            if job.is_null() {
                return None;
            }
            let mut info: JOBOBJECT_EXTENDED_LIMIT_INFORMATION = std::mem::zeroed();
            info.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
            let _ = SetInformationJobObject(
                job,
                JobObjectExtendedLimitInformation,
                &info as *const _ as *const _,
                size_of::<JOBOBJECT_EXTENDED_LIMIT_INFORMATION>() as u32,
            );
            let proc_handle = OpenProcess(PROCESS_SET_QUOTA | PROCESS_TERMINATE, 0, pid);
            if !proc_handle.is_null() {
                let _ = AssignProcessToJobObject(job, proc_handle);
                CloseHandle(proc_handle);
            }
            Some(Self { handle: job })
        }
    }
}

#[cfg(target_os = "windows")]
impl Drop for ScopedWinJobObject {
    fn drop(&mut self) {
        unsafe {
            if !self.handle.is_null() {
                windows_sys::Win32::Foundation::CloseHandle(self.handle);
            }
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliEngineStatus {
    pub id: String,
    pub name: String,
    pub tagline: String,
    pub is_default_recommended: bool,
    pub is_active: bool,
    pub installed: bool,
    pub signed_in: bool,
    pub account_label: String,
    pub binary_path: String,
    pub auth_kind: String, // "browser_oauth" | "browser_code" | "api_key"
    pub supports_vision: bool,
    pub needs_node_for_install: bool,
    pub note: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliModelInfo {
    pub id: String,
    pub display_name: String,
    pub provider_group: String,
    pub is_free: bool,
    pub supports_vision: bool,
    pub supported_efforts: Vec<String>,
    pub default_effort: String,
    #[serde(default)]
    pub effort_variant_map: HashMap<String, String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliInstallResult {
    pub ok: bool,
    pub engine_id: String,
    pub binary_path: String,
    pub message: String,
    pub manual_url: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliLoginStartResult {
    pub ok: bool,
    pub engine_id: String,
    pub already_signed_in: bool,
    pub needs_code_input: bool,
    pub auth_url: Option<String>,
    pub device_code: Option<String>,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CliCompletionResponse {
    pub content: String,
    pub thinking_summary: Option<String>,
    pub engine_id: String,
    pub model_used: String,
    pub effort_used: String,
    pub latency_ms: u64,
    pub is_free: bool,
}

pub fn managed_cli_bin_dir() -> PathBuf {
    let dir = user_data_dir().join("bin");
    let _ = fs::create_dir_all(&dir);
    dir
}

/// Applies strict Windows console-suppression flags and closed stdin so zero
/// terminal windows ever flash or hang when MarketDesk invokes a CLI tool.
pub fn configure_silent_command(bin: &Path, args: &[String]) -> Command {
    let ext = bin
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or("")
        .to_ascii_lowercase();

    #[cfg(target_os = "windows")]
    let mut cmd = if ext == "cmd" || ext == "bat" {
        let mut c = Command::new("cmd.exe");
        c.arg("/D").arg("/S").arg("/C").arg(bin);
        for a in args {
            c.arg(a);
        }
        c
    } else {
        let mut c = Command::new(bin);
        for a in args {
            c.arg(a);
        }
        c
    };

    #[cfg(not(target_os = "windows"))]
    let mut cmd = {
        let _ = ext;
        let mut c = Command::new(bin);
        for a in args {
            c.arg(a);
        }
        c
    };

    cmd.stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .env("NO_COLOR", "1")
        .env("FORCE_COLOR", "0")
        .env("TERM", "dumb");

    #[cfg(target_os = "windows")]
    {
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    cmd
}

/// Resolves an installed executable across MarketDesk's managed bin directory,
/// standard user CLI locations (`.local/bin`, WinGet, npm, scoop, bun), and `PATH`.
pub fn resolve_cli_binary(engine_id: &str) -> Option<PathBuf> {
    let bin_names: &[&str] = match engine_id {
        "opencode" => &["opencode.exe", "opencode.cmd", "opencode"],
        "agy" | "antigravity" => &["agy.exe", "agy.cmd", "agy"],
        "claude" => &["claude.exe", "claude.cmd", "claude"],
        "codex" => &["codex.exe", "codex.cmd", "codex"],
        "gemini" => &["gemini.exe", "gemini.cmd", "gemini"],
        "grok" => &["grok.exe", "grok.cmd", "grok"],
        "npm" => &["npm.cmd", "npm.exe", "npm"],
        "winget" => &["winget.exe", "winget"],
        _ => return None,
    };

    let mut search_dirs: Vec<PathBuf> = Vec::new();
    search_dirs.push(managed_cli_bin_dir());

    if let Ok(home) = std::env::var("USERPROFILE").or_else(|_| std::env::var("HOME")) {
        let h = PathBuf::from(&home);
        search_dirs.push(h.join(".local").join("bin"));
        search_dirs.push(h.join(".opencode").join("bin"));
        search_dirs.push(h.join(".bun").join("bin"));
        search_dirs.push(h.join("scoop").join("shims"));
    }
    if let Ok(local_app) = std::env::var("LOCALAPPDATA") {
        let la = PathBuf::from(&local_app);
        search_dirs.push(la.join("Microsoft").join("WinGet").join("Links"));
        search_dirs.push(la.join("Programs").join("Antigravity").join("bin"));
    }
    if let Ok(appdata) = std::env::var("APPDATA") {
        search_dirs.push(PathBuf::from(&appdata).join("npm"));
    }
    if let Ok(path_var) = std::env::var("PATH") {
        for p in std::env::split_paths(&path_var) {
            if !p.as_os_str().is_empty() {
                search_dirs.push(p);
            }
        }
    }

    for dir in search_dirs {
        for name in bin_names {
            let candidate = dir.join(name);
            if candidate.is_file() {
                return Some(candidate);
            }
        }
    }
    None
}

async fn run_silent_output(
    bin: &Path,
    args: &[String],
    extra_env: &[(&str, String)],
    timeout_secs: u64,
) -> Result<(i32, String, String), String> {
    run_silent_output_cancellable(bin, args, extra_env, timeout_secs, None).await
}

pub async fn run_silent_output_cancellable(
    bin: &Path,
    args: &[String],
    extra_env: &[(&str, String)],
    timeout_secs: u64,
    cancel: Option<CancellationToken>,
) -> Result<(i32, String, String), String> {
    let mut cmd = configure_silent_command(bin, args);
    cmd.kill_on_drop(true);
    for (k, v) in extra_env {
        cmd.env(k, v);
    }
    let mut child = cmd
        .spawn()
        .map_err(|e| format!("Failed to start background assistant process: {e}"))?;

    #[cfg(target_os = "windows")]
    let _job_guard = child.id().and_then(ScopedWinJobObject::attach_pid);

    let mut stdout_pipe = child.stdout.take();
    let mut stderr_pipe = child.stderr.take();
    let read_out = tokio::spawn(async move {
        let mut buf = Vec::new();
        if let Some(mut s) = stdout_pipe.take() {
            let _ = tokio::io::AsyncReadExt::read_to_end(&mut s, &mut buf).await;
        }
        buf
    });
    let read_err = tokio::spawn(async move {
        let mut buf = Vec::new();
        if let Some(mut s) = stderr_pipe.take() {
            let _ = tokio::io::AsyncReadExt::read_to_end(&mut s, &mut buf).await;
        }
        buf
    });

    let wait_res = if let Some(tok) = cancel {
        tokio::select! {
            _ = tok.cancelled() => {
                let _ = child.kill().await;
                return Err("Generation stopped.".into());
            }
            res = tokio::time::timeout(Duration::from_secs(timeout_secs), child.wait()) => res,
        }
    } else {
        tokio::time::timeout(Duration::from_secs(timeout_secs), child.wait()).await
    };

    let status = match wait_res {
        Ok(Ok(s)) => s,
        Ok(Err(e)) => {
            let _ = child.kill().await;
            return Err(format!("Assistant engine failed: {e}"));
        }
        Err(_) => {
            let _ = child.kill().await;
            return Err(format!("Assistant engine timed out after {timeout_secs}s."));
        }
    };

    let stdout_bytes = read_out.await.unwrap_or_default();
    let stderr_bytes = read_err.await.unwrap_or_default();
    let code = status.code().unwrap_or(-1);
    let stdout = String::from_utf8_lossy(&stdout_bytes).to_string();
    let stderr = String::from_utf8_lossy(&stderr_bytes).to_string();
    Ok((code, stdout, stderr))
}

/// Strips ANSI terminal escape codes, spinner artifacts, and splits `<think>...</think>`
/// blocks cleanly so user-facing UI never renders raw terminal noise or hidden chain-of-thought.
pub fn normalize_ai_output(raw: &str) -> (String, Option<String>) {
    static ANSI_RE: OnceLock<Regex> = OnceLock::new();
    static THINK_RE: OnceLock<Regex> = OnceLock::new();

    let ansi = ANSI_RE.get_or_init(|| {
        Regex::new(r"\x1B\[[0-9;?]*[ -/]*[@-~]|\x1B\][^\x07]*\x07|\r").expect("valid ansi regex")
    });
    let cleaned = ansi.replace_all(raw, "").to_string();

    let think_re = THINK_RE.get_or_init(|| {
        Regex::new(r"(?is)<(?:think|thinking)>([\s\S]*?)</(?:think|thinking)>")
            .expect("valid think regex")
    });

    let mut thinking_parts: Vec<String> = Vec::new();
    for cap in think_re.captures_iter(&cleaned) {
        if let Some(m) = cap.get(1) {
            let t = m.as_str().trim();
            if !t.is_empty() {
                thinking_parts.push(t.to_string());
            }
        }
    }

    let without_think = think_re.replace_all(&cleaned, "").trim().to_string();
    let collapsed = collapse_blank_lines(&without_think);
    let thinking = if thinking_parts.is_empty() {
        None
    } else {
        Some(thinking_parts.join("\n\n"))
    };
    (collapsed, thinking)
}

fn collapse_blank_lines(input: &str) -> String {
    let mut out = Vec::new();
    let mut blank_run = 0usize;
    for line in input.lines() {
        let trimmed_end = line.trim_end();
        if trimmed_end.is_empty() {
            blank_run += 1;
            if blank_run <= 1 {
                out.push("");
            }
        } else {
            blank_run = 0;
            out.push(trimmed_end);
        }
    }
    out.join("\n").trim().to_string()
}

/// Parses OpenCode v2 `--format json` NDJSON stdout into clean assistant text + reasoning.
pub fn parse_opencode_ndjson(stdout: &str) -> Result<(String, Option<String>, bool), String> {
    let mut text_parts: Vec<String> = Vec::new();
    let mut reasoning_parts: Vec<String> = Vec::new();
    let mut parsed_any_json = false;
    let mut is_zero_cost = false;

    for line in stdout.lines() {
        let t = line.trim();
        if !t.starts_with('{') {
            continue;
        }
        if let Ok(v) = serde_json::from_str::<Value>(t) {
            parsed_any_json = true;
            let ev_type = v["type"].as_str().unwrap_or("");
            if ev_type == "text" {
                if let Some(txt) = v.pointer("/part/text").and_then(|x| x.as_str()) {
                    if !txt.is_empty() {
                        text_parts.push(txt.to_string());
                    }
                }
            } else if ev_type == "reasoning" {
                if let Some(r) = v
                    .pointer("/part/text")
                    .or_else(|| v.pointer("/part/reasoning"))
                    .and_then(|x| x.as_str())
                {
                    if !r.trim().is_empty() {
                        reasoning_parts.push(r.trim().to_string());
                    }
                }
            } else if ev_type == "step_finish" {
                if let Some(cost) = v.pointer("/part/cost").and_then(|x| x.as_f64()) {
                    if cost <= 0.000001 {
                        is_zero_cost = true;
                    }
                }
            } else if ev_type == "error" {
                let err_msg = v
                    .pointer("/error/message")
                    .or_else(|| v.pointer("/message"))
                    .and_then(|x| x.as_str())
                    .unwrap_or("OpenCode returned an error.");
                return Err(err_msg.to_string());
            }
        }
    }

    if !text_parts.is_empty() {
        let (clean, think_inline) = normalize_ai_output(&text_parts.join(""));
        let think = if !reasoning_parts.is_empty() {
            Some(reasoning_parts.join("\n\n"))
        } else {
            think_inline
        };
        return Ok((clean, think, is_zero_cost));
    }

    if !parsed_any_json {
        let (clean, think) = normalize_ai_output(stdout);
        if !clean.is_empty() {
            return Ok((clean, think, false));
        }
    }
    Err("OpenCode did not return a text response. Check that you are signed in.".into())
}

/// Parses JSON output from `agy`, `claude`, `gemini`, or `codex --json`, rejecting structured
/// CLI error envelopes (`{"status":"ERROR","error":"..."}`) so raw JSON NEVER leaks into chat.
pub fn parse_generic_cli_json_checked(stdout: &str) -> Result<(String, Option<String>), String> {
    let trimmed = stdout.trim();
    if let Ok(v) = serde_json::from_str::<Value>(trimmed) {
        let status = v["status"].as_str().unwrap_or("");
        let is_err_obj = status.eq_ignore_ascii_case("error")
            || v["is_error"].as_bool() == Some(true)
            || (v.get("error").is_some()
                && v["response"].as_str().unwrap_or("").trim().is_empty()
                && v["result"].as_str().unwrap_or("").trim().is_empty());
        if is_err_obj {
            let msg = v["error"]
                .as_str()
                .or_else(|| v.pointer("/error/message").and_then(|x| x.as_str()))
                .or_else(|| v["message"].as_str())
                .unwrap_or("CLI engine returned a structured error.");
            return Err(msg.trim().to_string());
        }
    }
    let (txt, think) = parse_generic_cli_json(stdout);
    let t = txt.trim();
    if t.starts_with('{') && t.ends_with('}') {
        if let Ok(v) = serde_json::from_str::<Value>(t) {
            if v["status"].as_str().map(|s| s.eq_ignore_ascii_case("error")).unwrap_or(false)
                || v.get("error").is_some()
            {
                let msg = v["error"]
                    .as_str()
                    .or_else(|| v["message"].as_str())
                    .unwrap_or("CLI engine returned an error.");
                return Err(msg.trim().to_string());
            }
        }
    }
    if t.is_empty() {
        return Err("AI engine returned an empty response.".into());
    }
    Ok((txt, think))
}

/// Parses JSON output from `agy`, `claude`, `gemini`, or `codex --json`.
pub fn parse_generic_cli_json(stdout: &str) -> (String, Option<String>) {
    let trimmed = stdout.trim();
    // Single JSON object response (`agy --output-format json`, `claude --output-format json`, `gemini --output-format json`)
    if let Ok(v) = serde_json::from_str::<Value>(trimmed) {
        for ptr in [
            "/result",
            "/response",
            "/text",
            "/content",
            "/output",
            "/message/content",
            "/candidates/0/content/parts/0/text",
        ] {
            if let Some(s) = v.pointer(ptr).and_then(|x| x.as_str()) {
                if !s.trim().is_empty() {
                    return normalize_ai_output(s);
                }
            }
        }
    }

    // NDJSON event stream (`codex exec --json` or `stream-json`)
    let mut chunks: Vec<String> = Vec::new();
    let mut reasoning: Vec<String> = Vec::new();
    for line in trimmed.lines() {
        let l = line.trim();
        if !l.starts_with('{') {
            continue;
        }
        if let Ok(v) = serde_json::from_str::<Value>(l) {
            if let Some(s) = v
                .pointer("/item/text")
                .or_else(|| v.pointer("/msg/message"))
                .or_else(|| v.pointer("/result"))
                .or_else(|| v.pointer("/text"))
                .and_then(|x| x.as_str())
            {
                let item_type = v.pointer("/item/type").and_then(|x| x.as_str()).unwrap_or("");
                if item_type == "reasoning" {
                    reasoning.push(s.to_string());
                } else if !s.trim().is_empty() {
                    chunks.push(s.to_string());
                }
            }
        }
    }
    if !chunks.is_empty() {
        let (clean, think_inline) = normalize_ai_output(&chunks.join("\n"));
        let think = if !reasoning.is_empty() {
            Some(reasoning.join("\n\n"))
        } else {
            think_inline
        };
        return (clean, think);
    }

    normalize_ai_output(trimmed)
}

/// Checks if a given CLI engine is currently authenticated without popping any terminal.
pub async fn check_cli_auth_status(db: &Database, engine_id: &str) -> (bool, String) {
    let bin = resolve_cli_binary(engine_id);
    let home = std::env::var("USERPROFILE")
        .or_else(|_| std::env::var("HOME"))
        .map(PathBuf::from)
        .ok();

    match engine_id {
        "opencode" => {
            if let Some(b) = bin {
                if let Ok((code, out, _)) =
                    run_silent_output(&b, &["auth".into(), "list".into()], &[], 7).await
                {
                    if code == 0 {
                        let lower = out.to_ascii_lowercase();
                        if lower.contains("opencode") && lower.contains("stored") {
                            return (true, "OpenCode Free Account".into());
                        }
                        if lower.contains("stored") {
                            return (true, "Connected provider".into());
                        }
                    }
                }
            }
            if let Some(ref h) = home {
                if h.join(".local").join("share").join("opencode").join("auth.json").is_file() {
                    return (true, "Saved session".into());
                }
            }
            (false, String::new())
        }
        "agy" => {
            if let Some(b) = bin {
                if let Ok((code, out, err)) =
                    run_silent_output(&b, &["login".into(), "--status".into()], &[], 7).await
                {
                    if code == 0 {
                        let combined = format!("{out} {err}");
                        let email = combined
                            .split_whitespace()
                            .find(|w| w.contains('@'))
                            .map(|w| w.trim_matches(|c: char| !c.is_alphanumeric() && c != '@' && c != '.' && c != '_' && c != '-'))
                            .unwrap_or("Google Account")
                            .to_string();
                        return (true, email);
                    }
                }
            }
            (false, String::new())
        }
        "claude" => {
            if std::env::var("CLAUDE_CODE_OAUTH_TOKEN").map(|v| !v.trim().is_empty()).unwrap_or(false)
                || std::env::var("ANTHROPIC_API_KEY").map(|v| !v.trim().is_empty()).unwrap_or(false)
            {
                return (true, "Connected".into());
            }
            if let Some(ref h) = home {
                if h.join(".claude").join(".credentials.json").is_file() {
                    return (true, "Claude Account".into());
                }
                if let Ok(raw) = fs::read_to_string(h.join(".claude.json")) {
                    if raw.contains("oauthAccount") {
                        return (true, "Claude Account".into());
                    }
                }
            }
            if let Some(b) = bin {
                if let Ok((code, out, _)) =
                    run_silent_output(&b, &["auth".into(), "status".into()], &[], 6).await
                {
                    if code == 0 && !out.to_ascii_lowercase().contains("not logged in") {
                        return (true, "Claude Account".into());
                    }
                }
            }
            (false, String::new())
        }
        "codex" => {
            if let Some(b) = bin {
                if let Ok((code, out, _)) =
                    run_silent_output(&b, &["login".into(), "status".into()], &[], 6).await
                {
                    if code == 0 && !out.to_ascii_lowercase().contains("not logged in") {
                        return (true, "ChatGPT / Codex Account".into());
                    }
                }
            }
            if let Some(ref h) = home {
                if h.join(".codex").join("auth.json").is_file() {
                    return (true, "ChatGPT / Codex Account".into());
                }
            }
            (false, String::new())
        }
        "gemini" => {
            if let Some(ref h) = home {
                if h.join(".gemini").join("oauth_creds.json").is_file()
                    || h.join(".gemini").join("google_accounts.json").is_file()
                {
                    return (true, "Google Account".into());
                }
            }
            if std::env::var("GEMINI_API_KEY").map(|v| !v.trim().is_empty()).unwrap_or(false) {
                return (true, "Google AI".into());
            }
            (false, String::new())
        }
        "grok" => {
            let stored_key = db
                .get_setting("grok_api_key")
                .ok()
                .flatten()
                .and_then(|v| v.as_str().map(|s| s.trim().to_string()))
                .unwrap_or_default();
            if !stored_key.is_empty()
                || std::env::var("XAI_API_KEY").map(|v| !v.trim().is_empty()).unwrap_or(false)
                || std::env::var("GROK_API_KEY").map(|v| !v.trim().is_empty()).unwrap_or(false)
            {
                return (true, "xAI Key Connected".into());
            }
            (false, String::new())
        }
        _ => (false, String::new()),
    }
}

pub fn active_cli_engine_id(db: &Database) -> String {
    db.get_setting("cli_active_engine")
        .ok()
        .flatten()
        .and_then(|v| v.as_str().map(|s| s.trim().to_ascii_lowercase()))
        .filter(|s| matches!(s.as_str(), "opencode" | "agy" | "claude" | "codex" | "gemini" | "grok"))
        .unwrap_or_else(|| "opencode".into())
}

pub async fn detect_all_cli_engines(db: &Database) -> Vec<CliEngineStatus> {
    let active_id = active_cli_engine_id(db);
    let specs = [
        (
            "opencode",
            "OpenCode",
            "Free built-in AI models with zero API keys — recommended for everyone.",
            true,
            "browser_oauth",
            true,
            false,
            "Installs automatically in the background with free models ready.",
        ),
        (
            "agy",
            "Google Antigravity",
            "Sign in with your Google account for Gemini 4 Neon, Carbon, Hydrogen & Claude.",
            false,
            "browser_oauth",
            true,
            false,
            "Includes live model and thinking-level detection.",
        ),
        (
            "claude",
            "Claude Code",
            "Sign in with your Claude Pro/Max account with real reasoning effort.",
            false,
            "browser_code",
            true,
            true,
            "Supports Low, Medium, High, and Max effort on Opus and Sonnet.",
        ),
        (
            "codex",
            "OpenAI Codex",
            "Sign in with your ChatGPT account for GPT-5 and Codex reasoning models.",
            false,
            "browser_oauth",
            false,
            true,
            "Supports Low, Medium, High, and XHigh reasoning effort.",
        ),
        (
            "gemini",
            "Gemini CLI",
            "Sign in with your Google account for Gemini 2.5 and 3 models.",
            false,
            "browser_oauth",
            true,
            true,
            "Thinking depth is managed automatically by Google.",
        ),
        (
            "grok",
            "Grok CLI",
            "Connect xAI Grok models using your personal xAI key.",
            false,
            "api_key",
            false,
            true,
            "Uses an encrypted xAI key (xAI does not offer browser login yet).",
        ),
    ];

    let mut handles = Vec::new();
    for (id, name, tagline, rec, auth_kind, vision, needs_node, note) in specs {
        let bin = resolve_cli_binary(id);
        let installed = bin.is_some();
        let binary_path = bin
            .as_ref()
            .map(|p| p.to_string_lossy().to_string())
            .unwrap_or_default();
        let (signed_in, account_label) = if installed || id == "grok" {
            check_cli_auth_status(db, id).await
        } else {
            (false, String::new())
        };
        handles.push(CliEngineStatus {
            id: id.into(),
            name: name.into(),
            tagline: tagline.into(),
            is_default_recommended: rec,
            is_active: active_id == id,
            installed,
            signed_in,
            account_label,
            binary_path,
            auth_kind: auth_kind.into(),
            supports_vision: vision,
            needs_node_for_install: needs_node,
            note: note.into(),
        });
    }
    handles
}

/// Extracts the first file ending with `target_filename` (e.g. `opencode.exe`) from a ZIP archive
/// in pure Rust (supports Stored method 0 and Deflate method 8) with zero shell calls.
fn extract_file_from_zip(zip_bytes: &[u8], target_filename: &str) -> Result<Vec<u8>, String> {
    let target_lower = target_filename.to_ascii_lowercase();
    let mut pos = 0usize;
    while pos + 30 <= zip_bytes.len() {
        // Local file header signature: 0x04034b50
        if &zip_bytes[pos..pos + 4] != b"PK\x03\x04" {
            break;
        }
        let flags = u16::from_le_bytes([zip_bytes[pos + 6], zip_bytes[pos + 7]]);
        let method = u16::from_le_bytes([zip_bytes[pos + 8], zip_bytes[pos + 9]]);
        let comp_size = u32::from_le_bytes([
            zip_bytes[pos + 18],
            zip_bytes[pos + 19],
            zip_bytes[pos + 20],
            zip_bytes[pos + 21],
        ]) as usize;
        let name_len = u16::from_le_bytes([zip_bytes[pos + 26], zip_bytes[pos + 27]]) as usize;
        let extra_len = u16::from_le_bytes([zip_bytes[pos + 28], zip_bytes[pos + 29]]) as usize;
        let name_start = pos + 30;
        let data_start = name_start + name_len + extra_len;
        if data_start > zip_bytes.len() {
            break;
        }
        let name = String::from_utf8_lossy(&zip_bytes[name_start..name_start + name_len])
            .to_ascii_lowercase();
        let data_end = data_start.saturating_add(comp_size);
        if (flags & 0x0008) == 0 && data_end <= zip_bytes.len() {
            if name == target_lower || name.ends_with(&format!("/{target_lower}")) {
                let slice = &zip_bytes[data_start..data_end];
                return match method {
                    0 => Ok(slice.to_vec()),
                    8 => {
                        let mut dec = DeflateDecoder::new(slice);
                        let mut out = Vec::new();
                        dec.read_to_end(&mut out)
                            .map_err(|e| format!("Failed decompressing archive entry: {e}"))?;
                        Ok(out)
                    }
                    other => Err(format!("Unsupported ZIP compression method: {other}")),
                };
            }
            pos = data_end;
        } else {
            break;
        }
    }

    // Fallback: locate via Central Directory (handles streaming ZIPs with data descriptors, bit 3)
    let eocd_pos = zip_bytes
        .windows(4)
        .rposition(|w| w == b"PK\x05\x06")
        .ok_or_else(|| "Archive missing central directory.".to_string())?;
    if eocd_pos + 22 > zip_bytes.len() {
        return Err("Truncated ZIP footer.".into());
    }
    let cd_offset = u32::from_le_bytes([
        zip_bytes[eocd_pos + 16],
        zip_bytes[eocd_pos + 17],
        zip_bytes[eocd_pos + 18],
        zip_bytes[eocd_pos + 19],
    ]) as usize;
    let cd_size = u32::from_le_bytes([
        zip_bytes[eocd_pos + 12],
        zip_bytes[eocd_pos + 13],
        zip_bytes[eocd_pos + 14],
        zip_bytes[eocd_pos + 15],
    ]) as usize;
    let mut cpos = cd_offset;
    let cd_end = cd_offset.saturating_add(cd_size).min(zip_bytes.len());
    while cpos + 46 <= cd_end && &zip_bytes[cpos..cpos + 4] == b"PK\x01\x02" {
        let method = u16::from_le_bytes([zip_bytes[cpos + 10], zip_bytes[cpos + 11]]);
        let comp_size = u32::from_le_bytes([
            zip_bytes[cpos + 20],
            zip_bytes[cpos + 21],
            zip_bytes[cpos + 22],
            zip_bytes[cpos + 23],
        ]) as usize;
        let name_len = u16::from_le_bytes([zip_bytes[cpos + 28], zip_bytes[cpos + 29]]) as usize;
        let extra_len = u16::from_le_bytes([zip_bytes[cpos + 30], zip_bytes[cpos + 31]]) as usize;
        let comment_len = u16::from_le_bytes([zip_bytes[cpos + 32], zip_bytes[cpos + 33]]) as usize;
        let local_off = u32::from_le_bytes([
            zip_bytes[cpos + 42],
            zip_bytes[cpos + 43],
            zip_bytes[cpos + 44],
            zip_bytes[cpos + 45],
        ]) as usize;
        let name = String::from_utf8_lossy(&zip_bytes[cpos + 46..cpos + 46 + name_len])
            .to_ascii_lowercase();
        if (name == target_lower || name.ends_with(&format!("/{target_lower}")))
            && local_off + 30 <= zip_bytes.len()
        {
            let l_nlen =
                u16::from_le_bytes([zip_bytes[local_off + 26], zip_bytes[local_off + 27]]) as usize;
            let l_elen =
                u16::from_le_bytes([zip_bytes[local_off + 28], zip_bytes[local_off + 29]]) as usize;
            let d_start = local_off + 30 + l_nlen + l_elen;
            let d_end = d_start.saturating_add(comp_size);
            if d_end <= zip_bytes.len() {
                let slice = &zip_bytes[d_start..d_end];
                return match method {
                    0 => Ok(slice.to_vec()),
                    8 => {
                        let mut dec = DeflateDecoder::new(slice);
                        let mut out = Vec::new();
                        dec.read_to_end(&mut out)
                            .map_err(|e| format!("Failed decompressing archive entry: {e}"))?;
                        Ok(out)
                    }
                    other => Err(format!("Unsupported ZIP compression method: {other}")),
                };
            }
        }
        cpos += 46 + name_len + extra_len + comment_len;
    }

    Err(format!("'{target_filename}' was not found inside downloaded package."))
}

/// Silently installs a supported CLI engine in the background without ever flashing a terminal.
pub async fn install_cli_engine(engine_id: &str) -> CliInstallResult {
    if let Some(existing) = resolve_cli_binary(engine_id) {
        return CliInstallResult {
            ok: true,
            engine_id: engine_id.into(),
            binary_path: existing.to_string_lossy().to_string(),
            message: "Already installed and ready.".into(),
            manual_url: None,
        };
    }

    match engine_id {
        "opencode" => {
            // Primary: standalone official Windows x64 zip (zero Node.js required!)
            let client = shared_http_client();
            if let Ok(resp) = client
                .get("https://api.github.com/repos/anomalyco/opencode/releases/latest")
                .header("Accept", "application/vnd.github+json")
                .timeout(Duration::from_secs(20))
                .send()
                .await
            {
                if resp.status().is_success() {
                    if let Ok(json) = resp.json::<Value>().await {
                        let asset_url = json["assets"].as_array().and_then(|assets| {
                            assets.iter().find_map(|a| {
                                let name = a["name"].as_str()?.to_ascii_lowercase();
                                if name.contains("windows")
                                    && (name.contains("x64") || name.contains("amd64"))
                                    && name.ends_with(".zip")
                                    && !name.contains("desktop")
                                {
                                    a["browser_download_url"].as_str().map(|s| s.to_string())
                                } else {
                                    None
                                }
                            })
                        });

                        if let Some(url) = asset_url {
                            if let Ok(zip_resp) = client
                                .get(&url)
                                .timeout(Duration::from_secs(90))
                                .send()
                                .await
                            {
                                if zip_resp.status().is_success() {
                                    if let Ok(bytes) = zip_resp.bytes().await {
                                        if let Ok(exe_bytes) =
                                            extract_file_from_zip(&bytes, "opencode.exe")
                                        {
                                            let dest = managed_cli_bin_dir().join("opencode.exe");
                                            if fs::write(&dest, exe_bytes).is_ok() {
                                                return CliInstallResult {
                                                    ok: true,
                                                    engine_id: "opencode".into(),
                                                    binary_path: dest.to_string_lossy().to_string(),
                                                    message: "OpenCode installed silently and ready to sign in.".into(),
                                                    manual_url: None,
                                                };
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // Secondary fallback: silent npm install if Node.js is available
            if let Some(npm) = resolve_cli_binary("npm") {
                let args = vec!["install".into(), "-g".into(), "@opencode/cli@latest".into()];
                if let Ok((0, _, _)) = run_silent_output(&npm, &args, &[], 120).await {
                    if let Some(bin) = resolve_cli_binary("opencode") {
                        return CliInstallResult {
                            ok: true,
                            engine_id: "opencode".into(),
                            binary_path: bin.to_string_lossy().to_string(),
                            message: "OpenCode installed silently and ready to sign in.".into(),
                            manual_url: None,
                        };
                    }
                }
            }

            CliInstallResult {
                ok: false,
                engine_id: "opencode".into(),
                binary_path: String::new(),
                message: "Could not download OpenCode automatically. Check your internet connection or use the download link.".into(),
                manual_url: Some("https://opencode.ai/download".into()),
            }
        }
        "agy" => {
            if let Some(winget) = resolve_cli_binary("winget") {
                let args = vec![
                    "install".into(),
                    "--id".into(),
                    "Google.Antigravity".into(),
                    "--accept-source-agreements".into(),
                    "--accept-package-agreements".into(),
                    "--silent".into(),
                ];
                if let Ok((0, _, _)) = run_silent_output(&winget, &args, &[], 180).await {
                    if let Some(bin) = resolve_cli_binary("agy") {
                        return CliInstallResult {
                            ok: true,
                            engine_id: "agy".into(),
                            binary_path: bin.to_string_lossy().to_string(),
                            message: "Google Antigravity installed silently.".into(),
                            manual_url: None,
                        };
                    }
                }
            }
            CliInstallResult {
                ok: false,
                engine_id: "agy".into(),
                binary_path: String::new(),
                message: "Download Google Antigravity to connect your Google AI plan.".into(),
                manual_url: Some("https://antigravity.google/download".into()),
            }
        }
        "claude" | "codex" | "gemini" | "grok" => {
            let pkg = match engine_id {
                "claude" => "@anthropic-ai/claude-code",
                "codex" => "@openai/codex",
                "gemini" => "@google/gemini-cli",
                "grok" => "@vibe-kit/grok-cli",
                _ => "",
            };
            let Some(npm) = resolve_cli_binary("npm") else {
                return CliInstallResult {
                    ok: false,
                    engine_id: engine_id.into(),
                    binary_path: String::new(),
                    message: "This optional engine needs Node.js installed on your PC. OpenCode works without Node.js.".into(),
                    manual_url: Some("https://nodejs.org/en/download".into()),
                };
            };
            let args = vec!["install".into(), "-g".into(), pkg.into()];
            match run_silent_output(&npm, &args, &[], 150).await {
                Ok((0, _, _)) => {
                    let bin = resolve_cli_binary(engine_id)
                        .map(|p| p.to_string_lossy().to_string())
                        .unwrap_or_default();
                    CliInstallResult {
                        ok: true,
                        engine_id: engine_id.into(),
                        binary_path: bin,
                        message: "Installed silently in the background.".into(),
                        manual_url: None,
                    }
                }
                Ok((_, _, err)) => CliInstallResult {
                    ok: false,
                    engine_id: engine_id.into(),
                    binary_path: String::new(),
                    message: format!(
                        "Install could not complete: {}",
                        err.lines().last().unwrap_or("check internet access")
                    ),
                    manual_url: None,
                },
                Err(e) => CliInstallResult {
                    ok: false,
                    engine_id: engine_id.into(),
                    binary_path: String::new(),
                    message: e,
                    manual_url: None,
                },
            }
        }
        other => CliInstallResult {
            ok: false,
            engine_id: other.into(),
            binary_path: String::new(),
            message: format!("Unknown engine '{other}'."),
            manual_url: None,
        },
    }
}

fn extract_url_and_code(text: &str) -> (Option<String>, Option<String>) {
    static URL_RE: OnceLock<Regex> = OnceLock::new();
    static CODE_RE: OnceLock<Regex> = OnceLock::new();
    let url_re = URL_RE.get_or_init(|| Regex::new(r#"https://[^\s"'<>]+"#).expect("url regex"));
    let code_re = CODE_RE.get_or_init(|| {
        Regex::new(r"\b([A-Z0-9]{4}-[A-Z0-9]{4})\b").expect("device code regex")
    });
    let (clean, _) = normalize_ai_output(text);
    let url = url_re.find(&clean).map(|m| m.as_str().to_string());
    let code = code_re
        .captures(&clean)
        .and_then(|c| c.get(1))
        .map(|m| m.as_str().to_string());
    (url, code)
}

/// Starts a 100% silent background browser sign-in flow for the selected CLI engine
/// without flashing any terminal window.
pub async fn start_cli_login(db: &Database, engine_id: &str) -> CliLoginStartResult {
    let (already, label) = check_cli_auth_status(db, engine_id).await;
    if already {
        let _ = db.set_setting("cli_active_engine", Value::String(engine_id.into()));
        let _ = db.set_setting("local_cli_enabled", Value::Bool(true));
        return CliLoginStartResult {
            ok: true,
            engine_id: engine_id.into(),
            already_signed_in: true,
            needs_code_input: false,
            auth_url: None,
            device_code: None,
            message: format!("Already signed in ({label})."),
        };
    }

    if engine_id == "grok" {
        return CliLoginStartResult {
            ok: true,
            engine_id: "grok".into(),
            already_signed_in: false,
            needs_code_input: true,
            auth_url: Some("https://console.x.ai".into()),
            device_code: None,
            message: "Paste your xAI API key below to connect Grok.".into(),
        };
    }

    // Ensure installed first (especially OpenCode 1-click flow)
    let bin = match resolve_cli_binary(engine_id) {
        Some(b) => b,
        None => {
            let inst = install_cli_engine(engine_id).await;
            if !inst.ok {
                return CliLoginStartResult {
                    ok: false,
                    engine_id: engine_id.into(),
                    already_signed_in: false,
                    needs_code_input: false,
                    auth_url: inst.manual_url,
                    device_code: None,
                    message: inst.message,
                };
            }
            match resolve_cli_binary(engine_id) {
                Some(b) => b,
                None => {
                    return CliLoginStartResult {
                        ok: false,
                        engine_id: engine_id.into(),
                        already_signed_in: false,
                        needs_code_input: false,
                        auth_url: None,
                        device_code: None,
                        message: "Engine installed, please click Sign in once more.".into(),
                    };
                }
            }
        }
    };

    let (args, needs_stdin_code): (Vec<String>, bool) = match engine_id {
        "opencode" => (vec!["auth".into(), "login".into(), "opencode".into()], false),
        "agy" => (vec!["login".into()], false),
        "codex" => (vec!["login".into()], false),
        "claude" => (vec!["auth".into(), "login".into()], true),
        "gemini" => (vec!["-p".into(), "hi".into()], false),
        _ => {
            return CliLoginStartResult {
                ok: false,
                engine_id: engine_id.into(),
                already_signed_in: false,
                needs_code_input: false,
                auth_url: None,
                device_code: None,
                message: "Unsupported engine.".into(),
            }
        }
    };

    let mut cmd = configure_silent_command(&bin, &args);
    cmd.stdin(Stdio::piped());
    let mut child = match cmd.spawn() {
        Ok(c) => c,
        Err(e) => {
            return CliLoginStartResult {
                ok: false,
                engine_id: engine_id.into(),
                already_signed_in: false,
                needs_code_input: false,
                auth_url: None,
                device_code: None,
                message: format!("Could not start sign-in: {e}"),
            };
        }
    };

    let stdin_opt = child.stdin.take();
    let stdout_opt = child.stdout.take();
    let stderr_opt = child.stderr.take();

    // Collect initial lines for up to 3.5 seconds to capture any OAuth URL or device code
    let (tx, mut rx) = tokio::sync::mpsc::unbounded_channel::<String>();
    if let Some(out) = stdout_opt {
        let tx1 = tx.clone();
        tokio::spawn(async move {
            let mut lines = BufReader::new(out).lines();
            while let Ok(Some(l)) = lines.next_line().await {
                let _ = tx1.send(l);
            }
        });
    }
    if let Some(err) = stderr_opt {
        let tx2 = tx.clone();
        tokio::spawn(async move {
            let mut lines = BufReader::new(err).lines();
            while let Ok(Some(l)) = lines.next_line().await {
                let _ = tx2.send(l);
            }
        });
    }
    drop(tx);

    let mut collected = String::new();
    let deadline = Instant::now() + Duration::from_millis(3500);
    while Instant::now() < deadline {
        let rem = deadline.saturating_duration_since(Instant::now());
        match tokio::time::timeout(rem, rx.recv()).await {
            Ok(Some(line)) => {
                collected.push_str(&line);
                collected.push('\n');
                let (u, _) = extract_url_and_code(&collected);
                if u.is_some() {
                    break;
                }
            }
            _ => break,
        }
    }

    let (auth_url, device_code) = extract_url_and_code(&collected);
    if let Some(ref url) = auth_url {
        let _ = open_external_url(url);
    }

    if needs_stdin_code {
        if let Some(sin) = stdin_opt {
            if let Ok(mut guard) = login_stdin_map().lock() {
                guard.insert(engine_id.to_string(), sin);
            }
        }
    }

    // Keep child alive cleanly in background until login completes or 3-minute timeout expires
    let eid_bg = engine_id.to_string();
    tokio::spawn(async move {
        let _ = tokio::time::timeout(Duration::from_secs(180), child.wait()).await;
        let _ = child.kill().await;
        if let Ok(mut guard) = login_stdin_map().lock() {
            guard.remove(&eid_bg);
        }
    });

    CliLoginStartResult {
        ok: true,
        engine_id: engine_id.into(),
        already_signed_in: false,
        needs_code_input: needs_stdin_code,
        auth_url,
        device_code,
        message: if needs_stdin_code {
            "Finish signing in inside your browser, then paste the verification code below.".into()
        } else {
            "Finish signing in inside your browser — MarketDesk will connect automatically.".into()
        },
    }
}

pub async fn submit_cli_login_code(
    db: &Database,
    engine_id: &str,
    code_or_key: &str,
) -> Result<String, String> {
    let trimmed = code_or_key.trim();
    if trimmed.is_empty() {
        return Err("Please enter the code or key first.".into());
    }

    if engine_id == "grok" {
        db.set_setting("grok_api_key", Value::String(trimmed.to_string()))?;
        db.set_setting("cli_active_engine", Value::String("grok".into()))?;
        db.set_setting("local_cli_enabled", Value::Bool(true))?;
        return Ok("Grok connected securely.".into());
    }

    let stdin_opt = login_stdin_map()
        .lock()
        .ok()
        .and_then(|mut m| m.remove(engine_id));
    if let Some(mut sin) = stdin_opt {
        sin.write_all(format!("{trimmed}\n").as_bytes())
            .await
            .map_err(|e| format!("Could not submit verification code: {e}"))?;
        let _ = sin.flush().await;
        tokio::time::sleep(Duration::from_millis(1200)).await;
        let (signed_in, label) = check_cli_auth_status(db, engine_id).await;
        if signed_in {
            let _ = db.set_setting("cli_active_engine", Value::String(engine_id.into()));
            let _ = db.set_setting("local_cli_enabled", Value::Bool(true));
            return Ok(format!("Signed in ({label})."));
        }
        return Ok("Code submitted — checking connection...".into());
    }
    Err("No active sign-in session waiting for a code. Click Sign in again.".into())
}

fn format_pretty_model_name(raw_id: &str) -> String {
    let tail = raw_id.split('/').next_back().unwrap_or(raw_id);
    let cleaned = tail.trim_end_matches("-free");
    cleaned
        .split(['-', '_'])
        .filter(|p| !p.is_empty())
        .map(|part| {
            let lower = part.to_ascii_lowercase();
            match lower.as_str() {
                "gpt" => "GPT".to_string(),
                "vl" => "Vision".to_string(),
                "ai" => "AI".to_string(),
                "xl" => "XL".to_string(),
                "pro" => "Pro".to_string(),
                "flash" => "Flash".to_string(),
                "mini" => "Mini".to_string(),
                "nano" => "Nano".to_string(),
                _ => {
                    let mut ch = part.chars();
                    match ch.next() {
                        Some(first) => format!("{}{}", first.to_ascii_uppercase(), ch.as_str()),
                        None => String::new(),
                    }
                }
            }
        })
        .collect::<Vec<_>>()
        .join(" ")
}

pub fn infer_opencode_real_efforts(model_id: &str) -> (Vec<String>, String) {
    let lower = model_id.to_ascii_lowercase();
    if let Ok(map) = learned_caps_map().lock() {
        if let Some(cached) = map.get(&lower) {
            let def = if cached.iter().any(|e| e == "medium") {
                "medium".into()
            } else {
                cached.first().cloned().unwrap_or_else(|| "auto".into())
            };
            return (cached.clone(), def);
        }
    }
    // Fast non-reasoning / lite / haiku / nano models do not use manual reasoning variants
    if lower.contains("haiku")
        || lower.contains("nano")
        || lower.contains("flash-lite")
        || lower.contains("lightning")
        || lower.contains("embed")
    {
        return (Vec::new(), "auto".into());
    }
    // Empirically verified: big-pickle supports low/medium/high (default: highest available = high)
    if lower.contains("big-pickle") {
        return (
            vec!["low".into(), "medium".into(), "high".into()],
            "high".into(),
        );
    }
    // Full-depth reasoning models (DeepSeek V4.1 Flash, Savant, Flint, Mimo, Muse, Nemotron Super,
    // Claude Opus/Sonnet, GPT-5/6/Codex, Gemini 3/4, o3/o4) support up to XHigh & Max (default: max!)
    if lower.contains("deepseek")
        || lower.contains("savant")
        || lower.contains("flint")
        || lower.contains("mimo")
        || lower.contains("hy4")
        || lower.contains("muse")
        || lower.contains("tidepool")
        || lower.contains("iceman")
        || lower.contains("nemotron")
        || lower.contains("opus")
        || lower.contains("sonnet")
        || lower.contains("claude")
        || lower.contains("neon")
        || lower.contains("carbon")
        || lower.contains("hydrogen")
        || lower.contains("gpt-5")
        || lower.contains("gpt-6")
        || lower.contains("codex")
        || lower.contains("o3")
        || lower.contains("o4")
        || lower.contains("gemini-3")
        || lower.contains("gemini-2.5-pro")
    {
        return (
            vec![
                "low".into(),
                "medium".into(),
                "high".into(),
                "xhigh".into(),
                "max".into(),
            ],
            "max".into(),
        );
    }
    (Vec::new(), "auto".into())
}

fn step_down_effort_chain(requested: Option<&str>) -> Vec<Option<String>> {
    let ladder = ["max", "xhigh", "high", "medium", "low"];
    let req = requested
        .map(|s| s.trim().to_ascii_lowercase())
        .filter(|s| !s.is_empty() && s != "auto" && s != "standard");
    match req {
        Some(r) => {
            if let Some(pos) = ladder.iter().position(|&x| x == r) {
                let mut chain: Vec<Option<String>> = ladder[pos..]
                    .iter()
                    .map(|s| Some((*s).to_string()))
                    .collect();
                chain.push(None);
                chain
            } else {
                vec![Some(r), None]
            }
        }
        None => vec![None],
    }
}

fn record_learned_effort_cap(model_id: &str, rejected_effort: &str) {
    let lower = model_id.to_ascii_lowercase();
    let allowed: Vec<String> = match rejected_effort {
        "max" => vec!["low".into(), "medium".into(), "high".into(), "xhigh".into()],
        "xhigh" => vec!["low".into(), "medium".into(), "high".into()],
        "high" => vec!["low".into(), "medium".into()],
        "medium" => vec!["low".into()],
        _ => Vec::new(),
    };
    if let Ok(mut map) = learned_caps_map().lock() {
        map.insert(lower, allowed);
    }
}

/// Parses live tab-separated `agy models` output into grouped models with exact real effort maps.
pub fn parse_agy_models_output(stdout: &str) -> Vec<CliModelInfo> {
    let mut grouped: BTreeMap<String, CliModelInfo> = BTreeMap::new();
    let effort_order = ["low", "medium", "high", "xhigh", "max"];

    for line in stdout.lines() {
        let trimmed = line.trim();
        if trimmed.is_empty() || trimmed.starts_with("Fetching") {
            continue;
        }
        let mut parts = trimmed.split('\t');
        let Some(raw_id) = parts.next().map(str::trim).filter(|s| !s.is_empty()) else {
            continue;
        };
        let raw_label = parts.next().map(str::trim).unwrap_or(raw_id);

        let mut base_id = raw_id.to_string();
        let mut detected_effort: Option<String> = None;
        for eff in effort_order {
            let suffix = format!("-{eff}");
            if raw_id.ends_with(&suffix) {
                base_id = raw_id[..raw_id.len() - suffix.len()].to_string();
                detected_effort = Some(eff.to_string());
                break;
            }
        }

        let clean_label = raw_label
            .split(" (")
            .next()
            .unwrap_or(raw_label)
            .trim()
            .to_string();

        let entry = grouped.entry(base_id.clone()).or_insert_with(|| CliModelInfo {
            id: raw_id.to_string(),
            display_name: clean_label,
            provider_group: if base_id.starts_with("claude") {
                "Claude (via Antigravity)".into()
            } else {
                "Google Antigravity".into()
            },
            is_free: base_id.contains("hydrogen"),
            supports_vision: true,
            supported_efforts: Vec::new(),
            default_effort: "auto".into(),
            effort_variant_map: HashMap::new(),
        });

        if let Some(eff) = detected_effort {
            entry.effort_variant_map.insert(eff.clone(), raw_id.to_string());
            if !entry.supported_efforts.contains(&eff) {
                entry.supported_efforts.push(eff);
            }
        }
    }

    let mut out: Vec<CliModelInfo> = grouped.into_values().collect();
    for m in &mut out {
        m.supported_efforts.sort_by_key(|e| {
            effort_order
                .iter()
                .position(|x| x == e)
                .unwrap_or(99)
        });
        // Always default to the HIGHEST available thinking level for each model!
        if let Some(highest) = m.supported_efforts.last().cloned() {
            m.default_effort = highest.clone();
            if let Some(vid) = m.effort_variant_map.get(&highest) {
                m.id = vid.clone();
            }
        }
    }
    out
}

/// Discovers live available models and their REAL supported effort/thinking levels (with 5-min TTL cache).
pub async fn discover_cli_models(db: &Database, engine_id: &str) -> Vec<CliModelInfo> {
    if let Ok(cache) = models_cache_map().lock() {
        if let Some((ts, list)) = cache.get(engine_id) {
            if ts.elapsed() < Duration::from_secs(300) && !list.is_empty() {
                return list.clone();
            }
        }
    }
    let fresh = discover_cli_models_uncached(db, engine_id).await;
    if !fresh.is_empty() {
        if let Ok(mut cache) = models_cache_map().lock() {
            cache.insert(engine_id.to_string(), (Instant::now(), fresh.clone()));
        }
    }
    fresh
}

async fn discover_cli_models_uncached(_db: &Database, engine_id: &str) -> Vec<CliModelInfo> {
    match engine_id {
        "opencode" => {
            if let Some(bin) = resolve_cli_binary("opencode") {
                if let Ok((0, out, _)) =
                    run_silent_output(&bin, &["models".into()], &[], 12).await
                {
                    let mut free_models = Vec::new();
                    let mut other_models = Vec::new();
                    for line in out.lines() {
                        let id = line.trim();
                        if !id.contains('/') || id.contains(' ') {
                            continue;
                        }
                        let provider = id.split('/').next().unwrap_or("opencode");
                        let lower = id.to_ascii_lowercase();
                        let is_free = provider == "opencode"
                            && (lower.ends_with("-free") || lower == "opencode/big-pickle");
                        let supports_vision = lower.contains("-vl")
                            || lower.contains("vision")
                            || lower.contains("gemini")
                            || lower.contains("claude")
                            || lower.contains("gpt-5")
                            || lower.contains("gpt-6")
                            || lower.contains("gpt-4o");
                        let (supported_efforts, default_effort) = infer_opencode_real_efforts(id);
                        let item = CliModelInfo {
                            id: id.to_string(),
                            display_name: format_pretty_model_name(id),
                            provider_group: if is_free {
                                "Free Built-In".into()
                            } else {
                                format_pretty_model_name(provider)
                            },
                            is_free,
                            supports_vision,
                            supported_efforts,
                            default_effort,
                            effort_variant_map: HashMap::new(),
                        };
                        if is_free {
                            free_models.push(item);
                        } else if other_models.len() < 45 {
                            other_models.push(item);
                        }
                    }
                    free_models.extend(other_models);
                    if !free_models.is_empty() {
                        return free_models;
                    }
                }
            }
            // Offline curated fallback matching OpenCode's real free catalog
            vec![
                CliModelInfo {
                    id: "opencode/deepseek-v4.1-flash-free".into(),
                    display_name: "DeepSeek V4.1 Flash".into(),
                    provider_group: "Free Built-In".into(),
                    is_free: true,
                    supports_vision: false,
                    supported_efforts: vec![
                        "low".into(),
                        "medium".into(),
                        "high".into(),
                        "xhigh".into(),
                        "max".into(),
                    ],
                    default_effort: "max".into(),
                    effort_variant_map: HashMap::new(),
                },
                CliModelInfo {
                    id: "opencode/nemotron-3.5-super-vl-free".into(),
                    display_name: "Nemotron 3.5 Super Vision".into(),
                    provider_group: "Free Built-In".into(),
                    is_free: true,
                    supports_vision: true,
                    supported_efforts: vec![
                        "low".into(),
                        "medium".into(),
                        "high".into(),
                        "xhigh".into(),
                        "max".into(),
                    ],
                    default_effort: "max".into(),
                    effort_variant_map: HashMap::new(),
                },
                CliModelInfo {
                    id: "opencode/big-pickle".into(),
                    display_name: "Big Pickle".into(),
                    provider_group: "Free Built-In".into(),
                    is_free: true,
                    supports_vision: false,
                    supported_efforts: vec!["low".into(), "medium".into(), "high".into()],
                    default_effort: "high".into(),
                    effort_variant_map: HashMap::new(),
                },
            ]
        }
        "agy" => {
            if let Some(bin) = resolve_cli_binary("agy") {
                if let Ok((0, out, _)) =
                    run_silent_output(&bin, &["models".into()], &[], 12).await
                {
                    let parsed = parse_agy_models_output(&out);
                    if !parsed.is_empty() {
                        return parsed;
                    }
                }
            }
            vec![
                CliModelInfo {
                    id: "gemini-4-hydrogen-xhigh".into(),
                    display_name: "Gemini 4 Hydrogen".into(),
                    provider_group: "Google Antigravity".into(),
                    is_free: true,
                    supports_vision: true,
                    supported_efforts: vec!["low".into(), "medium".into(), "high".into(), "xhigh".into()],
                    default_effort: "xhigh".into(),
                    effort_variant_map: HashMap::from([
                        ("low".into(), "gemini-4-hydrogen-low".into()),
                        ("medium".into(), "gemini-4-hydrogen-medium".into()),
                        ("high".into(), "gemini-4-hydrogen-high".into()),
                        ("xhigh".into(), "gemini-4-hydrogen-xhigh".into()),
                    ]),
                },
                CliModelInfo {
                    id: "gemini-4-neon-xhigh".into(),
                    display_name: "Gemini 4 Neon".into(),
                    provider_group: "Google Antigravity".into(),
                    is_free: false,
                    supports_vision: true,
                    supported_efforts: vec!["low".into(), "medium".into(), "high".into(), "xhigh".into()],
                    default_effort: "xhigh".into(),
                    effort_variant_map: HashMap::from([
                        ("low".into(), "gemini-4-neon-low".into()),
                        ("medium".into(), "gemini-4-neon-medium".into()),
                        ("high".into(), "gemini-4-neon-high".into()),
                        ("xhigh".into(), "gemini-4-neon-xhigh".into()),
                    ]),
                },
            ]
        }
        "claude" => vec![
            CliModelInfo {
                id: "claude-sonnet-4-6".into(),
                display_name: "Claude Sonnet 4.6".into(),
                provider_group: "Anthropic".into(),
                is_free: false,
                supports_vision: true,
                supported_efforts: vec!["low".into(), "medium".into(), "high".into(), "max".into()],
                default_effort: "max".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "claude-opus-4-6".into(),
                display_name: "Claude Opus 4.6".into(),
                provider_group: "Anthropic".into(),
                is_free: false,
                supports_vision: true,
                supported_efforts: vec!["low".into(), "medium".into(), "high".into(), "max".into()],
                default_effort: "max".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "claude-haiku-4-5".into(),
                display_name: "Claude Haiku 4.5 (Fast)".into(),
                provider_group: "Anthropic".into(),
                is_free: false,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
        ],
        "codex" => vec![
            CliModelInfo {
                id: "gpt-5.3-codex".into(),
                display_name: "GPT-5.3 Codex".into(),
                provider_group: "OpenAI Codex".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: vec!["low".into(), "medium".into(), "high".into(), "xhigh".into()],
                default_effort: "xhigh".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "gpt-5".into(),
                display_name: "GPT-5".into(),
                provider_group: "OpenAI Codex".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: vec!["low".into(), "medium".into(), "high".into()],
                default_effort: "high".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "o4-mini".into(),
                display_name: "o4 Mini (Fast)".into(),
                provider_group: "OpenAI Codex".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: vec!["low".into(), "medium".into(), "high".into()],
                default_effort: "high".into(),
                effort_variant_map: HashMap::new(),
            },
        ],
        "gemini" => vec![
            CliModelInfo {
                id: "auto".into(),
                display_name: "Gemini Auto".into(),
                provider_group: "Google Gemini".into(),
                is_free: true,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "gemini-2.5-flash".into(),
                display_name: "Gemini 2.5 Flash".into(),
                provider_group: "Google Gemini".into(),
                is_free: true,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "gemini-2.5-pro".into(),
                display_name: "Gemini 2.5 Pro".into(),
                provider_group: "Google Gemini".into(),
                is_free: true,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "gemini-3-flash-preview".into(),
                display_name: "Gemini 3 Flash".into(),
                provider_group: "Google Gemini".into(),
                is_free: true,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "gemini-3-pro-preview".into(),
                display_name: "Gemini 3 Pro".into(),
                provider_group: "Google Gemini".into(),
                is_free: true,
                supports_vision: true,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
        ],
        "grok" => vec![
            CliModelInfo {
                id: "grok-4".into(),
                display_name: "Grok 4".into(),
                provider_group: "xAI".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "grok-code-fast-1".into(),
                display_name: "Grok Fast".into(),
                provider_group: "xAI".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: Vec::new(),
                default_effort: "auto".into(),
                effort_variant_map: HashMap::new(),
            },
            CliModelInfo {
                id: "grok-3-mini".into(),
                display_name: "Grok 3 Mini (Reasoning)".into(),
                provider_group: "xAI".into(),
                is_free: false,
                supports_vision: false,
                supported_efforts: vec!["low".into(), "high".into()],
                default_effort: "high".into(),
                effort_variant_map: HashMap::new(),
            },
        ],
        _ => Vec::new(),
    }
}

/// Builds exact, verified headless arguments for each CLI engine using ONLY real effort flags.
pub fn build_cli_invocation_args(
    engine_id: &str,
    model: Option<&str>,
    effort: Option<&str>,
    combined_prompt: &str,
    attach_file: Option<&str>,
) -> (Vec<String>, String, String) {
    let eff_norm = effort
        .map(|s| s.trim().to_ascii_lowercase())
        .filter(|s| !s.is_empty() && s != "auto" && s != "standard");

    match engine_id {
        "opencode" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("opencode/big-pickle");
            let (real_efforts, _) = infer_opencode_real_efforts(base_model);
            let effective_effort = eff_norm
                .filter(|e| real_efforts.contains(e))
                .unwrap_or_default();
            let model_arg = if !effective_effort.is_empty() && !base_model.contains('#') {
                format!("{base_model}#{effective_effort}")
            } else {
                base_model.to_string()
            };
            let mut args = vec![
                "run".into(),
                "--standalone".into(),
                "--archived".into(),
                "--format".into(),
                "json".into(),
                "--model".into(),
                model_arg.clone(),
            ];
            if !effective_effort.is_empty() {
                args.push("--thinking".into());
            }
            if let Some(f) = attach_file.filter(|p| !p.trim().is_empty()) {
                args.push("--file".into());
                args.push(f.to_string());
            }
            args.push(combined_prompt.to_string());
            (
                args,
                base_model.to_string(),
                if effective_effort.is_empty() {
                    "auto".into()
                } else {
                    effective_effort
                },
            )
        }
        "agy" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("gemini-4-hydrogen-xhigh");
            // `agy` tiered models (e.g. `gemini-4-hydrogen-medium`) ALREADY embed the effort tier
            // in the model ID — passing `--effort` alongside a tiered ID causes an `agy` conflict!
            // Swap the tier suffix cleanly instead and NEVER pass conflicting `--effort`.
            let tiers = ["low", "medium", "high", "xhigh", "max"];
            let mut stripped_stem: Option<(&str, &str)> = None;
            for t in tiers {
                let suf = format!("-{t}");
                if let Some(stem) = base_model.strip_suffix(&suf) {
                    stripped_stem = Some((stem, t));
                    break;
                }
            }

            let (resolved_model, used_eff, pass_effort_flag) =
                if let Some((stem, existing_tier)) = stripped_stem {
                    let chosen_tier = eff_norm
                        .as_deref()
                        .filter(|e| tiers.contains(e))
                        .unwrap_or(existing_tier);
                    // Antigravity tiered IDs top out at xhigh when max isn't listed; keep exact swap
                    let target_tier = if chosen_tier == "max" && stem.starts_with("gemini-") {
                        "xhigh"
                    } else {
                        chosen_tier
                    };
                    (
                        format!("{stem}-{target_tier}"),
                        target_tier.to_string(),
                        false,
                    )
                } else if let Some(ref e) = eff_norm {
                    if tiers.contains(&e.as_str()) {
                        (base_model.to_string(), e.clone(), true)
                    } else {
                        (base_model.to_string(), "auto".into(), false)
                    }
                } else {
                    (base_model.to_string(), "auto".into(), false)
                };

            let mut args = vec![
                "-p".into(),
                combined_prompt.to_string(),
                "--model".into(),
                resolved_model.clone(),
                "--output-format".into(),
                "json".into(),
                "--dangerously-skip-permissions".into(),
            ];
            if pass_effort_flag {
                args.push("--effort".into());
                args.push(used_eff.clone());
            }
            (args, resolved_model, used_eff)
        }
        "claude" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("claude-sonnet-4-6");
            let mut args = vec![
                "-p".into(),
                combined_prompt.to_string(),
                "--model".into(),
                base_model.to_string(),
                "--output-format".into(),
                "json".into(),
                "--permission-mode".into(),
                "dontAsk".into(),
            ];
            let is_haiku = base_model.to_ascii_lowercase().contains("haiku");
            let used_eff = if !is_haiku {
                if let Some(ref e) = eff_norm {
                    if matches!(e.as_str(), "low" | "medium" | "high" | "max") {
                        args.push("--effort".into());
                        args.push(e.clone());
                        e.clone()
                    } else {
                        "auto".into()
                    }
                } else {
                    "auto".into()
                }
            } else {
                "auto".into()
            };
            (args, base_model.to_string(), used_eff)
        }
        "codex" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("gpt-5.3-codex");
            let mut args = vec![
                "exec".into(),
                "--model".into(),
                base_model.to_string(),
                "--json".into(),
            ];
            let used_eff = if let Some(ref e) = eff_norm {
                if matches!(e.as_str(), "low" | "medium" | "high" | "xhigh") {
                    args.push("-c".into());
                    args.push(format!("model_reasoning_effort=\"{e}\""));
                    e.clone()
                } else {
                    "auto".into()
                }
            } else {
                "auto".into()
            };
            args.push(combined_prompt.to_string());
            (args, base_model.to_string(), used_eff)
        }
        "gemini" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("auto");
            let mut args = vec![
                "-p".into(),
                combined_prompt.to_string(),
                "--output-format".into(),
                "json".into(),
            ];
            if base_model != "auto" {
                args.push("--model".into());
                args.push(base_model.to_string());
            }
            (args, base_model.to_string(), "auto".into())
        }
        "grok" => {
            let base_model = model
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("grok-4");
            let args = vec![
                "-p".into(),
                combined_prompt.to_string(),
                "--model".into(),
                base_model.to_string(),
            ];
            let used_eff = if base_model.to_ascii_lowercase().contains("mini") {
                eff_norm
                    .filter(|e| e == "low" || e == "high")
                    .unwrap_or_else(|| "low".into())
            } else {
                "auto".into()
            };
            (args, base_model.to_string(), used_eff)
        }
        _ => (vec![combined_prompt.to_string()], String::new(), "auto".into()),
    }
}

/// Runs a headless prompt against the chosen CLI engine silently (zero terminal flash)
/// with automatic variant step-down (`max -> xhigh -> high -> medium -> auto`) and
/// instant CancellationToken + Win32 Job Object kill support.
pub async fn invoke_cli_completion(
    db: &Database,
    engine_id: &str,
    model: Option<&str>,
    effort: Option<&str>,
    system_prompt: &str,
    user_prompt: &str,
    attach_file: Option<&str>,
) -> Result<CliCompletionResponse, String> {
    invoke_cli_completion_cancellable(
        db,
        engine_id,
        model,
        effort,
        system_prompt,
        user_prompt,
        attach_file,
        None,
    )
    .await
}

pub async fn invoke_cli_completion_cancellable(
    db: &Database,
    engine_id: &str,
    model: Option<&str>,
    effort: Option<&str>,
    system_prompt: &str,
    user_prompt: &str,
    attach_file: Option<&str>,
    cancel: Option<CancellationToken>,
) -> Result<CliCompletionResponse, String> {
    let bin = resolve_cli_binary(engine_id).ok_or_else(|| {
        format!(
            "{} is not installed yet. Open AI Setup and click Connect.",
            engine_id
        )
    })?;

    let combined = if system_prompt.trim().is_empty() {
        user_prompt.trim().to_string()
    } else {
        format!("{}\n\n{}", system_prompt.trim(), user_prompt.trim())
    };

    // Resolve saved defaults if caller didn't override model/effort
    let saved_model = db
        .get_setting("cli_active_model")
        .ok()
        .flatten()
        .and_then(|v| v.as_str().map(|s| s.to_string()))
        .filter(|s| !s.trim().is_empty());
    let saved_effort = db
        .get_setting("cli_active_effort")
        .ok()
        .flatten()
        .and_then(|v| v.as_str().map(|s| s.to_string()))
        .filter(|s| !s.trim().is_empty());

    let eff_model = model
        .filter(|s| !s.trim().is_empty())
        .or(saved_model.as_deref());
    let eff_effort = effort
        .filter(|s| !s.trim().is_empty())
        .or(saved_effort.as_deref());

    let mut extra_env: Vec<(&str, String)> = Vec::new();
    if engine_id == "grok" {
        if let Ok(Some(v)) = db.get_setting("grok_api_key") {
            if let Some(k) = v.as_str().map(str::trim).filter(|s| !s.is_empty()) {
                extra_env.push(("XAI_API_KEY", k.to_string()));
                extra_env.push(("GROK_API_KEY", k.to_string()));
            }
        }
    }

    let attempts = if engine_id == "opencode" || engine_id == "agy" {
        step_down_effort_chain(eff_effort)
    } else {
        vec![eff_effort.map(|s| s.to_string())]
    };

    let mut last_err = String::from("AI engine did not return a response.");
    for candidate_eff in attempts {
        if cancel.as_ref().map(|c| c.is_cancelled()).unwrap_or(false) {
            return Err("Generation stopped.".into());
        }
        let (args, model_used, effort_used) = build_cli_invocation_args(
            engine_id,
            eff_model,
            candidate_eff.as_deref(),
            &combined,
            attach_file,
        );

        let t0 = Instant::now();
        let (code, stdout, stderr) =
            run_silent_output_cancellable(&bin, &args, &extra_env, 90, cancel.clone()).await?;
        let latency_ms = t0.elapsed().as_millis() as u64;

        let combined_err = format!("{stderr}\n{stdout}").to_ascii_lowercase();
        let variant_rejected = combined_err.contains("variant unavailable")
            || combined_err.contains("invalid variant")
            || combined_err.contains("unsupported variant")
            || combined_err.contains("invalid model selection")
            || combined_err.contains("conflicts with --effort")
            || combined_err.contains("unknown model");

        if variant_rejected && (engine_id == "opencode" || engine_id == "agy") {
            if let Some(ref rej) = candidate_eff {
                record_learned_effort_cap(&model_used, rej);
            }
            last_err = format!(
                "Model {} did not support '{}' depth — stepping down automatically.",
                model_used, effort_used
            );
            continue;
        }

        if code != 0 && stdout.trim().is_empty() {
            let (clean_err, _) = normalize_ai_output(&stderr);
            last_err = format!(
                "AI engine returned an error: {}",
                clean_err.chars().take(220).collect::<String>()
            );
            break;
        }

        let (content, thinking_summary, is_free) = if engine_id == "opencode" {
            match parse_opencode_ndjson(&stdout) {
                Ok((txt, think, zero_cost)) => {
                    let free = zero_cost
                        || model_used.ends_with("-free")
                        || model_used == "opencode/big-pickle";
                    (txt, think, free)
                }
                Err(e) => {
                    last_err = e;
                    break;
                }
            }
        } else {
            match parse_generic_cli_json_checked(&stdout) {
                Ok((txt, think)) => {
                    let free = engine_id == "gemini"
                        || (engine_id == "agy" && model_used.contains("hydrogen"));
                    (txt, think, free)
                }
                Err(e) => {
                    last_err = e;
                    if engine_id == "agy" {
                        continue;
                    }
                    break;
                }
            }
        };

        return Ok(CliCompletionResponse {
            content,
            thinking_summary,
            engine_id: engine_id.into(),
            model_used,
            effort_used,
            latency_ms,
            is_free,
        });
    }

    Err(last_err)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_real_cli_args_and_never_fakes_unsupported_efforts() {
        // OpenCode reasoning model accepts #high + --thinking
        let (oc_args, oc_m, oc_eff) = build_cli_invocation_args(
            "opencode",
            Some("opencode/big-pickle"),
            Some("high"),
            "hello",
            None,
        );
        assert_eq!(oc_m, "opencode/big-pickle");
        assert_eq!(oc_eff, "high");
        assert!(oc_args.contains(&"opencode/big-pickle#high".to_string()));
        assert!(oc_args.contains(&"--thinking".to_string()));
        assert!(oc_args.contains(&"--standalone".to_string()));
        assert!(oc_args.contains(&"--archived".to_string()));

        // OpenCode fast non-reasoning model ignores effort cleanly -> auto
        let (oc_fast, _, fast_eff) = build_cli_invocation_args(
            "opencode",
            Some("opencode/nemotron-3.5-lightning-free"),
            Some("high"),
            "hello",
            None,
        );
        assert_eq!(fast_eff, "auto");
        assert!(!oc_fast.contains(&"--thinking".to_string()));

        // Antigravity tiered model swaps suffix cleanly WITHOUT conflicting --effort flag!
        let (agy_args, agy_mdl, agy_eff) = build_cli_invocation_args(
            "agy",
            Some("gemini-4-hydrogen-medium"),
            Some("low"),
            "hello",
            None,
        );
        assert!(!agy_args.contains(&"chat".to_string()));
        assert!(agy_args.contains(&"-p".to_string()));
        assert_eq!(agy_mdl, "gemini-4-hydrogen-low");
        assert!(agy_args.contains(&"gemini-4-hydrogen-low".to_string()));
        assert!(!agy_args.contains(&"--effort".to_string()));
        assert_eq!(agy_eff, "low");

        // Structured JSON error envelopes from CLIs are caught cleanly (never leaked raw!)
        let err_json = r#"{"conversation_id":"","status":"ERROR","response":"","error":"invalid model selection"}"#;
        assert!(parse_generic_cli_json_checked(err_json).is_err());

        // Claude Haiku ignores effort (non-reasoning); Opus passes --effort max
        let (haiku_args, _, haiku_eff) =
            build_cli_invocation_args("claude", Some("claude-haiku-4-5"), Some("max"), "hi", None);
        assert_eq!(haiku_eff, "auto");
        assert!(!haiku_args.contains(&"--effort".to_string()));

        let (opus_args, _, opus_eff) =
            build_cli_invocation_args("claude", Some("claude-opus-4-6"), Some("max"), "hi", None);
        assert_eq!(opus_eff, "max");
        assert!(opus_args.contains(&"--effort".to_string()));

        // Codex passes -c model_reasoning_effort="xhigh"
        let (cx_args, _, cx_eff) = build_cli_invocation_args(
            "codex",
            Some("gpt-5.3-codex"),
            Some("xhigh"),
            "hi",
            None,
        );
        assert_eq!(cx_eff, "xhigh");
        assert!(cx_args.iter().any(|a| a.contains("model_reasoning_effort=\"xhigh\"")));

        // Gemini CLI honestly stays auto
        let (gm_args, _, gm_eff) =
            build_cli_invocation_args("gemini", Some("gemini-2.5-pro"), Some("high"), "hi", None);
        assert_eq!(gm_eff, "auto");
        assert!(!gm_args.iter().any(|a| a.contains("effort")));
    }

    #[test]
    fn parses_opencode_ndjson_and_strips_ansi_and_think_tags() {
        let sample = concat!(
            "{\"type\":\"step_start\",\"part\":{\"type\":\"step-start\"}}\n",
            "{\"type\":\"text\",\"part\":{\"text\":\"\\u001b[32m<think>checking price</think>Your 50 listings are ready.\\u001b[0m\"}}\n",
            "{\"type\":\"step_finish\",\"part\":{\"cost\":0,\"reason\":\"stop\"}}\n"
        );
        let (clean, think, free) = parse_opencode_ndjson(sample).unwrap();
        assert_eq!(clean, "Your 50 listings are ready.");
        assert_eq!(think.as_deref(), Some("checking price"));
        assert!(free);
    }

    #[test]
    fn parses_live_agy_models_into_grouped_real_effort_maps() {
        let sample = "\
Fetching available models...\n\
gemini-4-neon-high\tGemini 4 Neon (High)\n\
gemini-4-neon-xhigh\tGemini 4 Neon (XHigh)\n\
gemini-4-neon-medium\tGemini 4 Neon (Medium)\n\
gemini-4-neon-low\tGemini 4 Neon (Low)\n\
gemini-pro-orchestrator\tOrchestrator (Carbon)\n";
        let list = parse_agy_models_output(sample);
        assert_eq!(list.len(), 2);
        let neon = list.iter().find(|m| m.display_name == "Gemini 4 Neon").unwrap();
        assert_eq!(neon.supported_efforts, vec!["low", "medium", "high", "xhigh"]);
        assert_eq!(neon.effort_variant_map.get("xhigh").unwrap(), "gemini-4-neon-xhigh");
        let orch = list.iter().find(|m| m.display_name == "Orchestrator").unwrap();
        assert!(orch.supported_efforts.is_empty());
        assert_eq!(orch.default_effort, "auto");
    }

    #[test]
    fn exposes_real_xhigh_and_max_on_deepseek_and_cancels_cleanly() {
        let (effs, def) = infer_opencode_real_efforts("opencode/deepseek-v4.1-flash-free");
        assert_eq!(effs, vec!["low", "medium", "high", "xhigh", "max"]);
        assert_eq!(def, "max");

        let (args, mdl, eff) = build_cli_invocation_args(
            "opencode",
            Some("opencode/deepseek-v4.1-flash-free"),
            Some("max"),
            "hello",
            None,
        );
        assert_eq!(mdl, "opencode/deepseek-v4.1-flash-free");
        assert_eq!(eff, "max");
        assert!(args.contains(&"opencode/deepseek-v4.1-flash-free#max".to_string()));

        // Big Pickle stays honestly capped at high
        let (bp_effs, _) = infer_opencode_real_efforts("opencode/big-pickle");
        assert_eq!(bp_effs, vec!["low", "medium", "high"]);

        // Step-down ladder descends cleanly to bare
        let ladder = step_down_effort_chain(Some("max"));
        assert_eq!(ladder.len(), 6);
        assert_eq!(ladder[0].as_deref(), Some("max"));
        assert_eq!(ladder[5], None);

        // Cancellation token cancels immediately on Stop
        let tok = begin_cancellable_turn();
        assert!(!tok.is_cancelled());
        assert!(cancel_active_turn());
        assert!(tok.is_cancelled());

        // Selection persists cleanly in SQLite
        let dir = std::env::temp_dir().join(format!("md_cli_sel_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        let saved = save_active_cli_selection(
            &db,
            Some("opencode"),
            Some("opencode/deepseek-v4.1-flash-free"),
            Some("max"),
        )
        .unwrap();
        assert_eq!(saved.model, "opencode/deepseek-v4.1-flash-free");
        assert_eq!(saved.effort, "max");
        let reloaded = get_active_cli_selection(&db);
        assert_eq!(reloaded.model, "opencode/deepseek-v4.1-flash-free");
        assert_eq!(reloaded.effort, "max");
        let _ = fs::remove_dir_all(&dir);
    }
}
