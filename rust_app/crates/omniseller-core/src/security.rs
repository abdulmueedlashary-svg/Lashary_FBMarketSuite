use std::path::{Component, Path, PathBuf};
use std::sync::OnceLock;

use regex::Regex;

/// Opens an `http://` or `https://` URL directly via Windows `ShellExecuteW` (never `cmd.exe`
/// or PowerShell, preventing `&` query-string truncation and shell injection).
pub fn open_url_in_os(raw_url: &str) -> Result<(), String> {
    let trimmed = raw_url.trim();
    if !(trimmed.starts_with("https://") || trimmed.starts_with("http://")) {
        return Err("Only http:// or https:// external links are allowed.".to_string());
    }
    if trimmed.chars().any(|c| c.is_control()) {
        return Err("Invalid control character in URL.".to_string());
    }

    #[cfg(windows)]
    {
        use windows_sys::Win32::UI::Shell::ShellExecuteW;
        use windows_sys::Win32::UI::WindowsAndMessaging::SW_SHOWNORMAL;

        let op: Vec<u16> = "open\0".encode_utf16().collect();
        let file: Vec<u16> = trimmed.encode_utf16().chain(std::iter::once(0)).collect();
        // SAFETY: Both pointers are null-terminated UTF-16 slices kept alive through ShellExecuteW.
        let rc = unsafe {
            ShellExecuteW(
                std::ptr::null_mut(),
                op.as_ptr(),
                file.as_ptr(),
                std::ptr::null(),
                std::ptr::null(),
                SW_SHOWNORMAL,
            )
        } as isize;
        if rc <= 32 {
            return Err(format!("Windows ShellExecuteW failed (code {rc})."));
        }
        Ok(())
    }

    #[cfg(not(windows))]
    {
        std::process::Command::new("xdg-open")
            .arg(trimmed)
            .spawn()
            .map_err(|e| format!("Failed launching URL: {e}"))?;
        Ok(())
    }
}

/// Validates user-chosen local paths against traversal, UNC shares, OS system directories,
/// and optional extension/existence requirements, normalizing separators and stripping verbatim `\\?\`.
pub fn validate_local_path(
    raw_path: &str,
    label: &str,
    allowed_extensions: Option<&[&str]>,
    must_exist: bool,
) -> Result<PathBuf, String> {
    let trimmed = raw_path.trim().trim_matches('"');
    if trimmed.is_empty() {
        return Err(format!("{label} is required."));
    }
    if trimmed.contains('\0') {
        return Err(format!("{label} contains invalid null bytes."));
    }
    if trimmed.starts_with("\\\\") || trimmed.starts_with("//") {
        return Err(format!("{label} cannot point to a network UNC path."));
    }

    let normalized_input = trimmed.replace('/', "\\");
    let raw = Path::new(&normalized_input);
    for comp in raw.components() {
        if matches!(comp, Component::ParentDir) {
            return Err(format!("{label} cannot contain parent directory traversal ('..')."));
        }
    }

    let resolved_raw = std::fs::canonicalize(raw).unwrap_or_else(|_| raw.to_path_buf());
    let resolved_str = resolved_raw.to_string_lossy();
    let stripped = resolved_str.strip_prefix(r"\\?\").unwrap_or(&resolved_str);
    let resolved = PathBuf::from(stripped);
    let norm_lower = stripped.replace('/', "\\").to_ascii_lowercase();

    let win_root = std::env::var("SYSTEMROOT")
        .unwrap_or_else(|_| r"C:\Windows".to_string())
        .replace('/', "\\")
        .to_ascii_lowercase();
    let check_path = norm_lower.trim_end_matches('\\');
    if check_path == win_root
        || check_path.starts_with(&format!("{win_root}\\"))
        || check_path.starts_with(r"c:\windows\")
        || check_path == r"c:\windows"
        || check_path.contains(r"\program files\windowsapps\")
        || check_path.ends_with(r"\program files\windowsapps")
    {
        return Err(format!("{label} cannot target protected Windows system folders."));
    }

    if let Some(exts) = allowed_extensions {
        let ext = resolved
            .extension()
            .and_then(|e| e.to_str())
            .map(|e| format!(".{}", e.to_ascii_lowercase()))
            .unwrap_or_default();
        if !exts.iter().any(|allowed| allowed.eq_ignore_ascii_case(&ext)) {
            return Err(format!("{label} must use an allowed file extension."));
        }
    }

    if must_exist && !resolved.exists() {
        return Err(format!("{label} does not exist on disk."));
    }

    Ok(resolved)
}

/// Masks embedded credentials (`scheme://user:pass@host:port` and `host:port:user:pass`)
/// for safe UI/log display without destroying host or port metadata.
pub fn mask_proxy_display(raw_proxy: &str) -> String {
    if raw_proxy.trim().is_empty() {
        return String::new();
    }
    let trimmed = raw_proxy.trim();
    if trimmed.starts_with("dpapi:") || trimmed.starts_with("base64:") {
        return "[encrypted-proxy]".to_string();
    }
    let step1 = url_cred_regex().replace_all(trimmed, "${scheme}***:[redacted]@");
    let step2 = colon_proxy_regex().replace_all(&step1, "${host}:${port}:***:[redacted]");
    step2.into_owned()
}

/// Redacts API keys, Telegram bot tokens, Bearer tokens, cookies, passwords, and proxy secrets
/// from log lines while leaving harmless email addresses and timestamps untouched.
pub fn redact_sensitive_text(text: &str) -> String {
    if text.is_empty() {
        return String::new();
    }
    let out = api_key_regex().replace_all(text, "[redacted-api-key]");
    let out = telegram_bot_regex().replace_all(&out, "bot[redacted]");
    let out = bearer_regex().replace_all(&out, "Bearer [redacted]");
    let out = sensitive_assign_regex().replace_all(&out, "${key}=[redacted]");
    let out = url_cred_regex().replace_all(&out, "${scheme}***:[redacted]@");
    let out = colon_proxy_regex().replace_all(&out, "${host}:${port}:***:[redacted]");
    out.into_owned()
}

fn api_key_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(AIzaSy[A-Za-z0-9_\-]{20,}|sk-[A-Za-z0-9_\-]{16,}|gsk_[A-Za-z0-9_\-]{16,})").unwrap()
    })
}

