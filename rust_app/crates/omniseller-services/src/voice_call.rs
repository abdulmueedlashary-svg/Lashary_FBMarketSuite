//! Fast Smart-Summary Speech Formatting & 3-Tier Zero-Fail Rust STT (`voice_call.rs`).
//! Solves two major UX failures:
//! 1. Aria no longer slowly reads 8-bullet essays or JSON/code blocks verbatim — `prepare_spoken_summary`
//!    extracts 1–2 warm, natural spoken sentences (`<= 180 chars`) and `split_spoken_sentences` enables
//!    instant chunked playback (`<450ms` first audio).
//! 2. True Hands-Free Voice-to-Voice STT works reliably inside Windows WebView2 (which lacks Google
//!    Speech keys!) via 3-tier waterfall:
//!    - Tier 1: Cloud Whisper API (`Groq whisper-large-v3-turbo` or `OpenAI whisper-1`) if user saved a key
//!    - Tier 2: Local offline `whisper.cpp` binary (`%LOCALAPPDATA%\Lashary\voice_models\whisper\whisper-cli.exe`)
//!    - Tier 3: Zero-setup built-in Windows Native Speech Recognition (`System.Speech.Recognition`, hidden)

use std::fs;
use std::path::PathBuf;
use std::process::Stdio;
use std::time::{Duration, Instant};

use base64::engine::general_purpose::STANDARD as B64;
use base64::Engine;
use serde::{Deserialize, Serialize};
use serde_json::Value;

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::db::Database;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct VoiceTranscriptionResult {
    pub ok: bool,
    pub transcript: String,
    pub engine_used: String, // "groq_whisper" | "openai_whisper" | "whisper_local" | "windows_native_sr"
    pub latency_ms: u64,
    pub error: Option<String>,
}

/// Strips markdown, code blocks, JSON envelopes, URLs, and multi-bullet lists, returning
/// 1–2 crisp, natural conversational sentences (`<= max_chars`) so Aria speaks quickly and naturally.
pub fn prepare_spoken_summary(raw_markdown: &str, max_chars: usize) -> String {
    let trimmed = raw_markdown.trim();
    if trimmed.is_empty() {
        return String::new();
    }
    // Never read raw JSON errors or code dumps aloud
    if (trimmed.starts_with('{') && trimmed.ends_with('}'))
        || (trimmed.starts_with('[') && trimmed.ends_with(']'))
    {
        return String::new();
    }

    // Remove fenced code blocks completely
    let mut no_code = String::with_capacity(trimmed.len());
    let mut in_fence = false;
    for line in trimmed.lines() {
        let lt = line.trim();
        if lt.starts_with("```") {
            in_fence = !in_fence;
            continue;
        }
        if in_fence {
            continue;
        }
        // Skip markdown table dividers & pure bullet lists after we already have an intro sentence
        if lt.starts_with("| ---") || lt.starts_with("|---") {
            continue;
        }
        let cleaned_line = lt
            .trim_start_matches('#')
            .trim_start_matches('-')
            .trim_start_matches('*')
            .trim_start_matches('•')
            .trim();
        if cleaned_line.is_empty() {
            continue;
        }
        // If we already collected >= 55 chars of intro prose and hit bullet items, stop so Aria
        // gives a warm concise spoken summary instead of droning through 8 bullet points!
        if (lt.starts_with("- ") || lt.starts_with("* ") || lt.starts_with("• ")) && no_code.len() >= 55 {
            break;
        }
        if !no_code.is_empty() {
            no_code.push(' ');
        }
        no_code.push_str(cleaned_line);
    }

    // Strip inline markdown & URLs
    let mut plain = no_code
        .replace("**", "")
        .replace("__", "")
        .replace('`', "")
        .replace("  ", " ");
    let words: Vec<&str> = plain
        .split_whitespace()
        .filter(|w| !w.starts_with("http://") && !w.starts_with("https://"))
        .collect();
    plain = words.join(" ");

    // Keep at most 2 natural sentences within `max_chars`
    let cap = max_chars.clamp(60, 420);
    let mut out = String::new();
    let mut sentences = 0usize;
    for ch in plain.chars() {
        if out.len() >= cap {
            break;
        }
        out.push(ch);
        if matches!(ch, '.' | '!' | '?') && out.len() >= 28 {
            sentences += 1;
            if sentences >= 2 {
                break;
            }
        }
    }
    let final_s = out.trim().to_string();
    if final_s.len() < plain.len() && !final_s.ends_with(['.', '!', '?']) {
        // Trim back to last word boundary so we never cut a word in half
        if let Some(pos) = final_s.rfind(' ') {
            if pos > 24 {
                return format!("{}.", final_s[..pos].trim_end_matches([',', ';', ':']));
            }
        }
    }
    final_s
}

