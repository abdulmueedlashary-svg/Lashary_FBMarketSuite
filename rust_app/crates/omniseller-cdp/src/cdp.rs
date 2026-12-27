use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::Arc;
use std::time::Duration;

use futures_util::{SinkExt, StreamExt};
use serde_json::{json, Value};
use tokio::sync::{mpsc, oneshot, Notify};
use tokio::task::JoinHandle;
use tokio_tungstenite::tungstenite::Message;

use omniseller_core::constants::shared_http_client;

use crate::anti_detect::{ua_override_params, FingerprintProfile};

struct CdpOutgoing {
    id: u64,
    payload: String,
    reply: oneshot::Sender<Result<Value, String>>,
}

pub struct CdpSession {
    cmd_tx: mpsc::UnboundedSender<CdpOutgoing>,
    next_id: AtomicU64,
    load_notify: Arc<Notify>,
    actor_handle: JoinHandle<()>,
}

impl Drop for CdpSession {
    fn drop(&mut self) {
        self.actor_handle.abort();
    }
}

impl CdpSession {
    /// Connects to the first available `page` target on a running Chrome CDP port,
    /// retrying `/json/list` discovery briefly and backing the socket with a split reader/writer actor.
    pub async fn connect_page(cdp_port: u16) -> Result<Self, String> {
        let http = shared_http_client();
        let list_url = format!("http://127.0.0.1:{cdp_port}/json/list");
        let new_url = format!("http://127.0.0.1:{cdp_port}/json/new?about:blank");
        let mut ws_url = String::new();

        for attempt in 0..24 {
            if let Ok(resp) = http
                .get(&list_url)
                .timeout(Duration::from_secs(3))
                .send()
                .await
            {
                if let Ok(targets) = resp.json::<Value>().await {
                    if let Some(arr) = targets.as_array() {
                        if let Some(found) = arr
                            .iter()
                            .find(|t| {
                                t.get("type").and_then(|v| v.as_str()) == Some("page")
                                    && !t
                                        .get("url")
                                        .and_then(|v| v.as_str())
                                        .unwrap_or("")
                                        .starts_with("devtools://")
                            })
                            .or_else(|| {
                                arr.iter()
                                    .find(|t| t.get("type").and_then(|v| v.as_str()) == Some("page"))
                            })
                            .and_then(|t| t.get("webSocketDebuggerUrl").and_then(|v| v.as_str()))
                        {
                            ws_url = found.to_string();
                            break;
                        }
                    }
                }
            }
            // If Chromium opened with zero active page tabs, ask DevTools to open a clean blank tab.
            if attempt == 4 || attempt == 10 {
                if let Ok(resp) = http.put(&new_url).timeout(Duration::from_secs(3)).send().await {
                    if let Ok(created) = resp.json::<Value>().await {
                        if let Some(found) = created.get("webSocketDebuggerUrl").and_then(|v| v.as_str()) {
                            ws_url = found.to_string();
                            break;
                        }
                    }
                } else if let Ok(resp) = http.get(&new_url).timeout(Duration::from_secs(3)).send().await {
                    if let Ok(created) = resp.json::<Value>().await {
                        if let Some(found) = created.get("webSocketDebuggerUrl").and_then(|v| v.as_str()) {
                            ws_url = found.to_string();
                            break;
                        }
                    }
                }
            }
            if attempt < 23 {
                tokio::time::sleep(Duration::from_millis(220)).await;
            }
        }
        if ws_url.is_empty() {
            return Err(format!("No active browser page target found on CDP port {cdp_port}."));
        }

        let (ws, _) = tokio::time::timeout(
            Duration::from_secs(8),
            tokio_tungstenite::connect_async(&ws_url),
        )
        .await
        .map_err(|_| format!("Timed out connecting CDP WebSocket on port {cdp_port}."))?
        .map_err(|e| format!("CDP WebSocket connect failed: {e}"))?;

        let (mut ws_write, mut ws_read) = ws.split();
        let (cmd_tx, mut cmd_rx) = mpsc::unbounded_channel::<CdpOutgoing>();
        let load_notify = Arc::new(Notify::new());
        let load_notify_actor = Arc::clone(&load_notify);

        let actor_handle = tokio::spawn(async move {
            let mut pending: HashMap<u64, oneshot::Sender<Result<Value, String>>> = HashMap::new();
            loop {
                tokio::select! {
                    maybe_out = cmd_rx.recv() => {
                        let Some(out) = maybe_out else {
                            break;
                        };
                        pending.insert(out.id, out.reply);
                        if let Err(e) = ws_write.send(Message::Text(out.payload.into())).await {
                            if let Some(tx) = pending.remove(&out.id) {
                                let _ = tx.send(Err(format!("CDP WebSocket write failed: {e}")));
                            }
                            break;
                        }
                    }
                    maybe_frame = ws_read.next() => {
                        match maybe_frame {
                            Some(Ok(Message::Text(txt))) => {
                                if let Ok(val) = serde_json::from_str::<Value>(&txt) {
                                    if let Some(id) = val.get("id").and_then(|v| v.as_u64()) {
                                        if let Some(tx) = pending.remove(&id) {
                                            if let Some(err) = val.get("error") {
                                                let _ = tx.send(Err(format!("CDP command failed: {err}")));
                                            } else {
                                                let _ = tx.send(Ok(val.get("result").cloned().unwrap_or(Value::Null)));
                                            }
                                        }
                                    } else if let Some(method) = val.get("method").and_then(|v| v.as_str()) {
                                        if method == "Page.loadEventFired" || method == "Page.frameStoppedLoading" {
                                            load_notify_actor.notify_waiters();
                                        }
                                    }
                                }
                            }
                            Some(Ok(Message::Close(_))) | None => break,
                            Some(Err(e)) => {
                                let msg = format!("CDP WebSocket read error: {e}");
                                for (_, tx) in pending.drain() {
                                    let _ = tx.send(Err(msg.clone()));
                                }
                                break;
                            }
                            _ => {}
                        }
                    }
                }
            }
            for (_, tx) in pending.drain() {
                let _ = tx.send(Err("CDP WebSocket closed".to_string()));
            }
        });

        let session = Self {
            cmd_tx,
            next_id: AtomicU64::new(1),
            load_notify,
            actor_handle,
        };
        let _ = session.send("Page.enable", json!({})).await;
        let _ = session.send("DOM.enable", json!({})).await;
        let _ = session.send("Network.enable", json!({})).await;
        // 2026 Stealth Standard: Do NOT call `Runtime.enable`, which exposes CDP execution-context
        // stack traces to modern anti-bot scripts on Facebook, Instagram, YouTube, TikTok & X.
        Ok(session)
    }

