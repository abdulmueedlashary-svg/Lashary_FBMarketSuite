use std::sync::OnceLock;

use sha2::{Digest, Sha256};

const DEVICE_NAMESPACE: &str = "com.lashary.fbmarketsuite.device.v1";

static CACHED_HWID: OnceLock<String> = OnceLock::new();
static CACHED_LEGACY_HWID: OnceLock<String> = OnceLock::new();
static CACHED_DEVICE_NAME: OnceLock<String> = OnceLock::new();

fn raw_machine_guid() -> String {
    read_windows_machine_guid().unwrap_or_else(|| {
        std::env::var("COMPUTERNAME")
            .or_else(|_| std::env::var("HOSTNAME"))
            .unwrap_or_else(|_| "OMNISELLER-LOCAL-HOST".to_string())
    })
}

/// Computes and caches the canonical `LFM-<16 HEX>` hardware fingerprint matching
/// the legacy Python `DeviceService` and Firebase `registerDevice` validator.
pub fn compute_hardware_id() -> String {
    CACHED_HWID
        .get_or_init(|| {
            let machine_guid = raw_machine_guid();
            let combined = format!("{DEVICE_NAMESPACE}:{}", machine_guid.trim());
            let digest = Sha256::digest(combined.as_bytes());
            let hex: String = digest.iter().map(|b| format!("{b:02X}")).collect();
            format!("LFM-{}", &hex[..16])
        })
        .clone()
}

/// Preserves backward recognition for any seat previously bound under the early
/// `HWID-<16 HEX>` format during migration.
pub fn legacy_hardware_id() -> String {
    CACHED_LEGACY_HWID
        .get_or_init(|| {
            let machine_guid = raw_machine_guid();
            let mut hasher = Sha256::new();
            hasher.update(b"OMNISELLER-HWID-V1:");
            hasher.update(machine_guid.trim().to_ascii_uppercase().as_bytes());
            hasher.update(b":");
            hasher.update(std::env::consts::ARCH.as_bytes());
            let digest = hasher.finalize();
            let hex: String = digest.iter().map(|b| format!("{b:02X}")).collect();
            format!("HWID-{}", &hex[..16])
        })
        .clone()
}

pub fn device_display_name() -> String {
    CACHED_DEVICE_NAME
        .get_or_init(|| {
            std::env::var("COMPUTERNAME")
                .or_else(|_| std::env::var("HOSTNAME"))
                .unwrap_or_else(|_| "Windows Workstation".to_string())
        })
        .clone()
}

#[cfg(windows)]
fn read_windows_machine_guid() -> Option<String> {
    use winreg::enums::HKEY_LOCAL_MACHINE;
    use winreg::RegKey;

    let hklm = RegKey::predef(HKEY_LOCAL_MACHINE);
    let crypto_key = hklm.open_subkey(r"SOFTWARE\Microsoft\Cryptography").ok()?;
    let guid: String = crypto_key.get_value("MachineGuid").ok()?;
    let trimmed = guid.trim().to_string();
    if trimmed.is_empty() {
        None
    } else {
        Some(trimmed)
    }
}

#[cfg(not(windows))]
fn read_windows_machine_guid() -> Option<String> {
    None
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_canonical_lfm_and_legacy_hwid() {
        let hwid = compute_hardware_id();
        assert_eq!(hwid.len(), 20);
        assert!(hwid.starts_with("LFM-"));
        assert!(hwid[4..].chars().all(|c| c.is_ascii_hexdigit() && !c.is_ascii_lowercase()));

        let legacy = legacy_hardware_id();
        assert_eq!(legacy.len(), 21);
        assert!(legacy.starts_with("HWID-"));
    }
}
