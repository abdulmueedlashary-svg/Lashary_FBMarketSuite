use std::f64::consts::PI;
use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};
use std::sync::OnceLock;

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use omniseller_core::constants::user_data_dir;
use omniseller_core::security::validate_local_path;

static FFMPEG_CACHE: OnceLock<Option<PathBuf>> = OnceLock::new();

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AIVideoRecord {
    pub id: String,
    pub title: String,
    pub niche_or_category: String,
    pub prompt: String,
    pub script: String,
    pub duration_seconds: u32,
    pub video_path: String,
    pub status: String,
}

pub fn detect_ffmpeg() -> Option<PathBuf> {
    FFMPEG_CACHE
        .get_or_init(|| {
            if let Ok(path_env) = std::env::var("PATH") {
                for dir in std::env::split_paths(&path_env) {
                    let cand = dir.join(if cfg!(windows) { "ffmpeg.exe" } else { "ffmpeg" });
                    if cand.is_file() {
                        return Some(cand);
                    }
                }
            }
            if let Ok(exe) = std::env::current_exe() {
                if let Some(p) = exe.parent() {
                    let cand = p.join("ffmpeg.exe");
                    if cand.is_file() {
                        return Some(cand);
                    }
                }
            }
            if let Ok(local) = std::env::var("LOCALAPPDATA") {
                let base = PathBuf::from(local).join("Programs").join("Python");
                if base.is_dir() {
                    for entry in walkdir::WalkDir::new(base).max_depth(5).into_iter().filter_map(Result::ok) {
                        let name = entry.file_name().to_string_lossy();
                        if entry.file_type().is_file() && name.starts_with("ffmpeg-win") && name.ends_with(".exe") {
                            return Some(entry.path().to_path_buf());
                        }
                    }
                }
            }
            None
        })
        .clone()
}

pub fn load_video_library() -> Vec<AIVideoRecord> {
    let idx = user_data_dir().join("ai_videos").join("index.json");
    let Ok(raw) = fs::read_to_string(idx) else { return Vec::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return Vec::new() };
    val.get("videos")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| serde_json::from_value::<AIVideoRecord>(x.clone()).ok())
                .collect()
        })
        .unwrap_or_default()
}

/// Generates a 44.1 kHz mono PCM-16 WAV containing the exact 190ms cut transition sweep
/// (`620 Hz -> 194.4 Hz`, squared sine-bell x exponential decay, amplitude 5300).
pub fn write_sound_effects_wav(dest: &Path, duration_secs: u32, cuts: &[f64]) -> Result<(), String> {
    let rate = 44100usize;
    let total_samples = (duration_secs.max(1) as usize) * rate;
    let mut samples = vec![0i16; total_samples];
    let burst_len = (rate as f64 * 0.19) as usize;

    for &cut_t in cuts {
        let start = (cut_t.max(0.0) * rate as f64) as usize;
        if start >= total_samples {
            continue;
        }
        let len = (total_samples - start).min(burst_len);
        for tick in 0..len {
            let t = tick as f64 / rate as f64;
            let env = (PI * t / 0.19).sin().powi(2) * (-12.0 * t).exp();
            let tone = (2.0 * PI * (620.0 * t - 1120.0 * t * t)).sin();
            let val = samples[start + tick] as i32 + (tone * env * 5300.0) as i32;
            samples[start + tick] = val.clamp(i16::MIN as i32, i16::MAX as i32) as i16;
        }
    }

    let data_bytes = (samples.len() * 2) as u32;
    let mut wav = Vec::with_capacity(44 + data_bytes as usize);
    wav.extend_from_slice(b"RIFF");
    wav.extend_from_slice(&(36 + data_bytes).to_le_bytes());
    wav.extend_from_slice(b"WAVEfmt ");
    wav.extend_from_slice(&16u32.to_le_bytes());
    wav.extend_from_slice(&1u16.to_le_bytes()); // PCM
    wav.extend_from_slice(&1u16.to_le_bytes()); // mono
    wav.extend_from_slice(&(rate as u32).to_le_bytes());
    wav.extend_from_slice(&((rate as u32) * 2).to_le_bytes());
    wav.extend_from_slice(&2u16.to_le_bytes());
    wav.extend_from_slice(&16u16.to_le_bytes());
    wav.extend_from_slice(b"data");
    wav.extend_from_slice(&data_bytes.to_le_bytes());
    for s in samples {
        wav.extend_from_slice(&s.to_le_bytes());
    }
    fs::write(dest, wav).map_err(|e| e.to_string())
}

#[cfg(windows)]
fn run_hidden_tts(text: &str, dest_wav: Option<&Path>) -> bool {
    use std::os::windows::process::CommandExt;

    let script = if dest_wav.is_some() {
        "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile($env:OMNI_TTS_OUT); $s.Speak($env:OMNI_TTS_TEXT); $s.Dispose();"
    } else {
        "Add-Type -AssemblyName System.Speech; $s=New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.Speak($env:OMNI_TTS_TEXT); $s.Dispose();"
    };

    let mut cmd = Command::new("powershell");
    cmd.args(["-NoProfile", "-NonInteractive", "-WindowStyle", "Hidden", "-Command", script])
        .env("OMNI_TTS_TEXT", text)
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::null())
        .creation_flags(0x0800_0000);
    if let Some(wav) = dest_wav {
        cmd.env("OMNI_TTS_OUT", wav.as_os_str());
    }
    cmd.status().map(|s| s.success()).unwrap_or(false)
}

