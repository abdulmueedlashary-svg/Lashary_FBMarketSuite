use std::net::SocketAddr;
use std::sync::Arc;
use std::time::Duration;

use base64::engine::general_purpose::STANDARD as BASE64;
use base64::Engine;
use tokio::io::{AsyncBufReadExt, AsyncReadExt, AsyncWriteExt, BufReader};
use tokio::net::{TcpListener, TcpStream};
use tokio_util::sync::CancellationToken;

use crate::proxy::ParsedProxy;

const IDLE_RELAY_TIMEOUT: Duration = Duration::from_secs(300);

/// Local zero-dependency TCP relay translating Chromium HTTP `CONNECT` / HTTP requests into
/// authenticated upstream SOCKS5 (RFC 1929) or HTTP CONNECT tunnels without dropping read-ahead bytes.
pub struct LocalProxyBridge {
    pub local_port: u16,
    cancel: CancellationToken,
}

impl LocalProxyBridge {
    pub async fn start(upstream: ParsedProxy) -> Result<Self, String> {
        let listener = TcpListener::bind("127.0.0.1:0")
            .await
            .map_err(|e| format!("Failed binding LocalProxyBridge: {e}"))?;
        let local_port = listener.local_addr().map_err(|e| e.to_string())?.port();
        let cancel = CancellationToken::new();
        let loop_cancel = cancel.clone();
        let shared = Arc::new(upstream);

        tokio::spawn(async move {
            loop {
                tokio::select! {
                    _ = loop_cancel.cancelled() => break,
                    accept_res = listener.accept() => {
                        if let Ok((client, _)) = accept_res {
                            let cfg = Arc::clone(&shared);
                            let task_cancel = loop_cancel.clone();
                            tokio::spawn(async move {
                                tokio::select! {
                                    _ = task_cancel.cancelled() => {},
                                    res = handle_client(client, &cfg) => {
                                        let _ = res;
                                    }
                                }
                            });
                        }
                    }
                }
            }
        });

        Ok(Self { local_port, cancel })
    }

    pub fn browser_proxy_arg(&self) -> String {
        format!("http://127.0.0.1:{}", self.local_port)
    }

    pub fn shutdown(self) {
        self.cancel.cancel();
    }
}

impl Drop for LocalProxyBridge {
    fn drop(&mut self) {
        self.cancel.cancel();
    }
}

