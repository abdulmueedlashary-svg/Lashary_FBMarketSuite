use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicBool, AtomicI64, AtomicU64, Ordering};
use std::time::{SystemTime, UNIX_EPOCH};

use base64::engine::general_purpose::STANDARD as BASE64;
use base64::Engine;
use chrono::DateTime;
use ed25519_dalek::{Signature, Verifier, VerifyingKey};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use crate::constants::user_data_dir;
use crate::crypto::{decrypt_data, encrypt_data};
use crate::hwid::compute_hardware_id;
use crate::vault::{reveal, VaultKey};

const MAX_CLOCK_ROLLBACK_SECS: i64 = 600;

static LAST_SERVER_UNIX: AtomicU64 = AtomicU64::new(0);
static LAST_CLOCK_SKEW_SECS: AtomicI64 = AtomicI64::new(0);
static CLOCK_ROLLBACK_DETECTED: AtomicBool = AtomicBool::new(false);
static DEBUGGER_DETECTED: AtomicBool = AtomicBool::new(false);
static STARTUP_SANITIZED: AtomicBool = AtomicBool::new(false);

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SecurityPostureReport {
    pub encrypted_vault_active: bool,
    pub release_config_locked: bool,
    pub anti_mitm_tls_active: bool,
    pub dpapi_active: bool,
    pub devtools_locked: bool,
    pub clock_integrity_ok: bool,
    pub clock_skew_secs: i64,
    pub server_time_anchored: bool,
    pub debugger_attached: bool,
    pub ed25519_registry_ready: bool,
    pub summary: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct ClockWatermarkDisk {
    high_water_unix: u64,
    hmac_hex: String,
}

fn now_local_unix() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

/// Pure RFC 2104 HMAC-SHA256 over arbitrary bytes using an HWID-bound derived key.
pub fn hmac_sha256_bytes(key: &[u8], data: &[u8]) -> [u8; 32] {
    let mut k_block = [0u8; 64];
    if key.len() > 64 {
        let hashed = Sha256::digest(key);
        k_block[..32].copy_from_slice(&hashed);
    } else {
        k_block[..key.len()].copy_from_slice(key);
    }

    let mut o_key_pad = [0x5cu8; 64];
    let mut i_key_pad = [0x36u8; 64];
    for i in 0..64 {
        o_key_pad[i] ^= k_block[i];
        i_key_pad[i] ^= k_block[i];
    }

    let mut inner = Sha256::new();
    inner.update(i_key_pad);
    inner.update(data);
    let inner_hash = inner.finalize();

    let mut outer = Sha256::new();
    outer.update(o_key_pad);
    outer.update(inner_hash);
    let final_hash = outer.finalize();
    let mut out = [0u8; 32];
    out.copy_from_slice(&final_hash);
    out
}

pub fn device_hmac_hex(domain: &str, payload: &str) -> String {
    let salt = reveal(VaultKey::HmacDomainSalt);
    let hwid = compute_hardware_id();
    let mut k_hash = Sha256::new();
    k_hash.update(salt.as_bytes());
    k_hash.update(b"|");
    k_hash.update(hwid.as_bytes());
    k_hash.update(b"|");
    k_hash.update(domain.as_bytes());
    let key = k_hash.finalize();
    let mac = hmac_sha256_bytes(&key, payload.as_bytes());
    mac.iter().map(|b| format!("{b:02x}")).collect()
}

/// Constant-time string comparison for HMAC hex tags and CSRF tokens.
pub fn constant_time_eq(a: &str, b: &str) -> bool {
    let ab = a.as_bytes();
    let bb = b.as_bytes();
    if ab.len() != bb.len() {
        return false;
    }
    let mut diff: u8 = 0;
    for (x, y) in ab.iter().zip(bb.iter()) {
        diff |= x ^ y;
    }
    diff == 0
}

pub fn verify_device_hmac_hex(domain: &str, payload: &str, expected_hex: &str) -> bool {
    let computed = device_hmac_hex(domain, payload);
    constant_time_eq(&computed, expected_hex.trim())
}

/// Parses an HTTP `Date` header (RFC 2822 / IMF-fixdate) and anchors the monotonic clock guard.
pub fn update_server_time_from_http_date(date_header: &str) {
    if let Ok(dt) = DateTime::parse_from_rfc2822(date_header.trim()) {
        let server_ts = dt.timestamp().max(0) as u64;
        record_trusted_server_time(server_ts, &user_data_dir());
    }
}

pub fn record_trusted_server_time(server_unix: u64, base_dir: &Path) {
    if server_unix < 1_700_000_000 {
        return;
    }
    let local_now = now_local_unix();
    let skew = (local_now as i64) - (server_unix as i64);
    LAST_SERVER_UNIX.store(server_unix, Ordering::Relaxed);
    LAST_CLOCK_SKEW_SECS.store(skew, Ordering::Relaxed);

    if skew < -MAX_CLOCK_ROLLBACK_SECS {
        CLOCK_ROLLBACK_DETECTED.store(true, Ordering::Relaxed);
    } else {
        CLOCK_ROLLBACK_DETECTED.store(false, Ordering::Relaxed);
    }

    let path = watermark_path(base_dir);
    let prev = read_watermark_at(&path).unwrap_or(0);
    let next_high = prev.max(server_unix);
    let _ = write_watermark_at(&path, next_high);
}

fn watermark_path(base_dir: &Path) -> PathBuf {
    base_dir.join("clock_watermark.json")
}

fn read_watermark_at(path: &Path) -> Option<u64> {
    let raw = fs::read_to_string(path).ok()?;
    let decoded = decrypt_data(raw.trim());
    let text = if decoded.is_empty() { raw } else { decoded };
    let disk: ClockWatermarkDisk = serde_json::from_str(&text).ok()?;
    let payload = format!("wm:{}", disk.high_water_unix);
    if !verify_device_hmac_hex("clock_watermark", &payload, &disk.hmac_hex) {
        return None;
    }
    Some(disk.high_water_unix)
}

fn write_watermark_at(path: &Path, high_water_unix: u64) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    let payload = format!("wm:{high_water_unix}");
    let disk = ClockWatermarkDisk {
        high_water_unix,
        hmac_hex: device_hmac_hex("clock_watermark", &payload),
    };
    let json = serde_json::to_string(&disk).map_err(|e| e.to_string())?;
    let protected = encrypt_data(&json).unwrap_or(json);
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, protected).map_err(|e| e.to_string())?;
    if path.exists() {
        let _ = fs::remove_file(path);
    }
    fs::rename(&tmp, path).map_err(|e| e.to_string())
}

