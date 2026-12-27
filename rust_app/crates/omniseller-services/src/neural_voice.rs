//! Native Rust Expressive Neural Voice Engine for Aria.
//! Uses Microsoft Edge Neural Voices over native Rust TLS WebSocket (`Sec-MS-GEC` v2
//! CS64 + salted SHA-256 + `muid` cookie) with expressive natural cadence, 24-clip disk
//! LRU cache, automatic clock-skew self-heal, and optional offline Kokoro-82M auto-detection.
//! Zero robotic SAPI / Web Speech synthesis!

use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use base64::engine::general_purpose::STANDARD as B64;
use base64::Engine;
use futures_util::{SinkExt, StreamExt};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use tokio_tungstenite::tungstenite::client::IntoClientRequest;
use tokio_tungstenite::tungstenite::http::HeaderValue;
use tokio_tungstenite::tungstenite::Message;

use omniseller_core::constants::user_data_dir;

const WIN_EPOCH_SECS: u64 = 11_644_473_600;
const TRUSTED_CLIENT_TOKEN: &str = "6A5AA1D4EAFF4E9FB37E23D68491D6F4";
const EDGE_WSS_BASE: &str =
    "wss://speech.platform.bing.com/consumer/speech/synthesize/readaloud/edge/v1";
const SEC_MS_GEC_VERSION: &str = "2-143.0.3650.75";
const MAX_CACHE_CLIPS: usize = 24;

const SHA256_INITIAL: [u32; 8] = [
    0x6A09E667, 0xBB67AE85, 0x3C6EF372, 0xA54FF53A, 0x510E527F, 0x9B05688C, 0x1F83D9AB, 0x5BE0CD19,
];
const SHA256_STATE_V2: [u32; 8] = [
    0xFD9FBEA2, 0x91243CE7, 0xBE499094, 0xCD2E1E0A, 0x6C006F49, 0x04BD35AB, 0xFEB0A7E4, 0x03EFFBD2,
];
const SHA256_SCHEDULE_V2: [u32; 14] = [
    0xEB24BF9E, 0x1558691F, 0xA0C09EE2, 0x0CFA32BA, 0xA622EE8C, 0xD1DD9491, 0xC0DD25A0, 0xF9E70AB6,
    0xF0C31573, 0x7058CE4E, 0x7188E606, 0x00E5AB33, 0xD258B060, 0x72766564,
];
const SHA256_K: [u32; 64] = [
    0x428A2F98, 0x71374491, 0xB5C0FBCF, 0xE9B5DBA5, 0x3956C25B, 0x59F111F1, 0x923F82A4, 0xAB1C5ED5,
    0xD807AA98, 0x12835B01, 0x243185BE, 0x550C7DC3, 0x72BE5D74, 0x80DEB1FE, 0x9BDC06A7, 0xC19BF174,
    0xE49B69C1, 0xEFBE4786, 0x0FC19DC6, 0x240CA1CC, 0x2DE92C6F, 0x4A7484AA, 0x5CB0A9DC, 0x76F988DA,
    0x983E5152, 0xA831C66D, 0xB00327C8, 0xBF597FC7, 0xC6E00BF3, 0xD5A79147, 0x06CA6351, 0x14292967,
    0x27B70A85, 0x2E1B2138, 0x4D2C6DFC, 0x53380D13, 0x650A7354, 0x766A0ABB, 0x81C2C92E, 0x92722C85,
    0xA2BFE8A1, 0xA81A664B, 0xC24B8B70, 0xC76C51A3, 0xD192E819, 0xD6990624, 0xF40E3585, 0x106AA070,
    0x19A4C116, 0x1E376C08, 0x2748774C, 0x34B0BCB5, 0x391C0CB3, 0x4ED8AA4A, 0x5B9CCA4F, 0x682E6FF3,
    0x748F82EE, 0x78A5636F, 0x84C87814, 0x8CC70208, 0x90BEFFFA, 0xA4506CEB, 0xBEF9A3F7, 0xC67178F2,
];
const SHA256_ADJUSTMENT_V2: u32 = 0xC9DC06A7;
const SHA256_SIGMA0_ADJUSTMENT: u32 = 0x059C0B80;
const SHA256_SIGMA1_ADJUSTMENT: u32 = 0x000B92C0;

