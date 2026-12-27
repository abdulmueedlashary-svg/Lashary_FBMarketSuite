use std::path::Path;

use serde::{Deserialize, Serialize};
use sysinfo::{Disks, System};

use omniseller_core::constants::user_data_dir;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SystemCheckItem {
    pub id: String,
    pub label: String,
    pub detected: String,
    pub required: String,
    pub status: String, // "pass" | "warn" | "fail"
    pub recommendation: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SystemRequirementsReport {
    pub overall_tier: String, // "Agency Fleet Ready" | "Recommended" | "Minimum" | "Action Required"
    pub meets_minimum: bool,
    pub os_name: String,
    pub cpu_cores: usize,
    pub total_ram_gb: f64,
    pub free_disk_gb: f64,
    pub webview2_detected: bool,
    pub browser_detected: bool,
    pub recommended_max_workers: usize,
    pub checks: Vec<SystemCheckItem>,
}

fn round1(v: f64) -> f64 {
    ((v * 10.0).round()) / 10.0
}

#[cfg(windows)]
fn detect_webview2_installed() -> bool {
    use winreg::enums::{HKEY_CURRENT_USER, HKEY_LOCAL_MACHINE};
    use winreg::RegKey;

    let subkeys = [
        r"SOFTWARE\WOW6432Node\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
        r"SOFTWARE\Microsoft\EdgeUpdate\Clients\{F3017226-FE2A-4295-8BDF-00C3A9A7E4C5}",
    ];
    for root in [HKEY_LOCAL_MACHINE, HKEY_CURRENT_USER] {
        let hkey = RegKey::predef(root);
        for sk in &subkeys {
            if let Ok(k) = hkey.open_subkey(sk) {
                if let Ok(pv) = k.get_value::<String, _>("pv") {
                    if !pv.trim().is_empty() && pv.trim() != "0.0.0.0" {
                        return true;
                    }
                }
            }
        }
    }
    false
}

#[cfg(not(windows))]
fn detect_webview2_installed() -> bool {
    true
}

fn detect_any_chromium_binary() -> Option<String> {
    let candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\BraveSoftware\Brave-Browser\Application\brave.exe",
    ];
    for c in candidates {
        if Path::new(c).exists() {
            return Some(c.to_string());
        }
    }
    if let Ok(local) = std::env::var("LOCALAPPDATA") {
        let user_chrome = Path::new(&local).join(r"Google\Chrome\Application\chrome.exe");
        if user_chrome.exists() {
            return Some(user_chrome.to_string_lossy().to_string());
        }
    }
    None
}

/// Computes safe maximum concurrent Low-RAM Chrome workers for this exact workstation.
pub fn compute_recommended_max_workers(cpu_cores: usize, total_ram_gb: f64) -> usize {
    // Low-RAM Chrome turbo workers average ~240-340MB RSS; reserve 2.5 GB for OS + Desktop UI.
    let usable_ram = (total_ram_gb - 2.5).max(0.5);
    let ram_bound = (usable_ram / 0.42).floor() as usize;
    let cpu_bound = cpu_cores.saturating_mul(2).max(1);
    ram_bound.min(cpu_bound).clamp(1, 30)
}

