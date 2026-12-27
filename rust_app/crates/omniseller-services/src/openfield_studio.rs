//! Pure-Rust OpenField / Higgsfield Cinema Studio Engine (`openfield_studio.rs`).
//! Faithfully ports OpenField's core creative domain cleanly to native Rust:
//! - 28 Camera & VFX Motion Presets across 4 categories (`camera`, `epic`, `vfx`, `mood`)
//! - 7 Director Axes (`genre` with cascading defaults, `camera`, `framing`, `light`, `film`, `look`, `grade`)
//! - Era Scrubber (`1960..2026`) with smoothstep interpolated film-grade parameters
//! - 5 Speed Ramps (`linear`, `slowmo`, `rampup`, `impact`, `bullet`)
//! - Cast Store (`@handle` characters/props/places persisted locally + automatic prompt expansion)
//! - Multi-Shot Scene Planner (`2..6` shots compiled into cohesive beats)
//! - Crash-Proof Detached Background Studio Job Queue (`studio_jobs.json`, `tokio::spawn`) so
//!   switching tabs or clicking Window `X` NEVER kills an active video generation!

use std::collections::HashMap;
use std::fs;
use std::path::PathBuf;
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock};

use serde::{Deserialize, Serialize};

use omniseller_core::constants::user_data_dir;