async fn handle_client(client: TcpStream, upstream: &ParsedProxy) -> Result<(), String> {
    let _ = client.set_nodelay(true);
    let mut reader = BufReader::new(client);
    let mut request_line = String::new();
    let n = tokio::time::timeout(Duration::from_secs(10), reader.read_line(&mut request_line))
        .await
        .map_err(|_| "Proxy client read timeout".to_string())?
        .map_err(|e| e.to_string())?;
    if n == 0 {
        return Ok(());
    }
    if request_line.len() > 8192 {
        return Err("Request line exceeds limit".to_string());
    }

    let mut headers = Vec::new();
    let mut header_bytes = 0usize;
    loop {
        let mut h = String::new();
        let bytes = tokio::time::timeout(Duration::from_secs(10), reader.read_line(&mut h))
            .await
            .map_err(|_| "Proxy header timeout".to_string())?
            .map_err(|e| e.to_string())?;
        if bytes == 0 || h == "\r\n" || h == "\n" {
            break;
        }
        header_bytes += bytes;
        if headers.len() >= 96 || header_bytes > 32768 {
            return Err("Header section exceeds limit".to_string());
        }
        headers.push(h);
    }

    // Drain any buffered body/TLS ClientHello bytes BEFORE unwrapping BufReader!
    let client_leftover = reader.buffer().to_vec();
    let mut client = reader.into_inner();

    let mut parts = request_line.split_whitespace();
    let method = parts.next().unwrap_or("");
    let target = parts.next().unwrap_or("");
    let version = parts.next().unwrap_or("HTTP/1.1");

    let upstream_host = format_host_port(&upstream.host, upstream.port);
    let mut remote = match tokio::time::timeout(Duration::from_secs(8), TcpStream::connect(&upstream_host)).await {
        Ok(Ok(s)) => {
            let _ = s.set_nodelay(true);
            s
        }
        Ok(Err(e)) => {
            let _ = send_bad_gateway(&mut client).await;
            return Err(format!("Upstream proxy {upstream_host} connect failed: {e}"));
        }
        Err(_) => {
            let _ = send_bad_gateway(&mut client).await;
            return Err(format!("Upstream proxy {upstream_host} timed out"));
        }
    };

    if method.eq_ignore_ascii_case("CONNECT") {
        let (dest_host, dest_port) = split_host_port(target, 443);
        let mut upstream_leftover = Vec::new();
        let handshake = if upstream.proxy_type == "SOCKS5" {
            socks5_handshake(&mut remote, &dest_host, dest_port, &upstream.user, &upstream.pass).await
        } else {
            http_connect_handshake(&mut remote, &dest_host, dest_port, &upstream.user, &upstream.pass)
                .await
                .map(|buf| upstream_leftover = buf)
        };
        if let Err(err) = handshake {
            let _ = send_bad_gateway(&mut client).await;
            return Err(err);
        }
        client
            .write_all(b"HTTP/1.1 200 Connection Established\r\nProxy-Agent: OmniSeller-Rust/2.0\r\n\r\n")
            .await
            .map_err(|e| e.to_string())?;
        if !client_leftover.is_empty() {
            remote.write_all(&client_leftover).await.map_err(|e| e.to_string())?;
        }
        if !upstream_leftover.is_empty() {
            client.write_all(&upstream_leftover).await.map_err(|e| e.to_string())?;
        }
        let _ = tokio::time::timeout(IDLE_RELAY_TIMEOUT, tokio::io::copy_bidirectional(&mut client, &mut remote)).await;
    } else if upstream.proxy_type == "HTTP" {
        remote.write_all(request_line.as_bytes()).await.map_err(|e| e.to_string())?;
        for h in headers {
            if !h.to_ascii_lowercase().starts_with("proxy-connection:") {
                remote.write_all(h.as_bytes()).await.map_err(|e| e.to_string())?;
            }
        }
        if !upstream.user.is_empty() {
            let auth = BASE64.encode(format!("{}:{}", upstream.user, upstream.pass));
            remote
                .write_all(format!("Proxy-Authorization: Basic {auth}\r\n").as_bytes())
                .await
                .map_err(|e| e.to_string())?;
        }
        remote.write_all(b"\r\n").await.map_err(|e| e.to_string())?;
        if !client_leftover.is_empty() {
            remote.write_all(&client_leftover).await.map_err(|e| e.to_string())?;
        }
        let _ = tokio::time::timeout(IDLE_RELAY_TIMEOUT, tokio::io::copy_bidirectional(&mut client, &mut remote)).await;
    } else {
        // Plain HTTP over SOCKS5: rewrite proxy-form URL (`GET http://host/path HTTP/1.1`) -> origin-form (`GET /path HTTP/1.1`)
        let Some((dest_host, dest_port)) = extract_http_host_port(target, &headers) else {
            let _ = send_bad_gateway(&mut client).await;
            return Err("Missing destination Host in HTTP request".to_string());
        };
        if let Err(err) = socks5_handshake(&mut remote, &dest_host, dest_port, &upstream.user, &upstream.pass).await {
            let _ = send_bad_gateway(&mut client).await;
            return Err(err);
        }
        let origin_target = to_origin_form(target);
        let rewritten_req = format!("{method} {origin_target} {version}\r\n");
        remote.write_all(rewritten_req.as_bytes()).await.map_err(|e| e.to_string())?;
        for h in headers {
            if !h.to_ascii_lowercase().starts_with("proxy-connection:") {
                remote.write_all(h.as_bytes()).await.map_err(|e| e.to_string())?;
            }
        }
        remote.write_all(b"\r\n").await.map_err(|e| e.to_string())?;
        if !client_leftover.is_empty() {
            remote.write_all(&client_leftover).await.map_err(|e| e.to_string())?;
        }
        let _ = tokio::time::timeout(IDLE_RELAY_TIMEOUT, tokio::io::copy_bidirectional(&mut client, &mut remote)).await;
    }
    Ok(())
}