pub fn evaluate_system_requirements() -> SystemRequirementsReport {
    let mut sys = System::new_all();
    sys.refresh_memory();

    let cpu_cores = sys.cpus().len().max(1);
    let total_ram_gb = round1(sys.total_memory() as f64 / (1024.0 * 1024.0 * 1024.0));
    let os_name = System::long_os_version()
        .unwrap_or_else(|| format!("{} {}", std::env::consts::OS, std::env::consts::ARCH));

    let data_dir = user_data_dir();
    let disks = Disks::new_with_refreshed_list();
    let free_disk_bytes = disks
        .iter()
        .filter(|d| data_dir.starts_with(d.mount_point()))
        .max_by_key(|d| d.mount_point().as_os_str().len())
        .or_else(|| disks.first())
        .map(|d| d.available_space())
        .unwrap_or(0);
    let free_disk_gb = round1(free_disk_bytes as f64 / (1024.0 * 1024.0 * 1024.0));

    let webview2_ok = detect_webview2_installed();
    let browser_path = detect_any_chromium_binary();
    let browser_ok = browser_path.is_some();
    let max_workers = compute_recommended_max_workers(cpu_cores, total_ram_gb);
    let live_budget = crate::ram_governor::live_ram_budget_snapshot();

    let cpu_status = if cpu_cores >= 4 {
        "pass"
    } else if cpu_cores >= 2 {
        "warn"
    } else {
        "fail"
    };
    let ram_status = if total_ram_gb >= 7.5 {
        "pass"
    } else if total_ram_gb >= 3.8 {
        "warn"
    } else {
        "fail"
    };
    let disk_status = if free_disk_gb >= 4.0 {
        "pass"
    } else if free_disk_gb >= 1.0 {
        "warn"
    } else {
        "fail"
    };

    let checks = vec![
        SystemCheckItem {
            id: "os".into(),
            label: "Operating System (64-bit)".into(),
            detected: os_name.clone(),
            required: "Windows 10 (1809+) / Windows 11 x64".into(),
            status: if cfg!(target_pointer_width = "64") { "pass" } else { "fail" }.into(),
            recommendation: "64-bit Windows ensures full DPAPI encryption and Win32 window docking.".into(),
        },
        SystemCheckItem {
            id: "cpu".into(),
            label: "Processor Cores".into(),
            detected: format!("{cpu_cores} logical cores"),
            required: "Min 2 cores • Rec 4+ • Fleet 8+".into(),
            status: cpu_status.into(),
            recommendation: format!("Supports up to {max_workers} parallel Low-RAM browser workers safely."),
        },
        SystemCheckItem {
            id: "ram".into(),
            label: "System Memory (RAM)".into(),
            detected: format!("{total_ram_gb:.1} GB ({:.1} GB live free)", live_budget.available_ram_mb as f64 / 1024.0),
            required: "Min 4 GB • Rec 8 GB • Studio 16+ GB".into(),
            status: ram_status.into(),
            recommendation: format!("Live RAM scales up to {} concurrent AI agents and {} browser workers safely.", live_budget.max_ai_agent_slots, live_budget.max_browser_worker_slots),
        },
        SystemCheckItem {
            id: "disk".into(),
            label: "Available Storage (%LOCALAPPDATA%)".into(),
            detected: format!("{free_disk_gb:.1} GB free"),
            required: "Min 1 GB • Rec 5+ GB".into(),
            status: disk_status.into(),
            recommendation: "Run Maintenance Cleanup periodically to clear Chrome shader caches.".into(),
        },
        SystemCheckItem {
            id: "webview2".into(),
            label: "Microsoft Edge WebView2 Runtime".into(),
            detected: if webview2_ok { "Installed".into() } else { "Not detected".into() },
            required: "Evergreen WebView2 Runtime".into(),
            status: if webview2_ok { "pass" } else { "warn" }.into(),
            recommendation: "Required for hardware-accelerated desktop UI rendering.".into(),
        },
        SystemCheckItem {
            id: "browser".into(),
            label: "Chromium Automation Browser".into(),
            detected: browser_path
                .as_ref()
                .map(|p| {
                    Path::new(p)
                        .file_name()
                        .and_then(|n| n.to_str())
                        .unwrap_or("Detected")
                        .to_string()
                })
                .unwrap_or_else(|| "Not found (set custom path)".into()),
            required: "Google Chrome, Microsoft Edge, Brave, or iXBrowser".into(),
            status: if browser_ok { "pass" } else { "warn" }.into(),
            recommendation: "Configure a custom executable in Settings if using a portable browser.".into(),
        },
    ];

    let has_fail = checks.iter().any(|c| c.status == "fail");
    let overall_tier = if has_fail {
        "Action Required"
    } else if total_ram_gb >= 15.0 && cpu_cores >= 8 {
        "Agency Fleet Ready"
    } else if total_ram_gb >= 7.5 && cpu_cores >= 4 && browser_ok {
        "Recommended"
    } else {
        "Minimum"
    };

    SystemRequirementsReport {
        overall_tier: overall_tier.into(),
        meets_minimum: !has_fail,
        os_name,
        cpu_cores,
        total_ram_gb,
        free_disk_gb,
        webview2_detected: webview2_ok,
        browser_detected: browser_ok,
        recommended_max_workers: max_workers,
        checks,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn computes_safe_worker_bounds_and_evaluates_host_specs() {
        assert!(compute_recommended_max_workers(2, 4.0) >= 2);
        assert!(compute_recommended_max_workers(8, 16.0) >= 12);
        assert_eq!(compute_recommended_max_workers(32, 128.0), 30);

        let report = evaluate_system_requirements();
        assert!(report.cpu_cores >= 1);
        assert!(report.total_ram_gb > 0.0);
        assert_eq!(report.checks.len(), 6);
    }
}
