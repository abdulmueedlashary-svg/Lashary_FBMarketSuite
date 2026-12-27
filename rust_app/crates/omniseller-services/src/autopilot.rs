//! Isolated Autonomous Background Auto-Inbox & Daily Autopilot State Engine (`autopilot.rs`).
//! Guarantees:
//! - Uses an isolated fast worker model (`opencode/nemotron-3.5-lightning-free` or fast fallback)
//!   and NEVER modifies `cli_active_engine` / `cli_active_model` / `cli_active_effort`!
//! - Deduplicates buyer messages via SHA-256 hash so the same message is never replied to twice.
//! - Anti-Bot-Loop Cap: max 2 auto-replies per buyer thread per rolling hour.

use std::collections::HashMap;
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use serde_json::Value;
use sha2::{Digest, Sha256};

use omniseller_core::db::Database;

use crate::cli_hub::{invoke_cli_completion_cancellable, resolve_cli_binary};
use crate::ppc::{analyze_buyer_message, validate_ai_reply};

const KEY_AUTOINBOX_CFG: &str = "auto_inbox_config_v24";
const KEY_REPLIED_HASHES: &str = "auto_inbox_replied_hashes_v24";
const KEY_AUTOINBOX_LOG: &str = "auto_inbox_activity_log_v24";

static THREAD_HOURLY_COUNTS: OnceLock<Mutex<HashMap<String, Vec<Instant>>>> = OnceLock::new();

fn rate_map() -> &'static Mutex<HashMap<String, Vec<Instant>>> {
    THREAD_HOURLY_COUNTS.get_or_init(|| Mutex::new(HashMap::new()))
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutoInboxConfig {
    pub enabled: bool,
    pub interval_minutes: u32,
    pub account_ids: Vec<String>,
    pub tone: String, // "warm_friendly" | "concise_pro" | "closer"
    pub max_replies_per_thread_hour: usize,
    pub comment_to_dm_enabled: bool,
    pub last_check_at: String,
    pub total_auto_replied: u32,
}