/// Checks whether the local Windows system clock has been rolled back behind the highest
/// verified server timestamp (`>600s` drift).
pub fn verify_monotonic_clock_at(base_dir: &Path, candidate_local_unix: u64) -> bool {
    let high_disk = read_watermark_at(&watermark_path(base_dir)).unwrap_or(0);
    let high_mem = LAST_SERVER_UNIX.load(Ordering::Relaxed);
    let high = high_disk.max(high_mem);
    if high == 0 {
        return true;
    }
    let ok = (candidate_local_unix as i64) + MAX_CLOCK_ROLLBACK_SECS >= (high as i64);
    if !ok {
        CLOCK_ROLLBACK_DETECTED.store(true, Ordering::Relaxed);
    }
    ok
}

pub fn is_clock_integrity_ok() -> bool {
    let ok = verify_monotonic_clock_at(&user_data_dir(), now_local_unix());
    ok && !CLOCK_ROLLBACK_DETECTED.load(Ordering::Relaxed)
}

/// Returns the best trusted current UTC timestamp (uses max of local time and verified server watermark).
pub fn trusted_now_unix() -> u64 {
    let local = now_local_unix();
    let high = read_watermark_at(&watermark_path(&user_data_dir()))
        .unwrap_or(0)
        .max(LAST_SERVER_UNIX.load(Ordering::Relaxed));
    local.max(high)
}

/// Safe startup environment lockdown (removes WebView2 / Node debugging hijack env vars in release builds
/// and checks OS debugger attachment without crashing legitimate users or triggering AV heuristics).
pub fn apply_startup_hardening() {
    STARTUP_SANITIZED.store(true, Ordering::Relaxed);

    #[cfg(not(debug_assertions))]
    {
        for key in [
            "WEBVIEW2_ADDITIONAL_BROWSER_ARGUMENTS",
            "WEBVIEW2_USER_DATA_FOLDER",
            "NODE_OPTIONS",
            "ELECTRON_RUN_AS_NODE",
        ] {
            // SAFETY: Called once at process startup before multi-threaded worker launch.
            unsafe {
                std::env::remove_var(key);
            }
        }
    }

    let dbg = detect_debugger_attached();
    DEBUGGER_DETECTED.store(dbg, Ordering::Relaxed);
}

#[cfg(windows)]
pub fn detect_debugger_attached() -> bool {
    use windows_sys::Win32::System::Diagnostics::Debug::{
        CheckRemoteDebuggerPresent, IsDebuggerPresent,
    };
    use windows_sys::Win32::System::Threading::GetCurrentProcess;

    // SAFETY: Standard Win32 read-only diagnostic APIs with valid stack pointer.
    unsafe {
        if IsDebuggerPresent() != 0 {
            return true;
        }
        let mut remote: i32 = 0;
        if CheckRemoteDebuggerPresent(GetCurrentProcess(), &mut remote) != 0 && remote != 0 {
            return true;
        }
    }
    false
}

#[cfg(not(windows))]
pub fn detect_debugger_attached() -> bool {
    false
}

pub fn is_debugger_detected() -> bool {
    if !STARTUP_SANITIZED.load(Ordering::Relaxed) {
        let d = detect_debugger_attached();
        DEBUGGER_DETECTED.store(d, Ordering::Relaxed);
        return d;
    }
    DEBUGGER_DETECTED.load(Ordering::Relaxed)
}

