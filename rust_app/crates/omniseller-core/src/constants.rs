use std::fs;
use std::path::PathBuf;
use std::sync::OnceLock;
use std::time::Duration;

pub const APP_NAME: &str = "MarketDesk";
pub const APP_FULL_NAME: &str = "MarketDesk — Lashary Softwares";
pub const APP_VERSION: &str = env!("CARGO_PKG_VERSION");
pub const DEVELOPER_NAMES: &str = "Abdul Mueed Lashary & Aswad Ammar Lashary";
pub const SUPPORT_WHATSAPP_BASE_URL: &str = "https://wa.me/923347881924";
pub const WEBSITE_URL: &str = "https://lasharyfbmarketsuite.pages.dev";

static DEFAULT_DATA_DIR: OnceLock<PathBuf> = OnceLock::new();
static SHARED_HTTP_CLIENT: OnceLock<reqwest::Client> = OnceLock::new();

/// Shared connection-pooled HTTPS client reused across Auth, AI, SMS, Radars, and Notifications.
pub fn shared_http_client() -> &'static reqwest::Client {
    SHARED_HTTP_CLIENT.get_or_init(|| {
        reqwest::Client::builder()
            .pool_max_idle_per_host(8)
            .connect_timeout(Duration::from_secs(10))
            .timeout(Duration::from_secs(45))
            .user_agent("MarketDesk-Rust/2.7")
            .build()
            .unwrap_or_else(|_| reqwest::Client::new())
    })
}

/// Resolves `%LOCALAPPDATA%\Lashary\MarketDesk` (or `%MARKETDESK_DATA_DIR%` / `%OMNISELLER_DATA_DIR%` override for tests).
pub fn user_data_dir() -> PathBuf {
    for env_key in ["MARKETDESK_DATA_DIR", "OMNISELLER_DATA_DIR"] {
        if let Ok(explicit) = std::env::var(env_key) {
            let trimmed = explicit.trim();
            if !trimmed.is_empty() {
                let dir = PathBuf::from(trimmed);
                let _ = fs::create_dir_all(&dir);
                return dir;
            }
        }
    }

    DEFAULT_DATA_DIR
        .get_or_init(|| {
            let base_dir = if let Ok(local_app_data) = std::env::var("LOCALAPPDATA") {
                PathBuf::from(local_app_data).join("Lashary").join("MarketDesk")
            } else if let Some(home) = dirs_home() {
                home.join(".lashary").join("marketdesk")
            } else {
                PathBuf::from(".marketdesk")
            };
            let _ = fs::create_dir_all(&base_dir);
            base_dir
        })
        .clone()
}

pub fn profiles_dir() -> PathBuf {
    let dir = user_data_dir().join("profiles");
    let _ = fs::create_dir_all(&dir);
    dir
}

pub fn logs_dir() -> PathBuf {
    let dir = user_data_dir().join("logs");
    let _ = fs::create_dir_all(&dir);
    dir
}

pub fn backups_dir() -> PathBuf {
    let dir = user_data_dir().join("backups");
    let _ = fs::create_dir_all(&dir);
    dir
}

fn dirs_home() -> Option<PathBuf> {
    std::env::var_os("USERPROFILE")
        .or_else(|| std::env::var_os("HOME"))
        .map(PathBuf::from)
}
