use std::collections::HashSet;
use std::fs;
use std::path::PathBuf;
use std::time::Duration;

use base64::engine::general_purpose::URL_SAFE_NO_PAD;
use base64::Engine;
use chrono::{DateTime, Utc};
use rand::Rng;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tokio::io::{AsyncReadExt, AsyncWriteExt};
use tokio::net::{TcpListener, TcpStream};

use omniseller_core::constants::{user_data_dir, APP_VERSION};
use omniseller_core::crypto::{clear_decrypt_cache, decrypt_data, encrypt_data};
use omniseller_core::hwid::{compute_hardware_id, device_display_name, legacy_hardware_id};
use omniseller_core::integrity::{
    device_hmac_hex, is_clock_integrity_ok, is_debugger_detected, trusted_now_unix,
    update_server_time_from_http_date, verify_device_hmac_hex,
};
use omniseller_core::models::{AuthSessionDto, UserProfileDto};
use omniseller_core::security::open_url_in_os;

use crate::config::FirebaseConfig;

const PROFILE_CACHE_MAX_AGE_SECS: f64 = 6.0 * 3600.0;
const PLACEHOLDER_DEVICE_ID: &str = "ADD_DEVICE_ID_HERE";

fn parse_semver_tuple(raw: &str) -> (u32, u32, u32) {
    let clean = raw.trim().trim_start_matches('v').trim_start_matches('V');
    let mut parts = clean.split('.').map(|p| {
        p.chars()
            .take_while(|c| c.is_ascii_digit())
            .collect::<String>()
            .parse::<u32>()
            .unwrap_or(0)
    });
    (
        parts.next().unwrap_or(0),
        parts.next().unwrap_or(0),
        parts.next().unwrap_or(0),
    )
}

fn is_newer_semver(candidate: &str, current: &str) -> bool {
    parse_semver_tuple(candidate) > parse_semver_tuple(current)
}

fn build_anti_mitm_auth_client() -> reqwest::Client {
    reqwest::Client::builder()
        .no_proxy()
        .pool_max_idle_per_host(4)
        .connect_timeout(Duration::from_secs(10))
        .timeout(Duration::from_secs(30))
        .user_agent("MarketDesk-Auth/2.2")
        .build()
        .unwrap_or_else(|_| reqwest::Client::new())
}