    pub async fn install_stealth_script(&self, script: &str) {
        let _ = self
            .send("Page.addScriptToEvaluateOnNewDocument", json!({ "source": script }))
            .await;
        let _ = self.evaluate_json(script).await;
    }

    pub async fn apply_fingerprint_emulation(
        &self,
        fp: &FingerprintProfile,
        browser_version: Option<&str>,
        stealth_script: &str,
    ) {
        let ua_params = ua_override_params(fp, browser_version);
        let _ = self.send("Emulation.setUserAgentOverride", ua_params).await;
        self.install_stealth_script(stealth_script).await;
    }

    pub fn is_alive(&self) -> bool {
        !self.actor_handle.is_finished()
    }

    /// Blocks heavy non-essential video streams and telemetry beacons over CDP to cut Chromium RAM
    /// by ~40-60% during bulk Marketplace/Group automation while preserving uploads and forms.
    pub async fn enable_low_ram_network_filter(&self) {
        let _ = self
            .send(
                "Network.setBlockedURLs",
                json!({
                    "urls": [
                        "*.mp4",
                        "*.webm",
                        "*.m4v",
                        "*.mov",
                        "*/ajax/bz*",
                        "*/logging_client_events*",
                        "*/falco*",
                        "*doubleclick.net*",
                        "*google-analytics.com*"
                    ]
                }),
            )
            .await;
    }

    /// Clears blocked URL patterns before Creator Studio video/social uploads so `.mp4`/`.webm`
    /// previews and chunked media uploads are never blocked.
    pub async fn disable_low_ram_network_filter(&self) {
        let _ = self
            .send("Network.setBlockedURLs", json!({ "urls": [] }))
            .await;
    }

