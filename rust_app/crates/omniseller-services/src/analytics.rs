use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;

use chrono::{Duration, Utc};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::user_data_dir;
use omniseller_core::crypto::{decrypt_data, encrypt_data};
use omniseller_core::Database;

static ANALYTICS_LOCK: Mutex<()> = Mutex::new(());

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct DayBucket {
    pub listing_published: u64,
    pub listing_drafted: u64,
    pub view: u64,
    pub inquiry: u64,
    pub phone_captured: u64,
    pub sale: u64,
}

#[derive(Debug, Clone, Default, Serialize, Deserialize)]
pub struct AnalyticsStore {
    pub days: HashMap<String, DayBucket>,
    pub updated_at: String,
}

fn analytics_path_at(base_dir: &Path) -> PathBuf {
    base_dir.join("marketplace_analytics.json")
}

pub fn load_or_seed_analytics(db: &Database) -> AnalyticsStore {
    let path = analytics_path_at(db.data_dir());
    let _guard = ANALYTICS_LOCK.lock().ok();
    if let Ok(raw) = fs::read_to_string(&path) {
        if let Ok(parsed) = serde_json::from_str::<AnalyticsStore>(&raw) {
            return parsed;
        }
    }

    // Aggregate only genuine recorded SQLite jobs & drafts (zero fabricated baseline metrics).
    let jobs = db.load_jobs(200).unwrap_or_default();
    let mut store = AnalyticsStore::default();
    for j in &jobs {
        let day = j.created_at.get(..10).unwrap_or("").to_string();
        if day.len() == 10 {
            let b = store.days.entry(day).or_default();
            b.listing_published += j.published.max(0) as u64;
            b.listing_drafted += j.requested.max(0) as u64;
        }
    }
    store.updated_at = Utc::now().to_rfc3339();
    let tmp = path.with_extension(format!("{}.tmp", uuid::Uuid::new_v4().simple()));
    if fs::write(&tmp, serde_json::to_string_pretty(&store).unwrap_or_default()).is_ok() {
        let _ = fs::rename(&tmp, &path);
    }
    store
}

pub fn record_analytics_event(event: &str, count: u64) -> Result<(), String> {
    record_analytics_event_in(&user_data_dir(), event, count)
}

pub fn record_analytics_event_in(dir: &Path, event: &str, count: u64) -> Result<(), String> {
    let path = analytics_path_at(dir);
    let _guard = ANALYTICS_LOCK.lock().map_err(|_| "Analytics lock poisoned".to_string())?;
    let mut store = if path.exists() {
        let raw = fs::read_to_string(&path).map_err(|e| format!("Failed reading analytics: {e}"))?;
        serde_json::from_str::<AnalyticsStore>(&raw).map_err(|e| format!("Corrupt analytics JSON: {e}"))?
    } else {
        AnalyticsStore::default()
    };
    let day = Utc::now().format("%Y-%m-%d").to_string();
    let entry = store.days.entry(day).or_default();
    match event {
        "listing_published" => entry.listing_published += count,
        "listing_drafted" => entry.listing_drafted += count,
        "view" => entry.view += count,
        "inquiry" => entry.inquiry += count,
        "phone_captured" => entry.phone_captured += count,
        "sale" => entry.sale += count,
        _ => {}
    }
    store.updated_at = Utc::now().to_rfc3339();
    let tmp = path.with_extension(format!("{}.tmp", uuid::Uuid::new_v4().simple()));
    fs::write(&tmp, serde_json::to_string_pretty(&store).unwrap_or_default()).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        e.to_string()
    })
}

pub fn get_30_day_analytics_summary(db: &Database) -> Value {
    let store = load_or_seed_analytics(db);
    let today = Utc::now().date_naive();
    let mut daily = Vec::new();
    let mut curr_pub = 0u64;
    let mut curr_views = 0u64;
    let mut curr_inq = 0u64;
    let mut curr_phones = 0u64;
    let mut prev_pub = 0u64;

    for i in (0..60).rev() {
        let d = (today - Duration::days(i)).format("%Y-%m-%d").to_string();
        let b = store.days.get(&d).cloned().unwrap_or_default();
        if i < 30 {
            curr_pub += b.listing_published;
            curr_views += b.view;
            curr_inq += b.inquiry;
            curr_phones += b.phone_captured;
            let conv = if b.view > 0 {
                ((b.inquiry as f64 / b.view as f64) * 10000.0).round() / 100.0
            } else {
                0.0
            };
            daily.push(json!({
                "date": d,
                "listingsPublished": b.listing_published,
                "listingsDrafted": b.listing_drafted,
                "views": b.view,
                "inquiries": b.inquiry,
                "phonesCaptured": b.phone_captured,
                "sales": b.sale,
                "conversionRatePct": conv,
            }));
        } else {
            prev_pub += b.listing_published;
        }
    }

    let growth = if prev_pub == 0 {
        if curr_pub > 0 { 100.0 } else { 0.0 }
    } else {
        (((curr_pub as f64 - prev_pub as f64) / prev_pub as f64) * 1000.0).round() / 10.0
    };
    let phone_rate = if curr_inq > 0 {
        ((curr_phones as f64 / curr_inq as f64) * 1000.0).round() / 10.0
    } else {
        0.0
    };
    let view_to_lead = if curr_views > 0 {
        ((curr_inq as f64 / curr_views as f64) * 10000.0).round() / 100.0
    } else {
        0.0
    };

    json!({
        "ok": true,
        "totalPublished": curr_pub,
        "totalViews": curr_views,
        "totalInquiries": curr_inq,
        "totalPhones": curr_phones,
        "conversionRatePct": view_to_lead,
        "phoneCaptureRatePct": phone_rate,
        "growthPct": growth,
        "recentDaily": daily.into_iter().rev().take(14).collect::<Vec<_>>().into_iter().rev().collect::<Vec<_>>(),
    })
}

