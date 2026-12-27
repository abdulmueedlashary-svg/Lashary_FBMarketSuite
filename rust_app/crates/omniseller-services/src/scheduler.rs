use std::collections::{HashMap, HashSet};
use std::net::IpAddr;
use std::sync::{Mutex, OnceLock};

use std::time::{SystemTime, UNIX_EPOCH};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use sysinfo::{
    CpuRefreshKind, MemoryRefreshKind, Pid, ProcessRefreshKind, ProcessesToUpdate, RefreshKind,
    System,
};

use omniseller_core::constants::shared_http_client;
use omniseller_core::models::{AccountSummary, CampaignRecord, ScheduleRecord};

static SYSTEM_PROBE: OnceLock<Mutex<System>> = OnceLock::new();

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CollisionTelemetry {
    pub safe: bool,
    pub status_label: String,
    pub conflict_count: usize,
    pub warnings: Vec<String>,
}

fn schedules_overlap(a: &ScheduleRecord, b: &ScheduleRecord) -> bool {
    if a.target_time.trim() != b.target_time.trim() {
        return false;
    }
    if a.weekdays.is_empty() || b.weekdays.is_empty() {
        return true;
    }
    a.weekdays.iter().any(|d| b.weekdays.contains(d))
}

/// Evaluates proxy-sharing and weekday-aware runtime slot overlap conflicts across enabled schedules.
pub fn compute_collision_telemetry(
    campaigns: &[CampaignRecord],
    schedules: &[ScheduleRecord],
    accounts: &[AccountSummary],
) -> CollisionTelemetry {
    let mut warnings = Vec::new();
    let camp_map: HashMap<&str, &CampaignRecord> = campaigns.iter().map(|c| (c.id.as_str(), c)).collect();
    let acc_map: HashMap<&str, &AccountSummary> = accounts.iter().map(|a| (a.id.as_str(), a)).collect();

    let enabled: Vec<&ScheduleRecord> = schedules.iter().filter(|s| s.enabled).collect();
    let mut proxy_accounts: HashMap<String, HashSet<&str>> = HashMap::new();

    for i in 0..enabled.len() {
        for j in (i + 1)..enabled.len() {
            if schedules_overlap(enabled[i], enabled[j]) {
                warnings.push(format!(
                    "Time collision at {}: '{}' and '{}' share overlapping weekdays.",
                    enabled[i].target_time.trim(),
                    enabled[i].name,
                    enabled[j].name
                ));
            }
        }
        if let Some(camp) = camp_map.get(enabled[i].campaign_id.as_str()) {
            for acc_id in &camp.account_ids {
                if let Some(acc) = acc_map.get(acc_id.as_str()) {
                    if !acc.proxy_enabled {
                        continue;
                    }
                    let proxy_key = acc.proxy.trim();
                    if !proxy_key.is_empty() {
                        proxy_accounts
                            .entry(proxy_key.to_string())
                            .or_default()
                            .insert(acc.id.as_str());
                    }
                }
            }
        }
    }

    for (proxy, acc_ids) in proxy_accounts {
        if acc_ids.len() > 1 {
            warnings.push(format!(
                "Shared proxy conflict ({proxy}) across {} distinct accounts.",
                acc_ids.len()
            ));
        }
    }

    let conflict_count = warnings.len();
    CollisionTelemetry {
        safe: conflict_count == 0,
        status_label: if conflict_count == 0 {
            "OPTIMAL".into()
        } else {
            "ATTENTION".into()
        },
        conflict_count,
        warnings,
    }
}

pub async fn generate_ai_completion(
    provider: &str,
    api_key: &str,
    model: &str,
    prompt: &str,
    structured_json: bool,
) -> Result<String, String> {
    let (text, _, _) = crate::ai_engine::generate_ai_multimodal(
        provider,
        api_key,
        model,
        "",
        prompt,
        &[],
        structured_json,
    )
    .await?;
    Ok(text)
}

fn round_1(val: f64) -> f64 {
    if !val.is_finite() {
        return 0.0;
    }
    ((val * 10.0).round()) / 10.0
}

/// Returns fast, accurate CPU/memory telemetry reusing a persistent `sysinfo::System` probe.
pub fn system_telemetry_snapshot() -> Value {
    system_telemetry_snapshot_with_workers(&[])
}