/// Validates core Firebase JWT claims (`iss`, `aud`, `sub`, `exp`) locally to block forged tokens.
pub fn verify_firebase_jwt_claims(
    id_token: &str,
    expected_uid: &str,
    project_id: &str,
) -> Result<(), String> {
    let mut parts = id_token.trim().split('.');
    let _hdr = parts.next().ok_or("Malformed auth token header")?;
    let payload_b64 = parts.next().ok_or("Malformed auth token payload")?;
    let sig = parts.next().ok_or("Malformed auth token signature")?;
    if sig.len() < 16 || parts.next().is_some() {
        return Err("Invalid JWT segment structure".to_string());
    }
    let decoded = URL_SAFE_NO_PAD
        .decode(payload_b64.as_bytes())
        .map_err(|_| "Auth token payload decode failed".to_string())?;
    let claims: Value =
        serde_json::from_slice(&decoded).map_err(|_| "Auth token payload JSON invalid".to_string())?;

    let aud = claims.get("aud").and_then(|v| v.as_str()).unwrap_or("");
    let expected_iss = format!("https://securetoken.google.com/{project_id}");
    let iss = claims.get("iss").and_then(|v| v.as_str()).unwrap_or("");
    let sub = claims.get("sub").and_then(|v| v.as_str()).unwrap_or("");
    let exp = claims.get("exp").and_then(|v| v.as_u64()).unwrap_or(0);

    if aud != project_id {
        return Err("Auth token project audience mismatch.".to_string());
    }
    if iss != expected_iss {
        return Err("Auth token issuer mismatch.".to_string());
    }
    if !expected_uid.is_empty() && sub != expected_uid {
        return Err("Auth token subject UID mismatch.".to_string());
    }
    // Allow 5-minute clock grace on expiry before triggering refresh
    let now = trusted_now_unix();
    if exp > 0 && exp + 300 < now {
        return Err("Auth token expired.".to_string());
    }
    Ok(())
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct StoredSession {
    uid: String,
    email: String,
    id_token: String,
    refresh_token: String,
}

pub struct AuthService {
    config: FirebaseConfig,
    http: reqwest::Client,
    data_dir: PathBuf,
    refresh_lock: tokio::sync::Mutex<()>,
    google_flow_lock: tokio::sync::Mutex<()>,
}

impl AuthService {
    pub fn new() -> Self {
        Self::with_data_dir(user_data_dir())
    }

    pub fn with_data_dir(data_dir: PathBuf) -> Self {
        Self {
            config: FirebaseConfig::load(),
            http: build_anti_mitm_auth_client(),
            data_dir,
            refresh_lock: tokio::sync::Mutex::new(()),
            google_flow_lock: tokio::sync::Mutex::new(()),
        }
    }

    fn session_file(&self) -> PathBuf {
        self.data_dir.join("session.json")
    }

    fn profile_cache_file(&self) -> PathBuf {
        self.data_dir.join("profile_cache.json")
    }

    fn load_session(&self) -> Option<StoredSession> {
        let raw = fs::read_to_string(self.session_file()).ok()?;
        let val: Value = serde_json::from_str(&raw).ok()?;
        let uid = val.get("uid")?.as_str()?.trim().to_string();
        let email = val.get("email").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
        let id_token = decrypt_data(val.get("id_token").and_then(|v| v.as_str()).unwrap_or(""));
        let refresh_token = decrypt_data(val.get("refresh_token").and_then(|v| v.as_str()).unwrap_or(""));
        if uid.is_empty() || id_token.is_empty() {
            return None;
        }
        Some(StoredSession {
            uid,
            email,
            id_token,
            refresh_token,
        })
    }

    fn save_session(&self, sess: &StoredSession) -> Result<(), String> {
        fs::create_dir_all(&self.data_dir).map_err(|e| e.to_string())?;
        let payload = json!({
            "uid": sess.uid,
            "email": sess.email,
            "id_token": encrypt_data(&sess.id_token)?,
            "refresh_token": encrypt_data(&sess.refresh_token)?,
        });
        let tmp = self.data_dir.join(format!("session.{}.tmp", uuid::Uuid::new_v4().simple()));
        let text = serde_json::to_string_pretty(&payload).map_err(|e| e.to_string())?;
        fs::write(&tmp, text).map_err(|e| e.to_string())?;
        fs::rename(&tmp, self.session_file()).map_err(|e| {
            let _ = fs::remove_file(&tmp);
            e.to_string()
        })
    }

    fn save_cached_profile(&self, profile: &UserProfileDto) -> Result<(), String> {
        let ts = trusted_now_unix() as f64;
        let inner = json!({
            "verified_at": ts,
            "profile": profile,
        });
        let inner_str = inner.to_string();
        let hmac = device_hmac_hex("profile_cache_v2", &inner_str);
        let envelope = json!({
            "inner": inner_str,
            "hmac": hmac,
        });
        let protected = encrypt_data(&envelope.to_string())?;
        let tmp = self.data_dir.join(format!("profile_cache.{}.tmp", uuid::Uuid::new_v4().simple()));
        let text = serde_json::to_string(&json!({ "protected": protected })).map_err(|e| e.to_string())?;
        fs::write(&tmp, text).map_err(|e| e.to_string())?;
        fs::rename(&tmp, self.profile_cache_file()).map_err(|e| {
            let _ = fs::remove_file(&tmp);
            e.to_string()
        })
    }

    fn load_cached_profile(&self, uid: &str) -> Option<UserProfileDto> {
        // Refuse offline grace cache if clock rollback or release debugger attachment is detected.
        if !is_clock_integrity_ok() {
            return None;
        }
        if !cfg!(debug_assertions) && is_debugger_detected() {
            return None;
        }
        let raw = fs::read_to_string(self.profile_cache_file()).ok()?;
        let val: Value = serde_json::from_str(&raw).ok()?;
        let protected = val.get("protected")?.as_str()?;
        #[cfg(windows)]
        if !protected.starts_with("dpapi:") {
            return None;
        }
        #[cfg(not(windows))]
        if !protected.starts_with("dpapi:") && !protected.starts_with("base64:") {
            return None;
        }
        let plain = decrypt_data(protected);
        let env_val: Value = serde_json::from_str(&plain).ok()?;
        let inner_str = env_val.get("inner")?.as_str()?;
        let expected_hmac = env_val.get("hmac")?.as_str()?;
        if !verify_device_hmac_hex("profile_cache_v2", inner_str, expected_hmac) {
            return None;
        }
        let decoded: Value = serde_json::from_str(inner_str).ok()?;
        let stamp = decoded.get("verified_at")?.as_f64()?;
        let now = trusted_now_unix() as f64;
        if !(0.0..=PROFILE_CACHE_MAX_AGE_SECS).contains(&(now - stamp)) {
            return None;
        }
        let p = decoded.get("profile")?;
        let dto = parse_profile_value(p, uid);
        if dto.uid == uid { Some(dto) } else { None }
    }

    pub fn sign_out(&self) {
        let _ = fs::remove_file(self.session_file());
        let _ = fs::remove_file(self.profile_cache_file());
        clear_decrypt_cache();
    }

    pub async fn auth_session(&self, force_refresh: bool) -> AuthSessionDto {
        let hwid = compute_hardware_id();
        let device_name = device_display_name();

        let Some(mut sess) = self.load_session() else {
            return AuthSessionDto {
                signed_in: false,
                user: None,
                hwid,
                device_name,
                license_allowed: false,
                license_message: "Authentication required. Please sign in to your MarketDesk account."
                    .to_string(),
            };
        };

        // Verify Firebase JWT claims locally; refresh transparently if expired, or reject tampered tokens.
        if let Err(claim_err) =
            verify_firebase_jwt_claims(&sess.id_token, &sess.uid, &self.config.project_id)
        {
            if claim_err.contains("expired") {
                let _ = self.refresh_session(&mut sess).await;
            } else {
                self.sign_out();
                return AuthSessionDto {
                    signed_in: false,
                    user: None,
                    hwid,
                    device_name,
                    license_allowed: false,
                    license_message: "Session integrity check failed. Please sign in again."
                        .to_string(),
                };
            }
        }

        let legacy_hwid = legacy_hardware_id();
        let mut profile = if !force_refresh {
            self.load_cached_profile(&sess.uid)
        } else {
            None
        };

        if profile.is_none() || force_refresh {
            if let Ok(mut p) = self.fetch_firestore_profile(&mut sess).await {
                if let Ok((_, _, verified)) = self.lookup_account_identity(&mut sess).await {
                    p.email_verified = p.email_verified || verified;
                }
                if p.status.eq_ignore_ascii_case("active")
                    && !evaluate_device_authorized(&p, &hwid, &legacy_hwid)
                {
                    if let Ok(sub_devices) = self.fetch_device_subcollection_ids(&mut sess).await {
                        merge_device_ids(&mut p.authorized_devices, sub_devices);
                    }
                }
                let _ = self.save_cached_profile(&p);
                profile = Some(p);
            } else if profile.is_none() {
                profile = self.load_cached_profile(&sess.uid);
            }
        }

        let mut user = profile.unwrap_or_else(|| UserProfileDto {
            uid: sess.uid.clone(),
            email: sess.email.clone(),
            display_name: sess
                .email
                .split('@')
                .next()
                .unwrap_or("User")
                .to_string(),
            email_verified: false,
            status: "pending".to_string(),
            account_id: format!("ACC-{}", &sess.uid[..sess.uid.len().min(8)].to_uppercase()),
            ..Default::default()
        });

        user.is_device_authorized = evaluate_device_authorized(&user, &hwid, &legacy_hwid);
        user.is_expired = evaluate_expired(&user.expires_at, &user.status);
        let (license_allowed, license_message) = check_license(&user);

        AuthSessionDto {
            signed_in: true,
            user: Some(user),
            hwid,
            device_name,
            license_allowed,
            license_message,
        }
    }

    pub async fn sign_in_email(&self, email: &str, password: &str) -> Result<AuthSessionDto, String> {
        let email = email.trim();
        if email.is_empty() || password.is_empty() {
            return Err("Email and password are required.".to_string());
        }
        let url = format!(
            "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={}",
            self.config.api_key
        );
        let resp = self
            .http
            .post(url)
            .json(&json!({
                "email": email,
                "password": password,
                "returnSecureToken": true
            }))
            .send()
            .await
            .map_err(|e| format!("Network error during sign-in: {e}"))?;

        let body: Value = resp.json().await.map_err(|e| format!("Invalid auth response: {e}"))?;
        if let Some(err) = body.get("error").and_then(|e| e.get("message")).and_then(|v| v.as_str()) {
            return Err(friendly_auth_error(err));
        }

        let sess = StoredSession {
            uid: body.get("localId").and_then(|v| v.as_str()).unwrap_or("").to_string(),
            email: body.get("email").and_then(|v| v.as_str()).unwrap_or(email).to_string(),
            id_token: body.get("idToken").and_then(|v| v.as_str()).unwrap_or("").to_string(),
            refresh_token: body.get("refreshToken").and_then(|v| v.as_str()).unwrap_or("").to_string(),
        };
        if sess.uid.is_empty() || sess.id_token.is_empty() {
            return Err("Incomplete authentication payload received.".to_string());
        }
        self.save_session(&sess)?;
        Ok(self.auth_session(true).await)
    }

    pub async fn sign_up_email(&self, email: &str, password: &str, display_name: &str) -> Result<AuthSessionDto, String> {
        let email = email.trim();
        if email.is_empty() || password.len() < 6 {
            return Err("Valid email and password (at least 6 characters) are required.".to_string());
        }
        let url = format!(
            "https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={}",
            self.config.api_key
        );
        let resp = self
            .http
            .post(url)
            .json(&json!({
                "email": email,
                "password": password,
                "returnSecureToken": true
            }))
            .send()
            .await
            .map_err(|e| format!("Network error during registration: {e}"))?;

        let body: Value = resp.json().await.map_err(|e| format!("Invalid registration response: {e}"))?;
        if let Some(err) = body.get("error").and_then(|e| e.get("message")).and_then(|v| v.as_str()) {
            return Err(friendly_auth_error(err));
        }

        let mut sess = StoredSession {
            uid: body.get("localId").and_then(|v| v.as_str()).unwrap_or("").to_string(),
            email: body.get("email").and_then(|v| v.as_str()).unwrap_or(email).to_string(),
            id_token: body.get("idToken").and_then(|v| v.as_str()).unwrap_or("").to_string(),
            refresh_token: body.get("refreshToken").and_then(|v| v.as_str()).unwrap_or("").to_string(),
        };
        if sess.uid.is_empty() || sess.id_token.is_empty() {
            return Err("Incomplete registration payload received.".to_string());
        }
        self.save_session(&sess)?;

        let friendly = format!("ACC-{}", &sess.uid[..sess.uid.len().min(8)].to_uppercase());
        let name = if display_name.trim().is_empty() {
            sess.email.split('@').next().unwrap_or("User").to_string()
        } else {
            display_name.trim().to_string()
        };
        let _ = self.provision_or_create_profile(&mut sess, &name, false).await;
        let _ = self.send_verification_oob(&sess.id_token).await;

        let profile = UserProfileDto {
            uid: sess.uid.clone(),
            email: sess.email.clone(),
            display_name: name,
            email_verified: false,
            status: "pending".to_string(),
            account_id: friendly,
            seat_limit: 0,
            ..Default::default()
        };
        let _ = self.save_cached_profile(&profile);
        Ok(self.auth_session(true).await)
    }

    /// Authenticates via the official Firebase Web Auth JS SDK hosted on a single-use
    /// localhost loopback bridge (`http://localhost:{port}/auth_start`), matching the Python
    /// client flow so Google OAuth works cleanly without shipping an OAuth client secret.
    pub async fn sign_in_with_google(&self) -> Result<AuthSessionDto, String> {
        if self.config.api_key.trim().is_empty() || self.config.project_id.trim().is_empty() {
            return Err("Firebase API key and Project ID are required for Google Sign-In.".to_string());
        }
        let _flow_guard = self.google_flow_lock.try_lock().map_err(|_| {
            "Google Sign-In is already open in your browser. Complete or close that browser tab first."
                .to_string()
        })?;

        let listener_v4 = TcpListener::bind("127.0.0.1:0")
            .await
            .map_err(|e| format!("Failed binding loopback OAuth listener: {e}"))?;
        let port = listener_v4.local_addr().map_err(|e| e.to_string())?.port();
        // Bind IPv6 loopback on the same ephemeral port when available so Windows `localhost`
        // resolution connects on either stack with zero Happy-Eyeballs delay.
        let listener_v6 = TcpListener::bind(format!("[::1]:{port}")).await.ok();

        let nonce_bytes: [u8; 24] = rand::rng().random();
        let oauth_nonce = URL_SAFE_NO_PAD.encode(nonce_bytes);
        let auth_domain = if self.config.auth_domain.trim().is_empty() {
            format!("{}.firebaseapp.com", self.config.project_id)
        } else {
            self.config.auth_domain.trim().to_string()
        };
        let auth_url = format!("http://localhost:{port}/auth_start?state={oauth_nonce}");

        open_url_in_os(&auth_url)?;

        let deadline = tokio::time::Instant::now() + Duration::from_secs(180);
        let bridge_html = build_google_bridge_html(
            &self.config.api_key,
            &auth_domain,
            &self.config.project_id,
            &oauth_nonce,
        );
        let expected_origin_localhost = format!("http://localhost:{port}");
        let expected_origin_ip = format!("http://127.0.0.1:{port}");

        let callback = loop {
            let remaining = deadline.saturating_duration_since(tokio::time::Instant::now());
            if remaining.is_zero() {
                return Err("Google Sign-In timed out waiting for browser authorization.".to_string());
            }

            let accept_res = tokio::time::timeout(remaining, async {
                match &listener_v6 {
                    Some(v6) => tokio::select! {
                        r = listener_v4.accept() => r,
                        r = v6.accept() => r,
                    },
                    None => listener_v4.accept().await,
                }
            })
            .await
            .map_err(|_| "Google Sign-In timed out waiting for browser authorization.".to_string())?;

            let Ok((mut socket, _)) = accept_res else {
                continue;
            };
            let Some(req) = read_http_request(&mut socket).await else {
                continue;
            };

            if req.method == "GET" && req.path == "/auth_start" {
                let state = extract_query_param_from_target(&req.target, "state").unwrap_or_default();
                if !constant_time_eq(&state, &oauth_nonce) {
                    let _ = send_http_status(&mut socket, "404 Not Found", "").await;
                    continue;
                }
                let resp = format!(
                    "HTTP/1.1 200 OK\r\nContent-Type: text/html; charset=utf-8\r\nReferrer-Policy: strict-origin\r\nX-Frame-Options: DENY\r\nCache-Control: no-store\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
                    bridge_html.len(),
                    bridge_html
                );
                let _ = socket.write_all(resp.as_bytes()).await;
                let _ = socket.shutdown().await;
                continue;
            }

            if req.method == "POST" && req.path == "/callback_token" {
                let origin_ok = req
                    .header("origin")
                    .map(|o| {
                        let o = o.trim();
                        o == expected_origin_localhost || o == expected_origin_ip
                    })
                    .unwrap_or(false);
                let state_ok = req
                    .header("x-callback-state")
                    .map(|s| constant_time_eq(s.trim(), &oauth_nonce))
                    .unwrap_or(false);
                if !origin_ok || !state_ok {
                    let _ = send_http_status(&mut socket, "403 Forbidden", "").await;
                    continue;
                }

                let Ok(payload) = serde_json::from_slice::<Value>(&req.body) else {
                    let _ = send_http_status(&mut socket, "400 Bad Request", "").await;
                    continue;
                };
                if let Some(err) = payload.get("error").and_then(|v| v.as_str()).filter(|s| !s.trim().is_empty()) {
                    let _ = send_http_status(&mut socket, "204 No Content", "").await;
                    return Err(friendly_auth_error(err));
                }

                let local_id = payload.get("localId").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
                let id_token = payload.get("idToken").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
                let email = payload.get("email").and_then(|v| v.as_str()).unwrap_or("").trim().to_string();
                let refresh_token = payload
                    .get("refreshToken")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();
                let display_name = payload
                    .get("displayName")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .trim()
                    .to_string();

                if local_id.is_empty() || id_token.is_empty() || email.is_empty() {
                    let _ = send_http_status(&mut socket, "400 Bad Request", "").await;
                    continue;
                }

                let _ = send_http_status(&mut socket, "204 No Content", "").await;
                break (local_id, email, display_name, id_token, refresh_token);
            }

            let _ = send_http_status(&mut socket, "204 No Content", "").await;
        };

        let (cb_uid, cb_email, cb_name, cb_id_token, cb_refresh_token) = callback;
        let mut sess = StoredSession {
            uid: cb_uid.clone(),
            email: cb_email.clone(),
            id_token: cb_id_token,
            refresh_token: cb_refresh_token,
        };

        let (canonical_uid, canonical_email, email_verified) =
            self.lookup_account_identity(&mut sess).await?;
        if !email_verified {
            return Err("Firebase could not verify the email address for this Google session.".to_string());
        }
        if canonical_uid != cb_uid || !canonical_email.eq_ignore_ascii_case(&cb_email) {
            return Err("Google account details did not match the verified Firebase account.".to_string());
        }
        sess.email = canonical_email;
        self.save_session(&sess)?;

        if self.fetch_firestore_profile(&mut sess).await.is_err() {
            let disp = if cb_name.is_empty() {
                sess.email.split('@').next().unwrap_or("User").to_string()
            } else {
                cb_name
            };
            let _ = self.provision_or_create_profile(&mut sess, &disp, true).await;
        }
        Ok(self.auth_session(true).await)
    }

    pub async fn send_password_reset(&self, email: &str) -> Result<String, String> {
        let url = format!(
            "https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={}",
            self.config.api_key
        );
        let resp = self
            .http
            .post(url)
            .json(&json!({ "requestType": "PASSWORD_RESET", "email": email.trim() }))
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().is_success() {
            Ok("Password reset email sent. Check your inbox.".to_string())
        } else {
            Err("Failed sending password reset email.".to_string())
        }
    }

    pub async fn resend_verification_email(&self) -> Result<String, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in first before requesting verification.".to_string())?;
        if let Err(err) = self.send_verification_oob(&sess.id_token).await {
            if self.refresh_session(&mut sess).await.is_ok() {
                self.send_verification_oob(&sess.id_token).await?;
            } else {
                return Err(err);
            }
        }
        Ok("Verification link sent. Check your inbox and spam folder.".to_string())
    }

    pub async fn check_email_verified(&self) -> Result<AuthSessionDto, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in first to check verification.".to_string())?;
        let (_, _, verified) = self.lookup_account_identity(&mut sess).await?;
        if !verified {
            return Err("Email is not verified yet. Open the verification email link first.".to_string());
        }
        if self.fetch_firestore_profile(&mut sess).await.is_err() {
            let name = sess.email.split('@').next().unwrap_or("User").to_string();
            let _ = self.provision_or_create_profile(&mut sess, &name, true).await;
        }
        Ok(self.auth_session(true).await)
    }

    async fn send_verification_oob(&self, id_token: &str) -> Result<(), String> {
        let url = format!(
            "https://identitytoolkit.googleapis.com/v1/accounts:sendOobCode?key={}",
            self.config.api_key
        );
        let resp = self
            .http
            .post(url)
            .json(&json!({ "requestType": "VERIFY_EMAIL", "idToken": id_token }))
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().is_success() {
            Ok(())
        } else {
            Err(format!("Verification email HTTP {}", resp.status()))
        }
    }

    async fn lookup_email_verified(&self, sess: &mut StoredSession) -> Result<bool, String> {
        let (_, _, verified) = self.lookup_account_identity(sess).await?;
        Ok(verified)
    }

    async fn lookup_account_identity(
        &self,
        sess: &mut StoredSession,
    ) -> Result<(String, String, bool), String> {
        let url = format!(
            "https://identitytoolkit.googleapis.com/v1/accounts:lookup?key={}",
            self.config.api_key
        );
        let mut resp = self
            .http
            .post(&url)
            .json(&json!({ "idToken": sess.id_token }))
            .send()
            .await
            .map_err(|e| e.to_string())?;
        let status_code = resp.status().as_u16();
        if (status_code == 400 || status_code == 401) && self.refresh_session(sess).await.is_ok() {
            resp = self
                .http
                .post(&url)
                .json(&json!({ "idToken": sess.id_token }))
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Err(format!("Identity lookup HTTP {}", resp.status()));
        }
        let body: Value = resp.json().await.map_err(|e| e.to_string())?;
        let user = body
            .get("users")
            .and_then(|u| u.as_array())
            .and_then(|arr| arr.first())
            .ok_or_else(|| "Firebase identity lookup returned no user record.".to_string())?;
        let canonical_uid = user
            .get("localId")
            .and_then(|v| v.as_str())
            .unwrap_or(&sess.uid)
            .trim()
            .to_string();
        let canonical_email = user
            .get("email")
            .and_then(|v| v.as_str())
            .unwrap_or(&sess.email)
            .trim()
            .to_string();
        let verified = user
            .get("emailVerified")
            .and_then(|v| v.as_bool())
            .unwrap_or(false);
        Ok((canonical_uid, canonical_email, verified))
    }

    async fn provision_or_create_profile(
        &self,
        sess: &mut StoredSession,
        display_name: &str,
        email_verified: bool,
    ) -> Result<(), String> {
        let fn_url = format!(
            "https://us-central1-{}.cloudfunctions.net/provisionUser",
            self.config.project_id
        );
        if let Ok(resp) = self
            .http
            .post(&fn_url)
            .bearer_auth(&sess.id_token)
            .json(&json!({ "data": { "displayName": display_name } }))
            .send()
            .await
        {
            if resp.status().is_success() {
                return Ok(());
            }
        }
        self.create_firestore_pending_profile(sess, display_name, email_verified)
            .await
    }

    /// Creates initial pending customer document matching root `firestore.rules` schema
    /// allowlist (`seatLimit: 0`, `authorizedDeviceIds: ["ADD_DEVICE_ID_HERE"]`, etc.).
    async fn create_firestore_pending_profile(
        &self,
        sess: &mut StoredSession,
        display_name: &str,
        email_verified: bool,
    ) -> Result<(), String> {
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/users?documentId={}",
            self.config.project_id, sess.uid
        );
        let now = Utc::now().to_rfc3339();
        let safe_name: String = display_name.trim().chars().take(100).collect();
        let body = json!({
            "fields": {
                "uid": { "stringValue": sess.uid },
                "email": { "stringValue": sess.email },
                "displayName": { "stringValue": safe_name },
                "emailVerified": { "booleanValue": email_verified },
                "status": { "stringValue": "pending" },
                "seatLimit": { "integerValue": "0" },
                "billingCycle": { "nullValue": null },
                "plan": { "nullValue": null },
                "subscription": { "nullValue": null },
                "authorizedDeviceIds": { "arrayValue": { "values": [{ "stringValue": PLACEHOLDER_DEVICE_ID }] } },
                "createdAt": { "stringValue": now },
                "updatedAt": { "stringValue": now },
            }
        });
        let resp = self
            .http
            .post(url)
            .bearer_auth(&sess.id_token)
            .json(&body)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().is_success() || resp.status().as_u16() == 409 {
            Ok(())
        } else {
            Err(format!("Create profile HTTP {}", resp.status()))
        }
    }

    async fn patch_firestore_fields(
        &self,
        sess: &mut StoredSession,
        fields: Value,
        field_paths: &[&str],
    ) -> Result<(), String> {
        let masks: String = field_paths
            .iter()
            .map(|p| format!("updateMask.fieldPaths={}", urlencoding::encode(p)))
            .collect::<Vec<_>>()
            .join("&");
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/users/{}?{masks}",
            self.config.project_id, sess.uid
        );
        let mut resp = self
            .http
            .patch(&url)
            .bearer_auth(&sess.id_token)
            .json(&json!({ "fields": fields }))
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(sess).await.is_ok() {
            resp = self
                .http
                .patch(&url)
                .bearer_auth(&sess.id_token)
                .json(&json!({ "fields": fields }))
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if resp.status().is_success() {
            Ok(())
        } else {
            let err_txt = resp.text().await.unwrap_or_default();
            Err(format!("Firestore update failed: {err_txt}"))
        }
    }

    /// Activates a strictly one-time server-persisted demo license (`1..=72` hours) tied to HWID.
    /// Calls `activateDemo` Cloud Function first; falls back to Spark Firestore update only if not deployed (404).
    pub async fn demo_activate(&self, hours: i64) -> Result<AuthSessionDto, String> {
        let clamped_hours = hours.clamp(1, 72);
        let hwid = compute_hardware_id();
        let dev_name = device_display_name();
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in before activating a trial demo.".to_string())?;

        if !self.lookup_email_verified(&mut sess).await.unwrap_or(false) {
            return Err("Verify your email address first before activating a 24h trial.".to_string());
        }

        let fn_url = format!(
            "https://us-central1-{}.cloudfunctions.net/activateDemo",
            self.config.project_id
        );
        if let Ok(resp) = self
            .http
            .post(&fn_url)
            .bearer_auth(&sess.id_token)
            .json(&json!({
                "data": {
                    "hours": clamped_hours,
                    "deviceId": hwid,
                    "deviceName": dev_name,
                    "osVersion": "Windows"
                }
            }))
            .send()
            .await
        {
            if resp.status().is_success() {
                return Ok(self.auth_session(true).await);
            }
            if resp.status().as_u16() != 404 {
                let err_body = resp.text().await.unwrap_or_default();
                let msg = extract_callable_error(&err_body)
                    .unwrap_or_else(|| "Trial demo activation declined by server.".to_string());
                return Err(msg);
            }
        }

        // Always verify authoritative Firestore trial eligibility before allowing Spark fallback.
        let existing = self
            .fetch_firestore_profile(&mut sess)
            .await
            .map_err(|e| format!("Could not verify trial eligibility online: {e}"))?;
        if existing.demo_used
            || existing.plan_id.eq_ignore_ascii_case("demo")
            || existing.plan_id.starts_with("demo")
            || existing.plan_name.to_ascii_lowercase().contains("demo")
        {
            return Err("Free demo trial has already been used on this account. Please select a plan.".to_string());
        }

        let now = Utc::now();
        let expires_at = (now + chrono::Duration::hours(clamped_hours)).to_rfc3339();
        let now_str = now.to_rfc3339();
        let plan_name = format!("{clamped_hours}-Hour Free Demo");
        let billing_cycle = format!("demo_{clamped_hours}h");

        let fields = json!({
            "status": { "stringValue": "active" },
            "billingCycle": { "stringValue": billing_cycle },
            "seatLimit": { "integerValue": "1" },
            "expiresAt": { "stringValue": expires_at },
            "demo_used": { "booleanValue": true },
            "demoUsed": { "booleanValue": true },
            "demo_activated_at": { "stringValue": now_str },
            "authorizedDeviceIds": { "arrayValue": { "values": [{ "stringValue": hwid }] } },
            "authorizedDevices": { "arrayValue": { "values": [{ "stringValue": hwid }] } },
            "plan": {
                "mapValue": {
                    "fields": {
                        "plan_id": { "stringValue": "demo" },
                        "plan_name": { "stringValue": plan_name },
                        "billing_cycle": { "stringValue": billing_cycle },
                        "activated_at": { "stringValue": now_str },
                        "expires_at": { "stringValue": expires_at }
                    }
                }
            },
            "updatedAt": { "stringValue": now_str }
        });

        self.patch_firestore_fields(
            &mut sess,
            fields,
            &[
                "status",
                "billingCycle",
                "seatLimit",
                "expiresAt",
                "demo_used",
                "demoUsed",
                "demo_activated_at",
                "authorizedDeviceIds",
                "authorizedDevices",
                "plan",
                "updatedAt",
            ],
        )
        .await
        .map_err(|_| {
            "Instant trial activation is managed server-side. Message Lashary Support on WhatsApp or deploy Cloud Functions (`activateDemo`).".to_string()
        })?;

        Ok(self.auth_session(true).await)
    }

    /// Registers the current workstation HWID via Firebase `registerDevice` Cloud Function
    /// (with seat-bounded Spark Firestore fallback).
    pub async fn register_device(&self) -> Result<AuthSessionDto, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in before registering a device seat.".to_string())?;
        let hwid = compute_hardware_id();
        let dev_name = device_display_name();
        let url = format!(
            "https://us-central1-{}.cloudfunctions.net/registerDevice",
            self.config.project_id
        );
        if let Ok(r) = self
            .http
            .post(&url)
            .bearer_auth(&sess.id_token)
            .json(&json!({
                "data": {
                    "deviceId": hwid,
                    "deviceName": dev_name,
                    "osVersion": "Windows"
                }
            }))
            .send()
            .await
        {
            let status = r.status();
            if status.is_success() {
                return Ok(self.auth_session(true).await);
            }
            if status.as_u16() != 404 {
                let err_body = r.text().await.unwrap_or_default();
                let msg = extract_callable_error(&err_body)
                    .unwrap_or_else(|| format!("Device registration denied (HTTP {status})."));
                return Err(msg);
            }
        }

        // Spark-mode Firestore seat-checked registration fallback
        let profile = self.fetch_firestore_profile(&mut sess).await?;
        let mut devices = profile.authorized_devices.clone();
        if !devices.iter().any(|d| d.eq_ignore_ascii_case(&hwid)) {
            if (devices.len() as i32) >= profile.seat_limit.max(1) {
                return Err(format!(
                    "Device seat limit reached ({}/{} seats used). Upgrade plan or remove an old device.",
                    devices.len(),
                    profile.seat_limit.max(1)
                ));
            }
            devices.push(hwid.clone());
            let dev_vals: Vec<Value> = devices.into_iter().map(|d| json!({ "stringValue": d })).collect();
            self.patch_firestore_fields(
                &mut sess,
                json!({
                    "authorizedDeviceIds": { "arrayValue": { "values": dev_vals.clone() } },
                    "authorizedDevices": { "arrayValue": { "values": dev_vals } },
                    "updatedAt": { "stringValue": Utc::now().to_rfc3339() }
                }),
                &["authorizedDeviceIds", "authorizedDevices", "updatedAt"],
            )
            .await
            .map_err(|_| {
                format!(
                    "Self-service device binding requires Cloud Functions (`registerDevice`) or admin approval. Send HWID {hwid} via WhatsApp."
                )
            })?;
        }
        Ok(self.auth_session(true).await)
    }

    pub async fn save_plan_selection(&self, plan_id: &str, billing_cycle: &str) -> Result<AuthSessionDto, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in before selecting a subscription plan.".to_string())?;
        let plans = pricing_catalogue();
        let tier = plans
            .into_iter()
            .find(|p| p.id.eq_ignore_ascii_case(plan_id.trim()))
            .ok_or_else(|| "Unknown subscription plan.".to_string())?;
        let cycle = if billing_cycle.eq_ignore_ascii_case("annual") { "annual" } else { "monthly" };
        let now_str = Utc::now().to_rfc3339();
        self.patch_firestore_fields(
            &mut sess,
            json!({
                "billingCycle": { "stringValue": cycle },
                "plan": {
                    "mapValue": {
                        "fields": {
                            "plan_id": { "stringValue": tier.id },
                            "plan_name": { "stringValue": tier.name },
                            "billing_cycle": { "stringValue": cycle }
                        }
                    }
                },
                "updatedAt": { "stringValue": now_str }
            }),
            &["billingCycle", "plan", "updatedAt"],
        )
        .await?;
        Ok(self.auth_session(true).await)
    }

    pub async fn fetch_broadcast_notice(&self) -> Option<Value> {
        let mut sess = self.load_session();
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/broadcasts/latest",
            self.config.project_id
        );
        let mut req = self.http.get(&url);
        if let Some(ref s) = sess {
            req = req.bearer_auth(&s.id_token);
        }
        let mut resp = req.send().await.ok()?;
        if resp.status().as_u16() == 401 {
            if let Some(ref mut s) = sess {
                if self.refresh_session(s).await.is_ok() {
                    resp = self.http.get(&url).bearer_auth(&s.id_token).send().await.ok()?;
                }
            }
        }
        if !resp.status().is_success() {
            return None;
        }
        let doc: Value = resp.json().await.ok()?;
        let fields = doc.get("fields")?.as_object()?;
        if fields
            .get("active")
            .and_then(|v| v.get("booleanValue"))
            .and_then(|v| v.as_bool())
            == Some(false)
        {
            return None;
        }
        let s = |k: &str| {
            fields
                .get(k)
                .and_then(|v| v.get("stringValue"))
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string()
        };
        let title = s("title");
        if title.is_empty() {
            return None;
        }
        let lvl = {
            let l = s("level");
            if l.is_empty() { s("type") } else { l }
        };
        let download_url = s("downloadUrl");
        let target_version = s("targetVersion");
        // Suppress stale release banners targeting an older or already-installed version,
        // while allowing "all" / "*" broadcasts to reach every installed version.
        let tv_trimmed = target_version.trim();
        let is_wildcard = tv_trimmed.is_empty()
            || tv_trimmed.eq_ignore_ascii_case("all")
            || tv_trimmed == "*";
        if !is_wildcard && !is_newer_semver(tv_trimmed, APP_VERSION) {
            return None;
        }
        let message = s("message");
        let lower_t = title.to_ascii_lowercase();
        if (lower_t.contains("v2.0") || lower_t.contains("omniseller v2"))
            && !is_newer_semver("2.0.0", APP_VERSION)
        {
            return None;
        }
        let mandatory = fields
            .get("mandatory")
            .and_then(|v| v.get("booleanValue"))
            .and_then(|v| v.as_bool())
            .unwrap_or(false);
        Some(json!({
            "title": title.replace("OmniSeller", "MarketDesk"),
            "message": message.replace("OmniSeller", "MarketDesk"),
            "level": if lvl.is_empty() { "info".to_string() } else { lvl },
            "downloadUrl": download_url,
            "targetVersion": target_version,
            "mandatory": mandatory,
        }))
    }

    pub async fn list_support_messages(&self, limit: usize) -> Result<Vec<Value>, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in first to access support messages.".to_string())?;
        let lim = limit.clamp(1, 100) as i64;
        let query_url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/supportThreads/{}:runQuery",
            self.config.project_id,
            urlencoding::encode(&sess.uid)
        );
        let query_body = json!({
            "structuredQuery": {
                "from": [{ "collectionId": "messages" }],
                "orderBy": [{ "field": { "fieldPath": "createdAt" }, "direction": "DESCENDING" }],
                "limit": lim
            }
        });
        let mut resp = self
            .http
            .post(&query_url)
            .bearer_auth(&sess.id_token)
            .json(&query_body)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(&mut sess).await.is_ok() {
            resp = self
                .http
                .post(&query_url)
                .bearer_auth(&sess.id_token)
                .json(&query_body)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if resp.status().as_u16() == 404 {
            return Ok(Vec::new());
        }
        if !resp.status().is_success() {
            return Err(format!("Support list HTTP {}", resp.status()));
        }
        let body: Value = resp.json().await.map_err(|e| e.to_string())?;
        let mut messages: Vec<Value> = body
            .as_array()
            .map(|rows| {
                rows.iter()
                    .filter_map(|row| {
                        let doc = row.get("document")?;
                        let doc_name = doc.get("name").and_then(|v| v.as_str()).unwrap_or("");
                        let id = doc_name.rsplit('/').next().unwrap_or("").to_string();
                        let f = doc.get("fields")?.as_object()?;
                        let gs = |k: &str| {
                            f.get(k)
                                .and_then(|v| v.get("stringValue").or_else(|| v.get("timestampValue")))
                                .and_then(|v| v.as_str())
                                .unwrap_or("")
                                .to_string()
                        };
                        let created = {
                            let c = gs("createdAt");
                            if c.is_empty() { gs("timestamp") } else { c }
                        };
                        let cname = {
                            let n = gs("customerName");
                            if n.is_empty() { gs("senderName") } else { n }
                        };
                        let cemail = {
                            let e = gs("customerEmail");
                            if e.is_empty() { gs("email") } else { e }
                        };
                        Some(json!({
                            "id": if id.is_empty() { created.clone() } else { id },
                            "uid": gs("uid"),
                            "sender": gs("sender"),
                            "senderName": cname,
                            "text": gs("text"),
                            "timestamp": created,
                            "createdAt": created,
                            "customerEmail": cemail,
                            "customerName": cname,
                            "status": gs("status"),
                        }))
                    })
                    .collect()
            })
            .unwrap_or_default();
        messages.sort_by(|a, b| {
            a["createdAt"]
                .as_str()
                .unwrap_or("")
                .cmp(b["createdAt"].as_str().unwrap_or(""))
        });
        Ok(messages)
    }

    pub async fn send_support_message(&self, text: &str, customer_name: &str) -> Result<Value, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in first to send a support message.".to_string())?;
        let normalized: String = text.split_whitespace().collect::<Vec<_>>().join(" ");
        if normalized.is_empty() {
            return Err("Write a message first.".to_string());
        }
        if normalized.chars().count() > 2000 {
            return Err("Messages can contain up to 2,000 characters.".to_string());
        }
        let doc_id = uuid::Uuid::new_v4().simple().to_string();
        let created_at = Utc::now().to_rfc3339();
        let cname = if customer_name.trim().is_empty() {
            sess.email.split('@').next().unwrap_or("Customer").to_string()
        } else {
            customer_name.trim().to_string()
        };
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/supportThreads/{}/messages?documentId={doc_id}",
            self.config.project_id,
            urlencoding::encode(&sess.uid)
        );
        let payload = json!({
            "fields": {
                "uid": { "stringValue": sess.uid },
                "sender": { "stringValue": "customer" },
                "text": { "stringValue": normalized },
                "createdAt": { "stringValue": created_at },
                "timestamp": { "stringValue": created_at },
                "customerEmail": { "stringValue": sess.email },
                "email": { "stringValue": sess.email },
                "customerName": { "stringValue": cname },
                "status": { "stringValue": "sent" }
            }
        });
        // Keep parent supportThreads/{uid} summary document synchronized for Admin Portal queries.
        let thread_url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/supportThreads/{}?updateMask.fieldPaths=uid&updateMask.fieldPaths=customerEmail&updateMask.fieldPaths=customerName&updateMask.fieldPaths=lastMessage&updateMask.fieldPaths=updatedAt",
            self.config.project_id,
            urlencoding::encode(&sess.uid)
        );
        let _ = self
            .http
            .patch(&thread_url)
            .bearer_auth(&sess.id_token)
            .json(&json!({
                "fields": {
                    "uid": { "stringValue": sess.uid },
                    "customerEmail": { "stringValue": sess.email },
                    "customerName": { "stringValue": cname },
                    "lastMessage": { "stringValue": normalized.chars().take(160).collect::<String>() },
                    "updatedAt": { "stringValue": created_at },
                }
            }))
            .send()
            .await;
        let mut resp = self
            .http
            .post(&url)
            .bearer_auth(&sess.id_token)
            .json(&payload)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(&mut sess).await.is_ok() {
            resp = self
                .http
                .post(&url)
                .bearer_auth(&sess.id_token)
                .json(&payload)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Err(format!("Support send HTTP {}", resp.status()));
        }
        Ok(json!({
            "id": doc_id,
            "uid": sess.uid,
            "sender": "customer",
            "senderName": cname,
            "text": normalized,
            "timestamp": created_at,
            "createdAt": created_at,
            "customerEmail": sess.email,
            "customerName": cname,
            "status": "sent",
        }))
    }

    /// Synchronizes user's telemetry consent flag to Firestore `users/{uid}.telemetry_opted_in`
    /// matching deployed `isSafeProfileUpdate(userId)` rules.
    pub async fn sync_telemetry_consent(&self, opted_in: bool) -> Result<(), String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Not signed in.".to_string())?;
        let now_iso = chrono::Utc::now().to_rfc3339();
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/users/{}?updateMask.fieldPaths=telemetry_opted_in&updateMask.fieldPaths=updatedAt",
            self.config.project_id,
            urlencoding::encode(&sess.uid)
        );
        let body = json!({
            "fields": {
                "telemetry_opted_in": { "booleanValue": opted_in },
                "updatedAt": { "stringValue": now_iso }
            }
        });
        let mut resp = self
            .http
            .patch(&url)
            .bearer_auth(&sess.id_token)
            .json(&body)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(&mut sess).await.is_ok() {
            resp = self
                .http
                .patch(&url)
                .bearer_auth(&sess.id_token)
                .json(&body)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Err(format!("Telemetry consent sync HTTP {}", resp.status()));
        }
        Ok(())
    }

    /// Submits a sanitized bug, crash, selector-miss, or DeskPilot agent improvement report
    /// to live Firestore `telemetry_crashes/{crashId}` conforming strictly to `isValidCrashReport`.
    pub async fn submit_telemetry_report(
        &self,
        crash_id: &str,
        error_type: &str,
        error_message: &str,
        stack_trace: &str,
        system_specs: &Value,
        context: &Value,
        notes: &str,
        telemetry_opted_in: bool,
    ) -> Result<String, String> {
        let mut sess = self
            .load_session()
            .ok_or_else(|| "Sign in required before submitting server telemetry.".to_string())?;
        let clean_id: String = crash_id
            .chars()
            .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '_')
            .take(120)
            .collect();
        let doc_id = if clean_id.is_empty() {
            uuid::Uuid::new_v4().simple().to_string()
        } else {
            clean_id
        };
        let now_iso = chrono::Utc::now().to_rfc3339();
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/telemetry_crashes?documentId={}",
            self.config.project_id,
            urlencoding::encode(&doc_id)
        );

        let to_fs_map = |val: &Value| -> Value {
            let mut m = serde_json::Map::new();
            if let Some(obj) = val.as_object() {
                for (k, v) in obj {
                    let fv = match v {
                        Value::String(s) => json!({ "stringValue": s.chars().take(500).collect::<String>() }),
                        Value::Bool(b) => json!({ "booleanValue": b }),
                        Value::Number(n) => {
                            if let Some(i) = n.as_i64() {
                                json!({ "integerValue": i.to_string() })
                            } else {
                                json!({ "doubleValue": n.as_f64().unwrap_or(0.0) })
                            }
                        }
                        _ => json!({ "stringValue": v.to_string().chars().take(400).collect::<String>() }),
                    };
                    m.insert(k.clone(), fv);
                }
            }
            json!({ "mapValue": { "fields": m } })
        };

        let payload = json!({
            "fields": {
                "crashId": { "stringValue": doc_id },
                "timestamp": { "stringValue": now_iso },
                "errorType": { "stringValue": error_type.chars().take(190).collect::<String>() },
                "errorMessage": { "stringValue": error_message.chars().take(1950).collect::<String>() },
                "stackTrace": { "stringValue": stack_trace.chars().take(19000).collect::<String>() },
                "systemSpecs": to_fs_map(system_specs),
                "context": to_fs_map(context),
                "telemetry_opted_in": { "booleanValue": telemetry_opted_in },
                "uid": { "stringValue": sess.uid },
                "appVersion": { "stringValue": omniseller_core::constants::APP_VERSION },
                "platform": { "stringValue": format!("{}-{}", std::env::consts::OS, std::env::consts::ARCH) },
                "status": { "stringValue": "new" },
                "notes": { "stringValue": notes.chars().take(4800).collect::<String>() }
            }
        });

        let mut resp = self
            .http
            .post(&url)
            .bearer_auth(&sess.id_token)
            .json(&payload)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(&mut sess).await.is_ok() {
            resp = self
                .http
                .post(&url)
                .bearer_auth(&sess.id_token)
                .json(&payload)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Err(format!("Server telemetry HTTP {}", resp.status()));
        }
        Ok(doc_id)
    }

    async fn refresh_session(&self, sess: &mut StoredSession) -> Result<(), String> {
        let _guard = self.refresh_lock.lock().await;
        // Re-check disk in case another caller already refreshed tokens while waiting on the lock.
        if let Some(latest) = self.load_session() {
            if latest.uid == sess.uid && latest.id_token != sess.id_token && !latest.id_token.is_empty() {
                *sess = latest;
                return Ok(());
            }
        }
        if sess.refresh_token.is_empty() {
            return Err("Missing refresh token".to_string());
        }
        let url = format!(
            "https://securetoken.googleapis.com/v1/token?key={}",
            self.config.api_key
        );
        let resp = self
            .http
            .post(url)
            .form(&[("grant_type", "refresh_token"), ("refresh_token", &sess.refresh_token)])
            .send()
            .await
            .map_err(|e| e.to_string())?;
        let val: Value = resp.json().await.map_err(|e| e.to_string())?;
        let new_id = val.get("id_token").and_then(|v| v.as_str()).ok_or("No id_token")?;
        let new_ref = val.get("refresh_token").and_then(|v| v.as_str()).unwrap_or(&sess.refresh_token);
        sess.id_token = new_id.to_string();
        sess.refresh_token = new_ref.to_string();
        self.save_session(sess)
    }

    async fn fetch_firestore_profile(&self, sess: &mut StoredSession) -> Result<UserProfileDto, String> {
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/users/{}",
            self.config.project_id, sess.uid
        );
        let mut resp = self
            .http
            .get(&url)
            .bearer_auth(&sess.id_token)
            .send()
            .await
            .map_err(|e| e.to_string())?;

        if resp.status().as_u16() == 401 && self.refresh_session(sess).await.is_ok() {
            resp = self
                .http
                .get(&url)
                .bearer_auth(&sess.id_token)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Err(format!("Firestore HTTP {}", resp.status()));
        }
        if let Some(date_val) = resp.headers().get("date").and_then(|h| h.to_str().ok()) {
            update_server_time_from_http_date(date_val);
        }
        let doc: Value = resp.json().await.map_err(|e| e.to_string())?;
        let fields = doc.get("fields").and_then(|v| v.as_object()).ok_or("No fields")?;

        let str_field = |k: &str| -> String {
            fields
                .get(k)
                .and_then(|v| v.get("stringValue").or_else(|| v.get("timestampValue")))
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string()
        };
        let bool_field = |k: &str| -> bool {
            fields.get(k).and_then(|v| v.get("booleanValue")).and_then(|v| v.as_bool()).unwrap_or(false)
        };
        let int_field = |k: &str| -> i32 {
            fields
                .get(k)
                .and_then(|v| v.get("integerValue"))
                .and_then(|v| v.as_str().and_then(|s| s.parse::<i32>().ok()).or_else(|| v.as_i64().map(|n| n as i32)))
                .unwrap_or(0)
        };
        let mut devices = Vec::new();
        for key in [
            "authorizedDeviceIds",
            "validAuthorizedDeviceIds",
            "authorizedDevices",
            "authorized_devices",
        ] {
            if let Some(arr) = fields
                .get(key)
                .and_then(|v| v.get("arrayValue"))
                .and_then(|v| v.get("values"))
                .and_then(|v| v.as_array())
            {
                let parsed: Vec<String> = arr
                    .iter()
                    .filter_map(|x| {
                        x.get("stringValue")
                            .and_then(|s| s.as_str())
                            .map(ToString::to_string)
                            .or_else(|| {
                                x.get("mapValue")
                                    .and_then(|m| m.get("fields"))
                                    .and_then(|f| f.get("deviceId").or_else(|| f.get("device_id")))
                                    .and_then(|d| d.get("stringValue"))
                                    .and_then(|s| s.as_str())
                                    .map(ToString::to_string)
                            })
                    })
                    .collect();
                merge_device_ids(&mut devices, parsed);
            }
        }

        let plan_fields = fields
            .get("plan")
            .and_then(|v| v.get("mapValue"))
            .and_then(|m| m.get("fields"))
            .and_then(|f| f.as_object());
        let sub_fields = fields
            .get("subscription")
            .and_then(|v| v.get("mapValue"))
            .and_then(|m| m.get("fields"))
            .and_then(|f| f.as_object());
        let plan_string_scalar = str_field("plan");
        let plan_str = |k1: &str, k2: &str, k3: &str| -> String {
            plan_fields
                .and_then(|pf| pf.get(k1).or_else(|| pf.get(k2)).or_else(|| pf.get(k3)))
                .or_else(|| {
                    sub_fields.and_then(|sf| sf.get(k1).or_else(|| sf.get(k2)).or_else(|| sf.get(k3)))
                })
                .and_then(|v| v.get("stringValue").or_else(|| v.get("timestampValue")))
                .and_then(|v| v.as_str())
                .unwrap_or("")
                .to_string()
        };

        let seat_raw = int_field("seatLimit");
        let effective_seats = if seat_raw > 0 {
            seat_raw
        } else if !devices.is_empty() {
            devices.len() as i32
        } else {
            1
        };

        Ok(UserProfileDto {
            uid: sess.uid.clone(),
            email: {
                let e = str_field("email");
                if e.is_empty() { sess.email.clone() } else { e }
            },
            display_name: str_field("displayName"),
            email_verified: bool_field("emailVerified"),
            status: {
                let s = str_field("status");
                if s.is_empty() { "pending".to_string() } else { s }
            },
            plan_id: {
                let top = str_field("planId");
                let m = if top.is_empty() { plan_str("plan_id", "planId", "id") } else { top };
                if m.is_empty() { plan_string_scalar.clone() } else { m }
            },
            plan_name: {
                let top = str_field("planName");
                let m = if top.is_empty() { plan_str("plan_name", "planName", "name") } else { top };
                if m.is_empty() { plan_string_scalar } else { m }
            },
            expires_at: {
                let top = str_field("expiresAt");
                if top.is_empty() { plan_str("expires_at", "expiresAt", "endAt") } else { top }
            },
            seat_limit: effective_seats,
            authorized_devices: devices,
            is_device_authorized: false,
            account_id: {
                let a = str_field("accountId");
                let b = if a.is_empty() { str_field("friendlyAccountId") } else { a };
                if b.is_empty() {
                    format!("ACC-{}", &sess.uid[..sess.uid.len().min(8)].to_uppercase())
                } else {
                    b
                }
            },
            suspension_reason: str_field("suspensionReason"),
            demo_used: bool_field("demoUsed") || bool_field("demo_used"),
            is_expired: false,
        })
    }

    async fn fetch_device_subcollection_ids(&self, sess: &mut StoredSession) -> Result<Vec<String>, String> {
        let url = format!(
            "https://firestore.googleapis.com/v1/projects/{}/databases/(default)/documents/users/{}/devices?pageSize=50",
            self.config.project_id, sess.uid
        );
        let mut resp = self
            .http
            .get(&url)
            .bearer_auth(&sess.id_token)
            .send()
            .await
            .map_err(|e| e.to_string())?;
        if resp.status().as_u16() == 401 && self.refresh_session(sess).await.is_ok() {
            resp = self
                .http
                .get(&url)
                .bearer_auth(&sess.id_token)
                .send()
                .await
                .map_err(|e| e.to_string())?;
        }
        if !resp.status().is_success() {
            return Ok(Vec::new());
        }
        let body: Value = resp.json().await.map_err(|e| e.to_string())?;
        let mut out = Vec::new();
        if let Some(docs) = body.get("documents").and_then(|v| v.as_array()) {
            for d in docs {
                if let Some(id) = d
                    .get("fields")
                    .and_then(|f| f.get("deviceId"))
                    .and_then(|s| s.get("stringValue"))
                    .and_then(|v| v.as_str())
                    .or_else(|| d.get("name").and_then(|v| v.as_str()).and_then(|n| n.rsplit('/').next()))
                {
                    out.push(id.to_string());
                }
            }
        }
        Ok(out)
    }
}

