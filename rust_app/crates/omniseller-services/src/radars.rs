use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{SystemTime, UNIX_EPOCH};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use omniseller_core::constants::user_data_dir;

const ADMIN_BADGES: &[&str] = &[
    "admin",
    "moderator",
    "group admin",
    "group expert",
    "creator",
    "top contributor",
    "founder",
    "page manager",
    "staff",
    "host",
];

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct HuntedLead {
    pub id: String,
    #[serde(alias = "source_type")]
    pub source_type: String,
    #[serde(alias = "author_name")]
    pub author_name: String,
    #[serde(alias = "author_profile_url")]
    pub author_profile_url: String,
    #[serde(alias = "source_context")]
    pub source_context: String,
    #[serde(alias = "detected_intent_snippet")]
    pub detected_intent_snippet: String,
    #[serde(alias = "niche_keyword")]
    pub niche_keyword: String,
    #[serde(alias = "outreach_status")]
    pub outreach_status: String,
    #[serde(alias = "detected_at")]
    pub detected_at: f64,
    #[serde(alias = "contacted_at")]
    pub contacted_at: Option<f64>,
    #[serde(alias = "generated_pitch")]
    pub generated_pitch: String,
    #[serde(alias = "intent_score")]
    pub intent_score: i32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ListingVisibilityAudit {
    #[serde(alias = "listing_id")]
    pub listing_id: String,
    pub title: String,
    #[serde(alias = "account_id")]
    pub account_id: String,
    pub location: String,
    #[serde(alias = "is_indexed")]
    pub is_indexed: bool,
    pub status: String,
    #[serde(alias = "last_audited_at")]
    pub last_audited_at: f64,
    #[serde(alias = "organic_impressions")]
    pub organic_impressions: i64,
    #[serde(alias = "search_query_used")]
    pub search_query_used: String,
    #[serde(alias = "remediation_status")]
    pub remediation_status: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LeadRecoveryThread {
    #[serde(alias = "thread_id")]
    pub thread_id: String,
    #[serde(alias = "account_id")]
    pub account_id: String,
    #[serde(alias = "buyer_name")]
    pub buyer_name: String,
    #[serde(alias = "product_title")]
    pub product_title: String,
    #[serde(alias = "last_buyer_message_at")]
    pub last_buyer_message_at: f64,
    #[serde(alias = "current_touch")]
    pub current_touch: i32,
    #[serde(alias = "last_touch_sent_at")]
    pub last_touch_sent_at: f64,
    pub status: String,
    #[serde(alias = "created_at")]
    pub created_at: f64,
}

fn write_json_atomic(path: &Path, body: &str) -> Result<(), String> {
    if let Some(p) = path.parent() {
        fs::create_dir_all(p).map_err(|e| e.to_string())?;
    }
    let tmp = path.with_extension(format!("{}.tmp", Uuid::new_v4().simple()));
    fs::write(&tmp, body).map_err(|e| e.to_string())?;
    fs::rename(&tmp, path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        e.to_string()
    })
}

pub fn now_unix_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

pub fn is_admin_protected(author_name: &str, badge_text: &str, blacklist: &HashSet<String>) -> bool {
    let name_lower = author_name.trim().to_ascii_lowercase();
    if name_lower.is_empty() || blacklist.contains(&name_lower) {
        return true;
    }
    let badge_lower = badge_text.to_ascii_lowercase();
    ADMIN_BADGES.iter().any(|b| badge_lower.contains(b))
}

pub fn load_hunted_leads() -> Vec<HuntedLead> {
    load_hunted_leads_at(&user_data_dir().join("hunted_leads.json"))
}

pub fn load_hunted_leads_at(path: &Path) -> Vec<HuntedLead> {
    let Ok(raw) = fs::read_to_string(path) else { return Vec::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return Vec::new() };
    val.get("leads")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| serde_json::from_value::<HuntedLead>(x.clone()).ok())
                .collect()
        })
        .unwrap_or_default()
}

pub fn add_hunted_lead(
    author_name: &str,
    badge_text: &str,
    source_context: &str,
    snippet: &str,
    niche: &str,
) -> Result<HuntedLead, String> {
    let (added, blocked) = add_hunted_leads_batch(&[(
        author_name.to_string(),
        badge_text.to_string(),
        source_context.to_string(),
        snippet.to_string(),
        niche.to_string(),
    )])?;
    if blocked > 0 || added.is_empty() {
        return Err(format!("Blocked by Admin Whitelist Defense: {author_name}"));
    }
    Ok(added.into_iter().next().unwrap())
}