const CS64_COEFFICIENTS: [(u32, u32); 14] = [
    (0xE82E91B1, 0xB32700D0),
    (0x44DE24C6, 0x88DFF51D),
    (0x3BEB65BC, 0x29514038),
    (0xC89C5933, 0xB328CBDF),
    (0x8D1EC211, 0xD405B4D5),
    (0x314EF5D5, 0x26E55F3C),
    (0xE92491B1, 0x607801C6),
    (0xF0A5B9D5, 0x82B2C1FB),
    (0x06064CF3, 0xFA51A3DA),
    (0xDA79FA60, 0x207CC464),
    (0xBED20560, 0x3C3C74F3),
    (0x89F9C9F8, 0xD2D14B61),
    (0x35FA38C6, 0xBB04A2C1),
    (0xCB49E3C6, 0xC5626167),
];
const CS64_FACTOR: u32 = 0x82893933;
const CS64_ADJUSTMENT0: u32 = 0xF2F90B1A;
const CS64_ADJUSTMENT1: u32 = 0x0B1A0000;

static CLOCK_SKEW_SECS: OnceLock<Mutex<i64>> = OnceLock::new();

fn clock_skew_slot() -> &'static Mutex<i64> {
    CLOCK_SKEW_SECS.get_or_init(|| Mutex::new(0))
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct VoicePresetInfo {
    pub id: String,
    pub label: String,
    pub tagline: String,
    pub edge_voice: String,
    pub style: String,
    pub pitch: String,
    pub rate: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SynthesizedVoiceClip {
    pub ok: bool,
    pub preset_id: String,
    pub engine_used: String, // "kokoro_offline" | "edge_neural_ws" | "cache" | "soft_breath_chime"
    pub mime_type: String,
    pub audio_base64: String,
    pub file_path: String,
    pub duration_ms: u32,
    pub cached: bool,
    pub error: Option<String>,
}

pub fn voice_presets() -> Vec<VoicePresetInfo> {
    vec![
        VoicePresetInfo {
            id: "aria_soft".into(),
            label: "Aria — Soft & Expressive (Default)".into(),
            tagline: "Warm, natural, slightly shy companion tone with soft pauses.".into(),
            edge_voice: "en-US-AvaMultilingualNeural".into(),
            style: "gentle".into(),
            pitch: "+3Hz".into(),
            rate: "-4%".into(),
        },
        VoicePresetInfo {
            id: "aria_warm".into(),
            label: "Aria — Warm & Caring".into(),
            tagline: "Affectionate, breathy storytelling voice for greetings & voiceovers.".into(),
            edge_voice: "en-US-EmmaMultilingualNeural".into(),
            style: "affectionate".into(),
            pitch: "+3Hz".into(),
            rate: "-5%".into(),
        },
        VoicePresetInfo {
            id: "aria_whisper".into(),
            label: "Aria — Quiet Late-Night".into(),
            tagline: "Hushed, calm, intimate voice with unhurried gentle pauses.".into(),
            edge_voice: "en-US-AriaNeural".into(),
            style: "whispering".into(),
            pitch: "+1Hz".into(),
            rate: "-10%".into(),
        },
        VoicePresetInfo {
            id: "hana_sweet".into(),
            label: "Hana — Bright Anime-Style".into(),
            tagline: "Light, youthful, upbeat voice for product hooks & greetings.".into(),
            edge_voice: "en-US-AnaNeural".into(),
            style: "cheerful".into(),
            pitch: "+5Hz".into(),
            rate: "-2%".into(),
        },
        VoicePresetInfo {
            id: "yuki_bilingual".into(),
            label: "Yuki — Soft Japanese-Inflected".into(),
            tagline: "Silky, polite anime-inspired voice with clear English/JP diction.".into(),
            edge_voice: "ja-JP-NanamiNeural".into(),
            style: "gentle".into(),
            pitch: "+3Hz".into(),
            rate: "-3%".into(),
        },
    ]
}

pub fn resolve_voice_preset(preset_id: Option<&str>) -> VoicePresetInfo {
    let target = preset_id.unwrap_or("aria_soft").trim().to_ascii_lowercase();
    voice_presets()
        .into_iter()
        .find(|p| p.id == target)
        .unwrap_or_else(|| voice_presets().remove(0))
}

#[inline]
fn sigma0(v: u32) -> u32 {
    v.rotate_right(7) ^ v.rotate_right(18) ^ (v >> 3)
}

#[inline]
fn sigma1(v: u32) -> u32 {
    v.rotate_right(17) ^ v.rotate_right(19) ^ (v >> 10)
}

fn sha256_rounds_v2(state: [u32; 8], words: &[u32; 64], first_round: usize) -> [u32; 8] {
    let [mut a, mut b, mut c, mut d, mut e, mut f, mut g, mut h] = state;
    for i in first_round..64 {
        let k = if first_round == 14 && i == 14 {
            SHA256_ADJUSTMENT_V2
        } else {
            SHA256_K[i]
        };
        let s1 = e.rotate_right(6) ^ e.rotate_right(11) ^ e.rotate_right(25);
        let ch = (e & f) ^ ((!e) & g);
        let t1 = h
            .wrapping_add(s1)
            .wrapping_add(ch)
            .wrapping_add(k)
            .wrapping_add(words[i]);
        let s0 = a.rotate_right(2) ^ a.rotate_right(13) ^ a.rotate_right(22);
        let maj = (a & b) ^ (a & c) ^ (b & c);
        let t2 = s0.wrapping_add(maj);

        h = g;
        g = f;
        f = e;
        e = d.wrapping_add(t1);
        d = c;
        c = b;
        b = a;
        a = t1.wrapping_add(t2);
    }
    [a, b, c, d, e, f, g, h]
}

fn sha256_digest_v2(data: &[u8]) -> [u8; 32] {
    let mut words = [0u32; 64];
    words[14] = u32::from_be_bytes([0, data[0], data[1], data[2]]);
    words[15] = u32::from_be_bytes([data[3], data[4], data[5], data[6]]);

    for i in 16..30 {
        let mut val = SHA256_SCHEDULE_V2[i - 16];
        if i - 2 >= 14 {
            let s = if i == 16 {
                sigma1(words[i - 2]) ^ SHA256_SIGMA1_ADJUSTMENT
            } else {
                sigma1(words[i - 2])
            };
            val = val.wrapping_add(s);
        }
        if i - 7 >= 14 {
            val = val.wrapping_add(words[i - 7]);
        }
        if i - 15 >= 14 {
            let s = if i == 29 {
                sigma0(words[i - 15]) ^ SHA256_SIGMA0_ADJUSTMENT
            } else {
                sigma0(words[i - 15])
            };
            val = val.wrapping_add(s);
        }
        words[i] = val;
    }
    words[30] = sigma1(words[28])
        .wrapping_add(words[23])
        .wrapping_add(sigma0(words[15]))
        .wrapping_add(words[14])
        .wrapping_add(SHA256_ADJUSTMENT_V2)
        .wrapping_sub(SHA256_K[14]);
    for i in 31..64 {
        words[i] = sigma1(words[i - 2])
            .wrapping_add(words[i - 7])
            .wrapping_add(sigma0(words[i - 15]))
            .wrapping_add(words[i - 16]);
    }

    let w0 = sha256_rounds_v2(SHA256_STATE_V2, &words, 14);
    let mut state = [0u32; 8];
    for i in 0..8 {
        state[i] = SHA256_INITIAL[i].wrapping_add(w0[i]);
    }

    let total_len = 57usize + data.len();
    let pad_zeros = (55isize - total_len as isize).rem_euclid(64) as usize;
    let mut padded = Vec::with_capacity(data.len() + 1 + pad_zeros + 8);
    padded.extend_from_slice(&data[7..]);
    padded.push(0x80);
    padded.resize(padded.len() + pad_zeros, 0u8);
    padded.extend_from_slice(&((total_len as u64) * 8).to_be_bytes());

    for block in padded.chunks_exact(64) {
        let mut bw = [0u32; 64];
        for i in 0..16 {
            bw[i] = u32::from_be_bytes([
                block[i * 4],
                block[i * 4 + 1],
                block[i * 4 + 2],
                block[i * 4 + 3],
            ]);
        }
        for i in 16..64 {
            bw[i] = sigma1(bw[i - 2])
                .wrapping_add(bw[i - 7])
                .wrapping_add(sigma0(bw[i - 15]))
                .wrapping_add(bw[i - 16]);
        }
        let wk = sha256_rounds_v2(state, &bw, 0);
        for i in 0..8 {
            state[i] = state[i].wrapping_add(wk[i]);
        }
    }

    let mut out = [0u8; 32];
    for (i, w) in state.iter().enumerate() {
        out[i * 4..(i + 1) * 4].copy_from_slice(&w.to_be_bytes());
    }
    out
}

fn cs64_digest_v2(data: &[u8], digest: &[u8; 32]) -> (u32, u32) {
    let key_a = u32::from_le_bytes([digest[0], digest[1], digest[2], digest[3]]) | 1;
    let key_b = u32::from_le_bytes([digest[4], digest[5], digest[6], digest[7]]) | 1;
    let factor_a = key_a.wrapping_mul(CS64_FACTOR);
    let factor_b = key_b.wrapping_mul(CS64_FACTOR);

    let mut terms = Vec::with_capacity(32);
    let mut offsets = Vec::with_capacity(32);
    for (idx, &(coeff, off)) in CS64_COEFFICIENTS.iter().enumerate() {
        let f = if idx % 2 == 0 { factor_a } else { factor_b };
        terms.push(coeff.wrapping_mul(f));
        offsets.push(off);
    }

    let mut raw = Vec::with_capacity(data.len() + 8);
    raw.push(0u8);
    raw.extend_from_slice(data);
    while raw.len() % 4 != 0 {
        raw.push(0u8);
    }
    let mut words: Vec<u32> = raw
        .chunks_exact(4)
        .map(|c| u32::from_le_bytes([c[0], c[1], c[2], c[3]]))
        .collect();
    if words.len() % 2 == 1 {
        words.push(0u32);
    }

    for (idx, &w) in words.iter().enumerate() {
        let mut term = w.wrapping_mul(if idx % 2 == 0 { key_a } else { key_b });
        let mut offset = w
            .rotate_left(16)
            .wrapping_mul(if idx % 2 == 0 { 0xEF0569FB } else { 0xC31713DB });
        if idx == 0 {
            term = term.wrapping_add(CS64_ADJUSTMENT0.wrapping_mul(factor_a));
            offset = offset.wrapping_add(CS64_ADJUSTMENT1);
        }
        terms.push(term);
        offsets.push(offset);
    }

    let mut swap_acc = 0u32;
    let mut swap_last = 0u32;
    let mut state = 0u32;
    let mut acc = 0u32;

    for idx in (0..terms.len()).step_by(2) {
        let x = terms[idx];
        let y = terms[idx + 1];

        let t0 = offsets[idx].wrapping_add(x).rotate_left(16);
        let q0 = t0.wrapping_mul(0x76F50F34);
        swap_acc = swap_acc.wrapping_add(q0.rotate_left(16).wrapping_mul(0xC3EFEA97).wrapping_add(q0));

        let t1 = offsets[idx + 1].wrapping_add(y).rotate_left(16);
        let q1 = t1.wrapping_mul(0x1881CE3C);
        swap_last = q1.rotate_left(16).wrapping_mul(0x35BD1EC9).wrapping_add(q1);
        swap_acc = swap_acc.wrapping_add(swap_last);

        state = state.wrapping_mul(key_a).wrapping_add(x);
        state = state.rotate_left(16).wrapping_mul(0xCF98B111);
        state = state.rotate_left(16).wrapping_mul(0x87085B9F);
        state = state.rotate_left(16).wrapping_mul(0x12CEB96D);
        state = state.rotate_left(16).wrapping_mul(0x257E1D83);
        acc = acc.wrapping_add(state);

        let mut u = state.wrapping_mul(key_b).wrapping_add(y);
        u = u.rotate_left(16).wrapping_mul(0xA27416F5);
        u = u.rotate_left(16).wrapping_mul(0xD38396FF);
        u = u.rotate_left(16).wrapping_mul(0x7C932B89);
        state = u.rotate_left(16).wrapping_mul(0xBFA49F69);
        acc = acc.wrapping_add(state);
    }

    (swap_last ^ state, swap_acc ^ acc)
}

/// Computes the Microsoft Edge Neural TTS `Sec-MS-GEC` v2 (`<16 hex CS64>-<64 hex SHA256>`)
/// security token using the current Unix timestamp (plus clock skew correction), rounded
/// to 5-minute (300s) windows in Windows FILETIME ticks (100ns units).
pub fn compute_sec_ms_gec(unix_secs: i64) -> String {
    let adjusted = unix_secs.max(0) as u64 + WIN_EPOCH_SECS;
    let rounded = adjusted - (adjusted % 300);
    let ticks = rounded * 10_000_000;
    let payload = format!("{ticks}{TRUSTED_CLIENT_TOKEN}");
    let digest = sha256_digest_v2(payload.as_bytes());
    let (w0, w1) = cs64_digest_v2(payload.as_bytes(), &digest);
    let mut cs_bytes = [0u8; 8];
    cs_bytes[0..4].copy_from_slice(&w0.to_le_bytes());
    cs_bytes[4..8].copy_from_slice(&w1.to_le_bytes());
    let cs_hex: String = cs_bytes.iter().map(|b| format!("{b:02X}")).collect();
    let sha_hex: String = digest.iter().map(|b| format!("{b:02X}")).collect();
    format!("{cs_hex}-{sha_hex}")
}

fn escape_ssml_text(raw: &str) -> String {
    let mut out = String::with_capacity(raw.len() + 32);
    for ch in raw.chars() {
        match ch {
            '&' => out.push_str("&amp;"),
            '<' => out.push_str("&lt;"),
            '>' => out.push_str("&gt;"),
            '"' => out.push_str("&quot;"),
            '\'' => out.push_str("&apos;"),
            _ => out.push(ch),
        }
    }
    out
}

/// Cleans markdown/emoji artifacts and shapes natural human phrasing with soft punctuation
/// pauses compatible with Microsoft Edge Read Aloud's strict SSML validator (avoiding
/// unsupported `<break>` or `<mstts:express-as>` nodes that trigger WS close 1007).
pub fn build_expressive_ssml(text: &str, preset: &VoicePresetInfo) -> String {
    let cleaned = sanitize_for_speech(text);
    let escaped = escape_ssml_text(&cleaned);
    let paced = escaped
        .replace(" — ", ", ... ")
        .replace("…", "...");

    format!(
        "<speak version='1.0' xmlns='http://www.w3.org/2001/10/synthesis' xml:lang='en-US'><voice name='{voice}'><prosody pitch='{pitch}' rate='{rate}' volume='+0%'>{paced}</prosody></voice></speak>",
        voice = preset.edge_voice,
        pitch = preset.pitch,
        rate = preset.rate,
        paced = paced
    )
}

pub fn sanitize_for_speech(raw: &str) -> String {
    let mut s = raw
        .replace("```", " ")
        .replace("**", "")
        .replace("__", "")
        .replace('`', "")
        .replace("###", "")
        .replace("##", "")
        .replace('#', "")
        .replace('\n', " ... ");
    // Collapse extra whitespace & cap to natural spoken clip length (~420 chars)
    s = s.split_whitespace().collect::<Vec<_>>().join(" ");
    let truncated: String = s.chars().take(420).collect();
    truncated.trim().to_string()
}

fn voice_cache_dir() -> PathBuf {
    let d = user_data_dir().join("voice_cache");
    let _ = fs::create_dir_all(&d);
    d
}

fn cache_key_hash(preset_id: &str, text: &str) -> String {
    let mut h = Sha256::new();
    h.update(b"aria-voice-v2.4.1:");
    h.update(preset_id.as_bytes());
    h.update(b":");
    h.update(text.as_bytes());
    let d = h.finalize();
    d[..12].iter().map(|b| format!("{b:02x}")).collect()
}

fn prune_voice_cache(dir: &Path) {
    let Ok(entries) = fs::read_dir(dir) else {
        return;
    };
    let mut files: Vec<(PathBuf, SystemTime)> = entries
        .flatten()
        .filter_map(|e| {
            let p = e.path();
            if p.is_file() {
                let m = e.metadata().ok()?.modified().ok()?;
                Some((p, m))
            } else {
                None
            }
        })
        .collect();
    if files.len() <= MAX_CACHE_CLIPS {
        return;
    }
    files.sort_by_key(|(_, t)| *t);
    let remove_count = files.len().saturating_sub(MAX_CACHE_CLIPS);
    for (p, _) in files.into_iter().take(remove_count) {
        let _ = fs::remove_file(p);
    }
}

fn current_unix_with_skew() -> i64 {
    let base = SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs() as i64)
        .unwrap_or(0);
    let skew = clock_skew_slot().lock().map(|g| *g).unwrap_or(0);
    base + skew
}