#[derive(Debug, Clone, serde::Serialize, serde::Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SubscriptionPlanDto {
    pub id: String,
    pub name: String,
    pub seats: i32,
    pub concurrent_threads: i32,
    pub monthly_price_usd: i32,
    pub annual_price_usd: i32,
    pub monthly_price_pkr: i32,
    pub annual_price_pkr: i32,
    pub description: String,
}

/// Maps legacy plan identifiers (`starter`, `solo`, `elite`, `agency`, `enterprise`)
/// onto the MarketDesk v2.4.0 commercial ladder (`go`, `pro`, `pro_plus`, `max`)
/// so existing customer licenses remain 100% backward-compatible.
pub fn normalize_plan_id(raw: &str) -> &'static str {
    match raw.trim().to_ascii_lowercase().as_str() {
        "go" | "starter" | "solo" | "starter (solo)" => "go",
        "pro" | "professional" | "growth" => "pro",
        "pro_plus" | "pro+" | "pro plus" | "elite" | "elite enterprise" | "agency" => "pro_plus",
        "max" | "agency fleet" | "enterprise" | "fleet" => "max",
        _ => "go",
    }
}

pub fn pricing_catalogue() -> Vec<SubscriptionPlanDto> {
    vec![
        SubscriptionPlanDto {
            id: "go".into(),
            name: "Go".into(),
            seats: 1,
            concurrent_threads: 2,
            monthly_price_usd: 6,
            annual_price_usd: 48,
            monthly_price_pkr: 1249,
            annual_price_pkr: 9588,
            description: "Solo Starter • 1 PC, 2 parallel workers, Marketplace schedules, Aria free AI + Neural Voice, 10 Creator Studio renders/mo, 2 social channels.".into(),
        },
        SubscriptionPlanDto {
            id: "pro".into(),
            name: "Pro".into(),
            seats: 2,
            concurrent_threads: 5,
            monthly_price_usd: 18,
            annual_price_usd: 132,
            monthly_price_pkr: 3125,
            annual_price_pkr: 23988,
            description: "Most Popular • 2 PCs, 5 parallel workers, 50x Sharded Posting, Unlimited Creator Studio, 24/7 Auto-Inbox, 3 Daily Autopilot Pipelines, Ruflo Swarm Failover.".into(),
        },
        SubscriptionPlanDto {
            id: "pro_plus".into(),
            name: "Pro+".into(),
            seats: 5,
            concurrent_threads: 12,
            monthly_price_usd: 36,
            annual_price_usd: 276,
            monthly_price_pkr: 6249,
            annual_price_pkr: 47988,
            description: "Power Sellers & Studios • 5 PCs, 12 parallel workers, Unlimited Daily Autopilot (all 6 platforms), Comment-to-DM Funnels, Pay-Per-Call & Lead Finder, A/B Covers, 5 Brand Kits.".into(),
        },
        SubscriptionPlanDto {
            id: "max".into(),
            name: "Max".into(),
            seats: 15,
            concurrent_threads: 30,
            monthly_price_usd: 74,
            annual_price_usd: 564,
            monthly_price_pkr: 12499,
            annual_price_pkr: 95988,
            description: "Agencies & Fleets • 15 PCs, 30 parallel workers, Max-Depth 4x Ruflo Swarm + BlendRelay 3D Bridge, Unlimited Brand Kits & Workspaces, VIP WhatsApp onboarding.".into(),
        },
    ]
}