fn hex_to_32_bytes(hex_str: &str) -> Result<[u8; 32], String> {
    let clean = hex_str.trim();
    if clean.len() != 64 {
        return Err("Expected 64-character hex public key.".into());
    }
    let mut out = [0u8; 32];
    for i in 0..32 {
        out[i] = u8::from_str_radix(&clean[i * 2..i * 2 + 2], 16)
            .map_err(|_| "Invalid hex digit in Ed25519 key.".to_string())?;
    }
    Ok(out)
}

/// Verifies an Ed25519 detached signature (Base64) over `payload_bytes` using a 32-byte hex public key.
pub fn verify_ed25519_signature(
    public_key_hex: &str,
    payload_bytes: &[u8],
    signature_b64: &str,
) -> Result<(), String> {
    let pk_bytes = hex_to_32_bytes(public_key_hex)?;
    let verifying_key = VerifyingKey::from_bytes(&pk_bytes)
        .map_err(|e| format!("Invalid Ed25519 verifying key: {e}"))?;
    let sig_raw = BASE64
        .decode(signature_b64.trim().as_bytes())
        .map_err(|e| format!("Invalid Base64 signature: {e}"))?;
    let sig = Signature::from_slice(&sig_raw)
        .map_err(|e| format!("Invalid Ed25519 signature length: {e}"))?;
    verifying_key
        .verify(payload_bytes, &sig)
        .map_err(|_| "Ed25519 cryptographic signature verification failed.".to_string())
}

pub fn embedded_registry_pubkey_hex() -> String {
    reveal(VaultKey::RegistryEd25519PubHex).to_string()
}

pub fn security_posture_report() -> SecurityPostureReport {
    let clock_ok = is_clock_integrity_ok();
    let dbg = is_debugger_detected();
    let anchored = LAST_SERVER_UNIX.load(Ordering::Relaxed) > 0
        || read_watermark_at(&watermark_path(&user_data_dir())).is_some();
    let release_locked = !cfg!(debug_assertions);
    let pub_ok = hex_to_32_bytes(&embedded_registry_pubkey_hex()).is_ok();

    let summary = if !clock_ok {
        "Warning: System clock rollback detected — live online license verification enforced."
            .to_string()
    } else if dbg && release_locked {
        "Notice: External debugger detected — offline license cache disabled for protection."
            .to_string()
    } else {
        "Fortress Shield active: encrypted vault, DPAPI storage, anti-MITM TLS, HWID-HMAC & Ed25519 verification healthy.".to_string()
    };

    SecurityPostureReport {
        encrypted_vault_active: true,
        release_config_locked: release_locked,
        anti_mitm_tls_active: true,
        dpapi_active: cfg!(windows),
        devtools_locked: release_locked,
        clock_integrity_ok: clock_ok,
        clock_skew_secs: LAST_CLOCK_SKEW_SECS.load(Ordering::Relaxed),
        server_time_anchored: anchored,
        debugger_attached: dbg,
        ed25519_registry_ready: pub_ok,
        summary,
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use ed25519_dalek::{Signer, SigningKey};

    #[test]
    fn hmac_detects_tampering_and_clock_guard_blocks_rollback() {
        let mac = device_hmac_hex("profile_cache", "uid=123|status=active");
        assert!(verify_device_hmac_hex("profile_cache", "uid=123|status=active", &mac));
        assert!(!verify_device_hmac_hex("profile_cache", "uid=123|status=tampered", &mac));

        let dir = std::env::temp_dir().join(format!("md_clock_test_{}", uuid::Uuid::new_v4()));
        record_trusted_server_time(1_800_000_000, &dir);
        assert!(verify_monotonic_clock_at(&dir, 1_800_000_050));
        // Rolling clock back by 1 hour must fail
        assert!(!verify_monotonic_clock_at(&dir, 1_799_996_400));
        let _ = fs::remove_dir_all(&dir);
    }

    #[test]
    fn ed25519_signature_verifier_accepts_valid_and_rejects_tampered() {
        let secret_seed = [42u8; 32];
        let signing = SigningKey::from_bytes(&secret_seed);
        let pub_hex: String = signing
            .verifying_key()
            .to_bytes()
            .iter()
            .map(|b| format!("{b:02x}"))
            .collect();

        let payload = br#"{"version":"2.2.0","selectors":{"publish":["Publish"]}}"#;
        let sig = signing.sign(payload);
        let sig_b64 = BASE64.encode(sig.to_bytes());

        assert!(verify_ed25519_signature(&pub_hex, payload, &sig_b64).is_ok());
        let tampered = br#"{"version":"2.2.0","selectors":{"publish":["Hacked"]}}"#;
        assert!(verify_ed25519_signature(&pub_hex, tampered, &sig_b64).is_err());
    }
}
