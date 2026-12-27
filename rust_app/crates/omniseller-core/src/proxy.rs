use std::sync::{Arc, OnceLock};
use std::time::{Duration, Instant};

use regex::Regex;
use serde::{Deserialize, Serialize};
use tokio::net::TcpStream;
use tokio::sync::Semaphore;
use tokio::task::JoinSet;

use crate::crypto::decrypt_data;

const RESIDENTIAL_PROVIDERS: &[&str] = &[
    "7vip", "711proxy", "711", "iproyal", "luminati", "brightdata", "bright-data",
    "smartproxy", "proxy-seller", "proxy_seller", "oxylabs",
    "netnut", "webshare", "922s5", "922s", "922proxy",
    "rotip", "asocks",
];

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ParsedProxy {
    #[serde(rename = "type")]
    pub proxy_type: String,
    pub host: String,
    pub port: u16,
    pub user: String,
    pub pass: String,
    pub server: String,
    pub formatted: String,
    pub original: String,
    pub is_authenticated: bool,
    pub is_local_forward: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProxyTestResult {
    pub raw: String,
    pub display: String,
    pub proxy_type: String,
    pub ok: bool,
    pub latency_ms: u64,
    pub external_ip: String,
    pub error: String,
}

/// Parses proxy strings in any supported format (`host:port:user:pass`, `scheme://user:pass@host:port`,
/// `[ipv6]:port`, `host:port`, with optional `#tag` or `(Region)` labels and transparent DPAPI decryption).
pub fn parse_proxy(raw_string: &str, default_type: &str) -> Option<ParsedProxy> {
    if raw_string.trim().is_empty() {
        return None;
    }

    let mut cleaned = raw_string.trim().to_string();
    if cleaned.starts_with("dpapi:") || cleaned.starts_with("base64:") {
        let dec = decrypt_data(&cleaned);
        if dec.trim().is_empty() || dec == cleaned {
            return None;
        }
        cleaned = dec.trim().to_string();
    }

    let mut proxy_type = match default_type.trim().to_ascii_uppercase().as_str() {
        "HTTP" => "HTTP".to_string(),
        _ => "SOCKS5".to_string(),
    };

    if let Some((before_hash, _)) = cleaned.split_once('#') {
        cleaned = before_hash.trim().to_string();
    }
    cleaned = paren_suffix_regex().replace(&cleaned, "").trim().to_string();

    let decrypted_for_heuristics = cleaned.clone();

    if http_scheme_regex().is_match(&cleaned) {
        proxy_type = "HTTP".to_string();
        cleaned = http_scheme_regex().replace(&cleaned, "").to_string();
    } else if socks_scheme_regex().is_match(&cleaned) {
        proxy_type = "SOCKS5".to_string();
        cleaned = socks_scheme_regex().replace(&cleaned, "").to_string();
    }

    if let Some((auth_part, host_part)) = cleaned.rsplit_once('@') {
        let (user, password) = if let Some((u, p)) = auth_part.split_once(':') {
            (u.to_string(), p.to_string())
        } else {
            (auth_part.to_string(), String::new())
        };

        let (host, port) = if let Some(caps) = ipv6_host_regex().captures(host_part.trim()) {
            let h = caps.get(1).map(|m| m.as_str()).unwrap_or("").to_string();
            let p = match caps.get(2) {
                Some(m) => m.as_str().parse::<u16>().ok()?,
                None => 1080,
            };
            (h, p)
        } else if let Some((h, p_str)) = host_part.trim().split_once(':') {
            (h.to_string(), p_str.trim().parse::<u16>().ok()?)
        } else {
            (host_part.trim().to_string(), 1080)
        };

        if host.trim().is_empty() || port == 0 {
            return None;
        }
        return Some(build_proxy_dict(proxy_type, host, port, user, password, &decrypted_for_heuristics));
    }

    if let Some(caps) = ipv6_colon_regex().captures(&cleaned) {
        let host = caps.get(1).map(|m| m.as_str()).unwrap_or("").to_string();
        let port = caps.get(2)?.as_str().parse::<u16>().ok()?;
        if port == 0 {
            return None;
        }
        let user = caps.get(3).map(|m| m.as_str()).unwrap_or("").to_string();
        let password = caps.get(4).map(|m| m.as_str()).unwrap_or("").to_string();
        return Some(build_proxy_dict(proxy_type, host, port, user, password, &decrypted_for_heuristics));
    }

    let mut segs = cleaned.splitn(4, ':');
    let host = segs.next()?.trim();
    let port_str = segs.next()?.trim();
    let port = port_str.parse::<u16>().ok()?;
    if host.is_empty() || port == 0 {
        return None;
    }
    let user = segs.next().unwrap_or("").trim().to_string();
    let password = segs.next().unwrap_or("").trim().to_string();

    Some(build_proxy_dict(
        proxy_type,
        host.to_string(),
        port,
        user,
        password,
        &decrypted_for_heuristics,
    ))
}

fn is_local_forward_host(host: &str) -> bool {
    let h = host.trim().to_ascii_lowercase();
    if matches!(h.as_str(), "127.0.0.1" | "localhost" | "0.0.0.0" | "::1") {
        return true;
    }
    if h.starts_with("192.168.") || h.starts_with("10.") || h.starts_with("127.") {
        return true;
    }
    if h.starts_with("172.") {
        let mut split = h.split('.');
        if let (Some(_), Some(second)) = (split.next(), split.next()) {
            if let Ok(octet) = second.parse::<u8>() {
                return (16..=31).contains(&octet);
            }
        }
    }
    false
}

fn build_proxy_dict(
    mut proxy_type: String,
    host: String,
    port: u16,
    user: String,
    password: String,
    decrypted_orig: &str,
) -> ParsedProxy {
    let host = host.trim().to_string();
    let user = user.trim().to_string();
    let password = password.trim().to_string();
    let host_lower = host.to_ascii_lowercase();
    let orig_lower = decrypted_orig.trim().to_ascii_lowercase();
    let is_local_forward = is_local_forward_host(&host);

    if is_local_forward && !orig_lower.starts_with("http") {
        proxy_type = "SOCKS5".to_string();
    } else if RESIDENTIAL_PROVIDERS.iter().any(|p| host_lower.contains(p)) {
        if proxy_type == "SOCKS5" && !orig_lower.starts_with("socks") {
            proxy_type = "HTTP".to_string();
        }
    } else if host_lower.contains("socks") || (matches!(port, 1080 | 10800 | 1081) && user.is_empty()) {
        if proxy_type == "HTTP" && !orig_lower.starts_with("http") {
            proxy_type = "SOCKS5".to_string();
        }
    }

    let scheme = if proxy_type == "SOCKS5" { "socks5" } else { "http" };
    let url_host = if host.contains(':') && !host.starts_with('[') {
        format!("[{host}]")
    } else {
        host.clone()
    };
    let server = format!("{scheme}://{url_host}:{port}");
    let mut formatted = format!("{url_host}:{port}");
    if !user.is_empty() {
        formatted.push(':');
        formatted.push_str(&user);
        if !password.is_empty() {
            formatted.push(':');
            formatted.push_str(&password);
        }
    }

    ParsedProxy {
        proxy_type,
        host,
        port,
        is_authenticated: !user.is_empty(),
        user,
        pass: password,
        server,
        formatted,
        original: decrypted_orig.trim().to_string(),
        is_local_forward,
    }
}

/// Tests proxies concurrently with bounded semaphore concurrency and per-entry proxy types.
pub async fn test_proxies_with_types(entries: Vec<(String, String)>) -> Vec<ProxyTestResult> {
    let sem = Arc::new(Semaphore::new(16));
    let mut set = JoinSet::new();
    for (idx, (raw, ptype)) in entries.into_iter().enumerate() {
        let permit_sem = Arc::clone(&sem);
        set.spawn(async move {
            let _permit = permit_sem.acquire_owned().await;
            (idx, test_single_proxy(&raw, &ptype).await)
        });
    }
    let mut ordered = Vec::new();
    while let Some(res) = set.join_next().await {
        if let Ok(item) = res {
            ordered.push(item);
        }
    }
    ordered.sort_by_key(|(idx, _)| *idx);
    ordered.into_iter().map(|(_, r)| r).collect()
}

pub async fn test_proxies_concurrent(proxies: Vec<String>) -> Vec<ProxyTestResult> {
    test_proxies_with_types(proxies.into_iter().map(|p| (p, "SOCKS5".to_string())).collect()).await
}

pub async fn test_single_proxy(raw: &str, default_type: &str) -> ProxyTestResult {
    let Some(parsed) = parse_proxy(raw, default_type) else {
        return ProxyTestResult {
            raw: crate::security::mask_proxy_display(raw),
            display: String::new(),
            proxy_type: default_type.to_string(),
            ok: false,
            latency_ms: 0,
            external_ip: String::new(),
            error: "Invalid or undecryptable proxy format".to_string(),
        };
    };

    let url_host = if parsed.host.contains(':') && !parsed.host.starts_with('[') {
        format!("[{}]", parsed.host)
    } else {
        parsed.host.clone()
    };
    let display = format!("{url_host}:{}", parsed.port);
    let started = Instant::now();

    if let Err(err) = match tokio::time::timeout(Duration::from_secs(4), TcpStream::connect(&display)).await {
        Ok(Ok(_)) => Ok(()),
        Ok(Err(e)) => Err(format!("TCP connect failed: {e}")),
        Err(_) => Err("TCP connect timed out after 4s".to_string()),
    } {
        return ProxyTestResult {
            raw: crate::security::mask_proxy_display(raw),
            display,
            proxy_type: parsed.proxy_type,
            ok: false,
            latency_ms: 0,
            external_ip: String::new(),
            error: err,
        };
    }

    let scheme = if parsed.proxy_type == "SOCKS5" { "socks5h" } else { "http" };
    let proxy_url = format!("{scheme}://{display}");
    let mut p = match reqwest::Proxy::all(&proxy_url) {
        Ok(proxy) => proxy,
        Err(e) => {
            return ProxyTestResult {
                raw: crate::security::mask_proxy_display(raw),
                display,
                proxy_type: parsed.proxy_type,
                ok: false,
                latency_ms: started.elapsed().as_millis() as u64,
                external_ip: String::new(),
                error: format!("Proxy builder error: {e}"),
            };
        }
    };
    if !parsed.user.is_empty() {
        p = p.basic_auth(&parsed.user, &parsed.pass);
    }

    let client = match reqwest::Client::builder()
        .proxy(p)
        .timeout(Duration::from_secs(7))
        .build()
    {
        Ok(c) => c,
        Err(e) => {
            return ProxyTestResult {
                raw: crate::security::mask_proxy_display(raw),
                display,
                proxy_type: parsed.proxy_type,
                ok: false,
                latency_ms: started.elapsed().as_millis() as u64,
                external_ip: String::new(),
                error: e.to_string(),
            };
        }
    };

    match client.get("https://api.ipify.org?format=json").send().await {
        Ok(resp) if resp.status().is_success() => {
            let ip = resp
                .json::<serde_json::Value>()
                .await
                .ok()
                .and_then(|v| v.get("ip").and_then(|s| s.as_str()).map(ToString::to_string))
                .unwrap_or_default();
            ProxyTestResult {
                raw: crate::security::mask_proxy_display(raw),
                display,
                proxy_type: parsed.proxy_type,
                ok: true,
                latency_ms: started.elapsed().as_millis() as u64,
                external_ip: ip,
                error: String::new(),
            }
        }
        Ok(resp) => ProxyTestResult {
            raw: crate::security::mask_proxy_display(raw),
            display,
            proxy_type: parsed.proxy_type,
            ok: false,
            latency_ms: started.elapsed().as_millis() as u64,
            external_ip: String::new(),
            error: format!("Proxy HTTP {}", resp.status()),
        },
        Err(err) => ProxyTestResult {
            raw: crate::security::mask_proxy_display(raw),
            display,
            proxy_type: parsed.proxy_type,
            ok: false,
            latency_ms: started.elapsed().as_millis() as u64,
            external_ip: String::new(),
            error: format!("Proxy tunnel failed: {err}"),
        },
    }
}

fn paren_suffix_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\s*\([^)]*\)\s*$").unwrap())
}

