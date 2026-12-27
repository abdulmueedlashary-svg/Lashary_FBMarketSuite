//! Pure-Rust Multi-Track Royalty-Free Procedural Music Studio (`openfield_music.rs`).
//! Generates genuinely musical 24 kHz PCM16 WAV tracks purely in code (zero external downloads,
//! zero copyright claims, instant local playback & video audio mixing):
//! - Chord progressions (warm jazz 7ths, cinematic strings, pentatonic koto, synthwave arps)
//! - Melodic lead / pluck voices + sub bass + percussive kick/snare/hi-hat/taiko synthesis
//! - Clean soft-clipping master bus with smooth fade-in / fade-out

use std::f64::consts::TAU;
use std::fs;

use base64::engine::general_purpose::STANDARD as B64;
use base64::Engine;
use serde::{Deserialize, Serialize};

use omniseller_core::constants::user_data_dir;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioMusicTrackInfo {
    pub id: String,
    pub name: String,
    pub genre: String,
    pub bpm: u16,
    pub mood: String,
    pub accent_hex: String,
    pub description: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioMusicRenderResult {
    pub track_id: String,
    pub track_name: String,
    pub wav_path: String,
    pub data_url: String,
    pub duration_secs: f32,
    pub sample_rate: u32,
}

/// Curated 8-track royalty-free pure-code music catalog.
pub fn studio_music_catalog() -> Vec<StudioMusicTrackInfo> {
    vec![
        StudioMusicTrackInfo {
            id: "lofi_coffee".into(),
            name: "Midnight Lo-Fi Rhodes".into(),
            genre: "Lo-Fi Chill".into(),
            bpm: 82,
            mood: "Warm, cozy electric piano & soft groove".into(),
            accent_hex: "#E67E45".into(),
            description: "Jazz 7th Rhodes chords, mellow sub bass & brushed groove — ideal for cartoons, vlogs & story shorts.".into(),
        },
        StudioMusicTrackInfo {
            id: "cinema_epic".into(),
            name: "Imperial Horizon Score".into(),
            genre: "Cinematic".into(),
            bpm: 88,
            mood: "Sweeping orchestral strings & deep pulse".into(),
            accent_hex: "#F59E0B".into(),
            description: "Rich detuned D-minor string ensemble with low timpani swells for trailers & epic scenes.".into(),
        },
        StudioMusicTrackInfo {
            id: "anime_katana".into(),
            name: "Shinobi Moon Koto".into(),
            genre: "Anime Action".into(),
            bpm: 116,
            mood: "Japanese pentatonic pluck & taiko drive".into(),
            accent_hex: "#F43F5E".into(),
            description: "Hirajoshi pentatonic koto lead over resonant taiko drums — built for anime warriors & samurai cuts.".into(),
        },
        StudioMusicTrackInfo {
            id: "synthwave_drive".into(),
            name: "Neon Autobahn 1986".into(),
            genre: "Synthwave".into(),
            bpm: 112,
            mood: "Retro 16th arpeggio & analog bassline".into(),
            accent_hex: "#8B5CF6".into(),
            description: "Driving retro-futuristic arpeggio with punchy analog bass and crisp snare pulse.".into(),
        },
        StudioMusicTrackInfo {
            id: "apple_keynote".into(),
            name: "Minimal Glass Keynote".into(),
            genre: "Tech & Product".into(),
            bpm: 108,
            mood: "Crisp glass marimba & modern pulse".into(),
            accent_hex: "#10B981".into(),
            description: "Clean modern studio plucks and warm harmonic glow for SaaS demos, explainers & launches.".into(),
        },
        StudioMusicTrackInfo {
            id: "noir_rain".into(),
            name: "Velvet Rain Noir".into(),
            genre: "Film Noir".into(),
            bpm: 74,
            mood: "Moody minor keys & subtle rain texture".into(),
            accent_hex: "#64748B".into(),
            description: "Late-night Cm9 electric piano chords, muted upright bass & atmospheric rain sheen.".into(),
        },
        StudioMusicTrackInfo {
            id: "upbeat_commerce".into(),
            name: "Fresh Drop Groove".into(),
            genre: "Commercial".into(),
            bpm: 124,
            mood: "Energetic bassline & crisp chord stabs".into(),
            accent_hex: "#06B6D4".into(),
            description: "High-retention 124 BPM promo groove tailored for Reels, TikTok & product showcases.".into(),
        },
        StudioMusicTrackInfo {
            id: "ambient_horizon".into(),
            name: "Solstice Warm Pad".into(),
            genre: "Ambient".into(),
            bpm: 70,
            mood: "Airy harmonic clouds & gentle chimes".into(),
            accent_hex: "#14B8A6".into(),
            description: "Slowly evolving lush harmonic pad with delicate bell harmonics for documentary & calm edits.".into(),
        },
    ]
}

pub fn resolve_track_id(raw: &str) -> &'static str {
    match raw.trim().to_ascii_lowercase().as_str() {
        "lofi_coffee" | "lofi" | "cartoon" | "cozy" => "lofi_coffee",
        "cinema_epic" | "epic" | "cinematic" | "luxury_pad" | "trailer" => "cinema_epic",
        "anime_katana" | "anime" | "warrior" | "samurai" | "action" => "anime_katana",
        "synthwave_drive" | "synthwave" | "retro" | "cyberpunk" | "neon" => "synthwave_drive",
        "apple_keynote" | "minimal_pulse" | "keynote" | "tech" | "explainer" => "apple_keynote",
        "noir_rain" | "noir" | "dark" | "mystery" => "noir_rain",
        "upbeat_commerce" | "upbeat_drop" | "commerce" | "promo" | "upbeat" => "upbeat_commerce",
        "ambient_horizon" | "ambient" | "calm" | "documentary" => "ambient_horizon",
        _ => "lofi_coffee",
    }
}