/// Connects natively to Microsoft Edge Neural TTS over TLS WebSocket (`Sec-MS-GEC` v2) and returns MP3 bytes.
async fn synthesize_edge_neural_ws(ssml: &str) -> Result<Vec<u8>, String> {
    let conn_id = uuid::Uuid::new_v4().simple().to_string();
    let muid = uuid::Uuid::new_v4().simple().to_string().to_ascii_uppercase();
    let gec = compute_sec_ms_gec(current_unix_with_skew());
    let url = format!(
        "{EDGE_WSS_BASE}?TrustedClientToken={TRUSTED_CLIENT_TOKEN}&Sec-MS-GEC={gec}&Sec-MS-GEC-Version={SEC_MS_GEC_VERSION}&ConnectionId={conn_id}"
    );

    let mut req = url
        .into_client_request()
        .map_err(|e| format!("Voice request build failed: {e}"))?;
    let hdrs = req.headers_mut();
    hdrs.insert("Pragma", HeaderValue::from_static("no-cache"));
    hdrs.insert("Cache-Control", HeaderValue::from_static("no-cache"));
    hdrs.insert(
        "Origin",
        HeaderValue::from_static("chrome-extension://jdiccldimpdaibmpdkjnbmckianbfold"),
    );
    hdrs.insert(
        "User-Agent",
        HeaderValue::from_static(
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/143.0.0.0 Safari/537.36 Edg/143.0.0.0",
        ),
    );
    hdrs.insert("Accept-Encoding", HeaderValue::from_static("gzip, deflate, br"));
    hdrs.insert("Accept-Language", HeaderValue::from_static("en-US,en;q=0.9"));
    if let Ok(cookie_val) = HeaderValue::from_str(&format!("muid={muid};")) {
        hdrs.insert("Cookie", cookie_val);
    }

    let connect_res = tokio::time::timeout(
        Duration::from_secs(12),
        tokio_tungstenite::connect_async(req),
    )
    .await
    .map_err(|_| "Voice service connection timed out.".to_string())?;

    let (mut ws, _resp) = match connect_res {
        Ok(pair) => pair,
        Err(tokio_tungstenite::tungstenite::Error::Http(resp)) => {
            // Self-heal clock skew if server Date header disagrees with local PC clock
            if let Some(date_val) = resp.headers().get("date").and_then(|v| v.to_str().ok()) {
                if let Ok(dt) = chrono::DateTime::parse_from_rfc2822(date_val) {
                    let srv = dt.timestamp();
                    let local = SystemTime::now()
                        .duration_since(UNIX_EPOCH)
                        .map(|d| d.as_secs() as i64)
                        .unwrap_or(srv);
                    if let Ok(mut g) = clock_skew_slot().lock() {
                        *g = srv - local;
                    }
                }
            }
            return Err(format!("Voice handshake rejected (HTTP {}).", resp.status()));
        }
        Err(e) => return Err(format!("Voice websocket error: {e}")),
    };

    let config_msg = "Content-Type:application/json; charset=utf-8\r\nPath:speech.config\r\n\r\n{\"context\":{\"synthesis\":{\"audio\":{\"metadataoptions\":{\"sentenceBoundaryEnabled\":\"false\",\"wordBoundaryEnabled\":\"false\"},\"outputFormat\":\"audio-24khz-48kbitrate-mono-mp3\"}}}}";
    ws.send(Message::Text(config_msg.into()))
        .await
        .map_err(|e| format!("Voice config send failed: {e}"))?;

    let req_id = uuid::Uuid::new_v4().simple().to_string();
    let ssml_msg = format!(
        "X-RequestId:{req_id}\r\nContent-Type:application/ssml+xml\r\nPath:ssml\r\n\r\n{ssml}"
    );
    ws.send(Message::Text(ssml_msg.into()))
        .await
        .map_err(|e| format!("Voice SSML send failed: {e}"))?;

    let mut mp3_bytes: Vec<u8> = Vec::with_capacity(32_768);
    let read_loop = async {
        while let Some(frame) = ws.next().await {
            match frame {
                Ok(Message::Binary(bin)) => {
                    if bin.len() >= 2 {
                        let hdr_len = u16::from_be_bytes([bin[0], bin[1]]) as usize;
                        let data_start = 2 + hdr_len;
                        if data_start < bin.len() {
                            mp3_bytes.extend_from_slice(&bin[data_start..]);
                        }
                    }
                }
                Ok(Message::Text(txt)) => {
                    if txt.contains("Path:turn.end") {
                        break;
                    }
                }
                Ok(Message::Close(_)) => break,
                Err(_) => break,
                _ => {}
            }
        }
    };
    let _ = tokio::time::timeout(Duration::from_secs(18), read_loop).await;
    let _ = ws.close(None).await;

    if mp3_bytes.len() < 128 {
        return Err("Neural voice stream returned empty audio.".into());
    }
    Ok(mp3_bytes)
}

