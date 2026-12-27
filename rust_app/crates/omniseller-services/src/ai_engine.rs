use std::collections::HashSet;
use std::fs;
use std::path::Path;
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant, SystemTime, UNIX_EPOCH};

use base64::engine::general_purpose::STANDARD as B64;
use base64::Engine;
use rand::Rng;
use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use tokio::task::JoinSet;

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::security::validate_local_path;

static WORKING_GEMINI_POOL: OnceLock<Mutex<Vec<String>>> = OnceLock::new();

fn working_pool_lock() -> &'static Mutex<Vec<String>> {
    WORKING_GEMINI_POOL.get_or_init(|| Mutex::new(Vec::new()))
}

pub const DEFAULT_GEMINI_MODEL: &str = "gemini-flash-latest";
pub const DEFAULT_OPENAI_MODEL: &str = "gpt-4o-mini";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AiModelInfo {
    pub id: String,
    pub display_name: String,
    pub provider: String,
    pub tier: String,
    pub description: String,
    pub recommended: bool,
    pub live_verified: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TestedModelEntry {
    pub model: String,
    pub status: String,
    pub latency_ms: u64,
    pub error: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AiBenchmarkResult {
    pub ok: bool,
    pub provider: String,
    pub best_model: String,
    pub migrated_from: String,
    pub latency_ms: u64,
    pub rotation_pool: Vec<String>,
    pub tested_models: Vec<TestedModelEntry>,
    pub discovered_models: Vec<AiModelInfo>,
    pub message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GeneratedListingPackage {
    pub ok: bool,
    pub used_model: String,
    pub latency_ms: u64,
    pub category: String,
    pub condition: String,
    pub title: String,
    pub titles: Vec<String>,
    pub description: String,
    pub tags: Vec<String>,
    pub locations: Vec<String>,
    pub suggested_price: String,
}

pub fn curated_gemini_models() -> Vec<AiModelInfo> {
    vec![
        AiModelInfo {
            id: "gemini-flash-latest".into(),
            display_name: "Gemini Flash (Latest Canonical)".into(),
            provider: "gemini".into(),
            tier: "Recommended Default".into(),
            description: "Rolling canonical Flash alias maintained by Google AI Studio for general listing copy and vision.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-flash-lite-latest".into(),
            display_name: "Gemini Flash-Lite (Latest Canonical)".into(),
            provider: "gemini".into(),
            tier: "Low Latency".into(),
            description: "Ultra-fast low-latency alias suited for instant auto-replies and bulk metadata tagging.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-3-flash-preview".into(),
            display_name: "Gemini 3 Flash Preview".into(),
            provider: "gemini".into(),
            tier: "Next-Gen Flash".into(),
            description: "Current Gemini 3 Flash preview generation with strong multimodal reasoning.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-3.1-flash-lite-preview".into(),
            display_name: "Gemini 3.1 Flash-Lite Preview".into(),
            provider: "gemini".into(),
            tier: "High Throughput".into(),
            description: "Economical Gemini 3.1 lightweight preview for high-volume copy generation.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-3.1-pro-preview".into(),
            display_name: "Gemini 3.1 Pro Preview".into(),
            provider: "gemini".into(),
            tier: "Deep Reasoning".into(),
            description: "High-accuracy reasoning for vehicles, rentals, and Marketplace policy compliance.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-pro-latest".into(),
            display_name: "Gemini Pro (Latest Canonical)".into(),
            provider: "gemini".into(),
            tier: "Pro Canonical".into(),
            description: "Rolling Pro alias for complex long-form product analysis.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "gemini-2.5-flash-lite".into(),
            display_name: "Gemini 2.5 Flash-Lite".into(),
            provider: "gemini".into(),
            tier: "Legacy Active".into(),
            description: "Supported 2.5 Lite tier for existing keys with 2.5 project history.".into(),
            recommended: false,
            live_verified: false,
        },
    ]
}

pub fn curated_openai_models() -> Vec<AiModelInfo> {
    vec![
        AiModelInfo {
            id: "gpt-4o-mini".into(),
            display_name: "GPT-4o Mini".into(),
            provider: "openai".into(),
            tier: "Recommended Default".into(),
            description: "Fast, cost-effective OpenAI text and vision workhorse.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "gpt-4o".into(),
            display_name: "GPT-4o".into(),
            provider: "openai".into(),
            tier: "Flagship Vision".into(),
            description: "High-accuracy multimodal copywriting and image inspection.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "gpt-4.1-mini".into(),
            display_name: "GPT-4.1 Mini".into(),
            provider: "openai".into(),
            tier: "Balanced".into(),
            description: "Structured JSON copy generation and classification.".into(),
            recommended: false,
            live_verified: false,
        },
    ]
}

/// Translates retired/discontinued Gemini model IDs (including `gemini-3.8-flash` and legacy 1.5/2.0/2.5 strings)
/// into non-retired canonical aliases. Returns `(resolved_model, Option<retired_model_name>)`.
pub fn resolve_canonical_model(provider: &str, raw_model: &str) -> (String, Option<String>) {
    let clean_raw = raw_model
        .trim()
        .strip_prefix("models/")
        .unwrap_or(raw_model.trim())
        .to_string();

    if provider.trim().eq_ignore_ascii_case("openai") {
        if clean_raw.is_empty() {
            return (DEFAULT_OPENAI_MODEL.into(), None);
        }
        return (clean_raw, None);
    }

    if clean_raw.is_empty() {
        return (DEFAULT_GEMINI_MODEL.into(), None);
    }

    let lower = clean_raw.to_ascii_lowercase();
    let replacement = match lower.as_str() {
        "gemini-3.8-flash"
        | "gemini-3.6-flash"
        | "gemini-2.5-flash"
        | "gemini-2.0-flash"
        | "gemini-2.0-flash-exp"
        | "gemini-2.0-flash-001"
        | "gemini-1.5-flash"
        | "gemini-1.5-flash-latest"
        | "gemini-1.0-pro"
        | "gemini-pro"
        | "gemini-omni-1.1-flash"
        | "gemini-omni-flash"
        | "gemini-omni-flash-preview" => Some("gemini-flash-latest"),
        "gemini-3.5-flash-lite"
        | "gemini-3.1-flash-lite"
        | "gemini-2.0-flash-lite"
        | "gemini-2.0-flash-lite-preview-02-05" => Some("gemini-flash-lite-latest"),
        "gemini-2.5-pro" | "gemini-1.5-pro" | "gemini-1.5-pro-latest" => Some("gemini-pro-latest"),
        _ => None,
    };

    if let Some(mapped) = replacement {
        return (mapped.to_string(), Some(clean_raw));
    }
    (clean_raw, None)
}

fn build_gemini_candidate_chain(preferred_model: &str) -> Vec<String> {
    let (primary, _) = resolve_canonical_model("gemini", preferred_model);
    let mut chain = vec![primary];

    if let Ok(pool) = working_pool_lock().lock() {
        for m in pool.iter() {
            if !chain.contains(m) {
                chain.push(m.clone());
            }
        }
    }

    for preset in [
        "gemini-flash-latest",
        "gemini-flash-lite-latest",
        "gemini-3-flash-preview",
        "gemini-3.1-flash-lite-preview",
        "gemini-2.5-flash-lite",
        "gemini-pro-latest",
        "gemini-3.1-pro-preview",
    ] {
        if !chain.iter().any(|x| x == preset) {
            chain.push(preset.to_string());
        }
    }
    chain
}

/// Queries Google Gemini (`GET /v1beta/models`) or OpenAI (`GET /v1/models`) live with the user's API key
/// so retired/region-blocked models never stall selection.
pub async fn fetch_available_models(provider: &str, api_key: &str) -> Result<Vec<AiModelInfo>, String> {
    let prov = provider.trim().to_ascii_lowercase();
    let key = api_key.trim();
    if key.is_empty() {
        return Ok(if prov == "openai" {
            curated_openai_models()
        } else {
            curated_gemini_models()
        });
    }

    let client = shared_http_client();
    if prov == "openai" {
        let resp = client
            .get("https://api.openai.com/v1/models")
            .timeout(Duration::from_secs(15))
            .bearer_auth(key)
            .send()
            .await
            .map_err(|e| format!("Failed listing OpenAI models: {e}"))?;
        let status = resp.status();
        let val: Value = resp.json().await.map_err(|e| e.to_string())?;
        if !status.is_success() {
            let msg = val["error"]["message"].as_str().unwrap_or("OpenAI model query failed");
            return Err(msg.to_string());
        }
        let mut out: Vec<AiModelInfo> = val["data"]
            .as_array()
            .cloned()
            .unwrap_or_default()
            .into_iter()
            .filter_map(|m| {
                let id = m["id"].as_str()?.to_string();
                if !(id.starts_with("gpt-4") || id.starts_with("gpt-5") || id.starts_with("o3") || id.starts_with("o4")) {
                    return None;
                }
                if id.contains("audio") || id.contains("realtime") || id.contains("transcribe") || id.contains("tts") {
                    return None;
                }
                Some(AiModelInfo {
                    recommended: id == "gpt-4o-mini" || id == "gpt-4o",
                    display_name: id.clone(),
                    id,
                    provider: "openai".into(),
                    tier: "Live API".into(),
                    description: "Available on your OpenAI API key.".into(),
                    live_verified: true,
                })
            })
            .collect();
        out.sort_by(|a, b| b.recommended.cmp(&a.recommended).then(a.id.cmp(&b.id)));
        if out.is_empty() {
            return Ok(curated_openai_models());
        }
        return Ok(out);
    }

    let resp = client
        .get("https://generativelanguage.googleapis.com/v1beta/models?pageSize=100")
        .timeout(Duration::from_secs(15))
        .header("x-goog-api-key", key)
        .send()
        .await
        .map_err(|e| format!("Failed listing Gemini models: {e}"))?;
    let status = resp.status();
    let val: Value = resp.json().await.map_err(|e| e.to_string())?;
    if !status.is_success() {
        let msg = val["error"]["message"].as_str().unwrap_or("Gemini model query failed");
        return Err(msg.to_string());
    }

    let mut out = Vec::new();
    let mut seen = HashSet::new();
    for item in val["models"].as_array().cloned().unwrap_or_default() {
        let raw_name = item["name"].as_str().unwrap_or("");
        let id = raw_name.strip_prefix("models/").unwrap_or(raw_name).trim().to_string();
        if id.is_empty() || !seen.insert(id.clone()) {
            continue;
        }
        let methods: Vec<String> = item["supportedGenerationMethods"]
            .as_array()
            .cloned()
            .unwrap_or_default()
            .into_iter()
            .filter_map(|v| v.as_str().map(ToString::to_string))
            .collect();
        if !methods.iter().any(|m| m == "generateContent") {
            continue;
        }
        let lower = id.to_ascii_lowercase();
        if lower.contains("embedding") || lower.contains("aqa") || lower.contains("bison") || lower.contains("tts") {
            continue;
        }
        let display = item["displayName"].as_str().unwrap_or(&id).to_string();
        let desc = item["description"].as_str().unwrap_or("").chars().take(120).collect::<String>();
        let rec = id == "gemini-flash-latest" || id == "gemini-flash-lite-latest" || id.contains("3-flash");
        let tier = if lower.contains("lite") {
            "Fast Lite"
        } else if lower.contains("pro") {
            "Deep Reasoning"
        } else if lower.contains("image") {
            "Multimodal Image"
        } else {
            "Flash Text & Vision"
        };
        out.push(AiModelInfo {
            id,
            display_name: display,
            provider: "gemini".into(),
            tier: tier.into(),
            description: desc,
            recommended: rec,
            live_verified: true,
        });
    }

    out.sort_by(|a, b| {
        b.recommended
            .cmp(&a.recommended)
            .then(a.id.contains("2.0").cmp(&b.id.contains("2.0")))
            .then(a.id.cmp(&b.id))
    });

    if out.is_empty() {
        Ok(curated_gemini_models())
    } else {
        Ok(out)
    }
}

/// Tests and benchmarks active models for the supplied key, automatically skipping/migrating retired IDs.
pub async fn benchmark_ai_models(
    provider: &str,
    api_key: &str,
    preferred_model: &str,
) -> AiBenchmarkResult {
    let prov = provider.trim().to_ascii_lowercase();
    let key = api_key.trim();
    let (resolved, migrated_opt) = resolve_canonical_model(&prov, preferred_model);
    let migrated_from = migrated_opt.unwrap_or_default();

    if key.is_empty() {
        return AiBenchmarkResult {
            ok: false,
            provider: prov.clone(),
            best_model: resolved,
            migrated_from,
            latency_ms: 0,
            rotation_pool: Vec::new(),
            tested_models: Vec::new(),
            discovered_models: if prov == "openai" {
                curated_openai_models()
            } else {
                curated_gemini_models()
            },
            message: "AI API key is required. Paste your Google Gemini or OpenAI key first.".into(),
        };
    }

    let discovered = fetch_available_models(&prov, key).await.unwrap_or_else(|_| {
        if prov == "openai" {
            curated_openai_models()
        } else {
            curated_gemini_models()
        }
    });

    let client = shared_http_client();

    if prov == "openai" {
        let t0 = Instant::now();
        let resp = client
            .post("https://api.openai.com/v1/chat/completions")
            .timeout(Duration::from_secs(12))
            .bearer_auth(key)
            .json(&json!({
                "model": resolved,
                "messages": [{"role": "user", "content": "Respond with OK."}],
                "max_tokens": 8
            }))
            .send()
            .await;
        return match resp {
            Ok(r) => {
                let lat = t0.elapsed().as_millis() as u64;
                let status = r.status();
                let val: Value = r.json().await.unwrap_or_default();
                let api_err = val["error"]["message"].as_str();
                if !status.is_success() || api_err.is_some() {
                    let err_msg = api_err
                        .map(ToString::to_string)
                        .unwrap_or_else(|| format!("HTTP {}", status.as_u16()));
                    AiBenchmarkResult {
                        ok: false,
                        provider: "openai".into(),
                        best_model: resolved.clone(),
                        migrated_from,
                        latency_ms: lat,
                        rotation_pool: Vec::new(),
                        tested_models: vec![TestedModelEntry {
                            model: resolved,
                            status: format!("http_{}", status.as_u16()),
                            latency_ms: lat,
                            error: err_msg.clone(),
                        }],
                        discovered_models: discovered,
                        message: format!("OpenAI error: {err_msg}"),
                    }
                } else {
                    AiBenchmarkResult {
                        ok: true,
                        provider: "openai".into(),
                        best_model: resolved.clone(),
                        migrated_from,
                        latency_ms: lat,
                        rotation_pool: vec![resolved.clone()],
                        tested_models: vec![TestedModelEntry {
                            model: resolved.clone(),
                            status: "active".into(),
                            latency_ms: lat,
                            error: String::new(),
                        }],
                        discovered_models: discovered,
                        message: format!("OpenAI connected using '{resolved}' in {lat} ms."),
                    }
                }
            }
            Err(e) => AiBenchmarkResult {
                ok: false,
                provider: "openai".into(),
                best_model: resolved,
                migrated_from,
                latency_ms: 0,
                rotation_pool: Vec::new(),
                tested_models: Vec::new(),
                discovered_models: discovered,
                message: format!("OpenAI connection failed: {e}"),
            },
        };
    }

    // Build Gemini test candidates prioritizing resolved preferred + top live discovered + curated chain
    let mut candidates = vec![resolved.clone()];
    for d in &discovered {
        if d.live_verified && d.recommended && !candidates.contains(&d.id) {
            candidates.push(d.id.clone());
        }
    }
    for m in build_gemini_candidate_chain(&resolved) {
        if !candidates.contains(&m) {
            candidates.push(m);
        }
    }
    candidates.truncate(6);

    let mut set: JoinSet<(usize, String, u16, u64, Result<Value, String>)> = JoinSet::new();
    for (idx, cand) in candidates.into_iter().enumerate() {
        let key_owned = key.to_string();
        set.spawn(async move {
            let url = format!("https://generativelanguage.googleapis.com/v1beta/models/{cand}:generateContent");
            let t0 = Instant::now();
            let resp = shared_http_client()
                .post(&url)
                .timeout(Duration::from_secs(12))
                .header("x-goog-api-key", &key_owned)
                .json(&json!({
                    "contents": [{"parts": [{"text": "Reply with OK."}]}],
                    "generationConfig": {"maxOutputTokens": 8}
                }))
                .send()
                .await;
            let lat = t0.elapsed().as_millis() as u64;
            match resp {
                Ok(r) => {
                    let code = r.status().as_u16();
                    let val: Value = r.json().await.unwrap_or_default();
                    (idx, cand, code, lat, Ok(val))
                }
                Err(e) => (idx, cand, 0, lat, Err(e.to_string())),
            }
        });
    }

    let mut raw_results = Vec::new();
    while let Some(joined) = set.join_next().await {
        if let Ok(item) = joined {
            raw_results.push(item);
        }
    }
    raw_results.sort_by_key(|(idx, ..)| *idx);

    let mut tested = Vec::new();
    let mut working: Vec<(String, u64)> = Vec::new();
    let mut auth_err = String::new();

    for (_, cand, code, lat, outcome) in raw_results {
        match outcome {
            Ok(val) => {
                if (200..300).contains(&code)
                    && val["candidates"][0]["content"]["parts"][0]["text"].as_str().is_some()
                {
                    working.push((cand.clone(), lat));
                    tested.push(TestedModelEntry {
                        model: cand,
                        status: "active".into(),
                        latency_ms: lat,
                        error: String::new(),
                    });
                } else {
                    let msg = val["error"]["message"].as_str().unwrap_or("Unsupported").to_string();
                    let lower = msg.to_ascii_lowercase();
                    let is_auth = (code == 400 || code == 401 || code == 403)
                        && (lower.contains("api key")
                            || lower.contains("api_key")
                            || lower.contains("permission")
                            || lower.contains("credential")
                            || lower.contains("unauthorized")
                            || lower.contains("invalid key"));
                    if is_auth {
                        if auth_err.is_empty() {
                            auth_err = msg.clone();
                        }
                        tested.push(TestedModelEntry {
                            model: cand,
                            status: "auth_error".into(),
                            latency_ms: lat,
                            error: msg,
                        });
                    } else {
                        tested.push(TestedModelEntry {
                            model: cand,
                            status: format!("http_{code}"),
                            latency_ms: lat,
                            error: msg.chars().take(110).collect(),
                        });
                    }
                }
            }
            Err(e) => {
                tested.push(TestedModelEntry {
                    model: cand,
                    status: "network_error".into(),
                    latency_ms: 0,
                    error: e,
                });
            }
        }
    }

    if working.is_empty() && !auth_err.is_empty() {
        return AiBenchmarkResult {
            ok: false,
            provider: "gemini".into(),
            best_model: resolved,
            migrated_from,
            latency_ms: 0,
            rotation_pool: Vec::new(),
            tested_models: tested,
            discovered_models: discovered,
            message: format!("Gemini API key rejected: {auth_err}"),
        };
    }

    if working.is_empty() {
        return AiBenchmarkResult {
            ok: false,
            provider: "gemini".into(),
            best_model: resolved,
            migrated_from,
            latency_ms: 0,
            rotation_pool: Vec::new(),
            tested_models: tested,
            discovered_models: discovered,
            message: "No candidate Gemini model responded. Check API key restrictions or quota in Google AI Studio.".into(),
        };
    }

    working.sort_by_key(|(_, l)| *l);
    let best_model = working[0].0.clone();
    let best_lat = working[0].1;
    let pool: Vec<String> = working.iter().map(|(m, _)| m.clone()).collect();
    if let Ok(mut g) = working_pool_lock().lock() {
        *g = pool.clone();
    }

    let mig_note = if migrated_from.is_empty() {
        String::new()
    } else {
        format!(" (auto-migrated retired '{migrated_from}')")
    };
    AiBenchmarkResult {
        ok: true,
        provider: "gemini".into(),
        best_model: best_model.clone(),
        migrated_from,
        latency_ms: best_lat,
        rotation_pool: pool.clone(),
        tested_models: tested,
        discovered_models: discovered,
        message: format!(
            "Gemini Connected{mig_note}! Active winner: '{best_model}' ({best_lat} ms). Failover pool: {} model(s).",
            pool.len()
        ),
    }
}

/// Core text + optional vision parts completion with automatic model failover and retired-model migration.
pub async fn generate_ai_multimodal(
    provider: &str,
    api_key: &str,
    model: &str,
    system_instruction: &str,
    prompt: &str,
    image_paths: &[String],
    structured_json: bool,
) -> Result<(String, String, u64), String> {
    let key = api_key.trim();
    if key.is_empty() {
        return Err("AI API key is not configured. Add your Google Gemini or OpenAI API key in Settings.".to_string());
    }

    let prov = provider.trim().to_ascii_lowercase();
    let client = shared_http_client();

    if prov == "openai" {
        let (mdl, _) = resolve_canonical_model("openai", model);
        let t0 = Instant::now();
        let mut user_content: Vec<Value> = vec![json!({ "type": "text", "text": prompt })];
        let mut loaded_images = 0usize;
        let mut img_errs = Vec::new();
        for img in image_paths.iter().take(4) {
            match validate_local_path(img, "Photo", Some(&[".jpg", ".jpeg", ".png", ".webp"]), true) {
                Ok(canon) => match fs::read(&canon) {
                    Ok(bytes) => {
                        loaded_images += 1;
                        let mime = mime_for_path(&canon);
                        user_content.push(json!({
                            "type": "image_url",
                            "image_url": { "url": format!("data:{mime};base64,{}", B64.encode(bytes)) }
                        }));
                    }
                    Err(e) => img_errs.push(format!("{img}: {e}")),
                },
                Err(e) => img_errs.push(format!("{img}: {e}")),
            }
        }
        if !image_paths.is_empty() && loaded_images == 0 {
            return Err(format!("Failed reading selected photo(s): {}", img_errs.join("; ")));
        }
        let mut messages = Vec::new();
        if !system_instruction.trim().is_empty() {
            messages.push(json!({ "role": "system", "content": system_instruction.trim() }));
        }
        messages.push(json!({ "role": "user", "content": user_content }));

        let mut body = json!({
            "model": mdl,
            "messages": messages,
            "temperature": 0.7
        });
        if structured_json {
            body["response_format"] = json!({ "type": "json_object" });
        }
        let resp = client
            .post("https://api.openai.com/v1/chat/completions")
            .timeout(Duration::from_secs(38))
            .bearer_auth(key)
            .json(&body)
            .send()
            .await
            .map_err(|e| format!("OpenAI request failed: {e}"))?;
        let status = resp.status();
        let val: Value = resp.json().await.map_err(|e| e.to_string())?;
        if let Some(err) = val["error"]["message"].as_str() {
            return Err(format!("OpenAI ({mdl}): {err}"));
        }
        if !status.is_success() {
            return Err(format!("OpenAI ({mdl}) returned HTTP {}", status.as_u16()));
        }
        let text = val["choices"][0]["message"]["content"]
            .as_str()
            .map(ToString::to_string)
            .ok_or_else(|| "OpenAI returned empty response.".to_string())?;
        return Ok((text, mdl, t0.elapsed().as_millis() as u64));
    }

    // Gemini multimodal + resilient candidate failover
    let mut parts: Vec<Value> = vec![json!({ "text": prompt })];
    let mut loaded_images = 0usize;
    let mut img_errs = Vec::new();
    for img in image_paths.iter().take(4) {
        match validate_local_path(img, "Photo", Some(&[".jpg", ".jpeg", ".png", ".webp"]), true) {
            Ok(canon) => match fs::read(&canon) {
                Ok(bytes) => {
                    loaded_images += 1;
                    parts.push(json!({
                        "inline_data": {
                            "mime_type": mime_for_path(&canon),
                            "data": B64.encode(bytes),
                        }
                    }));
                }
                Err(e) => img_errs.push(format!("{img}: {e}")),
            },
            Err(e) => img_errs.push(format!("{img}: {e}")),
        }
    }
    if !image_paths.is_empty() && loaded_images == 0 {
        return Err(format!("Failed reading selected photo(s): {}", img_errs.join("; ")));
    }

    let candidates = build_gemini_candidate_chain(model);
    let mut last_err = String::new();
    for cand in candidates {
        let url = format!("https://generativelanguage.googleapis.com/v1beta/models/{cand}:generateContent");
        let mut gen_cfg = json!({ "temperature": 0.7 });
        if structured_json {
            gen_cfg["responseMimeType"] = json!("application/json");
        }
        let mut payload = json!({
            "contents": [{ "parts": parts }],
            "generationConfig": gen_cfg,
        });
        if !system_instruction.trim().is_empty() {
            payload["systemInstruction"] = json!({ "parts": [{ "text": system_instruction.trim() }] });
        }

        let t0 = Instant::now();
        let resp = match client
            .post(&url)
            .timeout(Duration::from_secs(38))
            .header("x-goog-api-key", key)
            .json(&payload)
            .send()
            .await
        {
            Ok(r) => r,
            Err(e) => {
                last_err = e.to_string();
                continue;
            }
        };
        let code = resp.status().as_u16();
        let val: Value = resp.json().await.unwrap_or_default();
        if let Some(err) = val["error"]["message"].as_str() {
            last_err = format!("Gemini ({cand}): {err}");
            let lower = err.to_ascii_lowercase();
            if (code == 400 || code == 401 || code == 403)
                && (lower.contains("api key")
                    || lower.contains("api_key")
                    || lower.contains("permission")
                    || lower.contains("credential"))
            {
                return Err(format!("Google Gemini API key error: {err}"));
            }
            let retryable = code == 404
                || code == 429
                || code >= 500
                || lower.contains("not found")
                || lower.contains("retired")
                || lower.contains("deprecated")
                || lower.contains("unsupported");
            if !retryable && code == 400 {
                return Err(last_err);
            }
            continue;
        }
        if !(200..300).contains(&code) {
            last_err = format!("Gemini ({cand}) HTTP {code}");
            if code == 400 {
                return Err(last_err);
            }
            continue;
        }

        if let Some(arr) = val["candidates"][0]["content"]["parts"].as_array() {
            let joined: String = arr
                .iter()
                .filter_map(|p| p["text"].as_str())
                .collect::<Vec<_>>()
                .join("\n")
                .trim()
                .to_string();
            if !joined.is_empty() {
                return Ok((joined, cand, t0.elapsed().as_millis() as u64));
            }
        }
        last_err = format!("Gemini ({cand}) returned empty output.");
    }

    Err(format!("All Gemini models failed. Last error: {last_err}"))
}

fn mime_for_path(p: &Path) -> &'static str {
    match p
        .extension()
        .and_then(|e| e.to_str())
        .map(|s| s.to_ascii_lowercase())
        .as_deref()
    {
        Some("png") => "image/png",
        Some("webp") => "image/webp",
        _ => "image/jpeg",
    }
}

pub fn extract_json_value(raw: &str) -> Option<Value> {
    static FENCE_RE: OnceLock<Regex> = OnceLock::new();
    let fence = FENCE_RE.get_or_init(|| Regex::new(r"(?m)^```(?:json)?\s*|\s*```$").unwrap());

    let mut cleaned = raw.trim().to_string();
    if cleaned.contains("```") {
        cleaned = fence.replace_all(&cleaned, "").trim().to_string();
    }
    if let Ok(v) = serde_json::from_str::<Value>(&cleaned) {
        return Some(v);
    }
    let start = cleaned.find(['{', '['])?;
    let end = cleaned.rfind(['}', ']'])?;
    if end > start {
        serde_json::from_str::<Value>(&cleaned[start..=end]).ok()
    } else {
        None
    }
}

pub fn clean_marketplace_copy(raw: &str) -> String {
    static TAIL_TAGS_RE: OnceLock<Regex> = OnceLock::new();
    static HASHTAGS_RE: OnceLock<Regex> = OnceLock::new();
    static BOLD_RE: OnceLock<Regex> = OnceLock::new();
    static HEADERS_RE: OnceLock<Regex> = OnceLock::new();
    static BULLETS_RE: OnceLock<Regex> = OnceLock::new();

    let tail_tags = TAIL_TAGS_RE.get_or_init(|| {
        Regex::new(r"(?im)^\s*(?:tags?|keywords?|search\s+terms?)\s*:.*$").unwrap()
    });
    let hashtags = HASHTAGS_RE.get_or_init(|| Regex::new(r"#\w+\b").unwrap());
    let bold = BOLD_RE.get_or_init(|| Regex::new(r"\*{1,3}([^*]+)\*{1,3}").unwrap());
    let headers = HEADERS_RE.get_or_init(|| Regex::new(r"(?m)^\s*#{1,6}\s*").unwrap());
    let bullets = BULLETS_RE.get_or_init(|| Regex::new(r"^[-*+]\s+").unwrap());

    let s = tail_tags.replace_all(raw, "");
    let s = hashtags.replace_all(&s, "");
    let s = bold.replace_all(&s, "$1");
    let s = headers.replace_all(&s, "");

    let mut out_lines = Vec::new();
    for line in s.lines() {
        let trimmed = line.trim();
        if bullets.is_match(trimmed) {
            out_lines.push(format!("• {}", bullets.replace(trimmed, "")));
        } else {
            out_lines.push(line.to_string());
        }
    }
    out_lines.join("\n").trim().to_string()
}

pub fn clean_title(raw: &str) -> String {
    static LEAD_RE: OnceLock<Regex> = OnceLock::new();
    let lead = LEAD_RE.get_or_init(|| Regex::new(r"^[-•*#\s]*\d*[\.\)\-:]?\s*").unwrap());
    let t = raw.trim().trim_matches(|c| c == '"' || c == '\'' || c == '*');
    let t = lead.replace(t, "");
    t.trim().chars().take(80).collect()
}

fn parse_suggested_price(val: &Value, fallback: &str) -> String {
    let from_str = |s: &str| -> String {
        s.chars()
            .filter(|c| c.is_ascii_digit() || *c == '.')
            .collect::<String>()
    };
    let extracted = if let Some(s) = val.as_str() {
        from_str(s)
    } else if let Some(u) = val.as_u64() {
        u.to_string()
    } else if let Some(f) = val.as_f64() {
        if f.is_finite() && f >= 0.0 {
            if (f.fract()).abs() < f64::EPSILON {
                format!("{:.0}", f)
            } else {
                format!("{:.2}", f)
            }
        } else {
            String::new()
        }
    } else {
        String::new()
    };
    if extracted.is_empty() {
        fallback.to_string()
    } else {
        extracted
    }
}

/// Generates a structured Facebook Marketplace listing package (titles, bullet description, 20 tags, price).
pub async fn generate_marketplace_listing(
    provider: &str,
    api_key: &str,
    model: &str,
    topic: &str,
    category: &str,
    condition: &str,
    price: &str,
    notes: &str,
    title_count: usize,
) -> Result<GeneratedListingPackage, String> {
    let subject = if topic.trim().is_empty() { category.trim() } else { topic.trim() };
    if subject.is_empty() {
        return Err("Provide a product topic or title first.".to_string());
    }
    let count = title_count.clamp(3, 20);
    let system_msg = "You write high-converting Facebook Marketplace copy. Return strictly valid JSON with zero markdown asterisks or hashtags and zero invented geographic city/state names in description text.";
    let prompt = format!(
        "Create a complete Facebook Marketplace listing package for:\n\
         - Product: {subject}\n- Category: {category}\n- Condition: {condition}\n- Price hint: {price}\n- Notes: {notes}\n\n\
         Return strict JSON:\n\
         {{\n\
           \"titles\": [\"{count} distinct catchy titles under 75 characters without quotes or asterisks\"],\n\
           \"description\": \"Clean buyer-focused description with • bullet points for specs/condition and pickup/DM CTA. No ** or #tags or city names.\",\n\
           \"tags\": [\"20 lowercase 1-2 word search keywords without #\"],\n\
           \"suggested_price\": \"digits only USD estimate\"\n\
         }}"
    );

    let (raw, used_model, latency_ms) = generate_ai_multimodal(
        provider,
        api_key,
        model,
        system_msg,
        &prompt,
        &[],
        true,
    )
    .await?;

    let parsed = extract_json_value(&raw)
        .ok_or_else(|| "Model returned non-JSON listing payload.".to_string())?;

    let titles: Vec<String> = parsed["titles"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(clean_title))
        .filter(|s| !s.is_empty())
        .take(count)
        .collect();
    let title = titles.first().cloned().unwrap_or_else(|| clean_title(subject));
    let description = clean_marketplace_copy(parsed["description"].as_str().unwrap_or(""));
    let tags: Vec<String> = parsed["tags"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().trim_start_matches('#').to_ascii_lowercase()))
        .filter(|s| s.len() >= 2)
        .take(20)
        .collect();
    let fallback_price = if price.trim().is_empty() { "45" } else { price.trim() };
    let suggested_price = parse_suggested_price(&parsed["suggested_price"], fallback_price);

    Ok(GeneratedListingPackage {
        ok: true,
        used_model,
        latency_ms,
        category: category.to_string(),
        condition: condition.to_string(),
        title,
        titles,
        description,
        tags,
        locations: Vec::new(),
        suggested_price,
    })
}

/// Inspects 1-4 local product photos using multimodal Vision and builds a ready Marketplace listing.
pub async fn analyze_photos_to_listing(
    provider: &str,
    api_key: &str,
    model: &str,
    image_paths: &[String],
    hint_category: &str,
    notes: &str,
) -> Result<GeneratedListingPackage, String> {
    if image_paths.is_empty() {
        return Err("Select at least one local image file first.".to_string());
    }
    let prompt = format!(
        "Analyze these product photo(s) accurately and build a complete Facebook Marketplace listing.\n\
         Category hint: {hint_category}\nSeller notes: {notes}\n\n\
         Return strict JSON:\n\
         {{\n\
           \"category\": \"best Facebook Marketplace category\",\n\
           \"condition\": \"New | Like New | Good | Fair\",\n\
           \"titles\": [\"5 accurate descriptive titles under 75 chars describing only what is visible in the photos\"],\n\
           \"description\": \"Accurate item description with • bullets based on visible brand, material, color, condition. No ** or #tags.\",\n\
           \"tags\": [\"20 relevant lowercase search keywords\"],\n\
           \"suggested_price\": \"digits only USD estimate\"\n\
         }}"
    );
    let (raw, used_model, latency_ms) = generate_ai_multimodal(
        provider,
        api_key,
        model,
        "You inspect product photos for Marketplace sellers. Return strictly JSON and describe only visible details cleanly.",
        &prompt,
        image_paths,
        true,
    )
    .await?;

    let parsed = extract_json_value(&raw)
        .ok_or_else(|| "Vision model returned unreadable response.".to_string())?;
    let titles: Vec<String> = parsed["titles"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(clean_title))
        .filter(|s| !s.is_empty())
        .collect();
    let title = titles.first().cloned().unwrap_or_else(|| "Featured Local Item".into());
    let description = clean_marketplace_copy(parsed["description"].as_str().unwrap_or(""));
    let tags: Vec<String> = parsed["tags"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().trim_start_matches('#').to_ascii_lowercase()))
        .filter(|s| s.len() >= 2)
        .take(20)
        .collect();
    let category = parsed["category"]
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(hint_category)
        .to_string();
    let condition = parsed["condition"]
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or("Like New")
        .to_string();
    let suggested_price = parse_suggested_price(&parsed["suggested_price"], "50");

    Ok(GeneratedListingPackage {
        ok: true,
        used_model,
        latency_ms,
        category,
        condition,
        title,
        titles,
        description,
        tags,
        locations: Vec::new(),
        suggested_price,
    })
}

