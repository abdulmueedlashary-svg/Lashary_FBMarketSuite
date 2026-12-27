//! True LLM-Compiled Generative Scene Program v2 (`scene_program.rs`).
//! Powers MarketDesk's blank-first live-drawing creative canvas across ALL 8 creative modes:
//! - `cartoon_story`: Expressive procedural vector characters (blinking, lip-sync, poses, speech bubbles)
//! - `motion_explainer`: Motion-Canvas / Hyperframes / Shotcraft kinetic diagrams & explainers
//! - `anime_comic`: Bold ink-panel comic frames with dynamic speed lines & camera pushes
//! - `youtube_doc`: Editorial faceless documentary timelines with lower-thirds & photo plates
//! - `studio_3d`: Multi-geometry 3D Studio turntables & logo stings with natural 3-point lighting
//! - `music_visualizer`: Audio-reactive beat bars, spectrum rings, and lyric kinetic typography
//! - `ui_demo`: Crisp product/app showcase motion graphics
//! - `commerce_reel`: High-converting Marketplace & e-commerce reels (ONLY when commerce is requested!)

use serde::{Deserialize, Serialize};
use serde_json::Value;

use omniseller_core::db::Database;

use crate::code_studio::{PlatformCopyBundle, CODE_PROVENANCE_STAMP};
use crate::ruflo_swarm::{agent_color, emit_swarm_cursor, run_ruflo_swarm_turn_opts, SwarmCursorEvent};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScenePalette {
    pub background_hex: String,
    pub surface_hex: String,
    pub primary_hex: String,
    pub secondary_hex: String,
    pub text_hex: String,
    pub sky_top_hex: String,
    pub sky_bottom_hex: String,
    pub ground_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CartoonActorSpec {
    pub id: String,
    pub name: String,
    pub species: String, // "cat" | "dog" | "fox" | "human" | "robot_cute" | "owl" | "bear"
    pub primary_hex: String,
    pub accent_hex: String,
    pub x: f32, // 0.0..=1.0
    pub y: f32, // 0.0..=1.0
    pub scale: f32,
    pub pose: String,       // "idle" | "wave" | "walk" | "jump" | "present" | "sit"
    pub expression: String, // "happy" | "surprised" | "shy" | "excited" | "thinking" | "talking"
    pub speech_bubble: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ScenePropSpec {
    pub id: String,
    pub kind: String, // "coffee_cup" | "shop_awning" | "sun" | "clouds" | "hills" | "city_skyline" | "laptop" | "chart_bars" | "rocket" | "stars" | "sparkles_subtle" | "speech_card" | "product_pedestal" | "image_frame"
    pub label: String,
    pub x: f32,
    pub y: f32,
    pub scale: f32,
    pub color_hex: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GenerativeScene {
    pub id: String,
    pub title: String,
    pub caption: String,
    pub badge: String,
    pub narration: String,
    pub duration_secs: f32,
    pub backdrop_style: String, // "warm_daylight" | "golden_sunset" | "cozy_cafe" | "night_sky" | "editorial_graphite" | "warm_paper" | "comic_halftone" | "studio_3d"
    pub camera_motion: String,  // "gentle_push" | "pan_right" | "orbit" | "comic_snap" | "steady"
    pub object_3d_shape: String, // "none" | "sleek_phone" | "product_box" | "car_silhouette" | "sofa_modern" | "logo_emblem" | "sphere_cluster"
    pub actors: Vec<CartoonActorSpec>,
    pub props: Vec<ScenePropSpec>,
    pub source_image_url: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct LiveDrawingOp {
    pub step_index: usize,
    pub agent_name: String, // "Aria" | "Kira" | "Nova" | "Atlas" | "Milo"
    pub color_hex: String,
    pub scene_index: usize,
    pub target_x: f32, // 0.0..=1.0 exact canvas anchor
    pub target_y: f32, // 0.0..=1.0 exact canvas anchor
    pub op_kind: String, // "backdrop" | "actor" | "prop" | "typography" | "lighting" | "audio"
    pub label: String,
    pub code_line: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SceneProgramV2 {
    pub id: String,
    pub title: String,
    pub prompt: String,
    pub niche: String,
    #[serde(default)]
    pub world_preset: String,
    #[serde(default)]
    pub tool_pipeline: String,
    pub output_kind: String, // "video" | "image"
    pub aspect_ratio: String,
    pub width: u32,
    pub height: u32,
    pub fps: u32,
    pub palette: ScenePalette,
    pub voiceover_script: String,
    pub music_mood: String,
    pub bpm: u32,
    pub scenes: Vec<GenerativeScene>,
    pub drawing_ops: Vec<LiveDrawingOp>,
    pub source_code_preview: String,
    pub platform_copy: PlatformCopyBundle,
    pub provenance_label: String,
    pub created_at: String,
}

pub fn detect_creative_niche(prompt: &str, explicit_style: &str) -> String {
    let exp = explicit_style.trim().to_ascii_lowercase();
    if matches!(
        exp.as_str(),
        "cartoon_story"
            | "motion_explainer"
            | "anime_comic"
            | "youtube_doc"
            | "studio_3d"
            | "music_visualizer"
            | "ui_demo"
            | "pixelcore"
            | "commerce_reel"
    ) {
        return exp;
    }
    let lower = prompt.to_ascii_lowercase();
    if lower.contains("cartoon")
        || lower.contains("character")
        || lower.contains("story")
        || lower.contains("cat")
        || lower.contains("dog")
        || lower.contains("fox")
        || lower.contains("kids")
        || lower.contains("mascot")
        || lower.contains("animated")
    {
        "cartoon_story".into()
    } else if lower.contains("anime") || lower.contains("comic") || lower.contains("manga") {
        "anime_comic".into()
    } else if lower.contains("3d")
        || lower.contains("turntable")
        || lower.contains("sculpt")
        || lower.contains("logo sting")
        || lower.contains("pedestal")
    {
        "studio_3d".into()
    } else if lower.contains("pixel") || lower.contains("8-bit") || lower.contains("retro") {
        "pixelcore".into()
    } else if lower.contains("music")
        || lower.contains("visualizer")
        || lower.contains("lyric")
        || lower.contains("beat")
        || lower.contains("song")
    {
        "music_visualizer".into()
    } else if lower.contains("documentary")
        || lower.contains("faceless")
        || lower.contains("history")
        || lower.contains("facts")
        || lower.contains("youtube")
    {
        "youtube_doc".into()
    } else if lower.contains("app demo")
        || lower.contains("saas")
        || lower.contains("software")
        || lower.contains("ui demo")
        || lower.contains("explainer")
        || lower.contains("motion")
    {
        "motion_explainer".into()
    } else if lower.contains("sofa")
        || lower.contains("marketplace")
        || lower.contains("for sale")
        || lower.contains("price")
        || lower.contains("listing")
        || lower.contains("dealership")
        || lower.contains("pickup")
    {
        "commerce_reel".into()
    } else {
        "motion_explainer".into()
    }
}

fn infer_species(prompt: &str) -> String {
    let l = prompt.to_ascii_lowercase();
    if l.contains("cat") || l.contains("kitten") {
        "cat".into()
    } else if l.contains("dog") || l.contains("puppy") {
        "dog".into()
    } else if l.contains("fox") {
        "fox".into()
    } else if l.contains("owl") || l.contains("bird") {
        "owl".into()
    } else if l.contains("bear") || l.contains("panda") {
        "bear".into()
    } else if l.contains("robot") || l.contains("bot") {
        "robot_cute".into()
    } else if l.contains("soldier")
        || l.contains("roman")
        || l.contains("knight")
        || l.contains("scientist")
        || l.contains("doctor")
        || l.contains("barista")
        || l.contains("worker")
        || l.contains("man")
        || l.contains("woman")
        || l.contains("boy")
        || l.contains("girl")
        || l.contains("king")
        || l.contains("history")
        || l.contains("bridge")
    {
        "human".into()
    } else {
        "human".into()
    }
}

fn clean_story_title(prompt: &str, niche: &str) -> String {
    let trimmed = prompt
        .trim()
        .trim_start_matches("/cartoon")
        .trim_start_matches("/video")
        .trim_start_matches("/3d")
        .trim_start_matches("/motion")
        .trim_start_matches("/image")
        .trim();
    let stripped = trimmed
        .replace("i want to make a ", "")
        .replace("I want to make a ", "")
        .replace("make me a ", "")
        .replace("create a ", "")
        .replace("generate a ", "")
        .replace("make a ", "")
        .trim()
        .to_string();
    if stripped.len() >= 4 && !stripped.eq_ignore_ascii_case("cartoon video") && !stripped.eq_ignore_ascii_case("video") && !stripped.eq_ignore_ascii_case("3d") {
        let mut chars = stripped.chars();
        let cap = match chars.next() {
            Some(c) => format!("{}{}", c.to_uppercase(), chars.as_str()),
            None => stripped,
        };
        return cap.chars().take(54).collect();
    }
    match niche {
        "cartoon_story" => "Morning at Whisker's Cafe".into(),
        "anime_comic" => "Midnight Rooftop Dash".into(),
        "studio_3d" => "Sculpted Studio Showcase".into(),
        "pixelcore" => "Neon Arcade Loop".into(),
        "music_visualizer" => "Pulse & Rhythm Visualizer".into(),
        "youtube_doc" => "How Everyday Genius Works".into(),
        "commerce_reel" => "Featured Studio Drop".into(),
        _ => "Kinetic Story Explainer".into(),
    }
}

fn natural_palette_for_niche(niche: &str) -> ScenePalette {
    match niche {
        "cartoon_story" => ScenePalette {
            background_hex: "#1c2430".into(),
            surface_hex: "#273242".into(),
            primary_hex: "#e98a52".into(),   // Warm terracotta-apricot
            secondary_hex: "#5eb890".into(), // Soft sage
            text_hex: "#fbf7f0".into(),
            sky_top_hex: "#4b79a1".into(),
            sky_bottom_hex: "#f6d3a8".into(),
            ground_hex: "#52796f".into(),
        },
        "anime_comic" => ScenePalette {
            background_hex: "#161822".into(),
            surface_hex: "#222636".into(),
            primary_hex: "#e65c5c".into(),
            secondary_hex: "#f2c14e".into(),
            text_hex: "#f7f5f0".into(),
            sky_top_hex: "#1d2642".into(),
            sky_bottom_hex: "#7c4b69".into(),
            ground_hex: "#232738".into(),
        },
        "youtube_doc" => ScenePalette {
            background_hex: "#141518".into(),
            surface_hex: "#1d2026".into(),
            primary_hex: "#d9a45b".into(), // Warm documentary amber
            secondary_hex: "#8ca4b8".into(),
            text_hex: "#f2efe9".into(),
            sky_top_hex: "#181c24".into(),
            sky_bottom_hex: "#2a313e".into(),
            ground_hex: "#1a1d22".into(),
        },
        "studio_3d" => ScenePalette {
            background_hex: "#121316".into(),
            surface_hex: "#1b1d22".into(),
            primary_hex: "#10b981".into(),
            secondary_hex: "#cbd5e1".into(),
            text_hex: "#f4f5f7".into(),
            sky_top_hex: "#121316".into(),
            sky_bottom_hex: "#1e222a".into(),
            ground_hex: "#181b20".into(),
        },
        "music_visualizer" => ScenePalette {
            background_hex: "#111216".into(),
            surface_hex: "#1a1d24".into(),
            primary_hex: "#e07a5f".into(),
            secondary_hex: "#81b29a".into(),
            text_hex: "#f4f1de".into(),
            sky_top_hex: "#131620".into(),
            sky_bottom_hex: "#212636".into(),
            ground_hex: "#161922".into(),
        },
        _ => ScenePalette {
            background_hex: "#141518".into(),
            surface_hex: "#1c1e23".into(),
            primary_hex: "#10b981".into(),
            secondary_hex: "#94a3b8".into(),
            text_hex: "#f2f4f7".into(),
            sky_top_hex: "#14161a".into(),
            sky_bottom_hex: "#20252d".into(),
            ground_hex: "#181a1f".into(),
        },
    }
}

pub fn build_drawing_ops_and_code(
    title: &str,
    niche: &str,
    scenes: &[GenerativeScene],
) -> (Vec<LiveDrawingOp>, String) {
    let mut ops: Vec<LiveDrawingOp> = Vec::new();
    let mut code = String::new();
    code.push_str(&format!(
        "// SceneProgram v2 — {title} ({niche})\nconst timeline = createSceneProgram({{ fps: 30, style: '{niche}' }});\n\n"
    ));

    let mut step = 0usize;
    for (si, sc) in scenes.iter().enumerate() {
        code.push_str(&format!(
            "timeline.scene('{id}', {{ duration: {dur:.1}, backdrop: '{bd}', camera: '{cam}' }});\n",
            id = sc.id,
            dur = sc.duration_secs,
            bd = sc.backdrop_style,
            cam = sc.camera_motion
        ));
        ops.push(LiveDrawingOp {
            step_index: step,
            agent_name: "Kira".into(),
            color_hex: agent_color("Kira"),
            scene_index: si,
            target_x: 0.24,
            target_y: 0.22,
            op_kind: "backdrop".into(),
            label: format!("Painting {} backdrop", sc.backdrop_style.replace('_', " ")),
            code_line: format!("paintBackdrop('{}', camera='{}')", sc.backdrop_style, sc.camera_motion),
        });
        step += 1;

        for prop in sc.props.iter().take(3) {
            let line = format!(
                "  drawProp('{}', {{ x: {:.2}, y: {:.2}, scale: {:.2} }});",
                prop.kind, prop.x, prop.y, prop.scale
            );
            code.push_str(&line);
            code.push('\n');
            ops.push(LiveDrawingOp {
                step_index: step,
                agent_name: "Atlas".into(),
                color_hex: agent_color("Atlas"),
                scene_index: si,
                target_x: prop.x.clamp(0.14, 0.86),
                target_y: prop.y.clamp(0.18, 0.82),
                op_kind: "prop".into(),
                label: format!("Placing {}", prop.label),
                code_line: line.trim().to_string(),
            });
            step += 1;
        }

        for actor in sc.actors.iter().take(2) {
            let line = format!(
                "  rigActor('{}', {{ species: '{}', pose: '{}', expr: '{}' }});",
                actor.name, actor.species, actor.pose, actor.expression
            );
            code.push_str(&line);
            code.push('\n');
            ops.push(LiveDrawingOp {
                step_index: step,
                agent_name: "Nova".into(),
                color_hex: agent_color("Nova"),
                scene_index: si,
                target_x: actor.x.clamp(0.16, 0.84),
                target_y: actor.y.clamp(0.24, 0.78),
                op_kind: "actor".into(),
                label: format!("Rigging {} ({})", actor.name, actor.pose),
                code_line: line.trim().to_string(),
            });
            step += 1;
        }

        let text_line = format!("  setTypography({:?}, caption={:?});", sc.title, sc.caption);
        code.push_str(&text_line);
        code.push('\n');
        ops.push(LiveDrawingOp {
            step_index: step,
            agent_name: "Milo".into(),
            color_hex: agent_color("Milo"),
            scene_index: si,
            target_x: 0.48,
            target_y: 0.16,
            op_kind: "typography".into(),
            label: format!("Setting '{}'", sc.title.chars().take(24).collect::<String>()),
            code_line: text_line.trim().to_string(),
        });
        step += 1;
    }

    ops.push(LiveDrawingOp {
        step_index: step,
        agent_name: "Aria".into(),
        color_hex: agent_color("Aria"),
        scene_index: scenes.len().saturating_sub(1),
        target_x: 0.50,
        target_y: 0.84,
        op_kind: "audio".into(),
        label: "Syncing voiceover & studio audio".into(),
        code_line: "muxAudioTrack(ariaVoice, musicBed)".into(),
    });
    (ops, code)
}

/// Builds a rich deterministic non-commerce-locked `SceneProgramV2` immediately (used as instant base
/// or refined directly by LLM output — ZERO hardcoded Marketplace sofa strings!).
pub fn build_deterministic_scene_program(
    prompt: &str,
    explicit_style: &str,
    aspect_ratio: &str,
    output_kind: &str,
    source_image_url: Option<String>,
) -> SceneProgramV2 {
    let niche = detect_creative_niche(prompt, explicit_style);
    let title = clean_story_title(prompt, &niche);
    let ratio = match aspect_ratio.trim() {
        "1:1" => "1:1",
        "16:9" => "16:9",
        _ => "9:16",
    };
    let (width, height) = match ratio {
        "1:1" => (1080, 1080),
        "16:9" => (1920, 1080),
        _ => (1080, 1920),
    };
    let kind = if output_kind.eq_ignore_ascii_case("image") {
        "image"
    } else {
        "video"
    };
    let palette = natural_palette_for_niche(&niche);
    let species = infer_species(prompt);
    let hero_name = match species.as_str() {
        "cat" => "Mochi",
        "dog" => "Biscuit",
        "owl" => "Pip",
        "bear" => "Kuma",
        "robot_cute" => "Bit",
        "fox" => "Kiko",
        _ => "Marcus",
    };

    let scenes: Vec<GenerativeScene> = match niche.as_str() {
        "cartoon_story" => vec![
            GenerativeScene {
                id: "scene_1".into(),
                title: title.clone(),
                caption: format!("Meet {hero_name} at sunrise."),
                badge: "CHAPTER 01".into(),
                narration: format!("Every great adventure starts small. Meet {hero_name}, ready to begin."),
                duration_secs: 3.4,
                backdrop_style: "warm_daylight".into(),
                camera_motion: "gentle_push".into(),
                object_3d_shape: "none".into(),
                actors: vec![CartoonActorSpec {
                    id: "hero_1".into(),
                    name: hero_name.into(),
                    species: species.clone(),
                    primary_hex: palette.primary_hex.clone(),
                    accent_hex: "#fbf7f0".into(),
                    x: 0.50,
                    y: 0.64,
                    scale: 1.0,
                    pose: "wave".into(),
                    expression: "happy".into(),
                    speech_bubble: "Good morning!".into(),
                }],
                props: vec![
                    ScenePropSpec { id: "p_sun".into(), kind: "sun".into(), label: "Morning sun".into(), x: 0.78, y: 0.24, scale: 1.0, color_hex: "#f6c270".into() },
                    ScenePropSpec { id: "p_hills".into(), kind: "hills".into(), label: "Rolling hills".into(), x: 0.50, y: 0.76, scale: 1.0, color_hex: "#52796f".into() },
                    ScenePropSpec { id: "p_clouds".into(), kind: "clouds".into(), label: "Drifting clouds".into(), x: 0.28, y: 0.28, scale: 0.9, color_hex: "#fff9ef".into() },
                ],
                source_image_url: source_image_url.clone(),
            },
            GenerativeScene {
                id: "scene_2".into(),
                title: "A Big Idea Sparks".into(),
                caption: "One curious moment changes everything.".into(),
                badge: "CHAPTER 02".into(),
                narration: format!("With a little creativity, {hero_name} turns an ordinary morning into pure magic."),
                duration_secs: 3.6,
                backdrop_style: "golden_sunset".into(),
                camera_motion: "pan_right".into(),
                object_3d_shape: "none".into(),
                actors: vec![
                    CartoonActorSpec {
                        id: "hero_2".into(),
                        name: hero_name.into(),
                        species: species.clone(),
                        primary_hex: palette.primary_hex.clone(),
                        accent_hex: "#fbf7f0".into(),
                        x: 0.42,
                        y: 0.62,
                        scale: 1.04,
                        pose: "walk".into(),
                        expression: "excited".into(),
                        speech_bubble: "Let's build it!".into(),
                    },
                    CartoonActorSpec {
                        id: "friend_2".into(),
                        name: "Nora".into(),
                        species: "human".into(),
                        primary_hex: "#4f7fb8".into(),
                        accent_hex: "#f4ead8".into(),
                        x: 0.64,
                        y: 0.62,
                        scale: 0.96,
                        pose: "wave".into(),
                        expression: "grin".into(),
                        speech_bubble: "Amazing!".into(),
                    },
                ],
                props: vec![
                    ScenePropSpec { id: "p_cup".into(), kind: "coffee_cup".into(), label: "Warm brew prop".into(), x: 0.74, y: 0.66, scale: 0.95, color_hex: "#f4e4c9".into() },
                    ScenePropSpec { id: "p_awning".into(), kind: "shop_awning".into(), label: "Cozy studio roof".into(), x: 0.50, y: 0.40, scale: 1.0, color_hex: "#c96a4b".into() },
                ],
                source_image_url: None,
            },
            GenerativeScene {
                id: "scene_3".into(),
                title: "Ready for Episode Two?".into(),
                caption: "Follow for the next animated story.".into(),
                badge: "FINALE".into(),
                narration: "And that was just day one. Subscribe to see what happens next.".into(),
                duration_secs: 3.0,
                backdrop_style: "night_sky".into(),
                camera_motion: "gentle_push".into(),
                object_3d_shape: "none".into(),
                actors: vec![CartoonActorSpec {
                    id: "hero_3".into(),
                    name: hero_name.into(),
                    species,
                    primary_hex: palette.primary_hex.clone(),
                    accent_hex: "#fbf7f0".into(),
                    x: 0.50,
                    y: 0.64,
                    scale: 1.04,
                    pose: "present".into(),
                    expression: "happy".into(),
                    speech_bubble: "See you soon!".into(),
                }],
                props: vec![
                    ScenePropSpec { id: "p_stars".into(), kind: "stars".into(), label: "Starlight sky".into(), x: 0.50, y: 0.30, scale: 1.0, color_hex: "#f5df98".into() },
                ],
                source_image_url: None,
            },
        ],
        "studio_3d" => vec![
            GenerativeScene {
                id: "scene_3d_1".into(),
                title: title.clone(),
                caption: "Precision 3D form, natural studio key-light.".into(),
                badge: "3D STUDIO".into(),
                narration: format!("Introducing {title}, sculpted cleanly in three dimensions."),
                duration_secs: 4.0,
                backdrop_style: "studio_3d".into(),
                camera_motion: "orbit".into(),
                object_3d_shape: if prompt.to_ascii_lowercase().contains("phone") {
                    "sleek_phone".into()
                } else if prompt.to_ascii_lowercase().contains("car") {
                    "car_silhouette".into()
                } else if prompt.to_ascii_lowercase().contains("logo") {
                    "logo_emblem".into()
                } else {
                    "sphere_cluster".into()
                },
                actors: Vec::new(),
                props: vec![ScenePropSpec {
                    id: "ped_1".into(),
                    kind: "product_pedestal".into(),
                    label: "Studio turntable".into(),
                    x: 0.50,
                    y: 0.62,
                    scale: 1.0,
                    color_hex: palette.primary_hex.clone(),
                }],
                source_image_url: source_image_url.clone(),
            },
            GenerativeScene {
                id: "scene_3d_2".into(),
                title: "Crafted in Every Angle".into(),
                caption: "Real-time specular lighting & clean motion.".into(),
                badge: "ORBIT CUT".into(),
                narration: "Smooth orbit motion ready to export straight to 1080p.".into(),
                duration_secs: 3.6,
                backdrop_style: "studio_3d".into(),
                camera_motion: "orbit".into(),
                object_3d_shape: "logo_emblem".into(),
                actors: Vec::new(),
                props: Vec::new(),
                source_image_url: None,
            },
        ],
        "anime_comic" => vec![
            GenerativeScene {
                id: "anime_1".into(),
                title: title.clone(),
                caption: "Act I — The signal flashes across the skyline.".into(),
                badge: "ISSUE 01".into(),
                narration: format!("{title}. When the city sleeps, the real story starts."),
                duration_secs: 3.5,
                backdrop_style: "comic_halftone".into(),
                camera_motion: "comic_snap".into(),
                object_3d_shape: "none".into(),
                actors: vec![CartoonActorSpec {
                    id: "an_hero".into(),
                    name: "Ren".into(),
                    species: "fox".into(),
                    primary_hex: "#e65c5c".into(),
                    accent_hex: "#f7f5f0".into(),
                    x: 0.50,
                    y: 0.62,
                    scale: 1.05,
                    pose: "jump".into(),
                    expression: "excited".into(),
                    speech_bubble: "Here we go!".into(),
                }],
                props: vec![
                    ScenePropSpec { id: "city".into(), kind: "city_skyline".into(), label: "Night skyline".into(), x: 0.50, y: 0.72, scale: 1.0, color_hex: "#252b42".into() },
                    ScenePropSpec { id: "stars".into(), kind: "stars".into(), label: "Comic speed stars".into(), x: 0.50, y: 0.30, scale: 1.0, color_hex: "#f2c14e".into() },
                ],
                source_image_url: source_image_url.clone(),
            },
            GenerativeScene {
                id: "anime_2".into(),
                title: "To Be Continued".into(),
                caption: "Next panel drops tomorrow.".into(),
                badge: "PANEL 02".into(),
                narration: "Stay tuned for chapter two.".into(),
                duration_secs: 3.0,
                backdrop_style: "night_sky".into(),
                camera_motion: "gentle_push".into(),
                object_3d_shape: "none".into(),
                actors: Vec::new(),
                props: vec![ScenePropSpec { id: "r1".into(), kind: "rocket".into(), label: "Streak accent".into(), x: 0.52, y: 0.56, scale: 1.0, color_hex: "#f2c14e".into() }],
                source_image_url: None,
            },
        ],
        "music_visualizer" => vec![
            GenerativeScene {
                id: "mv_1".into(),
                title: title.clone(),
                caption: "Audio-reactive motion synced to every beat.".into(),
                badge: "SOUND STAGE".into(),
                narration: format!("Feel the rhythm of {title}."),
                duration_secs: 4.5,
                backdrop_style: "editorial_graphite".into(),
                camera_motion: "gentle_push".into(),
                object_3d_shape: "none".into(),
                actors: Vec::new(),
                props: vec![ScenePropSpec {
                    id: "bars".into(),
                    kind: "chart_bars".into(),
                    label: "Spectrum equalizer".into(),
                    x: 0.50,
                    y: 0.62,
                    scale: 1.15,
                    color_hex: palette.primary_hex.clone(),
                }],
                source_image_url: source_image_url.clone(),
            },
        ],
        _ => vec![
            GenerativeScene {
                id: "mo_1".into(),
                title: title.clone(),
                caption: "A clean visual breakdown in under ten seconds.".into(),
                badge: if niche == "youtube_doc" { "STORY" } else { "EXPLAINER" }.into(),
                narration: format!("Let's break down {title} clearly, step by step."),
                duration_secs: 3.4,
                backdrop_style: "editorial_graphite".into(),
                camera_motion: "gentle_push".into(),
                object_3d_shape: "none".into(),
                actors: Vec::new(),
                props: vec![
                    ScenePropSpec { id: "lap".into(), kind: "laptop".into(), label: "Motion centerpiece".into(), x: 0.50, y: 0.60, scale: 1.0, color_hex: palette.primary_hex.clone() },
                    ScenePropSpec { id: "ch".into(), kind: "chart_bars".into(), label: "Animated data bars".into(), x: 0.50, y: 0.62, scale: 0.9, color_hex: palette.secondary_hex.clone() },
                ],
                source_image_url: source_image_url.clone(),
            },
            GenerativeScene {
                id: "mo_2".into(),
                title: "Why It Works".into(),
                caption: "Clear pacing, readable typography, zero visual noise.".into(),
                badge: "INSIGHT".into(),
                narration: "When every frame has one clear focus, viewers stay until the final second.".into(),
                duration_secs: 3.4,
                backdrop_style: "editorial_graphite".into(),
                camera_motion: "pan_right".into(),
                object_3d_shape: "none".into(),
                actors: Vec::new(),
                props: vec![ScenePropSpec { id: "rk".into(), kind: "rocket".into(), label: "Growth vector".into(), x: 0.52, y: 0.58, scale: 1.0, color_hex: palette.primary_hex.clone() }],
                source_image_url: None,
            },
            GenerativeScene {
                id: "mo_3".into(),
                title: "Save & Share".into(),
                caption: "Follow for the full series.".into(),
                badge: "OUTRO".into(),
                narration: "Save this clip and follow for the next episode.".into(),
                duration_secs: 2.8,
                backdrop_style: "editorial_graphite".into(),
                camera_motion: "steady".into(),
                object_3d_shape: "none".into(),
                actors: Vec::new(),
                props: Vec::new(),
                source_image_url: None,
            },
        ],
    };

    let voiceover_script = scenes
        .iter()
        .map(|s| s.narration.as_str())
        .collect::<Vec<_>>()
        .join(" ");
    let (drawing_ops, source_code_preview) = build_drawing_ops_and_code(&title, &niche, &scenes);

    let platform_copy = PlatformCopyBundle {
        facebook_marketplace: format!("{title} — Watch the full preview."),
        instagram_reels: format!("{title}\n\n#animation #motiongraphics #reels #creative"),
        youtube_shorts: format!("{title} #shorts #animation #storytelling"),
        tiktok: format!("{title} — made purely with code. #animation #fyp #motion"),
        x_post: format!("{title} — rendered locally with pure code."),
    };

    let lower_all = format!("{title} {prompt}").to_ascii_lowercase();
    let world_preset = if niche == "studio_3d" {
        "sculta_3d_studio".to_string()
    } else if niche == "anime_comic" {
        "urban_rooftop".to_string()
    } else if lower_all.contains("roman")
        || lower_all.contains("soldier")
        || lower_all.contains("bridge")
        || lower_all.contains("empire")
        || lower_all.contains("medieval")
        || lower_all.contains("history")
    {
        "historical_bridge".to_string()
    } else if lower_all.contains("laser")
        || lower_all.contains("chip")
        || lower_all.contains("science")
        || lower_all.contains("lab")
        || lower_all.contains("physics")
        || lower_all.contains("robot")
        || niche == "youtube_doc"
    {
        "science_cleanroom".to_string()
    } else {
        "cozy_town_cafe".to_string()
    };
    let tool_pipeline = match niche.as_str() {
        "cartoon_story" | "anime_comic" | "youtube_doc" => "claude_cartoon_3d".to_string(),
        "studio_3d" => "sculta_3d".to_string(),
        "pixelcore" => "pixelcore".to_string(),
        _ => "make_the_film".to_string(),
    };

    SceneProgramV2 {
        id: format!("sp_{}", uuid::Uuid::new_v4().simple()),
        title,
        prompt: prompt.to_string(),
        niche: niche.clone(),
        world_preset,
        tool_pipeline,
        output_kind: kind.into(),
        aspect_ratio: ratio.into(),
        width,
        height,
        fps: 30,
        palette,
        voiceover_script,
        music_mood: match niche.as_str() {
            "cartoon_story" => "playful_plucks".into(),
            "youtube_doc" => "editorial_ambient".into(),
            "music_visualizer" => "upbeat_drop".into(),
            _ => "minimal_pulse".into(),
        },
        bpm: if niche == "music_visualizer" { 124 } else { 108 },
        scenes,
        drawing_ops,
        source_code_preview,
        platform_copy,
        provenance_label: CODE_PROVENANCE_STAMP.into(),
        created_at: chrono::Utc::now().to_rfc3339(),
    }
}

/// Uses the user's connected LLM/Ruflo Swarm to compile an ORIGINAL bespoke `SceneProgramV2`
/// matching the user's exact creative idea (cartoon characters, story beats, narration, props,
/// natural palette), falling back gracefully to `build_deterministic_scene_program` if offline!
pub async fn compile_scene_program_with_ai(
    db: &Database,
    prompt: &str,
    explicit_style: &str,
    aspect_ratio: &str,
    output_kind: &str,
    source_image_url: Option<String>,
    engine_override: Option<&str>,
    model_override: Option<&str>,
    effort_override: Option<&str>,
    cancel: tokio_util::sync::CancellationToken,
) -> SceneProgramV2 {
    let mut base = build_deterministic_scene_program(
        prompt,
        explicit_style,
        aspect_ratio,
        output_kind,
        source_image_url.clone(),
    );

    let swarm_id = uuid::Uuid::new_v4().simple().to_string();
    emit_swarm_cursor(SwarmCursorEvent {
        swarm_id: swarm_id.clone(),
        surface: "creator_studio".into(),
        agent_name: "Kira".into(),
        color: agent_color("Kira"),
        x: 0.28,
        y: 0.24,
        thinking: true,
        step_text: format!("Scripting {} scenes", base.niche.replace('_', " ")),
        progress: 0,
        active: true,
        backup_promoted: false,
    });

    let sys_prompt = r#"You are Kira, an animation & motion-graphics director. Compile the user's creative prompt into a clean JSON storyboard.
NEVER insert Marketplace sales phrases ("Available Today", "local pickup", "reserve yours") unless the user explicitly asked for a product sales ad.
Return ONLY valid compact JSON:
{
  "title": "Short punchy title (3-6 words)",
  "scenes": [
    {
      "title": "Scene headline (3-6 words)",
      "caption": "Short subtitle (5-10 words)",
      "badge": "Short 1-2 word tag",
      "narration": "1 warm spoken sentence for this scene",
      "durationSecs": 3.5,
      "backdropStyle": "warm_daylight|golden_sunset|cozy_cafe|night_sky|editorial_graphite|warm_paper|comic_halftone|studio_3d",
      "actorSpecies": "cat|dog|fox|owl|bear|robot_cute|none",
      "actorName": "Short character name",
      "actorPose": "idle|wave|walk|jump|present|sit",
      "actorExpression": "happy|surprised|shy|excited|thinking|talking",
      "speechBubble": "Short 2-4 word speech bubble or empty string"
    }
  ]
}"#;

    let user_msg = format!(
        "Creative request: \"{}\"\nVisual style: {}\nAspect ratio: {}\nBuild 3 distinct, charming, original scenes.",
        prompt.trim(),
        base.niche,
        base.aspect_ratio
    );

    let llm_res = run_ruflo_swarm_turn_opts(
        db,
        "creator_studio",
        engine_override,
        model_override,
        effort_override,
        sys_prompt,
        &user_msg,
        None,
        cancel,
        false, // Scene stage drives exact element-level cursor positions directly
    )
    .await;

    if let Ok(sw) = llm_res {
        let cleaned = sw
            .content
            .trim()
            .trim_start_matches("```json")
            .trim_start_matches("```")
            .trim_end_matches("```")
            .trim();
        let json_opt = serde_json::from_str::<Value>(cleaned).ok().or_else(|| {
            let s = cleaned.find('{')?;
            let e = cleaned.rfind('}')?;
            if e > s {
                serde_json::from_str::<Value>(&cleaned[s..=e]).ok()
            } else {
                None
            }
        });

        if let Some(obj) = json_opt {
            if let Some(t) = obj["title"].as_str().map(str::trim).filter(|s| !s.is_empty()) {
                base.title = t.chars().take(60).collect();
            }
            if let Some(arr) = obj["scenes"].as_array().filter(|a| !a.is_empty()) {
                let mut compiled_scenes: Vec<GenerativeScene> = Vec::new();
                for (i, sc) in arr.iter().take(5).enumerate() {
                    let st = sc["title"].as_str().unwrap_or(&base.title).trim().to_string();
                    let cap = sc["caption"].as_str().unwrap_or("").trim().to_string();
                    let badge = sc["badge"].as_str().unwrap_or("SCENE").trim().to_string();
                    let narr = sc["narration"].as_str().unwrap_or(&st).trim().to_string();
                    let dur = sc["durationSecs"].as_f64().unwrap_or(3.4).clamp(2.0, 12.0) as f32;
                    let bd = sc["backdropStyle"]
                        .as_str()
                        .unwrap_or(if base.niche == "cartoon_story" { "warm_daylight" } else { "editorial_graphite" })
                        .to_string();
                    let sp = sc["actorSpecies"].as_str().unwrap_or("none").to_ascii_lowercase();
                    let mut actors = Vec::new();
                    if sp != "none" && !sp.is_empty() {
                        actors.push(CartoonActorSpec {
                            id: format!("actor_{i}"),
                            name: sc["actorName"].as_str().unwrap_or("Mochi").to_string(),
                            species: sp,
                            primary_hex: base.palette.primary_hex.clone(),
                            accent_hex: "#fbf7f0".into(),
                            x: if i % 2 == 0 { 0.48 } else { 0.54 },
                            y: 0.64,
                            scale: 1.02,
                            pose: sc["actorPose"].as_str().unwrap_or("wave").to_string(),
                            expression: sc["actorExpression"].as_str().unwrap_or("happy").to_string(),
                            speech_bubble: sc["speechBubble"].as_str().unwrap_or("").to_string(),
                        });
                    }
                    let existing_props = base
                        .scenes
                        .get(i % base.scenes.len().max(1))
                        .map(|s| s.props.clone())
                        .unwrap_or_default();
                    let existing_3d = base
                        .scenes
                        .get(i % base.scenes.len().max(1))
                        .map(|s| s.object_3d_shape.clone())
                        .unwrap_or_else(|| "none".into());
                    compiled_scenes.push(GenerativeScene {
                        id: format!("ai_scene_{}", i + 1),
                        title: st,
                        caption: cap,
                        badge,
                        narration: narr,
                        duration_secs: dur,
                        backdrop_style: bd,
                        camera_motion: if i % 2 == 0 { "gentle_push".into() } else { "pan_right".into() },
                        object_3d_shape: existing_3d,
                        actors,
                        props: existing_props,
                        source_image_url: if i == 0 { source_image_url.clone() } else { None },
                    });
                }
                if !compiled_scenes.is_empty() {
                    base.voiceover_script = compiled_scenes
                        .iter()
                        .map(|s| s.narration.as_str())
                        .collect::<Vec<_>>()
                        .join(" ");
                    let (ops, code) = build_drawing_ops_and_code(&base.title, &base.niche, &compiled_scenes);
                    base.scenes = compiled_scenes;
                    base.drawing_ops = ops;
                    base.source_code_preview = code;
                }
            }
        }
    }

    emit_swarm_cursor(SwarmCursorEvent {
        swarm_id,
        surface: "creator_studio".into(),
        agent_name: "Kira".into(),
        color: agent_color("Kira"),
        x: 0.50,
        y: 0.50,
        thinking: false,
        step_text: "Ready on canvas".into(),
        progress: 100,
        active: false,
        backup_promoted: false,
    });

    base
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn cartoon_prompt_builds_real_cartoon_program_with_zero_marketplace_leakage() {
        let prog = build_deterministic_scene_program(
            "i want to make a cartoon video about a cat opening a coffee shop",
            "",
            "9:16",
            "video",
            None,
        );
        assert_eq!(prog.niche, "cartoon_story");
        assert_eq!(prog.provenance_label, CODE_PROVENANCE_STAMP);
        assert!(!prog.scenes.is_empty());
        assert!(!prog.scenes[0].actors.is_empty());
        assert_eq!(prog.scenes[0].actors[0].species, "cat");
        assert!(!prog.drawing_ops.is_empty());
        let json = serde_json::to_string(&prog).unwrap().to_ascii_lowercase();
        assert!(!json.contains("available today"));
        assert!(!json.contains("local pickup"));
        assert!(!json.contains("reserve yours"));
    }

    #[test]
    fn three_d_prompt_selects_studio_3d_niche() {
        let prog = build_deterministic_scene_program("/3d sleek phone showcase", "", "1:1", "video", None);
        assert_eq!(prog.niche, "studio_3d");
        assert_eq!(prog.world_preset, "sculta_3d_studio");
        assert_eq!(prog.tool_pipeline, "sculta_3d");
        assert_eq!(prog.scenes[0].object_3d_shape, "sleek_phone");

        let roman = build_deterministic_scene_program(
            "Cartoon story of a Roman soldier guarding a wooden bridge",
            "",
            "9:16",
            "video",
            None,
        );
        assert_eq!(roman.niche, "cartoon_story");
        assert_eq!(roman.world_preset, "historical_bridge");
        assert_eq!(roman.tool_pipeline, "claude_cartoon_3d");
        assert_eq!(roman.scenes[0].actors[0].species, "human");
    }
}