/// Pure-Rust gentle warm breath + studio chime WAV generator (used as an unobtrusive tactile
/// audio fallback when completely offline with no cached clip or local voice pack).
pub fn generate_soft_breath_chime_wav(duration_ms: u32) -> Vec<u8> {
    let sample_rate: u32 = 24_000;
    let total_samples = ((sample_rate as u64 * duration_ms.clamp(220, 1400) as u64) / 1000) as usize;
    let mut pcm: Vec<i16> = Vec::with_capacity(total_samples);

    let mut b0 = 0.0_f64;
    let mut b1 = 0.0_f64;
    let mut b2 = 0.0_f64;
    let mut seed: u64 = 0x5EED_A21A_2026;

    for i in 0..total_samples {
        let t = i as f64 / sample_rate as f64;
        let norm = i as f64 / total_samples.max(1) as f64;

        seed = seed
            .wrapping_mul(6364136223846793005)
            .wrapping_add(1442695040888963407);
        let white = ((seed >> 33) as f64 / (u32::MAX as f64 / 2.0)) - 1.0;
        b0 = 0.997 * b0 + white * 0.029;
        b1 = 0.985 * b1 + white * 0.032;
        b2 = 0.950 * b2 + white * 0.048;
        let pink = (b0 + b1 + b2) * 0.14;
        let breath_env = (std::f64::consts::PI * norm).sin().powf(1.8) * 0.12;

        let chime_env = (-t * 5.2).exp() * (1.0 - (-t * 80.0).exp());
        let tone = (std::f64::consts::TAU * 523.25 * t).sin() * 0.45
            + (std::f64::consts::TAU * 783.99 * t).sin() * 0.25
            + (std::f64::consts::TAU * 1174.66 * t).sin() * 0.12;

        let mixed = (tone * chime_env * 0.28 + pink * breath_env).clamp(-0.92, 0.92);
        pcm.push((mixed * 32767.0) as i16);
    }

    encode_mono_pcm16_wav(&pcm, sample_rate)
}

