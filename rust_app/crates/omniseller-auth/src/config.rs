#[cfg(debug_assertions)]
use std::collections::HashMap;
#[cfg(debug_assertions)]
use std::fs;
#[cfg(debug_assertions)]
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

use omniseller_core::vault::{reveal, VaultKey};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct FirebaseConfig {
    pub app_env: String,
    pub api_key: String,
    pub project_id: String,
    pub auth_domain: String,
    pub google_oauth_client_id: String,
    pub google_oauth_client_secret: String,
}

impl FirebaseConfig {
    /// Loads canonical Firebase configuration.
    ///
    /// Security Lockdown: In release builds (`#[cfg(not(debug_assertions))]`), external `.env`,
    /// `firebase_public.json`, and `FIREBASE_*` environment variables are strictly ignored so
    /// attackers cannot hijack licensing by dropping a rogue config file next to the binary.
    /// All production coordinates are decrypted on demand from the compile-time encrypted vault.
    pub fn load() -> Self {
        #[cfg(not(debug_assertions))]
        {
            Self::load_from_vault()
        }

        #[cfg(debug_assertions)]
        {
            Self::load_debug_with_overrides()
        }
    }

    pub fn load_from_vault() -> Self {
        Self {
            app_env: "PRODUCTION".to_string(),
            api_key: reveal(VaultKey::FirebaseApiKey).to_string(),
            project_id: reveal(VaultKey::FirebaseProjectId).to_string(),
            auth_domain: reveal(VaultKey::FirebaseAuthDomain).to_string(),
            google_oauth_client_id: reveal(VaultKey::GoogleOauthClientId).to_string(),
            google_oauth_client_secret: String::new(),
        }
    }

    #[cfg(debug_assertions)]
    fn load_debug_with_overrides() -> Self {
        let base = Self::load_from_vault();
        let mut env_map = HashMap::<String, String>::new();

        let mut candidates: Vec<PathBuf> = Vec::new();
        if let Ok(exe) = std::env::current_exe() {
            if let Some(dir) = exe.parent() {
                candidates.push(dir.join("firebase_public.json"));
                candidates.push(dir.join(".env"));
            }
        }
        if let Ok(cwd) = std::env::current_dir() {
            candidates.push(cwd.join("firebase_public.json"));
            candidates.push(cwd.join(".env"));
            if let Some(parent) = cwd.parent() {
                candidates.push(parent.join(".env"));
                candidates.push(parent.join("firebase_public.json"));
            }
        }

        let mut pub_cfg: serde_json::Map<String, serde_json::Value> = serde_json::Map::new();
        for path in &candidates {
            if path.file_name().and_then(|n| n.to_str()) == Some("firebase_public.json")
                && path.exists()
            {
                if let Ok(raw) = fs::read_to_string(path) {
                    let clean = raw.trim_start_matches('\u{feff}');
                    if let Ok(serde_json::Value::Object(obj)) = serde_json::from_str(clean) {
                        pub_cfg = obj;
                        break;
                    }
                }
            }
        }

        for path in &candidates {
            if path.file_name().and_then(|n| n.to_str()) == Some(".env") && path.exists() {
                load_env_file(path, &mut env_map);
                break;
            }
        }

        let get_val = |env_k: &str, json_k: &str, fallback: &str| -> String {
            std::env::var(env_k)
                .ok()
                .filter(|s| !s.trim().is_empty())
                .or_else(|| env_map.get(env_k).cloned().filter(|s| !s.trim().is_empty()))
                .or_else(|| {
                    pub_cfg
                        .get(json_k)
                        .and_then(|v| v.as_str())
                        .map(str::trim)
                        .filter(|s| !s.is_empty())
                        .map(ToString::to_string)
                })
                .unwrap_or_else(|| fallback.to_string())
        };

        Self {
            app_env: get_val("APP_ENV", "app_env", &base.app_env),
            api_key: get_val("FIREBASE_API_KEY", "api_key", &base.api_key),
            project_id: get_val("FIREBASE_PROJECT_ID", "project_id", &base.project_id),
            auth_domain: get_val("FIREBASE_AUTH_DOMAIN", "auth_domain", &base.auth_domain),
            google_oauth_client_id: get_val(
                "GOOGLE_OAUTH_CLIENT_ID",
                "google_oauth_client_id",
                &base.google_oauth_client_id,
            ),
            google_oauth_client_secret: get_val(
                "GOOGLE_OAUTH_CLIENT_SECRET",
                "google_oauth_client_secret",
                "",
            ),
        }
    }
}

#[cfg(debug_assertions)]
fn load_env_file(path: &Path, out: &mut HashMap<String, String>) {
    if let Ok(content) = fs::read_to_string(path) {
        for line in content.trim_start_matches('\u{feff}').lines() {
            let trimmed = line.trim();
            if trimmed.is_empty() || trimmed.starts_with('#') {
                continue;
            }
            if let Some((k, v)) = trimmed.split_once('=') {
                out.insert(k.trim().to_string(), v.trim().to_string());
            }
        }
    }
}