#[inline]
fn midi_hz(note: f64) -> f64 {
    440.0 * 2.0_f64.powf((note - 69.0) / 12.0)
}

#[inline]
fn hash_noise(n: u32) -> f64 {
    let x = n.wrapping_mul(747796405).wrapping_add(2891336453);
    let y = ((x >> ((x >> 28).wrapping_add(4))) ^ x).wrapping_mul(277803737);
    let z = (y >> 22) ^ y;
    (z as f64 / u32::MAX as f64) * 2.0 - 1.0
}

#[inline]
fn soft_saw(phase: f64) -> f64 {
    // Band-limited 4-harmonic sawtooth (warm & alias-free at 24 kHz)
    (phase).sin() * 0.56
        + (2.0 * phase).sin() * 0.26
        + (3.0 * phase).sin() * 0.13
        + (4.0 * phase).sin() * 0.07
}

#[inline]
fn rhodes_voice(freq: f64, t: f64, note_t: f64) -> f64 {
    let env = (note_t / 0.015).min(1.0) * (-note_t * 1.15).exp();
    let tine = (-note_t * 9.0).exp() * 0.24 * (TAU * freq * 3.0 * t).sin();
    let body = (TAU * freq * t).sin() * 0.68 + (TAU * freq * 2.0 * t).sin() * 0.16;
    (body + tine) * env
}

#[inline]
fn pluck_voice(freq: f64, t: f64, note_t: f64, decay: f64) -> f64 {
    let env = (note_t / 0.004).min(1.0) * (-note_t * decay).exp();
    let s = (TAU * freq * t).sin() * 0.58
        + (TAU * freq * 2.0 * t).sin() * 0.25 * (-note_t * (decay * 1.4)).exp()
        + (TAU * freq * 3.0 * t).sin() * 0.14 * (-note_t * (decay * 2.1)).exp();
    s * env
}

#[inline]
fn warm_string_pad(freq: f64, t: f64, bar_t: f64, bar_dur: f64) -> f64 {
    let attack = (bar_t / 0.55).min(1.0);
    let release = ((bar_dur - bar_t) / 0.35).clamp(0.25, 1.0);
    let vib = (TAU * 4.8 * t).sin() * 0.0025;
    let s1 = soft_saw(TAU * freq * (1.0 - 0.003 + vib) * t);
    let s2 = soft_saw(TAU * freq * (1.0 + 0.003 + vib) * t);
    let s3 = (TAU * freq * 0.5 * t).sin() * 0.38;
    ((s1 + s2) * 0.34 + s3) * attack * release
}