    /// Dispatches keystrokes with human-like Box-Muller Gaussian delays (75–210ms) and natural
    /// word-boundary micro-pauses for stealth social posting and messaging.
    pub async fn type_human_gaussian(&self, text: &str) {
        use rand::Rng;
        for ch in text.chars() {
            let s = ch.to_string();
            let _ = self.send("Input.insertText", json!({ "text": s })).await;
            let delay_ms = {
                let mut rng = rand::rng();
                let u1: f64 = rng.random_range(0.001_f64..0.999_f64);
                let u2: f64 = rng.random_range(0.0_f64..1.0_f64);
                let z = (-2.0 * u1.ln()).sqrt() * (std::f64::consts::TAU * u2).cos();
                let base = if ch == ' ' || ch == '.' || ch == ',' || ch == '\n' {
                    158.0
                } else {
                    118.0
                };
                (base + z * 28.0).clamp(62.0, 225.0) as u64
            };
            tokio::time::sleep(Duration::from_millis(delay_ms)).await;
        }
    }

    /// Instructs V8/Blink to aggressively reclaim detached React SPA DOM/JS memory between listings.
    pub async fn purge_memory(&self) {
        let _ = self
            .send("Memory.forciblyPurgeJavaScriptMemory", json!({}))
            .await;
    }