fn telegram_bot_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\bbot\d{6,}:[A-Za-z0-9_\-]{20,}").unwrap())
}

fn bearer_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)\bBearer\s+[A-Za-z0-9\-._~+/]+=*").unwrap())
}

fn sensitive_assign_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?i)(?P<key>\b(?:api[_-]?key|token|refresh_token|id_token|password|secret|authorization|cookie|c_user|xs|two_factor_secret|2fa)\b)\s*[:=]\s*([^\s,;]+)")
            .unwrap()
    })
}

fn url_cred_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?i)(?P<scheme>(?:https?|socks5h?)://)[^:\s/@]+:[^@\s]+@").unwrap()
    })
}

fn colon_proxy_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| {
        Regex::new(r"(?P<host>(?:[A-Za-z0-9-]+\.)+[A-Za-z0-9-]+|(?:\d{1,3}\.){3}\d{1,3}):(?P<port>\d{2,5}):[^:\s]+:[^\s]+")
            .unwrap()
    })
}

/// Decodes a normalized RFC 4648 Base32 TOTP secret and computes a strict RFC 6238 code (`remaining_seconds` in `1..=30`).
pub fn generate_totp_code(raw_secret: &str) -> Result<(String, u64), String> {
    let now = std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map_err(|_| "System clock before epoch".to_string())?
        .as_secs();
    let rem = 30 - (now % 30);
    let step = now / 30;
    let code = compute_hotp_at(raw_secret, step)?;
    Ok((code, rem))
}

pub fn compute_hotp_at(raw_secret: &str, counter: u64) -> Result<String, String> {
    let key = decode_base32(raw_secret)?;
    if key.len() < 8 {
        return Err("TOTP secret must contain at least 8 bytes of Base32 entropy.".to_string());
    }
    let msg = counter.to_be_bytes();
    let digest = hmac_sha1(&key, &msg);
    let offset = (digest[19] & 0x0f) as usize;
    let bin = ((digest[offset] as u32 & 0x7f) << 24)
        | ((digest[offset + 1] as u32) << 16)
        | ((digest[offset + 2] as u32) << 8)
        | (digest[offset + 3] as u32);
    Ok(format!("{:06}", bin % 1_000_000))
}

fn decode_base32(input: &str) -> Result<Vec<u8>, String> {
    let cleaned: String = input
        .trim()
        .chars()
        .filter(|c| c.is_ascii_alphanumeric())
        .map(|c| c.to_ascii_uppercase())
        .collect();
    if cleaned.is_empty() {
        return Err("Empty TOTP secret.".to_string());
    }
    let mut out = Vec::new();
    let mut buffer: u32 = 0;
    let mut bits = 0;
    for ch in cleaned.chars() {
        let val = match ch {
            'A'..='Z' => (ch as u32) - ('A' as u32),
            '2'..='7' => (ch as u32) - ('2' as u32) + 26,
            _ => return Err("Invalid character in Base32 TOTP secret.".to_string()),
        };
        buffer = (buffer << 5) | val;
        bits += 5;
        if bits >= 8 {
            bits -= 8;
            out.push(((buffer >> bits) & 0xff) as u8);
        }
    }
    Ok(out)
}