/// Inserts multiple scanned leads with a single atomic JSON write and counts admin-whitelist skips.
pub fn add_hunted_leads_batch(
    entries: &[(String, String, String, String, String)],
) -> Result<(Vec<HuntedLead>, usize), String> {
    let data_dir = user_data_dir();
    let blacklist = load_admin_blacklist(&data_dir.join("admin_blacklist.json"));
    let path = data_dir.join("hunted_leads.json");
    let mut leads = load_hunted_leads_at(&path);
    let mut inserted = Vec::new();
    let mut blocked = 0usize;

    for (author_name, badge_text, source_context, snippet, niche) in entries {
        if is_admin_protected(author_name, badge_text, &blacklist) {
            blocked += 1;
            continue;
        }
        let lead = HuntedLead {
            id: format!("lead_{}", &Uuid::new_v4().simple().to_string()[..10]),
            source_type: "group_post".into(),
            author_name: author_name.trim().to_string(),
            author_profile_url: String::new(),
            source_context: source_context.trim().to_string(),
            detected_intent_snippet: snippet.trim().to_string(),
            niche_keyword: niche.trim().to_string(),
            outreach_status: "new".into(),
            detected_at: now_unix_secs(),
            contacted_at: None,
            generated_pitch: format!(
                "Hi {}, saw you were looking for {} in {}! Happy to help if still needed.",
                author_name.trim(),
                niche.trim(),
                source_context.trim()
            ),
            intent_score: 85,
        };
        leads.insert(0, lead.clone());
        inserted.push(lead);
    }

    if !inserted.is_empty() {
        let json_str = serde_json::to_string_pretty(&json!({ "leads": leads }))
            .map_err(|e| e.to_string())?;
        write_json_atomic(&path, &json_str)?;
    }
    Ok((inserted, blocked))
}

fn load_admin_blacklist(path: &Path) -> HashSet<String> {
    let Ok(raw) = fs::read_to_string(path) else { return HashSet::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return HashSet::new() };
    val.get("admins")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| x.as_str().map(|s| s.trim().to_ascii_lowercase()))
                .collect()
        })
        .unwrap_or_default()
}

pub fn load_ghosting_audits() -> Vec<ListingVisibilityAudit> {
    let path = user_data_dir().join("ghosting_audits.json");
    let Ok(raw) = fs::read_to_string(path) else { return Vec::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return Vec::new() };
    val.get("audits")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| serde_json::from_value::<ListingVisibilityAudit>(x.clone()).ok())
                .collect()
        })
        .unwrap_or_default()
}

pub fn save_ghosting_audit(audit: ListingVisibilityAudit) -> Result<Vec<ListingVisibilityAudit>, String> {
    let path = user_data_dir().join("ghosting_audits.json");
    let mut audits = load_ghosting_audits();
    audits.retain(|a| a.listing_id != audit.listing_id);
    audits.insert(0, audit);
    let json_str = serde_json::to_string_pretty(&json!({ "audits": audits }))
        .map_err(|e| e.to_string())?;
    write_json_atomic(&path, &json_str)?;
    Ok(audits)
}

pub fn load_recovery_threads() -> Vec<LeadRecoveryThread> {
    let path: PathBuf = user_data_dir().join("lead_recovery_threads.json");
    let Ok(raw) = fs::read_to_string(path) else { return Vec::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return Vec::new() };
    val.get("threads")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| serde_json::from_value::<LeadRecoveryThread>(x.clone()).ok())
                .collect()
        })
        .unwrap_or_default()
}

pub fn save_recovery_threads(threads: &[LeadRecoveryThread]) -> Result<(), String> {
    let path: PathBuf = user_data_dir().join("lead_recovery_threads.json");
    let json_str = serde_json::to_string_pretty(&json!({ "threads": threads }))
        .map_err(|e| e.to_string())?;
    write_json_atomic(&path, &json_str)
}