async fn send_bad_gateway(client: &mut TcpStream) -> std::io::Result<()> {
    client
        .write_all(b"HTTP/1.1 502 Bad Gateway\r\nContent-Length: 0\r\nConnection: close\r\n\r\n")
        .await
}

fn to_origin_form(target: &str) -> String {
    if target.starts_with('/') {
        return target.to_string();
    }
    if let Ok(url) = url::Url::parse(target) {
        let mut path = url.path().to_string();
        if path.is_empty() {
            path = "/".to_string();
        }
        if let Some(q) = url.query() {
            path.push('?');
            path.push_str(q);
        }
        return path;
    }
    "/".to_string()
}

fn format_host_port(host: &str, port: u16) -> String {
    if host.contains(':') && !host.starts_with('[') {
        format!("[{host}]:{port}")
    } else {
        format!("{host}:{port}")
    }
}

async fn socks5_handshake(
    remote: &mut TcpStream,
    host: &str,
    port: u16,
    user: &str,
    pass: &str,
) -> Result<(), String> {
    tokio::time::timeout(Duration::from_secs(10), async {
        let greet: &[u8] = if user.is_empty() {
            &[0x05, 0x01, 0x00]
        } else {
            &[0x05, 0x02, 0x00, 0x02]
        };
        remote.write_all(greet).await.map_err(|e| e.to_string())?;

        let mut resp = [0u8; 2];
        remote.read_exact(&mut resp).await.map_err(|e| format!("SOCKS5 greeting failed: {e}"))?;
        if resp[0] != 0x05 || resp[1] == 0xFF {
            return Err("Upstream rejected SOCKS5 authentication method".to_string());
        }

        if resp[1] == 0x02 {
            let u = user.as_bytes();
            let p = pass.as_bytes();
            if u.len() > 255 || p.len() > 255 {
                return Err("SOCKS5 credentials exceed 255 bytes".to_string());
            }
            let mut auth = Vec::with_capacity(3 + u.len() + p.len());
            auth.push(0x01);
            auth.push(u.len() as u8);
            auth.extend_from_slice(u);
            auth.push(p.len() as u8);
            auth.extend_from_slice(p);
            remote.write_all(&auth).await.map_err(|e| e.to_string())?;

            let mut auth_resp = [0u8; 2];
            remote.read_exact(&mut auth_resp).await.map_err(|e| e.to_string())?;
            if auth_resp[1] != 0x00 {
                return Err("SOCKS5 username/password authentication rejected".to_string());
            }
        }

        let mut req = Vec::with_capacity(10 + host.len());
        req.extend_from_slice(&[0x05, 0x01, 0x00]);
        if let Ok(ip) = host.parse::<std::net::Ipv4Addr>() {
            req.push(0x01);
            req.extend_from_slice(&ip.octets());
        } else if let Ok(ip) = host.parse::<std::net::Ipv6Addr>() {
            req.push(0x04);
            req.extend_from_slice(&ip.octets());
        } else {
            let hb = host.as_bytes();
            if hb.len() > 255 {
                return Err("Destination hostname exceeds 255 bytes".to_string());
            }
            req.push(0x03);
            req.push(hb.len() as u8);
            req.extend_from_slice(hb);
        }
        req.extend_from_slice(&port.to_be_bytes());
        remote.write_all(&req).await.map_err(|e| e.to_string())?;

        let mut head = [0u8; 4];
        remote.read_exact(&mut head).await.map_err(|e| format!("SOCKS5 connect read failed: {e}"))?;
        if head[1] != 0x00 {
            return Err(format!("SOCKS5 connect failed with code {}", head[1]));
        }
        let addr_len = match head[3] {
            0x01 => 4,
            0x04 => 16,
            0x03 => {
                let mut l = [0u8; 1];
                remote.read_exact(&mut l).await.map_err(|e| e.to_string())?;
                l[0] as usize
            }
            _ => return Err("Invalid SOCKS5 bind address type".to_string()),
        };
        let mut drain = vec![0u8; addr_len + 2];
        remote.read_exact(&mut drain).await.map_err(|e| e.to_string())?;
        Ok(())
    })
    .await
    .map_err(|_| "SOCKS5 handshake timed out".to_string())?
}

