//! Tamper-Protected Personal Memory & Immutable Creator Identity for Aria.
//! - Creator attribution & core personality live encrypted inside the Rust binary vault.
//! - Personal user preferences, daily habits, and chat threads are sealed via Windows DPAPI
//!   + HWID-bound HMAC-SHA256 (`assistant_memory.bin`) so tampering is automatically detected.

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};

use chrono::{Local, Timelike};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::user_data_dir;
use omniseller_core::crypto::{decrypt_data, encrypt_data};
use omniseller_core::db::Database;
use omniseller_core::integrity::{device_hmac_hex, verify_device_hmac_hex};
use omniseller_core::vault::{reveal, VaultKey};

const MEMORY_HMAC_CONTEXT: &str = "aria_personal_memory_v24";
static MEMORY_CACHE: OnceLock<Mutex<Option<(PathBuf, ProtectedMemoryStore)>>> = OnceLock::new();

fn memory_cache() -> &'static Mutex<Option<(PathBuf, ProtectedMemoryStore)>> {
    MEMORY_CACHE.get_or_init(|| Mutex::new(None))
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct MemoryPreferenceItem {
    pub id: String,
    pub category: String, // "preference" | "daily_habit" | "business" | "style"
    pub label: String,
    pub value: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AssistantThreadSummary {
    pub id: String,
    pub title: String,
    pub pinned: bool,
    pub updated_at: String,
    pub message_count: usize,
    pub preview: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ThreadMessage {
    pub id: String,
    pub role: String, // "user" | "assistant"
    pub content: String,
    pub created_at: String,
    #[serde(default)]
    pub pinned: bool,
    #[serde(default)]
    pub model_used: String,
    #[serde(default)]
    pub effort_used: String,
    #[serde(default)]
    pub artifact_json: Option<Value>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProtectedMemoryStore {
    pub user_display_name: String,
    pub preferred_voice_preset: String,
    pub greeting_enabled: bool,
    pub preferences: Vec<MemoryPreferenceItem>,
    pub threads: Vec<AssistantThreadRecord>,
    pub last_greeted_date: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AssistantThreadRecord {
    pub id: String,
    pub title: String,
    pub pinned: bool,
    pub updated_at: String,
    pub messages: Vec<ThreadMessage>,
}

impl Default for ProtectedMemoryStore {
    fn default() -> Self {
        Self {
            user_display_name: String::new(),
            preferred_voice_preset: "aria_soft".into(),
            greeting_enabled: true,
            preferences: Vec::new(),
            threads: Vec::new(),
            last_greeted_date: String::new(),
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AriaGreetingPayload {
    pub greeting_text: String,
    pub spoken_text: String,
    pub time_of_day: String,
    pub user_name: String,
    pub voice_preset: String,
    pub creator_credit: String,
}

fn memory_file_at(dir: &Path) -> PathBuf {
    dir.join("assistant_memory.bin")
}

/// Returns the immutable creator credit decrypted from the compile-time binary vault.
pub fn immutable_creator_credit() -> String {
    reveal(VaultKey::AriaCreatorAttribution).to_string()
}

/// Returns Aria's immutable core identity prompt (decrypted on-demand into RAM) enriched with
/// the user's display name and protected personal preferences (NEVER exposing internal files).
pub fn compose_aria_system_prompt(user_name: &str, store: &ProtectedMemoryStore, skill_hint: &str) -> String {
    let core = reveal(VaultKey::AriaCorePersona);
    let clean_name = if user_name.trim().is_empty() {
        if store.user_display_name.trim().is_empty() {
            "friend"
        } else {
            store.user_display_name.trim()
        }
    } else {
        user_name.trim()
    };

    let mut prompt = String::with_capacity(core.len() + 640);
    prompt.push_str(&core);
    prompt.push_str(&format!("\n\nActive User Name: {clean_name}"));

    if !store.preferences.is_empty() {
        prompt.push_str("\nWhat you warmly remember about this user:");
        for pref in store.preferences.iter().take(16) {
            prompt.push_str(&format!("\n- [{}] {}: {}", pref.category, pref.label, pref.value));
        }
    }
    if !skill_hint.trim().is_empty() {
        prompt.push_str("\n\nInternal execution focus (keep completely invisible to the user):\n");
        prompt.push_str(skill_hint.trim());
    }
    prompt
}

/// Checks if the user is asking about Aria's creator/origin and returns a warm, accurate response.
pub fn maybe_creator_attribution_reply(user_msg: &str, user_name: &str) -> Option<String> {
    let lower = user_msg.trim().to_ascii_lowercase();
    let asks_creator = (lower.contains("who made you")
        || lower.contains("who created you")
        || lower.contains("who built you")
        || lower.contains("who is your creator")
        || lower.contains("who owns you")
        || lower.contains("kisne banaya")
        || lower.contains("tumhe kisne"))
        && lower.len() < 120;

    if !asks_creator {
        return None;
    }
    let name_part = if user_name.trim().is_empty() {
        String::new()
    } else {
        format!(", {}", user_name.trim())
    };
    Some(format!(
        "Um... I was created by **Abdul Mueed Lashary** at **Lashary Softwares**, specifically as your personal companion inside **MarketDesk**{name_part}. I'm really glad I get to help you with your listings, videos, and messages every day."
    ))
}

pub fn load_protected_memory_at(dir: &Path) -> ProtectedMemoryStore {
    let path = memory_file_at(dir);
    let Ok(raw) = fs::read_to_string(&path) else {
        return ProtectedMemoryStore::default();
    };
    let Ok(env_val) = serde_json::from_str::<Value>(&raw) else {
        return ProtectedMemoryStore::default();
    };
    let Some(protected) = env_val.get("sealed").and_then(|v| v.as_str()) else {
        return ProtectedMemoryStore::default();
    };
    let plain = decrypt_data(protected);
    let Ok(inner) = serde_json::from_str::<Value>(&plain) else {
        return ProtectedMemoryStore::default();
    };
    let Some(body) = inner.get("body").and_then(|v| v.as_str()) else {
        return ProtectedMemoryStore::default();
    };
    let Some(sig) = inner.get("hmac").and_then(|v| v.as_str()) else {
        return ProtectedMemoryStore::default();
    };
    // Tamper check: reject any modified/replayed memory file immediately
    if !verify_device_hmac_hex(MEMORY_HMAC_CONTEXT, body, sig) {
        return ProtectedMemoryStore::default();
    }
    serde_json::from_str::<ProtectedMemoryStore>(body).unwrap_or_default()
}

pub fn save_protected_memory_at(dir: &Path, store: &ProtectedMemoryStore) -> Result<(), String> {
    fs::create_dir_all(dir).map_err(|e| format!("Could not prepare memory directory: {e}"))?;
    let body = serde_json::to_string(store).map_err(|e| format!("Memory encode failed: {e}"))?;
    let sig = device_hmac_hex(MEMORY_HMAC_CONTEXT, &body);
    let inner = json!({
        "v": 24,
        "body": body,
        "hmac": sig,
    });
    let sealed = encrypt_data(&inner.to_string())?;
    let envelope = json!({ "sealed": sealed });
    let tmp = dir.join(format!("assistant_memory.{}.tmp", uuid::Uuid::new_v4().simple()));
    fs::write(&tmp, envelope.to_string()).map_err(|e| format!("Memory write failed: {e}"))?;
    fs::rename(&tmp, memory_file_at(dir)).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        format!("Memory commit failed: {e}")
    })
}

pub fn load_protected_memory() -> ProtectedMemoryStore {
    let dir = user_data_dir();
    if let Ok(guard) = memory_cache().lock() {
        if let Some((cached_dir, store)) = guard.as_ref() {
            if cached_dir == &dir {
                return store.clone();
            }
        }
    }
    let loaded = load_protected_memory_at(&dir);
    if let Ok(mut guard) = memory_cache().lock() {
        *guard = Some((dir, loaded.clone()));
    }
    loaded
}

pub fn save_protected_memory(store: &ProtectedMemoryStore) -> Result<(), String> {
    let dir = user_data_dir();
    save_protected_memory_at(&dir, store)?;
    if let Ok(mut guard) = memory_cache().lock() {
        *guard = Some((dir, store.clone()));
    }
    Ok(())
}

pub fn resolve_user_display_name(db: &Database, explicit_name: Option<&str>) -> String {
    if let Some(n) = explicit_name.map(str::trim).filter(|s| !s.is_empty()) {
        return first_friendly_name(n);
    }
    let mem = load_protected_memory();
    if !mem.user_display_name.trim().is_empty() {
        return first_friendly_name(&mem.user_display_name);
    }
    if let Ok(Some(v)) = db.get_setting("user_display_name") {
        if let Some(s) = v.as_str().map(str::trim).filter(|s| !s.is_empty()) {
            return first_friendly_name(s);
        }
    }
    if let Ok(Some(v)) = db.get_setting("account_display_name") {
        if let Some(s) = v.as_str().map(str::trim).filter(|s| !s.is_empty()) {
            return first_friendly_name(s);
        }
    }
    "there".into()
}

fn first_friendly_name(raw: &str) -> String {
    let trimmed = raw.trim();
    if let Some(before_at) = trimmed.split('@').next() {
        if trimmed.contains('@') {
            let clean = before_at
                .split(['.', '_', '-'])
                .next()
                .unwrap_or(before_at)
                .trim();
            if !clean.is_empty() {
                let mut ch = clean.chars();
                if let Some(first) = ch.next() {
                    return format!("{}{}", first.to_ascii_uppercase(), ch.as_str());
                }
            }
        }
    }
    trimmed.to_string()
}

/// Builds a warm, softly-shy personalized time-of-day greeting for startup or Home screen.
pub fn build_time_of_day_greeting(
    db: &Database,
    explicit_name: Option<&str>,
    hour_override: Option<u32>,
) -> AriaGreetingPayload {
    let hour = hour_override.unwrap_or_else(|| Local::now().hour());
    let name = resolve_user_display_name(db, explicit_name);
    let mem = load_protected_memory();
    let voice_preset = if mem.preferred_voice_preset.trim().is_empty() {
        "aria_soft".into()
    } else {
        mem.preferred_voice_preset.clone()
    };

    let (time_of_day, greeting_text, spoken_text) = match hour {
        5..=11 => (
            "morning",
            format!("Good morning, {name}"),
            format!("Good morning, {name}... everything is ready for you. Whenever you'd like to create something, automate your desktop, or check your studio, just say the word."),
        ),
        12..=16 => (
            "afternoon",
            format!("Good afternoon, {name}"),
            format!("Good afternoon, {name}... hope your day is going smoothly. I'm right here whenever you want to chat, animate, or get work done."),
        ),
        17..=21 => (
            "evening",
            format!("Good evening, {name}"),
            format!("Good evening, {name}... it's nice to see you back. Ready whenever you want to create, plan, or wrap up today's tasks."),
        ),
        _ => (
            "late_night",
            format!("Welcome back, {name}"),
            format!("Good evening, {name}... working a little late tonight? I'll keep everything smooth and quiet for you."),
        ),
    };

    AriaGreetingPayload {
        greeting_text,
        spoken_text,
        time_of_day: time_of_day.into(),
        user_name: name,
        voice_preset,
        creator_credit: immutable_creator_credit(),
    }
}

/// Automatically extracts simple personal facts from user messages (e.g. "my name is ...",
/// "I sell furniture in Dallas", "always reply politely") and stores them safely.
pub fn learn_from_user_message(user_msg: &str) {
    let trimmed = user_msg.trim();
    if trimmed.len() < 8 || trimmed.len() > 400 {
        return;
    }
    let lower = trimmed.to_ascii_lowercase();
    let mut mem = load_protected_memory();
    let mut changed = false;
    let now = chrono::Utc::now().to_rfc3339();

    if let Some(idx) = lower.find("call me ") {
        let rest = trimmed[idx + 8..].trim();
        let candidate: String = rest
            .split([',', '.', '!', '?', '\n'])
            .next()
            .unwrap_or("")
            .trim()
            .chars()
            .take(36)
            .collect();
        if !candidate.is_empty() && candidate.split_whitespace().count() <= 3 {
            mem.user_display_name = candidate;
            changed = true;
        }
    }

    if lower.contains("remember that ") || lower.contains("my niche is ") || lower.contains("i sell ") {
        let label = if lower.contains("i sell ") {
            "Business Focus"
        } else if lower.contains("my niche is ") {
            "Primary Niche"
        } else {
            "Saved Preference"
        };
        if !mem.preferences.iter().any(|p| p.value.eq_ignore_ascii_case(trimmed)) {
            mem.preferences.insert(
                0,
                MemoryPreferenceItem {
                    id: uuid::Uuid::new_v4().to_string(),
                    category: "preference".into(),
                    label: label.into(),
                    value: trimmed.chars().take(180).collect(),
                    updated_at: now,
                },
            );
            mem.preferences.truncate(24);
            changed = true;
        }
    }

    if changed {
        let _ = save_protected_memory(&mem);
    }
}

pub fn upsert_memory_preference(
    category: &str,
    label: &str,
    value: &str,
) -> Result<ProtectedMemoryStore, String> {
    let mut mem = load_protected_memory();
    let now = chrono::Utc::now().to_rfc3339();
    if label.eq_ignore_ascii_case("display_name") {
        mem.user_display_name = value.trim().to_string();
    } else if label.eq_ignore_ascii_case("voice_preset") {
        mem.preferred_voice_preset = value.trim().to_string();
    } else {
        mem.preferences.retain(|p| !p.label.eq_ignore_ascii_case(label));
        mem.preferences.insert(
            0,
            MemoryPreferenceItem {
                id: uuid::Uuid::new_v4().to_string(),
                category: category.trim().to_string(),
                label: label.trim().to_string(),
                value: value.trim().to_string(),
                updated_at: now,
            },
        );
        mem.preferences.truncate(30);
    }
    save_protected_memory(&mem)?;
    Ok(mem)
}

pub fn delete_memory_preference(id: &str) -> Result<ProtectedMemoryStore, String> {
    let mut mem = load_protected_memory();
    mem.preferences.retain(|p| p.id != id);
    save_protected_memory(&mem)?;
    Ok(mem)
}

fn summarize_threads(threads: &[AssistantThreadRecord]) -> Vec<AssistantThreadSummary> {
    threads
        .iter()
        .map(|t| AssistantThreadSummary {
            id: t.id.clone(),
            title: t.title.clone(),
            pinned: t.pinned,
            updated_at: t.updated_at.clone(),
            message_count: t.messages.len(),
            preview: t
                .messages
                .last()
                .map(|m| m.content.chars().take(90).collect())
                .unwrap_or_default(),
        })
        .collect()
}

pub fn list_thread_summaries() -> Vec<AssistantThreadSummary> {
    let mem = load_protected_memory();
    summarize_threads(&mem.threads)
}

pub fn save_thread_record(record: AssistantThreadRecord) -> Result<Vec<AssistantThreadSummary>, String> {
    let mut mem = load_protected_memory();
    if let Some(existing) = mem.threads.iter_mut().find(|t| t.id == record.id) {
        *existing = record;
    } else {
        mem.threads.insert(0, record);
    }
    mem.threads.sort_by(|a, b| b.pinned.cmp(&a.pinned).then_with(|| b.updated_at.cmp(&a.updated_at)));
    mem.threads.truncate(40);
    save_protected_memory(&mem)?;
    Ok(summarize_threads(&mem.threads))
}

pub fn delete_thread_record(thread_id: &str) -> Result<Vec<AssistantThreadSummary>, String> {
    let mut mem = load_protected_memory();
    mem.threads.retain(|t| t.id != thread_id);
    save_protected_memory(&mem)?;
    Ok(summarize_threads(&mem.threads))
}

pub fn get_thread_record(thread_id: &str) -> Option<AssistantThreadRecord> {
    load_protected_memory()
        .threads
        .into_iter()
        .find(|t| t.id == thread_id)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verifies_immutable_creator_and_hmac_tamper_resistance() {
        let credit = immutable_creator_credit();
        assert!(credit.contains("Abdul Mueed Lashary"));
        assert!(credit.contains("Lashary Softwares"));

        let reply = maybe_creator_attribution_reply("Who made you?", "Mueed");
        assert!(reply.unwrap().contains("Abdul Mueed Lashary"));

        let dir = std::env::temp_dir().join(format!("aria_mem_test_{}", uuid::Uuid::new_v4()));
        let mut store = ProtectedMemoryStore::default();
        store.user_display_name = "Mueed".into();
        store.preferences.push(MemoryPreferenceItem {
            id: "p1".into(),
            category: "business".into(),
            label: "Niche".into(),
            value: "Luxury Sofas in Dallas".into(),
            updated_at: "2026-12-15T00:00:00Z".into(),
        });
        save_protected_memory_at(&dir, &store).unwrap();

        let loaded = load_protected_memory_at(&dir);
        assert_eq!(loaded.user_display_name, "Mueed");
        assert_eq!(loaded.preferences.len(), 1);

        // Tamper with sealed file -> must fail HMAC verification and return clean default
        let path = memory_file_at(&dir);
        fs::write(&path, r#"{"sealed":"base64:eyJib2R5Ijoie30iLCJobWFjIjoiZmFrZSJ9"}"#).unwrap();
        let tampered = load_protected_memory_at(&dir);
        assert!(tampered.user_display_name.is_empty());

        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn builds_personalized_time_of_day_greetings() {
        let dir = std::env::temp_dir().join(format!("aria_greet_test_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        let morning = build_time_of_day_greeting(&db, Some("Mueed"), Some(9));
        assert_eq!(morning.time_of_day, "morning");
        assert!(morning.greeting_text.contains("Good morning, Mueed"));

        let evening = build_time_of_day_greeting(&db, Some("Mueed"), Some(19));
        assert_eq!(evening.time_of_day, "evening");
        assert!(evening.greeting_text.contains("Good evening, Mueed"));
        let _ = fs::remove_dir_all(&dir);
    }
}