/// Synthesizes PCM16 mono samples for the selected musical composition.
pub fn synthesize_music_pcm(track_id: &str, duration_secs: f32, sample_rate: u32) -> Vec<i16> {
    let id = resolve_track_id(track_id);
    let dur = duration_secs.clamp(2.0, 600.0) as f64;
    let sr = sample_rate.max(16_000) as f64;
    let total = (dur * sr) as usize;
    let mut pcm = Vec::with_capacity(total);

    let bpm: f64 = match id {
        "lofi_coffee" => 82.0,
        "cinema_epic" => 88.0,
        "anime_katana" => 116.0,
        "synthwave_drive" => 112.0,
        "apple_keynote" => 108.0,
        "noir_rain" => 74.0,
        "upbeat_commerce" => 124.0,
        "ambient_horizon" => 70.0,
        _ => 92.0,
    };
    let beat = 60.0 / bpm;
    let step = beat * 0.25; // 16th-note grid
    let bar_dur = beat * 4.0;

    // 4-bar chord progressions (MIDI note numbers: bass + 3 upper chord tones)
    let chords: [[f64; 4]; 4] = match id {
        "lofi_coffee" => [
            [41.0, 57.0, 60.0, 64.0], // Fmaj7
            [40.0, 55.0, 59.0, 62.0], // Em7
            [38.0, 53.0, 57.0, 60.0], // Dm7
            [36.0, 52.0, 55.0, 59.0], // Cmaj7
        ],
        "cinema_epic" => [
            [38.0, 53.0, 57.0, 62.0], // Dm
            [34.0, 50.0, 53.0, 58.0], // Bb
            [41.0, 53.0, 57.0, 60.0], // F
            [36.0, 52.0, 55.0, 60.0], // C
        ],
        "anime_katana" => [
            [38.0, 50.0, 57.0, 62.0], // Dm5
            [38.0, 51.0, 57.0, 63.0], // D Hirajoshi tension
            [34.0, 50.0, 57.0, 62.0], // Bbmaj7
            [33.0, 52.0, 57.0, 61.0], // A5
        ],
        "synthwave_drive" => [
            [45.0, 57.0, 60.0, 64.0], // Am
            [41.0, 53.0, 57.0, 60.0], // F
            [36.0, 52.0, 55.0, 60.0], // C
            [43.0, 55.0, 59.0, 62.0], // G
        ],
        "apple_keynote" => [
            [48.0, 60.0, 64.0, 67.0], // C
            [43.0, 59.0, 62.0, 67.0], // G
            [45.0, 60.0, 64.0, 69.0], // Am
            [41.0, 57.0, 60.0, 65.0], // F
        ],
        "noir_rain" => [
            [36.0, 51.0, 55.0, 62.0], // Cm9
            [41.0, 56.0, 60.0, 67.0], // Fm9
            [43.0, 55.0, 59.0, 65.0], // G7
            [36.0, 51.0, 55.0, 58.0], // Cm7
        ],
        "upbeat_commerce" => [
            [40.0, 56.0, 59.0, 64.0], // E
            [47.0, 59.0, 63.0, 66.0], // B
            [49.0, 61.0, 64.0, 68.0], // C#m
            [45.0, 57.0, 61.0, 64.0], // A
        ],
        _ => [
            // ambient_horizon
            [38.0, 57.0, 62.0, 64.0], // Dsus2
            [45.0, 57.0, 61.0, 64.0], // A
            [47.0, 59.0, 62.0, 66.0], // Bm7
            [43.0, 59.0, 62.0, 67.0], // G
        ],
    };

    // Pentatonic / melodic 16-step lead offsets (semitones above chord root, or -1 for rest)
    let melody_steps: [i32; 16] = match id {
        "anime_katana" => [12, -1, 13, 17, 19, -1, 17, 13, 12, -1, 19, 24, 19, 17, 13, -1],
        "lofi_coffee" => [12, -1, -1, 16, 19, -1, 23, -1, 19, -1, 16, -1, 14, -1, 12, -1],
        "synthwave_drive" => [12, 15, 19, 24, 19, 15, 12, 19, 12, 15, 19, 24, 22, 19, 15, 12],
        "apple_keynote" => [12, -1, 16, -1, 19, -1, 24, -1, 19, -1, 16, -1, 14, -1, 19, -1],
        "upbeat_commerce" => [12, -1, 16, 19, -1, 24, -1, 19, 16, -1, 19, -1, 24, -1, 21, -1],
        "noir_rain" => [15, -1, -1, -1, 19, -1, -1, 14, 15, -1, -1, -1, 12, -1, -1, -1],
        "cinema_epic" => [12, -1, -1, -1, 15, -1, -1, -1, 19, -1, -1, -1, 17, -1, 15, -1],
        _ => [12, -1, -1, -1, 19, -1, -1, -1, 24, -1, -1, -1, 19, -1, -1, -1],
    };

    let mut lp_noise = 0.0_f64;

    for i in 0..total {
        let t = i as f64 / sr;
        let bar_idx = ((t / bar_dur) as usize) % 4;
        let bar_t = t % bar_dur;
        let step_idx = ((t / step) as usize) % 16;
        let step_t = t % step;
        let beat_t = t % beat;
        let chord = chords[bar_idx];

        let raw_noise = hash_noise(i as u32);
        lp_noise = lp_noise * 0.84 + raw_noise * 0.16;

        // 1. Harmonic bed (Rhodes, Strings, or Pad depending on track style)
        let mut harmonic = 0.0_f64;
        match id {
            "cinema_epic" | "ambient_horizon" => {
                for &n in &chord[1..] {
                    harmonic += warm_string_pad(midi_hz(n), t, bar_t, bar_dur) * 0.22;
                }
            }
            "lofi_coffee" | "noir_rain" => {
                let chord_trig_t = bar_t % (beat * 2.0);
                for &n in &chord[1..] {
                    harmonic += rhodes_voice(midi_hz(n), t, chord_trig_t) * 0.22;
                }
            }
            "synthwave_drive" | "upbeat_commerce" => {
                let stab_t = bar_t % beat;
                let env = (-stab_t * 5.2).exp();
                for &n in &chord[1..] {
                    harmonic += soft_saw(TAU * midi_hz(n) * t) * env * 0.16;
                }
            }
            _ => {
                for &n in &chord[1..] {
                    harmonic += rhodes_voice(midi_hz(n), t, bar_t % (beat * 2.0)) * 0.18;
                }
            }
        }

        // 2. Sub / Analog Bassline
        let bass_hz = midi_hz(chord[0]);
        let bass = match id {
            "synthwave_drive" | "upbeat_commerce" => {
                let b_env = (-step_t * 9.0).exp();
                (soft_saw(TAU * bass_hz * t) * 0.65 + (TAU * bass_hz * t).sin() * 0.5) * b_env * 0.30
            }
            "cinema_epic" => {
                (TAU * bass_hz * t).sin() * 0.26 + (TAU * bass_hz * 0.5 * t).sin() * 0.14
            }
            _ => {
                let b_env = (-beat_t * 2.2).exp().max(0.28);
                (TAU * bass_hz * t).sin() * b_env * 0.26
            }
        };

        // 3. Melodic Lead / Arpeggio / Koto / Glass Marimba
        let mel_off = melody_steps[step_idx];
        let mut lead = 0.0_f64;
        if mel_off >= 0 {
            let lead_hz = midi_hz(chord[0] + 12.0 + mel_off as f64);
            lead = match id {
                "anime_katana" => pluck_voice(lead_hz, t, step_t, 9.5) * 0.32,
                "synthwave_drive" => {
                    let e = (-step_t * 11.0).exp();
                    soft_saw(TAU * lead_hz * t) * e * 0.22
                }
                "apple_keynote" => pluck_voice(lead_hz, t, step_t, 7.5) * 0.26,
                "cinema_epic" => warm_string_pad(lead_hz, t, bar_t, bar_dur) * 0.16,
                "ambient_horizon" => pluck_voice(lead_hz, t, step_t, 3.2) * 0.16,
                _ => rhodes_voice(lead_hz, t, step_t) * 0.22,
            };
        }

        // 4. Percussion (Kick / Taiko / Snare / Hi-Hat / Rain Sheen)
        let mut drums = 0.0_f64;
        let has_kick = match id {
            "ambient_horizon" => false,
            "cinema_epic" => step_idx == 0 || step_idx == 10,
            "anime_katana" => step_idx == 0 || step_idx == 3 || step_idx == 8 || step_idx == 11,
            "upbeat_commerce" | "synthwave_drive" => beat_t < 0.18,
            _ => step_idx == 0 || step_idx == 10,
        };
        if has_kick {
            let kt = if id == "upbeat_commerce" || id == "synthwave_drive" { beat_t } else { step_t };
            let k_freq = if id == "anime_katana" {
                72.0 + 62.0 * (-kt * 22.0).exp()
            } else {
                48.0 + 95.0 * (-kt * 32.0).exp()
            };
            let k_env = (-kt * if id == "anime_katana" { 9.0 } else { 15.0 }).exp();
            drums += (TAU * k_freq * kt).sin() * k_env * 0.34;
        }

        // Snare / rimshot on beats 2 & 4 (step 4 and 12)
        if !matches!(id, "ambient_horizon" | "cinema_epic") && (step_idx == 4 || step_idx == 12) {
            let s_env = (-step_t * 20.0).exp();
            let body = (TAU * 185.0 * step_t).sin() * (-step_t * 28.0).exp() * 0.14;
            drums += (raw_noise * 0.20 + body) * s_env;
        }

        // Crisp 8th-note hi-hat
        if matches!(id, "lofi_coffee" | "synthwave_drive" | "upbeat_commerce" | "apple_keynote")
            && step_idx % 2 == 0
        {
            let h_env = (-step_t * 58.0).exp();
            drums += (raw_noise - lp_noise) * h_env * 0.08;
        }

        // Subtle warm vinyl / rain ambience for Lo-Fi & Noir
        let texture = match id {
            "noir_rain" => lp_noise * 0.032,
            "lofi_coffee" => lp_noise * 0.014,
            _ => 0.0,
        };

        // Smooth fade-in (0.45s) & fade-out (0.85s) + gentle tanh master limiter
        let fade_in = (t / 0.45).min(1.0);
        let fade_out = ((dur - t) / 0.85).clamp(0.0, 1.0);
        let mix = (harmonic + bass + lead + drums + texture) * fade_in * fade_out;
        let mastered = (mix * 1.15).tanh() * 0.86;
        pcm.push((mastered.clamp(-0.98, 0.98) * 32767.0) as i16);
    }

    pcm
}