impl Default for AuthService {
    fn default() -> Self {
        Self::new()
    }
}

fn merge_device_ids(target: &mut Vec<String>, incoming: Vec<String>) {
    let mut seen: HashSet<String> = target.iter().map(|d| d.trim().to_ascii_uppercase()).collect();
    for item in incoming {
        let trimmed = item.trim();
        if trimmed.is_empty() || trimmed.eq_ignore_ascii_case(PLACEHOLDER_DEVICE_ID) {
            continue;
        }
        let key = trimmed.to_ascii_uppercase();
        if seen.insert(key) {
            target.push(trimmed.to_string());
        }
    }
}

fn evaluate_device_authorized(user: &UserProfileDto, hwid: &str, legacy_hwid: &str) -> bool {
    if user.authorized_devices.is_empty() {
        return false;
    }
    user.authorized_devices.iter().any(|d| {
        let trimmed = d.trim();
        !trimmed.eq_ignore_ascii_case(PLACEHOLDER_DEVICE_ID)
            && (trimmed.eq_ignore_ascii_case(hwid)
                || (!legacy_hwid.is_empty() && trimmed.eq_ignore_ascii_case(legacy_hwid)))
    })
}

fn evaluate_expired(expires_at: &str, status: &str) -> bool {
    if status.eq_ignore_ascii_case("expired") {
        return true;
    }
    let clean = expires_at.trim();
    if clean.is_empty() {
        return false;
    }
    if let Ok(dt) = DateTime::parse_from_rfc3339(clean) {
        let now_unix = omniseller_core::integrity::trusted_now_unix() as i64;
        return now_unix >= dt.timestamp();
    }
    // Fail closed if a non-empty expiry timestamp is malformed.
    true
}