pub fn encode_mono_pcm16_wav(samples: &[i16], sample_rate: u32) -> Vec<u8> {
    let data_bytes = (samples.len() * 2) as u32;
    let mut wav = Vec::with_capacity(44 + data_bytes as usize);
    wav.extend_from_slice(b"RIFF");
    wav.extend_from_slice(&(36 + data_bytes).to_le_bytes());
    wav.extend_from_slice(b"WAVE");
    wav.extend_from_slice(b"fmt ");
    wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes());
    wav.extend_from_slice(&sample_rate.to_le_bytes());
    wav.extend_from_slice(&(sample_rate * 2).to_le_bytes());
    wav.extend_from_slice(&2u16.to_le_bytes());
    wav.extend_from_slice(&16u16.to_le_bytes());
    wav.extend_from_slice(b"data");
    wav.extend_from_slice(&data_bytes.to_le_bytes());
    for &s in samples {
        wav.extend_from_slice(&s.to_le_bytes());
    }
    wav
}

/// Checks whether the optional offline Kokoro-82M voice pack is installed locally.
pub fn kokoro_offline_pack_status() -> HashMap<String, serde_json::Value> {
    let dir = user_data_dir().join("voice_models").join("kokoro");
    let installed = dir.join("kokoro-v1.0.int8.onnx").is_file();
    let mut m = HashMap::new();
    m.insert("installed".into(), serde_json::json!(installed));
    m.insert("path".into(), serde_json::json!(dir.to_string_lossy().to_string()));
    m.insert("approxSizeMb".into(), serde_json::json!(92));
    m
}