pub async fn generate_engagement_comments_ai(
    provider: &str,
    api_key: &str,
    model: &str,
    topic: &str,
    tone: &str,
    count: usize,
) -> Result<(Vec<String>, String), String> {
    let n = count.clamp(2, 20);
    let safe_topic = if topic.trim().is_empty() { "marketplace listing" } else { topic.trim() };
    let prompt = format!(
        "Write {n} distinct, short, natural buyer/viewer Facebook comments for '{safe_topic}' (tone: {tone}).\n\
         Return a JSON object: {{\"comments\": [\"...\"]}}"
    );
    let (raw, used_model, _) = generate_ai_multimodal(
        provider,
        api_key,
        model,
        "Return strict JSON array under key comments.",
        &prompt,
        &[],
        true,
    )
    .await?;
    let parsed = extract_json_value(&raw)
        .ok_or_else(|| "Model returned non-JSON comment list.".to_string())?;
    let arr = parsed["comments"]
        .as_array()
        .or_else(|| parsed.as_array())
        .cloned()
        .unwrap_or_default();
    let list: Vec<String> = arr
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().to_string()))
        .filter(|s| !s.is_empty())
        .take(n)
        .collect();
    if list.is_empty() {
        return Err("AI returned empty comments.".to_string());
    }
    Ok((list, used_model))
}

