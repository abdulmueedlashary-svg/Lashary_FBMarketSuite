use std::collections::{HashMap, HashSet};
use std::fs;
use std::io::Read;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::{Duration, Instant};

use chrono::Utc;
use flate2::read::GzDecoder;
use rusqlite::{params, Connection, OptionalExtension};
use serde_json::{json, Value};
use uuid::Uuid;

use crate::constants::user_data_dir;
use crate::crypto::{clear_decrypt_cache, decrypt_data, encrypt_data};
use crate::models::{
    AccountSaveRequest, AccountSummary, CampaignRecord, DashboardMetrics, JobRecord,
    ListingGroupSummary, ScheduleRecord,
};
use crate::security::{mask_proxy_display, redact_sensitive_text, validate_local_path};

const SCHEMA_STATEMENTS: &[&str] = &[
    r#"
    CREATE TABLE IF NOT EXISTS accounts (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        sub_name TEXT NOT NULL DEFAULT 'Default',
        login_method TEXT NOT NULL DEFAULT 'auto',
        username TEXT,
        password TEXT,
        cookies_json TEXT,
        c_user TEXT,
        two_factor_secret TEXT,
        group_name TEXT NOT NULL DEFAULT 'Default Group',
        profile_dir TEXT,
        preferred_browser TEXT NOT NULL DEFAULT 'auto',
        browser_path TEXT,
        ix_profile_id TEXT,
        status TEXT NOT NULL DEFAULT 'Active',
        last_used TEXT,
        proxy TEXT,
        payload_json TEXT NOT NULL DEFAULT '{}',
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS listing_groups (
        listing_type TEXT NOT NULL,
        name TEXT NOT NULL,
        payload_json TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (listing_type, name)
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS assignments (
        account_id TEXT PRIMARY KEY,
        group_name TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS account_groups (
        name TEXT PRIMARY KEY,
        position INTEGER NOT NULL DEFAULT 0
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS campaigns (
        id TEXT PRIMARY KEY,
        payload_json TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS drafts (
        id TEXT PRIMARY KEY,
        listing_type TEXT NOT NULL DEFAULT 'item',
        payload_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS facebook_drafts (
        id TEXT PRIMARY KEY,
        batch_id TEXT NOT NULL DEFAULT '',
        account_id TEXT NOT NULL DEFAULT '',
        product_index INTEGER NOT NULL DEFAULT 0,
        product_title TEXT NOT NULL DEFAULT '',
        facebook_draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_url TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'DRAFT_CREATED',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        retry_count INTEGER NOT NULL DEFAULT 0,
        failure_reason TEXT NOT NULL DEFAULT '',
        state_history_json TEXT NOT NULL DEFAULT '[]',
        payload_json TEXT NOT NULL DEFAULT '{}'
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY,
        account_id TEXT,
        job_type TEXT NOT NULL DEFAULT '',
        assignment TEXT NOT NULL DEFAULT '',
        draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_id TEXT NOT NULL DEFAULT '',
        facebook_draft_url TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'ready',
        message TEXT NOT NULL DEFAULT '',
        details_json TEXT NOT NULL DEFAULT '{}',
        technical_error TEXT NOT NULL DEFAULT '',
        actions INTEGER NOT NULL DEFAULT 0,
        evidence_path TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS execution_logs (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        ts TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        level TEXT NOT NULL DEFAULT 'INFO',
        category TEXT NOT NULL DEFAULT 'general',
        message TEXT NOT NULL,
        context_json TEXT NOT NULL DEFAULT '{}'
    )
    "#,
    "CREATE INDEX IF NOT EXISTS idx_jobs_account ON jobs(account_id)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_status ON jobs(status)",
    "CREATE INDEX IF NOT EXISTS idx_jobs_created_at ON jobs(created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_logs_ts ON execution_logs(ts)",
    "CREATE INDEX IF NOT EXISTS idx_drafts_type ON drafts(listing_type)",
    "CREATE INDEX IF NOT EXISTS idx_drafts_updated_at ON drafts(listing_type, updated_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_fb_drafts_batch ON facebook_drafts(batch_id)",
    "CREATE INDEX IF NOT EXISTS idx_fb_drafts_acc_status ON facebook_drafts(account_id, status)",
    r#"
    CREATE TABLE IF NOT EXISTS location_countries (
        country_id TEXT PRIMARY KEY,
        country_name TEXT NOT NULL,
        iso2 TEXT NOT NULL,
        iso3 TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'active',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS location_states (
        state_id TEXT PRIMARY KEY,
        country_id TEXT NOT NULL REFERENCES location_countries(country_id),
        state_name TEXT NOT NULL,
        state_code TEXT NOT NULL,
        state_fips TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS location_cities (
        city_id TEXT PRIMARY KEY,
        state_id TEXT NOT NULL REFERENCES location_states(state_id),
        country_id TEXT NOT NULL DEFAULT 'US',
        city_name TEXT NOT NULL,
        normalized_name TEXT NOT NULL,
        state_code TEXT NOT NULL,
        state_fips TEXT NOT NULL,
        place_fips TEXT NOT NULL,
        population INTEGER NOT NULL DEFAULT 0,
        population_year INTEGER NOT NULL DEFAULT 2025,
        population_rank INTEGER NOT NULL DEFAULT 0,
        population_source TEXT NOT NULL DEFAULT 'US Census Bureau',
        population_vintage TEXT NOT NULL DEFAULT '2025',
        population_date TEXT NOT NULL DEFAULT '2025-07-01',
        latitude REAL,
        longitude REAL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS facebook_location_resolutions (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        city_id TEXT,
        search_query TEXT NOT NULL,
        facebook_location_id TEXT,
        facebook_city_page_id TEXT,
        facebook_canonical_slug TEXT,
        facebook_display_name TEXT NOT NULL,
        last_verified_at TEXT NOT NULL,
        verification_status TEXT NOT NULL DEFAULT 'verified'
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS campaign_location_settings (
        campaign_id TEXT PRIMARY KEY,
        location_mode TEXT NOT NULL DEFAULT 'STRUCTURED',
        country_id TEXT NOT NULL DEFAULT 'US',
        state_id TEXT,
        city_targeting_mode TEXT NOT NULL DEFAULT 'AUTOMATIC',
        selected_city_ids_json TEXT NOT NULL DEFAULT '[]',
        custom_location_text TEXT NOT NULL DEFAULT '',
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    r#"
    CREATE TABLE IF NOT EXISTS listing_location_assignments (
        listing_id TEXT PRIMARY KEY,
        campaign_id TEXT NOT NULL DEFAULT '',
        account_id TEXT NOT NULL DEFAULT '',
        location_record_id TEXT,
        country_id TEXT NOT NULL DEFAULT 'US',
        state_id TEXT NOT NULL DEFAULT '',
        city_id TEXT,
        country_name TEXT NOT NULL DEFAULT 'United States',
        state_name TEXT NOT NULL DEFAULT '',
        state_code TEXT NOT NULL DEFAULT '',
        city_name TEXT NOT NULL DEFAULT '',
        population INTEGER NOT NULL DEFAULT 0,
        population_rank INTEGER NOT NULL DEFAULT 0,
        location_mode TEXT NOT NULL DEFAULT 'STRUCTURED',
        facebook_location_id TEXT,
        facebook_city_page_id TEXT,
        facebook_canonical_slug TEXT,
        location_resolution_status TEXT NOT NULL DEFAULT 'PENDING',
        assigned_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    )
    "#,
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_state_pop ON location_cities(state_id, population DESC, normalized_name ASC)",
    "CREATE INDEX IF NOT EXISTS idx_loc_cities_code_pop ON location_cities(state_code, population DESC, normalized_name ASC)",
    "CREATE INDEX IF NOT EXISTS idx_fb_drafts_updated ON facebook_drafts(updated_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_lookup ON facebook_location_resolutions(city_id, last_verified_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_fb_loc_res_query_nocase ON facebook_location_resolutions(search_query COLLATE NOCASE)",
];

const SENSITIVE_SETTING_KEYS: &[&str] = &[
    "gemini_api_key",
    "openai_api_key",
    "anthropic_api_key",
    "claude_api_key",
    "deepseek_api_key",
    "elevenlabs_api_key",
    "groq_api_key",
    "grok_api_key",
    "ai_api_key",
    "openrouter_api_key",
    "github_models_token",
    "cloudflare_api_token",
    "custom_ai_api_key",
    "sms_api_key",
    "global_proxy",
    "telegram_bot_token",
    "webhook_secret",
];

#[derive(Debug, Clone)]
pub struct DecryptedAccount {
    pub id: String,
    pub name: String,
    pub login_method: String,
    pub username: String,
    pub password: String,
    pub cookies: String,
    pub c_user: String,
    pub two_factor_secret: String,
    pub group: String,
    pub profile_dir: String,
    pub preferred_browser: String,
    pub browser_path: String,
    pub status: String,
    pub proxy: String,
    pub proxy_type: String,
    pub proxy_enabled: bool,
}

#[derive(Debug, Clone, serde::Serialize)]
#[serde(rename_all = "camelCase")]
pub struct StorageReport {
    pub total_bytes: u64,
    pub summary: String,
    pub profiles_bytes: u64,
    pub logs_bytes: u64,
    pub temp_bytes: u64,
    pub db_bytes: u64,
}

pub struct Database {
    conn: Mutex<Connection>,
    file_io_lock: Mutex<()>,
    storage_cache: Mutex<Option<(Instant, StorageReport)>>,
    data_dir: PathBuf,
    db_path: PathBuf,
}

impl Database {
    pub fn open_default() -> Result<Self, String> {
        let dir = user_data_dir();
        Self::open_at(&dir, &dir.join("omniseller.db"))
    }

    pub fn open_at(data_dir: &Path, db_path: &Path) -> Result<Self, String> {
        if let Some(parent) = db_path.parent() {
            fs::create_dir_all(parent).map_err(|e| format!("Failed creating DB dir: {e}"))?;
        }
        let conn = Connection::open(db_path).map_err(|e| format!("Failed opening SQLite DB: {e}"))?;
        conn.execute_batch(
            "PRAGMA journal_mode=WAL;
             PRAGMA synchronous=NORMAL;
             PRAGMA busy_timeout=5000;
             PRAGMA foreign_keys=ON;
             PRAGMA temp_store=MEMORY;
             PRAGMA cache_size=-16000;",
        )
        .map_err(|e| format!("Failed configuring SQLite pragmas: {e}"))?;

        for stmt in SCHEMA_STATEMENTS {
            conn.execute_batch(stmt)
                .map_err(|e| format!("Schema init error: {e}"))?;
        }

        // Ensure default account group exists.
        conn.execute(
            "INSERT OR IGNORE INTO account_groups (name, position) VALUES ('Default Group', 0)",
            [],
        )
        .map_err(|e| e.to_string())?;

        // Run versioned Atelier v2 SQLite migrations (`PRAGMA user_version`).
        crate::atelier_store::run_atelier_migrations(&conn)?;

        seed_census_locations_if_empty(&conn)?;

        Ok(Self {
            conn: Mutex::new(conn),
            file_io_lock: Mutex::new(()),
            storage_cache: Mutex::new(None),
            data_dir: data_dir.to_path_buf(),
            db_path: db_path.to_path_buf(),
        })
    }

    pub fn data_dir(&self) -> &Path {
        &self.data_dir
    }

    pub(crate) fn conn_lock(&self) -> Result<std::sync::MutexGuard<'_, Connection>, String> {
        self.conn.lock().map_err(|_| "DB lock poisoned".to_string())
    }

    pub fn load_accounts(&self) -> Result<Vec<AccountSummary>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare(
                "SELECT id, name, sub_name, login_method, username, cookies_json, c_user, group_name,
                        profile_dir, preferred_browser, browser_path, status, last_used, proxy, payload_json
                 FROM accounts ORDER BY rowid ASC",
            )
            .map_err(|e| e.to_string())?;

        let rows = stmt
            .query_map([], |row| {
                let payload_str: String = row.get(14)?;
                let payload: Value = serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({}));
                let enc_cookies: String = row.get::<_, Option<String>>(5)?.unwrap_or_default();
                let enc_proxy: String = row.get::<_, Option<String>>(13)?.unwrap_or_default();
                let enc_c_user: String = row.get::<_, Option<String>>(6)?.unwrap_or_default();
                let dec_proxy = decrypt_data(&enc_proxy);
                let dec_c_user = decrypt_data(&enc_c_user);
                let status: String = row.get(11)?;
                let st_lower = status.trim().to_ascii_lowercase();
                let blocked = matches!(
                    st_lower.as_str(),
                    "login required" | "checkpoint" | "restricted" | "suspended" | "disabled"
                );
                let ready = !blocked && (st_lower == "active" || st_lower == "ready" || !enc_cookies.trim().is_empty());

                let proxy_type = payload
                    .get("proxy_type")
                    .or_else(|| payload.get("proxyType"))
                    .and_then(|v| v.as_str())
                    .unwrap_or("SOCKS5")
                    .to_string();
                let proxy_enabled = payload
                    .get("proxy_enabled")
                    .or_else(|| payload.get("proxyEnabled"))
                    .and_then(|v| v.as_bool())
                    .unwrap_or(!dec_proxy.trim().is_empty());

                let restriction = payload
                    .get("restriction")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();

                Ok(AccountSummary {
                    id: row.get(0)?,
                    name: row.get(1)?,
                    sub_name: row.get(2)?,
                    login_method: row.get(3)?,
                    username: row.get::<_, Option<String>>(4)?.unwrap_or_default(),
                    c_user: dec_c_user,
                    group: row.get(7)?,
                    profile_dir: row.get::<_, Option<String>>(8)?.unwrap_or_default(),
                    preferred_browser: row.get(9)?,
                    browser_path: row.get::<_, Option<String>>(10)?.unwrap_or_default(),
                    status,
                    last_activity: row.get::<_, Option<String>>(12)?.unwrap_or_default(),
                    proxy: mask_proxy_display(&dec_proxy),
                    proxy_type,
                    proxy_enabled,
                    ready,
                    blocked,
                    restriction,
                    has_saved_cookies: !enc_cookies.trim().is_empty(),
                })
            })
            .map_err(|e| e.to_string())?;

        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn get_decrypted_account(&self, account_id: &str) -> Result<Option<DecryptedAccount>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let row = conn
            .query_row(
                "SELECT id, name, login_method, username, password, cookies_json, c_user, two_factor_secret,
                        group_name, profile_dir, preferred_browser, browser_path, status, proxy, payload_json
                 FROM accounts WHERE id = ?",
                params![account_id],
                |row| {
                    let payload_str: String = row.get(14)?;
                    let payload: Value = serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({}));
                    let raw_proxy = row.get::<_, Option<String>>(13)?.unwrap_or_default();
                    let dec_proxy = decrypt_data(&raw_proxy);
                    let proxy_type = payload
                        .get("proxy_type")
                        .or_else(|| payload.get("proxyType"))
                        .and_then(|v| v.as_str())
                        .unwrap_or("SOCKS5")
                        .to_string();
                    let proxy_enabled = payload
                        .get("proxy_enabled")
                        .or_else(|| payload.get("proxyEnabled"))
                        .and_then(|v| v.as_bool())
                        .unwrap_or(!dec_proxy.trim().is_empty());

                    Ok(DecryptedAccount {
                        id: row.get(0)?,
                        name: row.get(1)?,
                        login_method: row.get(2)?,
                        username: row.get::<_, Option<String>>(3)?.unwrap_or_default(),
                        password: decrypt_data(&row.get::<_, Option<String>>(4)?.unwrap_or_default()),
                        cookies: decrypt_data(&row.get::<_, Option<String>>(5)?.unwrap_or_default()),
                        c_user: decrypt_data(&row.get::<_, Option<String>>(6)?.unwrap_or_default()),
                        two_factor_secret: decrypt_data(&row.get::<_, Option<String>>(7)?.unwrap_or_default()),
                        group: row.get(8)?,
                        profile_dir: row.get::<_, Option<String>>(9)?.unwrap_or_default(),
                        preferred_browser: row.get(10)?,
                        browser_path: row.get::<_, Option<String>>(11)?.unwrap_or_default(),
                        status: row.get(12)?,
                        proxy: dec_proxy,
                        proxy_type,
                        proxy_enabled,
                    })
                },
            )
            .optional()
            .map_err(|e| e.to_string())?;
        Ok(row)
    }

    pub fn save_account(&self, req: AccountSaveRequest) -> Result<AccountSummary, String> {
        let name = req.name.trim().to_string();
        if name.is_empty() {
            return Err("Account name is required.".to_string());
        }

        let existing = match req.id.as_deref() {
            Some(id) if !id.trim().is_empty() => self.get_decrypted_account(id.trim())?,
            _ => None,
        };

        let acc_id = existing
            .as_ref()
            .map(|e| e.id.clone())
            .or_else(|| req.id.filter(|s| !s.trim().is_empty()))
            .unwrap_or_else(|| format!("acc_{}", &Uuid::new_v4().simple().to_string()[..10]));

        if let Some(ref bpath) = req.browser_path {
            if !bpath.trim().is_empty() {
                validate_local_path(bpath, "Browser path", Some(&[".exe"]), false)?;
            }
        }
        if let Some(ref pdir) = req.profile_dir {
            if !pdir.trim().is_empty() {
                validate_local_path(pdir, "Profile directory", None, false)?;
            }
        }

        let resolve_secret = |incoming: Option<&str>, prior: Option<&str>| -> String {
            match incoming {
                Some(s) if !s.contains("[redacted]") && !s.contains("[encrypted-proxy]") => s.trim().to_string(),
                _ => prior.unwrap_or("").to_string(),
            }
        };

        let raw_pw = resolve_secret(req.password.as_deref(), existing.as_ref().map(|e| e.password.as_str()));
        let raw_cookies = resolve_secret(req.cookies.as_deref(), existing.as_ref().map(|e| e.cookies.as_str()));
        let raw_2fa = resolve_secret(req.two_factor_secret.as_deref(), existing.as_ref().map(|e| e.two_factor_secret.as_str()));
        let raw_proxy = resolve_secret(req.proxy.as_deref(), existing.as_ref().map(|e| e.proxy.as_str()));
        let raw_c_user = req
            .c_user
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| extract_c_user_from_cookies(&raw_cookies))
            .or_else(|| existing.as_ref().map(|e| e.c_user.clone()))
            .unwrap_or_default();

        let group = req
            .group
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.group.clone()))
            .unwrap_or_else(|| "Default Group".to_string());

        let profile_dir = req
            .profile_dir
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.profile_dir.clone()).filter(|s| !s.is_empty()))
            .unwrap_or_else(|| format!("profile_{acc_id}"));

        let preferred_browser = req
            .preferred_browser
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.preferred_browser.clone()))
            .unwrap_or_else(|| "auto".to_string());

        let browser_path = req
            .browser_path
            .as_deref()
            .map(str::trim)
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.browser_path.clone()))
            .unwrap_or_default();

        let login_method = req
            .login_method
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.login_method.clone()).filter(|s| !s.is_empty()))
            .unwrap_or_else(|| {
                if !raw_cookies.is_empty() {
                    "cookies".to_string()
                } else {
                    "auto".to_string()
                }
            });

        let final_username = req
            .username
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.username.clone()).filter(|s| !s.is_empty()))
            .unwrap_or_default();

        let status = req
            .status
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.status.clone()))
            .unwrap_or_else(|| "Active".to_string());

        let proxy_type = req
            .proxy_type
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(ToString::to_string)
            .or_else(|| existing.as_ref().map(|e| e.proxy_type.clone()))
            .unwrap_or_else(|| "SOCKS5".to_string());

        let proxy_enabled = req
            .proxy_enabled
            .or_else(|| existing.as_ref().map(|e| e.proxy_enabled))
            .unwrap_or_else(|| !raw_proxy.is_empty());

        let enc_pw = encrypt_data(&raw_pw)?;
        let enc_cookies = encrypt_data(&raw_cookies)?;
        let enc_2fa = encrypt_data(&raw_2fa)?;
        let enc_proxy = encrypt_data(&raw_proxy)?;
        let enc_c_user = encrypt_data(&raw_c_user)?;
        let now_iso = Utc::now().to_rfc3339();

        let payload = {
            let mut base_map = {
                let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
                conn.query_row(
                    "SELECT payload_json FROM accounts WHERE id = ?",
                    params![acc_id],
                    |r| r.get::<_, String>(0),
                )
                .ok()
                .and_then(|s| serde_json::from_str::<Value>(&s).ok())
                .and_then(|v| v.as_object().cloned())
                .unwrap_or_default()
            };
            base_map.insert("id".into(), json!(acc_id));
            base_map.insert("name".into(), json!(name));
            base_map.insert("group_name".into(), json!(group));
            base_map.insert("proxy_type".into(), json!(proxy_type));
            base_map.insert("proxy_enabled".into(), json!(proxy_enabled));
            base_map.insert("_sensitive_fields_encrypted".into(), json!(true));
            Value::Object(base_map)
        };

        {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            conn.execute(
                "INSERT OR IGNORE INTO account_groups (name, position) VALUES (?, 99)",
                params![group],
            )
            .map_err(|e| e.to_string())?;

            conn.execute(
                "INSERT INTO accounts (
                    id, name, sub_name, login_method, username, password, cookies_json, c_user,
                    two_factor_secret, group_name, profile_dir, preferred_browser, browser_path,
                    status, last_used, proxy, payload_json, updated_at
                 ) VALUES (?, ?, 'Default', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                 ON CONFLICT(id) DO UPDATE SET
                    name=excluded.name,
                    login_method=excluded.login_method,
                    username=excluded.username,
                    password=excluded.password,
                    cookies_json=excluded.cookies_json,
                    c_user=excluded.c_user,
                    two_factor_secret=excluded.two_factor_secret,
                    group_name=excluded.group_name,
                    profile_dir=excluded.profile_dir,
                    preferred_browser=excluded.preferred_browser,
                    browser_path=excluded.browser_path,
                    status=excluded.status,
                    last_used=excluded.last_used,
                    proxy=excluded.proxy,
                    payload_json=excluded.payload_json,
                    updated_at=excluded.updated_at",
                params![
                    acc_id,
                    name,
                    login_method,
                    final_username,
                    enc_pw,
                    enc_cookies,
                    enc_c_user,
                    enc_2fa,
                    group,
                    profile_dir,
                    preferred_browser,
                    browser_path,
                    status,
                    now_iso,
                    enc_proxy,
                    payload.to_string(),
                    now_iso
                ],
            )
            .map_err(|e| e.to_string())?;
        }

        self.load_accounts()?
            .into_iter()
            .find(|a| a.id == acc_id)
            .ok_or_else(|| "Saved account not found".to_string())
    }

    pub fn delete_account(&self, account_id: &str) -> Result<bool, String> {
        let count = {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            conn.execute("DELETE FROM accounts WHERE id = ?", params![account_id])
                .map_err(|e| e.to_string())?
        };
        if count > 0 {
            clear_decrypt_cache();
        }
        Ok(count > 0)
    }

    pub fn update_account_status(&self, account_id: &str, status: &str, restriction: &str) -> Result<(), String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        if let Ok(existing_payload) = conn.query_row(
            "SELECT payload_json FROM accounts WHERE id = ?",
            params![account_id],
            |r| r.get::<_, String>(0),
        ) {
            let mut val: Value = serde_json::from_str(&existing_payload).unwrap_or_else(|_| json!({}));
            if let Some(obj) = val.as_object_mut() {
                obj.insert("restriction".into(), json!(restriction));
            }
            let _ = conn.execute(
                "UPDATE accounts SET status = ?, payload_json = ?, updated_at = ? WHERE id = ?",
                params![status, val.to_string(), Utc::now().to_rfc3339(), account_id],
            );
        }
        Ok(())
    }

    pub fn load_account_groups(&self) -> Result<Vec<String>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare("SELECT name FROM account_groups ORDER BY position ASC, name ASC")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |row| row.get::<_, String>(0))
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn create_account_group(&self, name: &str) -> Result<Vec<String>, String> {
        let trimmed = name.trim();
        if trimmed.is_empty() {
            return Err("Group name cannot be empty.".to_string());
        }
        {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            conn.execute(
                "INSERT OR IGNORE INTO account_groups (name, position) VALUES (?, 50)",
                params![trimmed],
            )
            .map_err(|e| e.to_string())?;
        }
        self.load_account_groups()
    }

    pub fn load_listing_groups(&self) -> Result<Vec<ListingGroupSummary>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare("SELECT listing_type, name, payload_json, updated_at FROM listing_groups ORDER BY updated_at DESC, name ASC")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |row| {
                let listing_type: String = row.get(0)?;
                let name: String = row.get(1)?;
                let payload_str: String = row.get(2)?;
                let updated_at: String = row.get(3)?;
                let data: Value = serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({}));

                let std_node = data.get("standard").unwrap_or(&data);
                let title_count = std_node
                    .get("titles")
                    .and_then(|v| v.as_array())
                    .map(|a| a.len())
                    .unwrap_or_else(|| {
                        data.get("products").and_then(|v| v.as_array()).map(|a| a.len()).unwrap_or(0)
                    });
                let location_count = std_node
                    .get("locations")
                    .and_then(|v| v.as_array())
                    .map(|a| a.len())
                    .unwrap_or(0);
                let image_count = std_node
                    .get("images")
                    .and_then(|v| v.as_array())
                    .map(|a| a.len())
                    .unwrap_or(0);
                let description_present = std_node
                    .get("description")
                    .and_then(|v| v.as_str())
                    .map(|s| !s.trim().is_empty())
                    .unwrap_or(false);

                Ok(ListingGroupSummary {
                    name,
                    listing_type,
                    title_count,
                    description_present,
                    location_count,
                    image_count,
                    updated_at,
                    data,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    /// Lightweight snapshot loader: computes summary counts for every group while optionally hydrating
    /// `data` only on the first group; remaining groups load lazily via `get_listing_group_detail`.
    pub fn load_listing_groups_snapshot(&self, hydrate_first: bool) -> Result<Vec<ListingGroupSummary>, String> {
        let mut all = self.load_listing_groups()?;
        for (idx, item) in all.iter_mut().enumerate() {
            if !(hydrate_first && idx == 0) {
                item.data = json!({});
            }
        }
        Ok(all)
    }

    pub fn get_listing_group_detail(&self, name: &str) -> Result<Option<ListingGroupSummary>, String> {
        let target = name.trim();
        if target.is_empty() {
            return Ok(None);
        }
        let all = self.load_listing_groups()?;
        Ok(all.into_iter().find(|g| g.name == target))
    }

    pub fn save_listing_group(&self, name: &str, data: Value) -> Result<bool, String> {
        let trimmed = name.trim();
        if trimmed.is_empty() {
            return Err("Listing group name cannot be empty.".to_string());
        }
        let listing_type = data
            .get("listing_type")
            .or_else(|| data.get("mode"))
            .and_then(|v| v.as_str())
            .map(|s| if s == "vehicle" || s == "property" { s } else { "item" })
            .unwrap_or("item")
            .to_string();

        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute("DELETE FROM listing_groups WHERE name = ?", params![trimmed])
            .map_err(|e| e.to_string())?;
        conn.execute(
            "INSERT INTO listing_groups (listing_type, name, payload_json, updated_at) VALUES (?, ?, ?, ?)",
            params![listing_type, trimmed, data.to_string(), Utc::now().to_rfc3339()],
        )
        .map_err(|e| e.to_string())?;
        Ok(true)
    }

    pub fn delete_listing_group(&self, name: &str) -> Result<bool, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let count = conn
            .execute("DELETE FROM listing_groups WHERE name = ?", params![name.trim()])
            .map_err(|e| e.to_string())?;
        Ok(count > 0)
    }

    pub fn load_demo_pack(&self) -> Result<Vec<ListingGroupSummary>, String> {
        let demo_data = json!({
            "mode": "products",
            "products": [
                {
                    "title": "2022 Honda Civic Touring Edition",
                    "price": "21500",
                    "category": "Vehicles",
                    "condition": "Used - Like New",
                    "location": "Dallas, TX",
                    "description": "Pristine 2022 Honda Civic Touring Edition. Single owner, Apple CarPlay, sunroof, clean title in hand.",
                    "images": [],
                    "tags": ["honda", "civic", "touring"]
                },
                {
                    "title": "Solid Oak Mid-Century Dining Table + 6 Chairs",
                    "price": "680",
                    "category": "Furniture",
                    "condition": "Used - Excellent",
                    "location": "Austin, TX",
                    "description": "Hand-finished solid white oak dining table seats 6 comfortably. Local pickup or curbside delivery available.",
                    "images": [],
                    "tags": ["dining", "oak", "furniture"]
                },
                {
                    "title": "Apple MacBook Pro 14 M3 Pro — 18GB / 512GB",
                    "price": "1590",
                    "category": "Electronics",
                    "condition": "Used - Like New",
                    "location": "Houston, TX",
                    "description": "Space Black MacBook Pro 14-inch M3 Pro with original MagSafe charger and box. Battery cycle count 14.",
                    "images": [],
                    "tags": ["macbook", "apple", "laptop"]
                }
            ]
        });
        self.save_listing_group("Demo Pack (Ready Listings)", demo_data)?;
        self.load_listing_groups()
    }

    pub fn load_campaigns(&self) -> Result<Vec<CampaignRecord>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare("SELECT id, payload_json FROM campaigns ORDER BY rowid ASC")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |row| {
                let id: String = row.get(0)?;
                let raw: String = row.get(1)?;
                let val: Value = serde_json::from_str(&raw).unwrap_or_else(|_| json!({}));
                Ok(CampaignRecord {
                    id: val.get("id").and_then(|v| v.as_str()).unwrap_or(&id).to_string(),
                    name: val.get("name").and_then(|v| v.as_str()).unwrap_or("Campaign").to_string(),
                    mode: val.get("mode").and_then(|v| v.as_str()).unwrap_or("old_listings").to_string(),
                    account_ids: string_vec(&val, &["accountIds", "account_ids"]),
                    group_name: val.get("groupName").or_else(|| val.get("group_name")).and_then(|v| v.as_str()).unwrap_or("Default").to_string(),
                    locations: string_vec(&val, &["locations"]),
                    enabled: val.get("enabled").and_then(|v| v.as_bool()).unwrap_or(true),
                    status: val.get("status").and_then(|v| v.as_str()).unwrap_or("Idle").to_string(),
                    last_run: val.get("lastRun").or_else(|| val.get("last_run")).and_then(|v| v.as_str()).unwrap_or("").to_string(),
                    next_run: val.get("nextRun").or_else(|| val.get("next_run")).and_then(|v| v.as_str()).unwrap_or("").to_string(),
                    success_count: val.get("successCount").or_else(|| val.get("success_count")).and_then(|v| v.as_i64()).unwrap_or(0),
                    failure_count: val.get("failureCount").or_else(|| val.get("failure_count")).and_then(|v| v.as_i64()).unwrap_or(0),
                    attention_count: val.get("attentionCount").or_else(|| val.get("attention_count")).and_then(|v| v.as_i64()).unwrap_or(0),
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn save_campaign(&self, mut camp: CampaignRecord) -> Result<CampaignRecord, String> {
        if camp.id.trim().is_empty() {
            camp.id = format!("camp_{}", &Uuid::new_v4().simple().to_string()[..10]);
        }
        let payload = serde_json::to_string(&camp).map_err(|e| e.to_string())?;
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute(
            "INSERT OR REPLACE INTO campaigns (id, payload_json, updated_at) VALUES (?, ?, ?)",
            params![camp.id, payload, Utc::now().to_rfc3339()],
        )
        .map_err(|e| e.to_string())?;
        Ok(camp)
    }

    pub fn delete_campaign(&self, id: &str) -> Result<bool, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let count = conn
            .execute("DELETE FROM campaigns WHERE id = ?", params![id])
            .map_err(|e| e.to_string())?;
        Ok(count > 0)
    }

    pub fn load_schedules(&self) -> Vec<ScheduleRecord> {
        let path = self.data_dir.join("schedules.json");
        let Ok(raw) = fs::read_to_string(path) else {
            return Vec::new();
        };
        let Ok(val) = serde_json::from_str::<Value>(&raw) else {
            return Vec::new();
        };
        let items = val
            .as_array()
            .or_else(|| val.get("schedules").and_then(|v| v.as_array()))
            .cloned()
            .unwrap_or_default();

        items
            .into_iter()
            .filter_map(|v| {
                let id = v.get("id")?.as_str()?.to_string();
                let weekdays = v
                    .get("weekdays")
                    .and_then(|w| w.as_array())
                    .map(|arr| arr.iter().filter_map(|x| x.as_i64().map(|n| n as i32)).collect())
                    .unwrap_or_else(|| vec![1, 2, 3, 4, 5]);
                Some(ScheduleRecord {
                    id,
                    name: v.get("name").and_then(|s| s.as_str()).unwrap_or("Schedule").to_string(),
                    campaign_id: v.get("campaignId").or_else(|| v.get("campaign_id")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
                    schedule_type: v.get("scheduleType").or_else(|| v.get("schedule_type")).and_then(|s| s.as_str()).unwrap_or("daily").to_string(),
                    target_date: v.get("targetDate").or_else(|| v.get("target_date")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
                    target_time: v.get("targetTime").or_else(|| v.get("target_time")).and_then(|s| s.as_str()).unwrap_or("09:00").to_string(),
                    weekdays,
                    timezone: v.get("timezone").and_then(|s| s.as_str()).unwrap_or("Local").to_string(),
                    enabled: v.get("enabled").and_then(|s| s.as_bool()).unwrap_or(true),
                    last_run: v.get("lastRun").or_else(|| v.get("last_run")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
                    next_run: v.get("nextRun").or_else(|| v.get("next_run")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
                    last_result: v.get("lastResult").or_else(|| v.get("last_result")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
                })
            })
            .collect()
    }

    fn write_json_atomic(&self, filename: &str, body: &str) -> Result<(), String> {
        let _guard = self.file_io_lock.lock().map_err(|_| "File I/O lock poisoned".to_string())?;
        let path = self.data_dir.join(filename);
        let tmp = self.data_dir.join(format!("{filename}.{}.tmp", Uuid::new_v4().simple()));
        fs::write(&tmp, body).map_err(|e| format!("Failed writing {filename}: {e}"))?;
        if let Err(err) = fs::rename(&tmp, &path) {
            let _ = fs::remove_file(&tmp);
            return Err(format!("Failed committing {filename}: {err}"));
        }
        Ok(())
    }

    pub fn save_schedules(&self, schedules: &[ScheduleRecord]) -> Result<(), String> {
        let payload = serde_json::to_string_pretty(&json!({ "schedules": schedules }))
            .map_err(|e| e.to_string())?;
        self.write_json_atomic("schedules.json", &payload)
    }

    pub fn load_settings(&self) -> Value {
        let path = self.data_dir.join("settings.json");
        let mut settings = fs::read_to_string(path)
            .ok()
            .and_then(|raw| serde_json::from_str::<Value>(&raw).ok())
            .and_then(|v| v.as_object().cloned())
            .unwrap_or_default();

        for key in SENSITIVE_SETTING_KEYS {
            if let Some(Value::String(s)) = settings.get(*key) {
                let dec = decrypt_data(s);
                settings.insert((*key).to_string(), Value::String(dec));
            }
        }
        settings.entry("theme").or_insert_with(|| json!("dark"));
        settings.entry("ai_provider").or_insert_with(|| json!("gemini"));
        let prov = settings.get("ai_provider").and_then(|v| v.as_str()).unwrap_or("gemini").to_string();
        if prov.eq_ignore_ascii_case("gemini") {
            let cur_mdl = settings.get("ai_model").and_then(|v| v.as_str()).unwrap_or("").trim().to_ascii_lowercase();
            let healed = match cur_mdl.as_str() {
                "" | "gemini-3.8-flash" | "gemini-3.6-flash" | "gemini-2.5-flash"
                | "gemini-2.0-flash" | "gemini-2.0-flash-exp" | "gemini-2.0-flash-001"
                | "gemini-1.5-flash" | "gemini-1.5-flash-latest" | "gemini-1.0-pro"
                | "gemini-pro" | "gemini-omni-1.1-flash" | "gemini-omni-flash"
                | "gemini-omni-flash-preview" => Some("gemini-flash-latest"),
                "gemini-3.5-flash-lite" | "gemini-3.1-flash-lite" | "gemini-2.0-flash-lite"
                | "gemini-2.0-flash-lite-preview-02-05" => Some("gemini-flash-lite-latest"),
                "gemini-2.5-pro" | "gemini-1.5-pro" | "gemini-1.5-pro-latest" => {
                    Some("gemini-pro-latest")
                }
                _ => None,
            };
            if let Some(m) = healed {
                settings.insert("ai_model".into(), json!(m));
            }
        } else {
            settings.entry("ai_model").or_insert_with(|| json!("gpt-4o-mini"));
        }
        settings.entry("publish_delay_min_sec").or_insert_with(|| json!(2));
        settings.entry("publish_delay_max_sec").or_insert_with(|| json!(5));
        settings.entry("minimize_to_tray").or_insert_with(|| json!(true));
        Value::Object(settings)
    }

    pub fn get_setting(&self, key: &str) -> Result<Option<Value>, String> {
        let settings = self.load_settings();
        Ok(settings.get(key).cloned())
    }

    pub fn set_setting(&self, key: &str, value: Value) -> Result<(), String> {
        let mut map = serde_json::Map::new();
        map.insert(key.to_string(), value);
        self.save_settings(Value::Object(map)).map(|_| ())
    }

    pub fn load_redacted_settings(&self) -> Value {
        let mut settings = self.load_settings();
        if let Some(obj) = settings.as_object_mut() {
            for key in SENSITIVE_SETTING_KEYS {
                if let Some(Value::String(s)) = obj.get(*key) {
                    let trimmed = s.trim();
                    if trimmed.is_empty() {
                        continue;
                    }
                    let masked = if *key == "global_proxy" {
                        mask_proxy_display(trimmed)
                    } else {
                        "[redacted]".to_string()
                    };
                    obj.insert((*key).to_string(), Value::String(masked));
                }
            }
        }
        settings
    }

    pub fn save_settings(&self, incoming: Value) -> Result<Value, String> {
        let _io_guard = self
            .file_io_lock
            .lock()
            .map_err(|_| "Settings file lock poisoned".to_string())?;
        let path = self.data_dir.join("settings.json");
        let current = if path.exists() {
            let raw = fs::read_to_string(&path).map_err(|e| format!("Failed reading settings.json: {e}"))?;
            let val: Value = serde_json::from_str(&raw).map_err(|e| format!("Corrupt settings.json prevented overwrite: {e}"))?;
            let mut obj = val.as_object().cloned().unwrap_or_default();
            for key in SENSITIVE_SETTING_KEYS {
                if let Some(Value::String(s)) = obj.get(*key) {
                    obj.insert((*key).to_string(), Value::String(decrypt_data(s)));
                }
            }
            obj
        } else {
            serde_json::Map::new()
        };

        let mut merged = current;
        if let Some(obj) = incoming.as_object() {
            for (k, v) in obj {
                if v.as_str().is_some_and(|s| s.contains("[redacted]")) {
                    continue;
                }
                merged.insert(k.clone(), v.clone());
            }
        }

        let mut on_disk = merged.clone();
        for key in SENSITIVE_SETTING_KEYS {
            if let Some(Value::String(s)) = on_disk.get(*key) {
                if !s.is_empty() {
                    let enc = encrypt_data(s)?;
                    on_disk.insert((*key).to_string(), Value::String(enc));
                }
            }
        }

        let payload = serde_json::to_string_pretty(&on_disk).map_err(|e| e.to_string())?;
        let tmp = self.data_dir.join(format!(
            "settings.json.{}.tmp",
            uuid::Uuid::new_v4().simple()
        ));
        fs::write(&tmp, payload.as_bytes()).map_err(|e| e.to_string())?;
        if path.exists() {
            let _ = fs::remove_file(&path);
        }
        fs::rename(&tmp, &path).map_err(|e| e.to_string())?;
        drop(_io_guard);
        Ok(self.load_redacted_settings())
    }

    pub fn load_jobs(&self, limit: usize) -> Result<Vec<JobRecord>, String> {
        let account_names: HashMap<String, String> = {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            let mut stmt = conn
                .prepare("SELECT id, name FROM accounts")
                .map_err(|e| e.to_string())?;
            let rows = stmt
                .query_map([], |r| Ok((r.get::<_, String>(0)?, r.get::<_, String>(1)?)))
                .map_err(|e| e.to_string())?;
            rows.filter_map(Result::ok).collect()
        };

        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare(
                "SELECT id, account_id, job_type, status, message, details_json, created_at, updated_at
                 FROM jobs ORDER BY created_at DESC LIMIT ?",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![limit.clamp(1, 200) as i64], |row| {
                let acc_id: String = row.get::<_, Option<String>>(1)?.unwrap_or_default();
                let acc_name = account_names
                    .get(&acc_id)
                    .cloned()
                    .unwrap_or_else(|| if acc_id.is_empty() { "Workspace".to_string() } else { "Removed account".to_string() });
                let details_str: String = row.get(5)?;
                let details: Value = serde_json::from_str(&details_str).unwrap_or_else(|_| json!({}));
                let published = details
                    .get("published_verified")
                    .or_else(|| details.get("listings_published"))
                    .and_then(|v| v.as_i64())
                    .unwrap_or(0);
                let requested = details
                    .get("requested")
                    .or_else(|| details.get("drafts_requested"))
                    .and_then(|v| v.as_i64())
                    .unwrap_or(0);
                let attention = details
                    .get("needs_attention")
                    .and_then(|v| v.as_i64())
                    .unwrap_or(0);
                Ok(JobRecord {
                    id: row.get(0)?,
                    account: acc_name,
                    job_type: row.get(2)?,
                    status: row.get(3)?,
                    message: redact_sensitive_text(&row.get::<_, String>(4)?),
                    created_at: row.get(6)?,
                    updated_at: row.get(7)?,
                    requested,
                    published,
                    attention,
                })
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn add_job(&self, job_type: &str, account_id: &str, assignment: &str, status: &str, message: &str, details: Value) -> Result<String, String> {
        let job_id = format!("job_{}", &Uuid::new_v4().simple().to_string()[..12]);
        let now = Utc::now().to_rfc3339();
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute(
            "INSERT INTO jobs (id, account_id, job_type, assignment, status, message, details_json, created_at, updated_at)
             VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            params![
                job_id,
                account_id,
                job_type,
                assignment,
                status,
                redact_sensitive_text(message),
                redact_sensitive_text(&details.to_string()),
                now,
                now
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(job_id)
    }

    pub fn append_log(&self, level: &str, category: &str, message: &str) {
        let safe = redact_sensitive_text(message);
        if let Ok(conn) = self.conn.lock() {
            let _ = conn.execute(
                "INSERT INTO execution_logs (ts, level, category, message, context_json) VALUES (?, ?, ?, ?, '{}')",
                params![Utc::now().to_rfc3339(), level, category, safe],
            );
            // Retain latest 10,000 log entries to bound SQLite growth.
            let _ = conn.execute(
                "DELETE FROM execution_logs WHERE id <= (SELECT MAX(id) - 10000 FROM execution_logs)",
                [],
            );
        }
    }

    pub fn load_logs(&self, limit: usize) -> Vec<String> {
        let mut out = Vec::new();
        if let Ok(conn) = self.conn.lock() {
            if let Ok(mut stmt) = conn.prepare(
                "SELECT ts, level, category, message FROM execution_logs ORDER BY id DESC LIMIT ?",
            ) {
                if let Ok(rows) = stmt.query_map(params![limit.clamp(1, 500) as i64], |r| {
                    let ts: String = r.get(0)?;
                    let lvl: String = r.get(1)?;
                    let cat: String = r.get(2)?;
                    let msg: String = r.get(3)?;
                    Ok(format!("[{ts}] [{lvl}] ({cat}) {}", redact_sensitive_text(&msg)))
                }) {
                    for row in rows.flatten() {
                        out.push(row);
                    }
                }
            }
        }
        out.reverse();
        if out.is_empty() {
            // Tail recent desktop .log files inside this DB's data_dir if SQLite log table is empty.
            let log_dir = self.data_dir.join("logs");
            if let Ok(entries) = fs::read_dir(log_dir) {
                for entry in entries.flatten().take(2) {
                    if let Ok(text) = fs::read_to_string(entry.path()) {
                        for line in text.lines().rev().take(limit.min(100)) {
                            out.push(redact_sensitive_text(line));
                        }
                    }
                }
                out.reverse();
            }
        }
        out
    }

    pub fn compute_metrics_from(
        &self,
        accounts: &[AccountSummary],
        listing_groups: &[ListingGroupSummary],
        jobs: &[JobRecord],
        refresh_storage_sync: bool,
    ) -> Result<DashboardMetrics, String> {
        let today = Utc::now().format("%Y-%m-%d").to_string();
        let accounts_ready = accounts.iter().filter(|a| a.ready).count();

        let (published_total, listings_today, needs_attention, ok_term, total_term) = {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            let mut stmt = conn
                .prepare("SELECT status, details_json, created_at, updated_at FROM jobs")
                .map_err(|e| e.to_string())?;
            let mut pub_tot = 0i64;
            let mut pub_today = 0i64;
            let mut attn = 0i64;
            let mut term_ok = 0i64;
            let mut term_all = 0i64;
            if let Ok(rows) = stmt.query_map([], |r| {
                Ok((
                    r.get::<_, String>(0)?,
                    r.get::<_, String>(1)?,
                    r.get::<_, String>(2)?,
                    r.get::<_, String>(3)?,
                ))
            }) {
                for row in rows.flatten() {
                    let details: Value = serde_json::from_str(&row.1).unwrap_or_else(|_| json!({}));
                    let pub_cnt = details
                        .get("published_verified")
                        .or_else(|| details.get("published"))
                        .and_then(|v| v.as_i64())
                        .unwrap_or(0);
                    let att_cnt = details.get("needs_attention").and_then(|v| v.as_i64()).unwrap_or(0);
                    pub_tot += pub_cnt;
                    attn += att_cnt;
                    if row.2.starts_with(&today) || row.3.starts_with(&today) {
                        pub_today += pub_cnt;
                    }
                    let st = row.0.to_ascii_lowercase();
                    if !matches!(st.as_str(), "running" | "queued" | "waiting" | "ready") {
                        term_all += 1;
                        if matches!(st.as_str(), "completed" | "success" | "passed") {
                            term_ok += 1;
                        }
                    }
                }
            }
            (pub_tot, pub_today, attn, term_ok, term_all)
        };

        let running_tasks = jobs
            .iter()
            .filter(|j| j.status.eq_ignore_ascii_case("running"))
            .count();
        let success_rate = if total_term == 0 {
            0
        } else {
            (ok_term * 100) / total_term
        };

        let storage = if refresh_storage_sync {
            self.refresh_storage_report()
        } else {
            self.cached_storage_report()
        };

        Ok(DashboardMetrics {
            accounts_ready,
            total_accounts: accounts.len(),
            listing_groups: listing_groups.len(),
            listings_today,
            published_total,
            needs_attention,
            running_tasks,
            success_rate,
            storage_bytes: storage.total_bytes,
            storage_summary: storage.summary,
        })
    }

    pub fn compute_metrics(&self) -> Result<DashboardMetrics, String> {
        let accounts = self.load_accounts()?;
        let listing_groups = self.load_listing_groups()?;
        let jobs = self.load_jobs(50)?;
        self.compute_metrics_from(&accounts, &listing_groups, &jobs, true)
    }

    pub fn cached_storage_report(&self) -> StorageReport {
        if let Ok(guard) = self.storage_cache.lock() {
            if let Some((ts, ref rep)) = *guard {
                if ts.elapsed() < Duration::from_secs(60) {
                    return rep.clone();
                }
            }
        }
        let db_bytes = fs::metadata(&self.db_path).map(|m| m.len()).unwrap_or(0);
        StorageReport {
            total_bytes: db_bytes,
            summary: format_bytes(db_bytes),
            profiles_bytes: 0,
            logs_bytes: 0,
            temp_bytes: 0,
            db_bytes,
        }
    }

    pub fn refresh_storage_report(&self) -> StorageReport {
        let rep = self.storage_report();
        if let Ok(mut guard) = self.storage_cache.lock() {
            *guard = Some((Instant::now(), rep.clone()));
        }
        rep
    }

    /// Single-pass recursive folder traversal using `walkdir`.
    pub fn storage_report(&self) -> StorageReport {
        let mut profiles_bytes = 0u64;
        let mut logs_bytes = 0u64;
        let mut temp_bytes = 0u64;
        let mut total_bytes = 0u64;
        let db_bytes = fs::metadata(&self.db_path).map(|m| m.len()).unwrap_or(0);

        for entry in walkdir::WalkDir::new(&self.data_dir)
            .follow_links(false)
            .into_iter()
            .filter_map(Result::ok)
        {
            if !entry.file_type().is_file() {
                continue;
            }
            let len = entry.metadata().map(|m| m.len()).unwrap_or(0);
            total_bytes += len;
            let path = entry.path();
            if let Ok(rel) = path.strip_prefix(&self.data_dir) {
                if let Some(first) = rel.components().next() {
                    let seg = first.as_os_str().to_string_lossy().to_ascii_lowercase();
                    match seg.as_str() {
                        "profiles" => profiles_bytes += len,
                        "logs" => logs_bytes += len,
                        "temp" | "tmp" | "cache" => temp_bytes += len,
                        _ => {}
                    }
                }
            }
        }

        StorageReport {
            total_bytes,
            summary: format_bytes(total_bytes),
            profiles_bytes,
            logs_bytes,
            temp_bytes,
            db_bytes,
        }
    }

    pub fn clean_maintenance_files(&self) -> Result<(u64, u64), String> {
        let mut removed_files = 0u64;
        let mut freed_bytes = 0u64;
        let profiles = self.data_dir.join("profiles");
        if profiles.exists() {
            for entry in walkdir::WalkDir::new(&profiles).into_iter().filter_map(Result::ok) {
                let name = entry.file_name().to_string_lossy();
                if matches!(name.as_ref(), "SingletonLock" | "SingletonCookie" | "SingletonSocket") {
                    let size = entry.metadata().map(|m| m.len()).unwrap_or(0);
                    if fs::remove_file(entry.path()).is_ok() {
                        removed_files += 1;
                        freed_bytes += size;
                    }
                } else if entry.file_type().is_dir() && matches!(name.as_ref(), "Cache" | "Code Cache" | "GPUCache") {
                    let dir_size: u64 = walkdir::WalkDir::new(entry.path())
                        .into_iter()
                        .filter_map(Result::ok)
                        .filter(|e| e.file_type().is_file())
                        .filter_map(|e| e.metadata().ok())
                        .map(|m| m.len())
                        .sum();
                    if fs::remove_dir_all(entry.path()).is_ok() {
                        removed_files += 1;
                        freed_bytes += dir_size;
                    }
                }
            }
        }
        Ok((removed_files, freed_bytes))
    }

    pub fn location_states(&self, country: &str) -> Result<Vec<Value>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare("SELECT state_id, state_name, state_code, state_fips FROM location_states WHERE country_id = ? ORDER BY state_name ASC")
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![country], |r| {
                Ok(json!({
                    "stateId": r.get::<_, String>(0)?,
                    "stateName": r.get::<_, String>(1)?,
                    "stateCode": r.get::<_, String>(2)?,
                    "stateFips": r.get::<_, String>(3)?,
                }))
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn search_location_cities(&self, state: &str, query: &str, limit: usize) -> Result<Vec<Value>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let st_code = state.trim().trim_start_matches("US-").trim_start_matches("us-").to_ascii_uppercase();
        let st_id = format!("US-{st_code}");
        let pat = format!("%{}%", query.trim().to_ascii_lowercase());
        let mut stmt = conn
            .prepare(
                "SELECT city_id, city_name, state_code, population, population_rank
                 FROM location_cities
                 WHERE (state_id = ?1 OR state_code = ?2) AND normalized_name LIKE ?3
                 ORDER BY population DESC LIMIT ?4",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![st_id, st_code, pat, limit.clamp(1, 250) as i64], |r| {
                Ok(json!({
                    "cityId": r.get::<_, String>(0)?,
                    "cityName": r.get::<_, String>(1)?,
                    "stateCode": r.get::<_, String>(2)?,
                    "population": r.get::<_, i64>(3)?,
                    "rank": r.get::<_, i64>(4)?,
                }))
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn location_preflight(&self, state: &str, limit: usize) -> Result<Value, String> {
        let states = self.location_states("US")?;
        let cities = self.search_location_cities(state, "", limit)?;
        Ok(json!({
            "ok": !states.is_empty() && !cities.is_empty(),
            "statesCount": states.len(),
            "citiesAvailable": cities.len(),
            "topCities": cities,
        }))
    }

    pub fn record_facebook_draft_with_url(
        &self,
        batch_id: &str,
        account_id: &str,
        product_index: i64,
        product_title: &str,
        status: &str,
        failure_reason: &str,
        fb_draft_id: &str,
        fb_draft_url: &str,
    ) -> Result<String, String> {
        let draft_id = format!("fbd_{}", &Uuid::new_v4().simple().to_string()[..12]);
        let now = Utc::now().to_rfc3339();
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute(
            "INSERT INTO facebook_drafts (
                id, batch_id, account_id, product_index, product_title, status, created_at, updated_at, failure_reason, facebook_draft_id, facebook_draft_url
             ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            params![
                draft_id,
                batch_id,
                account_id,
                product_index,
                product_title,
                status,
                now,
                now,
                redact_sensitive_text(failure_reason),
                fb_draft_id,
                fb_draft_url
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(draft_id)
    }

    pub fn record_facebook_draft(
        &self,
        batch_id: &str,
        account_id: &str,
        product_index: i64,
        product_title: &str,
        status: &str,
        failure_reason: &str,
    ) -> Result<String, String> {
        self.record_facebook_draft_with_url(batch_id, account_id, product_index, product_title, status, failure_reason, "", "")
    }

    pub fn load_facebook_drafts(&self, limit: usize) -> Result<Vec<Value>, String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        let mut stmt = conn
            .prepare(
                "SELECT id, batch_id, account_id, product_title, status, updated_at, failure_reason
                 FROM facebook_drafts ORDER BY updated_at DESC LIMIT ?",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![limit.clamp(1, 200) as i64], |r| {
                Ok(json!({
                    "id": r.get::<_, String>(0)?,
                    "batchId": r.get::<_, String>(1)?,
                    "accountId": r.get::<_, String>(2)?,
                    "productTitle": r.get::<_, String>(3)?,
                    "status": r.get::<_, String>(4)?,
                    "updatedAt": r.get::<_, String>(5)?,
                    "failureReason": r.get::<_, String>(6)?,
                }))
            })
            .map_err(|e| e.to_string())?;
        rows.collect::<Result<Vec<_>, _>>().map_err(|e| e.to_string())
    }

    pub fn get_top_cities_for_state(&self, state_code_or_id: &str, count: usize) -> Vec<String> {
        let code = state_code_or_id
            .trim()
            .trim_start_matches("US-")
            .trim_start_matches("us-")
            .to_ascii_uppercase();
        let Ok(conn) = self.conn.lock() else {
            return Vec::new();
        };
        let Ok(mut stmt) = conn.prepare(
            "SELECT c.city_name, c.state_code FROM location_cities c
             WHERE c.state_code = ? OR c.state_id = ?
             ORDER BY c.population DESC, c.normalized_name ASC
             LIMIT ?",
        ) else {
            return Vec::new();
        };
        let lim = count.clamp(1, 200) as i64;
        stmt.query_map(params![code, format!("US-{code}"), lim], |r| {
            Ok(format!("{}, {}", r.get::<_, String>(0)?, r.get::<_, String>(1)?))
        })
        .ok()
        .map(|rows| rows.filter_map(Result::ok).collect())
        .unwrap_or_default()
    }

    pub fn get_cached_facebook_resolution(&self, city_id: &str, search_query: &str) -> Option<String> {
        let conn = self.conn.lock().ok()?;
        if !city_id.trim().is_empty() {
            if let Ok(found) = conn.query_row(
                "SELECT facebook_display_name FROM facebook_location_resolutions
                 WHERE city_id = ? AND verification_status = 'verified'
                 ORDER BY id DESC LIMIT 1",
                params![city_id.trim()],
                |r| r.get::<_, String>(0),
            ) {
                return Some(found);
            }
        }
        let q = search_query.trim();
        if q.is_empty() {
            return None;
        }
        conn.query_row(
            "SELECT facebook_display_name FROM facebook_location_resolutions
             WHERE search_query = ? COLLATE NOCASE AND verification_status = 'verified'
             ORDER BY id DESC LIMIT 1",
            params![q],
            |r| r.get::<_, String>(0),
        )
        .ok()
    }

    pub fn save_cached_facebook_resolution(
        &self,
        city_id: &str,
        search_query: &str,
        display_name: &str,
        canonical_slug: &str,
    ) -> Result<(), String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute(
            "INSERT INTO facebook_location_resolutions (
                city_id, search_query, facebook_location_id, facebook_city_page_id,
                facebook_canonical_slug, facebook_display_name, last_verified_at, verification_status
             ) VALUES (?, ?, '', '', ?, ?, ?, 'verified')",
            params![
                city_id.trim(),
                search_query.trim(),
                canonical_slug.trim(),
                display_name.trim(),
                Utc::now().to_rfc3339()
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn save_listing_location_assignment(
        &self,
        listing_id: &str,
        campaign_id: &str,
        account_id: &str,
        state_code: &str,
        city_name: &str,
        status: &str,
    ) -> Result<(), String> {
        let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
        conn.execute(
            "INSERT INTO listing_location_assignments (
                listing_id, campaign_id, account_id, state_code, city_name, location_resolution_status, assigned_at
             ) VALUES (?, ?, ?, ?, ?, ?, ?)
             ON CONFLICT(listing_id) DO UPDATE SET
                state_code = excluded.state_code,
                city_name = excluded.city_name,
                location_resolution_status = excluded.location_resolution_status,
                assigned_at = excluded.assigned_at",
            params![listing_id, campaign_id, account_id, state_code, city_name, status, Utc::now().to_rfc3339()],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn self_heal_database(&self) -> Result<Value, String> {
        let integrity = {
            let conn = self.conn.lock().map_err(|_| "DB lock poisoned".to_string())?;
            let check: String = conn
                .query_row("PRAGMA integrity_check", [], |r| r.get(0))
                .unwrap_or_else(|_| "unknown".into());
            let _ = conn.execute_batch("PRAGMA optimize; VACUUM;");
            check
        };
        let (removed_files, freed_bytes) = self.clean_maintenance_files()?;
        self.append_log(
            "INFO",
            "self_heal",
            &format!("Self-heal completed (integrity={integrity}, removed={removed_files}, freed={freed_bytes}B)"),
        );
        Ok(json!({
            "ok": integrity.eq_ignore_ascii_case("ok"),
            "integrity": integrity,
            "removedFiles": removed_files,
            "freedBytes": freed_bytes,
            "writable": true,
        }))
    }
}

const CENSUS_GZ: &[u8] = include_bytes!("../../../../src/fbmarketsuite/assets/us_census_vintage_2025.json.gz");

#[derive(serde::Deserialize)]
struct CensusPayload {
    states: Vec<CensusState>,
    cities_by_state: HashMap<String, Vec<CensusCity>>,
}

#[derive(serde::Deserialize)]
struct CensusState {
    state_id: String,
    country_id: String,
    state_name: String,
    state_code: String,
    state_fips: String,
}

#[derive(serde::Deserialize)]
struct CensusCity {
    city_id: String,
    state_id: String,
    #[serde(default = "default_us")]
    country_id: String,
    city_name: String,
    normalized_name: String,
    state_code: String,
    state_fips: String,
    place_fips: String,
    #[serde(default)]
    population: i64,
    #[serde(default = "default_pop_year")]
    population_year: i64,
    #[serde(default)]
    population_rank: i64,
    #[serde(default = "default_pop_source")]
    population_source: String,
    #[serde(default = "default_pop_vintage")]
    population_vintage: String,
    #[serde(default = "default_pop_date")]
    population_date: String,
}

fn default_us() -> String { "US".into() }
fn default_pop_year() -> i64 { 2025 }
fn default_pop_source() -> String { "US Census Bureau".into() }
fn default_pop_vintage() -> String { "2025".into() }
fn default_pop_date() -> String { "2025-07-01".into() }

fn seed_census_locations_if_empty(conn: &Connection) -> Result<(), String> {
    let existing: i64 = conn
        .query_row("SELECT COUNT(*) FROM location_states", [], |r| r.get(0))
        .unwrap_or(0);
    if existing >= 51 {
        return Ok(());
    }

    let mut decoder = GzDecoder::new(CENSUS_GZ);
    let mut json_str = String::new();
    decoder
        .read_to_string(&mut json_str)
        .map_err(|e| format!("Failed decompressing Census dataset: {e}"))?;
    let parsed: CensusPayload =
        serde_json::from_str(&json_str).map_err(|e| format!("Failed parsing Census JSON: {e}"))?;

    conn.execute_batch("BEGIN IMMEDIATE;").map_err(|e| e.to_string())?;
    let res = (|| -> Result<(), String> {
        conn.execute(
            "INSERT OR REPLACE INTO location_countries (country_id, country_name, iso2, iso3, status)
             VALUES ('US', 'United States', 'US', 'USA', 'active')",
            [],
        )
        .map_err(|e| e.to_string())?;

        {
            let mut st_stmt = conn
                .prepare("INSERT OR REPLACE INTO location_states (state_id, country_id, state_name, state_code, state_fips) VALUES (?, ?, ?, ?, ?)")
                .map_err(|e| e.to_string())?;
            for s in &parsed.states {
                st_stmt
                    .execute(params![s.state_id, s.country_id, s.state_name, s.state_code, s.state_fips])
                    .map_err(|e| e.to_string())?;
            }
        }

        {
            let mut city_stmt = conn
                .prepare(
                    "INSERT OR REPLACE INTO location_cities (
                        city_id, state_id, country_id, city_name, normalized_name, state_code,
                        state_fips, place_fips, population, population_year, population_rank,
                        population_source, population_vintage, population_date
                     ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                )
                .map_err(|e| e.to_string())?;
            for places in parsed.cities_by_state.values() {
                for p in places {
                    city_stmt
                        .execute(params![
                            p.city_id,
                            p.state_id,
                            p.country_id,
                            p.city_name,
                            p.normalized_name,
                            p.state_code,
                            p.state_fips,
                            p.place_fips,
                            p.population,
                            p.population_year,
                            p.population_rank,
                            p.population_source,
                            p.population_vintage,
                            p.population_date,
                        ])
                        .map_err(|e| e.to_string())?;
                }
            }
        }
        Ok(())
    })();

    if res.is_ok() {
        conn.execute_batch("COMMIT;").map_err(|e| e.to_string())?;
    } else {
        let _ = conn.execute_batch("ROLLBACK;");
    }
    res
}

fn string_vec(val: &Value, keys: &[&str]) -> Vec<String> {
    for k in keys {
        if let Some(arr) = val.get(*k).and_then(|v| v.as_array()) {
            return arr
                .iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect();
        }
    }
    Vec::new()
}

fn extract_c_user_from_cookies(raw: &str) -> Option<String> {
    if raw.trim().is_empty() {
        return None;
    }
    if let Ok(Value::Array(items)) = serde_json::from_str::<Value>(raw) {
        for item in items {
            if item.get("name").and_then(|v| v.as_str()) == Some("c_user") {
                if let Some(val) = item.get("value").and_then(|v| v.as_str()) {
                    return Some(val.to_string());
                }
            }
        }
    }
    for segment in raw.split(';') {
        let seg = segment.trim();
        if let Some((k, v)) = seg.split_once('=') {
            if k.trim() == "c_user" && !v.trim().is_empty() {
                return Some(v.trim().to_string());
            }
        }
    }
    None
}

fn format_bytes(bytes: u64) -> String {
    const UNITS: &[&str] = &["B", "KB", "MB", "GB"];
    let mut val = bytes as f64;
    let mut idx = 0;
    while val >= 1024.0 && idx + 1 < UNITS.len() {
        val /= 1024.0;
        idx += 1;
    }
    if idx == 0 {
        format!("{bytes} B")
    } else {
        format!("{val:.1} {}", UNITS[idx])
    }
}

pub fn merge_unique_groups(existing: Vec<String>, extra: Vec<String>) -> Vec<String> {
    let mut seen: HashSet<String> = HashSet::new();
    let mut out = Vec::new();
    for g in existing.into_iter().chain(extra) {
        let key = g.trim().to_string();
        if !key.is_empty() && seen.insert(key.to_ascii_lowercase()) {
            out.push(key);
        }
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn account_save_masks_proxy_and_preserves_secret_on_redacted_update() {
        let dir = std::env::temp_dir().join(format!("omniseller_core_test_{}", Uuid::new_v4().simple()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();

        let saved = db
            .save_account(AccountSaveRequest {
                id: Some("acc_1".into()),
                name: "Retail Shop".into(),
                group: Some("Default Group".into()),
                login_method: Some("cookies".into()),
                username: None,
                password: None,
                cookies: Some("c_user=1000999; xs=secret_xs_value".into()),
                c_user: None,
                two_factor_secret: None,
                profile_dir: None,
                preferred_browser: None,
                browser_path: None,
                status: None,
                proxy: Some("socks5://u1:supersecret@1.2.3.4:1080".into()),
                proxy_type: Some("SOCKS5".into()),
                proxy_enabled: Some(true),
            })
            .unwrap();

        assert!(saved.proxy.contains("[redacted]"));
        assert!(!saved.proxy.contains("supersecret"));
        assert_eq!(saved.c_user, "1000999");

        // Updating name with redacted placeholder preserves real saved secret.
        db.save_account(AccountSaveRequest {
            id: Some("acc_1".into()),
            name: "Renamed Shop".into(),
            group: None,
            login_method: None,
            username: None,
            password: None,
            cookies: None,
            c_user: None,
            two_factor_secret: None,
            profile_dir: None,
            preferred_browser: None,
            browser_path: None,
            status: None,
            proxy: Some("socks5://***:[redacted]@1.2.3.4:1080".into()),
            proxy_type: None,
            proxy_enabled: None,
        })
        .unwrap();

        let dec = db.get_decrypted_account("acc_1").unwrap().unwrap();
        assert_eq!(dec.name, "Renamed Shop");
        assert_eq!(dec.proxy, "socks5://u1:supersecret@1.2.3.4:1080");
        assert_eq!(dec.cookies, "c_user=1000999; xs=secret_xs_value");

        let preflight = db.location_preflight("TX", 5).unwrap();
        assert_eq!(preflight["ok"], true);
        assert_eq!(preflight["statesCount"], 51);
        assert!(preflight["citiesAvailable"].as_u64().unwrap_or(0) >= 5);

        let redacted = db
            .save_settings(json!({
                "gemini_api_key": "AIzaSySecretKeyValue12345678",
                "global_proxy": "socks5://user1:pass1@5.6.7.8:1080"
            }))
            .unwrap();
        assert_eq!(redacted["gemini_api_key"], "[redacted]");
        assert!(!redacted["global_proxy"].as_str().unwrap_or("").contains("pass1"));
        assert!(redacted["global_proxy"].as_str().unwrap_or("").contains("[redacted]"));
        let updated = db
            .save_settings(json!({
                "gemini_api_key": "[redacted]",
                "global_proxy": redacted["global_proxy"],
                "theme": "light"
            }))
            .unwrap();
        assert_eq!(updated["theme"], "light");
        assert_eq!(db.load_settings()["gemini_api_key"], "AIzaSySecretKeyValue12345678");
        assert_eq!(db.load_settings()["global_proxy"], "socks5://user1:pass1@5.6.7.8:1080");

        let _ = fs::remove_dir_all(&dir);
    }
}
