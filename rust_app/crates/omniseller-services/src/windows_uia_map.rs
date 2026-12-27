//! Deterministic Windows UI Automation (UIA) Control Map (`windows_uia_map.rs`).
//! Inspired directly by `vercel-labs/agent-desktop`, `microsoft/UFO²`, and `mediar-ai/terminator`:
//! - Enumerates all visible Windows apps cleanly via native Win32 (`EnumWindows`).
//! - Queries the active or target app's live Windows UI Automation accessibility tree to produce
//!   compact deterministic semantic element refs (`@e1`, `@e2`, `@e3`, ...) with exact bounding
//!   boxes, center coordinates, roles, and names — eliminating pixel-guessing misclicks!
//! - Caches the latest control map by `HWND` for instant semantic validation before clicking.

use std::collections::HashMap;
use std::process::Stdio;
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DesktopWindowInfo {
    pub hwnd: isize,
    pub pid: u32,
    pub title: String,
    pub class_name: String,
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
    pub is_foreground: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct UiaElementRef {
    pub ref_id: String, // "@e1", "@e2", ...
    pub role: String,   // "Button" | "Edit" | "Hyperlink" | "MenuItem" | "TabItem" | "ListItem" | ...
    pub name: String,
    pub automation_id: String,
    pub x: i32,
    pub y: i32,
    pub width: i32,
    pub height: i32,
    pub center_x: i32,
    pub center_y: i32,
    pub is_enabled: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WindowUiaMap {
    pub hwnd: isize,
    pub window_title: String,
    pub process_name: String,
    pub element_count: usize,
    pub elements: Vec<UiaElementRef>,
    pub compact_prompt_map: String,
    pub captured_ms: u64,
}

static LAST_UIA_MAPS: OnceLock<Mutex<HashMap<isize, WindowUiaMap>>> = OnceLock::new();
static ACTIVE_MAP_HWND: OnceLock<Mutex<isize>> = OnceLock::new();

fn map_cache() -> &'static Mutex<HashMap<isize, WindowUiaMap>> {
    LAST_UIA_MAPS.get_or_init(|| Mutex::new(HashMap::new()))
}

fn active_hwnd_slot() -> &'static Mutex<isize> {
    ACTIVE_MAP_HWND.get_or_init(|| Mutex::new(0))
}

/// Formats a compact, token-efficient `@e1..@eN` control map for AI agent grounding.
pub fn format_compact_uia_map(title: &str, proc_name: &str, elements: &[UiaElementRef]) -> String {
    let mut out = format!(
        "Active Window: \"{title}\" ({proc_name}) — {} interactive controls:\n",
        elements.len()
    );
    for el in elements.iter().take(65) {
        out.push_str(&format!(
            "{} [{}] \"{}\" center=({},{}) size={}x{}\n",
            el.ref_id, el.role, el.name, el.center_x, el.center_y, el.width, el.height
        ));
    }
    out
}

/// Looks up a previously mapped `@eN` semantic reference from the cached active window map.
pub fn resolve_cached_uia_ref(ref_id: &str) -> Option<UiaElementRef> {
    let norm = ref_id.trim();
    let target_hwnd = active_hwnd_slot().lock().ok().map(|g| *g).unwrap_or(0);
    let cache = map_cache().lock().ok()?;
    if let Some(m) = cache.get(&target_hwnd) {
        if let Some(el) = m.elements.iter().find(|e| e.ref_id.eq_ignore_ascii_case(norm)) {
            return Some(el.clone());
        }
    }
    for m in cache.values() {
        if let Some(el) = m.elements.iter().find(|e| e.ref_id.eq_ignore_ascii_case(norm)) {
            return Some(el.clone());
        }
    }
    None
}