fn hmac_sha1(key: &[u8], msg: &[u8]) -> [u8; 20] {
    let mut k_block = [0u8; 64];
    if key.len() > 64 {
        let h = sha1_digest(key);
        k_block[..20].copy_from_slice(&h);
    } else {
        k_block[..key.len()].copy_from_slice(key);
    }
    let mut ipad = [0x36u8; 64];
    let mut opad = [0x5cu8; 64];
    for i in 0..64 {
        ipad[i] ^= k_block[i];
        opad[i] ^= k_block[i];
    }
    let mut inner = Vec::with_capacity(64 + msg.len());
    inner.extend_from_slice(&ipad);
    inner.extend_from_slice(msg);
    let inner_hash = sha1_digest(&inner);

    let mut outer = Vec::with_capacity(84);
    outer.extend_from_slice(&opad);
    outer.extend_from_slice(&inner_hash);
    sha1_digest(&outer)
}

fn sha1_digest(data: &[u8]) -> [u8; 20] {
    let mut h0: u32 = 0x67452301;
    let mut h1: u32 = 0xEFCDAB89;
    let mut h2: u32 = 0x98BADCFE;
    let mut h3: u32 = 0x10325476;
    let mut h4: u32 = 0xC3D2E1F0;

    let bit_len = (data.len() as u64).wrapping_mul(8);
    let mut padded = data.to_vec();
    padded.push(0x80);
    while (padded.len() % 64) != 56 {
        padded.push(0);
    }
    padded.extend_from_slice(&bit_len.to_be_bytes());

    for chunk in padded.chunks_exact(64) {
        let mut w = [0u32; 80];
        for i in 0..16 {
            w[i] = u32::from_be_bytes([chunk[i * 4], chunk[i * 4 + 1], chunk[i * 4 + 2], chunk[i * 4 + 3]]);
        }
        for i in 16..80 {
            w[i] = (w[i - 3] ^ w[i - 8] ^ w[i - 14] ^ w[i - 16]).rotate_left(1);
        }
        let (mut a, mut b, mut c, mut d, mut e) = (h0, h1, h2, h3, h4);
        for (i, &wi) in w.iter().enumerate() {
            let (f, k) = match i {
                0..=19 => ((b & c) | ((!b) & d), 0x5A827999u32),
                20..=39 => (b ^ c ^ d, 0x6ED9EBA1u32),
                40..=59 => ((b & c) | (b & d) | (c & d), 0x8F1BBCDCu32),
                _ => (b ^ c ^ d, 0xCA62C1D6u32),
            };
            let temp = a.rotate_left(5).wrapping_add(f).wrapping_add(e).wrapping_add(k).wrapping_add(wi);
            e = d;
            d = c;
            c = b.rotate_left(30);
            b = a;
            a = temp;
        }
        h0 = h0.wrapping_add(a);
        h1 = h1.wrapping_add(b);
        h2 = h2.wrapping_add(c);
        h3 = h3.wrapping_add(d);
        h4 = h4.wrapping_add(e);
    }

    let mut out = [0u8; 20];
    for (i, h) in [h0, h1, h2, h3, h4].iter().enumerate() {
        out[i * 4..i * 4 + 4].copy_from_slice(&h.to_be_bytes());
    }
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn validates_paths_and_redacts_secrets() {
        assert!(validate_local_path("..\\outside.csv", "CSV", None, false).is_err());
        assert!(validate_local_path("\\\\10.0.0.1\\share\\a.csv", "CSV", None, false).is_err());
        assert!(validate_local_path(r"C:\Windows\System32\drivers\etc\hosts", "Host", None, false).is_err());
        assert!(validate_local_path("C:/Windows/System32/cmd.exe", "Exe", None, false).is_err());
        assert!(validate_local_path(r"C:\Users\Alice\windows\photos\img.jpg", "Img", Some(&[".jpg"]), false).is_ok());

        let masked = mask_proxy_display("socks5://user1:mysecret@1.2.3.4:1080");
        assert!(!masked.contains("mysecret"));
        assert!(masked.contains("[redacted]"));

        let red = redact_sensitive_text(
            "Authorization: Bearer eyJhbGciOi.payload.sig email=alice@gmail.com key=AIzaSyDummyToken12345678901234 time=12:34:56:78",
        );
        assert!(!red.contains("eyJhbGciOi"));
        assert!(!red.contains("AIzaSyDummyToken12345678901234"));
        assert!(red.contains("alice@gmail.com"));
        assert!(red.contains("12:34:56:78"));

        assert_eq!(compute_hotp_at("GEZD GN-BV GY3T QOJQ GEZD GNBV GY3T QOJQ", 1).unwrap(), "94287082"[2..]);
        let (code, rem) = generate_totp_code("GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ").unwrap();
        assert_eq!(code.len(), 6);
        assert!((1..=30).contains(&rem));
    }
}