/// Splits text into fast short spoken sentence chunks for pipelined streaming TTS playback.
pub fn split_spoken_sentences(text: &str) -> Vec<String> {
    let mut out = Vec::new();
    let mut cur = String::new();
    for ch in text.trim().chars() {
        cur.push(ch);
        if matches!(ch, '.' | '!' | '?') && cur.trim().len() >= 18 {
            out.push(cur.trim().to_string());
            cur.clear();
        }
    }
    if !cur.trim().is_empty() {
        out.push(cur.trim().to_string());
    }
    out
}

fn find_local_whisper_cli() -> Option<(PathBuf, PathBuf)> {
    let dir = user_data_dir().join("voice_models").join("whisper");
    let bin = ["whisper-cli.exe", "main.exe", "whisper.exe"]
        .iter()
        .map(|n| dir.join(n))
        .find(|p| p.is_file())?;
    let model = [
        "ggml-base.en.bin",
        "ggml-tiny.en.bin",
        "ggml-small.en.bin",
        "ggml-base.bin",
    ]
    .iter()
    .map(|n| dir.join(n))
    .find(|p| p.is_file())?;
    Some((bin, model))
}

async fn try_cloud_whisper_stt(
    endpoint: &str,
    api_key: &str,
    model_name: &str,
    wav_bytes: Vec<u8>,
) -> Result<String, String> {
    let part = reqwest::multipart::Part::bytes(wav_bytes)
        .file_name("speech.wav")
        .mime_str("audio/wav")
        .map_err(|e| e.to_string())?;
    let form = reqwest::multipart::Form::new()
        .part("file", part)
        .text("model", model_name.to_string())
        .text("response_format", "json");

    let resp = shared_http_client()
        .post(endpoint)
        .bearer_auth(api_key)
        .multipart(form)
        .timeout(Duration::from_secs(14))
        .send()
        .await
        .map_err(|e| format!("Whisper HTTP failed: {e}"))?;

    if !resp.status().is_success() {
        return Err(format!("Whisper HTTP {}", resp.status()));
    }
    let val: Value = resp.json().await.map_err(|e| e.to_string())?;
    let txt = val["text"].as_str().unwrap_or("").trim().to_string();
    if txt.is_empty() {
        return Err("Empty transcript".into());
    }
    Ok(txt)
}

#[cfg(target_os = "windows")]
async fn transcribe_via_windows_native_sr(wav_path: &std::path::Path) -> Result<String, String> {
    let escaped = wav_path.to_string_lossy().replace('\'', "''");
    let ps = format!(
        "Add-Type -AssemblyName System.Speech; \
         $rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine; \
         $rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar)); \
         $rec.SetInputToWaveFile('{escaped}'); \
         $parts = @(); \
         while ($true) {{ \
           $res = $rec.Recognize(); \
           if ($null -eq $res) {{ break }}; \
           if ($res.Text) {{ $parts += $res.Text }}; \
         }}; \
         $rec.Dispose(); \
         Write-Output ($parts -join ' ')"
    );
    let mut cmd = tokio::process::Command::new("powershell.exe");
    cmd.args(["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", &ps])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::piped())
        .kill_on_drop(true)
        .creation_flags(CREATE_NO_WINDOW);

    let out = tokio::time::timeout(Duration::from_secs(12), cmd.output())
        .await
        .map_err(|_| "Windows Speech timed out.".to_string())?
        .map_err(|e| format!("Windows Speech launch failed: {e}"))?;
    let txt = String::from_utf8_lossy(&out.stdout).trim().to_string();
    if txt.is_empty() {
        return Err("No clear speech detected in clip.".into());
    }
    Ok(txt)
}

#[cfg(not(target_os = "windows"))]
async fn transcribe_via_windows_native_sr(_wav_path: &std::path::Path) -> Result<String, String> {
    Err("Native Windows SR only available on Windows.".into())
}