impl Default for AutoInboxConfig {
    fn default() -> Self {
        Self {
            enabled: false,
            interval_minutes: 5,
            account_ids: Vec::new(),
            tone: "warm_friendly".into(),
            max_replies_per_thread_hour: 2,
            comment_to_dm_enabled: true,
            last_check_at: String::new(),
            total_auto_replied: 0,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutoInboxLogItem {
    pub id: String,
    pub account_name: String,
    pub buyer_name: String,
    pub incoming_preview: String,
    pub reply_sent: String,
    pub intent: String,
    pub worker_model: String,
    pub timestamp: String,
}

pub fn load_auto_inbox_config(db: &Database) -> AutoInboxConfig {
    db.get_setting(KEY_AUTOINBOX_CFG)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default()
}

pub fn save_auto_inbox_config(
    db: &Database,
    mut cfg: AutoInboxConfig,
) -> Result<AutoInboxConfig, String> {
    cfg.interval_minutes = cfg.interval_minutes.clamp(2, 60);
    cfg.max_replies_per_thread_hour = cfg.max_replies_per_thread_hour.clamp(1, 4);
    let val: Value = serde_json::to_value(&cfg).map_err(|e| e.to_string())?;
    db.set_setting(KEY_AUTOINBOX_CFG, val)?;
    Ok(cfg)
}

pub fn load_auto_inbox_log(db: &Database) -> Vec<AutoInboxLogItem> {
    db.get_setting(KEY_AUTOINBOX_LOG)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default()
}

pub fn append_auto_inbox_log(db: &Database, entry: AutoInboxLogItem) {
    let mut items = load_auto_inbox_log(db);
    items.insert(0, entry);
    items.truncate(80);
    if let Ok(val) = serde_json::to_value(&items) {
        let _ = db.set_setting(KEY_AUTOINBOX_LOG, val);
    }
}

pub fn compute_message_dedup_hash(account_id: &str, buyer_name: &str, message_text: &str) -> String {
    let mut h = Sha256::new();
    h.update(account_id.trim().to_ascii_lowercase().as_bytes());
    h.update(b"|");
    h.update(buyer_name.trim().to_ascii_lowercase().as_bytes());
    h.update(b"|");
    h.update(message_text.trim().to_ascii_lowercase().as_bytes());
    let digest = h.finalize();
    digest[..16].iter().map(|b| format!("{b:02x}")).collect()
}

pub fn has_replied_to_hash(db: &Database, msg_hash: &str) -> bool {
    let list: Vec<String> = db
        .get_setting(KEY_REPLIED_HASHES)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default();
    list.iter().any(|h| h == msg_hash)
}

pub fn mark_replied_hash(db: &Database, msg_hash: &str) {
    let mut list: Vec<String> = db
        .get_setting(KEY_REPLIED_HASHES)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default();
    if !list.iter().any(|h| h == msg_hash) {
        list.insert(0, msg_hash.to_string());
        list.truncate(500);
        if let Ok(val) = serde_json::to_value(&list) {
            let _ = db.set_setting(KEY_REPLIED_HASHES, val);
        }
    }
}

/// Anti-bot-loop guard: allows at most `max_per_hour` replies to the same buyer thread per hour.
pub fn check_and_record_thread_rate_limit(thread_key: &str, max_per_hour: usize) -> bool {
    let cap = max_per_hour.clamp(1, 4);
    let now = Instant::now();
    let cutoff = now.checked_sub(Duration::from_secs(3600)).unwrap_or(now);
    let Ok(mut map) = rate_map().lock() else {
        return true;
    };
    let entry = map.entry(thread_key.to_ascii_lowercase()).or_default();
    entry.retain(|&t| t >= cutoff);
    if entry.len() >= cap {
        return false;
    }
    entry.push(now);
    true
}

/// Drafts an authentic, short buyer reply using an ISOLATED fast background model
/// so the user's primary Aria chat model & effort setting are NEVER touched.
pub async fn draft_isolated_auto_reply(
    db: &Database,
    buyer_name: &str,
    incoming_message: &str,
    listing_context: &str,
    tone: &str,
) -> (String, String, String) {
    let analysis = analyze_buyer_message(incoming_message);
    let intent = analysis
        .get("intent")
        .and_then(|v| v.as_str())
        .unwrap_or("general")
        .to_string();

    let system = format!(
        "You reply to Facebook Marketplace buyers on behalf of a friendly local seller. Tone: {tone}. Keep the reply under 2 short natural sentences, answer directly, invite pickup or phone call if relevant, and never mention AI or bots."
    );
    let prompt = format!(
        "Buyer: {buyer_name}\nListing: {listing_context}\nBuyer message: \"{incoming_message}\"\nWrite the exact reply message only:"
    );

    if resolve_cli_binary("opencode").is_some() {
        let fast_models = [
            "opencode/nemotron-3.5-lightning-free",
            "opencode/mimo-v2.6-flash-free",
            "opencode/deepseek-v4.1-flash-free",
        ];
        for model in fast_models {
            if let Ok(resp) = invoke_cli_completion_cancellable(
                db,
                "opencode",
                Some(model),
                Some("auto"),
                &system,
                &prompt,
                None,
                None,
            )
            .await
            {
                if let Ok(safe) = validate_ai_reply(&resp.content, "", false, false) {
                    if !safe.trim().is_empty() {
                        return (safe, intent, model.to_string());
                    }
                }
            }
        }
    }

    // Deterministic human-sounding offline fallback (case-insensitive to match ppc::analyze_buyer_message)
    let first = buyer_name.split_whitespace().next().unwrap_or("there");
    let intent_norm = intent.trim().to_ascii_lowercase();
    let reply = match intent_norm.as_str() {
        "availability" => format!("Hi {first}! Yes, it's still available. When would you like to come check it out?"),
        "price" | "price_negotiation" | "negotiation" => format!("Hey {first}, thanks for reaching out! I can work with you a little if you're able to pick it up today — what time works for you?"),
        "location" | "location_pickup" | "pickup" => format!("Hi {first}! Local pickup is available today and I can share the exact spot as soon as you're ready to head over."),
        _ => format!("Hi {first}! Thanks for messaging — yes it's available right now. Let me know if you have any questions or want to swing by today!"),
    };
    (reply, intent, "instant_local_closer".into())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn deduplicates_messages_and_enforces_anti_bot_loop_cap() {
        let dir = std::env::temp_dir().join(format!("md_auto_test_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        let h1 = compute_message_dedup_hash("acc1", "John Doe", "Is this still available?");
        let h2 = compute_message_dedup_hash("acc1", "john doe", "  is this still available? ");
        assert_eq!(h1, h2);
        assert!(!has_replied_to_hash(&db, &h1));
        mark_replied_hash(&db, &h1);
        assert!(has_replied_to_hash(&db, &h1));

        let key = format!("thread_{}", uuid::Uuid::new_v4());
        assert!(check_and_record_thread_rate_limit(&key, 2));
        assert!(check_and_record_thread_rate_limit(&key, 2));
        // 3rd reply within the same hour must be blocked to prevent bot loops!
        assert!(!check_and_record_thread_rate_limit(&key, 2));
        let _ = std::fs::remove_dir_all(&dir);
    }
}