/// Zero-API-key routed Marketplace listing package generator (uses OpenCode Free / active CLI first,
/// falling back cleanly to any configured cloud provider).
pub async fn generate_marketplace_listing_routed(
    db: &omniseller_core::db::Database,
    topic: &str,
    category: &str,
    condition: &str,
    price: &str,
    notes: &str,
    title_count: usize,
    model_override: Option<&str>,
) -> Result<GeneratedListingPackage, String> {
    let subject = if topic.trim().is_empty() { category.trim() } else { topic.trim() };
    if subject.is_empty() {
        return Err("Provide a product topic or title first.".to_string());
    }
    let count = title_count.clamp(3, 20);
    let system_msg = "You write high-converting Facebook Marketplace copy. Return strictly valid JSON with zero markdown asterisks or hashtags and zero invented city names.";
    let prompt = format!(
        "Create a complete Facebook Marketplace listing package for:\n\
         - Product: {subject}\n- Category: {category}\n- Condition: {condition}\n- Price hint: {price}\n- Notes: {notes}\n\n\
         Return strict JSON:\n\
         {{\n\
           \"titles\": [\"{count} distinct catchy titles under 75 characters without quotes or asterisks\"],\n\
           \"description\": \"Clean buyer-focused description with • bullet points for specs/condition and pickup/DM CTA. No ** or #tags or city names.\",\n\
           \"tags\": [\"20 lowercase 1-2 word search keywords without #\"],\n\
           \"suggested_price\": \"digits only USD estimate\"\n\
         }}"
    );

    let routed = crate::ai_router::route_ai_request(
        db,
        &prompt,
        Some(system_msg),
        None,
        None,
        model_override.filter(|s| !s.trim().is_empty()),
    )
    .await?;

    let parsed = extract_json_value(&routed.text)
        .ok_or_else(|| "Model returned non-JSON listing payload.".to_string())?;
    let titles: Vec<String> = parsed["titles"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(clean_title))
        .filter(|s| !s.is_empty())
        .take(count)
        .collect();
    let title = titles.first().cloned().unwrap_or_else(|| clean_title(subject));
    let description = clean_marketplace_copy(parsed["description"].as_str().unwrap_or(""));
    let tags: Vec<String> = parsed["tags"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().trim_start_matches('#').to_ascii_lowercase()))
        .filter(|s| s.len() >= 2)
        .take(20)
        .collect();
    let fallback_price = if price.trim().is_empty() { "45" } else { price.trim() };
    let suggested_price = parse_suggested_price(&parsed["suggested_price"], fallback_price);

    Ok(GeneratedListingPackage {
        ok: true,
        used_model: routed.used_model,
        latency_ms: routed.latency_ms,
        category: category.to_string(),
        condition: condition.to_string(),
        title,
        titles,
        description,
        tags,
        locations: Vec::new(),
        suggested_price,
    })
}