fn http_scheme_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^https?://").unwrap())
}

fn socks_scheme_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?i)^socks[5]?h?://").unwrap())
}

fn ipv6_host_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^\[([a-fA-F0-9:]+)\](?::(\d+))?$").unwrap())
}

fn ipv6_colon_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"^\[([a-fA-F0-9:]+)\]:(\d+)(?::([^:]+):(.+))?$").unwrap())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn parses_residential_and_local_proxies_matching_python() {
        let rotip = parse_proxy("global.rotip.7vip.us.cc:20000:USER391775-zone:cc:pass:1", "SOCKS5").unwrap();
        assert_eq!(rotip.proxy_type, "HTTP");
        assert_eq!(rotip.host, "global.rotip.7vip.us.cc");
        assert_eq!(rotip.port, 20000);
        assert_eq!(rotip.user, "USER391775-zone");
        assert_eq!(rotip.pass, "cc:pass:1");

        let lan = parse_proxy("192.168.1.50:10000 #LA", "HTTP").unwrap();
        assert_eq!(lan.proxy_type, "SOCKS5");
        assert!(lan.is_local_forward);
        assert_eq!(lan.port, 10000);

        assert!(parse_proxy("host:notaport:u:p", "SOCKS5").is_none());

        let v6 = parse_proxy("socks5://user:p@[2001:db8::1]:1080", "HTTP").unwrap();
        assert_eq!(v6.server, "socks5://[2001:db8::1]:1080");
    }
}