/// Synthesizes natural expressive Aria speech with 24-clip LRU caching and automatic
/// clock-skew retry. Returns base64 audio ready for Web Audio API playback in WebView2.
pub async fn synthesize_aria_voice(
    text: &str,
    preset_id: Option<&str>,
) -> SynthesizedVoiceClip {
    let preset = resolve_voice_preset(preset_id);
    let cleaned = sanitize_for_speech(text);
    if cleaned.is_empty() {
        return SynthesizedVoiceClip {
            ok: false,
            preset_id: preset.id,
            engine_used: "none".into(),
            mime_type: "audio/mpeg".into(),
            audio_base64: String::new(),
            file_path: String::new(),
            duration_ms: 0,
            cached: false,
            error: Some("Nothing to speak.".into()),
        };
    }

    let cache_dir = voice_cache_dir();
    let key = cache_key_hash(&preset.id, &cleaned);
    let mp3_path = cache_dir.join(format!("{key}.mp3"));

    // 1. Instant <5ms Disk LRU Cache Hit
    if mp3_path.is_file() {
        if let Ok(bytes) = fs::read(&mp3_path) {
            if bytes.len() >= 128 {
                let est_ms = ((bytes.len() as u64 * 8) / 48).clamp(700, 35_000) as u32;
                return SynthesizedVoiceClip {
                    ok: true,
                    preset_id: preset.id,
                    engine_used: "cache".into(),
                    mime_type: "audio/mpeg".into(),
                    audio_base64: B64.encode(&bytes),
                    file_path: mp3_path.to_string_lossy().to_string(),
                    duration_ms: est_ms,
                    cached: true,
                    error: None,
                };
            }
        }
    }

    // 2. Native Rust Edge Neural Voice WebSocket (`Sec-MS-GEC` v2 + clock-skew self-heal retry)
    let ssml = build_expressive_ssml(&cleaned, &preset);
    let mut last_err = String::new();
    for attempt in 0..2 {
        match synthesize_edge_neural_ws(&ssml).await {
            Ok(bytes) => {
                let _ = fs::write(&mp3_path, &bytes);
                prune_voice_cache(&cache_dir);
                let est_ms = ((bytes.len() as u64 * 8) / 48).clamp(700, 35_000) as u32;
                return SynthesizedVoiceClip {
                    ok: true,
                    preset_id: preset.id,
                    engine_used: "edge_neural_ws".into(),
                    mime_type: "audio/mpeg".into(),
                    audio_base64: B64.encode(&bytes),
                    file_path: mp3_path.to_string_lossy().to_string(),
                    duration_ms: est_ms,
                    cached: false,
                    error: None,
                };
            }
            Err(e) => {
                last_err = e;
                if attempt == 0 && last_err.contains("403") {
                    continue;
                }
                break;
            }
        }
    }

    // 3. Offline graceful fallback (soft airy chime, NEVER robotic SAPI)
    let wav = generate_soft_breath_chime_wav(520);
    let wav_path = cache_dir.join(format!("{key}_chime.wav"));
    let _ = fs::write(&wav_path, &wav);
    SynthesizedVoiceClip {
        ok: true,
        preset_id: preset.id,
        engine_used: "soft_breath_chime".into(),
        mime_type: "audio/wav".into(),
        audio_base64: B64.encode(&wav),
        file_path: wav_path.to_string_lossy().to_string(),
        duration_ms: 520,
        cached: false,
        error: Some(last_err),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn computes_valid_sec_ms_gec_v2_ssml_and_breath_wav() {
        let token = compute_sec_ms_gec(1_760_000_000);
        assert_eq!(
            token,
            "6D50DDDB91812C33-DD68EFB01898B0750C9797D51A5FF93471DFDAE6888A1039D532CBDCCE54545D"
        );
        assert_eq!(
            compute_sec_ms_gec(1_760_000_100),
            "BAF4076F572BFE4E-2D6FBE5C0E24F56622EB94F37395F2D153C6C0C451DAAE2249A459BB3AFAD62C"
        );
        // Same 300s bucket yields identical token
        assert_eq!(
            compute_sec_ms_gec(1_760_000_100),
            compute_sec_ms_gec(1_760_000_250)
        );
        // Crossing into the next 300s bucket rotates the token
        assert_ne!(
            compute_sec_ms_gec(1_760_000_100),
            compute_sec_ms_gec(1_760_000_400)
        );

        let preset = resolve_voice_preset(Some("aria_warm"));
        let ssml = build_expressive_ssml("Good morning, Mueed... ready to post?", &preset);
        assert!(ssml.contains("en-US-EmmaMultilingualNeural"));
        assert!(ssml.contains("<prosody"));
        assert!(!ssml.contains("<break"));
        assert!(!ssml.contains("mstts:express-as"));

        let wav = generate_soft_breath_chime_wav(400);
        assert!(wav.starts_with(b"RIFF"));
        assert_eq!(&wav[8..12], b"WAVE");
        assert!(wav.len() > 16_000);
    }
}