/// Lists all visible top-level Windows desktop applications via native Win32 `EnumWindows`.
#[cfg(windows)]
pub fn list_desktop_windows() -> Vec<DesktopWindowInfo> {
    use windows_sys::Win32::Foundation::{BOOL, HWND, LPARAM, RECT};
    use windows_sys::Win32::UI::WindowsAndMessaging::{
        EnumWindows, GetClassNameW, GetForegroundWindow, GetWindowRect, GetWindowTextLengthW,
        GetWindowTextW, GetWindowThreadProcessId, IsWindowVisible,
    };

    struct CollectCtx {
        fg: HWND,
        out: Vec<DesktopWindowInfo>,
    }

    unsafe extern "system" fn enum_proc(hwnd: HWND, lparam: LPARAM) -> BOOL {
        unsafe {
            let ctx = &mut *(lparam as *mut CollectCtx);
            if IsWindowVisible(hwnd) == 0 {
                return 1;
            }
            let len = GetWindowTextLengthW(hwnd);
            if len <= 0 {
                return 1;
            }
            let mut title_buf = vec![0u16; (len as usize) + 2];
            let copied = GetWindowTextW(hwnd, title_buf.as_mut_ptr(), title_buf.len() as i32);
            let title = String::from_utf16_lossy(&title_buf[..copied.max(0) as usize])
                .trim()
                .to_string();
            if title.is_empty()
                || title == "Program Manager"
                || title == "Windows Input Experience"
                || title == "Settings"
            {
                return 1;
            }
            let mut rect: RECT = std::mem::zeroed();
            if GetWindowRect(hwnd, &mut rect) == 0 {
                return 1;
            }
            let w = rect.right - rect.left;
            let h = rect.bottom - rect.top;
            if w < 100 || h < 60 {
                return 1;
            }
            let mut cls_buf = [0u16; 128];
            let cls_len = GetClassNameW(hwnd, cls_buf.as_mut_ptr(), cls_buf.len() as i32);
            let class_name = String::from_utf16_lossy(&cls_buf[..cls_len.max(0) as usize]);
            let mut pid: u32 = 0;
            GetWindowThreadProcessId(hwnd, &mut pid);

            ctx.out.push(DesktopWindowInfo {
                hwnd: hwnd as isize,
                pid,
                title,
                class_name,
                x: rect.left,
                y: rect.top,
                width: w,
                height: h,
                is_foreground: hwnd == ctx.fg,
            });
            1
        }
    }

    let mut ctx = CollectCtx {
        fg: unsafe { GetForegroundWindow() },
        out: Vec::new(),
    };
    unsafe {
        EnumWindows(Some(enum_proc), &mut ctx as *mut CollectCtx as LPARAM);
    }
    // Put foreground window first
    ctx.out.sort_by_key(|w| !w.is_foreground);
    ctx.out.truncate(30);
    ctx.out
}

#[cfg(not(windows))]
pub fn list_desktop_windows() -> Vec<DesktopWindowInfo> {
    Vec::new()
}

