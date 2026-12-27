use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use omniseller_core::constants::{shared_http_client, user_data_dir, APP_VERSION};
use omniseller_core::security::redact_sensitive_text;

use crate::sys_requirements::evaluate_system_requirements;

static DEDUPE_CACHE: OnceLock<Mutex<HashMap<String, Instant>>> = OnceLock::new();
const DEDUPE_WINDOW: Duration = Duration::from_secs(120);

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TelemetryReportEntry {
    pub crash_id: String,
    pub timestamp: String,
    pub error_type: String,
    pub error_message: String,
    pub stack_trace: String,
    pub system_specs: Value,
    pub context: Value,
    pub notes: String,
    pub telemetry_opted_in: bool,
    pub delivered_firestore: bool,
    pub delivered_webhook: bool,
}

fn local_queue_path_at(base_dir: &Path) -> PathBuf {
    base_dir.join("telemetry_reports_audit.json")
}

/// Builds a strictly redacted, `firestore.rules`-compliant (`isValidCrashReport`) diagnostic report.
pub fn build_sanitized_report(
    error_type: &str,
    error_message: &str,
    stack_trace: &str,
    context: Value,
    notes: &str,
    telemetry_opted_in: bool,
) -> TelemetryReportEntry {
    let req = evaluate_system_requirements();
    let specs = json!({
        "os": req.os_name,
        "cpuCores": req.cpu_cores,
        "ramGb": req.total_ram_gb,
        "freeDiskGb": req.free_disk_gb,
        "tier": req.overall_tier,
        "recommendedMaxWorkers": req.recommended_max_workers,
        "webview2": req.webview2_detected,
        "browser": req.browser_detected
    });

    let safe_type: String = redact_sensitive_text(error_type)
        .chars()
        .take(190)
        .collect();
    let safe_msg: String = redact_sensitive_text(error_message)
        .chars()
        .take(1950)
        .collect();
    let safe_stack: String = redact_sensitive_text(stack_trace)
        .chars()
        .take(19000)
        .collect();
    let safe_notes: String = redact_sensitive_text(notes).chars().take(4800).collect();

    // Redact any string values nested inside context map as well
    let safe_ctx = redact_json_strings(context);

    TelemetryReportEntry {
        crash_id: Uuid::new_v4().simple().to_string(),
        timestamp: Utc::now().to_rfc3339(),
        error_type: if safe_type.trim().is_empty() {
            "general_report".into()
        } else {
            safe_type
        },
        error_message: safe_msg,
        stack_trace: safe_stack,
        system_specs: specs,
        context: safe_ctx,
        notes: safe_notes,
        telemetry_opted_in,
        delivered_firestore: false,
        delivered_webhook: false,
    }
}

fn redact_json_strings(val: Value) -> Value {
    match val {
        Value::String(s) => Value::String(redact_sensitive_text(&s).chars().take(500).collect()),
        Value::Object(map) => {
            let mut out = serde_json::Map::new();
            for (k, v) in map {
                let kl = k.to_ascii_lowercase();
                if kl.contains("pass")
                    || kl.contains("cookie")
                    || kl.contains("token")
                    || kl.contains("secret")
                    || kl.contains("proxy")
                    || kl.contains("key")
                {
                    out.insert(k, Value::String("[redacted]".into()));
                } else {
                    out.insert(k, redact_json_strings(v));
                }
            }
            Value::Object(out)
        }
        Value::Array(arr) => Value::Array(arr.into_iter().take(20).map(redact_json_strings).collect()),
        other => other,
    }
}

/// Returns `false` if an identical `(error_type, error_message)` was already reported within 120s.
pub fn should_send_deduped(error_type: &str, error_message: &str) -> bool {
    let lock = DEDUPE_CACHE.get_or_init(|| Mutex::new(HashMap::new()));
    let key = format!(
        "{}::{}",
        error_type.trim(),
        error_message.trim().chars().take(120).collect::<String>()
    );
    if let Ok(mut map) = lock.lock() {
        let now = Instant::now();
        map.retain(|_, ts| now.duration_since(*ts) < DEDUPE_WINDOW);
        if map.contains_key(&key) {
            return false;
        }
        map.insert(key, now);
    }
    true
}

pub fn record_local_telemetry_audit(entry: &TelemetryReportEntry) {
    record_local_telemetry_audit_at(&user_data_dir(), entry);
}

pub fn record_local_telemetry_audit_at(base_dir: &Path, entry: &TelemetryReportEntry) {
    let path = local_queue_path_at(base_dir);
    let mut existing: Vec<TelemetryReportEntry> = fs::read_to_string(&path)
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default();
    existing.insert(0, entry.clone());
    existing.truncate(50);
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    if let Ok(body) = serde_json::to_string_pretty(&existing) {
        let tmp = path.with_extension("tmp");
        if fs::write(&tmp, body).is_ok() {
            let _ = fs::remove_file(&path);
            let _ = fs::rename(&tmp, &path);
        }
    }
}

pub fn load_local_telemetry_audit() -> Vec<TelemetryReportEntry> {
    fs::read_to_string(local_queue_path_at(&user_data_dir()))
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
}

/// Optional secondary delivery to user/vendor custom HTTPS webhook server (SSRF-guarded public HTTPS only).
pub async fn send_custom_telemetry_webhook(
    custom_url: &str,
    entry: &TelemetryReportEntry,
) -> bool {
    let trimmed = custom_url.trim();
    if !trimmed.starts_with("https://") {
        return false;
    }
    let Ok(parsed) = reqwest::Url::parse(trimmed) else {
        return false;
    };
    let host = parsed.host_str().unwrap_or("").to_ascii_lowercase();
    if host.is_empty()
        || host == "localhost"
        || host.starts_with("127.")
        || host.starts_with("10.")
        || host.starts_with("192.168.")
        || host == "::1"
    {
        return false;
    }
    let client = shared_http_client();
    let body = json!({
        "app": "MarketDesk",
        "version": APP_VERSION,
        "report": entry
    });
    client
        .post(trimmed)
        .timeout(Duration::from_secs(6))
        .json(&body)
        .send()
        .await
        .map(|r| r.status().is_success())
        .unwrap_or(false)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn sanitizes_secrets_and_enforces_firestore_field_bounds() {
        let report = build_sanitized_report(
            "cdp_selector_miss",
            "Failed with c_user=99999; xs=secret_tok and AIzaSyExampleFakeKeyForUnitTestOnly1234567",
            "at workflows.rs:880",
            json!({
                "stage": "publish",
                "proxy": "http://user:pass@1.2.3.4:8080",
                "api_key": "sk-12345"
            }),
            "Please add support for new FB vehicle trim dropdown",
            true,
        );

        assert!(!report.crash_id.is_empty() && report.crash_id.len() <= 128);
        assert!(report.error_message.len() <= 2000);
        assert!(!report.error_message.contains("AIzaSyD5"));
        assert!(!report.error_message.contains("secret_tok"));
        assert_eq!(report.context["proxy"], "[redacted]");
        assert_eq!(report.context["api_key"], "[redacted]");
        assert_eq!(report.context["stage"], "publish");
    }
}