#[derive(Debug, Clone, Serialize)]
#[serde(rename_all = "camelCase")]
pub struct DiagnosticCheck {
    pub name: String,
    pub passed: bool,
    pub message: String,
    pub required: bool,
}

pub fn run_system_diagnostics(db: &Database, browser_info: Value) -> Vec<DiagnosticCheck> {
    let data_dir = db.data_dir().to_path_buf();
    let probe_file = data_dir.join("diag_write_probe.tmp");
    let writable = fs::write(&probe_file, b"ok").is_ok() && {
        let _ = fs::remove_file(&probe_file);
        true
    };

    let dpapi_ok = encrypt_data("diag_dpapi")
        .map(|tok| decrypt_data(&tok) == "diag_dpapi")
        .unwrap_or(false);

    let chrome = browser_info.get("chrome").and_then(|v| v.as_str()).unwrap_or("");
    let edge = browser_info.get("edge").and_then(|v| v.as_str()).unwrap_or("");
    let ix = browser_info.get("ixbrowser").and_then(|v| v.as_str()).unwrap_or("");
    let accounts = db.load_accounts().unwrap_or_default();
    let groups = db.load_listing_groups().unwrap_or_default();
    let preflight = db.location_preflight("TX", 5).ok();
    let census_ok = preflight.as_ref().and_then(|v| v.get("statesCount")).and_then(|v| v.as_u64()).unwrap_or(0) >= 51;

    vec![
        DiagnosticCheck {
            name: "Windows Environment".into(),
            passed: cfg!(windows),
            message: if cfg!(windows) { "Windows OS detected".into() } else { "Non-Windows OS".into() },
            required: true,
        },
        DiagnosticCheck {
            name: "Data Directory Writable".into(),
            passed: writable,
            message: data_dir.display().to_string(),
            required: true,
        },
        DiagnosticCheck {
            name: "DPAPI Encryption".into(),
            passed: dpapi_ok,
            message: if dpapi_ok { "Windows CryptProtectData roundtrip passed".into() } else { "DPAPI check failed".into() },
            required: true,
        },
        DiagnosticCheck {
            name: "Chromium / Edge Browser".into(),
            passed: !chrome.is_empty() || !edge.is_empty(),
            message: if !chrome.is_empty() { chrome.into() } else if !edge.is_empty() { edge.into() } else { "No Chrome/Edge found".into() },
            required: true,
        },
        DiagnosticCheck {
            name: "iXBrowser Binary".into(),
            passed: !ix.is_empty() && Path::new(ix).is_file(),
            message: if ix.is_empty() { "Optional (not installed)".into() } else { ix.into() },
            required: false,
        },
        DiagnosticCheck {
            name: "US Census Location DB".into(),
            passed: census_ok,
            message: if census_ok { "51 US states & cities indexed in SQLite".into() } else { "Census seed incomplete".into() },
            required: true,
        },
        DiagnosticCheck {
            name: "Marketplace Accounts".into(),
            passed: !accounts.is_empty(),
            message: format!("{} account(s) stored", accounts.len()),
            required: true,
        },
        DiagnosticCheck {
            name: "Listing Groups".into(),
            passed: !groups.is_empty(),
            message: format!("{} listing group(s) configured", groups.len()),
            required: true,
        },
    ]
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_diagnostics_and_30_day_summary() {
        let dir = std::env::temp_dir().join(format!("omniseller_diag_{}", uuid::Uuid::new_v4().simple()));
        let db = Database::open_at(&dir, &dir.join("omniseller.db")).unwrap();
        let diag = run_system_diagnostics(&db, json!({ "chrome": "C:\\chrome.exe" }));
        assert!(diag.len() >= 6);
        assert!(diag.iter().find(|d| d.name == "US Census Location DB").unwrap().passed);
        let summary = get_30_day_analytics_summary(&db);
        assert_eq!(summary["ok"], true);
        let _ = fs::remove_dir_all(&dir);
    }
}