/// Computes live host CPU, RAM, host app RSS, and summed Chromium worker process-tree RAM.
pub fn system_telemetry_snapshot_with_workers(worker_pids: &[u32]) -> Value {
    let mutex = SYSTEM_PROBE.get_or_init(|| {
        let mut s = System::new_with_specifics(
            RefreshKind::nothing()
                .with_cpu(CpuRefreshKind::everything())
                .with_memory(MemoryRefreshKind::everything()),
        );
        s.refresh_cpu_usage();
        s.refresh_memory();
        Mutex::new(s)
    });

    let self_pid = std::process::id();
    let (cpu_f64, used_mem_gb, total_mem_gb, app_ram_mb, workers_ram_mb, worker_count) =
        match mutex.lock() {
            Ok(mut sys) => {
                sys.refresh_cpu_usage();
                sys.refresh_memory();
                let c = (sys.global_cpu_usage() as f64).clamp(0.0, 100.0);
                let tot = sys.total_memory() as f64 / (1024.0 * 1024.0 * 1024.0);
                let used = sys.used_memory() as f64 / (1024.0 * 1024.0 * 1024.0);

                // Refresh process memory cleanly to report host & browser worker RAM footprint.
                let proc_kind = ProcessRefreshKind::nothing().with_memory();
                if worker_pids.is_empty() {
                    sys.refresh_processes_specifics(
                        ProcessesToUpdate::Some(&[Pid::from_u32(self_pid)]),
                        true,
                        proc_kind,
                    );
                } else {
                    sys.refresh_processes_specifics(ProcessesToUpdate::All, true, proc_kind);
                }

                let app_bytes = sys
                    .process(Pid::from_u32(self_pid))
                    .map(|p| p.memory())
                    .unwrap_or(0);

                let mut worker_bytes: u64 = 0;
                if !worker_pids.is_empty() {
                    let mut root_set: HashSet<Pid> =
                        worker_pids.iter().map(|p| Pid::from_u32(*p)).collect();
                    // Walk parent links (up to 3 levels) so Chromium renderer/GPU/utility sub-processes are included.
                    let all_procs: Vec<(Pid, Option<Pid>, u64)> = sys
                        .processes()
                        .iter()
                        .map(|(pid, proc_info)| (*pid, proc_info.parent(), proc_info.memory()))
                        .collect();
                    for _ in 0..3 {
                        let mut expanded = false;
                        for (pid, parent, _) in &all_procs {
                            if let Some(pp) = parent {
                                if root_set.contains(pp) && root_set.insert(*pid) {
                                    expanded = true;
                                }
                            }
                        }
                        if !expanded {
                            break;
                        }
                    }
                    for (pid, _, mem) in &all_procs {
                        if root_set.contains(pid) {
                            worker_bytes = worker_bytes.saturating_add(*mem);
                        }
                    }
                }

                (
                    c,
                    used,
                    tot,
                    app_bytes as f64 / (1024.0 * 1024.0),
                    worker_bytes as f64 / (1024.0 * 1024.0),
                    worker_pids.len(),
                )
            }
            Err(_) => (0.0, 0.0, 0.0, 0.0, 0.0, 0),
        };

    let mem_pct = if total_mem_gb > 0.0 {
        ((used_mem_gb / total_mem_gb) * 100.0).clamp(0.0, 100.0)
    } else {
        0.0
    };
    let ram_pressure = if mem_pct >= 88.0 {
        "critical"
    } else if mem_pct >= 75.0 {
        "elevated"
    } else {
        "normal"
    };
    let ts_ms = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis() as u64)
        .unwrap_or(0);

    json!({
        "cpuPercent": round_1(cpu_f64),
        "memoryUsedGb": round_1(used_mem_gb),
        "memoryTotalGb": round_1(total_mem_gb),
        "memoryPercent": round_1(mem_pct),
        "appRamMb": round_1(app_ram_mb),
        "browserWorkersRamMb": round_1(workers_ram_mb),
        "activeBrowserCount": worker_count,
        "ramPressure": ram_pressure,
        "timestampMs": ts_ms,
        "os": std::env::consts::OS,
        "arch": std::env::consts::ARCH,
    })
}

fn is_safe_public_webhook(raw_url: &str) -> bool {
    let Ok(parsed) = reqwest::Url::parse(raw_url) else {
        return false;
    };
    if parsed.scheme() != "https" {
        return false;
    }
    let Some(host) = parsed.host_str() else {
        return false;
    };
    let lower = host.to_ascii_lowercase();
    if matches!(lower.as_str(), "localhost" | "metadata.google.internal") || lower.ends_with(".local") {
        return false;
    }
    if let Ok(ip) = lower.parse::<IpAddr>() {
        return match ip {
            IpAddr::V4(v4) => !(v4.is_loopback() || v4.is_private() || v4.is_link_local() || v4.is_unspecified()),
            IpAddr::V6(v6) => !(v6.is_loopback() || v6.is_unspecified()),
        };
    }
    true
}

pub async fn dispatch_completion_notifications(settings: &Value, title: &str, summary: &str) {
    let client = shared_http_client();
    let tg_token = settings.get("telegram_bot_token").and_then(|v| v.as_str()).unwrap_or("").trim();
    let tg_chat = settings.get("telegram_chat_id").and_then(|v| v.as_str()).unwrap_or("").trim();
    if !tg_token.is_empty() && !tg_chat.is_empty() {
        let url = format!("https://api.telegram.org/bot{tg_token}/sendMessage");
        let _ = client
            .post(url)
            .timeout(std::time::Duration::from_secs(8))
            .json(&json!({ "chat_id": tg_chat, "text": format!("[MarketDesk] {title}\n{summary}") }))
            .send()
            .await;
    }

    let webhook = settings.get("webhook_url").and_then(|v| v.as_str()).unwrap_or("").trim();
    if is_safe_public_webhook(webhook) {
        let _ = client
            .post(webhook)
            .timeout(std::time::Duration::from_secs(8))
            .json(&json!({ "source": "MarketDesk", "title": title, "summary": summary }))
            .send()
            .await;
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn telemetry_rounds_cleanly_without_f32_artifacts() {
        assert_eq!(round_1(28.100000381469727_f64).to_string(), "28.1");
        assert_eq!(round_1(f64::NAN), 0.0);
        let snap = system_telemetry_snapshot_with_workers(&[]);
        let cpu_str = snap["cpuPercent"].to_string();
        assert!(
            cpu_str.len() <= 5,
            "Expected clean 1-decimal cpuPercent JSON, got: {cpu_str}"
        );
        assert!(snap["memoryTotalGb"].as_f64().unwrap_or(0.0) >= 0.0);
        assert!(snap["appRamMb"].as_f64().unwrap_or(-1.0) >= 0.0);
    }
}