fn synthesize_narration_wav(script: &str, dest: &Path) -> bool {
    let clean = script.trim();
    if clean.is_empty() {
        return false;
    }
    #[cfg(windows)]
    {
        let ok = run_hidden_tts(clean, Some(dest));
        ok && dest.is_file() && fs::metadata(dest).map(|m| m.len() > 256).unwrap_or(false)
    }
    #[cfg(not(windows))]
    {
        let _ = (clean, dest);
        false
    }
}

pub fn render_slideshow_video(
    title: &str,
    niche: &str,
    script: &str,
    image_path: &str,
    duration_seconds: u32,
) -> Result<AIVideoRecord, String> {
    let ffmpeg = detect_ffmpeg().ok_or_else(|| {
        "FFmpeg (ffmpeg.exe) was not found on PATH, beside OmniSeller.exe, or in imageio_ffmpeg.".to_string()
    })?;
    let src_img = validate_local_path(
        image_path,
        "Video cover image",
        Some(&[".jpg", ".jpeg", ".png", ".webp"]),
        true,
    )?;

    let out_dir = user_data_dir().join("ai_videos");
    fs::create_dir_all(&out_dir).map_err(|e| e.to_string())?;
    let id = format!("vid_{}", &Uuid::new_v4().simple().to_string()[..10]);
    let dest = out_dir.join(format!("{id}.mp4"));
    let sfx_wav = out_dir.join(format!("{id}_sfx.wav"));
    let voice_wav = out_dir.join(format!("{id}_voice.wav"));
    let dur = duration_seconds.clamp(3, 60);

    let _ = write_sound_effects_wav(&sfx_wav, dur, &[0.0, (dur as f64) / 2.0]);
    let has_voice = synthesize_narration_wav(script, &voice_wav);

    let mut args = vec![
        "-nostdin".to_string(),
        "-hide_banner".to_string(),
        "-loglevel".to_string(),
        "error".to_string(),
        "-y".to_string(),
        "-loop".to_string(),
        "1".to_string(),
        "-i".to_string(),
        src_img.to_string_lossy().to_string(),
    ];

    if has_voice && sfx_wav.is_file() {
        args.extend([
            "-i".into(),
            voice_wav.to_string_lossy().to_string(),
            "-i".into(),
            sfx_wav.to_string_lossy().to_string(),
            "-filter_complex".into(),
            "[1:a]apad[voice];[voice][2:a]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]".into(),
            "-map".into(),
            "0:v".into(),
            "-map".into(),
            "[a]".into(),
        ]);
    } else if sfx_wav.is_file() {
        args.extend([
            "-i".into(),
            sfx_wav.to_string_lossy().to_string(),
            "-map".into(),
            "0:v".into(),
            "-map".into(),
            "1:a".into(),
        ]);
    }

    args.extend([
        "-t".into(),
        dur.to_string(),
        "-vf".into(),
        "scale=1080:1920:force_original_aspect_ratio=decrease,pad=1080:1920:(ow-iw)/2:(oh-ih)/2,format=yuv420p".into(),
        "-c:v".into(),
        "libx264".into(),
        "-preset".into(),
        "veryfast".into(),
        "-crf".into(),
        "22".into(),
        "-c:a".into(),
        "aac".into(),
        "-b:a".into(),
        "160k".into(),
        "-movflags".into(),
        "+faststart".into(),
        dest.to_string_lossy().to_string(),
    ]);

    let mut cmd = Command::new(&ffmpeg);
    cmd.args(&args).stdin(Stdio::null());
    #[cfg(windows)]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(0x0800_0000);
    }
    let output = cmd.output().map_err(|e| format!("Failed spawning ffmpeg: {e}"))?;

    let _ = fs::remove_file(&sfx_wav);
    let _ = fs::remove_file(&voice_wav);

    if !output.status.success() {
        let stderr = String::from_utf8_lossy(&output.stderr);
        return Err(format!(
            "FFmpeg exited with code {:?}: {}",
            output.status.code(),
            stderr.trim()
        ));
    }

    let rec = AIVideoRecord {
        id,
        title: title.trim().to_string(),
        niche_or_category: niche.trim().to_string(),
        prompt: String::new(),
        script: script.trim().to_string(),
        duration_seconds: dur,
        video_path: dest.display().to_string(),
        status: "ready".into(),
    };
    let mut all = load_video_library();
    all.insert(0, rec.clone());
    let idx_path = out_dir.join("index.json");
    let tmp = out_dir.join(format!("index.{}.tmp", Uuid::new_v4().simple()));
    fs::write(&tmp, serde_json::to_string_pretty(&json!({ "videos": all })).map_err(|e| e.to_string())?)
        .map_err(|e| e.to_string())?;
    fs::rename(&tmp, &idx_path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        e.to_string()
    })?;
    Ok(rec)
}

/// Speaks a short completion or alert message via native Windows System.Speech without blocking UI.
pub fn speak_voice_alert(text: &str) {
    let clean: String = text.trim().chars().take(400).collect();
    if clean.is_empty() {
        return;
    }
    #[cfg(windows)]
    {
        std::thread::spawn(move || {
            let _ = run_hidden_tts(&clean, None);
        });
    }
    #[cfg(not(windows))]
    let _ = clean;
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_pcm16_sfx_wav_header_and_samples() {
        let p = std::env::temp_dir().join(format!("sfx_{}.wav", uuid::Uuid::new_v4().simple()));
        write_sound_effects_wav(&p, 2, &[0.0, 1.0]).unwrap();
        let bytes = fs::read(&p).unwrap();
        assert_eq!(&bytes[0..4], b"RIFF");
        assert_eq!(&bytes[8..12], b"WAVE");
        assert_eq!(bytes.len(), 44 + 2 * 44100 * 2);
        let _ = fs::remove_file(&p);
    }
}