/// Captures a deterministic Windows UI Automation (`IUIAutomation` / UIAutomationClient) Control Map
/// of the active foreground window (or targeted `hwnd`, skipping MarketDesk itself if `skip_self`
/// is true so Aria inspects the user's browser/YouTube/app instead of her own chat window!).
#[cfg(windows)]
pub async fn capture_window_uia_map(
    target_hwnd: Option<isize>,
    skip_self: bool,
    max_elements: usize,
) -> Result<WindowUiaMap, String> {
    let t0 = Instant::now();
    let cap = max_elements.clamp(10, 90);
    let windows = list_desktop_windows();

    let chosen = if let Some(h) = target_hwnd.filter(|&x| x != 0) {
        windows.iter().find(|w| w.hwnd == h).cloned()
    } else if skip_self {
        windows
            .iter()
            .find(|w| !w.title.to_ascii_lowercase().contains("marketdesk"))
            .cloned()
            .or_else(|| windows.first().cloned())
    } else {
        windows.first().cloned()
    };

    let win = chosen.ok_or_else(|| "No visible desktop window detected.".to_string())?;
    let hwnd_val = win.hwnd;

    // Hidden zero-window PowerShell UIAutomationClient walker (zero external DLLs, works across
    // Chrome, Edge, YouTube, VS Code, Explorer, Excel, Electron, UWP, and Win32 apps!).
    let ps = format!(
        r#"
Add-Type -AssemblyName UIAutomationClient;
Add-Type -AssemblyName UIAutomationTypes;
$el = [System.Windows.Automation.AutomationElement]::FromHandle([IntPtr]::new({hwnd_val}));
if ($null -eq $el) {{ Write-Output '[]'; exit 0 }}
$types = @(
  [System.Windows.Automation.ControlType]::Button,
  [System.Windows.Automation.ControlType]::Edit,
  [System.Windows.Automation.ControlType]::Hyperlink,
  [System.Windows.Automation.ControlType]::MenuItem,
  [System.Windows.Automation.ControlType]::TabItem,
  [System.Windows.Automation.ControlType]::ComboBox,
  [System.Windows.Automation.ControlType]::CheckBox,
  [System.Windows.Automation.ControlType]::ListItem
);
$conds = @($types | ForEach-Object {{ New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::ControlTypeProperty, $_) }});
$orCond = New-Object System.Windows.Automation.OrCondition($conds);
$nodes = $el.FindAll([System.Windows.Automation.TreeScope]::Descendants, $orCond);
$items = New-Object System.Collections.Generic.List[object];
$idx = 1;
foreach ($n in $nodes) {{
  if ($items.Count -ge {cap}) {{ break }}
  try {{
    if ($n.Current.IsOffscreen) {{ continue }}
    $r = $n.Current.BoundingRectangle;
    if ([double]::IsInfinity($r.X) -or [double]::IsNaN($r.X) -or $r.Width -lt 8 -or $r.Height -lt 8) {{ continue }}
    $nm = ($n.Current.Name -replace '\s+', ' ').Trim();
    $aid = ($n.Current.AutomationId -replace '\s+', ' ').Trim();
    if (-not $nm -and -not $aid) {{ continue }}
    if ($nm.Length -gt 72) {{ $nm = $nm.Substring(0, 72) }}
    $role = ($n.Current.ControlType.ProgrammaticName -replace '^ControlType\.', '');
    $cx = [int][Math]::Round($r.X + ($r.Width / 2.0));
    $cy = [int][Math]::Round($r.Y + ($r.Height / 2.0));
    $items.Add([PSCustomObject]@{{
      refId = "@e$idx";
      role = $role;
      name = if ($nm) {{ $nm }} else {{ $aid }};
      automationId = $aid;
      x = [int][Math]::Round($r.X);
      y = [int][Math]::Round($r.Y);
      width = [int][Math]::Round($r.Width);
      height = [int][Math]::Round($r.Height);
      centerX = $cx;
      centerY = $cy;
      isEnabled = [bool]$n.Current.IsEnabled;
    }});
    $idx++;
  }} catch {{}}
}}
$procName = try {{ (Get-Process -Id {pid} -ErrorAction SilentlyContinue).ProcessName }} catch {{ "" }};
[PSCustomObject]@{{ processName = "$procName"; elements = $items }} | ConvertTo-Json -Depth 4 -Compress
"#,
        hwnd_val = hwnd_val,
        cap = cap,
        pid = win.pid
    );

    let mut cmd = tokio::process::Command::new("powershell.exe");
    cmd.args(["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", &ps])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .kill_on_drop(true)
        .creation_flags(CREATE_NO_WINDOW);

    let mut elements: Vec<UiaElementRef> = Vec::new();
    let mut process_name = win.class_name.clone();

    if let Ok(Ok(out)) = tokio::time::timeout(Duration::from_secs(7), cmd.output()).await {
        let raw = String::from_utf8_lossy(&out.stdout).trim().to_string();
        if let Ok(v) = serde_json::from_str::<serde_json::Value>(&raw) {
            if let Some(pn) = v["processName"].as_str().filter(|s| !s.trim().is_empty()) {
                process_name = pn.to_string();
            }
            if let Some(arr) = v["elements"].as_array() {
                for item in arr {
                    if let Ok(el) = serde_json::from_value::<UiaElementRef>(item.clone()) {
                        elements.push(el);
                    }
                }
            } else if let Ok(single) = serde_json::from_value::<UiaElementRef>(v["elements"].clone()) {
                elements.push(single);
            }
        }
    }

    let compact = format_compact_uia_map(&win.title, &process_name, &elements);
    let map = WindowUiaMap {
        hwnd: win.hwnd,
        window_title: win.title,
        process_name,
        element_count: elements.len(),
        elements,
        compact_prompt_map: compact,
        captured_ms: t0.elapsed().as_millis() as u64,
    };

    if let Ok(mut g) = active_hwnd_slot().lock() {
        *g = map.hwnd;
    }
    if let Ok(mut c) = map_cache().lock() {
        c.insert(map.hwnd, map.clone());
    }
    Ok(map)
}

#[cfg(not(windows))]
pub async fn capture_window_uia_map(
    _target_hwnd: Option<isize>,
    _skip_self: bool,
    _max_elements: usize,
) -> Result<WindowUiaMap, String> {
    Err("Windows UIA Control Map requires Windows.".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn formats_compact_uia_refs_and_enumerates_live_windows() {
        let sample = vec![
            UiaElementRef {
                ref_id: "@e1".into(),
                role: "Button".into(),
                name: "Play (k)".into(),
                automation_id: "play-btn".into(),
                x: 40,
                y: 680,
                width: 48,
                height: 48,
                center_x: 64,
                center_y: 704,
                is_enabled: true,
            },
            UiaElementRef {
                ref_id: "@e2".into(),
                role: "Edit".into(),
                name: "Search".into(),
                automation_id: "search-input".into(),
                x: 500,
                y: 70,
                width: 420,
                height: 40,
                center_x: 710,
                center_y: 90,
                is_enabled: true,
            },
        ];
        let prompt = format_compact_uia_map("YouTube — Chrome", "chrome", &sample);
        assert!(prompt.contains("@e1 [Button] \"Play (k)\" center=(64,704)"));
        assert!(prompt.contains("@e2 [Edit] \"Search\" center=(710,90)"));

        // Non-destructive live OS enumeration check on Windows
        let _wins = list_desktop_windows();
    }
}