/// Zero-API-key routed photo-to-listing vision analyzer (uses OpenCode Free Vision first,
/// then configured cloud vision providers).
pub async fn analyze_photos_to_listing_routed(
    db: &omniseller_core::db::Database,
    image_paths: &[String],
    hint_category: &str,
    notes: &str,
) -> Result<GeneratedListingPackage, String> {
    if image_paths.is_empty() {
        return Err("Select at least one local photo first.".to_string());
    }
    let t0 = Instant::now();
    let prompt = format!(
        "Analyze these product photo(s) accurately and build a complete Facebook Marketplace listing.\n\
         Category hint: {hint_category}\nSeller notes: {notes}\n\n\
         Return strict JSON:\n\
         {{\n\
           \"category\": \"best Facebook Marketplace category\",\n\
           \"condition\": \"New | Like New | Good | Fair\",\n\
           \"titles\": [\"5 accurate descriptive titles under 75 chars describing only what is visible in the photos\"],\n\
           \"description\": \"Accurate item description with • bullets based on visible brand, material, color, condition. No ** or #tags.\",\n\
           \"tags\": [\"20 relevant lowercase search keywords\"],\n\
           \"suggested_price\": \"digits only USD estimate\"\n\
         }}"
    );
    let (raw, _, used_model) = crate::ai_router::route_ai_vision_files(
        db,
        "You inspect product photos for Marketplace sellers. Return strictly JSON and describe only visible details cleanly.",
        &prompt,
        image_paths,
    )
    .await?;

    let parsed = extract_json_value(&raw)
        .ok_or_else(|| "Vision model returned an unreadable response.".to_string())?;
    let titles: Vec<String> = parsed["titles"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(clean_title))
        .filter(|s| !s.is_empty())
        .collect();
    let title = titles.first().cloned().unwrap_or_else(|| "Featured Local Item".into());
    let description = clean_marketplace_copy(parsed["description"].as_str().unwrap_or(""));
    let tags: Vec<String> = parsed["tags"]
        .as_array()
        .cloned()
        .unwrap_or_default()
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().trim_start_matches('#').to_ascii_lowercase()))
        .filter(|s| s.len() >= 2)
        .take(20)
        .collect();
    let category = parsed["category"]
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(hint_category)
        .to_string();
    let condition = parsed["condition"]
        .as_str()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or("Like New")
        .to_string();
    let suggested_price = parse_suggested_price(&parsed["suggested_price"], "50");

    Ok(GeneratedListingPackage {
        ok: true,
        used_model,
        latency_ms: t0.elapsed().as_millis() as u64,
        category,
        condition,
        title,
        titles,
        description,
        tags,
        locations: Vec::new(),
        suggested_price,
    })
}

