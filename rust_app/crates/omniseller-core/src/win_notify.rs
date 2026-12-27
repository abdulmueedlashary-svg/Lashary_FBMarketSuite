use chrono::{Local, Timelike};
use serde_json::Value;

/// Sends a genuine Windows 10/11 native Toast Notification via WinRT `ToastNotificationManager`
/// using MarketDesk's registered Start Menu `AppUserModelID` (`com.lashary.marketdesk`).
/// Respects Quiet Mode, Do Not Disturb, Quiet Hours, and Privacy masking settings cleanly.
pub fn dispatch_windows_toast(
    title: &str,
    body: &str,
    settings: &Value,
    category: &str,
) -> Result<bool, String> {
    if settings.get("quiet_mode").and_then(|v| v.as_bool()).unwrap_or(false)
        || settings.get("dnd_enabled").and_then(|v| v.as_bool()).unwrap_or(false)
    {
        return Ok(false);
    }
    if settings
        .get("windows_notifications_enabled")
        .and_then(|v| v.as_bool())
        == Some(false)
    {
        return Ok(false);
    }
    if is_within_quiet_hours(settings) {
        return Ok(false);
    }

    let hide_sensitive = settings
        .get("notifications_privacy_mask")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    let safe_body = if hide_sensitive
        && matches!(category, "inbox" | "aria" | "accounts" | "support" | "security")
    {
        "Open MarketDesk to view details."
    } else {
        body
    };

    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        use std::process::{Command, Stdio};
        const CREATE_NO_WINDOW: u32 = 0x0800_0000;

        let xml_escape = |s: &str| -> String {
            s.chars()
                .take(240)
                .map(|c| match c {
                    '&' => "&amp;".to_string(),
                    '<' => "&lt;".to_string(),
                    '>' => "&gt;".to_string(),
                    '"' => "&quot;".to_string(),
                    '\'' => "&apos;".to_string(),
                    _ => c.to_string(),
                })
                .collect()
        };
        let t = xml_escape(title);
        let b = xml_escape(safe_body);
        let ps = format!(
            "$ErrorActionPreference='SilentlyContinue'; \
             [Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType=WindowsRuntime] | Out-Null; \
             [Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType=WindowsRuntime] | Out-Null; \
             $xml = New-Object Windows.Data.Xml.Dom.XmlDocument; \
             $xml.LoadXml('<toast><visual><binding template=\"ToastGeneric\"><text>{t}</text><text>{b}</text></binding></visual></toast>'); \
             $toast = [Windows.UI.Notifications.ToastNotification]::new($xml); \
             $mgr = [Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('com.lashary.marketdesk'); \
             $mgr.Show($toast);"
        );
        // Fire non-blocking hidden PowerShell WinRT toast so UI never stalls.
        Command::new("powershell.exe")
            .args(["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", &ps])
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .creation_flags(CREATE_NO_WINDOW)
            .spawn()
            .map_err(|e| format!("Windows Toast dispatch failed: {e}"))?;
        Ok(true)
    }

    #[cfg(not(target_os = "windows"))]
    {
        let _ = (title, safe_body);
        Ok(false)
    }
}

pub fn is_within_quiet_hours(settings: &Value) -> bool {
    let enabled = settings
        .get("quiet_hours_enabled")
        .and_then(|v| v.as_bool())
        .unwrap_or(false);
    if !enabled {
        return false;
    }
    let start_h = settings
        .get("quiet_hours_start")
        .and_then(|v| v.as_u64())
        .unwrap_or(22) as u32;
    let end_h = settings
        .get("quiet_hours_end")
        .and_then(|v| v.as_u64())
        .unwrap_or(7) as u32;
    let hour = Local::now().hour();
    if start_h <= end_h {
        hour >= start_h && hour < end_h
    } else {
        hour >= start_h || hour < end_h
    }
}