/// Auto-enrolls or updates buyer inbox threads into the 2h / 24h / 48h Lead Recovery queue.
pub fn enroll_recovery_threads(
    account_id: &str,
    buyer_threads: &[(String, String)],
) -> Result<usize, String> {
    if buyer_threads.is_empty() {
        return Ok(0);
    }
    let now = chrono::Utc::now().timestamp() as f64;
    let mut existing = load_recovery_threads();
    let mut added = 0usize;
    for (buyer_name, product_title) in buyer_threads {
        let buyer = buyer_name.trim();
        if buyer.is_empty() || buyer.eq_ignore_ascii_case("buyer") {
            continue;
        }
        let title = if product_title.trim().is_empty() {
            "Marketplace item"
        } else {
            product_title.trim()
        };
        if !existing.iter().any(|t| {
            t.account_id == account_id
                && t.buyer_name.eq_ignore_ascii_case(buyer)
                && t.product_title.eq_ignore_ascii_case(title)
        }) {
            existing.push(LeadRecoveryThread {
                thread_id: format!("rec_{}", uuid::Uuid::new_v4().simple()),
                account_id: account_id.to_string(),
                buyer_name: buyer.to_string(),
                product_title: title.to_string(),
                last_buyer_message_at: now,
                current_touch: 0,
                last_touch_sent_at: now,
                status: "pending".into(),
                created_at: now,
            });
            added += 1;
        }
    }
    if added > 0 {
        save_recovery_threads(&existing)?;
    }
    Ok(added)
}

pub fn due_recovery_touch(thread: &LeadRecoveryThread, now_secs: f64) -> Option<(i32, String)> {
    if thread.status != "pending" {
        return None;
    }
    let elapsed_since_buyer = now_secs - thread.last_buyer_message_at;
    let since_last_touch = if thread.current_touch > 0 {
        now_secs - thread.last_touch_sent_at
    } else {
        elapsed_since_buyer
    };

    if thread.current_touch == 0 && elapsed_since_buyer >= 7200.0 {
        return Some((1, format!("Hi {}, just checking in on '{}'. Still available for pickup!", thread.buyer_name, thread.product_title)));
    }
    if thread.current_touch == 1 && elapsed_since_buyer >= 86400.0 && since_last_touch >= 14400.0 {
        return Some((2, format!("Quick follow-up {}, let me know if you want to schedule a viewing for '{}'.", thread.buyer_name, thread.product_title)));
    }
    if thread.current_touch == 2 && elapsed_since_buyer >= 172800.0 && since_last_touch >= 14400.0 {
        return Some((3, format!("Last check before we mark '{}' pending for another buyer — still interested?", thread.product_title)));
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn enforces_admin_whitelist_and_recovery_touch_intervals() {
        let bl = HashSet::from(["john doe".to_string()]);
        assert!(is_admin_protected("AdminUser", "Group Admin", &bl));
        assert!(is_admin_protected("John Doe", "", &bl));
        assert!(!is_admin_protected("Jane Buyer", "Member", &bl));

        let mut t = LeadRecoveryThread {
            thread_id: "t1".into(),
            account_id: "a1".into(),
            buyer_name: "Alex".into(),
            product_title: "Oak Desk".into(),
            last_buyer_message_at: 1000.0,
            current_touch: 0,
            last_touch_sent_at: 1000.0,
            status: "pending".into(),
            created_at: 1000.0,
        };
        assert!(due_recovery_touch(&t, 2000.0).is_none());
        let due = due_recovery_touch(&t, 1000.0 + 7300.0).unwrap();
        assert_eq!(due.0, 1);

        // Cooldown prevents instant touch-2 spam right after touch-1 on an old buyer thread
        t.current_touch = 1;
        t.last_touch_sent_at = 200_000.0;
        assert!(due_recovery_touch(&t, 200_100.0).is_none());

        // Serializes camelCase for React UI and parses snake_case JSON aliases safely
        let json_val = serde_json::to_value(&t).unwrap();
        assert!(json_val.get("buyerName").is_some());
        let snake_legacy: LeadRecoveryThread = serde_json::from_value(json!({
            "thread_id": "t2",
            "account_id": "a2",
            "buyer_name": "Sam",
            "product_title": "Sofa",
            "last_buyer_message_at": 100.0,
            "current_touch": 0,
            "last_touch_sent_at": 0.0,
            "status": "pending",
            "created_at": 100.0
        })).unwrap();
        assert_eq!(snake_legacy.buyer_name, "Sam");
    }
}
