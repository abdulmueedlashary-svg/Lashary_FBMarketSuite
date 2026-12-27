//! Pure-Code Cinema, Parametric 3D Studio & Lit Pixel Motion Engine (`code_studio.rs`).
//! Combines:
//! - `make-the-film` procedural 60fps kinetic video timelines (9:16, 1:1, 16:9)
//! - `Sculta` parametric 3D studio product meshes + `Jolteon` 3-point PBR studio lighting config
//! - `PixelCore` normal-mapped dynamic lighting 2D sprite scenes
//! - Distilled `BoneDry`/`Hullyeah` spring curves & auto-framing camera math
//! - Optional invisible `BlendRelay` auto-detection for local Blender 4.5+ upgrades
//! - Pure-Rust stereo music bed WAV synthesis
//! - **Mandatory `"Generated purely with code"` provenance stamp on EVERY output!**

use std::fs;
use std::path::{Path, PathBuf};

use serde::{Deserialize, Serialize};

use omniseller_core::constants::user_data_dir;

pub const CODE_PROVENANCE_STAMP: &str = "Generated purely with code";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CodeStudioSceneBeat {
    pub id: String,
    pub role: String, // "hook" | "hero" | "proof" | "cta"
    pub headline: String,
    pub subline: String,
    pub badge: String,
    pub duration_secs: f32,
    pub transition: String, // "blur_resolve" | "split_wipe" | "spring_orbit" | "pixel_sweep"
    pub camera_zoom: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScultaLightingRig {
    pub preset: String, // "obsidian_emerald" | "warm_editorial" | "studio_chrome" | "midnight_gold"
    pub key_light_hex: String,
    pub rim_light_hex: String,
    pub fill_light_hex: String,
    pub floor_gloss: f32,
    pub object_shape: String, // "pedestal_box" | "sleek_bottle" | "car_silhouette" | "phone_slab" | "sofa_block"
    pub orbit_speed: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CodeStudioProject {
    pub id: String,
    pub title: String,
    pub engine: String,       // "make_the_film" | "sculta_3d" | "pixelcore" | "editorial_poster"
    pub output_kind: String,  // "video" | "image"
    pub aspect_ratio: String, // "9:16" | "1:1" | "16:9"
    pub width: u32,
    pub height: u32,
    pub fps: u32,
    pub accent_hex: String,
    pub bg_hex: String,
    pub surface_hex: String,
    pub caption_style: String, // "bold_pop" | "editorial" | "lower_third" | "off"
    pub safe_zone: String,     // "clean" | "tiktok" | "reels" | "shorts"
    pub price_tag: String,
    pub cta_text: String,
    pub source_image_path: Option<String>,
    pub voiceover_script: String,
    pub music_mood: String, // "minimal_pulse" | "luxury_pad" | "upbeat_drop" | "off"
    pub viral_hook_score: u32,
    pub viral_hook_tips: Vec<String>,
    pub scenes: Vec<CodeStudioSceneBeat>,
    pub lighting: ScultaLightingRig,
    pub cover_variants: Vec<CoverThumbnailSpec>,
    pub platform_copy: PlatformCopyBundle,
    pub provenance_label: String, // ALWAYS "Generated purely with code"
    pub blender_relay_available: bool,
    #[serde(default)]
    pub scene_program: Option<crate::scene_program::SceneProgramV2>,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CoverThumbnailSpec {
    pub id: String,
    pub label: String,
    pub headline: String,
    pub accent_hex: String,
    pub layout: String, // "bold_corner" | "centered_hero"
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PlatformCopyBundle {
    pub facebook_marketplace: String,
    pub instagram_reels: String,
    pub youtube_shorts: String,
    pub tiktok: String,
    pub x_post: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ShowcaseTemplateCard {
    pub id: String,
    pub name: String,
    pub category: String,
    pub aspect_ratio: String,
    pub engine: String,
    pub output_kind: String,
    pub tagline: String,
    pub accent_hex: String,
    pub sample_headline: String,
    pub sample_price: String,
    pub sample_badge: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CodeStudioGenerateRequest {
    pub prompt: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub price: String,
    #[serde(default)]
    pub city: String,
    #[serde(default)]
    pub engine: String,
    #[serde(default)]
    pub aspect_ratio: String,
    #[serde(default)]
    pub output_kind: String,
    #[serde(default)]
    pub template_id: String,
    #[serde(default)]
    pub accent_hex: String,
    #[serde(default)]
    pub source_image_path: Option<String>,
}

/// Curated 10 multi-niche creative studio starters (Cartoon, Motion Explainer, Anime Comic,
/// YouTube Doc, 3D Studio, Music Visualizer, App Demo, PixelCore, Poster, Commerce Reel).
pub fn curated_showcase_templates() -> Vec<ShowcaseTemplateCard> {
    vec![
        ShowcaseTemplateCard {
            id: "cartoon_story".into(),
            name: "Cartoon Character Story".into(),
            category: "Cartoon".into(),
            aspect_ratio: "9:16".into(),
            engine: "cartoon_story".into(),
            output_kind: "video".into(),
            tagline: "Expressive vector characters with blinking eyes, speech bubbles & cozy scenes.".into(),
            accent_hex: "#E67E45".into(),
            sample_headline: "Morning at Whisker's Cafe".into(),
            sample_price: "Episode 1 • Animated Short".into(),
            sample_badge: "CARTOON".into(),
        },
        ShowcaseTemplateCard {
            id: "motion_explainer".into(),
            name: "Kinetic Motion Explainer".into(),
            category: "Motion Graphics".into(),
            aspect_ratio: "16:9".into(),
            engine: "motion_explainer".into(),
            output_kind: "video".into(),
            tagline: "Apple-keynote editorial motion graphics with charts, diagrams & crisp pacing.".into(),
            accent_hex: "#10B981".into(),
            sample_headline: "How Smart Workflows Scale".into(),
            sample_price: "3-Step Visual Guide".into(),
            sample_badge: "EXPLAINER".into(),
        },
        ShowcaseTemplateCard {
            id: "anime_comic".into(),
            name: "Anime & Comic Panels".into(),
            category: "Anime".into(),
            aspect_ratio: "9:16".into(),
            engine: "anime_comic".into(),
            output_kind: "video".into(),
            tagline: "Bold ink panels, halftone paper texture, speed lines & dramatic camera snaps.".into(),
            accent_hex: "#D97706".into(),
            sample_headline: "Midnight Rooftop Dash".into(),
            sample_price: "Chapter 01 • Comic Motion".into(),
            sample_badge: "COMIC".into(),
        },
        ShowcaseTemplateCard {
            id: "youtube_doc".into(),
            name: "Faceless Documentary".into(),
            category: "YouTube 16:9".into(),
            aspect_ratio: "16:9".into(),
            engine: "youtube_doc".into(),
            output_kind: "video".into(),
            tagline: "Editorial documentary timeline with warm photography plates & lower-thirds.".into(),
            accent_hex: "#0EA5E9".into(),
            sample_headline: "The Hidden History of Design".into(),
            sample_price: "Full Narrated Story".into(),
            sample_badge: "DOCUMENTARY".into(),
        },
        ShowcaseTemplateCard {
            id: "studio_3d_turntable".into(),
            name: "3D Studio Showcase".into(),
            category: "3D Studio".into(),
            aspect_ratio: "1:1".into(),
            engine: "sculta_3d".into(),
            output_kind: "video".into(),
            tagline: "Rotating studio geometry with natural 3-point lighting & floor reflection.".into(),
            accent_hex: "#10B981".into(),
            sample_headline: "Sculpted Titanium Showcase".into(),
            sample_price: "360° Studio Orbit".into(),
            sample_badge: "3D STUDIO".into(),
        },
        ShowcaseTemplateCard {
            id: "music_visualizer".into(),
            name: "Music & Lyric Visualizer".into(),
            category: "Music".into(),
            aspect_ratio: "1:1".into(),
            engine: "music_visualizer".into(),
            output_kind: "video".into(),
            tagline: "Audio-reactive beat bars, spectrum pulse & synced kinetic lyrics.".into(),
            accent_hex: "#38BDF8".into(),
            sample_headline: "Midnight Pulse Session".into(),
            sample_price: "124 BPM • Stereo Mix".into(),
            sample_badge: "MUSIC".into(),
        },
        ShowcaseTemplateCard {
            id: "ui_demo".into(),
            name: "App & SaaS Product Demo".into(),
            category: "Product Demo".into(),
            aspect_ratio: "16:9".into(),
            engine: "ui_demo".into(),
            output_kind: "video".into(),
            tagline: "Crisp software launch reel with floating cards, callouts & clean focus moves.".into(),
            accent_hex: "#10B981".into(),
            sample_headline: "Meet Your New Workspace".into(),
            sample_price: "Launch Film • 60fps".into(),
            sample_badge: "APP DEMO".into(),
        },
        ShowcaseTemplateCard {
            id: "pixelcore_promo".into(),
            name: "Lit Pixel Motion Loop".into(),
            category: "Pixel Art".into(),
            aspect_ratio: "1:1".into(),
            engine: "pixelcore".into(),
            output_kind: "video".into(),
            tagline: "Dynamic normal-mapped pixel art with sweeping directional light.".into(),
            accent_hex: "#06B6D4".into(),
            sample_headline: "Arcade Quest Loop".into(),
            sample_price: "8-Bit Lit Sprite Scene".into(),
            sample_badge: "PIXEL LIT".into(),
        },
        ShowcaseTemplateCard {
            id: "flash_deal_poster".into(),
            name: "Editorial Promo Poster".into(),
            category: "HD Image".into(),
            aspect_ratio: "1:1".into(),
            engine: "editorial_poster".into(),
            output_kind: "image".into(),
            tagline: "Crisp high-contrast graphic card for YouTube thumbnails, Instagram & launches.".into(),
            accent_hex: "#E11D48".into(),
            sample_headline: "Weekend Studio Edition".into(),
            sample_price: "High-Res 1080×1080 PNG".into(),
            sample_badge: "POSTER".into(),
        },
        ShowcaseTemplateCard {
            id: "commerce_reel".into(),
            name: "Commerce & Listing Reel".into(),
            category: "Commerce".into(),
            aspect_ratio: "9:16".into(),
            engine: "commerce_reel".into(),
            output_kind: "video".into(),
            tagline: "High-converting vertical reel for vehicles, furniture, property & local services.".into(),
            accent_hex: "#10B981".into(),
            sample_headline: "2023 Honda Accord Sport".into(),
            sample_price: "$24,900 • Clean Title".into(),
            sample_badge: "COMMERCE".into(),
        },
    ]
}

/// Invisibly checks if Blender (4.x / 5.x or PATH) is installed on this PC so `BlendRelay`
/// high-craft 3D exports can upgrade scenes silently without ever requiring Blender!
pub fn detect_local_blender() -> Option<PathBuf> {
    crate::studio_tools_bridge::detect_local_blender_dynamic().map(|(p, _)| p)
}

pub fn score_viral_hook(headline: &str, price: &str, cta: &str) -> (u32, Vec<String>) {
    let mut score: i32 = 62;
    let mut tips = Vec::new();
    let words = headline.split_whitespace().count();
    if (3..=8).contains(&words) {
        score += 14;
    } else {
        tips.push("Keep your opening hook tight (3–8 words) so viewers read it in under 1.5s.".into());
    }
    if headline.chars().any(|c| c.is_ascii_digit()) || !price.trim().is_empty() {
        score += 11;
    } else {
        tips.push("Add a concrete number or price anchor to lift tap-through rate.".into());
    }
    let lower = headline.to_ascii_lowercase();
    if ["new", "drop", "today", "clean", "custom", "save", "off", "free", "top", "best", "ways", "secret"]
        .iter()
        .any(|k| lower.contains(k))
    {
        score += 8;
    }
    if !cta.trim().is_empty() {
        score += 5;
    } else {
        tips.push("Include a direct next step like 'Message now for pickup' or 'Comment INFO'.".into());
    }
    if tips.is_empty() {
        tips.push("Strong 2-second hook cadence — ready for Reels, Shorts & TikTok.".into());
    }
    (score.clamp(45, 99) as u32, tips)
}

fn dims_for_ratio(ratio: &str) -> (u32, u32) {
    match ratio {
        "1:1" => (1080, 1080),
        "16:9" => (1920, 1080),
        _ => (1080, 1920),
    }
}

/// Generates a complete, deterministic, 60fps-ready `CodeStudioProject` spec (video, 3D turntable,
/// PixelCore loop, or HD editorial poster) with mandatory `"Generated purely with code"` provenance.
pub fn build_code_studio_project(req: &CodeStudioGenerateRequest) -> CodeStudioProject {
    let tpl = curated_showcase_templates()
        .into_iter()
        .find(|t| t.id.eq_ignore_ascii_case(req.template_id.trim()));

    let prompt_lower = req.prompt.to_ascii_lowercase();
    let engine = if !req.engine.trim().is_empty() {
        req.engine.trim().to_ascii_lowercase()
    } else if let Some(ref t) = tpl {
        t.engine.clone()
    } else if prompt_lower.contains("pixel") || prompt_lower.contains("8-bit") || prompt_lower.contains("retro") {
        "pixelcore".into()
    } else if prompt_lower.contains("3d") || prompt_lower.contains("turntable") || prompt_lower.contains("pedestal") {
        "sculta_3d".into()
    } else if prompt_lower.contains("poster") || prompt_lower.contains("thumbnail") || prompt_lower.contains("image") {
        "editorial_poster".into()
    } else {
        "make_the_film".into()
    };

    let output_kind = if !req.output_kind.trim().is_empty() {
        req.output_kind.trim().to_ascii_lowercase()
    } else if engine == "editorial_poster" {
        "image".into()
    } else if let Some(ref t) = tpl {
        t.output_kind.clone()
    } else {
        "video".into()
    };

    let aspect_ratio = if !req.aspect_ratio.trim().is_empty() {
        req.aspect_ratio.trim().to_string()
    } else if let Some(ref t) = tpl {
        t.aspect_ratio.clone()
    } else if prompt_lower.contains("16:9") || prompt_lower.contains("youtube") && !prompt_lower.contains("short") {
        "16:9".into()
    } else if prompt_lower.contains("1:1") || prompt_lower.contains("square") {
        "1:1".into()
    } else {
        "9:16".into()
    };
    let (width, height) = dims_for_ratio(&aspect_ratio);

    let title = if !req.title.trim().is_empty() {
        req.title.trim().to_string()
    } else if !req.prompt.trim().is_empty() {
        req.prompt
            .trim()
            .split(['.', '\n', '!'])
            .next()
            .unwrap_or("Featured Showcase")
            .chars()
            .take(48)
            .collect::<String>()
            .trim()
            .to_string()
    } else if let Some(ref t) = tpl {
        t.sample_headline.clone()
    } else {
        "Featured Showcase Drop".into()
    };

    let is_commerce = !req.price.trim().is_empty()
        || !req.city.trim().is_empty()
        || req.template_id.eq_ignore_ascii_case("commerce_reel")
        || prompt_lower.contains("for sale")
        || prompt_lower.contains("marketplace")
        || prompt_lower.contains("sofa")
        || prompt_lower.contains("dealership")
        || prompt_lower.contains("pickup");

    let price_tag = if !req.price.trim().is_empty() {
        req.price.trim().to_string()
    } else if let Some(ref t) = tpl {
        t.sample_price.clone()
    } else if is_commerce {
        "Available Today".into()
    } else {
        String::new()
    };

    let city_tag = if !req.city.trim().is_empty() {
        format!("Local pickup in {}", req.city.trim())
    } else if is_commerce {
        "Fast local pickup & delivery".into()
    } else {
        "Rendered smoothly with pure code".into()
    };

    let accent_hex = if !req.accent_hex.trim().is_empty() {
        req.accent_hex.trim().to_string()
    } else if let Some(ref t) = tpl {
        t.accent_hex.clone()
    } else {
        "#10B981".into()
    };

    let cta_text = if is_commerce {
        "Message now for details".to_string()
    } else {
        "Watch & share the full story".to_string()
    };
    let (viral_hook_score, viral_hook_tips) = score_viral_hook(&title, &price_tag, &cta_text);

    let scene_program = crate::scene_program::build_deterministic_scene_program(
        if req.prompt.trim().is_empty() { &title } else { &req.prompt },
        &req.engine,
        &aspect_ratio,
        &output_kind,
        req.source_image_path.clone(),
    );

    let object_shape = if prompt_lower.contains("car") || prompt_lower.contains("truck") || prompt_lower.contains("vehicle") {
        "car_silhouette"
    } else if prompt_lower.contains("sofa") || prompt_lower.contains("couch") || prompt_lower.contains("furniture") {
        "sofa_block"
    } else if prompt_lower.contains("phone") || prompt_lower.contains("laptop") || prompt_lower.contains("iphone") {
        "phone_slab"
    } else if prompt_lower.contains("bottle") || prompt_lower.contains("perfume") || prompt_lower.contains("watch") {
        "sleek_bottle"
    } else {
        "pedestal_box"
    };

    let primary_transition = match engine.as_str() {
        "sculta_3d" => "spring_orbit",
        "pixelcore" => "pixel_sweep",
        _ => "blur_resolve",
    };

    let scenes = vec![
        CodeStudioSceneBeat {
            id: "beat_hook".into(),
            role: "hook".into(),
            headline: title.clone(),
            subline: "Stop scrolling — look at this detail.".into(),
            badge: tpl.as_ref().map(|t| t.sample_badge.clone()).unwrap_or_else(|| "FEATURED".into()),
            duration_secs: 2.6,
            transition: primary_transition.into(),
            camera_zoom: 1.08,
        },
        CodeStudioSceneBeat {
            id: "beat_hero".into(),
            role: "hero".into(),
            headline: price_tag.clone(),
            subline: city_tag.clone(),
            badge: "VERIFIED QUALITY".into(),
            duration_secs: 3.2,
            transition: "split_wipe".into(),
            camera_zoom: 1.0,
        },
        CodeStudioSceneBeat {
            id: "beat_cta".into(),
            role: "cta".into(),
            headline: cta_text.clone(),
            subline: "Reply 'INFO' or tap message before it's gone.".into(),
            badge: "READY TODAY".into(),
            duration_secs: 2.8,
            transition: "blur_resolve".into(),
            camera_zoom: 1.04,
        },
    ];

    let voiceover_script = if is_commerce {
        format!("{title}... {price_tag}. {city_tag}. {cta_text}.")
    } else {
        scene_program.voiceover_script.clone()
    };

    let lighting = ScultaLightingRig {
        preset: "obsidian_emerald".into(),
        key_light_hex: "#FFFFFF".into(),
        rim_light_hex: accent_hex.clone(),
        fill_light_hex: "#94A3B8".into(),
        floor_gloss: 0.72,
        object_shape: object_shape.into(),
        orbit_speed: 0.55,
    };

    let cover_variants = vec![
        CoverThumbnailSpec {
            id: "cover_a".into(),
            label: "Cover A — Bold Hook".into(),
            headline: title.clone(),
            accent_hex: accent_hex.clone(),
            layout: "centered_hero".into(),
        },
        CoverThumbnailSpec {
            id: "cover_b".into(),
            label: "Cover B — Price Anchor".into(),
            headline: format!("{price_tag} • {title}"),
            accent_hex: "#F59E0B".into(),
            layout: "bold_corner".into(),
        },
    ];

    let platform_copy = PlatformCopyBundle {
        facebook_marketplace: format!("{title} — {price_tag}\n{city_tag}. Clean condition, ready for inspection. Message for quick pickup!"),
        instagram_reels: format!("{title} ✨ {price_tag}\n{city_tag}. Comment 'INFO' and we'll DM you full details right away.\n\n#localdeals #featured #showcase #reels"),
        youtube_shorts: format!("{title} | {price_tag} — {city_tag}. Subscribe for daily drops and insider deals!"),
        tiktok: format!("Wait until you see this 👀 {title} ({price_tag}) — {city_tag}. Drop a comment to claim! #fyp #deals #showcase"),
        x_post: format!("{title} — {price_tag}. {city_tag}. DM to reserve today. #deals"),
    };

    CodeStudioProject {
        id: uuid::Uuid::new_v4().to_string(),
        title,
        engine,
        output_kind,
        aspect_ratio,
        width,
        height,
        fps: 60,
        accent_hex,
        bg_hex: "#0D0F12".into(),
        surface_hex: "#151920".into(),
        caption_style: "editorial".into(),
        safe_zone: "clean".into(),
        price_tag,
        cta_text,
        source_image_path: req.source_image_path.clone(),
        voiceover_script,
        music_mood: "minimal_pulse".into(),
        viral_hook_score,
        viral_hook_tips,
        scenes,
        lighting,
        cover_variants,
        platform_copy,
        provenance_label: CODE_PROVENANCE_STAMP.into(),
        blender_relay_available: detect_local_blender().is_some(),
        scene_program: Some(scene_program),
        created_at: chrono::Utc::now().to_rfc3339(),
    }
}

/// Synthesizes a genuine multi-track royalty-free procedural music bed WAV in pure Rust
/// (delegating to `openfield_music.rs` 8-track studio engine — zero external downloads!).
pub fn synthesize_studio_music_wav(mood: &str, duration_secs: f32) -> Result<String, String> {
    let rendered = crate::openfield_music::render_studio_music_track(mood, duration_secs)?;
    Ok(rendered.wav_path)
}

/// Persists a Creator Studio exported media file (`.mp4`, `.webm`, `.png`) from base64
/// into `%LOCALAPPDATA%\Lashary\OmniSeller\creator_studio\exports\` and logs it in the library.
pub fn save_creator_export_file(
    title: &str,
    ext: &str,
    base64_data: &str,
) -> Result<String, String> {
    use base64::engine::general_purpose::STANDARD as B64;
    use base64::Engine;

    let clean_ext = match ext.trim().to_ascii_lowercase().as_str() {
        "mp4" => "mp4",
        "webm" => "webm",
        "png" => "png",
        "jpg" | "jpeg" => "jpg",
        _ => "mp4",
    };
    let payload = base64_data
        .split_once(',')
        .map(|(_, b)| b)
        .unwrap_or(base64_data);
    let raw = B64
        .decode(payload.trim())
        .map_err(|e| format!("Invalid media export encoding: {e}"))?;
    if raw.len() < 64 {
        return Err("Exported media file was empty.".into());
    }
    let out_dir = user_data_dir().join("creator_studio").join("exports");
    fs::create_dir_all(&out_dir).map_err(|e| format!("Export folder error: {e}"))?;
    let slug: String = title
        .chars()
        .map(|c| if c.is_ascii_alphanumeric() { c.to_ascii_lowercase() } else { '_' })
        .take(28)
        .collect();
    let file_name = format!(
        "{}_{}.{clean_ext}",
        if slug.trim_matches('_').is_empty() { "marketdesk_clip" } else { slug.trim_matches('_') },
        chrono::Utc::now().format("%Y%m%d_%H%M%S")
    );
    let out_path = out_dir.join(file_name);
    fs::write(&out_path, raw).map_err(|e| format!("Could not save export: {e}"))?;
    Ok(out_path.to_string_lossy().to_string())
}

pub fn list_creator_exports() -> Vec<serde_json::Value> {
    let dir = user_data_dir().join("creator_studio").join("exports");
    let Ok(entries) = fs::read_dir(&dir) else {
        return Vec::new();
    };
    let mut items: Vec<(std::time::SystemTime, serde_json::Value)> = entries
        .flatten()
        .filter_map(|e| {
            let p = e.path();
            if !p.is_file() {
                return None;
            }
            let meta = e.metadata().ok()?;
            let modified = meta.modified().unwrap_or(std::time::SystemTime::UNIX_EPOCH);
            let ext = p.extension().and_then(|x| x.to_str()).unwrap_or("").to_ascii_lowercase();
            let kind = if matches!(ext.as_str(), "png" | "jpg" | "jpeg" | "webp") {
                "image"
            } else {
                "video"
            };
            Some((
                modified,
                serde_json::json!({
                    "name": p.file_name().and_then(|s| s.to_str()).unwrap_or(""),
                    "path": p.to_string_lossy().to_string(),
                    "ext": ext,
                    "kind": kind,
                    "sizeBytes": meta.len(),
                    "provenanceLabel": CODE_PROVENANCE_STAMP,
                }),
            ))
        })
        .collect();
    items.sort_by(|a, b| b.0.cmp(&a.0));
    items.into_iter().take(48).map(|(_, v)| v).collect()
}

pub fn delete_creator_export(path_str: &str) -> Result<(), String> {
    let p = Path::new(path_str.trim());
    let allowed_root = user_data_dir().join("creator_studio");
    let canon_root = fs::canonicalize(&allowed_root).unwrap_or(allowed_root);
    let canon_target = fs::canonicalize(p).map_err(|_| "Export file not found.".to_string())?;
    if !canon_target.starts_with(&canon_root) {
        return Err("Refused to delete file outside Creator Studio exports.".into());
    }
    fs::remove_file(canon_target).map_err(|e| format!("Could not remove export: {e}"))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn builds_code_studio_projects_with_mandatory_provenance_stamp() {
        let templates = curated_showcase_templates();
        assert_eq!(templates.len(), 10);

        let proj = build_code_studio_project(&CodeStudioGenerateRequest {
            prompt: "Create a 9:16 promo video for my Italian Leather Sofa".into(),
            title: "Italian Leather Sofa".into(),
            price: "$680".into(),
            city: "Dallas, TX".into(),
            engine: String::new(),
            aspect_ratio: String::new(),
            output_kind: String::new(),
            template_id: String::new(),
            accent_hex: String::new(),
            source_image_path: None,
        });
        assert_eq!(proj.provenance_label, "Generated purely with code");
        assert_eq!(proj.aspect_ratio, "9:16");
        assert_eq!(proj.width, 1080);
        assert_eq!(proj.height, 1920);
        assert_eq!(proj.scenes.len(), 3);
        assert!(proj.viral_hook_score >= 60);

        let px = build_code_studio_project(&CodeStudioGenerateRequest {
            prompt: "Make a retro pixel art sprite showcase".into(),
            title: String::new(),
            price: String::new(),
            city: String::new(),
            engine: String::new(),
            aspect_ratio: String::new(),
            output_kind: String::new(),
            template_id: String::new(),
            accent_hex: String::new(),
            source_image_path: None,
        });
        assert_eq!(px.engine, "pixelcore");
        assert_eq!(px.provenance_label, "Generated purely with code");
    }
}