/// Zero-API-key routed social comments generator.
pub async fn generate_engagement_comments_routed(
    db: &omniseller_core::db::Database,
    topic: &str,
    tone: &str,
    count: usize,
) -> Result<(Vec<String>, String), String> {
    let n = count.clamp(2, 20);
    let safe_topic = if topic.trim().is_empty() { "marketplace listing" } else { topic.trim() };
    let prompt = format!(
        "Write {n} distinct, short, natural buyer/viewer Facebook comments for '{safe_topic}' (tone: {tone}).\n\
         Return a JSON object: {{\"comments\": [\"...\"]}}"
    );
    let routed = crate::ai_router::route_ai_request(
        db,
        &prompt,
        Some("Return strict JSON array under key comments."),
        None,
        None,
        None,
    )
    .await?;
    let parsed = extract_json_value(&routed.text)
        .ok_or_else(|| "Model returned non-JSON comment list.".to_string())?;
    let arr = parsed["comments"]
        .as_array()
        .or_else(|| parsed.as_array())
        .cloned()
        .unwrap_or_default();
    let list: Vec<String> = arr
        .into_iter()
        .filter_map(|v| v.as_str().map(|s| s.trim().to_string()))
        .filter(|s| !s.is_empty())
        .take(n)
        .collect();
    if list.is_empty() {
        return Err("AI returned empty comments.".to_string());
    }
    Ok((list, routed.used_model))
}

