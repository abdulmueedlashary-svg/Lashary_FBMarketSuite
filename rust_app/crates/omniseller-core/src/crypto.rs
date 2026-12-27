use std::collections::HashMap;
use std::sync::{OnceLock, RwLock};

use base64::engine::general_purpose::STANDARD as BASE64;
use base64::Engine;
use zeroize::Zeroize;

static DECRYPT_CACHE: OnceLock<RwLock<HashMap<String, String>>> = OnceLock::new();

fn decrypt_cache() -> &'static RwLock<HashMap<String, String>> {
    DECRYPT_CACHE.get_or_init(|| RwLock::new(HashMap::new()))
}

/// Zeroizes and clears cached plaintext secrets held in RAM (e.g. on sign-out or account deletion).
pub fn clear_decrypt_cache() {
    if let Ok(mut guard) = decrypt_cache().write() {
        for (_, mut v) in guard.drain() {
            v.zeroize();
        }
    }
}

/// Encrypts `raw_data` using Windows DPAPI (`CryptProtectData` with `szDataDescr = "LasharyFBMS"`
/// and `CRYPTPROTECT_UI_FORBIDDEN = 0x1`), matching Python `LocalStorage.encrypt_data` byte-for-byte.
pub fn encrypt_data(raw_data: &str) -> Result<String, String> {
    if raw_data.is_empty() {
        return Ok(String::new());
    }
    if raw_data.starts_with("dpapi:") {
        return Ok(raw_data.to_string());
    }

    #[cfg(windows)]
    {
        dpapi_protect(raw_data.as_bytes()).map(|bytes| format!("dpapi:{}", BASE64.encode(bytes)))
    }

    #[cfg(not(windows))]
    {
        if raw_data.starts_with("base64:") {
            return Ok(raw_data.to_string());
        }
        Ok(format!("base64:{}", BASE64.encode(raw_data.as_bytes())))
    }
}

/// Decrypts `dpapi:` or `base64:` secrets (up to 5 nested layers). Returns `Err` if a `dpapi:`
/// token fails cryptographic unprotection so corrupted tokens are never mistaken for API keys.
pub fn decrypt_data_checked(encrypted_str: &str) -> Result<String, String> {
    if encrypted_str.is_empty() {
        return Ok(String::new());
    }

    if let Ok(guard) = decrypt_cache().read() {
        if let Some(cached) = guard.get(encrypted_str) {
            return Ok(cached.clone());
        }
    }

    let mut cur = encrypted_str.to_string();
    for _ in 0..5 {
        let (encoding, payload) = if let Some(rest) = cur.strip_prefix("dpapi:") {
            ("dpapi", rest)
        } else if let Some(rest) = cur.strip_prefix("base64:") {
            ("base64", rest)
        } else {
            break;
        };

        let raw_bytes = BASE64
            .decode(payload.as_bytes())
            .map_err(|e| format!("Invalid encrypted payload encoding: {e}"))?;

        #[cfg(windows)]
        let mut decoded = if encoding != "base64" {
            let plain = dpapi_unprotect(&raw_bytes)?;
            String::from_utf8(plain).map_err(|_| "DPAPI decrypted non-UTF8 payload".to_string())?
        } else {
            String::from_utf8(raw_bytes).map_err(|_| "Base64 decoded non-UTF8 payload".to_string())?
        };

        #[cfg(not(windows))]
        let mut decoded = if encoding == "base64" {
            String::from_utf8(raw_bytes).map_err(|_| "Base64 decoded non-UTF8 payload".to_string())?
        } else {
            return Err("DPAPI ciphertext cannot be decrypted on non-Windows host".to_string());
        };

        if decoded.is_empty() {
            cur.zeroize();
            return Ok(String::new());
        }
        cur.zeroize();
        cur = decoded.clone();
        decoded.zeroize();
    }

    if cur != encrypted_str && !cur.is_empty() {
        if let Ok(mut guard) = decrypt_cache().write() {
            if guard.len() > 2048 {
                for (_, mut v) in guard.drain() {
                    v.zeroize();
                }
            }
            guard.insert(encrypted_str.to_string(), cur.clone());
        }
    }

    Ok(cur)
}

/// Best-effort decryption: returns plaintext, or `""` when DPAPI unprotection fails (never returns raw `dpapi:...` ciphertext).
pub fn decrypt_data(encrypted_str: &str) -> String {
    match decrypt_data_checked(encrypted_str) {
        Ok(val) => val,
        Err(_) => String::new(),
    }
}

