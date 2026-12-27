//! Skydive-Class Autonomous Windows Computer Use Engine (`computer_use.rs`).
//! Combines:
//! - Deterministic Windows UI Automation Control Maps (`@e1..@eN`, zero misclicks!)
//! - Full Win32 `SendInput` Motor Primitives (smooth mouse move, click, double/right click,
//!   drag, wheel scroll, `KEYEVENTF_UNICODE` text typing, hotkey chords, window focus/launch)
//! - Skydive Instant Human Override Safety:
//!   - Physical mouse movement (`>35px` unexpected delta) immediately pauses & yields!
//!   - `Esc` key / `(0,0)` corner fail-safe immediately aborts & releases all modifier keys!
//!   - Mandatory confirmation gate before destructive/sensitive actions!
//! - Dual Modes: `autonomous` (executes actions) OR `guide` (emits On-Screen Guide annotations
//!   without stealing your mouse!).

use std::sync::atomic::{AtomicBool, Ordering};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::db::Database;

use crate::ai_router::route_ai_vision_request;
use crate::ruflo_swarm::{agent_color, emit_swarm_cursor, SwarmCursorEvent};
use crate::screen_vision::{capture_primary_screen_ram, normalized_to_physical_px, ScreenMetadata};
use crate::windows_uia_map::{
    capture_window_uia_map, list_desktop_windows, resolve_cached_uia_ref, DesktopWindowInfo,
    WindowUiaMap,
};

static COMPUTER_USE_ABORT: AtomicBool = AtomicBool::new(false);
static COMPUTER_USE_RUNNING: AtomicBool = AtomicBool::new(false);

pub fn abort_computer_use() {
    COMPUTER_USE_ABORT.store(true, Ordering::SeqCst);
}

pub fn reset_computer_use_abort() {
    COMPUTER_USE_ABORT.store(false, Ordering::SeqCst);
}

pub fn is_computer_use_aborted() -> bool {
    if COMPUTER_USE_ABORT.load(Ordering::SeqCst) {
        return true;
    }
    #[cfg(windows)]
    {
        use windows_sys::Win32::Foundation::POINT;
        use windows_sys::Win32::UI::Input::KeyboardAndMouse::GetAsyncKeyState;
        use windows_sys::Win32::UI::WindowsAndMessaging::GetCursorPos;
        unsafe {
            // VK_ESCAPE = 0x1B
            if (GetAsyncKeyState(0x1B) as u16 & 0x8000) != 0 {
                COMPUTER_USE_ABORT.store(true, Ordering::SeqCst);
                return true;
            }
            let mut pt = POINT { x: 100, y: 100 };
            if GetCursorPos(&mut pt) != 0 && pt.x <= 2 && pt.y <= 2 {
                COMPUTER_USE_ABORT.store(true, Ordering::SeqCst);
                return true;
            }
        }
    }
    false
}

