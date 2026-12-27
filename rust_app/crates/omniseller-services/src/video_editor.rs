use std::fs;
use std::path::{Path, PathBuf};
use std::process::{Command, Stdio};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::user_data_dir;

#[cfg(target_os = "windows")]
const CREATE_NO_WINDOW: u32 = 0x0800_0000;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TimelineClip {
    pub id: String,
    pub name: String,
    pub track_type: String, // "video" | "audio" | "title"
    pub source_path: String,
    pub source_in: f64,
    pub source_out: f64,
    pub timeline_start: f64,
    pub speed: f64,
    pub volume: f32,
    pub fade_in: f64,
    pub fade_out: f64,
    pub transition_in: String, // "none" | "fade" | "dissolve" | "wipeleft" | "slideup"
    pub transition_dur: f64,
    pub brightness: f32, // -0.5..0.5
    pub contrast: f32,   // 0.5..1.8
    pub saturation: f32, // 0.0..2.0
    pub title_text: String,
    pub title_preset: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TimelineTrack {
    pub id: String,
    pub name: String,
    pub kind: String, // "video" | "audio" | "title"
    pub locked: bool,
    pub muted: bool,
    pub solo: bool,
    pub visible: bool,
    pub clips: Vec<TimelineClip>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct TimelineProjectSpec {
    pub id: String,
    pub title: String,
    pub width: u32,
    pub height: u32,
    pub fps: u32,
    pub format: String, // "mp4" | "webm" | "mov" | "wav"
    pub crf: u8,
    pub tracks: Vec<TimelineTrack>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct MediaValidationReport {
    pub ok: bool,
    pub path: String,
    pub exists: bool,
    pub size_bytes: u64,
    pub duration_secs: f64,
    pub width: u32,
    pub height: u32,
    pub fps: f32,
    pub has_video: bool,
    pub has_audio: bool,
    pub decode_errors: usize,
    pub summary: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct KineticTitlePreset {
    pub id: String,
    pub name: String,
    pub category: String,
    pub description: String,
    pub font_size: u32,
    pub y_expr: String,
}

pub fn kinetic_title_presets() -> Vec<KineticTitlePreset> {
    vec![
        KineticTitlePreset {
            id: "minimal_cinema".into(),
            name: "Minimal Cinematic Title".into(),
            category: "Cinema".into(),
            description: "Centered high-contrast editorial title with clean fade-in/out.".into(),
            font_size: 46,
            y_expr: "(h-text_h)/2".into(),
        },
        KineticTitlePreset {
            id: "doc_lower_third".into(),
            name: "Documentary Lower Third".into(),
            category: "Documentary".into(),
            description: "Left-aligned lower third caption with subtle dark plate.".into(),
            font_size: 28,
            y_expr: "h-110".into(),
        },
        KineticTitlePreset {
            id: "editorial_reveal".into(),
            name: "Editorial Masked Reveal".into(),
            category: "Editorial".into(),
            description: "Crisp top-third headline for essays and launches.".into(),
            font_size: 40,
            y_expr: "h*0.28".into(),
        },
        KineticTitlePreset {
            id: "subtitle_highlight".into(),
            name: "Subtitle Highlight".into(),
            category: "Captions".into(),
            description: "Legible bottom-centered dialogue subtitle.".into(),
            font_size: 26,
            y_expr: "h-76".into(),
        },
        KineticTitlePreset {
            id: "product_presentation".into(),
            name: "Product Presentation".into(),
            category: "Commercial".into(),
            description: "Clean keynote-style specification callout.".into(),
            font_size: 36,
            y_expr: "h*0.72".into(),
        },
        KineticTitlePreset {
            id: "opening_credits".into(),
            name: "Opening Title Card".into(),
            category: "Credits".into(),
            description: "Spaced uppercase feature title sequence.".into(),
            font_size: 52,
            y_expr: "(h-text_h)/2".into(),
        },
        KineticTitlePreset {
            id: "closing_credits".into(),
            name: "Closing Credits".into(),
            category: "Credits".into(),
            description: "End-card attribution block.".into(),
            font_size: 30,
            y_expr: "(h-text_h)/2".into(),
        },
    ]
}

/// Discovers a real FFmpeg binary across MarketDesk bin dir, system PATH, and installed `imageio_ffmpeg`.
pub fn detect_ffmpeg_universal() -> Option<PathBuf> {
    let mut candidates: Vec<PathBuf> = vec![
        user_data_dir().join("bin").join("ffmpeg.exe"),
        PathBuf::from(r"C:\ffmpeg\bin\ffmpeg.exe"),
    ];
    if let Ok(path_var) = std::env::var("PATH") {
        for dir in std::env::split_paths(&path_var) {
            let bin = dir.join(if cfg!(windows) { "ffmpeg.exe" } else { "ffmpeg" });
            if bin.is_file() {
                candidates.push(bin);
            }
        }
    }
    #[cfg(target_os = "windows")]
    {
        if let Ok(appdata) = std::env::var("APPDATA") {
            let py_root = PathBuf::from(&appdata).join("Python");
            if let Ok(vers) = fs::read_dir(&py_root) {
                for v in vers.flatten() {
                    let bin_dir = v.path().join("site-packages").join("imageio_ffmpeg").join("binaries");
                    if let Ok(files) = fs::read_dir(&bin_dir) {
                        for f in files.flatten() {
                            let name = f.file_name().to_string_lossy().to_ascii_lowercase();
                            if name.starts_with("ffmpeg") && name.ends_with(".exe") && f.path().is_file() {
                                candidates.push(f.path());
                            }
                        }
                    }
                }
            }
        }
    }
    candidates.into_iter().find(|p| p.is_file())
}

/// Non-destructively splits one clip at `split_timeline_sec` into two clips pointing to the same source file.
pub fn split_timeline_clip(clip: &TimelineClip, split_timeline_sec: f64) -> Result<(TimelineClip, TimelineClip), String> {
    let speed = clip.speed.clamp(0.25, 4.0);
    let dur_on_timeline = (clip.source_out - clip.source_in) / speed;
    let offset = split_timeline_sec - clip.timeline_start;
    if offset <= 0.05 || offset >= (dur_on_timeline - 0.05) {
        return Err("Split point must lie strictly inside the clip bounds.".into());
    }
    let split_source = clip.source_in + offset * speed;
    let mut left = clip.clone();
    left.source_out = split_source;
    let mut right = clip.clone();
    right.id = format!("clip_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]);
    right.source_in = split_source;
    right.timeline_start = split_timeline_sec;
    right.transition_in = "none".into();
    Ok((left, right))
}

/// Encodes a rendered PNG frame sequence (`frame_000001.png ..`) plus optional WAV/audio track into a real H.264/AAC MP4.
pub fn assemble_png_sequence_to_mp4(
    frames_dir: &Path,
    fps: u32,
    audio_path: Option<&Path>,
    output_mp4: &Path,
    crf: u8,
) -> Result<MediaValidationReport, String> {
    let ffmpeg = detect_ffmpeg_universal()
        .ok_or_else(|| "FFmpeg binary not found. Install FFmpeg via Settings -> Downloads or PATH.".to_string())?;
    if let Some(parent) = output_mp4.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Output dir create failed: {e}"))?;
    }
    let pattern = frames_dir.join("frame_%06d.png");
    let mut cmd = Command::new(&ffmpeg);
    cmd.args([
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-framerate",
        &fps.clamp(1, 120).to_string(),
        "-i",
        &pattern.to_string_lossy(),
    ]);
    if let Some(aud) = audio_path.filter(|p| p.is_file()) {
        cmd.args(["-i", &aud.to_string_lossy()]);
    }
    cmd.args([
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        &crf.clamp(14, 30).to_string(),
        "-preset",
        "medium",
        "-movflags",
        "+faststart",
    ]);
    if audio_path.is_some_and(|p| p.is_file()) {
        cmd.args(["-c:a", "aac", "-b:a", "192k", "-shortest"]);
    }
    cmd.arg(output_mp4);
    cmd.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    let out = cmd.output().map_err(|e| format!("FFmpeg spawn failed: {e}"))?;
    if !out.status.success() {
        let stderr = String::from_utf8_lossy(&out.stderr).trim().to_string();
        return Err(format!("FFmpeg encode failed ({}): {stderr}", out.status));
    }
    validate_media_file(output_mp4)
}

/// Compiles a multi-track non-destructive `TimelineProjectSpec` into a real FFmpeg `-filter_complex` DAG
/// and executes it, followed by strict decode validation (`validate_media_file`).
pub fn render_timeline_project(
    spec: &TimelineProjectSpec,
    output_path: &Path,
) -> Result<MediaValidationReport, String> {
    let ffmpeg = detect_ffmpeg_universal()
        .ok_or_else(|| "FFmpeg binary not found on system.".to_string())?;
    if let Some(parent) = output_path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Output dir create failed: {e}"))?;
    }

    let mut video_clips: Vec<&TimelineClip> = Vec::new();
    let mut audio_clips: Vec<&TimelineClip> = Vec::new();
    let mut title_clips: Vec<&TimelineClip> = Vec::new();
    let any_audio_solo = spec.tracks.iter().any(|t| t.kind == "audio" && t.solo);

    for tr in &spec.tracks {
        if tr.kind == "video" && tr.visible {
            for c in &tr.clips {
                if Path::new(&c.source_path).is_file() {
                    video_clips.push(c);
                }
            }
        } else if tr.kind == "audio" && !tr.muted && (!any_audio_solo || tr.solo) {
            for c in &tr.clips {
                if Path::new(&c.source_path).is_file() {
                    audio_clips.push(c);
                }
            }
        } else if tr.kind == "title" && tr.visible {
            for c in &tr.clips {
                if !c.title_text.trim().is_empty() {
                    title_clips.push(c);
                }
            }
        }
    }

    video_clips.sort_by(|a, b| a.timeline_start.partial_cmp(&b.timeline_start).unwrap_or(std::cmp::Ordering::Equal));
    audio_clips.sort_by(|a, b| a.timeline_start.partial_cmp(&b.timeline_start).unwrap_or(std::cmp::Ordering::Equal));

    if video_clips.is_empty() && audio_clips.is_empty() {
        return Err("Timeline has no readable source clips on visible/unmuted tracks.".into());
    }

    let w = spec.width.clamp(320, 3840);
    let h = spec.height.clamp(240, 2160);
    let fps = spec.fps.clamp(12, 60);

    let mut input_args: Vec<String> = Vec::new();
    let mut filter_parts: Vec<String> = Vec::new();
    let mut v_labels: Vec<(String, f64, String, f64)> = Vec::new();
    let mut a_labels: Vec<String> = Vec::new();
    let mut input_idx = 0usize;

    for vc in &video_clips {
        let ext = Path::new(&vc.source_path)
            .extension()
            .and_then(|s| s.to_str())
            .unwrap_or("")
            .to_ascii_lowercase();
        let dur = (vc.source_out - vc.source_in).max(0.25);
        let speed = vc.speed.clamp(0.25, 4.0);
        let out_dur = dur / speed;
        if matches!(ext.as_str(), "png" | "jpg" | "jpeg" | "webp" | "bmp") {
            input_args.extend(["-loop".into(), "1".into(), "-t".into(), format!("{out_dur:.3}"), "-i".into(), vc.source_path.clone()]);
        } else {
            input_args.extend(["-i".into(), vc.source_path.clone()]);
        }

        let lbl = format!("v{input_idx}");
        let br = vc.brightness.clamp(-0.5, 0.5);
        let ct = vc.contrast.clamp(0.5, 1.8);
        let st = vc.saturation.clamp(0.0, 2.0);
        let mut chain = if matches!(ext.as_str(), "png" | "jpg" | "jpeg" | "webp" | "bmp") {
            format!(
                "[{input_idx}:v]fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,eq=brightness={br:.2}:contrast={ct:.2}:saturation={st:.2}"
            )
        } else {
            format!(
                "[{input_idx}:v]trim=start={:.3}:end={:.3},setpts=(PTS-STARTPTS)/{speed:.3},fps={fps},scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,eq=brightness={br:.2}:contrast={ct:.2}:saturation={st:.2}",
                vc.source_in.max(0.0),
                vc.source_out.max(vc.source_in + 0.25)
            )
        };
        if vc.fade_in > 0.05 {
            chain.push_str(&format!(",fade=t=in:st=0:d={:.2}", vc.fade_in.min(out_dur * 0.45)));
        }
        if vc.fade_out > 0.05 {
            let fo_start = (out_dur - vc.fade_out).max(0.0);
            chain.push_str(&format!(",fade=t=out:st={fo_start:.2}:d={:.2}", vc.fade_out.min(out_dur * 0.45)));
        }
        chain.push_str(&format!(",format=yuv420p[{lbl}]"));
        filter_parts.push(chain);
        v_labels.push((lbl, out_dur, vc.transition_in.clone(), vc.transition_dur));
        input_idx += 1;
    }

    for ac in &audio_clips {
        input_args.extend(["-i".into(), ac.source_path.clone()]);
        let lbl = format!("a{input_idx}");
        let dur = (ac.source_out - ac.source_in).max(0.25);
        let vol = ac.volume.clamp(0.0, 2.0);
        let delay_ms = (ac.timeline_start.max(0.0) * 1000.0).round() as u64;
        let mut achain = format!(
            "[{input_idx}:a]atrim=start={:.3}:end={:.3},asetpts=PTS-STARTPTS,volume={vol:.2}",
            ac.source_in.max(0.0),
            ac.source_out.max(ac.source_in + 0.25)
        );
        if ac.fade_in > 0.05 {
            achain.push_str(&format!(",afade=t=in:st=0:d={:.2}", ac.fade_in.min(dur * 0.45)));
        }
        if ac.fade_out > 0.05 {
            let fo = (dur - ac.fade_out).max(0.0);
            achain.push_str(&format!(",afade=t=out:st={fo:.2}:d={:.2}", ac.fade_out.min(dur * 0.45)));
        }
        if delay_ms > 0 {
            achain.push_str(&format!(",adelay={delay_ms}|{delay_ms}"));
        }
        achain.push_str(&format!("[{lbl}]"));
        filter_parts.push(achain);
        a_labels.push(lbl);
        input_idx += 1;
    }

    // Compose video track (sequential concat or xfade cross-dissolve)
    let mut final_v_label: Option<String> = None;
    if v_labels.len() == 1 {
        final_v_label = Some(v_labels[0].0.clone());
    } else if v_labels.len() > 1 {
        let mut cur_lbl = v_labels[0].0.clone();
        let mut cur_dur = v_labels[0].1;
        for (i, (next_lbl, next_dur, trans, tdur)) in v_labels.iter().enumerate().skip(1) {
            let out_lbl = format!("vx{i}");
            let xfade_type = match trans.as_str() {
                "dissolve" | "fade" => Some("fade"),
                "wipeleft" => Some("wipeleft"),
                "slideup" => Some("slideup"),
                _ => None,
            };
            if let Some(xf) = xfade_type {
                let d = tdur.clamp(0.15, (cur_dur.min(*next_dur) * 0.45).max(0.15));
                let offset = (cur_dur - d).max(0.0);
                filter_parts.push(format!(
                    "[{cur_lbl}][{next_lbl}]xfade=transition={xf}:duration={d:.3}:offset={offset:.3}[{out_lbl}]"
                ));
                cur_dur = (cur_dur + next_dur - d).max(0.25);
            } else {
                filter_parts.push(format!("[{cur_lbl}][{next_lbl}]concat=n=2:v=1:a=0[{out_lbl}]"));
                cur_dur += next_dur;
            }
            cur_lbl = out_lbl;
        }
        final_v_label = Some(cur_lbl);
    }

    // Apply kinetic typography overlays via drawtext if title clips exist
    if let Some(mut v_in) = final_v_label.clone() {
        let presets = kinetic_title_presets();
        let win_font_opt = ["C:/Windows/Fonts/segoeuib.ttf", "C:/Windows/Fonts/segoeui.ttf", "C:/Windows/Fonts/arial.ttf"]
            .iter()
            .find(|p| Path::new(p).is_file())
            .map(|p| format!("fontfile='{}':", p.replace(':', "\\:")))
            .unwrap_or_default();
        for (ti, tc) in title_clips.iter().enumerate() {
            let preset = presets
                .iter()
                .find(|p| p.id == tc.title_preset)
                .unwrap_or(&presets[0]);
            let escaped = tc
                .title_text
                .replace('\\', "\\\\")
                .replace(':', "\\:")
                .replace('\'', "\\'")
                .replace('%', "\\%");
            let t0 = tc.timeline_start.max(0.0);
            let t1 = t0 + (tc.source_out - tc.source_in).max(1.0);
            let out_lbl = format!("vt{ti}");
            filter_parts.push(format!(
                "[{v_in}]drawtext={win_font_opt}text='{escaped}':fontcolor=white:fontsize={}:x=(w-text_w)/2:y={}:box=1:boxcolor=black@0.48:boxborderw=14:enable='between(t,{t0:.2},{t1:.2})'[{out_lbl}]",
                preset.font_size, preset.y_expr
            ));
            v_in = out_lbl;
        }
        final_v_label = Some(v_in);
    }

    // Mix audio tracks cleanly with amix + loudness normalization
    let final_a_label = if a_labels.len() == 1 {
        Some(a_labels[0].clone())
    } else if a_labels.len() > 1 {
        let joined: String = a_labels.iter().map(|l| format!("[{l}]")).collect();
        filter_parts.push(format!(
            "{joined}amix=inputs={}:duration=longest:normalize=0,alimiter=limit=0.95[outa]",
            a_labels.len()
        ));
        Some("outa".to_string())
    } else {
        None
    };

    let mut cmd = Command::new(&ffmpeg);
    cmd.args(["-y", "-hide_banner", "-loglevel", "error"]);
    for a in &input_args {
        cmd.arg(a);
    }
    cmd.args(["-filter_complex", &filter_parts.join(";")]);

    let fmt = spec.format.to_ascii_lowercase();
    if fmt == "wav" {
        if let Some(al) = final_a_label {
            cmd.args(["-map", &format!("[{al}]"), "-c:a", "pcm_s16le", "-ar", "44100"]);
        } else {
            return Err("No audio track available for WAV export.".into());
        }
    } else {
        if let Some(vl) = final_v_label {
            cmd.args(["-map", &format!("[{vl}]")]);
        }
        if let Some(al) = final_a_label {
            cmd.args(["-map", &format!("[{al}]")]);
        }
        if fmt == "webm" {
            cmd.args(["-c:v", "libvpx-vp9", "-crf", &spec.crf.clamp(18, 36).to_string(), "-b:v", "0", "-c:a", "libopus"]);
        } else {
            cmd.args([
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-crf",
                &spec.crf.clamp(14, 30).to_string(),
                "-preset",
                "medium",
                "-movflags",
                "+faststart",
                "-c:a",
                "aac",
                "-b:a",
                "192k",
            ]);
        }
    }
    cmd.arg(output_path);
    cmd.stdin(Stdio::null()).stdout(Stdio::piped()).stderr(Stdio::piped());
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        cmd.creation_flags(CREATE_NO_WINDOW);
    }

    let out = cmd.output().map_err(|e| format!("FFmpeg timeline export failed to start: {e}"))?;
    if !out.status.success() {
        let err = String::from_utf8_lossy(&out.stderr).trim().to_string();
        return Err(format!("FFmpeg timeline export failed ({}): {err}", out.status));
    }
    validate_media_file(output_path)
}

/// Generates a valid OpenTimelineIO (`.otio`) JSON interchange file for professional NLE compatibility.
pub fn export_opentimelineio_json(spec: &TimelineProjectSpec) -> Value {
    let fps = spec.fps.max(1) as f64;
    let otio_tracks: Vec<Value> = spec
        .tracks
        .iter()
        .map(|tr| {
            let kind = if tr.kind == "audio" { "Audio" } else { "Video" };
            let children: Vec<Value> = tr
                .clips
                .iter()
                .map(|c| {
                    let start_val = (c.source_in * fps).round();
                    let dur_val = ((c.source_out - c.source_in).max(0.1) * fps).round();
                    json!({
                        "OTIO_SCHEMA": "Clip.2",
                        "name": c.name,
                        "media_reference": {
                            "OTIO_SCHEMA": "ExternalReference.1",
                            "target_url": c.source_path,
                        },
                        "source_range": {
                            "OTIO_SCHEMA": "TimeRange.1",
                            "start_time": { "OTIO_SCHEMA": "RationalTime.1", "value": start_val, "rate": fps },
                            "duration": { "OTIO_SCHEMA": "RationalTime.1", "value": dur_val, "rate": fps }
                        }
                    })
                })
                .collect();
            json!({
                "OTIO_SCHEMA": "Track.1",
                "name": tr.name,
                "kind": kind,
                "children": children
            })
        })
        .collect();

    json!({
        "OTIO_SCHEMA": "Timeline.1",
        "name": spec.title,
        "global_start_time": { "OTIO_SCHEMA": "RationalTime.1", "value": 0.0, "rate": fps },
        "tracks": {
            "OTIO_SCHEMA": "Stack.1",
            "name": "tracks",
            "children": otio_tracks
        }
    })
}

/// Strictly validates any exported media file using FFmpeg metadata inspection + full decode pass (`-f null -`).
pub fn validate_media_file(path: &Path) -> Result<MediaValidationReport, String> {
    let path_str = path.to_string_lossy().to_string();
    if !path.is_file() {
        return Ok(MediaValidationReport {
            ok: false,
            path: path_str,
            exists: false,
            size_bytes: 0,
            duration_secs: 0.0,
            width: 0,
            height: 0,
            fps: 0.0,
            has_video: false,
            has_audio: false,
            decode_errors: 1,
            summary: "Output media file does not exist.".into(),
        });
    }
    let size_bytes = fs::metadata(path).map(|m| m.len()).unwrap_or(0);
    if size_bytes < 128 {
        return Ok(MediaValidationReport {
            ok: false,
            path: path_str,
            exists: true,
            size_bytes,
            duration_secs: 0.0,
            width: 0,
            height: 0,
            fps: 0.0,
            has_video: false,
            has_audio: false,
            decode_errors: 1,
            summary: format!("Output file too small ({size_bytes} bytes)."),
        });
    }

    let Some(ffmpeg) = detect_ffmpeg_universal() else {
        return Ok(MediaValidationReport {
            ok: size_bytes > 1024,
            path: path_str,
            exists: true,
            size_bytes,
            duration_secs: 0.0,
            width: 0,
            height: 0,
            fps: 0.0,
            has_video: false,
            has_audio: false,
            decode_errors: 0,
            summary: format!("File saved ({size_bytes} bytes); FFmpeg unavailable for stream decode check."),
        });
    };

    // 1. Inspect container metadata via `ffmpeg -hide_banner -i <file>`
    let mut probe_cmd = Command::new(&ffmpeg);
    probe_cmd
        .args(["-hide_banner", "-i", &path_str])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped());
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        probe_cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let probe_stderr = probe_cmd
        .output()
        .map(|o| String::from_utf8_lossy(&o.stderr).to_string())
        .unwrap_or_default();

    let mut duration_secs = 0.0_f64;
    let mut width = 0u32;
    let mut height = 0u32;
    let mut fps = 0.0_f32;
    let has_video = probe_stderr.contains("Video:");
    let has_audio = probe_stderr.contains("Audio:");

    if let Ok(re_dur) = regex::Regex::new(r"Duration:\s*(\d{2}):(\d{2}):(\d{2}\.\d+)") {
        if let Some(c) = re_dur.captures(&probe_stderr) {
            let h: f64 = c[1].parse().unwrap_or(0.0);
            let m: f64 = c[2].parse().unwrap_or(0.0);
            let s: f64 = c[3].parse().unwrap_or(0.0);
            duration_secs = h * 3600.0 + m * 60.0 + s;
        }
    }
    if let Ok(re_res) = regex::Regex::new(r"Video:.*?,\s*(\d{3,5})x(\d{3,5})\b") {
        if let Some(c) = re_res.captures(&probe_stderr) {
            width = c[1].parse().unwrap_or(0);
            height = c[2].parse().unwrap_or(0);
        }
    }
    if let Ok(re_fps) = regex::Regex::new(r"(\d+(?:\.\d+)?)\s*fps") {
        if let Some(c) = re_fps.captures(&probe_stderr) {
            fps = c[1].parse().unwrap_or(0.0);
        }
    }

    // 2. Full decode integrity verification (`ffmpeg -v error -i <file> -f null -`)
    let mut dec_cmd = Command::new(&ffmpeg);
    dec_cmd
        .args(["-v", "error", "-i", &path_str, "-f", "null", "-"])
        .stdin(Stdio::null())
        .stdout(Stdio::null())
        .stderr(Stdio::piped());
    #[cfg(target_os = "windows")]
    {
        use std::os::windows::process::CommandExt;
        dec_cmd.creation_flags(CREATE_NO_WINDOW);
    }
    let dec_out = dec_cmd.output().map_err(|e| format!("FFmpeg decode check failed: {e}"))?;
    let dec_err = String::from_utf8_lossy(&dec_out.stderr);
    let decode_errors = dec_err.lines().filter(|l| !l.trim().is_empty()).count();
    let ok = dec_out.status.success() && decode_errors == 0 && (has_video || has_audio) && duration_secs > 0.05;

    let summary = if ok {
        format!(
            "Verified playable media: {width}x{height} @ {fps:.1} fps, {duration_secs:.2}s, audio={}, {:.1} KB, 0 decode errors.",
            if has_audio { "yes" } else { "no" },
            size_bytes as f64 / 1024.0
        )
    } else {
        format!(
            "Media validation failed (decode_errors={decode_errors}, duration={duration_secs:.2}s, video={has_video}, audio={has_audio})."
        )
    };

    Ok(MediaValidationReport {
        ok,
        path: path_str,
        exists: true,
        size_bytes,
        duration_secs,
        width,
        height,
        fps,
        has_video,
        has_audio,
        decode_errors,
        summary,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn splits_clips_nondestructively_and_exports_valid_otio() {
        let clip = TimelineClip {
            id: "c1".into(),
            name: "Bridge Shot".into(),
            track_type: "video".into(),
            source_path: "bridge.mp4".into(),
            source_in: 0.0,
            source_out: 10.0,
            timeline_start: 0.0,
            speed: 1.0,
            volume: 1.0,
            fade_in: 0.5,
            fade_out: 0.5,
            transition_in: "fade".into(),
            transition_dur: 0.5,
            brightness: 0.0,
            contrast: 1.0,
            saturation: 1.0,
            title_text: String::new(),
            title_preset: String::new(),
        };
        let (l, r) = split_timeline_clip(&clip, 4.0).unwrap();
        assert!((l.source_out - 4.0).abs() < 0.001);
        assert!((r.source_in - 4.0).abs() < 0.001);
        assert!((r.timeline_start - 4.0).abs() < 0.001);

        let spec = TimelineProjectSpec {
            id: "tl1".into(),
            title: "Demo Edit".into(),
            width: 1280,
            height: 720,
            fps: 24,
            format: "mp4".into(),
            crf: 20,
            tracks: vec![TimelineTrack {
                id: "v1".into(),
                name: "Video 1".into(),
                kind: "video".into(),
                locked: false,
                muted: false,
                solo: false,
                visible: true,
                clips: vec![l, r],
            }],
        };
        let otio = export_opentimelineio_json(&spec);
        assert_eq!(otio["OTIO_SCHEMA"], "Timeline.1");
        assert_eq!(otio["tracks"]["children"][0]["children"].as_array().unwrap().len(), 2);
    }
}