#[cfg(windows)]
fn dpapi_protect(plaintext: &[u8]) -> Result<Vec<u8>, String> {
    use windows_sys::Win32::Foundation::LocalFree;
    use windows_sys::Win32::Security::Cryptography::{
        CryptProtectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    };

    let mut data_in = CRYPT_INTEGER_BLOB {
        cbData: u32::try_from(plaintext.len()).map_err(|_| "Input too large for DPAPI".to_string())?,
        pbData: plaintext.as_ptr() as *mut u8,
    };
    let mut data_out = CRYPT_INTEGER_BLOB {
        cbData: 0,
        pbData: std::ptr::null_mut(),
    };
    let tag = crate::vault::reveal(crate::vault::VaultKey::DpapiEntropyTag);
    let descr: Vec<u16> = format!("{}\0", tag.as_str()).encode_utf16().collect();

    // SAFETY: Pointers remain valid for the synchronous CryptProtectData call, and output pbData is freed via LocalFree.
    let ok = unsafe {
        CryptProtectData(
            &mut data_in,
            descr.as_ptr(),
            std::ptr::null(),
            std::ptr::null_mut(),
            std::ptr::null(),
            CRYPTPROTECT_UI_FORBIDDEN,
            &mut data_out,
        )
    };
    if ok == 0 || data_out.pbData.is_null() {
        return Err("Windows DPAPI CryptProtectData failed".to_string());
    }

    // SAFETY: pbData was allocated by CryptProtectData with length cbData.
    let out_bytes = unsafe {
        let slice = std::slice::from_raw_parts(data_out.pbData, data_out.cbData as usize);
        let vec = slice.to_vec();
        LocalFree(data_out.pbData as _);
        vec
    };
    Ok(out_bytes)
}

#[cfg(windows)]
fn dpapi_unprotect(ciphertext: &[u8]) -> Result<Vec<u8>, String> {
    use windows_sys::Win32::Foundation::LocalFree;
    use windows_sys::Win32::Security::Cryptography::{
        CryptUnprotectData, CRYPTPROTECT_UI_FORBIDDEN, CRYPT_INTEGER_BLOB,
    };

    let mut data_in = CRYPT_INTEGER_BLOB {
        cbData: u32::try_from(ciphertext.len())
            .map_err(|_| "Ciphertext too large for DPAPI".to_string())?,
        pbData: ciphertext.as_ptr() as *mut u8,
    };
    let mut data_out = CRYPT_INTEGER_BLOB {
        cbData: 0,
        pbData: std::ptr::null_mut(),
    };

    // SAFETY: Pointers remain valid for the synchronous CryptUnprotectData call, and pbData is zeroized & freed via LocalFree.
    let ok = unsafe {
        CryptUnprotectData(
            &mut data_in,
            std::ptr::null_mut(),
            std::ptr::null(),
            std::ptr::null_mut(),
            std::ptr::null(),
            CRYPTPROTECT_UI_FORBIDDEN,
            &mut data_out,
        )
    };
    if ok == 0 || data_out.pbData.is_null() {
        return Err("Windows DPAPI CryptUnprotectData failed".to_string());
    }

    // SAFETY: pbData was allocated by CryptUnprotectData with length cbData. Zeroize OS plaintext buffer before releasing.
    let out_bytes = unsafe {
        let slice = std::slice::from_raw_parts_mut(data_out.pbData, data_out.cbData as usize);
        let vec = slice.to_vec();
        slice.zeroize();
        LocalFree(data_out.pbData as _);
        vec
    };
    Ok(out_bytes)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn dpapi_roundtrip_and_passthrough() {
        assert_eq!(encrypt_data("").unwrap(), "");
        assert_eq!(encrypt_data("dpapi:abc").unwrap(), "dpapi:abc");
        let secret = "c_user=10001; xs=secret_token_xyz";
        let encrypted = encrypt_data(secret).unwrap();
        #[cfg(windows)]
        assert!(encrypted.starts_with("dpapi:"));
        assert_eq!(decrypt_data(&encrypted), secret);
        assert_eq!(decrypt_data("plain_value"), "plain_value");
        assert_eq!(decrypt_data("dpapi:!!!corrupted!!!"), "");
        assert!(decrypt_data_checked("dpapi:!!!corrupted!!!").is_err());
        clear_decrypt_cache();
    }
}