pub fn check_license(user: &UserProfileDto) -> (bool, String) {
    if !user.email_verified {
        return (
            false,
            "Email verification required. Verify your email address to activate workspace access.".to_string(),
        );
    }
    let status = user.status.trim().to_ascii_lowercase();
    if status == "suspended" {
        return (false, "Account suspended by administrator. Please contact support.".to_string());
    }
    if user.is_expired || status == "expired" {
        return (
            false,
            "Subscription expired. Please renew your plan on WhatsApp to run automations.".to_string(),
        );
    }
    if status != "active" {
        return (
            false,
            "Account activation pending. Please select a plan or contact support on WhatsApp.".to_string(),
        );
    }
    if !user.is_device_authorized {
        return (
            false,
            "Device not authorized yet. Click Register This Device or upgrade your seat limit.".to_string(),
        );
    }
    (true, String::new())
}

fn parse_profile_value(v: &Value, uid: &str) -> UserProfileDto {
    let mut devices = Vec::new();
    for key in [
        "authorizedDeviceIds",
        "validAuthorizedDeviceIds",
        "authorizedDevices",
        "authorized_devices",
    ] {
        if let Some(arr) = v.get(key).and_then(|a| a.as_array()) {
            let parsed = arr
                .iter()
                .filter_map(|x| x.as_str().map(ToString::to_string))
                .collect();
            merge_device_ids(&mut devices, parsed);
        }
    }
    UserProfileDto {
        uid: v.get("uid").and_then(|s| s.as_str()).unwrap_or(uid).to_string(),
        email: v.get("email").and_then(|s| s.as_str()).unwrap_or("").to_string(),
        display_name: v.get("displayName").or_else(|| v.get("display_name")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
        email_verified: v.get("emailVerified").or_else(|| v.get("email_verified")).and_then(|s| s.as_bool()).unwrap_or(false),
        status: v.get("status").and_then(|s| s.as_str()).unwrap_or("pending").to_string(),
        plan_id: v.get("planId").or_else(|| v.get("plan_id")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
        plan_name: v.get("planName").or_else(|| v.get("plan_name")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
        expires_at: v.get("expiresAt").or_else(|| v.get("expires_at")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
        seat_limit: v.get("seatLimit").or_else(|| v.get("seat_limit")).and_then(|s| s.as_i64()).unwrap_or(1) as i32,
        authorized_devices: devices,
        is_device_authorized: false,
        account_id: v.get("accountId").or_else(|| v.get("friendly_account_id")).and_then(|s| s.as_str()).unwrap_or("").to_string(),
        suspension_reason: v.get("suspensionReason").and_then(|s| s.as_str()).unwrap_or("").to_string(),
        demo_used: v.get("demoUsed").or_else(|| v.get("demo_used")).and_then(|s| s.as_bool()).unwrap_or(false),
        is_expired: false,
    }
}

struct LoopbackHttpRequest {
    method: String,
    target: String,
    path: String,
    headers: Vec<(String, String)>,
    body: Vec<u8>,
}

impl LoopbackHttpRequest {
    fn header(&self, name: &str) -> Option<&str> {
        self.headers
            .iter()
            .find(|(k, _)| k.eq_ignore_ascii_case(name))
            .map(|(_, v)| v.as_str())
    }
}

async fn read_http_request(socket: &mut TcpStream) -> Option<LoopbackHttpRequest> {
    let mut raw = Vec::with_capacity(2048);
    let mut buf = [0u8; 4096];
    let mut header_end: Option<usize> = None;

    while raw.len() < 32_768 {
        let n = tokio::time::timeout(Duration::from_secs(3), socket.read(&mut buf))
            .await
            .ok()?
            .ok()?;
        if n == 0 {
            break;
        }
        raw.extend_from_slice(&buf[..n]);
        if let Some(pos) = raw.windows(4).position(|w| w == b"\r\n\r\n") {
            header_end = Some(pos + 4);
            break;
        }
    }

    let head_end = header_end?;
    let head_str = std::str::from_utf8(&raw[..head_end]).ok()?;
    let mut lines = head_str.split("\r\n");
    let request_line = lines.next()?;
    let mut parts = request_line.split_whitespace();
    let method = parts.next()?.to_ascii_uppercase();
    let target = parts.next()?.to_string();
    let path = target.split('?').next().unwrap_or(&target).to_string();

    let mut headers = Vec::new();
    let mut content_length = 0usize;
    for line in lines {
        if let Some((k, v)) = line.split_once(':') {
            let key = k.trim().to_string();
            let val = v.trim().to_string();
            if key.eq_ignore_ascii_case("content-length") {
                content_length = val.parse::<usize>().unwrap_or(0).min(32_768);
            }
            headers.push((key, val));
        }
    }

    let mut body = raw[head_end..].to_vec();
    while body.len() < content_length && body.len() < 32_768 {
        let n = tokio::time::timeout(Duration::from_secs(3), socket.read(&mut buf))
            .await
            .ok()?
            .ok()?;
        if n == 0 {
            break;
        }
        body.extend_from_slice(&buf[..n]);
    }
    body.truncate(content_length.min(body.len()));

    Some(LoopbackHttpRequest {
        method,
        target,
        path,
        headers,
        body,
    })
}

async fn send_http_status(socket: &mut TcpStream, status: &str, body: &str) -> Result<(), String> {
    let payload = format!(
        "HTTP/1.1 {status}\r\nContent-Type: text/plain; charset=utf-8\r\nCache-Control: no-store\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{body}",
        body.len()
    );
    socket.write_all(payload.as_bytes()).await.map_err(|e| e.to_string())?;
    let _ = socket.shutdown().await;
    Ok(())
}

fn constant_time_eq(a: &str, b: &str) -> bool {
    if a.len() != b.len() {
        return false;
    }
    let mut diff = 0u8;
    for (&x, &y) in a.as_bytes().iter().zip(b.as_bytes().iter()) {
        diff |= x ^ y;
    }
    diff == 0
}

fn extract_query_param_from_target(target: &str, key: &str) -> Option<String> {
    let (_, q) = target.split_once('?')?;
    for pair in q.split('&') {
        if let Some((k, v)) = pair.split_once('=') {
            if k == key {
                return urlencoding::decode(v).ok().map(|c| c.into_owned());
            }
        }
    }
    None
}

fn friendly_auth_error(raw: &str) -> String {
    let upper = raw.trim().to_ascii_uppercase();
    if upper.contains("INVALID_LOGIN_CREDENTIALS")
        || upper.contains("INVALID_PASSWORD")
        || upper.contains("EMAIL_NOT_FOUND")
    {
        return "Invalid email or password.".to_string();
    }
    if upper.contains("EMAIL_EXISTS") {
        return "An account with this email already exists. Try signing in instead.".to_string();
    }
    if upper.contains("WEAK_PASSWORD") {
        return "Password must be at least 6 characters long.".to_string();
    }
    if upper.contains("USER_DISABLED") {
        return "This account has been disabled by an administrator.".to_string();
    }
    if upper.contains("TOO_MANY_ATTEMPTS_TRY_LATER") {
        return "Too many sign-in attempts. Wait a few minutes and try again.".to_string();
    }
    if upper.contains("OPERATION_NOT_ALLOWED") {
        return "This sign-in method is not enabled in Firebase Authentication.".to_string();
    }
    if upper.contains("POPUP_CLOSED") || upper.contains("CANCELLED") {
        return "Google Sign-In was cancelled before completion.".to_string();
    }
    format!("Authentication failed: {}", raw.trim())
}

fn extract_callable_error(body: &str) -> Option<String> {
    let parsed: Value = serde_json::from_str(body).ok()?;
    parsed
        .get("error")
        .and_then(|e| e.get("message"))
        .and_then(|v| v.as_str())
        .or_else(|| parsed.get("message").and_then(|v| v.as_str()))
        .map(|s| s.trim().to_string())
        .filter(|s| !s.is_empty())
}

fn build_google_bridge_html(
    api_key: &str,
    auth_domain: &str,
    project_id: &str,
    nonce: &str,
) -> String {
    let config_json = json!({
        "apiKey": api_key,
        "authDomain": auth_domain,
        "projectId": project_id,
    })
    .to_string()
    .replace('<', r"\u003c");
    let nonce_json = serde_json::to_string(nonce).unwrap_or_else(|_| "\"\"".to_string());

    let template = r##"<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>MarketDesk — Google Authentication</title>
  <script src="https://www.gstatic.com/firebasejs/10.8.0/firebase-app-compat.js"></script>
  <script src="https://www.gstatic.com/firebasejs/10.8.0/firebase-auth-compat.js"></script>
  <style>
    * { box-sizing: border-box; margin: 0; padding: 0; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif;
      background: #0b0c10;
      color: #f4f4f6;
      min-height: 100vh;
      display: grid;
      place-items: center;
      padding: 24px;
    }
    .card {
      background: #141720;
      border: 1px solid #262b38;
      border-radius: 16px;
      padding: 32px 28px;
      width: 100%;
      max-width: 420px;
      text-align: center;
      box-shadow: 0 20px 50px rgba(0,0,0,0.45);
    }
    .badge {
      display: inline-block;
      font-size: 11px;
      font-weight: 600;
      letter-spacing: 0.04em;
      color: #eb5a28;
      background: rgba(235, 90, 40, 0.12);
      border: 1px solid rgba(235, 90, 40, 0.28);
      padding: 4px 10px;
      border-radius: 999px;
      margin-bottom: 14px;
    }
    h1 { font-size: 20px; font-weight: 600; margin-bottom: 8px; letter-spacing: -0.01em; }
    p { font-size: 13px; color: #9ca3af; line-height: 1.5; margin-bottom: 22px; }
    .google-btn {
      display: inline-flex;
      align-items: center;
      justify-content: center;
      gap: 10px;
      width: 100%;
      padding: 12px 18px;
      border-radius: 10px;
      border: 1px solid #2d3343;
      background: #ffffff;
      color: #111827;
      font-size: 14px;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.12s ease, background-color 0.15s ease;
    }
    .google-btn:hover { background: #f3f4f6; }
    .google-btn:active { transform: scale(0.98); }
    .spinner {
      display: none;
      width: 26px;
      height: 26px;
      margin: 0 auto 14px auto;
      border: 2.5px solid rgba(235, 90, 40, 0.2);
      border-top-color: #eb5a28;
      border-radius: 50%;
      animation: spin 0.75s linear infinite;
    }
    @keyframes spin { to { transform: rotate(360deg); } }
    .status {
      display: none;
      margin-top: 14px;
      padding: 11px 12px;
      border-radius: 10px;
      font-size: 12.5px;
      line-height: 1.45;
      background: rgba(239, 68, 68, 0.12);
      border: 1px solid rgba(239, 68, 68, 0.35);
      color: #fca5a5;
    }
    .redirect-link {
      display: none;
      margin-top: 14px;
      font-size: 12px;
      color: #eb5a28;
      text-decoration: underline;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="badge">MarketDesk by Lashary Softwares</div>
    <div id="spinner" class="spinner"></div>
    <h1 id="title">Continue with Google</h1>
    <p id="desc">Click below to choose your Google account and return to the MarketDesk desktop console.</p>
    <button id="google-btn" class="google-btn" onclick="startPopupAuth()">
      <svg width="18" height="18" viewBox="0 0 24 24" aria-hidden="true">
        <path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92c-.26 1.37-1.04 2.53-2.21 3.31v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.09z"/>
        <path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/>
        <path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.06H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.94l2.85-2.22.81-.63z"/>
        <path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.06l3.66 2.84c.87-2.6 3.3-4.52 6.16-4.52z"/>
      </svg>
      Continue with Google
    </button>
    <div id="status-box" class="status"></div>
    <a id="redirect-link" class="redirect-link" onclick="startRedirectAuth()">Popup blocked? Sign in with direct redirect</a>
  </div>
  <script>
    const firebaseConfig = __CONFIG_JSON__;
    const callbackState = __CALLBACK_STATE__;
    try { firebase.initializeApp(firebaseConfig); } catch (e) {}
    const provider = new firebase.auth.GoogleAuthProvider();
    provider.setCustomParameters({ prompt: 'select_account' });

    function showError(msg, allowRedirect) {
      document.getElementById('spinner').style.display = 'none';
      document.getElementById('google-btn').style.display = 'inline-flex';
      const box = document.getElementById('status-box');
      box.textContent = msg;
      box.style.display = 'block';
      document.getElementById('redirect-link').style.display = allowRedirect ? 'inline-block' : 'none';
    }

    function postResult(data) {
      document.getElementById('spinner').style.display = 'block';
      document.getElementById('google-btn').style.display = 'none';
      document.getElementById('status-box').style.display = 'none';
      document.getElementById('redirect-link').style.display = 'none';
      document.getElementById('title').textContent = 'Completing Sign-In...';
      document.getElementById('desc').textContent = 'Sending verified credentials back to MarketDesk.';

      fetch('/callback_token', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          'X-Callback-State': callbackState
        },
        body: JSON.stringify(data)
      }).then(function(resp) {
        if (!resp.ok) throw new Error('Desktop app declined authentication payload.');
        document.getElementById('spinner').style.display = 'none';
        document.getElementById('title').textContent = 'Signed in to MarketDesk';
        document.getElementById('desc').textContent = 'Authentication succeeded. You can close this browser tab and return to MarketDesk.';
        setTimeout(function() { window.close(); }, 1000);
      }).catch(function(err) {
        showError('Could not return session to desktop app: ' + (err.message || err), true);
      });
    }

    function handleUser(user) {
      user.getIdToken(true).then(function(idToken) {
        var refToken = user.refreshToken || (user.stsTokenManager && user.stsTokenManager.refreshToken) || '';
        postResult({
          localId: user.uid,
          email: user.email || '',
          displayName: user.displayName || '',
          idToken: idToken,
          refreshToken: refToken,
          emailVerified: !!user.emailVerified
        });
      }).catch(function(err) {
        showError('Could not retrieve Firebase token: ' + (err.message || err), false);
      });
    }

    function startPopupAuth() {
      document.getElementById('spinner').style.display = 'block';
      document.getElementById('status-box').style.display = 'none';
      firebase.auth().signInWithPopup(provider).then(function(res) {
        if (res && res.user) handleUser(res.user);
      }).catch(function(err) {
        if (err && err.code === 'auth/popup-blocked') {
          showError('Popup was blocked by your browser. Click direct redirect below.', true);
        } else if (err && err.code === 'auth/popup-closed-by-user') {
          showError('Popup was closed before completing Google Sign-In. Click above to try again.', true);
        } else {
          showError((err && (err.message || err.code)) || 'Google Sign-In failed.', true);
        }
      });
    }

    function startRedirectAuth() {
      document.getElementById('spinner').style.display = 'block';
      document.getElementById('google-btn').style.display = 'none';
      document.getElementById('status-box').style.display = 'none';
      document.getElementById('title').textContent = 'Redirecting to Google...';
      firebase.auth().signInWithRedirect(provider);
    }

    window.onload = function() {
      firebase.auth().getRedirectResult().then(function(res) {
        if (res && res.user) handleUser(res.user);
      }).catch(function(err) {
        showError((err && (err.message || err.code)) || 'Redirect authentication failed.', false);
      });
    };
  </script>
</body>
</html>"##;

    template
        .replace("__CONFIG_JSON__", &config_json)
        .replace("__CALLBACK_STATE__", &nonce_json)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_license_states_and_demo_bounds() {
        let mut user = UserProfileDto {
            email_verified: true,
            status: "active".into(),
            is_device_authorized: true,
            is_expired: false,
            ..Default::default()
        };
        assert!(check_license(&user).0);

        user.email_verified = false;
        assert!(!check_license(&user).0);
        user.email_verified = true;

        user.is_device_authorized = false;
        assert!(!check_license(&user).0);

        user.is_device_authorized = true;
        user.is_expired = true;
        assert!(!check_license(&user).0);

        user.is_expired = false;
        user.status = "suspended".into();
        assert!(!check_license(&user).0);

        assert!(!evaluate_device_authorized(&user, "LFM-1234567890ABCDEF", "HWID-LEGACY"));
        user.authorized_devices = vec!["ADD_DEVICE_ID_HERE".into(), "lfm-1234567890abcdef".into()];
        assert!(evaluate_device_authorized(&user, "LFM-1234567890ABCDEF", "HWID-LEGACY"));
        user.authorized_devices = vec!["hwid-legacy".into()];
        assert!(evaluate_device_authorized(&user, "LFM-1234567890ABCDEF", "HWID-LEGACY"));

        assert!(!evaluate_expired(&(Utc::now() + chrono::Duration::hours(24)).to_rfc3339(), "active"));
        assert!(evaluate_expired(&(Utc::now() - chrono::Duration::hours(1)).to_rfc3339(), "active"));
        assert_eq!(
            extract_query_param_from_target("/auth_start?state=abc%20123", "state").as_deref(),
            Some("abc 123")
        );
        assert!(constant_time_eq("nonce123", "nonce123"));
        assert!(!constant_time_eq("nonce123", "nonce124"));
        assert!(friendly_auth_error("INVALID_LOGIN_CREDENTIALS").contains("Invalid email"));
        assert_eq!(pricing_catalogue().len(), 4);
        assert_eq!(0_i64.clamp(1, 72), 1);
        assert_eq!(200_i64.clamp(1, 72), 72);

        let prof = parse_profile_value(
            &json!({
                "email": "op@example.com",
                "authorizedDeviceIds": ["ADD_DEVICE_ID_HERE", "LFM-AAAABBBBCCCCDDDD"],
                "planName": "Growth",
                "seatLimit": 3
            }),
            "uid123",
        );
        assert_eq!(prof.authorized_devices, vec!["LFM-AAAABBBBCCCCDDDD"]);
        assert!(evaluate_device_authorized(&prof, "lfm-aaaabbbbccccdddd", ""));
    }

    #[tokio::test]
    async fn parses_loopback_http_post_across_fragmented_writes() {
        let listener = TcpListener::bind("127.0.0.1:0").await.unwrap();
        let addr = listener.local_addr().unwrap();
        let client = tokio::spawn(async move {
            let mut stream = TcpStream::connect(addr).await.unwrap();
            let body = r#"{"localId":"u1","idToken":"tok.abc","email":"u@test.com"}"#;
            let head = format!(
                "POST /callback_token HTTP/1.1\r\nHost: localhost\r\nOrigin: http://localhost\r\nX-Callback-State: s123\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n",
                body.len()
            );
            stream.write_all(head.as_bytes()).await.unwrap();
            tokio::time::sleep(Duration::from_millis(15)).await;
            stream.write_all(&body.as_bytes()[..12]).await.unwrap();
            tokio::time::sleep(Duration::from_millis(15)).await;
            stream.write_all(&body.as_bytes()[12..]).await.unwrap();
            let mut reply = [0u8; 256];
            let _ = stream.read(&mut reply).await;
        });

        let (mut srv, _) = listener.accept().await.unwrap();
        let req = read_http_request(&mut srv).await.unwrap();
        assert_eq!(req.method, "POST");
        assert_eq!(req.path, "/callback_token");
        assert_eq!(req.header("x-callback-state"), Some("s123"));
        let parsed: Value = serde_json::from_slice(&req.body).unwrap();
        assert_eq!(parsed["localId"], "u1");
        send_http_status(&mut srv, "204 No Content", "").await.unwrap();
        client.await.unwrap();
    }

    #[test]
    fn validates_firebase_jwt_claims_strictly() {
        let now = trusted_now_unix();
        let make_jwt = |claims: Value| {
            let hdr = URL_SAFE_NO_PAD.encode(br#"{"alg":"RS256","typ":"JWT"}"#);
            let pay = URL_SAFE_NO_PAD.encode(claims.to_string().as_bytes());
            format!("{hdr}.{pay}.signature_placeholder_value_12345")
        };

        let good = make_jwt(json!({
            "aud": "lashary-fbmarketsuite",
            "iss": "https://securetoken.google.com/lashary-fbmarketsuite",
            "sub": "uid_abc",
            "exp": now + 3600
        }));
        assert!(verify_firebase_jwt_claims(&good, "uid_abc", "lashary-fbmarketsuite").is_ok());

        let wrong_proj = make_jwt(json!({
            "aud": "attacker-project",
            "iss": "https://securetoken.google.com/attacker-project",
            "sub": "uid_abc",
            "exp": now + 3600
        }));
        assert!(verify_firebase_jwt_claims(&wrong_proj, "uid_abc", "lashary-fbmarketsuite").is_err());

        let wrong_uid = make_jwt(json!({
            "aud": "lashary-fbmarketsuite",
            "iss": "https://securetoken.google.com/lashary-fbmarketsuite",
            "sub": "other_uid",
            "exp": now + 3600
        }));
        assert!(verify_firebase_jwt_claims(&wrong_uid, "uid_abc", "lashary-fbmarketsuite").is_err());

        let expired = make_jwt(json!({
            "aud": "lashary-fbmarketsuite",
            "iss": "https://securetoken.google.com/lashary-fbmarketsuite",
            "sub": "uid_abc",
            "exp": now.saturating_sub(3600)
        }));
        assert!(verify_firebase_jwt_claims(&expired, "uid_abc", "lashary-fbmarketsuite").is_err());
    }
}