/// Generates photorealistic product images using Pollinations Flux (free), Google Imagen 3, or OpenAI DALL-E 3.
pub async fn generate_product_images(
    provider: &str,
    api_key: &str,
    prompt: &str,
    engine: &str,
    count: usize,
) -> Result<Vec<String>, String> {
    let clean_prompt = prompt.trim();
    if clean_prompt.is_empty() {
        return Err("Provide an image prompt or product description.".to_string());
    }
    let out_dir = user_data_dir().join("ai_generated_photos");
    fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
    let n = count.clamp(1, 4);
    let eng = engine.trim().to_ascii_lowercase();
    let ts = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_millis())
        .unwrap_or(0);

    let full_prompt = format!(
        "{clean_prompt}. High resolution photorealistic commercial Facebook Marketplace product photo, crisp focus, natural lighting, clean modern staging, no watermarks."
    );
    let mut paths = Vec::new();

    if eng.contains("dall") || (eng == "auto" && provider.eq_ignore_ascii_case("openai")) {
        if api_key.trim().is_empty() {
            return Err("OpenAI API key is required for DALL-E 3 image generation.".to_string());
        }
        let mut set: JoinSet<Result<(usize, String), String>> = JoinSet::new();
        for i in 0..n {
            let key_owned = api_key.trim().to_string();
            let p = full_prompt.chars().take(3800).collect::<String>();
            let out_clone = out_dir.clone();
            set.spawn(async move {
                let resp = shared_http_client()
                    .post("https://api.openai.com/v1/images/generations")
                    .timeout(Duration::from_secs(45))
                    .bearer_auth(&key_owned)
                    .json(&json!({
                        "model": "dall-e-3",
                        "prompt": p,
                        "n": 1,
                        "size": "1024x1024",
                        "response_format": "b64_json"
                    }))
                    .send()
                    .await
                    .map_err(|e| e.to_string())?;
                let status = resp.status();
                let val: Value = resp.json().await.map_err(|e| e.to_string())?;
                if let Some(err) = val["error"]["message"].as_str() {
                    return Err(format!("DALL-E 3 error: {err}"));
                }
                if !status.is_success() {
                    return Err(format!("DALL-E 3 HTTP {}", status.as_u16()));
                }
                let b64 = val["data"][0]["b64_json"]
                    .as_str()
                    .ok_or_else(|| "DALL-E 3 returned empty image payload.".to_string())?;
                let bytes = B64.decode(b64).map_err(|e| e.to_string())?;
                let file = out_clone.join(format!("dalle_{ts}_{i}.png"));
                fs::write(&file, bytes).map_err(|e| e.to_string())?;
                Ok((i, file.display().to_string()))
            });
        }
        let mut ordered = Vec::new();
        while let Some(joined) = set.join_next().await {
            ordered.push(joined.map_err(|e| e.to_string())??);
        }
        ordered.sort_by_key(|(idx, _)| *idx);
        return Ok(ordered.into_iter().map(|(_, p)| p).collect());
    }

    if eng.contains("imagen") || (eng == "auto" && !api_key.trim().is_empty()) {
        let ep = if eng.contains("fast") {
            "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-fast-generate-001:predict"
        } else {
            "https://generativelanguage.googleapis.com/v1beta/models/imagen-3.0-generate-002:predict"
        };
        let resp = shared_http_client()
            .post(ep)
            .timeout(Duration::from_secs(45))
            .header("x-goog-api-key", api_key.trim())
            .json(&json!({
                "instances": [{"prompt": full_prompt.chars().take(1000).collect::<String>()}],
                "parameters": {
                    "sampleCount": n,
                    "aspectRatio": "1:1",
                    "outputOptions": {"mimeType": "image/png"}
                }
            }))
            .send()
            .await
            .map_err(|e| e.to_string())?;
        let status = resp.status();
        let val: Value = resp.json().await.map_err(|e| e.to_string())?;
        if status.is_success() {
            if let Some(preds) = val["predictions"].as_array() {
                for (i, pred) in preds.iter().enumerate() {
                    if let Some(b64) = pred["bytesBase64Encoded"].as_str() {
                        if let Ok(bytes) = B64.decode(b64) {
                            let file = out_dir.join(format!("imagen_{ts}_{i}.png"));
                            if fs::write(&file, bytes).is_ok() {
                                paths.push(file.display().to_string());
                            }
                        }
                    }
                }
            }
        }
        if !paths.is_empty() {
            return Ok(paths);
        }
        if eng.contains("imagen") {
            let msg = val["error"]["message"]
                .as_str()
                .unwrap_or("Imagen generation unavailable on this API key.");
            return Err(msg.to_string());
        }
    }

    // Free Pollinations Flux fallback (or explicit `nanobanana` engine selection) in parallel
    let mut set: JoinSet<Result<(usize, String), String>> = JoinSet::new();
    for i in 0..n {
        let seed: u32 = rand::rng().random_range(10_000..999_999);
        let encoded = urlencoding::encode(&full_prompt.chars().take(420).collect::<String>()).into_owned();
        let url = format!("https://image.pollinations.ai/prompt/{encoded}?width=1024&height=1024&nologo=true&seed={seed}&model=flux");
        let out_clone = out_dir.clone();
        set.spawn(async move {
            let resp = shared_http_client()
                .get(&url)
                .timeout(Duration::from_secs(45))
                .header("User-Agent", "OmniSeller-Rust/2.0")
                .send()
                .await
                .map_err(|e| format!("Flux image request failed: {e}"))?;
            let status = resp.status();
            if !status.is_success() {
                return Err(format!("Flux image returned HTTP {}", status.as_u16()));
            }
            let ctype = resp
                .headers()
                .get(reqwest::header::CONTENT_TYPE)
                .and_then(|v| v.to_str().ok())
                .unwrap_or("")
                .to_ascii_lowercase();
            if !ctype.starts_with("image/") {
                return Err(format!("Flux returned non-image content type: {ctype}"));
            }
            let bytes = resp.bytes().await.map_err(|e| e.to_string())?;
            if bytes.len() <= 2000 {
                return Err("Flux returned an unexpectedly small payload.".to_string());
            }
            let ext = if ctype.contains("jpeg") || ctype.contains("jpg") { "jpg" } else { "png" };
            let file = out_clone.join(format!("flux_{ts}_{i}.{ext}"));
            fs::write(&file, &bytes).map_err(|e| e.to_string())?;
            Ok((i, file.display().to_string()))
        });
    }
    let mut ordered = Vec::new();
    let mut last_err = String::new();
    while let Some(joined) = set.join_next().await {
        match joined {
            Ok(Ok(item)) => ordered.push(item),
            Ok(Err(e)) => last_err = e,
            Err(e) => last_err = e.to_string(),
        }
    }
    ordered.sort_by_key(|(idx, _)| *idx);
    paths = ordered.into_iter().map(|(_, p)| p).collect();
    if paths.is_empty() {
        return Err(if last_err.is_empty() {
            "No product images could be generated.".to_string()
        } else {
            last_err
        });
    }
    Ok(paths)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn migrates_retired_gemini_38_and_legacy_models() {
        let (m, old) = resolve_canonical_model("gemini", "gemini-3.8-flash");
        assert_eq!(m, "gemini-flash-latest");
        assert_eq!(old.as_deref(), Some("gemini-3.8-flash"));

        let (m2, old2) = resolve_canonical_model("gemini", "models/gemini-2.5-pro");
        assert_eq!(m2, "gemini-pro-latest");
        assert_eq!(old2.as_deref(), Some("gemini-2.5-pro"));

        let (m3, old3) = resolve_canonical_model("gemini", "gemini-3-flash-preview");
        assert_eq!(m3, "gemini-3-flash-preview");
        assert!(old3.is_none());
    }

    #[test]
    fn cleans_markdown_and_parses_fenced_json() {
        let raw = "Sure here you go:\n```json\n{\"title\": \"Oak Table\", \"price\": \"120\"}\n```";
        let parsed = extract_json_value(raw).unwrap();
        assert_eq!(parsed["title"], "Oak Table");

        let copy = clean_marketplace_copy("## Great Sofa\n**Mint condition**\n- Pet free\n#sofa #dallas\nTags: sofa, couch");
        assert!(!copy.contains("**"));
        assert!(!copy.contains('#'));
        assert!(copy.contains("• Pet free"));

        assert_eq!(parse_suggested_price(&json!(149), "50"), "149");
        assert_eq!(parse_suggested_price(&json!("$299.50"), "50"), "299.50");
    }
}