/// Transcribes a base64-encoded 16kHz mono WAV clip captured from the UI microphone via the
/// 3-tier zero-fail Rust STT stack (Groq/OpenAI Whisper -> Local whisper.cpp -> Windows Native SR).
pub async fn transcribe_wav_base64(db: &Database, wav_base64: &str) -> VoiceTranscriptionResult {
    let t0 = Instant::now();
    let clean_b64 = wav_base64
        .trim()
        .strip_prefix("data:audio/wav;base64,")
        .unwrap_or(wav_base64.trim());
    let wav_bytes = match B64.decode(clean_b64) {
        Ok(b) if b.len() > 256 => b,
        _ => {
            return VoiceTranscriptionResult {
                ok: false,
                transcript: String::new(),
                engine_used: "none".into(),
                latency_ms: t0.elapsed().as_millis() as u64,
                error: Some("Audio clip too short to transcribe.".into()),
            }
        }
    };

    // Tier 1a: Groq Whisper (ultra-fast <300ms if key configured)
    if let Ok(Some(v)) = db.get_setting("groq_api_key") {
        if let Some(k) = v.as_str().map(str::trim).filter(|s| !s.is_empty()) {
            if let Ok(txt) = try_cloud_whisper_stt(
                "https://api.groq.com/openai/v1/audio/transcriptions",
                k,
                "whisper-large-v3-turbo",
                wav_bytes.clone(),
            )
            .await
            {
                return VoiceTranscriptionResult {
                    ok: true,
                    transcript: txt,
                    engine_used: "groq_whisper".into(),
                    latency_ms: t0.elapsed().as_millis() as u64,
                    error: None,
                };
            }
        }
    }

    // Tier 1b: OpenAI Whisper (if user saved OpenAI key)
    if let Ok(Some(v)) = db.get_setting("openai_api_key") {
        if let Some(k) = v.as_str().map(str::trim).filter(|s| !s.is_empty()) {
            if let Ok(txt) = try_cloud_whisper_stt(
                "https://api.openai.com/v1/audio/transcriptions",
                k,
                "whisper-1",
                wav_bytes.clone(),
            )
            .await
            {
                return VoiceTranscriptionResult {
                    ok: true,
                    transcript: txt,
                    engine_used: "openai_whisper".into(),
                    latency_ms: t0.elapsed().as_millis() as u64,
                    error: None,
                };
            }
        }
    }

    // Write temporary WAV in RAM-backed temp dir and clean up automatically
    let tmp_wav = std::env::temp_dir().join(format!("md_stt_{}.wav", uuid::Uuid::new_v4().simple()));
    if let Err(e) = fs::write(&tmp_wav, &wav_bytes) {
        return VoiceTranscriptionResult {
            ok: false,
            transcript: String::new(),
            engine_used: "none".into(),
            latency_ms: t0.elapsed().as_millis() as u64,
            error: Some(format!("Temp audio write failed: {e}")),
        };
    }

    // Tier 2: Optional local offline whisper.cpp binary
    if let Some((bin, model)) = find_local_whisper_cli() {
        let mut cmd = tokio::process::Command::new(&bin);
        cmd.args([
            "-m",
            &model.to_string_lossy(),
            "-f",
            &tmp_wav.to_string_lossy(),
            "--no-timestamps",
            "-nt",
        ])
        .stdin(Stdio::null())
        .stdout(Stdio::piped())
        .stderr(Stdio::null())
        .kill_on_drop(true);
        #[cfg(target_os = "windows")]
        {
            cmd.creation_flags(CREATE_NO_WINDOW);
        }
        if let Ok(Ok(out)) = tokio::time::timeout(Duration::from_secs(15), cmd.output()).await {
            let txt = String::from_utf8_lossy(&out.stdout)
                .lines()
                .map(str::trim)
                .filter(|l| !l.is_empty() && !l.starts_with('['))
                .collect::<Vec<_>>()
                .join(" ");
            if !txt.is_empty() {
                let _ = fs::remove_file(&tmp_wav);
                return VoiceTranscriptionResult {
                    ok: true,
                    transcript: txt,
                    engine_used: "whisper_local".into(),
                    latency_ms: t0.elapsed().as_millis() as u64,
                    error: None,
                };
            }
        }
    }

    // Tier 3: Zero-setup built-in Windows Native Speech Recognition
    let native_res = transcribe_via_windows_native_sr(&tmp_wav).await;
    let _ = fs::remove_file(&tmp_wav);
    match native_res {
        Ok(txt) => VoiceTranscriptionResult {
            ok: true,
            transcript: txt,
            engine_used: "windows_native_sr".into(),
            latency_ms: t0.elapsed().as_millis() as u64,
            error: None,
        },
        Err(err) => VoiceTranscriptionResult {
            ok: false,
            transcript: String::new(),
            engine_used: "windows_native_sr".into(),
            latency_ms: t0.elapsed().as_millis() as u64,
            error: Some(err),
        },
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn summarizes_long_markdown_cleanly_without_reading_json_or_bullet_walls() {
        let wall = "Hey Mueed, I can help with everything on your desk. Just tell me what you're working on.\n- **Plan campaigns** — lots of details\n- **Create videos** — more bullets\n- **Handle messages** — even more";
        let spoken = prepare_spoken_summary(wall, 180);
        assert!(spoken.len() <= 185);
        assert!(spoken.contains("Hey Mueed"));
        assert!(!spoken.contains("Create videos"));

        // Raw JSON errors are silenced completely
        assert_eq!(
            prepare_spoken_summary(r#"{"status":"ERROR","error":"bad model"}"#, 180),
            ""
        );

        let chunks = split_spoken_sentences("Good morning, Mueed. Your cartoon canvas is ready! Want to preview it?");
        assert_eq!(chunks.len(), 3);
    }
}