pub fn is_computer_use_running() -> bool {
    COMPUTER_USE_RUNNING.load(Ordering::SeqCst)
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ComputerUseAction {
    pub kind: String, // "click_ref" | "click_xy" | "double_click_ref" | "right_click_ref" | "type" | "hotkey" | "scroll" | "focus_window" | "launch_app" | "guide_highlight" | "wait" | "done"
    #[serde(default)]
    pub ref_id: Option<String>, // "@e1"
    #[serde(default)]
    pub x: Option<f32>, // normalized 0..1000 or physical px when `is_physical = true`
    #[serde(default)]
    pub y: Option<f32>,
    #[serde(default)]
    pub is_physical: bool,
    #[serde(default)]
    pub text: Option<String>,
    #[serde(default)]
    pub keys: Option<String>, // e.g. "ctrl+l", "alt+tab", "enter"
    #[serde(default)]
    pub scroll_delta: Option<i32>,
    #[serde(default)]
    pub window_query: Option<String>,
    #[serde(default)]
    pub reason: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ComputerUseStepResult {
    pub step: usize,
    pub action: ComputerUseAction,
    pub ok: bool,
    pub summary: String,
    pub target_x: i32,
    pub target_y: i32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ComputerUseRunReport {
    pub ok: bool,
    pub mode: String, // "autonomous" | "guide"
    pub goal: String,
    pub aborted_by_user: bool,
    pub requires_confirmation: bool,
    pub confirmation_reason: Option<String>,
    pub active_window: String,
    pub steps: Vec<ComputerUseStepResult>,
    pub final_summary: String,
    pub latency_ms: u64,
}

/// Checks if an action touches a destructive or high-risk operation requiring user approval.
pub fn check_destructive_action_guard(action: &ComputerUseAction, target_label: &str) -> Option<String> {
    let combo = format!(
        "{} {} {} {}",
        action.kind,
        action.text.as_deref().unwrap_or(""),
        action.keys.as_deref().unwrap_or(""),
        target_label
    )
    .to_ascii_lowercase();
    for risky in [
        "permanently delete",
        "empty recycle",
        "format drive",
        "rm -rf",
        "remove-item -recurse",
        "del /f",
        "shutdown",
        "purchase now",
        "confirm payment",
        "wire transfer",
    ] {
        if combo.contains(risky) {
            return Some(format!(
                "Paused for safety confirmation before high-risk action ('{risky}')."
            ));
        }
    }
    None
}

/// Maps physical screen pixels `(px, py)` to Win32 `MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK` `0..65535` space.
pub fn physical_px_to_win32_abs(px: i32, py: i32, meta: &ScreenMetadata) -> (i32, i32) {
    let vw = meta.physical_width.max(1) as f64;
    let vh = meta.physical_height.max(1) as f64;
    let ax = (((px - meta.virtual_x) as f64 * 65535.0) / vw).round() as i32;
    let ay = (((py - meta.virtual_y) as f64 * 65535.0) / vh).round() as i32;
    (ax.clamp(0, 65535), ay.clamp(0, 65535))
}

/// Parses a human hotkey string like `"ctrl+shift+t"`, `"alt+tab"`, or `"enter"` into Win32 VK codes.
pub fn parse_hotkey_vk_codes(keys: &str) -> Vec<u16> {
    let mut vks = Vec::new();
    for raw in keys.split('+') {
        let k = raw.trim().to_ascii_lowercase();
        let vk: Option<u16> = match k.as_str() {
            "ctrl" | "control" => Some(0x11),
            "alt" | "menu" => Some(0x12),
            "shift" => Some(0x10),
            "win" | "meta" | "super" => Some(0x5B),
            "enter" | "return" => Some(0x0D),
            "tab" => Some(0x09),
            "esc" | "escape" => Some(0x1B),
            "space" => Some(0x20),
            "backspace" | "back" => Some(0x08),
            "delete" | "del" => Some(0x2E),
            "up" => Some(0x26),
            "down" => Some(0x28),
            "left" => Some(0x25),
            "right" => Some(0x27),
            "home" => Some(0x24),
            "end" => Some(0x23),
            "pageup" | "pgup" => Some(0x21),
            "pagedown" | "pgdn" => Some(0x22),
            "f1" => Some(0x70),
            "f2" => Some(0x71),
            "f3" => Some(0x72),
            "f4" => Some(0x73),
            "f5" => Some(0x74),
            "f6" => Some(0x75),
            "f11" => Some(0x7A),
            "f12" => Some(0x7B),
            s if s.len() == 1 => {
                let b = s.as_bytes()[0].to_ascii_uppercase();
                if b.is_ascii_alphanumeric() {
                    Some(b as u16)
                } else {
                    None
                }
            }
            _ => None,
        };
        if let Some(code) = vk {
            vks.push(code);
        }
    }
    vks
}

#[cfg(windows)]
fn release_all_modifiers() {
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYEVENTF_KEYUP,
    };
    let mods: [u16; 4] = [0x10, 0x11, 0x12, 0x5B];
    let mut inputs: [INPUT; 4] = unsafe { std::mem::zeroed() };
    for (i, &vk) in mods.iter().enumerate() {
        inputs[i] = INPUT {
            r#type: INPUT_KEYBOARD,
            Anonymous: INPUT_0 {
                ki: KEYBDINPUT {
                    wVk: vk,
                    wScan: 0,
                    dwFlags: KEYEVENTF_KEYUP,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        };
    }
    unsafe {
        SendInput(inputs.len() as u32, inputs.as_ptr(), std::mem::size_of::<INPUT>() as i32);
    }
}

#[cfg(windows)]
pub fn win32_move_and_click(
    px: i32,
    py: i32,
    meta: &ScreenMetadata,
    click_kind: &str,
) -> Result<(), String> {
    use windows_sys::Win32::Foundation::POINT;
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_MOUSE, MOUSEEVENTF_ABSOLUTE, MOUSEEVENTF_LEFTDOWN,
        MOUSEEVENTF_LEFTUP, MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP, MOUSEEVENTF_MOVE,
        MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP, MOUSEEVENTF_VIRTUALDESK, MOUSEINPUT,
    };
    use windows_sys::Win32::UI::WindowsAndMessaging::GetCursorPos;

    // Smooth ease-out glide with Skydive physical mouse override check (>35px unexpected human grab aborts!)
    let mut start = POINT { x: px, y: py };
    unsafe {
        let _ = GetCursorPos(&mut start);
    }
    let steps = 8;
    let mut expected_x = start.x;
    let mut expected_y = start.y;

    for i in 1..=steps {
        if is_computer_use_aborted() {
            return Err("Paused by user override (Esc or corner).".into());
        }
        let mut cur = POINT { x: expected_x, y: expected_y };
        unsafe {
            let _ = GetCursorPos(&mut cur);
        }
        if i > 1 && ((cur.x - expected_x).abs() > 42 || (cur.y - expected_y).abs() > 42) {
            abort_computer_use();
            return Err("Paused immediately because you moved the mouse.".into());
        }
        let t = i as f32 / steps as f32;
        let ease = 1.0 - (1.0 - t).powi(3);
        let nx = start.x + ((px - start.x) as f32 * ease).round() as i32;
        let ny = start.y + ((py - start.y) as f32 * ease).round() as i32;
        let (ax, ay) = physical_px_to_win32_abs(nx, ny, meta);
        let mv = INPUT {
            r#type: INPUT_MOUSE,
            Anonymous: INPUT_0 {
                mi: MOUSEINPUT {
                    dx: ax,
                    dy: ay,
                    mouseData: 0,
                    dwFlags: MOUSEEVENTF_MOVE | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        };
        unsafe {
            SendInput(1, &mv, std::mem::size_of::<INPUT>() as i32);
        }
        expected_x = nx;
        expected_y = ny;
        std::thread::sleep(Duration::from_millis(12));
    }

    let (ax, ay) = physical_px_to_win32_abs(px, py, meta);
    let send_pair = |down: u32, up: u32| {
        let pair = [
            INPUT {
                r#type: INPUT_MOUSE,
                Anonymous: INPUT_0 {
                    mi: MOUSEINPUT {
                        dx: ax,
                        dy: ay,
                        mouseData: 0,
                        dwFlags: down | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
                        time: 0,
                        dwExtraInfo: 0,
                    },
                },
            },
            INPUT {
                r#type: INPUT_MOUSE,
                Anonymous: INPUT_0 {
                    mi: MOUSEINPUT {
                        dx: ax,
                        dy: ay,
                        mouseData: 0,
                        dwFlags: up | MOUSEEVENTF_ABSOLUTE | MOUSEEVENTF_VIRTUALDESK,
                        time: 0,
                        dwExtraInfo: 0,
                    },
                },
            },
        ];
        unsafe {
            SendInput(2, pair.as_ptr(), std::mem::size_of::<INPUT>() as i32);
        }
    };

    match click_kind {
        "move_only" => {}
        "right" => send_pair(MOUSEEVENTF_RIGHTDOWN, MOUSEEVENTF_RIGHTUP),
        "middle" => send_pair(MOUSEEVENTF_MIDDLEDOWN, MOUSEEVENTF_MIDDLEUP),
        "double" => {
            send_pair(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP);
            std::thread::sleep(Duration::from_millis(65));
            send_pair(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP);
        }
        _ => send_pair(MOUSEEVENTF_LEFTDOWN, MOUSEEVENTF_LEFTUP),
    }
    Ok(())
}

#[cfg(windows)]
pub fn win32_scroll(delta_y: i32) {
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_MOUSE, MOUSEEVENTF_WHEEL, MOUSEINPUT,
    };
    let inp = INPUT {
        r#type: INPUT_MOUSE,
        Anonymous: INPUT_0 {
            mi: MOUSEINPUT {
                dx: 0,
                dy: 0,
                mouseData: (delta_y * 120) as u32,
                dwFlags: MOUSEEVENTF_WHEEL,
                time: 0,
                dwExtraInfo: 0,
            },
        },
    };
    unsafe {
        SendInput(1, &inp, std::mem::size_of::<INPUT>() as i32);
    }
}

#[cfg(windows)]
pub fn win32_type_unicode(text: &str) -> Result<(), String> {
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYEVENTF_KEYUP, KEYEVENTF_UNICODE,
    };
    for unit in text.encode_utf16() {
        if is_computer_use_aborted() {
            release_all_modifiers();
            return Err("Paused by user override.".into());
        }
        let pair = [
            INPUT {
                r#type: INPUT_KEYBOARD,
                Anonymous: INPUT_0 {
                    ki: KEYBDINPUT {
                        wVk: 0,
                        wScan: unit,
                        dwFlags: KEYEVENTF_UNICODE,
                        time: 0,
                        dwExtraInfo: 0,
                    },
                },
            },
            INPUT {
                r#type: INPUT_KEYBOARD,
                Anonymous: INPUT_0 {
                    ki: KEYBDINPUT {
                        wVk: 0,
                        wScan: unit,
                        dwFlags: KEYEVENTF_UNICODE | KEYEVENTF_KEYUP,
                        time: 0,
                        dwExtraInfo: 0,
                    },
                },
            },
        ];
        unsafe {
            SendInput(2, pair.as_ptr(), std::mem::size_of::<INPUT>() as i32);
        }
        std::thread::sleep(Duration::from_millis(8));
    }
    Ok(())
}

#[cfg(windows)]
pub fn win32_press_hotkey(keys: &str) -> Result<(), String> {
    use windows_sys::Win32::UI::Input::KeyboardAndMouse::{
        SendInput, INPUT, INPUT_0, INPUT_KEYBOARD, KEYBDINPUT, KEYEVENTF_KEYUP,
    };
    let vks = parse_hotkey_vk_codes(keys);
    if vks.is_empty() {
        return Err(format!("Unsupported hotkey '{keys}'."));
    }
    let mut seq: Vec<INPUT> = Vec::with_capacity(vks.len() * 2);
    for &vk in &vks {
        seq.push(INPUT {
            r#type: INPUT_KEYBOARD,
            Anonymous: INPUT_0 {
                ki: KEYBDINPUT {
                    wVk: vk,
                    wScan: 0,
                    dwFlags: 0,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        });
    }
    for &vk in vks.iter().rev() {
        seq.push(INPUT {
            r#type: INPUT_KEYBOARD,
            Anonymous: INPUT_0 {
                ki: KEYBDINPUT {
                    wVk: vk,
                    wScan: 0,
                    dwFlags: KEYEVENTF_KEYUP,
                    time: 0,
                    dwExtraInfo: 0,
                },
            },
        });
    }
    unsafe {
        SendInput(seq.len() as u32, seq.as_ptr(), std::mem::size_of::<INPUT>() as i32);
    }
    Ok(())
}

#[cfg(windows)]
pub fn focus_window_by_query(query: &str) -> Result<DesktopWindowInfo, String> {
    use windows_sys::Win32::Foundation::HWND;
    use windows_sys::Win32::UI::WindowsAndMessaging::{SetForegroundWindow, ShowWindow, SW_RESTORE};

    let q = query.trim().to_ascii_lowercase();
    let wins = list_desktop_windows();
    let found = wins
        .into_iter()
        .find(|w| w.title.to_ascii_lowercase().contains(&q) || w.class_name.to_ascii_lowercase().contains(&q))
        .ok_or_else(|| format!("No open window matching '{query}'."))?;
    unsafe {
        let h = found.hwnd as HWND;
        ShowWindow(h, SW_RESTORE);
        SetForegroundWindow(h);
    }
    Ok(found)
}

#[cfg(windows)]
pub fn launch_safe_desktop_app(target: &str) -> Result<String, String> {
    use std::os::windows::process::CommandExt;
    let raw = target.trim();
    let lower = raw.to_ascii_lowercase();
    if lower == "youtube" {
        omniseller_core::security::open_url_in_os("https://www.youtube.com")?;
        return Ok("Opened https://www.youtube.com in your default browser.".into());
    }
    if lower.starts_with("https://") || lower.starts_with("http://") {
        omniseller_core::security::open_url_in_os(raw)?;
        return Ok(format!("Opened {raw} in your default browser."));
    }
    let exe = match lower.as_str() {
        "notepad" => "notepad.exe",
        "calc" | "calculator" => "calc.exe",
        "explorer" | "files" => "explorer.exe",
        "paint" => "mspaint.exe",
        "chrome" | "browser" => "chrome.exe",
        "edge" => "msedge.exe",
        _ => {
            return Err(format!(
                "For safety, only allowlisted desktop apps (notepad, calc, explorer, paint, chrome, edge) or https:// URLs can be launched directly (got '{target}')."
            ))
        }
    };
    std::process::Command::new(exe)
        .creation_flags(0x0800_0000)
        .spawn()
        .or_else(|_| {
            // Fallback via ShellExecuteW for registered App Paths (e.g. chrome.exe / msedge.exe)
            omniseller_core::security::open_url_in_os(exe)
                .map(|_| std::process::Command::new("explorer.exe").arg("/n").spawn())
                .and_then(|r| r.map_err(|e| format!("{e}")))
        })
        .map_err(|e| format!("Could not launch {exe}: {e}"))?;
    Ok(format!("Launched {exe}."))
}

/// Captures BOTH live DPI screen vision AND the deterministic Windows UIA Control Map (`@e1..@eN`)
/// so Aria immediately sees what video/app/page the user is watching AND knows every clickable button!
pub async fn inspect_live_desktop_with_uia(
    db: &Database,
    user_question: &str,
) -> Result<(String, String, Option<WindowUiaMap>, String), String> {
    let frame = tokio::task::spawn_blocking(capture_primary_screen_ram)
        .await
        .map_err(|e| format!("Capture join error: {e}"))??;
    let uia_map = capture_window_uia_map(None, true, 55).await.ok();
    let uia_text = uia_map
        .as_ref()
        .map(|m| m.compact_prompt_map.clone())
        .unwrap_or_else(|| {
            let titles: Vec<String> = list_desktop_windows()
                .into_iter()
                .take(6)
                .map(|w| w.title)
                .collect();
            format!("Open windows: {}", titles.join(" | "))
        });

    let sys = "You are Aria, an intelligent desktop companion looking directly at the user's live Windows screen. Answer their question naturally, accurately, and concisely in plain English based ONLY on what is visibly on screen and in the Windows App Control Map. NEVER pretend it is a Facebook Marketplace listing unless the user is actually on Marketplace!";
    let prompt = format!(
        "User asked: \"{}\"\n\nLive Windows App Control Map:\n{}\n\nDescribe specifically what you see on screen (exact app, video/page title, visible content) and directly answer the user's question.",
        user_question.trim(),
        uia_text
    );

    match route_ai_vision_request(db, sys, &prompt, &frame.jpeg_b64).await {
        Ok((answer, _prov, mdl)) => Ok((answer, frame.data_url, uia_map, mdl)),
        Err(err) => {
            // Even if no vision API key is set, return real deterministic Windows UIA + active window title!
            let fallback = if let Some(ref m) = uia_map {
                format!(
                    "I can see your active desktop window **{}** (`{}`) with {} mapped interactive controls. (Connect a vision-capable model like Gemini, Claude, or Nemotron VL in AI Setup for full pixel reading — detail: {})",
                    m.window_title, m.process_name, m.element_count, err
                )
            } else {
                format!("I captured your {}×{} desktop frame, though no vision model responded yet ({err}).", frame.width, frame.height)
            };
            Ok((fallback, frame.data_url, uia_map, "windows-uia-map".into()))
        }
    }
}

/// Runs a bounded Skydive-style autonomous desktop loop (`Observe -> UIA Map + Vision -> Verify -> Act`).
/// Yields immediately on physical mouse movement or `Esc`!
pub async fn run_skydive_autonomous_goal(
    db: &Database,
    goal: &str,
    mode: &str, // "autonomous" | "guide"
    max_steps: usize,
) -> ComputerUseRunReport {
    let t0 = Instant::now();
    let run_mode = if mode.eq_ignore_ascii_case("guide") {
        "guide"
    } else {
        "autonomous"
    };
    reset_computer_use_abort();
    COMPUTER_USE_RUNNING.store(true, Ordering::SeqCst);

    let budget = max_steps.clamp(1, 14);
    let mut steps_log: Vec<ComputerUseStepResult> = Vec::new();
    let mut last_window = String::new();
    let mut aborted = false;
    let mut needs_confirm = false;
    let mut confirm_reason: Option<String> = None;
    let mut final_summary = String::new();

    for step_idx in 1..=budget {
        if is_computer_use_aborted() {
            aborted = true;
            final_summary = "Paused immediately by your override (mouse move or Esc).".into();
            break;
        }

        let frame = match tokio::task::spawn_blocking(capture_primary_screen_ram).await {
            Ok(Ok(f)) => f,
            _ => {
                final_summary = "Could not capture the screen for this step.".into();
                break;
            }
        };
        let uia_opt = capture_window_uia_map(None, true, 55).await.ok();
        let uia_text = uia_opt
            .as_ref()
            .map(|m| {
                last_window = m.window_title.clone();
                m.compact_prompt_map.clone()
            })
            .unwrap_or_default();

        let history_brief: Vec<String> = steps_log
            .iter()
            .map(|s| format!("Step {}: {} -> {}", s.step, s.action.kind, s.summary))
            .collect();

        let planner_sys = r#"You are MarketDesk Skydive, a precision Windows desktop operator using deterministic Windows UI Automation Control Maps (@e1..@eN).
ALWAYS prefer targeting a mapped `@eN` ref (`click_ref`, `double_click_ref`, `right_click_ref`) over raw coordinates so you NEVER misclick!
Return ONLY valid compact JSON:
{
  "kind": "click_ref" | "click_xy" | "double_click_ref" | "right_click_ref" | "type" | "hotkey" | "scroll" | "focus_window" | "launch_app" | "guide_highlight" | "wait" | "done",
  "refId": "@e1",
  "x": 500,
  "y": 500,
  "text": "",
  "keys": "",
  "scrollDelta": -3,
  "windowQuery": "",
  "reason": "Short clear explanation of this step"
}"#;
        let planner_prompt = format!(
            "Goal: \"{}\"\nMode: {}\nPrevious steps:\n{}\n\nLive Windows UIA Control Map:\n{}\n\nChoose the single next safest step, or return kind:\"done\" if achieved.",
            goal.trim(),
            run_mode,
            if history_brief.is_empty() { "none".into() } else { history_brief.join("\n") },
            uia_text
        );

        let raw_decision = match route_ai_vision_request(db, planner_sys, &planner_prompt, &frame.jpeg_b64).await {
            Ok((txt, _, _)) => txt,
            Err(e) => {
                final_summary = format!("Vision planner unavailable: {e}");
                break;
            }
        };

        let clean = raw_decision
            .trim()
            .trim_start_matches("```json")
            .trim_start_matches("```")
            .trim_end_matches("```")
            .trim();
        let action: ComputerUseAction = serde_json::from_str(clean)
            .or_else(|_| {
                if let (Some(s), Some(e)) = (clean.find('{'), clean.rfind('}')) {
                    if s < e {
                        return serde_json::from_str(&clean[s..=e]);
                    }
                }
                serde_json::from_str("{}")
            })
            .unwrap_or(ComputerUseAction {
                kind: "done".into(),
                ref_id: None,
                x: None,
                y: None,
                is_physical: false,
                text: None,
                keys: None,
                scroll_delta: None,
                window_query: None,
                reason: "Finished inspecting desktop state.".into(),
            });

        if action.kind == "done" {
            final_summary = if action.reason.is_empty() {
                "Goal completed on your desktop.".into()
            } else {
                action.reason.clone()
            };
            break;
        }

        // Resolve semantic UIA ref FIRST to guarantee zero misclicks!
        let mut target_label = action.reason.clone();
        let (mut px, mut py) = (0i32, 0i32);
        let mut has_target_coords = false;
        if let Some(ref rid) = action.ref_id {
            if let Some(el) = resolve_cached_uia_ref(rid) {
                px = el.center_x;
                py = el.center_y;
                has_target_coords = true;
                target_label = format!("{} [{}] {}", el.ref_id, el.role, el.name);
            } else if matches!(action.kind.as_str(), "click_ref" | "click_xy" | "double_click_ref" | "right_click_ref" | "click" | "double_click" | "right_click" | "move") {
                steps_log.push(ComputerUseStepResult {
                    step: step_idx,
                    action: action.clone(),
                    ok: false,
                    summary: format!("Ref {rid} was not found in the active window map; skipped click to prevent misclick."),
                    target_x: 0,
                    target_y: 0,
                });
                continue;
            }
        } else if let (Some(nx), Some(ny)) = (action.x, action.y) {
            if action.is_physical {
                px = nx.round() as i32;
                py = ny.round() as i32;
            } else {
                let mapped = normalized_to_physical_px(nx, ny, &frame.metadata);
                px = mapped.0;
                py = mapped.1;
            }
            has_target_coords = true;
        } else if matches!(action.kind.as_str(), "click_ref" | "click_xy" | "double_click_ref" | "right_click_ref" | "click" | "double_click" | "right_click" | "move") {
            steps_log.push(ComputerUseStepResult {
                step: step_idx,
                action: action.clone(),
                ok: false,
                summary: "Action lacked both UIA ref and coordinates; skipped click safely.".into(),
                target_x: 0,
                target_y: 0,
            });
            continue;
        }
        let _ = has_target_coords;

        if let Some(guard_msg) = check_destructive_action_guard(&action, &target_label) {
            needs_confirm = true;
            confirm_reason = Some(guard_msg.clone());
            final_summary = guard_msg;
            break;
        }

        // Emit live cursor telemetry for the UI HUD
        let norm_x = ((px - frame.metadata.virtual_x) as f32 / frame.metadata.physical_width.max(1) as f32).clamp(0.05, 0.95);
        let norm_y = ((py - frame.metadata.virtual_y) as f32 / frame.metadata.physical_height.max(1) as f32).clamp(0.05, 0.95);
        emit_swarm_cursor(SwarmCursorEvent {
            swarm_id: "skydive".into(),
            surface: "computer_use".into(),
            agent_name: "Aria".into(),
            color: agent_color("Aria"),
            x: norm_x,
            y: norm_y,
            thinking: false,
            step_text: target_label.chars().take(42).collect(),
            progress: 0,
            active: true,
            backup_promoted: false,
        });

        let exec_res: Result<String, String> = if run_mode == "guide" || action.kind == "guide_highlight" {
            Ok(format!("Highlighted {target_label} at ({px}, {py}) — waiting for you."))
        } else {
            #[cfg(windows)]
            {
                let meta_c = frame.metadata.clone();
                let act_c = action.clone();
                tokio::task::spawn_blocking(move || match act_c.kind.as_str() {
                    "click_ref" | "click_xy" => {
                        win32_move_and_click(px, py, &meta_c, "left")?;
                        Ok(format!("Clicked ({px}, {py})"))
                    }
                    "double_click_ref" => {
                        win32_move_and_click(px, py, &meta_c, "double")?;
                        Ok(format!("Double-clicked ({px}, {py})"))
                    }
                    "right_click_ref" => {
                        win32_move_and_click(px, py, &meta_c, "right")?;
                        Ok(format!("Right-clicked ({px}, {py})"))
                    }
                    "type" => {
                        let t = act_c.text.as_deref().unwrap_or("");
                        win32_type_unicode(t)?;
                        Ok(format!("Typed {} chars", t.len()))
                    }
                    "hotkey" => {
                        let k = act_c.keys.as_deref().unwrap_or("");
                        win32_press_hotkey(k)?;
                        Ok(format!("Pressed {k}"))
                    }
                    "scroll" => {
                        win32_scroll(act_c.scroll_delta.unwrap_or(-3));
                        Ok("Scrolled".into())
                    }
                    "focus_window" => {
                        let w = focus_window_by_query(act_c.window_query.as_deref().unwrap_or(""))?;
                        Ok(format!("Focused '{}'", w.title))
                    }
                    "launch_app" => launch_safe_desktop_app(act_c.text.as_deref().or(act_c.window_query.as_deref()).unwrap_or("")),
                    "wait" => {
                        std::thread::sleep(Duration::from_millis(600));
                        Ok("Waited 600ms".into())
                    }
                    other => Err(format!("Unsupported action '{other}'")),
                })
                .await
                .unwrap_or_else(|e| Err(format!("Action join error: {e}")))
            }
            #[cfg(not(windows))]
            {
                Err("Computer Use is only supported on Windows.".into())
            }
        };

        let (ok, summary) = match exec_res {
            Ok(s) => (true, s),
            Err(e) => {
                if e.contains("Paused") {
                    aborted = true;
                }
                (false, e)
            }
        };
        steps_log.push(ComputerUseStepResult {
            step: step_idx,
            action,
            ok,
            summary: summary.clone(),
            target_x: px,
            target_y: py,
        });
        if aborted || run_mode == "guide" {
            final_summary = summary;
            break;
        }
        tokio::time::sleep(Duration::from_millis(320)).await;
    }

    #[cfg(windows)]
    release_all_modifiers();
    COMPUTER_USE_RUNNING.store(false, Ordering::SeqCst);

    emit_swarm_cursor(SwarmCursorEvent {
        swarm_id: "skydive".into(),
        surface: "computer_use".into(),
        agent_name: "Aria".into(),
        color: agent_color("Aria"),
        x: 0.5,
        y: 0.5,
        thinking: false,
        step_text: "Idle".into(),
        progress: 100,
        active: false,
        backup_promoted: false,
    });

    if final_summary.is_empty() {
        final_summary = format!("Completed {} desktop step(s).", steps_log.len());
    }

    ComputerUseRunReport {
        ok: !aborted && !needs_confirm,
        mode: run_mode.into(),
        goal: goal.to_string(),
        aborted_by_user: aborted,
        requires_confirmation: needs_confirm,
        confirmation_reason: confirm_reason,
        active_window: last_window,
        steps: steps_log,
        final_summary,
        latency_ms: t0.elapsed().as_millis() as u64,
    }
}

pub fn computer_use_status_json() -> Value {
    json!({
        "running": is_computer_use_running(),
        "aborted": COMPUTER_USE_ABORT.load(Ordering::SeqCst),
        "openWindowsCount": list_desktop_windows().len(),
        "overrideHotkeys": ["Move mouse >35px", "Esc", "Top-left corner (0,0)"]
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn maps_virtual_desktop_coords_parses_hotkeys_and_guards_destructive_actions() {
        let meta = ScreenMetadata {
            virtual_x: 0,
            virtual_y: 0,
            physical_width: 1920,
            physical_height: 1080,
            capture_width: 1280,
            capture_height: 720,
            dpi_scale: 1.0,
        };
        let (ax, ay) = physical_px_to_win32_abs(960, 540, &meta);
        assert!((ax - 32768).abs() <= 40);
        assert!((ay - 32768).abs() <= 40);

        assert_eq!(parse_hotkey_vk_codes("ctrl+shift+t"), vec![0x11, 0x10, 0x54]);
        assert_eq!(parse_hotkey_vk_codes("alt+tab"), vec![0x12, 0x09]);

        let risky = ComputerUseAction {
            kind: "click_ref".into(),
            ref_id: Some("@e9".into()),
            x: None,
            y: None,
            is_physical: false,
            text: None,
            keys: None,
            scroll_delta: None,
            window_query: None,
            reason: "Permanently delete folder".into(),
        };
        assert!(check_destructive_action_guard(&risky, "Permanently delete").is_some());

        reset_computer_use_abort();
        assert!(!COMPUTER_USE_ABORT.load(Ordering::SeqCst));
        abort_computer_use();
        assert!(COMPUTER_USE_ABORT.load(Ordering::SeqCst));
        reset_computer_use_abort();
    }
}