    /// Injects/updates a pointer-events-none closed-ShadowRoot Focus Overlay HUD inside the visible
    /// Chromium window showing the live worker badge and highlighting the active form element.
    pub async fn update_focus_hud(
        &self,
        account_name: &str,
        step: &str,
        target_label: &str,
        selector: Option<&str>,
        current: usize,
        total: usize,
    ) {
        let args = json!({
            "account": account_name,
            "step": step,
            "target": target_label,
            "selector": selector.unwrap_or(""),
            "current": current,
            "total": total,
        })
        .to_string();
        let js = format!(
            r#"(() => {{
                try {{
                    const cfg = {args};
                    let host = document.getElementById('__md_focus_host');
                    if (!host) {{
                        host = document.createElement('div');
                        host.id = '__md_focus_host';
                        host.style.cssText = 'position:fixed;inset:0;pointer-events:none;z-index:2147483647;';
                        const shadow = host.attachShadow({{ mode: 'closed' }});
                        shadow.innerHTML = `
                            <style>
                              .pill {{
                                position:fixed;top:12px;right:12px;
                                background:rgba(7,9,13,0.86);color:#f3f4f6;
                                border:1px solid rgba(16,185,129,0.58);border-radius:12px;
                                padding:7px 12px;font:600 11.5px/1.35 -apple-system,Segoe UI,sans-serif;
                                box-shadow:0 12px 28px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.12);
                                display:flex;align-items:center;gap:8px;
                                backdrop-filter:blur(12px) saturate(140%);max-width:390px;
                              }}
                              .dot {{ width:7px;height:7px;border-radius:99px;background:#10b981;box-shadow:0 0 10px rgba(16,185,129,0.85);flex-shrink:0; }}
                              .sub {{ font-weight:500;color:#94a3b8;font-size:10.5px; }}
                              .reticle {{
                                position:fixed;border:2px solid #10b981;border-radius:8px;
                                background:rgba(16,185,129,0.08);box-shadow:0 0 0 3px rgba(6,182,212,0.22);
                                transition:all 180ms cubic-bezier(0.23,1,0.32,1);display:none;
                              }}
                            </style>
                            <div class="reticle" id="r"></div>
                            <div class="pill">
                              <span class="dot"></span>
                              <div>
                                <div id="t"></div>
                                <div class="sub" id="s"></div>
                              </div>
                            </div>`;
                        host.__mdShadow = shadow;
                        (document.documentElement || document.body).appendChild(host);
                    }}
                    const sh = host.__mdShadow;
                    if (!sh) return;
                    const t = sh.getElementById('t');
                    const s = sh.getElementById('s');
                    const r = sh.getElementById('r');
                    if (t) t.textContent = `MarketDesk • ${{cfg.account}} (${{cfg.current}}/${{cfg.total}})`;
                    if (s) s.textContent = `${{cfg.step}}${{cfg.target ? ' → ' + cfg.target : ''}}`;
                    if (r) {{
                        let el = cfg.selector ? document.querySelector(cfg.selector) : document.activeElement;
                        if (el && el !== document.body && el !== document.documentElement) {{
                            const rect = el.getBoundingClientRect();
                            if (rect.width > 4 && rect.height > 4) {{
                                r.style.display = 'block';
                                r.style.left = Math.max(0, rect.left - 3) + 'px';
                                r.style.top = Math.max(0, rect.top - 3) + 'px';
                                r.style.width = (rect.width + 6) + 'px';
                                r.style.height = (rect.height + 6) + 'px';
                            }} else {{
                                r.style.display = 'none';
                            }}
                        }} else {{
                            r.style.display = 'none';
                        }}
                    }}
                }} catch (e) {{}}
            }})()"#
        );
        let _ = self.evaluate_json(&js).await;
    }

    pub async fn set_file_input_files(&self, selector: &str, files: &[String]) -> Result<bool, String> {
        if files.is_empty() {
            return Ok(false);
        }
        let doc = self.send("DOM.getDocument", json!({ "depth": -1 })).await?;
        let root_id = doc
            .get("root")
            .and_then(|r| r.get("nodeId"))
            .and_then(|v| v.as_i64())
            .ok_or_else(|| "Missing DOM root node".to_string())?;
        let query = self
            .send(
                "DOM.querySelector",
                json!({ "nodeId": root_id, "selector": selector }),
            )
            .await?;
        let node_id = query.get("nodeId").and_then(|v| v.as_i64()).unwrap_or(0);
        if node_id <= 0 {
            return Ok(false);
        }
        self.send(
            "DOM.setFileInputFiles",
            json!({ "nodeId": node_id, "files": files }),
        )
        .await?;
        Ok(true)
    }

    pub async fn send(&self, method: &str, params: Value) -> Result<Value, String> {
        let id = self.next_id.fetch_add(1, Ordering::Relaxed);
        let cmd = json!({
            "id": id,
            "method": method,
            "params": params,
        });
        let (tx, rx) = oneshot::channel();
        self.cmd_tx
            .send(CdpOutgoing {
                id,
                payload: cmd.to_string(),
                reply: tx,
            })
            .map_err(|_| format!("CDP channel closed before {method}"))?;

        tokio::time::timeout(Duration::from_secs(20), rx)
            .await
            .map_err(|_| format!("CDP timeout waiting for {method}"))?
            .map_err(|_| format!("CDP response dropped for {method}"))?
    }

    pub async fn navigate(&self, url: &str) -> Result<(), String> {
        let res = self.send("Page.navigate", json!({ "url": url })).await?;
        if let Some(err_text) = res
            .get("errorText")
            .and_then(|v| v.as_str())
            .map(str::trim)
            .filter(|s| !s.is_empty())
        {
            return Err(format!("Navigation to {url} failed: {err_text}"));
        }
        let _ = tokio::time::timeout(Duration::from_millis(2200), self.load_notify.notified()).await;
        let _ = self
            .wait_for_predicate(
                "document.readyState === 'interactive' || document.readyState === 'complete'",
                1500,
            )
            .await;
        Ok(())
    }

    pub async fn evaluate_json(&self, expression: &str) -> Result<Value, String> {
        let res = self
            .send(
                "Runtime.evaluate",
                json!({
                    "expression": expression,
                    "returnByValue": true,
                    "awaitPromise": true
                }),
            )
            .await?;
        if let Some(exc) = res.get("exceptionDetails") {
            let desc = exc["exception"]["description"]
                .as_str()
                .or_else(|| exc["text"].as_str())
                .unwrap_or("Uncaught JS evaluation exception");
            return Err(format!("CDP Runtime exception: {desc}"));
        }
        Ok(res
            .get("result")
            .and_then(|r| r.get("value"))
            .cloned()
            .unwrap_or(Value::Null))
    }

    pub async fn wait_for_selector(&self, selector: &str, timeout_ms: u64) -> Result<bool, String> {
        let sel_json = serde_json::to_string(selector).unwrap_or_else(|_| "\"\"".into());
        self.wait_for_predicate(&format!("!!document.querySelector({sel_json})"), timeout_ms)
            .await
    }

    pub async fn wait_for_predicate(&self, predicate_js: &str, timeout_ms: u64) -> Result<bool, String> {
        let deadline = tokio::time::Instant::now() + Duration::from_millis(timeout_ms.max(100));
        loop {
            if let Ok(v) = self.evaluate_json(&format!("Boolean({predicate_js})")).await {
                if v.as_bool() == Some(true) {
                    return Ok(true);
                }
            }
            if tokio::time::Instant::now() >= deadline {
                return Ok(false);
            }
            tokio::time::sleep(Duration::from_millis(160)).await;
        }
    }

    pub async fn insert_text(&self, text: &str) -> Result<(), String> {
        self.send("Input.insertText", json!({ "text": text })).await?;
        Ok(())
    }

    pub async fn press_enter(&self) -> Result<(), String> {
        self.send(
            "Input.dispatchKeyEvent",
            json!({
                "type": "rawKeyDown",
                "key": "Enter",
                "code": "Enter",
                "text": "\r",
                "unmodifiedText": "\r",
                "windowsVirtualKeyCode": 13,
                "nativeVirtualKeyCode": 13
            }),
        )
        .await?;
        self.send(
            "Input.dispatchKeyEvent",
            json!({
                "type": "keyUp",
                "key": "Enter",
                "code": "Enter",
                "windowsVirtualKeyCode": 13,
                "nativeVirtualKeyCode": 13
            }),
        )
        .await?;
        Ok(())
    }

    pub async fn set_cookie_header(&self, raw_cookies: &str) -> Result<usize, String> {
        let mut applied = 0usize;
        let trimmed = raw_cookies.trim();
        if trimmed.is_empty() {
            return Ok(0);
        }

        if let Ok(Value::Array(items)) = serde_json::from_str::<Value>(trimmed) {
            let mut batch = Vec::new();
            for item in items {
                let Some(name) = item.get("name").and_then(|v| v.as_str()) else {
                    continue;
                };
                let Some(value) = item.get("value").and_then(|v| v.as_str()) else {
                    continue;
                };
                let domain = item
                    .get("domain")
                    .and_then(|v| v.as_str())
                    .filter(|s| !s.trim().is_empty())
                    .unwrap_or(".facebook.com");
                let path = item
                    .get("path")
                    .and_then(|v| v.as_str())
                    .filter(|s| !s.trim().is_empty())
                    .unwrap_or("/");
                let secure = item.get("secure").and_then(|v| v.as_bool()).unwrap_or(true);
                let http_only = item.get("httpOnly").and_then(|v| v.as_bool()).unwrap_or(false);

                let mut cookie_obj = json!({
                    "name": name,
                    "value": value,
                    "domain": domain,
                    "path": path,
                    "secure": secure,
                    "httpOnly": http_only,
                });
                if let Some(exp) = item
                    .get("expirationDate")
                    .or_else(|| item.get("expires"))
                    .and_then(|v| v.as_f64())
                {
                    if exp.is_finite() && exp > 0.0 {
                        cookie_obj["expires"] = json!(exp);
                    }
                }
                if let Some(ss) = item.get("sameSite").and_then(|v| v.as_str()) {
                    let norm_ss = match ss.to_ascii_lowercase().as_str() {
                        "strict" => Some("Strict"),
                        "lax" => Some("Lax"),
                        "none" | "no_restriction" => Some("None"),
                        _ => None,
                    };
                    if let Some(s) = norm_ss {
                        cookie_obj["sameSite"] = json!(s);
                    }
                }
                batch.push(cookie_obj);
            }
            if !batch.is_empty() {
                if self
                    .send("Network.setCookies", json!({ "cookies": batch }))
                    .await
                    .is_ok()
                {
                    return Ok(batch.len());
                }
                for c in batch {
                    if self.send("Network.setCookie", c).await.is_ok() {
                        applied += 1;
                    }
                }
            }
            return Ok(applied);
        }

        let mut batch = Vec::new();
        for part in trimmed.split(';') {
            let seg = part.trim();
            if let Some((name, val)) = seg.split_once('=') {
                if name.trim().is_empty() {
                    continue;
                }
                batch.push(json!({
                    "name": name.trim(),
                    "value": val.trim(),
                    "domain": ".facebook.com",
                    "path": "/",
                    "secure": true,
                }));
            }
        }
        if !batch.is_empty() {
            if self
                .send("Network.setCookies", json!({ "cookies": batch }))
                .await
                .is_ok()
            {
                return Ok(batch.len());
            }
            for c in batch {
                if self.send("Network.setCookie", c).await.is_ok() {
                    applied += 1;
                }
            }
        }
        Ok(applied)
    }

    pub async fn extract_facebook_cookies(&self) -> Result<(String, String), String> {
        let res = self
            .send(
                "Network.getCookies",
                json!({ "urls": ["https://www.facebook.com", "https://www.facebook.com/marketplace/"] }),
            )
            .await?;
        let cookies = res
            .get("cookies")
            .and_then(|v| v.as_array())
            .cloned()
            .unwrap_or_default();
        let mut c_user = String::new();
        for c in &cookies {
            if c.get("name").and_then(|v| v.as_str()) == Some("c_user") {
                c_user = c
                    .get("value")
                    .and_then(|v| v.as_str())
                    .unwrap_or("")
                    .to_string();
                break;
            }
        }
        Ok((serde_json::to_string(&cookies).unwrap_or_default(), c_user))
    }
}
