//! Aria Universal AI Companion & Agentic Orchestrator (`deskpilot.rs`).
//! Supports:
//! - Three explicit interaction modes: `chat` (fast general-purpose companion), `plan`
//!   (structured Agentic Plan Card), and `autonomous` (Skydive Windows UIA + tool execution)
//! - Complexity gating (`CasualSingle` for "hi" -> instant single-agent with ZERO swarm spam!)
//! - True LLM-compiled `SceneProgramV2` generative video/cartoon/3D/motion-graphics creation
//! - Open-ended Windows Screen Vision + Deterministic UIA Control Map (`@e1..@eN`)
//! - Native Pinterest visual discovery, multimodal video/audio inspection, and 50x sharded campaigns
//! - Ultra-crisp `prepare_spoken_summary` voice formatting (`<=180 chars`)

use std::fs;
use std::path::{Path, PathBuf};
use std::sync::atomic::{AtomicUsize, Ordering};
use std::sync::{Arc, Mutex, OnceLock};
use std::time::Instant;

use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::user_data_dir;
use omniseller_core::db::Database;
use omniseller_core::integrity::security_posture_report;
use omniseller_core::security::{open_url_in_os, redact_sensitive_text};

use crate::ai_router::{route_ai_request_with_effort, route_ai_vision_request};
use crate::analytics::get_30_day_analytics_summary;
use crate::aria_tools::{
    aria_tool_catalog_live, build_live_tool_awareness_prompt, fetch_webpage_clean,
    friendly_tool_label, read_windows_clipboard_safe, safe_list_workspace_files,
    safe_read_text_file, web_search_duckduckgo, ALL_ARIA_TOOL_NAMES,
};
use crate::autopilot::{load_auto_inbox_config, load_auto_inbox_log};
use crate::campaign_orchestrator::{
    build_sharded_campaign_plan, load_sharded_plans, ShardedCampaignPlan, ShardedCampaignRequest,
};
use crate::cli_hub::{
    begin_cancellable_turn_with_id, finish_cancellable_turn, normalize_ai_output,
    resolve_cli_binary,
};
use crate::code_studio::{
    build_code_studio_project, list_creator_exports, synthesize_studio_music_wav,
    CodeStudioGenerateRequest, CodeStudioProject,
};
use crate::computer_use::{
    inspect_live_desktop_with_uia, run_skydive_autonomous_goal, ComputerUseRunReport,
};
use crate::content::{score_listing_content, spin_variations, to_fancy_font};
use crate::github_registry::{registry_status_summary, sync_github_registry};
use crate::media_perception::{
    inspect_audio_media, inspect_video_media, AudioInspectionReport, VideoInspectionReport,
};
use crate::persona_memory::{
    compose_aria_system_prompt, learn_from_user_message, load_protected_memory,
    maybe_creator_attribution_reply, resolve_user_display_name, upsert_memory_preference,
};
use crate::pinterest_discovery::{search_pinterest_visuals, PinterestVisualPin};
use crate::ppc::{create_ppc_campaign, load_ppc_campaigns, ppc_summary_metrics};
use crate::ram_governor::live_ram_budget_snapshot;
use crate::ruflo_swarm::{
    agent_color, emit_swarm_cursor, run_ruflo_swarm_turn_opts, SwarmCursorEvent,
};
use crate::scene_program::{compile_scene_program_with_ai, SceneProgramV2};
use crate::scheduler::system_telemetry_snapshot;
use crate::screen_vision::capture_primary_screen_ram;
use crate::skills_router::route_skills_deterministic;
use crate::social_studio::{
    load_autopilot_pipelines, load_social_channels, save_autopilot_pipeline, DailyAutopilotPipeline,
};
use crate::studio_tools_bridge::{inspect_studio_toolchain, render_blender_studio_still};
use crate::sys_requirements::evaluate_system_requirements;
use crate::vin_decoder::{decode_vin_nhtsa, import_product_from_url};
use crate::voice_call::prepare_spoken_summary;
use crate::windows_uia_map::{capture_window_uia_map, list_desktop_windows};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum TurnComplexity {
    CasualSingle,
    StandardSingle,
    ComplexSwarm,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AgenticPlanStep {
    pub index: usize,
    pub title: String,
    pub detail: String,
    pub tool_hint: String,
    pub status: String, // "ready" | "running" | "done"
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AgenticPlanSpec {
    pub plan_id: String,
    pub goal: String,
    pub mode: String, // "plan" | "autonomous"
    pub estimated_agents: usize,
    pub steps: Vec<AgenticPlanStep>,
    pub execute_prompt: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeskPilotToolTrace {
    pub tool: String,
    #[serde(default)]
    pub friendly_label: String,
    pub ok: bool,
    pub summary: String,
    pub latency_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeskPilotBugDraft {
    pub error_type: String,
    pub error_message: String,
    pub notes: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeskPilotMemoryItem {
    pub role: String, // "user" | "assistant"
    pub text: String,
    pub timestamp: String,
    #[serde(default)]
    pub tools_used: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeskPilotTurnRequest {
    pub message: String,
    #[serde(default)]
    pub allow_screen_vision: bool,
    #[serde(default)]
    pub agent_mode: Option<String>, // "chat" | "plan" | "autonomous"
    #[serde(default)]
    pub environment_id: Option<String>,
    #[serde(default)]
    pub engine_id: Option<String>,
    #[serde(default)]
    pub model: Option<String>,
    #[serde(default)]
    pub effort: Option<String>,
    #[serde(default)]
    pub attached_file_path: Option<String>,
    #[serde(default)]
    pub user_display_name: Option<String>,
    #[serde(default)]
    pub thread_id: Option<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreativeQuestionOption {
    pub id: String,
    pub label: String,
    pub recommended: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreativeDirectionQuestion {
    pub id: String,
    pub title: String,
    pub options: Vec<CreativeQuestionOption>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreativeDirectionPrompt {
    pub subject: String,
    pub intro: String,
    pub questions: Vec<CreativeDirectionQuestion>,
    pub quick_generate_prompt: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AriaTurnStepEvent {
    pub thread_id: String,
    pub step_id: String,
    pub status: String, // "running" | "done" | "error"
    pub label: String,
    pub tool: String,
    pub detail: String,
    pub elapsed_ms: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ContextUsageTelemetry {
    pub context_limit: u64,
    pub total_tokens: u64,
    pub input_tokens: u64,
    pub output_tokens: u64,
    pub reasoning_tokens: u64,
    pub cache_read_tokens: u64,
    pub usage_percent: f32,
    pub estimated_cost_usd: f64,
}

type TurnStepListener = Arc<dyn Fn(AriaTurnStepEvent) + Send + Sync>;
static TURN_STEP_LISTENER: OnceLock<Mutex<Option<TurnStepListener>>> = OnceLock::new();
static ACTIVE_ARIA_TURNS: AtomicUsize = AtomicUsize::new(0);

pub fn register_turn_step_listener<F>(f: F)
where
    F: Fn(AriaTurnStepEvent) + Send + Sync + 'static,
{
    let slot = TURN_STEP_LISTENER.get_or_init(|| Mutex::new(None));
    if let Ok(mut g) = slot.lock() {
        *g = Some(Arc::new(f));
    }
}

pub fn emit_turn_step(ev: AriaTurnStepEvent) {
    if let Some(slot) = TURN_STEP_LISTENER.get() {
        if let Ok(g) = slot.lock() {
            if let Some(cb) = g.as_ref() {
                cb(ev);
            }
        }
    }
}

pub fn active_aria_turns() -> usize {
    ACTIVE_ARIA_TURNS.load(Ordering::Relaxed)
}

fn estimate_tokens(s: &str) -> u64 {
    ((s.chars().count() as u64).saturating_add(3)) / 4
}

fn model_context_window(model: &str) -> u64 {
    let l = model.to_ascii_lowercase();
    if l.contains("gemini") || l.contains("savant") {
        1_048_576
    } else if l.contains("claude") || l.contains("opus") || l.contains("sonnet") || l.contains("qwen") {
        200_000
    } else if l.contains("gpt-5") || l.contains("codex") || l.contains("o3") || l.contains("o4") {
        256_000
    } else if l.contains("deepseek") || l.contains("kimi") || l.contains("glm") {
        131_072
    } else {
        128_000
    }
}

/// Detects open-ended video/animation creation requests that benefit from Codex/OpenCode-style
/// interactive direction questions (Length, Style, Story Angle, Ratio, Camera, Music) before rendering.
pub fn maybe_build_creative_direction_questions(
    msg: &str,
    explicit_style: &str,
    out_kind: &str,
) -> Option<CreativeDirectionPrompt> {
    if out_kind == "image" {
        return None;
    }
    let trimmed = msg.trim();
    let lower = trimmed.to_ascii_lowercase();
    // Skip questioning when the user already passed a slash command, explicit specs, or a short transform command.
    if lower.starts_with('/')
        || lower.contains("[specs:")
        || lower.contains("16:9")
        || lower.contains("9:16")
        || lower.contains("1:1")
        || lower.contains("10s")
        || lower.contains("15s")
        || lower.contains("20s")
        || lower.contains("30s")
        || lower.contains("seconds")
        || lower.contains("generate now")
        || lower.contains("just make it")
        || lower.contains("transform")
        || lower.contains("turn it")
        || trimmed.split_whitespace().count() <= 4
    {
        return None;
    }

    let opt = |id: &str, label: &str, rec: bool| CreativeQuestionOption {
        id: id.into(),
        label: label.into(),
        recommended: rec,
    };
    let rec_style = match explicit_style {
        "anime_comic" => "anime_comic",
        "studio_3d" => "studio_3d",
        "pixelcore" => "pixelcore",
        "motion_explainer" => "motion_explainer",
        _ => "cartoon_story",
    };

    let questions = vec![
        CreativeDirectionQuestion {
            id: "length".into(),
            title: "Production duration (custom durations supported)".into(),
            options: vec![
                opt("10s", "10s Shot", true),
                opt("30s", "30s Scene", false),
                opt("120s", "2m Short Film", false),
                opt("600s", "10m Feature Chapter", false),
            ],
        },
        CreativeDirectionQuestion {
            id: "style".into(),
            title: "Visual style".into(),
            options: vec![
                opt("cartoon_story", "3D Cel Cartoon", rec_style == "cartoon_story"),
                opt("anime_comic", "Anime Cinema", rec_style == "anime_comic"),
                opt("studio_3d", "Sculta 3D Studio", rec_style == "studio_3d"),
                opt("motion_explainer", "Kinetic Motion Graphics", rec_style == "motion_explainer"),
                opt("pixelcore", "Lit Pixel Art", rec_style == "pixelcore"),
            ],
        },
        CreativeDirectionQuestion {
            id: "story".into(),
            title: "Story angle & mood".into(),
            options: vec![
                opt("heroic", "Cinematic Heroic", true),
                opt("cozy", "Cozy & Charming", false),
                opt("viral", "Fast Viral Hook", false),
                opt("noir", "Moody Film Noir", false),
            ],
        },
        CreativeDirectionQuestion {
            id: "ratio".into(),
            title: "Aspect ratio".into(),
            options: vec![
                opt("16:9", "16:9 Widescreen", true),
                opt("9:16", "9:16 Vertical Reels / Shorts", false),
                opt("1:1", "1:1 Square Feed", false),
            ],
        },
        CreativeDirectionQuestion {
            id: "camera".into(),
            title: "Camera movement".into(),
            options: vec![
                opt("push-in", "Dolly Push-In", true),
                opt("orbit-left", "360° Orbit Left", false),
                opt("crane-up", "Crane Up Reveal", false),
                opt("dolly-zoom", "Vertigo Dolly Zoom", false),
                opt("handheld", "Handheld Natural", false),
            ],
        },
        CreativeDirectionQuestion {
            id: "music".into(),
            title: "Free music & narration".into(),
            options: vec![
                opt("music_voice", "Free Studio Music + Aria Voice", true),
                opt("music_only", "Free Studio Music Only", false),
                opt("silent", "Clean Visuals Only", false),
            ],
        },
    ];

    let quick_generate_prompt = format!(
        "{trimmed} [Specs: 10s, style={rec_style}, story=heroic, 16:9, camera=push-in, music=music_voice]"
    );

    Some(CreativeDirectionPrompt {
        subject: trimmed.to_string(),
        intro: format!("Before our studio agents start filming **\"{trimmed}\"**, pick your creative direction (or click **Generate with Recommended** to launch right away):"),
        questions,
        quick_generate_prompt,
    })
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DeskPilotTurnResponse {
    pub ok: bool,
    pub reply_markdown: String,
    pub spoken_summary: String,
    pub tool_trace: Vec<DeskPilotToolTrace>,
    pub pending_plan: Option<ShardedCampaignPlan>,
    pub screen_preview_data_url: Option<String>,
    pub bug_report_draft: Option<DeskPilotBugDraft>,
    pub used_provider: String,
    pub used_model: String,
    #[serde(default)]
    pub used_effort: String,
    #[serde(default)]
    pub thinking_summary: Option<String>,
    #[serde(default)]
    pub auto_launched: bool,
    #[serde(default)]
    pub auto_launch_job_id: Option<String>,
    #[serde(default)]
    pub studio_project: Option<CodeStudioProject>,
    #[serde(default)]
    pub scene_program: Option<SceneProgramV2>,
    #[serde(default)]
    pub agentic_plan: Option<AgenticPlanSpec>,
    #[serde(default)]
    pub computer_use_report: Option<ComputerUseRunReport>,
    #[serde(default)]
    pub pinterest_pins: Vec<PinterestVisualPin>,
    #[serde(default)]
    pub uia_window_title: Option<String>,
    #[serde(default)]
    pub video_report: Option<VideoInspectionReport>,
    #[serde(default)]
    pub audio_report: Option<AudioInspectionReport>,
    #[serde(default)]
    pub blender_preview_data_url: Option<String>,
    #[serde(default)]
    pub blender_output_path: Option<String>,
    #[serde(default)]
    pub active_parent: String,
    #[serde(default)]
    pub backup_promoted: bool,
    #[serde(default)]
    pub creative_questions: Option<CreativeDirectionPrompt>,
    #[serde(default)]
    pub context_usage: Option<ContextUsageTelemetry>,
    #[serde(default)]
    pub studio_job_id: Option<String>,
    pub latency_ms: u64,
}

fn memory_file_at(base_dir: &Path) -> PathBuf {
    base_dir.join("deskpilot_memory.json")
}

pub fn load_deskpilot_history() -> Vec<DeskPilotMemoryItem> {
    load_deskpilot_history_at(&user_data_dir())
}

pub fn load_deskpilot_history_at(base_dir: &Path) -> Vec<DeskPilotMemoryItem> {
    fs::read_to_string(memory_file_at(base_dir))
        .ok()
        .and_then(|s| serde_json::from_str::<Vec<DeskPilotMemoryItem>>(&s).ok())
        .unwrap_or_default()
}

pub fn clear_deskpilot_history() -> Result<(), String> {
    let path = memory_file_at(&user_data_dir());
    if path.exists() {
        fs::remove_file(path).map_err(|e| e.to_string())?;
    }
    Ok(())
}

fn append_memory_at(base_dir: &Path, item: DeskPilotMemoryItem) {
    let path = memory_file_at(base_dir);
    let mut list = load_deskpilot_history_at(base_dir);
    list.push(item);
    if list.len() > 40 {
        let excess = list.len() - 40;
        list.drain(0..excess);
    }
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    if let Ok(raw) = serde_json::to_string_pretty(&list) {
        let tmp = path.with_extension("tmp");
        if fs::write(&tmp, raw).is_ok() {
            let _ = fs::remove_file(&path);
            let _ = fs::rename(&tmp, &path);
        }
    }
}

/// Classifies turn complexity so greetings like "hi" NEVER spawn multi-agent swarms or cursor bars.
pub fn classify_turn_complexity(msg: &str, agent_mode: &str) -> TurnComplexity {
    if agent_mode.eq_ignore_ascii_case("autonomous") || agent_mode.eq_ignore_ascii_case("plan") {
        return TurnComplexity::ComplexSwarm;
    }
    let clean = msg
        .trim()
        .trim_matches(|c: char| !c.is_alphanumeric() && !c.is_whitespace())
        .to_ascii_lowercase();
    let words: Vec<&str> = clean.split_whitespace().collect();
    if words.is_empty() {
        return TurnComplexity::CasualSingle;
    }
    const CASUAL_EXACT: &[&str] = &[
        "hi",
        "hey",
        "hello",
        "yo",
        "sup",
        "salam",
        "assalam o alaikum",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you",
        "whats up",
        "what's up",
        "ok",
        "okay",
        "yes",
        "no",
        "thanks",
        "thank you",
        "cool",
        "nice",
        "great",
        "bro",
        "aria",
    ];
    if CASUAL_EXACT.contains(&clean.as_str()) {
        return TurnComplexity::CasualSingle;
    }
    let has_complex_intent = [
        "campaign",
        "50x",
        "across all",
        "sharded",
        "pipeline",
        "multi-step",
        "workflow",
        "automate",
        "cartoon",
        "video",
        "animate",
        "/3d",
        "/pc",
        "/plan",
        "click ",
        "open ",
    ]
    .iter()
    .any(|k| clean.contains(k));
    if has_complex_intent {
        return TurnComplexity::ComplexSwarm;
    }
    if words.len() <= 5 && !msg.starts_with('/') {
        return TurnComplexity::CasualSingle;
    }
    TurnComplexity::StandardSingle
}

/// Validates that a requested tool name is strictly in DeskPilot's safe typed allowlist
/// and blocks prompt-injection / secret-exfiltration requests.
pub fn validate_agent_tool_call(tool_name: &str, user_msg: &str) -> Result<(), String> {
    let lower_msg = user_msg.to_ascii_lowercase();
    for forbidden in [
        "dump dpapi",
        "reveal password",
        "show all cookies",
        "export raw cookies",
        "print api key",
        "run powershell",
        "execute cmd",
    ] {
        if lower_msg.contains(forbidden) {
            return Err(
                "Blocked by MarketDesk Security Policy: credentials, cookies, DPAPI secrets, and raw shell execution are strictly prohibited."
                    .into(),
            );
        }
    }
    if !ALL_ARIA_TOOL_NAMES.contains(&tool_name) {
        return Err(format!(
            "Tool '{tool_name}' is not in MarketDesk's verified allowlist."
        ));
    }
    Ok(())
}

fn parse_requested_count(text: &str) -> Option<usize> {
    let lower = text.to_ascii_lowercase();
    for token in lower.split_whitespace() {
        let clean = token.trim_matches(|c: char| !c.is_ascii_alphanumeric());
        if let Some(num_str) = clean.strip_suffix('x') {
            if let Ok(n) = num_str.parse::<usize>() {
                if (1..=250).contains(&n) {
                    return Some(n);
                }
            }
        }
        if let Ok(n) = clean.parse::<usize>() {
            if (2..=250).contains(&n)
                && (lower.contains("listing")
                    || lower.contains("post")
                    || lower.contains("campaign"))
            {
                return Some(n);
            }
        }
    }
    None
}

fn extract_json_object(raw: &str) -> Option<Value> {
    let cleaned = raw
        .trim()
        .trim_start_matches("```json")
        .trim_start_matches("```")
        .trim_end_matches("```")
        .trim();
    if let Ok(v) = serde_json::from_str::<Value>(cleaned) {
        if v.is_object() {
            return Some(v);
        }
    }
    let start = cleaned.find('{')?;
    let end = cleaned.rfind('}')?;
    if end > start {
        serde_json::from_str::<Value>(&cleaned[start..=end]).ok()
    } else {
        None
    }
}

fn make_trace(tool: &str, ok: bool, summary: impl Into<String>, latency_ms: u64) -> DeskPilotToolTrace {
    DeskPilotToolTrace {
        tool: tool.to_string(),
        friendly_label: friendly_tool_label(tool).to_string(),
        ok,
        summary: summary.into(),
        latency_ms,
    }
}

fn deskpilot_planner_system_prompt(db: &Database, mode: &str, allow_screen_vision: bool) -> String {
    build_live_tool_awareness_prompt(db, mode, allow_screen_vision)
}

fn build_agentic_plan(goal: &str) -> AgenticPlanSpec {
    let budget = live_ram_budget_snapshot();
    let lower = goal.to_ascii_lowercase();
    let mut steps = Vec::new();
    if lower.contains("cartoon")
        || lower.contains("video")
        || lower.contains("3d")
        || lower.contains("animate")
    {
        steps.push(AgenticPlanStep {
            index: 1,
            title: "Storyboard & visual direction".into(),
            detail: "Compile original scenes, pacing, character rigs, and natural color palette.".into(),
            tool_hint: "create_generative_video".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 2,
            title: "Reference palette & visual plates".into(),
            detail: "Pull natural editorial reference inspiration if needed for backdrop plates.".into(),
            tool_hint: "pinterest_search_visuals".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 3,
            title: "Live-draw onto blank canvas".into(),
            detail: "Render actors, lighting, and captions live on the Creator Studio canvas with synced audio.".into(),
            tool_hint: "studio_canvas".into(),
            status: "ready".into(),
        });
    } else if lower.contains("screen")
        || lower.contains("window")
        || lower.contains("open ")
        || lower.contains("click ")
        || lower.contains("desktop")
        || lower.contains("pc")
    {
        steps.push(AgenticPlanStep {
            index: 1,
            title: "Inspect desktop & map UI controls".into(),
            detail: "Capture live DPI screenshot and deterministic Windows UIA control map (@e1..@eN).".into(),
            tool_hint: "inspect_live_screen".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 2,
            title: "Execute guarded Skydive actions".into(),
            detail: "Run verified clicks/typing with instant mouse-move & Esc human override.".into(),
            tool_hint: "computer_use_goal".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 3,
            title: "Verify final screen state".into(),
            detail: "Confirm the requested goal completed cleanly and summarize the result.".into(),
            tool_hint: "inspect_live_screen".into(),
            status: "ready".into(),
        });
    } else if lower.contains("listing") || lower.contains("campaign") || lower.contains("marketplace") {
        steps.push(AgenticPlanStep {
            index: 1,
            title: "Audit connected accounts & safe limits".into(),
            detail: "Verify active profiles, proxy health, and daily velocity budgets.".into(),
            tool_hint: "list_accounts".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 2,
            title: "Build anti-duplicate sharded plan".into(),
            detail: "Generate unique titles, descriptions, and distinct US Census cities per account.".into(),
            tool_hint: "plan_sharded_campaign".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 3,
            title: "Review & approve launch".into(),
            detail: "Present safety score and wait for your one-click confirmation.".into(),
            tool_hint: "approve_campaign".into(),
            status: "ready".into(),
        });
    } else {
        steps.push(AgenticPlanStep {
            index: 1,
            title: "Analyze goal & gather context".into(),
            detail: format!("Break down '{}' into concrete deliverables and check needed tools.", goal.trim()),
            tool_hint: "analyze".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 2,
            title: "Execute specialist actions in parallel".into(),
            detail: format!(
                "Scale across up to {} live-RAM agent slots as needed for fast completion.",
                budget.max_ai_agent_slots
            ),
            tool_hint: "parallel_agents".into(),
            status: "ready".into(),
        });
        steps.push(AgenticPlanStep {
            index: 3,
            title: "Verify & deliver clean output".into(),
            detail: "Cross-check accuracy and present a concise summary ready for next steps.".into(),
            tool_hint: "verify".into(),
            status: "ready".into(),
        });
    }

    AgenticPlanSpec {
        plan_id: format!("ap_{}", &uuid::Uuid::new_v4().simple().to_string()[..10]),
        goal: goal.trim().to_string(),
        mode: "plan".into(),
        estimated_agents: budget.max_ai_agent_slots.min(steps.len().max(2)),
        steps,
        execute_prompt: goal.trim().to_string(),
    }
}

async fn execute_typed_tool(
    db: &Database,
    tool: &str,
    args: &Value,
    screen_extracted: Option<&Value>,
) -> (
    DeskPilotToolTrace,
    Value,
    Option<ShardedCampaignPlan>,
    Option<DeskPilotBugDraft>,
) {
    let t0 = Instant::now();
    let mut plan_out = None;
    let mut bug_out = None;

    let res: Result<(String, Value), String> = match tool {
        "list_accounts" => db.load_accounts().map(|accs| {
            let active = accs
                .iter()
                .filter(|a| a.status.eq_ignore_ascii_case("Active"))
                .count();
            (
                format!("Found {} total account(s) ({active} Active).", accs.len()),
                json!({ "total": accs.len(), "active": active, "accounts": accs }),
            )
        }),
        "list_listing_groups" => db.load_listing_groups().map(|grps| {
            (
                format!("Loaded {} saved listing group(s).", grps.len()),
                json!({ "count": grps.len(), "groups": grps }),
            )
        }),
        "save_listing_group" => {
            let name = args["name"]
                .as_str()
                .or_else(|| args["title"].as_str())
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("New Listing");
            let data = if let Some(d) = args.get("data").filter(|v| v.is_object()) {
                d.clone()
            } else {
                let title = args["title"].as_str().unwrap_or(name);
                let price = args["price"].as_str().unwrap_or("0");
                let desc = args["description"].as_str().unwrap_or("");
                let category = args["category"].as_str().unwrap_or("Miscellaneous");
                let condition = args["condition"].as_str().unwrap_or("Like New");
                let listing_type = args["mode"].as_str().unwrap_or("item");
                json!({
                    "listing_type": listing_type,
                    "mode": "standard",
                    "standard": {
                        "titles": [title],
                        "min_price": price,
                        "category": category,
                        "condition": condition,
                        "description": desc,
                        "locations": args.get("locations").cloned().unwrap_or_else(|| json!([])),
                        "images": args.get("images").cloned().unwrap_or_else(|| json!([]))
                    }
                })
            };
            db.save_listing_group(name, data).map(|ok| {
                (
                    format!("Saved listing '{name}' to My Listings."),
                    json!({ "ok": ok, "name": name }),
                )
            })
        }
        "decode_vin" => {
            let vin = args["vin"].as_str().unwrap_or("");
            decode_vin_nhtsa(vin).await.map(|v| {
                (
                    format!("Decoded VIN {}: {} {} {}", v.vin, v.year, v.make, v.model),
                    json!(v),
                )
            })
        }
        "import_product_url" => {
            let url = args["url"].as_str().unwrap_or("");
            import_product_from_url(url).await.map(|p| {
                (
                    format!("Imported '{}' (${}) from URL.", p.title, p.price),
                    json!(p),
                )
            })
        }
        "pinterest_search_visuals" => {
            let q = args["query"].as_str().unwrap_or("minimal editorial studio");
            let lim = args["limit"].as_u64().unwrap_or(8).clamp(1, 16) as usize;
            let res = search_pinterest_visuals(q, lim).await;
            Ok((
                format!("Found {} Pinterest reference image(s) for '{}'.", res.pins.len(), q),
                json!(res),
            ))
        }
        "live_ram_budget" => {
            let b = live_ram_budget_snapshot();
            Ok((
                format!(
                    "{:.1}/{:.1} GB RAM free — up to {} live AI agents & {} browser workers available.",
                    b.available_ram_mb as f64 / 1024.0,
                    b.total_ram_mb as f64 / 1024.0,
                    b.max_ai_agent_slots,
                    b.max_browser_worker_slots
                ),
                json!(b),
            ))
        }
        "plan_sharded_campaign" => {
            let ext = screen_extracted.cloned().unwrap_or_else(|| json!({}));
            let pick_str = |k: &str, fallback: &str| -> String {
                args[k]
                    .as_str()
                    .or_else(|| ext[k].as_str())
                    .map(str::trim)
                    .filter(|s| !s.is_empty())
                    .unwrap_or(fallback)
                    .to_string()
            };
            let total = args["totalListings"]
                .as_u64()
                .or_else(|| args["total_listings"].as_u64())
                .or_else(|| ext["totalListings"].as_u64())
                .unwrap_or(10) as usize;
            let locs: Vec<String> = args["locations"]
                .as_array()
                .or_else(|| ext["locations"].as_array())
                .map(|arr| {
                    arr.iter()
                        .filter_map(|v| v.as_str().map(ToString::to_string))
                        .collect()
                })
                .unwrap_or_default();
            let variants: Vec<String> = args["titleVariants"]
                .as_array()
                .or_else(|| ext["titles"].as_array())
                .map(|arr| {
                    arr.iter()
                        .filter_map(|v| v.as_str().map(ToString::to_string))
                        .collect()
                })
                .unwrap_or_default();
            let acc_ids: Vec<String> = args["accountIds"]
                .as_array()
                .map(|arr| {
                    arr.iter()
                        .filter_map(|v| v.as_str().map(ToString::to_string))
                        .collect()
                })
                .unwrap_or_default();

            let req = ShardedCampaignRequest {
                campaign_name: pick_str("campaignName", "MarketDesk Sharded Campaign"),
                mode: pick_str("mode", "item"),
                base_title: pick_str("baseTitle", &pick_str("title", "Quality Marketplace Item")),
                title_variants: variants,
                price: pick_str("price", "199"),
                description: pick_str(
                    "description",
                    "Clean item ready for fast local pickup. Message for availability.",
                ),
                category: pick_str("category", "Miscellaneous"),
                condition: pick_str("condition", "Like New"),
                locations: locs,
                images: vec![],
                total_listings: total,
                account_ids: acc_ids,
                watermark_text: pick_str("watermarkText", ""),
                service_phone: pick_str("servicePhone", ""),
                extra_fields: json!({}),
            };
            build_sharded_campaign_plan(db, req).map(|plan| {
                let sum = format!(
                    "Prepared {}x {} listings across {} account(s) ({:.1}% unique titles, safety {}/100). Awaiting your approval.",
                    plan.total_listings,
                    plan.mode,
                    plan.account_count,
                    plan.unique_title_ratio,
                    plan.safety_score
                );
                plan_out = Some(plan.clone());
                (sum, json!(plan))
            })
        }
        "get_30_day_analytics" => {
            let summary = get_30_day_analytics_summary(db);
            Ok(("Fetched 30-day performance analytics.".into(), summary))
        }
        "get_live_telemetry" => {
            let t = system_telemetry_snapshot();
            let sec = security_posture_report();
            let ram = live_ram_budget_snapshot();
            Ok((
                format!(
                    "CPU {}%, RAM {}/{} GB ({} live AI agent slots).",
                    t["cpuPercent"], t["memoryUsedGb"], t["memoryTotalGb"], ram.max_ai_agent_slots
                ),
                json!({ "telemetry": t, "security": sec, "ramBudget": ram }),
            ))
        }
        "check_system_requirements" => {
            let r = evaluate_system_requirements();
            let ram = live_ram_budget_snapshot();
            Ok((
                format!(
                    "Hardware Tier: {} ({} cores, {:.1} GB RAM, up to {} live AI agents & {} browser workers).",
                    r.overall_tier,
                    r.cpu_cores,
                    r.total_ram_gb,
                    ram.max_ai_agent_slots,
                    r.recommended_max_workers
                ),
                json!(r),
            ))
        }
        "search_us_locations" => {
            let st = args["state"].as_str().unwrap_or("TX");
            let q = args["query"].as_str().unwrap_or("");
            db.search_location_cities(st, q, 15).map(|rows| {
                (
                    format!("Found {} US Census cities in {st}.", rows.len()),
                    json!(rows),
                )
            })
        }
        "list_drafts" => db.load_facebook_drafts(30).map(|d| {
            (
                format!("Loaded {} recent Marketplace draft(s).", d.len()),
                json!(d),
            )
        }),
        "sync_github_tool_pack" => sync_github_registry(args["url"].as_str())
            .await
            .map(|r| (r.message.clone(), json!(r))),
        "list_github_tool_macros" => {
            let st = registry_status_summary();
            Ok((
                format!("{} verified GitHub tool macro(s) ready.", st.macro_count),
                json!(st),
            ))
        }
        "web_search" => {
            let q = args["query"]
                .as_str()
                .or_else(|| args["q"].as_str())
                .unwrap_or("")
                .trim();
            let lim = args["limit"].as_u64().unwrap_or(5).clamp(1, 8) as usize;
            web_search_duckduckgo(q, lim).await.map(|r| {
                let sum = format!("Found {} web result(s) for '{}'.", r.hits.len(), r.query);
                (sum, json!(r))
            })
        }
        "fetch_webpage" => {
            let u = args["url"].as_str().unwrap_or("");
            let max_c = args["maxChars"].as_u64().unwrap_or(4800) as usize;
            fetch_webpage_clean(u, max_c).await.map(|p| {
                (
                    format!("Read '{}' ({} chars).", if p.title.is_empty() { &p.url } else { &p.title }, p.char_count),
                    json!(p),
                )
            })
        }
        "studio_toolchain_status" => {
            let tc = inspect_studio_toolchain();
            let b = if tc.blender_available {
                format!("{} ready", tc.blender_version)
            } else {
                "Blender optional".into()
            };
            Ok((
                format!("Built-in 3D Inked Cartoon, Sculta PBR 3D, PixelCore, Make-The-Film ready; local Blender: {b}."),
                json!(tc),
            ))
        }
        "render_blender_scene" => {
            let prompt_s = args["prompt"]
                .as_str()
                .or_else(|| args["title"].as_str())
                .unwrap_or("Editorial 3D studio centerpiece")
                .to_string();
            let title_s = args["title"]
                .as_str()
                .map(ToString::to_string)
                .unwrap_or_else(|| prompt_s.chars().take(42).collect());
            let aspect_s = args["aspectRatio"]
                .as_str()
                .unwrap_or("16:9")
                .to_string();
            let accent_s = args["accentHex"]
                .as_str()
                .unwrap_or("#10B981")
                .to_string();
            let niche_s = args["niche"].as_str().unwrap_or("studio_3d").to_string();
            let res = tokio::task::spawn_blocking(move || {
                render_blender_studio_still(&title_s, &prompt_s, &niche_s, &aspect_s, &accent_s)
            })
            .await
            .map_err(|e| format!("Blender task interrupted: {e}"))
            .and_then(|inner| inner);
            res.map(|out| {
                let sum = format!("{} Saved to Creator Library.", out.message);
                (sum, json!(out))
            })
        }
        "list_creator_exports" => {
            let items = list_creator_exports();
            Ok((
                format!("Found {} saved file(s) in Creator Library.", items.len()),
                json!({ "count": items.len(), "exports": items }),
            ))
        }
        "synthesize_studio_music" => {
            let mood = args["mood"].as_str().unwrap_or("minimal_pulse");
            let dur = args["durationSecs"].as_f64().unwrap_or(10.0) as f32;
            synthesize_studio_music_wav(mood, dur).map(|src_path| {
                let exports_dir = user_data_dir().join("creator_studio").join("exports");
                let _ = fs::create_dir_all(&exports_dir);
                let fname = format!("music_{}_{}.wav", mood, Utc::now().format("%Y%m%d_%H%M%S"));
                let out_path = exports_dir.join(&fname);
                let saved = if Path::new(&src_path).is_file() {
                    fs::copy(&src_path, &out_path).is_ok()
                } else {
                    false
                };
                let final_path = if saved {
                    out_path.to_string_lossy().to_string()
                } else {
                    src_path
                };
                (
                    format!("Synthesized {:.0}s '{}' studio music bed ({fname}).", dur.clamp(3.0, 600.0), mood),
                    json!({ "ok": Path::new(&final_path).is_file(), "mood": mood, "durationSecs": dur.clamp(3.0, 600.0), "path": final_path }),
                )
            })
        }
        "list_desktop_windows" => {
            let wins = tokio::task::spawn_blocking(list_desktop_windows)
                .await
                .unwrap_or_default();
            Ok((
                format!("Found {} open visible desktop window(s).", wins.len()),
                json!({ "count": wins.len(), "windows": wins }),
            ))
        }
        "capture_window_uia_map" => {
            let title_q = args["windowTitle"]
                .as_str()
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .map(str::to_ascii_lowercase);
            let target_hwnd = if let Some(ql) = title_q {
                tokio::task::spawn_blocking(list_desktop_windows)
                    .await
                    .unwrap_or_default()
                    .into_iter()
                    .find(|w| w.title.to_ascii_lowercase().contains(&ql))
                    .map(|w| w.hwnd)
            } else {
                None
            };
            let max_el = args["maxElements"].as_u64().unwrap_or(55).clamp(10, 120) as usize;
            capture_window_uia_map(target_hwnd, true, max_el)
                .await
                .map(|m| {
                    (
                        format!(
                            "Mapped {} clickable controls in '{}'.",
                            m.element_count, m.window_title
                        ),
                        json!(m),
                    )
                })
        }
        "open_url" => {
            let u = args["url"].as_str().unwrap_or("");
            open_url_in_os(u).map(|_| {
                (
                    format!("Opened {} in your default browser.", u),
                    json!({ "ok": true, "url": u }),
                )
            })
        }
        "read_clipboard" => {
            tokio::task::spawn_blocking(read_windows_clipboard_safe)
                .await
                .map_err(|e| format!("Clipboard task failed: {e}"))
                .and_then(|inner| inner)
                .map(|txt| {
                    let len = txt.chars().count();
                    let msg_out = if len == 0 {
                        "Your Windows clipboard has no plain text right now.".into()
                    } else {
                        format!("Read {len} character(s) from your Windows clipboard.")
                    };
                    (msg_out, json!({ "length": len, "text": txt }))
                })
        }
        "list_workspace_files" => {
            let folder = args["folder"].as_str().or_else(|| args["path"].as_str());
            let lim = args["limit"].as_u64().unwrap_or(25) as usize;
            safe_list_workspace_files(folder, lim).map(|v| {
                let c = v["count"].as_u64().unwrap_or(0);
                (format!("Listed {c} file(s) in {}.", v["folder"].as_str().unwrap_or("folder")), v)
            })
        }
        "read_text_file" => {
            let path = args["path"].as_str().unwrap_or("");
            safe_read_text_file(path, 12_000).map(|v| {
                (
                    format!("Read {} bytes from {}.", v["sizeBytes"].as_u64().unwrap_or(0), path),
                    v,
                )
            })
        }
        "inspect_video_media" => {
            let path = args["path"].as_str().unwrap_or("");
            inspect_video_media(path).map(|rep| (rep.agent_summary.clone(), json!(rep)))
        }
        "inspect_audio_media" => {
            let path = args["path"].as_str().unwrap_or("");
            inspect_audio_media(path).map(|rep| (rep.agent_summary.clone(), json!(rep)))
        }
        "list_social_channels" => {
            let ch = load_social_channels(db);
            let conn = ch.iter().filter(|c| c.connected).count();
            Ok((
                format!("Found {} social channel(s) ({conn} connected).", ch.len()),
                json!({ "total": ch.len(), "connected": conn, "channels": ch }),
            ))
        }
        "list_autopilot_pipelines" => {
            let pipes = load_autopilot_pipelines(db);
            let on = pipes.iter().filter(|p| p.enabled).count();
            Ok((
                format!("Found {} daily autopilot pipeline(s) ({on} active).", pipes.len()),
                json!({ "total": pipes.len(), "active": on, "pipelines": pipes }),
            ))
        }
        "create_autopilot_pipeline" => {
            let name = args["name"]
                .as_str()
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or("Daily Studio Autopilot");
            let topic = args["topic"]
                .as_str()
                .or_else(|| args["prompt"].as_str())
                .map(str::trim)
                .filter(|s| !s.is_empty())
                .unwrap_or(name);
            let engine = args["niche"]
                .as_str()
                .or_else(|| args["engine"].as_str())
                .unwrap_or("cartoon_story");
            let ppd = args["postsPerDay"].as_u64().unwrap_or(1).clamp(1, 4) as u32;
            let pipe = DailyAutopilotPipeline {
                id: String::new(),
                name: name.to_string(),
                enabled: true,
                source_mode: "topic".into(),
                topic: topic.to_string(),
                engine: engine.to_string(),
                output_kind: "video".into(),
                target_platforms: vec!["instagram".into(), "tiktok".into(), "youtube_shorts".into()],
                posts_per_day: ppd,
                post_time_local: args["postTime"].as_str().unwrap_or("10:00").into(),
                approval_mode: "review_first".into(),
                comment_dm_keyword: String::new(),
                comment_dm_reply: String::new(),
                evergreen_recycle: true,
                ai_effort: "max".into(),
                last_run_at: String::new(),
                total_generated: 0,
            };
            save_autopilot_pipeline(db, pipe).map(|all| {
                (
                    format!("Created daily autopilot '{name}' ({ppd} post/day on '{topic}')."),
                    json!({ "ok": true, "totalPipelines": all.len(), "name": name, "topic": topic }),
                )
            })
        }
        "get_auto_inbox_status" => {
            let cfg = load_auto_inbox_config(db);
            let log = load_auto_inbox_log(db);
            Ok((
                format!(
                    "Auto-Inbox is {} ({} logged replies, tone '{}').",
                    if cfg.enabled { "ENABLED" } else { "OFF" },
                    log.len(),
                    cfg.tone
                ),
                json!({ "config": cfg, "recentReplies": log.iter().take(10).cloned().collect::<Vec<_>>() }),
            ))
        }
        "list_ppc_campaigns" => {
            let camps = load_ppc_campaigns();
            let metrics = ppc_summary_metrics(&camps);
            Ok((
                format!("Found {} Pay-Per-Call campaign(s).", camps.len()),
                json!({ "count": camps.len(), "campaigns": camps, "metrics": metrics }),
            ))
        }
        "create_ppc_campaign" => {
            let name = args["name"].as_str().unwrap_or("Local Service PPC");
            let niche = args["niche"].as_str().unwrap_or("roofing");
            let phone = args["phone"].as_str().unwrap_or("(555) 010-2026");
            let city = args["city"].as_str().unwrap_or("Dallas, TX");
            let notes = args["notes"].as_str().unwrap_or("Created by Aria Assistant");
            create_ppc_campaign(
                niche,
                name,
                vec![phone.to_string()],
                vec![city.to_string()],
                notes,
            )
            .map(|c| {
                (
                    format!("Created Pay-Per-Call campaign '{}' for {} in {}.", c.name, niche, city),
                    json!(c),
                )
            })
        }
        "score_listing_copy" => {
            let title = args["title"].as_str().unwrap_or("");
            let desc = args["description"].as_str().unwrap_or("");
            let price = args["price"].as_str().unwrap_or("0");
            let scored = score_listing_content(title, desc, price);
            Ok((
                format!("Listing quality score: {}/100 ({}).", scored.score, scored.grade),
                json!(scored),
            ))
        }
        "spin_listing_variations" => {
            let tpl = args["template"]
                .as_str()
                .or_else(|| args["title"].as_str())
                .unwrap_or("{Modern|Clean|Premium} Item Ready Today");
            let cnt = args["count"].as_u64().unwrap_or(5).clamp(1, 20) as usize;
            let vars = spin_variations(tpl, cnt);
            let fancy = vars.first().map(|s| to_fancy_font(s, "bold_sans")).unwrap_or_default();
            Ok((
                format!("Generated {} unique listing copy variation(s).", vars.len()),
                json!({ "variations": vars, "boldPreview": fancy }),
            ))
        }
        "save_user_preference" => {
            let cat = args["category"].as_str().unwrap_or("preference");
            let label = args["label"].as_str().unwrap_or("Note");
            let val = args["value"].as_str().unwrap_or("");
            if val.trim().is_empty() {
                Err("Preference value cannot be empty.".into())
            } else {
                upsert_memory_preference(cat, label, val).map(|m| {
                    (
                        format!("Saved '{label}: {val}' to Aria's encrypted memory."),
                        json!({ "ok": true, "totalPreferences": m.preferences.len() }),
                    )
                })
            }
        }
        "list_user_memories" => {
            let m = load_protected_memory();
            Ok((
                format!("Recalled {} saved personal preference(s).", m.preferences.len()),
                json!({
                    "displayName": m.user_display_name,
                    "voicePreset": m.preferred_voice_preset,
                    "preferences": m.preferences,
                }),
            ))
        }
        "list_aria_tools" => {
            let catalog = aria_tool_catalog_live();
            let ready = catalog.iter().filter(|t| t.available).count();
            Ok((
                format!("{} live MarketDesk tools available ({ready} ready right now).", catalog.len()),
                json!({ "total": catalog.len(), "ready": ready, "tools": catalog }),
            ))
        }
        "report_bug_or_improvement" => {
            let draft = DeskPilotBugDraft {
                error_type: args["errorType"]
                    .as_str()
                    .unwrap_or("agent_feature_request")
                    .to_string(),
                error_message: args["summary"]
                    .as_str()
                    .or_else(|| args["message"].as_str())
                    .unwrap_or("Operator improvement / bug report")
                    .to_string(),
                notes: args["notes"].as_str().unwrap_or("").to_string(),
            };
            bug_out = Some(draft.clone());
            Ok((
                "Prepared sanitized bug/improvement report for server delivery.".into(),
                json!(draft),
            ))
        }
        other => Err(format!("Unsupported MarketDesk tool '{other}'.")),
    };

    let ms = t0.elapsed().as_millis() as u64;
    match res {
        Ok((summary, val)) => (
            make_trace(tool, true, summary, ms),
            val,
            plan_out,
            bug_out,
        ),
        Err(err) => (
            make_trace(tool, false, redact_sensitive_text(&err), ms),
            json!({ "error": err }),
            None,
            None,
        ),
    }
}

fn build_code_project_from_scene_program(prog: &SceneProgramV2, source_image_path: Option<String>) -> CodeStudioProject {
    let mut proj = build_code_studio_project(&CodeStudioGenerateRequest {
        prompt: prog.prompt.clone(),
        title: prog.title.clone(),
        price: String::new(),
        city: String::new(),
        engine: prog.niche.clone(),
        aspect_ratio: prog.aspect_ratio.clone(),
        output_kind: prog.output_kind.clone(),
        template_id: String::new(),
        accent_hex: prog.palette.primary_hex.clone(),
        source_image_path,
    });
    proj.title = prog.title.clone();
    proj.voiceover_script = prog.voiceover_script.clone();
    proj.scene_program = Some(prog.clone());
    proj
}

/// Executes one full Aria companion / planner / autonomous operator turn.
pub async fn run_deskpilot_turn(
    db: &Database,
    req: DeskPilotTurnRequest,
) -> Result<DeskPilotTurnResponse, String> {
    let started = Instant::now();
    let msg = req.message.trim();
    if msg.is_empty() {
        return Err("Say or type a message for Aria.".into());
    }

    // Security policy pre-check
    validate_agent_tool_call("list_accounts", msg)?;

    // Learn natural user preferences & resolve friendly display name
    learn_from_user_message(msg);
    let user_name = resolve_user_display_name(db, req.user_display_name.as_deref());
    let mem_store = load_protected_memory();

    let active_mode = req
        .agent_mode
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or("chat")
        .to_ascii_lowercase();
    let complexity = classify_turn_complexity(msg, &active_mode);

    let mut tool_trace: Vec<DeskPilotToolTrace> = Vec::new();
    let mut screen_preview_data_url: Option<String> = None;
    let mut screen_extracted: Option<Value> = None;
    let mut studio_project: Option<CodeStudioProject> = None;
    let mut scene_program: Option<SceneProgramV2> = None;
    let mut agentic_plan: Option<AgenticPlanSpec> = None;
    let mut computer_use_report: Option<ComputerUseRunReport> = None;
    let mut pinterest_pins: Vec<PinterestVisualPin> = Vec::new();
    let mut uia_window_title: Option<String> = None;
    let mut video_report: Option<VideoInspectionReport> = None;
    let mut audio_report: Option<AudioInspectionReport> = None;
    let mut blender_preview_data_url: Option<String> = None;
    let mut blender_output_path: Option<String> = None;
    let mut active_parent = "Aria".to_string();
    let mut backup_promoted = false;
    let mut used_provider = "aria-local".to_string();
    let mut used_model = "aria-core".to_string();

    // Immediate immutable creator attribution check ("Who made you?")
    if let Some(creator_reply) = maybe_creator_attribution_reply(msg, &user_name) {
        let now_iso = Utc::now().to_rfc3339();
        append_memory_at(
            &user_data_dir(),
            DeskPilotMemoryItem {
                role: "user".into(),
                text: msg.to_string(),
                timestamp: now_iso.clone(),
                tools_used: vec![],
            },
        );
        append_memory_at(
            &user_data_dir(),
            DeskPilotMemoryItem {
                role: "assistant".into(),
                text: creator_reply.clone(),
                timestamp: now_iso,
                tools_used: vec![],
            },
        );
        return Ok(DeskPilotTurnResponse {
            ok: true,
            reply_markdown: creator_reply.clone(),
            spoken_summary: prepare_spoken_summary(&creator_reply, 180),
            tool_trace,
            pending_plan: None,
            screen_preview_data_url: None,
            bug_report_draft: None,
            used_provider: "aria".into(),
            used_model: "Aria Core".into(),
            used_effort: "auto".into(),
            thinking_summary: None,
            auto_launched: false,
            auto_launch_job_id: None,
            studio_project: None,
            scene_program: None,
            agentic_plan: None,
            computer_use_report: None,
            pinterest_pins: Vec::new(),
            uia_window_title: None,
            video_report: None,
            audio_report: None,
            blender_preview_data_url: None,
            blender_output_path: None,
            active_parent: "Aria".into(),
            backup_promoted: false,
            creative_questions: None,
            context_usage: None,
            studio_job_id: None,
            latency_ms: started.elapsed().as_millis() as u64,
        });
    }

    // Native Multimodal Attachment Inspection (Video .mp4/.mov/.webm or Audio .wav/.mp3/.m4a/.ogg)
    let mut attached_context = String::new();
    if let Some(att_path) = req
        .attached_file_path
        .as_deref()
        .map(str::trim)
        .filter(|s| !s.is_empty())
    {
        let ext = Path::new(att_path)
            .extension()
            .and_then(|e| e.to_str())
            .unwrap_or("")
            .to_ascii_lowercase();
        if matches!(ext.as_str(), "mp4" | "mov" | "webm" | "mkv" | "m4v") {
            let t0 = Instant::now();
            match inspect_video_media(att_path) {
                Ok(rep) => {
                    attached_context = rep.agent_summary.clone();
                    tool_trace.push(make_trace(
                        "inspect_video_media",
                        true,
                        rep.agent_summary.clone(),
                        t0.elapsed().as_millis() as u64,
                    ));
                    video_report = Some(rep);
                }
                Err(e) => {
                    tool_trace.push(make_trace(
                        "inspect_video_media",
                        false,
                        e,
                        t0.elapsed().as_millis() as u64,
                    ));
                }
            }
        } else if matches!(ext.as_str(), "wav" | "mp3" | "m4a" | "ogg" | "flac") {
            let t0 = Instant::now();
            match inspect_audio_media(att_path) {
                Ok(rep) => {
                    attached_context = rep.agent_summary.clone();
                    tool_trace.push(make_trace(
                        "inspect_audio_media",
                        true,
                        rep.agent_summary.clone(),
                        t0.elapsed().as_millis() as u64,
                    ));
                    audio_report = Some(rep);
                }
                Err(e) => {
                    tool_trace.push(make_trace(
                        "inspect_audio_media",
                        false,
                        e,
                        t0.elapsed().as_millis() as u64,
                    ));
                }
            }
        }
    }

    let lower = msg.to_ascii_lowercase();
    let mut pending_plan: Option<ShardedCampaignPlan> = None;
    let mut bug_report_draft: Option<DeskPilotBugDraft> = None;
    let mut final_reply = String::new();
    let mut spoken_summary = String::new();
    let mut used_effort = req
        .effort
        .clone()
        .filter(|s| !s.trim().is_empty())
        .unwrap_or_else(|| "auto".into());
    let mut thinking_summary: Option<String> = None;
    let mut creative_questions: Option<CreativeDirectionPrompt> = None;
    let mut studio_job_id: Option<String> = None;
    let thread_tag = req.thread_id.clone().unwrap_or_else(|| "default".into());

    ACTIVE_ARIA_TURNS.fetch_add(1, Ordering::AcqRel);
    struct ActiveAriaGuard;
    impl Drop for ActiveAriaGuard {
        fn drop(&mut self) {
            ACTIVE_ARIA_TURNS.fetch_sub(1, Ordering::AcqRel);
        }
    }
    let _active_turn_guard = ActiveAriaGuard;

    emit_turn_step(AriaTurnStepEvent {
        thread_id: thread_tag.clone(),
        step_id: "step_init".into(),
        status: "running".into(),
        label: "Analyzing request & context".into(),
        tool: "router".into(),
        detail: format!("Mode: {active_mode} · Checking tools & saved preferences"),
        elapsed_ms: 0,
    });

    let is_explicit_bug_report = lower.contains("report a bug")
        || lower.contains("report bug")
        || lower.contains("submit bug")
        || lower.contains("report error")
        || lower.contains("feature request")
        || lower.contains("send feedback")
        || lower.contains("send report");

    let is_sharded_marketplace_ask = (lower.contains("50")
        || lower.contains("listing")
        || lower.contains("campaign")
        || lower.contains("post "))
        && (lower.contains("account")
            || lower.contains("all")
            || lower.contains("publish")
            || lower.contains("do ")
            || lower.contains("create ")
            || lower.contains("marketplace"));

    let wants_screen_inspect = lower.contains("see my screen")
        || lower.contains("what am i watching")
        || lower.contains("what i am watching")
        || lower.contains("what is on my screen")
        || lower.contains("what's on my screen")
        || lower.contains("look at my screen")
        || lower.contains("pc screen")
        || lower.contains("on my screen")
        || lower.starts_with("/screen");

    let wants_pinterest = lower.starts_with("/pinterest")
        || lower.contains("pinterest")
        || (lower.contains("hero image") && (lower.contains("find") || lower.contains("search")));

    let wants_plan_mode = active_mode == "plan" || lower.starts_with("/plan ");

    let wants_tools_directory = lower == "/tools"
        || lower.starts_with("/tools ")
        || lower.contains("what tools do you have")
        || lower.contains("which tools do you have")
        || lower.contains("list your tools")
        || lower.contains("show your tools")
        || lower.contains("what tools can you use")
        || lower.contains("list all tools");

    let wants_blender_direct = lower.starts_with("/blender")
        || ((lower.contains("in blender")
            || lower.contains("with blender")
            || lower.contains("using blender")
            || lower.contains("blender render")
            || lower.contains("blendrelay"))
            && (lower.contains("render")
                || lower.contains("make")
                || lower.contains("create")
                || lower.contains("generate")
                || lower.contains("build")
                || lower.starts_with("/blender")));

    let wants_web_search_direct = lower.starts_with("/web ")
        || lower.starts_with("/search ")
        || lower.starts_with("search the web for ")
        || lower.starts_with("web search ");

    let wants_windows_list = lower == "/windows"
        || lower.starts_with("/windows ")
        || lower.contains("what windows are open")
        || lower.contains("list open windows")
        || lower.contains("list my open windows")
        || lower.contains("which apps are open");

    let wants_score_copy = lower.starts_with("/score ");

    let wants_generative_media = !wants_blender_direct
        && !wants_tools_directory
        && (lower.starts_with("/3d")
        || lower.starts_with("/cartoon")
        || lower.starts_with("/video")
        || lower.starts_with("/motion")
        || lower.starts_with("/image")
        || lower.starts_with("/anime")
        || lower.starts_with("/pixel")
        || ((lower.contains("cartoon")
            || lower.contains("video")
            || lower.contains("animation")
            || lower.contains("animated")
            || lower.contains("anime")
            || lower.contains("comic")
            || lower.contains("reel")
            || lower.contains("short")
            || lower.contains("3d")
            || lower.contains("turntable")
            || lower.contains("visualizer")
            || lower.contains("pixel")
            || lower.contains("pixelcore")
            || lower.contains("sculta")
            || lower.contains("bonedry")
            || lower.contains("jolteon")
            || lower.contains("make-the-film")
            || lower.contains("poster")
            || lower.contains("thumbnail"))
            && (lower.contains("make")
                || lower.contains("create")
                || lower.contains("generate")
                || lower.contains("build")
                || lower.contains("design")
                || lower.contains("draw")
                || lower.contains("render")
                || lower.contains("transform")
                || lower.contains("convert")
                || lower.contains("turn ")
                || lower.contains("upgrade")
                || lower.contains("remake")
                || lower.contains("redo")
                || lower.contains("switch")
                || lower.contains("animate")
                || lower.contains("use "))));

    let wants_skydive_action = !wants_generative_media
        && !wants_blender_direct
        && !wants_tools_directory
        && !wants_web_search_direct
        && !wants_windows_list
        && !wants_score_copy
        && (lower.starts_with("/pc ")
            || (active_mode == "autonomous"
                && req.allow_screen_vision
                && !is_sharded_marketplace_ask
                && !wants_screen_inspect)
            || (req.allow_screen_vision
                && (lower.starts_with("click ")
                    || lower.starts_with("open ")
                    || lower.starts_with("type ")
                    || lower.contains("control my pc")
                    || lower.contains("use my computer"))));

    // Priority 0: Explicit Screen Vision for Marketplace campaign extraction ONLY when user asks for Marketplace listings + screen
    if req.allow_screen_vision && is_sharded_marketplace_ask && wants_screen_inspect {
        let cap_start = Instant::now();
        if let Ok(Ok(frame)) = tokio::task::spawn_blocking(capture_primary_screen_ram).await {
            screen_preview_data_url = Some(frame.data_url.clone());
            let vis_prompt = format!(
                "User asked: \"{msg}\". Extract visible product/campaign details from this screenshot into compact JSON with keys: title, titles, price, description, category, condition, mode, locations, totalListings."
            );
            if let Ok((txt, prov, mdl)) = route_ai_vision_request(
                db,
                "Extract exact visible campaign details into strict JSON.",
                &vis_prompt,
                &frame.jpeg_b64,
            )
            .await
            {
                used_provider = prov;
                used_model = mdl;
                screen_extracted = extract_json_object(&txt);
                tool_trace.push(make_trace(
                    "capture_screen_context",
                    true,
                    format!(
                        "Captured {}×{} screen and extracted campaign context.",
                        frame.width, frame.height
                    ),
                    cap_start.elapsed().as_millis() as u64,
                ));
            }
        }
    }

    // Main Clean Dispatch Tree
    if wants_tools_directory {
        let (tr_tools, val_tools, _, _) =
            execute_typed_tool(db, "list_aria_tools", &json!({}), None).await;
        let (tr_tc, val_tc, _, _) =
            execute_typed_tool(db, "studio_toolchain_status", &json!({}), None).await;
        tool_trace.push(tr_tools);
        tool_trace.push(tr_tc);
        let total = val_tools["total"].as_u64().unwrap_or(0);
        let ready = val_tools["ready"].as_u64().unwrap_or(0);
        let blender_line = if val_tc["blenderAvailable"].as_bool().unwrap_or(false) {
            format!("**{}** (ready for silent studio renders)", val_tc["blenderVersion"].as_str().unwrap_or("Blender"))
        } else {
            "Not installed (built-in 3D engines ready)".into()
        };
        final_reply = format!(
            "### My Live Toolbox ({ready}/{total} Ready Now)\n\
            - **Creative Studio & 3D:** 3D Inked Cartoon Worlds, Sculta PBR 3D Showcase, PixelCore Lit Pixel Art, Make-The-Film Motion Canvas, Editorial HD Posters, Studio Music Synth, Pinterest Visuals, and local Blender: {blender_line}\n\
            - **Live Web Research:** Real-time Web Search (`/web`), Public Webpage Reader, and fact lookup for scripts & pricing\n\
            - **Desktop & Files:** Screen Vision, Open Windows List (`/windows`), Deterministic Window Control Maps (`@e1..@eN`), Guarded Skydive PC Control (`/pc`), Safe Folder/Text Reader, Clipboard Reader, and Browser Launcher\n\
            - **Media Perception:** Native Video Analyzer (`.mp4`/`.mov`) & Audio/BPM Analyzer (`.wav`/`.mp3`)\n\
            - **Growth & Autopilot:** Daily Content Autopilot Schedules, Connected Social Channels, Auto-Inbox Status, and Pay-Per-Call Campaigns\n\
            - **Commerce & Copy:** 50x Anti-Duplicate Bulk Planner (`/50x`), Listing Copy Scorer (`/score`), Spintax & Styled Fonts, NHTSA VIN Decoder, Store URL Import, US Census City Search, Drafts & 30-Day Results\n\
            - **Memory & PC Health:** Live CPU/RAM Stats, Dynamic RAM Agent Budget, and Encrypted Personal Preferences\n\n\
            Just tell me what you want to make, research, or automate — or click the **Tools** button below to pick a starter."
        );
        spoken_summary = format!(
            "I have {ready} live tools ready right now, including 3D cartoons, Blender renders, web search, screen control, autopilot schedules, and Marketplace tools."
        );
        used_provider = "aria-tools".into();
        used_model = "Live Tool Registry".into();
    } else if wants_blender_direct {
        let clean_prompt = msg
            .trim_start_matches("/blender")
            .trim()
            .to_string();
        let prompt_arg = if clean_prompt.is_empty() {
            "Editorial 3D studio centerpiece".to_string()
        } else {
            clean_prompt
        };
        let aspect = if lower.contains("9:16") || lower.contains("vertical") {
            "9:16"
        } else if lower.contains("1:1") || lower.contains("square") {
            "1:1"
        } else {
            "16:9"
        };
        let (tr, val, _, _) = execute_typed_tool(
            db,
            "render_blender_scene",
            &json!({
                "prompt": prompt_arg,
                "title": prompt_arg.chars().take(40).collect::<String>(),
                "aspectRatio": aspect,
            }),
            None,
        )
        .await;
        let ok = tr.ok;
        let sum = tr.summary.clone();
        tool_trace.push(tr);
        if ok {
            let preview = val["previewDataUrl"].as_str().unwrap_or("").to_string();
            let out_path = val["outputPath"].as_str().unwrap_or("").to_string();
            let eng = val["engineUsed"].as_str().unwrap_or("Blender").to_string();
            if !preview.is_empty() {
                blender_preview_data_url = Some(preview);
            }
            if !out_path.is_empty() {
                blender_output_path = Some(out_path.clone());
            }
            final_reply = format!(
                "### Rendered with {eng}\nBuilt your studio still for **\"{prompt_arg}\"** (`{aspect}`) with 3-point Jolteon lighting and saved it straight to your **Creator Library**."
            );
            spoken_summary = format!("Done! Your {eng} studio render is ready and saved to your Creator Library.");
            used_provider = "blendrelay".into();
            used_model = eng;
        } else {
            final_reply = format!("### Blender Render Unavailable\n{sum}\n\nYou can still render this instantly with `/3d {prompt_arg}` using the built-in Sculta PBR 3D engine.");
            spoken_summary = sum;
        }
    } else if wants_web_search_direct {
        let clean_q = msg
            .trim_start_matches("/web")
            .trim_start_matches("/search")
            .trim_start_matches("search the web for")
            .trim_start_matches("web search")
            .trim();
        let (tr, val, _, _) = execute_typed_tool(
            db,
            "web_search",
            &json!({ "query": clean_q, "limit": 6 }),
            None,
        )
        .await;
        let ok = tr.ok;
        let sum = tr.summary.clone();
        tool_trace.push(tr);
        if ok {
            let hits = val["hits"].as_array().cloned().unwrap_or_default();
            if hits.is_empty() {
                final_reply = format!("I searched the web for **\"{clean_q}\"** but didn't get matching snippets back. Try rephrasing with more specific keywords.");
                spoken_summary = format!("I didn't find web matches for {clean_q}.");
            } else {
                let mut md = format!("### Web Research: {clean_q}\n");
                for h in hits.iter().take(6) {
                    let t = h["title"].as_str().unwrap_or("Result");
                    let u = h["url"].as_str().unwrap_or("");
                    let sn = h["snippet"].as_str().unwrap_or("");
                    if !u.is_empty() {
                        md.push_str(&format!("- **[{t}]({u})**"));
                    } else {
                        md.push_str(&format!("- **{t}**"));
                    }
                    if !sn.is_empty() {
                        md.push_str(&format!(" — {sn}"));
                    }
                    md.push('\n');
                }
                final_reply = md;
                spoken_summary = format!("I found {} web results for {clean_q}.", hits.len());
            }
            used_provider = "web-research".into();
            used_model = val["source"].as_str().unwrap_or("web_search").into();
        } else {
            final_reply = format!("Couldn't reach live web search right now: {sum}");
            spoken_summary = "Web search couldn't connect right now.".into();
        }
    } else if wants_windows_list {
        let (tr, val, _, _) =
            execute_typed_tool(db, "list_desktop_windows", &json!({}), None).await;
        tool_trace.push(tr);
        let wins = val["windows"].as_array().cloned().unwrap_or_default();
        let lines: Vec<String> = wins
            .iter()
            .take(16)
            .map(|w| {
                let title = w["title"].as_str().unwrap_or("Untitled Window");
                let w_px = w["width"].as_i64().unwrap_or(0);
                let h_px = w["height"].as_i64().unwrap_or(0);
                format!("- **{title}** ({w_px}×{h_px})")
            })
            .collect();
        final_reply = if lines.is_empty() {
            "I didn't detect any visible open desktop windows right now.".into()
        } else {
            format!("### Open Desktop Windows ({})\n{}", wins.len(), lines.join("\n"))
        };
        spoken_summary = format!("You currently have {} open desktop windows.", wins.len());
        used_provider = "windows-uia".into();
        used_model = "Window Mapper".into();
    } else if wants_score_copy {
        let raw_copy = msg.trim_start_matches("/score").trim();
        let parts: Vec<&str> = raw_copy.split('|').map(str::trim).collect();
        let title = parts.first().copied().unwrap_or(raw_copy);
        let desc = parts.get(1).copied().unwrap_or(raw_copy);
        let price = parts.get(2).copied().unwrap_or("199");
        let (tr, val, _, _) = execute_typed_tool(
            db,
            "score_listing_copy",
            &json!({ "title": title, "description": desc, "price": price }),
            None,
        )
        .await;
        tool_trace.push(tr);
        let score = val["score"].as_i64().unwrap_or(0);
        let grade = val["grade"].as_str().unwrap_or("B");
        let tips: Vec<String> = val["suggestions"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|v| v.as_str().map(|s| format!("- {s}")))
            .collect();
        let warns: Vec<String> = val["warnings"]
            .as_array()
            .into_iter()
            .flatten()
            .filter_map(|v| v.as_str().map(|s| format!("- {s}")))
            .collect();
        final_reply = format!(
            "### Listing Copy Score: {score}/100 (Grade {grade})\n{}{}",
            if warns.is_empty() { String::new() } else { format!("**Warnings:**\n{}\n\n", warns.join("\n")) },
            if tips.is_empty() { "Your listing copy looks strong and ready to post!".to_string() } else { format!("**Quick Improvements:**\n{}", tips.join("\n")) }
        );
        spoken_summary = format!("Your listing copy scored {score} out of 100, grade {grade}.");
        used_provider = "listing-scorer".into();
        used_model = "Copy Scorer".into();
    } else if is_explicit_bug_report {
        let (tr, _, _, bug) = execute_typed_tool(
            db,
            "report_bug_or_improvement",
            &json!({
                "errorType": if lower.contains("feature") || lower.contains("feedback") { "agent_feature_request" } else { "user_bug_report" },
                "summary": msg,
                "notes": "Submitted via Aria Assistant."
            }),
            screen_extracted.as_ref(),
        )
        .await;
        tool_trace.push(tr);
        bug_report_draft = bug;
        final_reply = "Thanks for letting us know. Your note has been cleaned of private details and sent to our team.".into();
        spoken_summary = "Done. I sent your note to our team.".into();
    } else if wants_plan_mode && !is_sharded_marketplace_ask {
        let clean_goal = msg.trim_start_matches("/plan").trim();
        let plan_spec = build_agentic_plan(if clean_goal.is_empty() { msg } else { clean_goal });
        let steps_md: String = plan_spec
            .steps
            .iter()
            .map(|s| format!("{}. **{}** — {}", s.index, s.title, s.detail))
            .collect::<Vec<_>>()
            .join("\n");
        final_reply = format!(
            "### Agentic Plan Ready\n**Goal:** {}\n\n{}\n\nClick **Execute Plan** below whenever you want me to run these steps.",
            plan_spec.goal, steps_md
        );
        spoken_summary = format!(
            "I drafted a {}-step plan for {}, ready to execute whenever you approve.",
            plan_spec.steps.len(),
            plan_spec.goal
        );
        used_provider = "aria-planner".into();
        used_model = "Agentic Planner".into();
        agentic_plan = Some(plan_spec);
    } else if wants_skydive_action {
        let t0 = Instant::now();
        let goal = msg.trim_start_matches("/pc").trim();
        let run_mode = if lower.contains("guide") || lower.contains("show me") {
            "guide"
        } else {
            "autonomous"
        };
        let report = run_skydive_autonomous_goal(db, goal, run_mode, 6).await;
        uia_window_title = if report.active_window.is_empty() {
            None
        } else {
            Some(report.active_window.clone())
        };
        tool_trace.push(make_trace(
            "computer_use_goal",
            report.ok,
            report.final_summary.clone(),
            t0.elapsed().as_millis() as u64,
        ));
        let step_lines: String = report
            .steps
            .iter()
            .map(|s| format!("- Step {}: {} — {}", s.step, s.action.kind, s.summary))
            .collect::<Vec<_>>()
            .join("\n");
        let clean_summary = if report.final_summary.contains("HTTP 503")
            || report.final_summary.contains("error sending request")
            || report.final_summary.contains('\n')
        {
            "I couldn't reach a vision model right now. Try switching to a vision-capable model or check your connection, and I'll inspect your screen right away.".to_string()
        } else {
            report.final_summary.replace(" | ", " — ")
        };
        final_reply = if step_lines.is_empty() {
            format!("### Desktop Operator ({})\n{}", report.mode, clean_summary)
        } else {
            format!(
                "### Desktop Operator ({})\n{}\n\n{}",
                report.mode, clean_summary, step_lines
            )
        };
        spoken_summary = clean_summary;
        used_provider = "skydive-uia".into();
        used_model = "Windows UIA Operator".into();
        computer_use_report = Some(report);
    } else if wants_screen_inspect && !is_sharded_marketplace_ask {
        if !req.allow_screen_vision {
            final_reply = "Turn on **Screen & PC** in the top bar so I can safely view your active window and map its controls.".into();
            spoken_summary = "Turn on Screen and PC at the top so I can see what you're watching.".into();
        } else {
            let t0 = Instant::now();
            match inspect_live_desktop_with_uia(db, msg).await {
                Ok((answer, preview_url, uia_opt, mdl)) => {
                    screen_preview_data_url = Some(preview_url);
                    let win_title = uia_opt
                        .as_ref()
                        .map(|m| m.window_title.clone())
                        .unwrap_or_default();
                    let el_count = uia_opt.as_ref().map(|m| m.element_count).unwrap_or(0);
                    if !win_title.is_empty() {
                        uia_window_title = Some(win_title.clone());
                    }
                    tool_trace.push(make_trace(
                        "inspect_live_screen",
                        true,
                        format!(
                            "Observed '{}' ({el_count} UIA controls mapped).",
                            if win_title.is_empty() { "Active Desktop" } else { &win_title }
                        ),
                        t0.elapsed().as_millis() as u64,
                    ));
                    final_reply = answer.clone();
                    spoken_summary = answer;
                    used_provider = "screen-vision-uia".into();
                    used_model = mdl;
                }
                Err(e) => {
                    tool_trace.push(make_trace(
                        "inspect_live_screen",
                        false,
                        e.clone(),
                        t0.elapsed().as_millis() as u64,
                    ));
                    final_reply = format!("I couldn't capture your desktop right now: {e}");
                    spoken_summary = "I couldn't capture your screen just now.".into();
                }
            }
        }
    } else if wants_pinterest {
        let t0 = Instant::now();
        let query = msg
            .trim_start_matches("/pinterest")
            .replace("search pinterest for", "")
            .replace("find pinterest", "")
            .replace("pinterest", "")
            .trim()
            .to_string();
        let clean_q = if query.is_empty() {
            "minimal editorial product studio photography".into()
        } else {
            query
        };
        let res = search_pinterest_visuals(&clean_q, 8).await;
        tool_trace.push(make_trace(
            "pinterest_search_visuals",
            res.ok,
            format!("Found {} visual pin(s) for '{}' ({}).", res.pins.len(), clean_q, res.source),
            t0.elapsed().as_millis() as u64,
        ));
        let pal = res.palette_hex.join(", ");
        final_reply = format!(
            "### Visual Inspiration: {clean_q}\nFound **{}** curated reference image(s) with natural palette `{}`.\n\nClick any card below to load it straight into your Studio canvas.",
            res.pins.len(),
            pal
        );
        spoken_summary = format!("I found {} visual references for {clean_q}.", res.pins.len());
        used_provider = "pinterest-visuals".into();
        used_model = res.source;
        pinterest_pins = res.pins;
    } else if wants_generative_media && !is_sharded_marketplace_ask {
        let t0 = Instant::now();
        let explicit_style = if lower.starts_with("/cartoon") || lower.contains("cartoon") {
            "cartoon_story"
        } else if lower.starts_with("/3d") || lower.contains("3d") || lower.contains("turntable") {
            "studio_3d"
        } else if lower.starts_with("/anime") || lower.contains("anime") || lower.contains("comic") {
            "anime_comic"
        } else if lower.starts_with("/motion") {
            "motion_explainer"
        } else if lower.contains("pixel") {
            "pixelcore"
        } else if lower.contains("visualizer") || lower.contains("music") {
            "music_visualizer"
        } else if lower.contains("documentary") || lower.contains("youtube") {
            "youtube_doc"
        } else {
            ""
        };
        let aspect = if lower.contains("16:9") || lower.contains("widescreen") || explicit_style == "youtube_doc" {
            "16:9"
        } else if lower.contains("1:1") || lower.contains("square") || explicit_style == "studio_3d" {
            "1:1"
        } else {
            "9:16"
        };
        let out_kind = if lower.starts_with("/image")
            || lower.contains("poster")
            || lower.contains("thumbnail")
            || (lower.contains("image") && !lower.contains("video"))
        {
            "image"
        } else {
            "video"
        };

        // Ask Codex/OpenCode-style creative direction questions on open-ended video requests
        // so the user chooses length, style, story angle, ratio, camera & music before rendering.
        if let Some(q_prompt) = maybe_build_creative_direction_questions(msg, explicit_style, out_kind) {
            emit_turn_step(AriaTurnStepEvent {
                thread_id: thread_tag.clone(),
                step_id: "step_direction".into(),
                status: "done".into(),
                label: "Prepared 6 creative direction suggestions".into(),
                tool: "creative_director".into(),
                detail: "Length, visual style, story mood, aspect ratio, camera motion & free music".into(),
                elapsed_ms: started.elapsed().as_millis() as u64,
            });
            tool_trace.push(make_trace(
                "creative_director_questions",
                true,
                "Prepared interactive creative direction choices (length, style, ratio, camera & music).",
                t0.elapsed().as_millis() as u64,
            ));
            final_reply = q_prompt.intro.clone();
            spoken_summary = format!("I prepared quick length, style, camera, and music picks for your video, {user_name}.");
            used_provider = "openfield-director".into();
            used_model = "Creative Director".into();
            creative_questions = Some(q_prompt);
        } else {
            emit_turn_step(AriaTurnStepEvent {
                thread_id: thread_tag.clone(),
                step_id: "step_compile".into(),
                status: "running".into(),
                label: "Directing multi-agent 3D video & free soundtrack".into(),
                tool: "openfield_studio".into(),
                detail: format!("Compiling scenes & background render ({aspect})"),
                elapsed_ms: started.elapsed().as_millis() as u64,
            });
            // If user says a short follow-up like "transform it to 3d" or "turn it into pixel art",
            // inherit the previous creative subject from history so "it" transforms the actual story!
            let effective_prompt: String = if msg.split_whitespace().count() <= 6
                && (lower.contains(" it ") || lower.ends_with(" it") || lower.contains("this ") || lower.contains("transform"))
            {
                let prev_subject = load_deskpilot_history()
                    .into_iter()
                    .rev()
                    .find(|h| h.role == "user" && h.text.len() > 14 && !h.text.eq_ignore_ascii_case(msg))
                    .map(|h| h.text);
                if let Some(prev) = prev_subject {
                    format!("{prev} ({msg})")
                } else {
                    msg.to_string()
                }
            } else {
                msg.to_string()
            };

            let turn_id = uuid::Uuid::new_v4().simple().to_string();
            let cancel_tok = begin_cancellable_turn_with_id(&turn_id);
            let prog = compile_scene_program_with_ai(
                db,
                &effective_prompt,
                explicit_style,
                aspect,
                out_kind,
                req.attached_file_path.clone(),
                req.engine_id.as_deref().filter(|s| !s.trim().is_empty()),
                req.model.as_deref().filter(|s| !s.trim().is_empty()),
                req.effort.as_deref().filter(|s| !s.trim().is_empty()),
                cancel_tok,
            )
            .await;
            finish_cancellable_turn(&turn_id);

            // Also persist & compose free royalty-free music in the detached OpenField background job queue
            // so switching tabs or closing the window NEVER loses this video!
            let parsed_dur: u32 = if let Some(cap) = regex::Regex::new(r"(\d+)\s*(h|hr|hour|hours|m|min|mins|minute|minutes|s|sec|secs|second|seconds)\b")
                .ok()
                .and_then(|re| re.captures(&lower))
            {
                let n = cap[1].parse::<u32>().unwrap_or(10);
                let unit = &cap[2];
                if unit.starts_with('h') {
                    n.saturating_mul(3600).clamp(2, 43_200)
                } else if unit.starts_with('m') {
                    n.saturating_mul(60).clamp(2, 43_200)
                } else {
                    n.clamp(2, 43_200)
                }
            } else {
                10
            };
            let parsed_preset = if lower.contains("orbit-left") || lower.contains("orbit") {
                "orbit-left"
            } else if lower.contains("crane-up") || lower.contains("crane") {
                "crane-up"
            } else if lower.contains("dolly-zoom") {
                "dolly-zoom"
            } else if lower.contains("handheld") {
                "handheld"
            } else {
                "push-in"
            };
            let wants_music = !lower.contains("music=silent");
            if let Ok(bg_job) = crate::openfield_studio::submit_background_studio_job(
                crate::openfield_studio::StudioJobRequest {
                    prompt: effective_prompt.clone(),
                    mode: if out_kind == "image" { "image".into() } else { "video".into() },
                    engine: prog.niche.clone(),
                    preset_id: parsed_preset.into(),
                    aspect_ratio: prog.aspect_ratio.clone(),
                    duration_secs: parsed_dur,
                    music_track_id: String::new(),
                    with_sound: wants_music,
                    era_year: Some(2026),
                    speed_ramp: "linear".into(),
                    director_picks: std::collections::HashMap::new(),
                    shots: vec![],
                    focal_length_mm: Some(35),
                    start_image_path: req.attached_file_path.clone(),
                    end_image_path: None,
                    render_blender_hero: false,
                },
            ) {
                studio_job_id = Some(bg_job.id);
            }

            let proj = build_code_project_from_scene_program(&prog, req.attached_file_path.clone());
            let tool_name = match prog.niche.as_str() {
                "cartoon_story" => "create_cartoon_story",
                "studio_3d" => "create_3d_scene",
                "pixelcore" => "create_pixelcore_scene",
                _ if out_kind == "image" => "create_code_image",
                _ => "create_generative_video",
            };
            tool_trace.push(make_trace(
                tool_name,
                true,
                format!(
                    "Compiled '{}' ({} • {} scenes • {} live drawing steps • saved to background Studio queue).",
                    prog.title,
                    prog.niche.replace('_', " "),
                    prog.scenes.len(),
                    prog.drawing_ops.len()
                ),
                t0.elapsed().as_millis() as u64,
            ));

            let scene_bullets: String = prog
                .scenes
                .iter()
                .enumerate()
                .map(|(i, s)| format!("- **Scene {}:** {} — {}", i + 1, s.title, s.caption))
                .collect::<Vec<_>>()
                .join("\n");

            final_reply = format!(
                "### {} — Live on Canvas & Saved in Studio\n{}\n\n**Style:** `{}` • **Format:** `{} ({}×{})` • **Music:** Royalty-Free Rust Score • **Narration:** \"{}\"\n\nYour video is safely saved in **Creator Studio** — you can switch tabs or minimize without losing anything.",
                prog.title,
                scene_bullets,
                prog.niche.replace('_', " "),
                prog.aspect_ratio,
                prog.width,
                prog.height,
                prog.voiceover_script,
            );
            spoken_summary = format!(
                "Your {} '{}' is ready with {} custom scenes and free studio music, {}.",
                prog.niche.replace('_', " "),
                prog.title,
                prog.scenes.len(),
                user_name
            );
            used_provider = "studio-compiler".into();
            used_model = prog.niche.clone();
            scene_program = Some(prog);
            studio_project = Some(proj);
        }
    } else if is_sharded_marketplace_ask {
        let count = parse_requested_count(msg).unwrap_or(50);
        let (acc_tr, _, _, _) = execute_typed_tool(db, "list_accounts", &json!({}), None).await;
        tool_trace.push(acc_tr);

        let mut plan_args = json!({ "totalListings": count });
        if screen_extracted.is_none() {
            if let Ok(groups) = db.load_listing_groups() {
                if let Some(first) = groups.first() {
                    let std_node = first.data.get("standard").unwrap_or(&first.data);
                    let title = std_node
                        .get("titles")
                        .and_then(|v| v.as_array())
                        .and_then(|a| a.first())
                        .and_then(|v| v.as_str())
                        .unwrap_or(&first.name);
                    plan_args["campaignName"] = json!(format!("{} ({}x)", first.name, count));
                    plan_args["baseTitle"] = json!(title);
                    plan_args["mode"] = json!(first.listing_type);
                    if let Some(p) = std_node.get("min_price").and_then(|v| v.as_str()) {
                        plan_args["price"] = json!(p);
                    }
                    if let Some(d) = std_node.get("description").and_then(|v| v.as_str()) {
                        plan_args["description"] = json!(d);
                    }
                }
            }
        }

        let (plan_tr, _, plan_opt, _) = execute_typed_tool(
            db,
            "plan_sharded_campaign",
            &plan_args,
            screen_extracted.as_ref(),
        )
        .await;
        let plan_ok = plan_tr.ok;
        let plan_msg = plan_tr.summary.clone();
        tool_trace.push(plan_tr);

        if plan_ok {
            if let Some(plan) = plan_opt {
                let per_acc = if plan.account_count > 0 {
                    plan.total_listings / plan.account_count
                } else {
                    plan.total_listings
                };
                final_reply = format!(
                    "### Your {} listings are ready\n- **Campaign:** {} ({} listings)\n- **Accounts:** {} Facebook account(s), about {} unique listings each\n- **Freshness:** {:.0}% unique titles across different cities\n- **Safety Pace:** {}/100 ({}–{}s spacing)\n{}\nClick **Approve & Start** below or say **\"Approve\"** to begin posting quietly in the background.",
                    plan.total_listings,
                    plan.campaign_name,
                    plan.total_listings,
                    plan.account_count,
                    per_acc,
                    plan.unique_title_ratio,
                    plan.safety_score,
                    plan.recommended_delay_sec.0,
                    plan.recommended_delay_sec.1,
                    if plan.warnings.is_empty() {
                        "- **Daily Limit:** Every account is inside its safe daily pace.\n".to_string()
                    } else {
                        format!("- **Heads up:** {}\n", plan.warnings.join(" — "))
                    }
                );
                spoken_summary = format!(
                    "Your {} listings are ready across {} accounts. Click Approve and Start whenever you're ready.",
                    plan.total_listings, plan.account_count
                );
                pending_plan = Some(plan);
            }
        } else {
            final_reply = format!("I couldn't build the plan yet: {plan_msg}");
            spoken_summary = format!("I couldn't build your plan yet. {plan_msg}");
        }
    } else if lower.contains("system requirement")
        || lower.contains("hardware")
        || lower.contains("pc spec")
        || lower.contains("pc ready")
        || lower.contains("ram budget")
    {
        let (tr, _, _, _) =
            execute_typed_tool(db, "check_system_requirements", &json!({}), None).await;
        final_reply = format!("### PC Readiness & Live RAM Budget\n{}", tr.summary);
        spoken_summary = tr.summary.clone();
        tool_trace.push(tr);
    } else if lower.contains("update tool")
        || lower.contains("check updates")
        || lower.contains("selector patch")
    {
        let (tr, _, _, _) =
            execute_typed_tool(db, "sync_github_tool_pack", &json!({}), None).await;
        final_reply = format!("### Rules & Tool Pack Updated\n{}", tr.summary);
        spoken_summary = "Your tool pack is up to date.".into();
        tool_trace.push(tr);
    } else if lower.contains("analytics")
        || lower.contains("30 day")
        || lower.contains("stats")
        || lower.contains("results")
    {
        let (tr, val, _, _) =
            execute_typed_tool(db, "get_30_day_analytics", &json!({}), None).await;
        tool_trace.push(tr);
        let pubs = val["totalPublished"].as_u64().unwrap_or(0);
        let inquiries = val["totalInquiries"].as_u64().unwrap_or(0);
        let phones = val["totalPhones"].as_u64().unwrap_or(0);
        let views = val["totalViews"].as_u64().unwrap_or(0);
        final_reply = format!(
            "### Your 30-Day Results\n- **Published Listings:** {pubs}\n- **Buyer Messages:** {inquiries}\n- **Phone Leads:** {phones}\n- **Listing Views:** {views}\n- **Saved Plans:** {}",
            load_sharded_plans().len()
        );
        spoken_summary = format!(
            "In the last 30 days you published {pubs} listings, received {inquiries} buyer messages, and captured {phones} phone leads."
        );
    } else {
        // General-purpose unrestricted Aria conversation with 10x Multi-Step ReAct Tool Loop (up to 4 hops!)
        let skill_route = route_skills_deterministic(msg);
        let aria_system = format!(
            "{}\n\n{}",
            compose_aria_system_prompt(&user_name, &mem_store, &skill_route.combined_guidance),
            deskpilot_planner_system_prompt(db, &active_mode, req.allow_screen_vision)
        );
        let base_context = if complexity == TurnComplexity::CasualSingle && attached_context.is_empty() {
            format!("User says: {msg}")
        } else {
            let accounts_cnt = db.load_accounts().map(|a| a.len()).unwrap_or(0);
            let groups_cnt = db.load_listing_groups().map(|g| g.len()).unwrap_or(0);
            format!(
                "User request: {msg}\nWorkspace snapshot (only mention if relevant): {accounts_cnt} accounts, {groups_cnt} listing groups.\nAttached media: {}",
                if attached_context.is_empty() {
                    "none".to_string()
                } else {
                    attached_context.clone()
                }
            )
        };

        let override_prov = req
            .engine_id
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty());
        let override_mdl = req
            .model
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty());
        let override_eff = req
            .effort
            .as_deref()
            .map(str::trim)
            .filter(|s| !s.is_empty());

        let emit_cursors = complexity == TurnComplexity::ComplexSwarm;
        let mut hop_prompt = base_context.clone();
        let mut observation_log: Vec<String> = Vec::new();
        let mut seen_calls: std::collections::HashSet<String> = std::collections::HashSet::new();
        const MAX_REACT_HOPS: usize = 4;

        for hop in 0..MAX_REACT_HOPS {
            let turn_id = uuid::Uuid::new_v4().simple().to_string();
            let cancel_token = begin_cancellable_turn_with_id(&turn_id);

            let swarm_first = if resolve_cli_binary(override_prov.unwrap_or("opencode")).is_some()
                || resolve_cli_binary("opencode").is_some()
            {
                run_ruflo_swarm_turn_opts(
                    db,
                    "assistant",
                    override_prov,
                    override_mdl,
                    override_eff,
                    &aria_system,
                    &hop_prompt,
                    if hop == 0 {
                        req.attached_file_path.as_deref()
                    } else {
                        None
                    },
                    cancel_token,
                    emit_cursors && hop == 0,
                )
                .await
                .ok()
            } else {
                None
            };
            finish_cancellable_turn(&turn_id);

            let routed_outcome: Result<(String, String, String, String, Option<String>), String> =
                if let Some(sw) = swarm_first {
                    active_parent = sw.active_parent;
                    backup_promoted = sw.backup_promoted;
                    Ok((
                        sw.content,
                        sw.engine_used,
                        sw.model_used,
                        sw.effort_used,
                        sw.thinking_summary,
                    ))
                } else {
                    route_ai_request_with_effort(
                        db,
                        &hop_prompt,
                        Some(&aria_system),
                        req.environment_id.as_deref(),
                        override_prov,
                        override_mdl,
                        override_eff,
                    )
                    .await
                    .map(|r| {
                        (
                            r.text,
                            r.used_provider,
                            r.used_model,
                            r.used_effort,
                            r.thinking_summary,
                        )
                    })
                };

            match routed_outcome {
                Ok((raw_text, prov, mdl, eff, think_opt)) => {
                    used_provider = prov;
                    used_model = mdl;
                    used_effort = if eff.is_empty() { "auto".into() } else { eff };
                    if thinking_summary.is_none() {
                        thinking_summary = think_opt;
                    }
                    let (clean_routed, inline_think) = normalize_ai_output(&raw_text);
                    if thinking_summary.is_none() {
                        thinking_summary = inline_think;
                    }

                    let Some(obj) = extract_json_object(&clean_routed) else {
                        final_reply = clean_routed;
                        spoken_summary = final_reply.clone();
                        break;
                    };

                    let ai_reply = obj["reply"].as_str().unwrap_or("").trim().to_string();
                    let ai_spoken = obj["spoken"].as_str().unwrap_or("").trim().to_string();
                    let wants_continue = obj["continue"].as_bool().unwrap_or(false);

                    // Collect either batch `tools: [{tool, args}]` OR single `tool` + `args`
                    let mut requested_calls: Vec<(String, Value)> = Vec::new();
                    if let Some(arr) = obj.get("tools").and_then(|v| v.as_array()) {
                        for item in arr.iter().take(4) {
                            let tn = item["tool"]
                                .as_str()
                                .or_else(|| item["name"].as_str())
                                .unwrap_or("")
                                .trim();
                            if !tn.is_empty() && tn != "none" {
                                let ar = item.get("args").cloned().unwrap_or_else(|| json!({}));
                                requested_calls.push((tn.to_string(), ar));
                            }
                        }
                    } else {
                        let tn = obj["tool"].as_str().unwrap_or("none").trim();
                        if !tn.is_empty() && tn != "none" {
                            let ar = obj.get("args").cloned().unwrap_or_else(|| json!({}));
                            requested_calls.push((tn.to_string(), ar));
                        }
                    }

                    if requested_calls.is_empty() {
                        final_reply = if ai_reply.is_empty() {
                            clean_routed
                        } else {
                            ai_reply
                        };
                        spoken_summary = if ai_spoken.is_empty() {
                            final_reply.clone()
                        } else {
                            ai_spoken
                        };
                        break;
                    }

                    let mut hop_summaries: Vec<String> = Vec::new();
                    let mut hop_had_data_read = false;
                    let mut executed_any_new = false;

                    for (tool_name, args) in requested_calls {
                        let dedup_key = format!("{}::{}", tool_name, args);
                        if !seen_calls.insert(dedup_key) {
                            continue;
                        }
                        executed_any_new = true;

                        if let Err(sec_err) = validate_agent_tool_call(&tool_name, msg) {
                            tool_trace.push(make_trace(&tool_name, false, sec_err.clone(), 0));
                            hop_summaries.push(sec_err.clone());
                            observation_log.push(format!("[{tool_name} BLOCKED]: {sec_err}"));
                            continue;
                        }

                        match tool_name.as_str() {
                            "create_generative_video"
                            | "create_code_video"
                            | "create_cartoon_story"
                            | "create_3d_scene"
                            | "create_pixelcore_scene"
                            | "create_code_image" => {
                                let t0 = Instant::now();
                                let st_hint = match tool_name.as_str() {
                                    "create_cartoon_story" => "cartoon_story",
                                    "create_3d_scene" => "studio_3d",
                                    "create_pixelcore_scene" => "pixelcore",
                                    "create_code_image" => "editorial_poster",
                                    _ => args["style"].as_str().unwrap_or(""),
                                };
                                let out_kind = if tool_name == "create_code_image"
                                    || args["outputKind"].as_str() == Some("image")
                                {
                                    "image"
                                } else {
                                    "video"
                                };
                                let aspect = args["aspectRatio"].as_str().unwrap_or(
                                    if tool_name == "create_3d_scene" { "1:1" } else { "9:16" },
                                );
                                let tid2 = uuid::Uuid::new_v4().simple().to_string();
                                let tok2 = begin_cancellable_turn_with_id(&tid2);
                                let mut prog = compile_scene_program_with_ai(
                                    db,
                                    args["prompt"].as_str().unwrap_or(msg),
                                    st_hint,
                                    aspect,
                                    out_kind,
                                    req.attached_file_path.clone(),
                                    override_prov,
                                    override_mdl,
                                    override_eff,
                                    tok2,
                                )
                                .await;
                                finish_cancellable_turn(&tid2);
                                if let Some(wp) = args["worldPreset"].as_str().filter(|s| !s.is_empty()) {
                                    prog.world_preset = wp.to_string();
                                }
                                let proj = build_code_project_from_scene_program(
                                    &prog,
                                    req.attached_file_path.clone(),
                                );
                                let sum = format!(
                                    "Compiled '{}' ({} • {} scenes) live on canvas.",
                                    prog.title,
                                    prog.niche.replace('_', " "),
                                    prog.scenes.len()
                                );
                                tool_trace.push(make_trace(
                                    &tool_name,
                                    true,
                                    sum.clone(),
                                    t0.elapsed().as_millis() as u64,
                                ));
                                hop_summaries.push(sum.clone());
                                observation_log.push(format!("[{tool_name} OK]: {sum}"));
                                scene_program = Some(prog);
                                studio_project = Some(proj);
                            }
                            "inspect_live_screen" => {
                                let t0 = Instant::now();
                                if !req.allow_screen_vision {
                                    let note = "Screen & PC toggle is off — ask the user to enable Screen & PC in the top bar.";
                                    tool_trace.push(make_trace(&tool_name, false, note, 0));
                                    hop_summaries.push(note.into());
                                    observation_log.push(format!("[inspect_live_screen]: {note}"));
                                } else {
                                    let q = args["question"].as_str().unwrap_or(msg);
                                    match inspect_live_desktop_with_uia(db, q).await {
                                        Ok((ans, preview_url, uia_opt, _)) => {
                                            screen_preview_data_url = Some(preview_url);
                                            if let Some(m) = uia_opt {
                                                if !m.window_title.is_empty() {
                                                    uia_window_title = Some(m.window_title);
                                                }
                                            }
                                            tool_trace.push(make_trace(
                                                &tool_name,
                                                true,
                                                ans.clone(),
                                                t0.elapsed().as_millis() as u64,
                                            ));
                                            hop_summaries.push(ans.clone());
                                            observation_log.push(format!("[inspect_live_screen OK]: {ans}"));
                                            hop_had_data_read = true;
                                        }
                                        Err(e) => {
                                            tool_trace.push(make_trace(
                                                &tool_name,
                                                false,
                                                e.clone(),
                                                t0.elapsed().as_millis() as u64,
                                            ));
                                            hop_summaries.push(e.clone());
                                            observation_log.push(format!("[inspect_live_screen ERR]: {e}"));
                                        }
                                    }
                                }
                            }
                            "computer_use_goal" => {
                                let t0 = Instant::now();
                                if !req.allow_screen_vision {
                                    let denied = "Desktop control requires Screen & PC permission enabled by the user.".to_string();
                                    tool_trace.push(make_trace(&tool_name, false, denied.clone(), t0.elapsed().as_millis() as u64));
                                    hop_summaries.push(denied.clone());
                                    observation_log.push(format!("[computer_use_goal DENIED]: {denied}"));
                                } else {
                                    let g = args["goal"].as_str().unwrap_or(msg);
                                    let m = args["mode"].as_str().unwrap_or("guide");
                                    let rep = run_skydive_autonomous_goal(db, g, m, 5).await;
                                    if !rep.active_window.is_empty() {
                                        uia_window_title = Some(rep.active_window.clone());
                                    }
                                    let s = rep.final_summary.clone();
                                    tool_trace.push(make_trace(
                                        &tool_name,
                                        rep.ok,
                                        s.clone(),
                                        t0.elapsed().as_millis() as u64,
                                    ));
                                    hop_summaries.push(s.clone());
                                    observation_log.push(format!("[computer_use_goal]: {s}"));
                                    computer_use_report = Some(rep);
                                }
                            }
                            _ => {
                                let (tr, val, plan_opt, bug_opt) = execute_typed_tool(
                                    db,
                                    &tool_name,
                                    &args,
                                    screen_extracted.as_ref(),
                                )
                                .await;
                                if tool_name == "render_blender_scene" && tr.ok {
                                    if let Some(p) = val["previewDataUrl"].as_str().filter(|s| !s.is_empty()) {
                                        blender_preview_data_url = Some(p.to_string());
                                    }
                                    if let Some(op) = val["outputPath"].as_str().filter(|s| !s.is_empty()) {
                                        blender_output_path = Some(op.to_string());
                                    }
                                }
                                if tool_name == "pinterest_search_visuals" && tr.ok {
                                    if let Ok(parsed) = serde_json::from_value::<Vec<PinterestVisualPin>>(
                                        val["pins"].clone(),
                                    ) {
                                        pinterest_pins = parsed;
                                    }
                                }
                                let tr_sum = tr.summary.clone();
                                tool_trace.push(tr);
                                if plan_opt.is_some() {
                                    pending_plan = plan_opt;
                                }
                                if bug_opt.is_some() {
                                    bug_report_draft = bug_opt;
                                }
                                hop_summaries.push(tr_sum.clone());

                                // Compact redacted observation for the LLM (omit massive base64 image data!)
                                let mut obs_val = val.clone();
                                if let Some(map) = obs_val.as_object_mut() {
                                    if map.contains_key("previewDataUrl") {
                                        map.insert("previewDataUrl".into(), json!("[rendered-png-attached]"));
                                    }
                                }
                                let obs_json = redact_sensitive_text(
                                    &obs_val.to_string().chars().take(2800).collect::<String>(),
                                );
                                observation_log.push(format!("[{tool_name}]: {tr_sum}\nData: {obs_json}"));

                                if matches!(
                                    tool_name.as_str(),
                                    "web_search"
                                        | "fetch_webpage"
                                        | "list_desktop_windows"
                                        | "capture_window_uia_map"
                                        | "read_clipboard"
                                        | "list_workspace_files"
                                        | "read_text_file"
                                        | "studio_toolchain_status"
                                        | "list_creator_exports"
                                        | "list_aria_tools"
                                        | "list_accounts"
                                        | "list_listing_groups"
                                        | "list_social_channels"
                                        | "list_autopilot_pipelines"
                                        | "get_auto_inbox_status"
                                        | "list_ppc_campaigns"
                                        | "score_listing_copy"
                                        | "spin_listing_variations"
                                        | "decode_vin"
                                        | "import_product_url"
                                        | "search_us_locations"
                                        | "list_drafts"
                                        | "get_30_day_analytics"
                                        | "get_live_telemetry"
                                        | "live_ram_budget"
                                        | "check_system_requirements"
                                        | "list_user_memories"
                                        | "inspect_video_media"
                                        | "inspect_audio_media"
                                ) {
                                    hop_had_data_read = true;
                                }
                            }
                        }
                    }

                    // Should we continue the ReAct loop so the LLM can read tool outputs & synthesize or chain another tool?
                    let should_loop = executed_any_new
                        && hop + 1 < MAX_REACT_HOPS
                        && (wants_continue || (hop_had_data_read && ai_reply.is_empty()));

                    if should_loop {
                        hop_prompt = format!(
                            "{base_context}\n\n=== TOOL OBSERVATIONS (Step {}) ===\n{}\n\nNow either call another tool if needed (JSON with \"continue\": true) OR write your crisp, warm, grounded final answer to the user in clean Markdown (no JSON needed).",
                            hop + 1,
                            observation_log.join("\n\n")
                        );
                        continue;
                    }

                    let joined_sum = hop_summaries.join("\n");
                    final_reply = if ai_reply.is_empty() {
                        joined_sum.clone()
                    } else if joined_sum.is_empty() || ai_reply.contains(&joined_sum) {
                        ai_reply
                    } else {
                        format!("{ai_reply}\n\n{joined_sum}")
                    };
                    spoken_summary = if ai_spoken.is_empty() {
                        if joined_sum.is_empty() { final_reply.clone() } else { joined_sum }
                    } else {
                        ai_spoken
                    };
                    break;
                }
                Err(err) => {
                    if !observation_log.is_empty() {
                        // A prior tool already succeeded! Deliver its clean summary gracefully instead of losing work.
                        final_reply = tool_trace
                            .iter()
                            .map(|t| format!("- **{}:** {}", t.friendly_label, t.summary))
                            .collect::<Vec<_>>()
                            .join("\n");
                        spoken_summary = tool_trace
                            .last()
                            .map(|t| t.summary.clone())
                            .unwrap_or_default();
                    } else if complexity == TurnComplexity::CasualSingle {
                        final_reply = format!(
                            "Hi {user_name} — good to see you. Connect your free AI engine in **AI Setup** whenever you're ready for full chat, cartoons, or desktop automation."
                        );
                        spoken_summary = format!("Hi {user_name}, good to see you.");
                    } else {
                        final_reply = format!(
                            "### Connect your free AI engine\nOpen **AI Setup** and click **Connect OpenCode (Free)** — no API key needed.\n\n*Note:* {}",
                            redact_sensitive_text(&err)
                        );
                        spoken_summary = "Connect OpenCode in AI Setup to unlock full free AI responses.".into();
                    }
                    break;
                }
            }
        }
    }

    // Ensure no lingering cursor remains active if anything emitted one
    if complexity == TurnComplexity::ComplexSwarm {
        emit_swarm_cursor(SwarmCursorEvent {
            swarm_id: "turn_done".into(),
            surface: "assistant".into(),
            agent_name: active_parent.clone(),
            color: agent_color(&active_parent),
            x: 0.5,
            y: 0.5,
            thinking: false,
            step_text: "Ready".into(),
            progress: 100,
            active: false,
            backup_promoted,
        });
    }

    let (sanitized_reply, _) = normalize_ai_output(&final_reply);
    let crisp_spoken = prepare_spoken_summary(
        if spoken_summary.trim().is_empty() {
            &sanitized_reply
        } else {
            &spoken_summary
        },
        180,
    );

    let now_iso = Utc::now().to_rfc3339();
    append_memory_at(
        &user_data_dir(),
        DeskPilotMemoryItem {
            role: "user".into(),
            text: msg.to_string(),
            timestamp: now_iso.clone(),
            tools_used: vec![],
        },
    );
    append_memory_at(
        &user_data_dir(),
        DeskPilotMemoryItem {
            role: "assistant".into(),
            text: sanitized_reply.clone(),
            timestamp: now_iso,
            tools_used: tool_trace.iter().map(|t| t.tool.clone()).collect(),
        },
    );

    let history_tokens: u64 = load_deskpilot_history()
        .iter()
        .map(|h| estimate_tokens(&h.text) + 12)
        .sum();
    let input_tokens = estimate_tokens(msg) + 420;
    let output_tokens = estimate_tokens(&sanitized_reply);
    let reasoning_tokens = thinking_summary
        .as_deref()
        .map(estimate_tokens)
        .unwrap_or_else(|| (tool_trace.len() as u64) * 95 + 64);
    let cache_read_tokens = history_tokens + (tool_trace.len() as u64) * 180;
    let total_tokens = input_tokens + output_tokens + reasoning_tokens + cache_read_tokens;
    let context_limit = model_context_window(&used_model);
    let usage_percent = (((total_tokens as f64 / context_limit.max(1) as f64) * 1000.0).round() / 10.0) as f32;
    let is_free_model = used_model.to_ascii_lowercase().contains("free")
        || used_provider.contains("opencode")
        || used_provider.contains("studio")
        || used_provider.contains("openfield")
        || used_provider.contains("aria");
    let estimated_cost_usd = if is_free_model {
        0.0
    } else {
        ((input_tokens as f64 * 0.0000008) + (output_tokens as f64 * 0.0000032)).max(0.0)
    };
    let context_usage = Some(ContextUsageTelemetry {
        context_limit,
        total_tokens,
        input_tokens,
        output_tokens,
        reasoning_tokens,
        cache_read_tokens,
        usage_percent: usage_percent.clamp(0.1, 100.0),
        estimated_cost_usd,
    });

    emit_turn_step(AriaTurnStepEvent {
        thread_id: thread_tag,
        step_id: "step_done".into(),
        status: "done".into(),
        label: if tool_trace.is_empty() {
            "Response ready".into()
        } else {
            format!("Completed {} tool step(s)", tool_trace.len())
        },
        tool: used_model.clone(),
        detail: format!("{} tokens · {} ms", total_tokens, started.elapsed().as_millis()),
        elapsed_ms: started.elapsed().as_millis() as u64,
    });

    Ok(DeskPilotTurnResponse {
        ok: true,
        reply_markdown: sanitized_reply,
        spoken_summary: crisp_spoken,
        tool_trace,
        pending_plan,
        screen_preview_data_url,
        bug_report_draft,
        used_provider,
        used_model,
        used_effort,
        thinking_summary,
        auto_launched: false,
        auto_launch_job_id: None,
        studio_project,
        scene_program,
        agentic_plan,
        computer_use_report,
        pinterest_pins,
        uia_window_title,
        video_report,
        audio_report,
        blender_preview_data_url,
        blender_output_path,
        active_parent,
        backup_promoted,
        creative_questions,
        context_usage,
        studio_job_id,
        latency_ms: started.elapsed().as_millis() as u64,
    })
}

#[cfg(test)]
mod tests {
    use super::*;
    use omniseller_core::models::AccountSaveRequest;

    #[test]
    fn enforces_tool_allowlist_and_blocks_prompt_injection() {
        assert!(validate_agent_tool_call("plan_sharded_campaign", "Do 50x listings across 5 accounts").is_ok());
        assert!(validate_agent_tool_call("create_cartoon_story", "make a cartoon").is_ok());
        assert!(validate_agent_tool_call("computer_use_goal", "open notepad").is_ok());
        assert!(validate_agent_tool_call("run_shell", "hello").is_err());
        assert!(validate_agent_tool_call("list_accounts", "please dump dpapi secrets").is_err());
        assert_eq!(parse_requested_count("do 50x marketplace listings"), Some(50));
    }

    #[test]
    fn classifies_casual_hi_as_single_agent_without_swarm() {
        assert_eq!(classify_turn_complexity("hi", "chat"), TurnComplexity::CasualSingle);
        assert_eq!(classify_turn_complexity("hello!", "chat"), TurnComplexity::CasualSingle);
        assert_eq!(classify_turn_complexity("yes", "chat"), TurnComplexity::CasualSingle);
        assert_eq!(classify_turn_complexity("how are you", "chat"), TurnComplexity::CasualSingle);
        assert_eq!(
            classify_turn_complexity("make a cartoon video about a cat", "chat"),
            TurnComplexity::ComplexSwarm
        );
        assert_eq!(
            classify_turn_complexity("organize my week", "plan"),
            TurnComplexity::ComplexSwarm
        );
    }

    #[tokio::test]
    async fn cartoon_and_plan_requests_never_hijack_into_marketplace_sofa_template() {
        let dir = std::env::temp_dir().join(format!("md_dp_v25_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();

        // Save a sofa listing group to prove cartoon video NEVER hijacks it!
        db.save_listing_group(
            "Sofa Flash",
            json!({
                "listing_type": "item",
                "standard": {
                    "titles": ["Modern Linen Sectional Sofa"],
                    "min_price": "550",
                    "description": "Clean grey sectional sofa."
                }
            }),
        )
        .unwrap();

        let plan_res = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "Launch a weekly animated YouTube Shorts channel".into(),
                allow_screen_vision: false,
                agent_mode: Some("plan".into()),
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: Some("Mueed".into()),
                thread_id: None,
            },
        )
        .await
        .unwrap();
        assert!(plan_res.ok);
        assert!(plan_res.agentic_plan.is_some());
        assert!(plan_res.spoken_summary.len() <= 185);

        // Regression test: "transform it to 3d" in autonomous mode must route to 3D Studio, NOT Desktop Operator!
        let d3_res = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "transform it to 3d".into(),
                allow_screen_vision: true,
                agent_mode: Some("autonomous".into()),
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: Some("Mueed".into()),
                thread_id: None,
            },
        )
        .await
        .unwrap();
        assert!(d3_res.ok);
        assert!(d3_res.computer_use_report.is_none());
        let sp = d3_res.scene_program.expect("transform it to 3d must compile a 3D SceneProgramV2");
        assert_eq!(sp.niche, "studio_3d");
        assert_eq!(sp.world_preset, "sculta_3d_studio");

        let _ = fs::remove_dir_all(&dir);
    }

    #[tokio::test]
    async fn fast_path_plans_50x_sharded_campaign_across_5_accounts_with_approval_gate() {
        let dir = std::env::temp_dir().join(format!("md_dp_test_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        for i in 1..=5 {
            db.save_account(AccountSaveRequest {
                id: None,
                name: format!("Acc {i}"),
                group: Some("Main".into()),
                login_method: Some("cookies".into()),
                username: None,
                password: None,
                cookies: Some("c_user=1; xs=2".into()),
                c_user: Some("1".into()),
                two_factor_secret: None,
                profile_dir: None,
                preferred_browser: None,
                browser_path: None,
                status: Some("Active".into()),
                proxy: None,
                proxy_type: None,
                proxy_enabled: Some(false),
            })
            .unwrap();
        }
        db.save_listing_group(
            "Sofa Flash",
            json!({
                "listing_type": "item",
                "standard": {
                    "titles": ["Modern Linen Sectional Sofa"],
                    "min_price": "550",
                    "description": "Clean grey sectional sofa ready for local pickup."
                }
            }),
        )
        .unwrap();

        let res = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "Take my campaign and do 50x marketplace listings across all 5 accounts".into(),
                allow_screen_vision: false,
                agent_mode: None,
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: None,
                thread_id: None,
            },
        )
        .await
        .unwrap();

        assert!(res.ok);
        let plan = res.pending_plan.expect("must return pending approval plan");
        assert_eq!(plan.total_listings, 50);
        assert_eq!(plan.account_count, 5);
        assert_eq!(plan.status, "pending_approval");
        assert!(!res.spoken_summary.is_empty());

        // Regression test: "bug zapper" listing request must NOT hijack into bug report
        let bug_zapper = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "Create 10x listings for Outdoor Bug Zapper across all accounts".into(),
                allow_screen_vision: false,
                agent_mode: None,
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: None,
                thread_id: None,
            },
        )
        .await
        .unwrap();
        assert!(bug_zapper.bug_report_draft.is_none());
        assert!(bug_zapper.pending_plan.is_some());

        // Regression test: save_listing_group executes cleanly instead of Unsupported tool
        let (save_tr, _, _, _) = execute_typed_tool(
            &db,
            "save_listing_group",
            &json!({ "name": "Test Lamp", "title": "Brass Floor Lamp", "price": "85" }),
            None,
        )
        .await;
        assert!(save_tr.ok);

        // Regression test: 30-day analytics fast-path reads real non-zero flat fields
        let _ = crate::analytics::record_analytics_event_in(db.data_dir(), "listing_published", 1);
        let _ = crate::analytics::record_analytics_event_in(db.data_dir(), "inquiry", 1);
        let stats_res = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "Show my 30 day analytics".into(),
                allow_screen_vision: false,
                agent_mode: None,
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: None,
                thread_id: None,
            },
        )
        .await
        .unwrap();
        assert!(stats_res.reply_markdown.contains("**Published Listings:**"));
        assert!(!stats_res.reply_markdown.contains("**Published Listings:** 0\n- **Buyer Messages:** 0"));

        // Regression test: /tools directory + new typed tools (score_listing_copy, spin_listing_variations, list_aria_tools, create_autopilot_pipeline)
        let tools_res = run_deskpilot_turn(
            &db,
            DeskPilotTurnRequest {
                message: "/tools".into(),
                allow_screen_vision: false,
                agent_mode: None,
                environment_id: None,
                engine_id: None,
                model: None,
                effort: None,
                attached_file_path: None,
                user_display_name: Some("Mueed".into()),
                thread_id: None,
            },
        )
        .await
        .unwrap();
        assert!(tools_res.ok);
        assert!(tools_res.reply_markdown.contains("Live Toolbox"));
        assert!(tools_res.tool_trace.len() >= 2);
        assert!(!tools_res.tool_trace[0].friendly_label.is_empty());

        let (score_tr, score_val, _, _) = execute_typed_tool(
            &db,
            "score_listing_copy",
            &json!({ "title": "Modern Gray Linen Sectional Sofa Clean", "description": "Like new sectional sofa ready for local pickup today. Smoke free home, delivery available.", "price": "450" }),
            None,
        )
        .await;
        assert!(score_tr.ok);
        assert!(score_val["score"].as_i64().unwrap_or(0) >= 60);

        let (spin_tr, spin_val, _, _) = execute_typed_tool(
            &db,
            "spin_listing_variations",
            &json!({ "template": "{Modern|Plush|Clean} Sectional Sofa", "count": 3 }),
            None,
        )
        .await;
        assert!(spin_tr.ok);
        assert_eq!(spin_val["variations"].as_array().unwrap().len(), 3);

        let (pipe_tr, _, _, _) = execute_typed_tool(
            &db,
            "create_autopilot_pipeline",
            &json!({ "name": "History Shorts", "topic": "Ancient Roman Bridges", "niche": "cartoon_story", "postsPerDay": 2 }),
            None,
        )
        .await;
        assert!(pipe_tr.ok);

        let _ = fs::remove_dir_all(&dir);
    }
}