async fn http_connect_handshake(
    remote: &mut TcpStream,
    host: &str,
    port: u16,
    user: &str,
    pass: &str,
) -> Result<Vec<u8>, String> {
    let target = format_host_port(host, port);
    let mut req = format!("CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n");
    if !user.is_empty() {
        let auth = BASE64.encode(format!("{user}:{pass}"));
        req.push_str(&format!("Proxy-Authorization: Basic {auth}\r\n"));
    }
    req.push_str("\r\n");
    remote.write_all(req.as_bytes()).await.map_err(|e| e.to_string())?;

    let mut reader = BufReader::new(remote);
    let mut status = String::new();
    tokio::time::timeout(Duration::from_secs(10), reader.read_line(&mut status))
        .await
        .map_err(|_| "HTTP CONNECT handshake timed out".to_string())?
        .map_err(|e| e.to_string())?;
    if !status.contains(" 200 ") {
        return Err(format!("HTTP proxy rejected CONNECT: {}", status.trim()));
    }
    loop {
        let mut line = String::new();
        let n = tokio::time::timeout(Duration::from_secs(5), reader.read_line(&mut line))
            .await
            .map_err(|_| "HTTP CONNECT header timeout".to_string())?
            .map_err(|e| e.to_string())?;
        if n == 0 || line == "\r\n" || line == "\n" {
            break;
        }
    }
    Ok(reader.buffer().to_vec())
}

fn split_host_port(target: &str, default_port: u16) -> (String, u16) {
    if let Ok(sock_addr) = target.parse::<SocketAddr>() {
        return (sock_addr.ip().to_string(), sock_addr.port());
    }
    if let Some((h, p)) = target.rsplit_once(':') {
        return (
            h.trim_matches(|c| c == '[' || c == ']').to_string(),
            p.parse::<u16>().unwrap_or(default_port),
        );
    }
    (target.trim_matches(|c| c == '[' || c == ']').to_string(), default_port)
}

fn extract_http_host_port(target: &str, headers: &[String]) -> Option<(String, u16)> {
    if let Ok(url) = url::Url::parse(target) {
        if let Some(h) = url.host_str() {
            return Some((h.to_string(), url.port_or_known_default().unwrap_or(80)));
        }
    }
    for h in headers {
        if let Some((name, val)) = h.split_once(':') {
            if name.trim().eq_ignore_ascii_case("host") {
                return Some(split_host_port(val.trim(), 80));
            }
        }
    }
    None
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::proxy::parse_proxy;

    #[tokio::test]
    async fn local_proxy_bridge_starts_and_shuts_down_cleanly() {
        let parsed = parse_proxy("socks5://user1:pass1@127.0.0.1:1080", "SOCKS5").unwrap();
        let bridge = LocalProxyBridge::start(parsed).await.unwrap();
        assert!(bridge.local_port > 0);
        assert!(bridge.browser_proxy_arg().starts_with("http://127.0.0.1:"));
        assert_eq!(to_origin_form("http://example.com/a/b?c=1"), "/a/b?c=1");
        bridge.shutdown();
    }
}