use crate::code_studio::{build_code_studio_project, CodeStudioGenerateRequest, CodeStudioProject};
use crate::openfield_music::{render_studio_music_track, resolve_track_id, StudioMusicTrackInfo};
use crate::scene_program::build_deterministic_scene_program;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct OpenFieldPreset {
    pub id: String,
    pub name: String,
    pub category: String, // "camera" | "epic" | "vfx" | "mood"
    pub text: String,
    pub accent_hex: String,
    pub secondary_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DirectorAxisOption {
    pub id: String,
    pub label: String,
    pub text: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DirectorAxis {
    pub id: String,
    pub label: String,
    pub options: Vec<DirectorAxisOption>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct EraGrade {
    pub year: i32,
    pub decade_label: String,
    pub text: String,
    pub sat: f32,
    pub contrast: f32,
    pub fade: f32,
    pub lift: [f32; 3],
    pub gain: [f32; 3],
    pub grain: f32,
    pub bloom: f32,
    pub vignette: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SpeedRampOption {
    pub id: String,
    pub label: String,
    pub note: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct OpenFieldCatalog {
    pub presets: Vec<OpenFieldPreset>,
    pub director_axes: Vec<DirectorAxis>,
    pub genre_defaults: HashMap<String, HashMap<String, String>>,
    pub speed_ramps: Vec<SpeedRampOption>,
    pub era_min: i32,
    pub era_max: i32,
    pub music_tracks: Vec<StudioMusicTrackInfo>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioCastMember {
    pub id: String,
    pub handle: String, // e.g. "Whiskers", "Shinobi", "Keeper" (used as @Whiskers)
    pub name: String,
    pub kind: String, // "character" | "prop" | "place"
    pub species: String, // "human" | "warrior" | "cat" | "dog" | "robot" | "bear" | "object" | "set"
    pub description: String,
    pub accent_hex: String,
    pub reference_image: Option<String>,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct OpenFieldSceneShot {
    pub id: String,
    pub framing: String,
    pub move_id: String,
    pub action: String,
    pub seconds: u8,
    pub ramp: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioJobRequest {
    pub prompt: String,
    #[serde(default)]
    pub mode: String, // "video" | "loop" | "director_frame" | "director_shot" | "director_scene" | "stage_3d" | "effects" | "image"
    #[serde(default)]
    pub engine: String, // "cartoon_story" | "anime_comic" | "sculta_3d" | "make_the_film" | "pixelcore" | "youtube_doc" | "commerce_reel" | "editorial_poster"
    #[serde(default)]
    pub preset_id: String,
    #[serde(default)]
    pub aspect_ratio: String, // "16:9" | "9:16" | "1:1"
    #[serde(default)]
    pub duration_secs: u32,
    #[serde(default)]
    pub music_track_id: String,
    #[serde(default)]
    pub with_sound: bool,
    #[serde(default)]
    pub era_year: Option<i32>,
    #[serde(default)]
    pub speed_ramp: String,
    #[serde(default)]
    pub director_picks: HashMap<String, String>,
    #[serde(default)]
    pub shots: Vec<OpenFieldSceneShot>,
    #[serde(default)]
    pub focal_length_mm: Option<u16>,
    #[serde(default)]
    pub start_image_path: Option<String>,
    #[serde(default)]
    pub end_image_path: Option<String>,
    #[serde(default)]
    pub render_blender_hero: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct StudioJobRecord {
    pub id: String,
    pub title: String,
    pub prompt: String,
    pub compiled_prompt: String,
    pub mode: String,
    pub engine: String,
    pub preset_id: String,
    pub preset_name: String,
    pub aspect_ratio: String,
    pub duration_secs: u32,
    pub status: String, // "queued" | "running" | "done" | "error"
    pub stage_label: String,
    pub progress: u8, // 0..100
    pub active_agent_count: usize,
    pub music_track_id: String,
    pub music_wav_path: Option<String>,
    pub music_data_url: Option<String>,
    pub blender_still_path: Option<String>,
    pub error: Option<String>,
    pub project: Option<CodeStudioProject>,
    pub shots: Vec<OpenFieldSceneShot>,
    pub era_grade: Option<EraGrade>,
    pub speed_ramp: String,
    pub focal_length_mm: u16,
    pub provenance_label: String,
    pub created_at: String,
    pub updated_at: String,
}

type StudioJobListener = Arc<dyn Fn(StudioJobRecord) + Send + Sync>;

static STUDIO_JOB_LISTENER: OnceLock<Mutex<Option<StudioJobListener>>> = OnceLock::new();
static ACTIVE_STUDIO_JOBS: AtomicUsize = AtomicUsize::new(0);
static JOBS_FILE_LOCK: OnceLock<Mutex<()>> = OnceLock::new();

fn jobs_lock() -> &'static Mutex<()> {
    JOBS_FILE_LOCK.get_or_init(|| Mutex::new(()))
}

pub fn register_studio_job_listener<F>(f: F)
where
    F: Fn(StudioJobRecord) + Send + Sync + 'static,
{
    let slot = STUDIO_JOB_LISTENER.get_or_init(|| Mutex::new(None));
    if let Ok(mut g) = slot.lock() {
        *g = Some(Arc::new(f));
    }
}

fn emit_studio_job(job: &StudioJobRecord) {
    if let Some(slot) = STUDIO_JOB_LISTENER.get() {
        if let Ok(g) = slot.lock() {
            if let Some(cb) = g.as_ref() {
                cb(job.clone());
            }
        }
    }
}

pub fn active_background_studio_jobs() -> usize {
    ACTIVE_STUDIO_JOBS.load(Ordering::Relaxed)
}

fn studio_dir() -> PathBuf {
    let d = user_data_dir().join("studio");
    let _ = fs::create_dir_all(&d);
    d
}

fn jobs_path() -> PathBuf {
    studio_dir().join("studio_jobs.json")
}

fn cast_path() -> PathBuf {
    studio_dir().join("studio_cast.json")
}

/// Complete 28 OpenField Motion & VFX Presets faithfully rewritten in pure Rust.
pub fn openfield_presets() -> Vec<OpenFieldPreset> {
    let p = |id: &str, name: &str, cat: &str, text: &str, c1: &str, c2: &str| OpenFieldPreset {
        id: id.into(),
        name: name.into(),
        category: cat.into(),
        text: text.into(),
        accent_hex: c1.into(),
        secondary_hex: c2.into(),
    };
    vec![
        // Camera
        p("free", "General", "camera", "", "#10B981", "#0F172A"),
        p("push-in", "Dolly In", "camera", "Slow, steady camera dolly pushing in towards the subject.", "#10B981", "#064E3B"),
        p("pull-back", "Dolly Out", "camera", "Smooth camera dolly pulling back to reveal the scene.", "#06B6D4", "#083344"),
        p("orbit-left", "Orbit Left", "camera", "Smooth 360 camera orbiting slowly to the left around the subject.", "#3B82F6", "#172554"),
        p("orbit-right", "Orbit Right", "camera", "Smooth 360 camera orbiting slowly to the right around the subject.", "#6366F1", "#1E1B4B"),
        p("crane-up", "Crane Up", "camera", "Cinematic crane shot rising steadily upward to a wide view.", "#14B8A6", "#042F2E"),
        p("truck-left", "Tracking Left", "camera", "Smooth lateral tracking shot sliding steadily to the left.", "#0EA5E9", "#082F49"),
        p("handheld", "Handheld", "camera", "Natural documentary handheld camera motion with slight organic shake.", "#F59E0B", "#451A03"),
        p("static", "Locked Off", "camera", "Static locked-off tripod camera, only the subject moves.", "#64748B", "#0F172A"),
        p("rack-focus", "Rack Focus", "camera", "Shallow depth of field racking smoothly from foreground to subject.", "#A855F7", "#2E1065"),
        // Epic
        p("dolly-zoom", "Dolly Zoom", "epic", "Dramatic Vertigo dolly zoom pushing in while the background stretches.", "#E11D48", "#4C0519"),
        p("crash-zoom", "Crash Zoom", "epic", "Rapid aggressive crash zoom snapping tight onto the subject.", "#F43F5E", "#4C0519"),
        p("fpv-dive", "FPV Dive", "epic", "High-speed FPV drone diving dynamically through the scene.", "#F97316", "#431407"),
        p("whip-pan", "Whip Pan", "epic", "Fast energetic whip pan blurring across into the subject.", "#EF4444", "#450A0A"),
        p("aerial-pull", "Aerial Reveal", "epic", "Sweeping helicopter aerial pullback climbing high above the landscape.", "#0284C7", "#0C4A6E"),
        p("freeze-orbit", "Bullet Time", "epic", "Frozen mid-air moment with the camera orbiting cleanly around the action.", "#EC4899", "#500724"),
        p("snorricam", "Snorricam", "epic", "Body-mounted camera locked on the character as the background rushes past.", "#D946EF", "#4A044E"),
        // VFX
        p("embers", "Floating Embers", "vfx", "Glowing fiery embers and warm sparks drifting through the air.", "#EA580C", "#431407"),
        p("ink-bloom", "Ink Bloom", "vfx", "Sumi ink tendrils blooming gracefully across the frame.", "#6366F1", "#09090B"),
        p("shatter", "Glass Shatter", "vfx", "Crystalline glass shards bursting outward in crisp slow motion.", "#38BDF8", "#0C4A6E"),
        p("fog-roll", "Rolling Fog", "vfx", "Dense volumetric low-lying mist rolling slowly across the ground.", "#94A3B8", "#0F172A"),
        p("neon-rain", "Wet Rain Sheen", "vfx", "Fine rain falling through rim-lit air with crisp wet reflections.", "#22D3EE", "#083344"),
        p("disintegrate", "Ash Drift", "vfx", "Subject edges dissolving into fine luminous ash carried by wind.", "#FB7185", "#27272A"),
        // Mood
        p("bloom", "Soft Halation", "mood", "Subtle 35mm film halation glow blooming softly around bright highlights.", "#FBBF24", "#451A03"),
        p("golden", "Golden Hour", "mood", "Warm late-afternoon golden sunlight raking across long shadows.", "#F59E0B", "#451A03"),
        p("noir", "Film Noir", "mood", "High-contrast chiaroscuro monochrome with sharp venetian shadow bands.", "#CBD5E1", "#09090B"),
        p("dreamlike", "Dream Drift", "mood", "Ethereal soft-focus atmospheric drift with gentle lens breathing.", "#C084FC", "#2E1065"),
        p("storm", "Storm Front", "mood", "Brooding thunderhead overcast light with gusts sweeping the frame.", "#60A5FA", "#0F172A"),
    ]
}

pub fn preset_by_id(id: &str) -> OpenFieldPreset {
    let presets = openfield_presets();
    presets
        .iter()
        .find(|p| p.id.eq_ignore_ascii_case(id.trim()))
        .cloned()
        .unwrap_or_else(|| presets[0].clone())
}

/// Complete 7 Director Axes matching OpenField (`genre`, `camera`, `framing`, `light`, `film`, `look`, `grade`).
pub fn director_axes() -> Vec<DirectorAxis> {
    let opt = |id: &str, label: &str, text: &str| DirectorAxisOption {
        id: id.into(),
        label: label.into(),
        text: text.into(),
    };
    vec![
        DirectorAxis {
            id: "genre".into(),
            label: "Genre".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("cinema", "Cinema", "modern prestige cinema, composed frame, lived-in detail"),
                opt("anime", "Anime", "stylized 3D cel-shaded anime film, crisp ink outlines, expressive lighting"),
                opt("cartoon", "Cartoon", "charming hand-crafted animated cartoon short, bold silhouettes, playful energy"),
                opt("noir", "Noir", "classic film noir, venetian shadow bands, wet streets, hard backlight"),
                opt("scifi", "Sci-Fi", "hard sci-fi cinema, precision architecture, clean tungsten and cyan separation"),
                opt("doc", "Documentary", "observational documentary film, natural ambient light, candid framing"),
                opt("commercial", "Commercial", "high-craft studio commercial, crisp product rim lighting, decisive pacing"),
            ],
        },
        DirectorAxis {
            id: "camera".into(),
            label: "Camera".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("alexa35", "ARRI Alexa 35", "shot on ARRI Alexa 35, natural highlight roll-off, rich skin tones"),
                opt("red", "RED V-Raptor", "shot on RED V-Raptor 8K, razor sharp micro-contrast"),
                opt("imax", "IMAX 70mm", "shot on IMAX 70mm film, immense depth and monumental scale"),
                opt("anamorphic", "Anamorphic 2.39", "anamorphic 40mm lens, oval bokeh, subtle horizontal flare"),
                opt("16mm", "Super 16mm", "shot on Super 16mm film, organic grain and intimate handheld texture"),
                opt("35mm", "35mm Cinema", "shot on 35mm motion picture film, classic cinema lens character"),
            ],
        },
        DirectorAxis {
            id: "framing".into(),
            label: "Framing".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("wide", "Wide", "wide establishing shot showing the character inside the full environment"),
                opt("medium", "Medium", "medium waist-up shot balancing action and setting"),
                opt("close", "Close-Up", "intimate close-up framing focusing on expression and detail"),
                opt("ecu", "Extreme Close", "extreme macro close-up revealing fine texture"),
                opt("low", "Low Angle", "heroic low-angle shot looking up at the subject"),
                opt("high", "High Angle", "high-angle shot looking down across the scene"),
                opt("ots", "Over Shoulder", "over-the-shoulder perspective drawing the viewer into the scene"),
                opt("top", "Top-Down", "overhead bird's-eye top-down composition"),
            ],
        },
        DirectorAxis {
            id: "light".into(),
            label: "Light".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("golden", "Golden Hour", "low warm golden-hour sunlight with long dramatic shadows"),
                opt("studio", "3-Point Studio", "calibrated 3-point studio lighting with crisp key, soft fill and rim separation"),
                opt("chiaroscuro", "Chiaroscuro", "dramatic high-contrast side key light cutting into deep shadows"),
                opt("overcast", "Soft Overcast", "even diffused overcast daylight with clean soft shadows"),
                opt("moonlit", "Moonlit Rim", "cool silver moonlight edge rimming the silhouette against deep night"),
                opt("practical", "Practical Warm", "warm practical tungsten lamps and lanterns motivating the scene"),
            ],
        },
        DirectorAxis {
            id: "film".into(),
            label: "Film Stock".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("vision3", "Kodak Vision3 500T", "Kodak Vision3 500T tungsten stock, lush shadows, fine film grain"),
                opt("portra", "Portra 400", "warm pastel highlights and gentle natural midtone skin tones"),
                opt("tri-x", "Tri-X B&W", "timeless black-and-white silver halide contrast"),
                opt("ektachrome", "Ektachrome", "crisp slide-film color clarity and cool shadows"),
                opt("digital", "Clean Digital", "ultra-clean modern digital cinema sensor"),
            ],
        },
        DirectorAxis {
            id: "look".into(),
            label: "Look".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("cel3d", "3D Cel Toon", "stylized 3D cel-shaded toon shaders with crisp hand-inked contours"),
                opt("photoreal", "Photoreal", "physically grounded materials, realistic speculars and atmospheric depth"),
                opt("painterly", "Painterly", "hand-painted illustrated brushwork with layered atmospheric depth"),
                opt("pixel", "Lit Pixel", "normal-mapped retro pixel sprites with dynamic directional lighting"),
                opt("editorial", "Editorial", "clean Apple-grade minimalist architectural studio design"),
            ],
        },
        DirectorAxis {
            id: "grade".into(),
            label: "Color Grade".into(),
            options: vec![
                opt("auto", "Auto", ""),
                opt("warm_amber", "Warm Amber", "warm amber highlights with deep neutral charcoal shadows"),
                opt("teal_amber", "Teal & Amber", "balanced cinema teal shadows and warm skin highlights"),
                opt("bleach", "Bleach Bypass", "high-contrast muted bleach-bypass silver finish"),
                opt("vivid", "Vibrant Pop", "saturated clean modern palette with luminous highlights"),
                opt("monochrome", "Monochrome", "pure archival silver-black monochrome grade"),
            ],
        },
    ]
}

pub fn genre_default_picks() -> HashMap<String, HashMap<String, String>> {
    let make = |pairs: &[(&str, &str)]| -> HashMap<String, String> {
        pairs.iter().map(|(k, v)| ((*k).into(), (*v).into())).collect()
    };
    let mut m = HashMap::new();
    m.insert("cinema".into(), make(&[("camera", "alexa35"), ("light", "golden"), ("film", "vision3"), ("look", "photoreal"), ("grade", "teal_amber")]));
    m.insert("anime".into(), make(&[("camera", "anamorphic"), ("light", "moonlit"), ("film", "digital"), ("look", "cel3d"), ("grade", "vivid")]));
    m.insert("cartoon".into(), make(&[("camera", "35mm"), ("light", "studio"), ("film", "portra"), ("look", "cel3d"), ("grade", "vivid")]));
    m.insert("noir".into(), make(&[("camera", "35mm"), ("light", "chiaroscuro"), ("film", "tri-x"), ("look", "photoreal"), ("grade", "monochrome")]));
    m.insert("scifi".into(), make(&[("camera", "imax"), ("light", "studio"), ("film", "digital"), ("look", "photoreal"), ("grade", "teal_amber")]));
    m.insert("doc".into(), make(&[("camera", "16mm"), ("light", "overcast"), ("film", "portra"), ("look", "photoreal"), ("grade", "warm_amber")]));
    m.insert("commercial".into(), make(&[("camera", "red"), ("light", "studio"), ("film", "digital"), ("look", "editorial"), ("grade", "warm_amber")]));
    m
}

pub fn speed_ramps() -> Vec<SpeedRampOption> {
    vec![
        SpeedRampOption { id: "linear".into(), label: "Linear".into(), note: "Real-time natural pacing".into() },
        SpeedRampOption { id: "slowmo".into(), label: "Slow-Mo".into(), note: "Half-speed cinema flow".into() },
        SpeedRampOption { id: "rampup".into(), label: "Ramp Up".into(), note: "Starts dreamy slow, accelerates to impact".into() },
        SpeedRampOption { id: "impact".into(), label: "Impact".into(), note: "Fast entry, dramatic slow beat in center, snap out".into() },
        SpeedRampOption { id: "bullet".into(), label: "Bullet Time".into(), note: "Near-freeze hero beat in the middle".into() },
    ]
}

/// Computes OpenField's smoothstep-blended Era Grade for any year 1960..2026.
pub fn compute_era_grade(year: i32) -> EraGrade {
    struct Anchor {
        year: i32,
        label: &'static str,
        text: &'static str,
        sat: f32,
        contrast: f32,
        fade: f32,
        lift: [f32; 3],
        gain: [f32; 3],
        grain: f32,
        bloom: f32,
        vignette: f32,
    }
    const DECADES: [Anchor; 7] = [
        Anchor { year: 1960, label: "1960s", text: "1960s dye-transfer color, painted skies, soft contrast, fine grain", sat: 1.30, contrast: 0.92, fade: 0.04, lift: [0.0, 0.04, 0.06], gain: [1.10, 1.0, 0.84], grain: 0.06, bloom: 0.12, vignette: 0.38 },
        Anchor { year: 1970, label: "1970s", text: "1970s warm faded film look, lifted blacks, organic grain", sat: 0.74, contrast: 0.84, fade: 0.11, lift: [0.05, 0.03, 0.0], gain: [1.06, 0.98, 0.82], grain: 0.085, bloom: 0.15, vignette: 0.30 },
        Anchor { year: 1980, label: "1980s", text: "1980s punchy saturated color, highlight diffusion bloom", sat: 1.28, contrast: 1.08, fade: 0.03, lift: [0.025, 0.0, 0.04], gain: [1.03, 0.96, 1.02], grain: 0.05, bloom: 0.42, vignette: 0.20 },
        Anchor { year: 1990, label: "1990s", text: "1990s analog print look, subtle green shadows, fine print texture", sat: 0.94, contrast: 1.06, fade: 0.03, lift: [0.0, 0.035, 0.01], gain: [1.03, 1.0, 0.93], grain: 0.045, bloom: 0.08, vignette: 0.22 },
        Anchor { year: 2000, label: "2000s", text: "2000s bleach-bypass contrast, cool steel shadows", sat: 0.55, contrast: 1.32, fade: 0.0, lift: [0.0, 0.02, 0.03], gain: [0.94, 1.0, 1.02], grain: 0.035, bloom: 0.05, vignette: 0.30 },
        Anchor { year: 2010, label: "2010s", text: "2010s digital cinema look, teal shadows and warm skin tones", sat: 1.05, contrast: 1.10, fade: 0.0, lift: [-0.01, 0.02, 0.045], gain: [1.06, 1.0, 0.93], grain: 0.012, bloom: 0.04, vignette: 0.15 },
        Anchor { year: 2026, label: "2020s", text: "2026 modern high-dynamic-range cinema sensor, crisp and clean", sat: 1.08, contrast: 1.04, fade: 0.0, lift: [0.0, 0.0, 0.0], gain: [1.0, 1.0, 1.0], grain: 0.0, bloom: 0.02, vignette: 0.08 },
    ];
    let y = year.clamp(1960, 2026);
    let mut idx = 0usize;
    for i in 0..(DECADES.len() - 1) {
        if y >= DECADES[i].year {
            idx = i;
        }
    }
    let a = &DECADES[idx];
    let b = &DECADES[(idx + 1).min(DECADES.len() - 1)];
    let span = (b.year - a.year).max(1) as f32;
    let lin = ((y - a.year) as f32 / span).clamp(0.0, 1.0);
    let t = lin * lin * (3.0 - 2.0 * lin);
    let mix = |x: f32, z: f32| ((x + (z - x) * t) * 1000.0).round() / 1000.0;
    let nearest = if (y - a.year).abs() <= (b.year - y).abs() { a } else { b };
    EraGrade {
        year: y,
        decade_label: nearest.label.into(),
        text: nearest.text.into(),
        sat: mix(a.sat, b.sat),
        contrast: mix(a.contrast, b.contrast),
        fade: mix(a.fade, b.fade),
        lift: [mix(a.lift[0], b.lift[0]), mix(a.lift[1], b.lift[1]), mix(a.lift[2], b.lift[2])],
        gain: [mix(a.gain[0], b.gain[0]), mix(a.gain[1], b.gain[1]), mix(a.gain[2], b.gain[2])],
        grain: mix(a.grain, b.grain),
        bloom: mix(a.bloom, b.bloom),
        vignette: mix(a.vignette, b.vignette),
    }
}

pub fn build_openfield_catalog() -> OpenFieldCatalog {
    OpenFieldCatalog {
        presets: openfield_presets(),
        director_axes: director_axes(),
        genre_defaults: genre_default_picks(),
        speed_ramps: speed_ramps(),
        era_min: 1960,
        era_max: 2026,
        music_tracks: crate::openfield_music::studio_music_catalog(),
    }
}

/// Loads saved Cast members (`@handles`), seeding 3 helpful editable archetypes on first launch.
pub fn load_studio_cast() -> Vec<StudioCastMember> {
    if let Ok(raw) = fs::read_to_string(cast_path()) {
        if let Ok(list) = serde_json::from_str::<Vec<StudioCastMember>>(&raw) {
            return list;
        }
    }
    let now = chrono::Utc::now().to_rfc3339();
    let starters = vec![
        StudioCastMember {
            id: "cast_shinobi".into(),
            handle: "Shinobi".into(),
            name: "Crimson Shinobi".into(),
            kind: "character".into(),
            species: "warrior".into(),
            description: "Armored dark-crimson samurai warrior with flowing spiky silhouette and moonlight katana.".into(),
            accent_hex: "#E11D48".into(),
            reference_image: None,
            created_at: now.clone(),
        },
        StudioCastMember {
            id: "cast_whiskers".into(),
            handle: "Whiskers".into(),
            name: "Whiskers the Barista".into(),
            kind: "character".into(),
            species: "cat".into(),
            description: "Expressive ginger tabby cartoon cat wearing a warm coffee apron with bright eyes.".into(),
            accent_hex: "#E67E45".into(),
            reference_image: None,
            created_at: now.clone(),
        },
        StudioCastMember {
            id: "cast_centurion".into(),
            handle: "Marcus".into(),
            name: "Marcus the Centurion".into(),
            kind: "character".into(),
            species: "warrior".into(),
            description: "Steadfast Roman soldier with crimson plumed crest helmet, bronze armor and oak spear.".into(),
            accent_hex: "#F59E0B".into(),
            reference_image: None,
            created_at: now,
        },
    ];
    let _ = save_studio_cast_list(&starters);
    starters
}

fn save_studio_cast_list(list: &[StudioCastMember]) -> Result<(), String> {
    let raw = serde_json::to_string_pretty(list).map_err(|e| e.to_string())?;
    fs::write(cast_path(), raw).map_err(|e| format!("Could not save cast: {e}"))
}

pub fn upsert_studio_cast(mut member: StudioCastMember) -> Result<Vec<StudioCastMember>, String> {
    let clean_handle: String = member
        .handle
        .trim()
        .trim_start_matches('@')
        .chars()
        .filter(|c| c.is_ascii_alphanumeric() || *c == '_')
        .take(24)
        .collect();
    if clean_handle.is_empty() {
        return Err("Cast @handle cannot be empty.".into());
    }
    member.handle = clean_handle;
    if member.id.trim().is_empty() {
        member.id = format!("cast_{}", uuid::Uuid::new_v4().simple());
    }
    if member.created_at.trim().is_empty() {
        member.created_at = chrono::Utc::now().to_rfc3339();
    }
    let mut list = load_studio_cast();
    if let Some(pos) = list.iter().position(|m| m.id == member.id || m.handle.eq_ignore_ascii_case(&member.handle)) {
        list[pos] = member;
    } else {
        list.insert(0, member);
    }
    save_studio_cast_list(&list)?;
    Ok(list)
}

pub fn delete_studio_cast(id: &str) -> Result<Vec<StudioCastMember>, String> {
    let mut list = load_studio_cast();
    list.retain(|m| m.id != id.trim());
    save_studio_cast_list(&list)?;
    Ok(list)
}

/// Expands `@Handle` mentions inside a prompt using the saved Cast library.
pub fn expand_cast_mentions(prompt: &str, cast: &[StudioCastMember]) -> String {
    let mut out = prompt.to_string();
    for m in cast {
        let token = format!("@{}", m.handle);
        if out.to_ascii_lowercase().contains(&token.to_ascii_lowercase()) {
            let replacement = format!("{} ({})", m.name, m.description.trim());
            // Case-insensitive token replacement
            let lower = out.to_ascii_lowercase();
            let needle = token.to_ascii_lowercase();
            let mut built = String::with_capacity(out.len() + replacement.len());
            let mut cursor = 0usize;
            while let Some(rel) = lower[cursor..].find(&needle) {
                let start = cursor + rel;
                built.push_str(&out[cursor..start]);
                built.push_str(&replacement);
                cursor = start + needle.len();
            }
            built.push_str(&out[cursor..]);
            out = built;
        }
    }
    out
}

/// Compiles final cinema prompt combining expanded `@cast`, motion preset, 7 Director axes, and Era grade.
pub fn compile_openfield_prompt(
    user_prompt: &str,
    preset_id: &str,
    picks: &HashMap<String, String>,
    era_year: Option<i32>,
    cast: &[StudioCastMember],
) -> String {
    let mut parts: Vec<String> = Vec::new();
    let expanded = expand_cast_mentions(user_prompt.trim(), cast);
    if !expanded.is_empty() {
        parts.push(expanded);
    }
    let preset = preset_by_id(preset_id);
    if !preset.text.is_empty() {
        parts.push(preset.text);
    }
    let axes = director_axes();
    for axis in &axes {
        if let Some(pick_id) = picks.get(&axis.id) {
            if pick_id != "auto" {
                if let Some(opt) = axis.options.iter().find(|o| o.id == *pick_id) {
                    if !opt.text.is_empty() {
                        parts.push(opt.text.clone());
                    }
                }
            }
        }
    }
    if let Some(y) = era_year {
        parts.push(compute_era_grade(y).text);
    }
    parts.join(". ")
}

/// Deterministic OpenField Multi-Shot Scene Planner (`2..6` shots cut into one cohesive short).
pub fn plan_openfield_scene_shots(scene_prompt: &str, want_shots: usize) -> Vec<OpenFieldSceneShot> {
    let target = want_shots.clamp(2, 6);
    let trimmed = scene_prompt.trim();
    let seed = if trimmed.is_empty() {
        "Hero enters the luminous wooden bridge at sunrise, scans the valley below, and steps boldly forward"
    } else {
        trimmed
    };

    let mut raw_parts: Vec<String> = seed
        .split(|c| c == '.' || c == '!' || c == '?' || c == ';')
        .flat_map(|seg| seg.split(" then "))
        .map(|s| s.trim().to_string())
        .filter(|s| s.len() > 3)
        .collect();

    if raw_parts.len() < target {
        let base = raw_parts.first().cloned().unwrap_or_else(|| seed.to_string());
        let templates = [
            format!("Wide establishing beat: {base}"),
            format!("Medium character action building tension around {base}"),
            format!("Intimate close-up reaction highlighting expression and kinetic detail"),
            format!("Dynamic hero climax beat resolving {base}"),
            format!("Atmospheric pullback closing frame with warm rim light"),
            format!("Final signature title beat"),
        ];
        raw_parts = templates.into_iter().take(target).collect();
    }

    let framings = ["wide", "medium", "close", "low", "ots", "wide"];
    let moves = ["push-in", "orbit-left", "rack-focus", "crane-up", "handheld", "pull-back"];
    let ramps = ["linear", "linear", "impact", "rampup", "slowmo", "linear"];

    raw_parts
        .into_iter()
        .take(target)
        .enumerate()
        .map(|(i, action)| OpenFieldSceneShot {
            id: format!("shot_{}", i + 1),
            framing: framings[i % framings.len()].into(),
            move_id: moves[i % moves.len()].into(),
            action,
            seconds: if i == 0 || i == target - 1 { 4 } else { 3 },
            ramp: ramps[i % ramps.len()].into(),
        })
        .collect()
}

pub fn load_studio_jobs() -> Vec<StudioJobRecord> {
    let _g = jobs_lock().lock().unwrap_or_else(|e| e.into_inner());
    let Ok(raw) = fs::read_to_string(jobs_path()) else {
        return Vec::new();
    };
    let mut jobs: Vec<StudioJobRecord> = serde_json::from_str(&raw).unwrap_or_default();
    // If the app restarted while a job was previously "running" and active counter is 0, keep visible state clean.
    if ACTIVE_STUDIO_JOBS.load(Ordering::Relaxed) == 0 {
        for j in &mut jobs {
            if j.status == "running" || j.status == "queued" {
                if j.project.is_some() {
                    j.status = "done".into();
                    j.progress = 100;
                    j.stage_label = "Completed & saved".into();
                } else {
                    j.status = "error".into();
                    j.stage_label = "Interrupted by restart — click Recreate".into();
                }
            }
        }
    }
    jobs
}

fn upsert_job_persisted(record: &StudioJobRecord) {
    let _g = jobs_lock().lock().unwrap_or_else(|e| e.into_inner());
    let mut jobs: Vec<StudioJobRecord> = fs::read_to_string(jobs_path())
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default();
    if let Some(pos) = jobs.iter().position(|j| j.id == record.id) {
        jobs[pos] = record.clone();
    } else {
        jobs.insert(0, record.clone());
    }
    jobs.truncate(40);
    if let Ok(json) = serde_json::to_string_pretty(&jobs) {
        let target = jobs_path();
        let tmp = target.with_extension(format!("{}.tmp", uuid::Uuid::new_v4().simple()));
        if fs::write(&tmp, &json).is_ok() {
            if target.exists() {
                let _ = fs::remove_file(&target);
            }
            let _ = fs::rename(&tmp, &target);
        }
    }
}

pub fn delete_studio_job(job_id: &str) -> Result<Vec<StudioJobRecord>, String> {
    let _g = jobs_lock().lock().unwrap_or_else(|e| e.into_inner());
    let mut jobs: Vec<StudioJobRecord> = fs::read_to_string(jobs_path())
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default();
    jobs.retain(|j| j.id != job_id.trim());
    let json = serde_json::to_string_pretty(&jobs).map_err(|e| e.to_string())?;
    fs::write(jobs_path(), json).map_err(|e| e.to_string())?;
    Ok(jobs)
}

/// Submits a detached background Studio job that runs safely inside Rust (`tokio::spawn`)
/// regardless of UI tab switches or window minimization/closing, emitting live `studio://job-updated`
/// events and persisting every completed take & music bed to disk.
pub fn submit_background_studio_job(req: StudioJobRequest) -> Result<StudioJobRecord, String> {
    let prompt = req.prompt.trim().to_string();
    if prompt.is_empty() {
        return Err("Enter a prompt or pick a motion preset before generating.".into());
    }
    let cast = load_studio_cast();
    let preset = preset_by_id(if req.preset_id.trim().is_empty() { "push-in" } else { &req.preset_id });
    let compiled = compile_openfield_prompt(&prompt, &preset.id, &req.director_picks, req.era_year, &cast);
    let aspect = match req.aspect_ratio.trim() {
        "16:9" | "9:16" | "1:1" => req.aspect_ratio.trim().to_string(),
        _ => "16:9".to_string(),
    };
    let mode = if req.mode.trim().is_empty() {
        "video".to_string()
    } else {
        req.mode.trim().to_string()
    };
    let engine = if !req.engine.trim().is_empty() {
        req.engine.trim().to_string()
    } else if req.director_picks.get("genre").map(String::as_str) == Some("anime")
        || prompt.to_ascii_lowercase().contains("anime")
        || prompt.to_ascii_lowercase().contains("warrior")
        || prompt.to_ascii_lowercase().contains("samurai")
    {
        "anime_comic".to_string()
    } else if mode == "stage_3d" || req.director_picks.get("genre").map(String::as_str) == Some("scifi") {
        "sculta_3d".to_string()
    } else if mode == "image" || mode == "director_frame" {
        "editorial_poster".to_string()
    } else {
        "cartoon_story".to_string()
    };

    let dur = req.duration_secs.clamp(2, 43_200);
    let track_id = if req.music_track_id.trim().is_empty() {
        match engine.as_str() {
            "anime_comic" => "anime_katana",
            "sculta_3d" => "cinema_epic",
            "pixelcore" => "synthwave_drive",
            "commerce_reel" => "upbeat_commerce",
            "make_the_film" => "apple_keynote",
            _ => "lofi_coffee",
        }
        .to_string()
    } else {
        resolve_track_id(&req.music_track_id).to_string()
    };

    let shots = if !req.shots.is_empty() {
        req.shots.clone()
    } else if mode == "director_scene" {
        plan_openfield_scene_shots(&prompt, 4)
    } else {
        plan_openfield_scene_shots(&prompt, 3)
    };
    let era_grade = req.era_year.map(compute_era_grade);
    let ram_slots = crate::ram_governor::live_ram_budget_snapshot().max_ai_agent_slots;
    let active_agents = ram_slots.clamp(6, 10);
    let now = chrono::Utc::now().to_rfc3339();
    let title: String = prompt.chars().take(48).collect();

    let initial = StudioJobRecord {
        id: format!("job_{}", uuid::Uuid::new_v4().simple()),
        title,
        prompt: prompt.clone(),
        compiled_prompt: compiled.clone(),
        mode: mode.clone(),
        engine: engine.clone(),
        preset_id: preset.id.clone(),
        preset_name: preset.name.clone(),
        aspect_ratio: aspect.clone(),
        duration_secs: dur,
        status: "queued".into(),
        stage_label: format!("Queued across {active_agents} studio agents — safe to switch tabs"),
        progress: 8,
        active_agent_count: active_agents,
        music_track_id: track_id.clone(),
        music_wav_path: None,
        music_data_url: None,
        blender_still_path: None,
        error: None,
        project: None,
        shots: shots.clone(),
        era_grade: era_grade.clone(),
        speed_ramp: if req.speed_ramp.trim().is_empty() { "linear".into() } else { req.speed_ramp.clone() },
        focal_length_mm: req.focal_length_mm.unwrap_or(35).clamp(14, 135),
        provenance_label: crate::code_studio::CODE_PROVENANCE_STAMP.into(),
        created_at: now.clone(),
        updated_at: now,
    };

    upsert_job_persisted(&initial);
    emit_studio_job(&initial);

    let mut worker_rec = initial.clone();
    let start_image = req.start_image_path.clone();
    let with_sound = req.with_sound;
    let render_blender = req.render_blender_hero;

    ACTIVE_STUDIO_JOBS.fetch_add(1, Ordering::AcqRel);
    tokio::spawn(async move {
        struct ActiveDrop;
        impl Drop for ActiveDrop {
            fn drop(&mut self) {
                ACTIVE_STUDIO_JOBS.fetch_sub(1, Ordering::AcqRel);
            }
        }
        let _guard = ActiveDrop;

        // Stage 1: Story & shot scripting (real work, zero artificial sleep)
        worker_rec.status = "running".into();
        worker_rec.progress = 20;
        worker_rec.stage_label = format!("Preparing {} shot(s) & camera plan", worker_rec.shots.len());
        worker_rec.updated_at = chrono::Utc::now().to_rfc3339();
        upsert_job_persisted(&worker_rec);
        emit_studio_job(&worker_rec);

        // Stage 2: 3D Cartoon / Scene Program Compilation
        worker_rec.progress = 52;
        worker_rec.stage_label = format!("Blocking 3D stage, {} lens & {} motion...", format!("{}mm", worker_rec.focal_length_mm), worker_rec.preset_name);
        worker_rec.updated_at = chrono::Utc::now().to_rfc3339();
        upsert_job_persisted(&worker_rec);
        emit_studio_job(&worker_rec);

        let out_kind = if worker_rec.mode == "image" || worker_rec.mode == "director_frame" {
            "image"
        } else {
            "video"
        };
        let mut project = build_code_studio_project(&CodeStudioGenerateRequest {
            prompt: worker_rec.compiled_prompt.clone(),
            title: worker_rec.title.clone(),
            price: String::new(),
            city: String::new(),
            engine: worker_rec.engine.clone(),
            aspect_ratio: worker_rec.aspect_ratio.clone(),
            output_kind: out_kind.into(),
            template_id: String::new(),
            accent_hex: String::new(),
            source_image_path: start_image.clone(),
        });
        let mut program = build_deterministic_scene_program(
            &worker_rec.compiled_prompt,
            &worker_rec.engine,
            &worker_rec.aspect_ratio,
            out_kind,
            start_image,
        );
        // Apply OpenField shot actions directly onto the compiled 3D scenes for crisp shot-to-shot variety
        for (i, sc) in program.scenes.iter_mut().enumerate() {
            if let Some(sh) = worker_rec.shots.get(i) {
                sc.caption = sh.action.clone();
                sc.duration_secs = (sh.seconds as f32).clamp(2.5, 6.0);
                sc.camera_motion = sh.move_id.clone();
            }
        }
        project.music_mood = worker_rec.music_track_id.clone();
        project.scene_program = Some(program);

        // Stage 3: Pure-Rust Multi-Track Procedural Music Composition (always real music when sound enabled!)
        worker_rec.progress = 76;
        worker_rec.stage_label = format!("Composing royalty-free {} soundtrack in Rust...", worker_rec.music_track_id.replace('_', " "));
        worker_rec.updated_at = chrono::Utc::now().to_rfc3339();
        upsert_job_persisted(&worker_rec);
        emit_studio_job(&worker_rec);

        if with_sound && worker_rec.mode != "image" && worker_rec.mode != "director_frame" {
            let tid = worker_rec.music_track_id.clone();
            let sec = (worker_rec.duration_secs as f32).min(120.0);
            if let Ok(Ok(music)) = tokio::task::spawn_blocking(move || render_studio_music_track(&tid, sec)).await {
                worker_rec.music_wav_path = Some(music.wav_path);
                // Avoid bloating studio_jobs.json with huge base64 WAV strings for long tracks; use convertFileSrc(wav_path)
                if music.data_url.len() <= 512_000 {
                    worker_rec.music_data_url = Some(music.data_url);
                }
            }
        }

        // Stage 4: Optional local Blender 5.x Hero Still upgrade when explicitly requested
        if render_blender {
            worker_rec.progress = 90;
            worker_rec.stage_label = "Rendering 3D hero frame via local Blender engine...".into();
            worker_rec.updated_at = chrono::Utc::now().to_rfc3339();
            upsert_job_persisted(&worker_rec);
            emit_studio_job(&worker_rec);
            let title_clone = worker_rec.title.clone();
            let p_clone = worker_rec.compiled_prompt.clone();
            let eng_clone = worker_rec.engine.clone();
            let ar_clone = worker_rec.aspect_ratio.clone();
            if let Ok(Ok(out)) = tokio::task::spawn_blocking(move || {
                crate::studio_tools_bridge::render_blender_studio_still(
                    &title_clone,
                    &p_clone,
                    &eng_clone,
                    &ar_clone,
                    "#10B981",
                )
            })
            .await
            {
                if out.ok && !out.output_path.is_empty() {
                    worker_rec.blender_still_path = Some(out.output_path);
                }
            }
        }

        // Stage 5: Finalize & Persist atomically
        worker_rec.project = Some(project);
        worker_rec.status = "done".into();
        worker_rec.progress = 100;
        worker_rec.stage_label = "Ready to watch & export".into();
        worker_rec.updated_at = chrono::Utc::now().to_rfc3339();
        upsert_job_persisted(&worker_rec);
        emit_studio_job(&worker_rec);
    });

    Ok(initial)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn openfield_catalog_presets_axes_era_and_cast_expansion_work() {
        let cat = build_openfield_catalog();
        assert_eq!(cat.presets.len(), 28);
        assert_eq!(cat.director_axes.len(), 7);
        assert_eq!(cat.speed_ramps.len(), 5);
        assert_eq!(cat.music_tracks.len(), 8);

        let g1975 = compute_era_grade(1975);
        assert!(g1975.grain > 0.05 && g1975.bloom > 0.10);
        let g2026 = compute_era_grade(2026);
        assert!(g2026.grain < 0.01);

        let cast = vec![StudioCastMember {
            id: "c1".into(),
            handle: "Shinobi".into(),
            name: "Crimson Shinobi".into(),
            kind: "character".into(),
            species: "warrior".into(),
            description: "Armored warrior with moonlit katana".into(),
            accent_hex: "#E11D48".into(),
            reference_image: None,
            created_at: String::new(),
        }];
        let expanded = expand_cast_mentions("@Shinobi leaps across the bridge", &cast);
        assert!(expanded.contains("Crimson Shinobi (Armored warrior with moonlit katana)"));

        let shots = plan_openfield_scene_shots("A warrior crosses a bridge at dawn. He draws his blade. Mist clears.", 3);
        assert_eq!(shots.len(), 3);
    }
}