/// Renders a royalty-free procedural studio music track to WAV on disk AND returns a ready-to-play data URL.
pub fn render_studio_music_track(
    track_id: &str,
    duration_secs: f32,
) -> Result<StudioMusicRenderResult, String> {
    let resolved = resolve_track_id(track_id);
    let dur = duration_secs.clamp(2.0, 600.0);
    let sr: u32 = 24_000;
    let pcm = synthesize_music_pcm(resolved, dur, sr);
    let wav = crate::neural_voice::encode_mono_pcm16_wav(&pcm, sr);

    let out_dir = user_data_dir().join("creator_studio").join("audio");
    fs::create_dir_all(&out_dir).map_err(|e| format!("Audio dir error: {e}"))?;
    let path = out_dir.join(format!("music_{}_{}.wav", resolved, uuid::Uuid::new_v4().simple()));
    fs::write(&path, &wav).map_err(|e| format!("Audio write error: {e}"))?;

    let track_name = studio_music_catalog()
        .into_iter()
        .find(|t| t.id == resolved)
        .map(|t| t.name)
        .unwrap_or_else(|| "Studio Track".to_string());

    let data_url = format!("data:audio/wav;base64,{}", B64.encode(&wav));
    Ok(StudioMusicRenderResult {
        track_id: resolved.to_string(),
        track_name,
        wav_path: path.to_string_lossy().to_string(),
        data_url,
        duration_secs: dur,
        sample_rate: sr,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn generates_all_8_musical_tracks_with_real_audio_energy() {
        let catalog = studio_music_catalog();
        assert_eq!(catalog.len(), 8);
        for track in &catalog {
            let pcm = synthesize_music_pcm(&track.id, 4.0, 24_000);
            assert!(pcm.len() >= 90_000, "Track {} too short", track.id);
            let rms = (pcm.iter().map(|&s| (s as f64).powi(2)).sum::<f64>() / pcm.len() as f64).sqrt();
            assert!(rms > 500.0, "Track {} was nearly silent (rms={rms})", track.id);
        }
    }
}
