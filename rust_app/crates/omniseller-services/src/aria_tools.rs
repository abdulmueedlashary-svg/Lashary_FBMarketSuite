//! Aria 10x Tool Awareness Registry, Live Web Research & Safe Desktop Productivity Tools (`aria_tools.rs`).
//!
//! Provides:
//! - Single source-of-truth 37-tool catalog (`aria_tool_catalog()`) shared by Aria's planner prompt,
//!   live UI Capabilities popover, and `marketdesk-mcp`.
//! - Live zero-API-key web search (`web_search_duckduckgo`) & SSRF-guarded readable webpage extraction
//!   (`fetch_webpage_clean`) so Aria can research real facts, scripts, trends, and pricing.
//! - Safe local folder listing & text reading (`safe_list_workspace_files`, `safe_read_text_file`)
//!   strictly blocking OS folders, credentials, vaults, `.ssh`, `.env`, and browser profiles.
//! - Native zero-shell Win32 Unicode clipboard reader (`read_windows_clipboard_safe`) with secret redaction.
//! - Dynamic live-environment prompt generator (`build_live_tool_awareness_prompt`) so ANY connected LLM
//!   knows every tool, exact parameter schema, and which local engines (e.g. Blender 5.2) are ready right now!

use std::fs;
use std::net::IpAddr;
use std::path::{Component, Path, PathBuf};
use std::time::Duration;

use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use url::Url;

use omniseller_core::constants::user_data_dir;
use omniseller_core::db::Database;
use omniseller_core::security::redact_sensitive_text;

use crate::autopilot::load_auto_inbox_config;
use crate::code_studio::list_creator_exports;
use crate::ppc::load_ppc_campaigns;
use crate::ram_governor::live_ram_budget_snapshot;
use crate::social_studio::{load_autopilot_pipelines, load_social_channels};
use crate::studio_tools_bridge::inspect_studio_toolchain;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AriaToolSpec {
    pub name: String,
    pub friendly_name: String,
    pub category: String, // "studio" | "research" | "desktop" | "media" | "growth" | "commerce" | "system"
    pub description: String,
    pub parameters: String,
    pub safety_tier: String, // "read" | "creative" | "action" | "guarded"
    pub available: bool,
    pub status_badge: String,
    pub example_prompt: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WebSearchHit {
    pub title: String,
    pub url: String,
    pub snippet: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WebSearchResult {
    pub ok: bool,
    pub query: String,
    pub source: String,
    pub hits: Vec<WebSearchHit>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct WebpageExtract {
    pub ok: bool,
    pub url: String,
    pub title: String,
    pub text: String,
    pub char_count: usize,
}

/// Complete allowlisted tool catalog for Aria (37 verified tools across 7 domains).
pub const ALL_ARIA_TOOL_NAMES: &[&str] = &[
    // Creative Studio & 3D
    "create_cartoon_story",
    "create_3d_scene",
    "create_pixelcore_scene",
    "create_generative_video",
    "create_code_video",
    "create_code_image",
    "render_blender_scene",
    "studio_toolchain_status",
    "list_creator_exports",
    "synthesize_studio_music",
    "pinterest_search_visuals",
    // Live Research
    "web_search",
    "fetch_webpage",
    // Desktop, Screen & Files
    "capture_screen_context",
    "inspect_live_screen",
    "list_desktop_windows",
    "capture_window_uia_map",
    "computer_use_goal",
    "open_url",
    "read_clipboard",
    "list_workspace_files",
    "read_text_file",
    // Multimodal Media
    "inspect_video_media",
    "inspect_audio_media",
    // Social Autopilot, Auto-Inbox & PPC
    "list_social_channels",
    "list_autopilot_pipelines",
    "create_autopilot_pipeline",
    "get_auto_inbox_status",
    "list_ppc_campaigns",
    "create_ppc_campaign",
    // Marketplace Commerce & Copy Craft
    "list_accounts",
    "list_listing_groups",
    "save_listing_group",
    "plan_sharded_campaign",
    "score_listing_copy",
    "spin_listing_variations",
    "decode_vin",
    "import_product_url",
    "search_us_locations",
    "list_drafts",
    "get_30_day_analytics",
    // System, Memory & Updates
    "get_live_telemetry",
    "live_ram_budget",
    "check_system_requirements",
    "save_user_preference",
    "list_user_memories",
    "list_aria_tools",
    "sync_github_tool_pack",
    "list_github_tool_macros",
    "report_bug_or_improvement",
];

/// Returns friendly human-readable label for a tool ID (for UI chips & logs without technical jargon).
pub fn friendly_tool_label(tool_name: &str) -> &'static str {
    match tool_name {
        "create_cartoon_story" => "3D Cartoon Engine",
        "create_3d_scene" => "Sculta 3D Studio",
        "create_pixelcore_scene" => "PixelCore Art",
        "create_generative_video" | "create_code_video" => "Motion Video Canvas",
        "create_code_image" => "Editorial Poster",
        "render_blender_scene" => "Blender 3D Render",
        "studio_toolchain_status" => "Studio Tools Check",
        "list_creator_exports" => "Creator Library",
        "synthesize_studio_music" => "Studio Music Synth",
        "pinterest_search_visuals" => "Pinterest Visuals",
        "web_search" => "Live Web Research",
        "fetch_webpage" => "Webpage Reader",
        "inspect_live_screen" | "capture_screen_context" => "Screen Vision",
        "list_desktop_windows" => "Open Windows",
        "capture_window_uia_map" => "Window Control Map",
        "computer_use_goal" => "Skydive PC Control",
        "open_url" => "Open Browser Link",
        "read_clipboard" => "Clipboard Reader",
        "list_workspace_files" => "Folder Browser",
        "read_text_file" => "File Reader",
        "inspect_video_media" => "Video Analyzer",
        "inspect_audio_media" => "Audio & BPM Analyzer",
        "list_social_channels" => "Social Channels",
        "list_autopilot_pipelines" => "Autopilot Schedules",
        "create_autopilot_pipeline" => "New Autopilot",
        "get_auto_inbox_status" => "Auto-Inbox Status",
        "list_ppc_campaigns" => "Pay-Per-Call List",
        "create_ppc_campaign" => "New PPC Campaign",
        "list_accounts" => "Facebook Accounts",
        "list_listing_groups" => "Saved Listings",
        "save_listing_group" => "Save Listing",
        "plan_sharded_campaign" => "Bulk Campaign Planner",
        "score_listing_copy" => "Listing Scorer",
        "spin_listing_variations" => "Spintax & Fonts",
        "decode_vin" => "VIN Decoder",
        "import_product_url" => "Store URL Import",
        "search_us_locations" => "US City Finder",
        "list_drafts" => "Drafts Inspector",
        "get_30_day_analytics" => "30-Day Results",
        "get_live_telemetry" => "Live PC Stats",
        "live_ram_budget" => "RAM Agent Budget",
        "check_system_requirements" => "PC Health Check",
        "save_user_preference" => "Save Memory",
        "list_user_memories" => "Recall Memory",
        "list_aria_tools" => "Tool Capabilities",
        "sync_github_tool_pack" => "Tool Pack Sync",
        "list_github_tool_macros" => "Tool Macros",
        "report_bug_or_improvement" => "Feedback Report",
        _ => "Workspace Tool",
    }
}

/// Builds the full live tool catalog enriched with current host readiness (e.g. Blender 5.2 detected!).
pub fn aria_tool_catalog_live() -> Vec<AriaToolSpec> {
    let tc = inspect_studio_toolchain();
    let blender_badge = if tc.blender_available {
        format!("{} Ready", tc.blender_version)
    } else {
        "Needs Blender".to_string()
    };

    let t = |name: &str,
             friendly: &str,
             cat: &str,
             desc: &str,
             params: &str,
             tier: &str,
             avail: bool,
             badge: &str,
             ex: &str| AriaToolSpec {
        name: name.into(),
        friendly_name: friendly.into(),
        category: cat.into(),
        description: desc.into(),
        parameters: params.into(),
        safety_tier: tier.into(),
        available: avail,
        status_badge: badge.into(),
        example_prompt: ex.into(),
    };

    vec![
        // === CREATIVE STUDIO & 3D ===
        t("create_cartoon_story", "3D Inked Cartoon", "studio",
          "Build a 3D inked world cartoon story with expressive toon characters, depth-of-field bokeh & synced voice.",
          "{prompt, worldPreset?: cozy_town_cafe|historical_bridge|science_cleanroom|urban_rooftop, aspectRatio?: 9:16|16:9|1:1}",
          "creative", true, "Built-in 3D", "/cartoon Roman soldier guarding a wooden bridge"),
        t("create_3d_scene", "Sculta PBR 3D", "studio",
          "Render a lit 3D studio showcase (warrior/anime hero, car, smartphone, gears, mug, headphones, spaceship, sculpture).",
          "{prompt, aspectRatio?: 1:1|16:9|9:16, outputKind?: video|image}",
          "creative", true, "Built-in PBR", "/3d Armored samurai warrior on brushed metal turntable"),
        t("create_pixelcore_scene", "PixelCore Lit Art", "studio",
          "Generate deferred normal-mapped lit pixel art with orbiting point lamps and crisp integer scaling.",
          "{prompt, aspectRatio?: 1:1|16:9|9:16}",
          "creative", true, "Built-in Pixel", "/pixel Moonlit harbor lighthouse with warm lantern glow"),
        t("create_generative_video", "Motion Explainer", "studio",
          "Create kinetic motion graphics, documentaries, music visualizers, or promo reels on the blank live canvas.",
          "{prompt, style?: motion_explainer|anime_comic|youtube_doc|music_visualizer|commerce_reel, aspectRatio?: 9:16|16:9|1:1}",
          "creative", true, "Make-The-Film", "/video 60-second animated explainer on how fiber optics work"),
        t("create_code_image", "Editorial HD Poster", "studio",
          "Design a clean typography-first poster or cover thumbnail purely in code.",
          "{prompt, aspectRatio?: 1:1|16:9|9:16}",
          "creative", true, "HD PNG", "/image Bold editorial poster for midnight coffee roast"),
        t("render_blender_scene", "Blender 3D Render", "studio",
          "Silently run local Blender (BlendRelay) with Jolteon 3-point studio lighting and save an HD PNG render.",
          "{prompt, title?, aspectRatio?: 16:9|1:1|9:16, accentHex?}",
          "creative", tc.blender_available, &blender_badge, "/blender Render a sleek crimson samurai warrior in studio lighting"),
        t("studio_toolchain_status", "Studio Tools Check", "studio",
          "Check installed local creative engines (Blender version, FFmpeg, Sculta, PixelCore, Claude 3D Cartoon).",
          "{}",
          "read", true, "Instant", "Check which creative studio tools are installed on my PC"),
        t("list_creator_exports", "Creator Library", "studio",
          "List rendered MP4 videos, PNG stills, and Blender renders saved in MarketDesk's Creator Library.",
          "{}",
          "read", true, "Instant", "Show my latest rendered videos and Blender images"),
        t("synthesize_studio_music", "Studio Music Bed", "studio",
          "Synthesize an original royalty-free WAV music soundtrack bed saved to Creator Library.",
          "{mood?: warm_lofi|minimal_pulse|cinematic_ambient|upbeat_promo, durationSecs?: 6..20}",
          "creative", true, "Native Synth", "Generate a 12 second warm lofi music bed for my cartoon"),
        t("pinterest_search_visuals", "Pinterest Visuals", "studio",
          "Find authentic photography, illustration references, and natural color palettes from Pinterest.",
          "{query, limit?: 1..16}",
          "read", true, "Live Web", "/pinterest warm sunlit European cafe illustration"),

        // === LIVE RESEARCH ===
        t("web_search", "Live Web Search", "research",
          "Search the live web (zero API key) for real facts, historical research, product pricing, or 2026 trends.",
          "{query, limit?: 1..8}",
          "read", true, "Live Web", "/web How did Roman timber bridges stay standing?"),
        t("fetch_webpage", "Webpage Reader", "research",
          "Fetch and read clean text from any public HTTPS webpage URL for research or summarizing.",
          "{url, maxChars?: 1000..8000}",
          "read", true, "SSRF Guarded", "Read and summarize https://en.wikipedia.org/wiki/Pons_Sublicius"),

        // === DESKTOP, SCREEN & FILES ===
        t("inspect_live_screen", "Screen Vision", "desktop",
          "Capture your live Windows desktop and map the active window's clickable controls to explain what's on screen.",
          "{question?}",
          "guarded", true, "Windows UIA", "What am I watching on my screen right now?"),
        t("list_desktop_windows", "Open Windows", "desktop",
          "List all open visible Windows applications with titles and bounds.",
          "{}",
          "read", true, "Instant", "/windows List my open desktop apps"),
        t("capture_window_uia_map", "Window Control Map", "desktop",
          "Map clickable buttons, tabs, and inputs (@e1..@eN) of the foreground or named window.",
          "{windowTitle?, maxElements?: 55}",
          "read", true, "Deterministic", "Map the clickable controls in my active browser window"),
        t("computer_use_goal", "Skydive PC Control", "desktop",
          "Operate Windows desktop apps safely via deterministic UIA maps with instant mouse-move & Esc override.",
          "{goal, mode?: guide|autonomous}",
          "guarded", true, "Safe Guarded", "/pc Open Calculator and compute 149 * 50"),
        t("open_url", "Open Link in Browser", "desktop",
          "Open a verified http/https link cleanly in the user's default browser.",
          "{url}",
          "action", true, "Safe Shell", "Open https://github.com/trending in my browser"),
        t("read_clipboard", "Clipboard Reader", "desktop",
          "Read current plain text from your Windows clipboard (sensitive tokens auto-redacted).",
          "{}",
          "read", true, "Zero-Shell", "Summarize what is on my clipboard right now"),
        t("list_workspace_files", "Folder Browser", "desktop",
          "List files inside safe user folders (exports, desktop, downloads, documents, pictures).",
          "{folder?: exports|desktop|downloads|documents|pictures|<safe_path>, limit?: 25}",
          "read", true, "Sandboxed", "List recent files in my Downloads folder"),
        t("read_text_file", "Text File Reader", "desktop",
          "Read plain text, Markdown, CSV, or JSON files from safe user folders (secrets blocked).",
          "{path}",
          "read", true, "Sandboxed", "Read my notes.txt from Desktop"),

        // === MULTIMODAL MEDIA ===
        t("inspect_video_media", "Video Analyzer", "media",
          "Inspect a local video file (.mp4/.mov/.webm) for resolution, aspect ratio, duration, audio & platform fit.",
          "{path}",
          "read", true, "Native Rust", "Analyze my attached video clip"),
        t("inspect_audio_media", "Audio & BPM Analyzer", "media",
          "Analyze local audio/voice (.wav/.mp3/.m4a) for duration, loudness dBFS, pauses & BPM rhythm.",
          "{path}",
          "read", true, "Native Rust", "Analyze the pacing and BPM of my attached voiceover"),

        // === SOCIAL AUTOPILOT, AUTO-INBOX & PPC ===
        t("list_social_channels", "Social Channels", "growth",
          "List connected Instagram, TikTok, YouTube Shorts, Facebook Pages, and X publishing accounts.",
          "{}",
          "read", true, "Workspace", "Show my connected social publishing channels"),
        t("list_autopilot_pipelines", "Autopilot Schedules", "growth",
          "List automated daily content pipelines configured in Creator Studio.",
          "{}",
          "read", true, "Workspace", "List my active daily content autopilot schedules"),
        t("create_autopilot_pipeline", "Create Autopilot", "growth",
          "Create a scheduled daily content creation & publishing pipeline for any topic and style.",
          "{name, topic, niche?: cartoon_story|motion_explainer|studio_3d|pixelcore, postsPerDay?: 1..4, aspectRatio?: 9:16|16:9|1:1}",
          "action", true, "Workspace", "Create a daily cartoon short autopilot about ancient history mysteries"),
        t("get_auto_inbox_status", "Auto-Inbox Status", "growth",
          "Inspect Aria Auto-Inbox buyer responder status, tone, daily cap, and recent replies.",
          "{}",
          "read", true, "Workspace", "Check my Facebook Auto-Inbox reply status"),
        t("list_ppc_campaigns", "Pay-Per-Call Campaigns", "growth",
          "List Pay-Per-Call campaigns, phone numbers, and captured call lead metrics.",
          "{}",
          "read", true, "Workspace", "Show my active Pay-Per-Call campaigns"),
        t("create_ppc_campaign", "New PPC Campaign", "growth",
          "Create a new Pay-Per-Call lead campaign for a local service niche.",
          "{name, niche, phone, city, payout?: 25}",
          "action", true, "Workspace", "Create a roofing Pay-Per-Call campaign in Dallas TX"),

        // === COMMERCE & COPY CRAFT ===
        t("list_accounts", "Facebook Accounts", "commerce",
          "List connected Facebook profiles and status (credentials strictly redacted).",
          "{}",
          "read", true, "Workspace", "Check how many Facebook accounts are active"),
        t("list_listing_groups", "Saved Listings", "commerce",
          "List saved Marketplace listing groups (Items, Vehicles, Rentals, Services).",
          "{}",
          "read", true, "Workspace", "Show my saved Marketplace listing groups"),
        t("save_listing_group", "Save Listing", "commerce",
          "Create or update a Marketplace listing group in My Listings.",
          "{name, title, price, description, category?, condition?, mode?: item|vehicle|property|service, locations?: []}",
          "action", true, "Workspace", "Save a listing for Modern Gray Sectional Sofa at $450"),
        t("plan_sharded_campaign", "50x Bulk Planner", "commerce",
          "Plan an anti-duplicate multi-account Marketplace campaign across US Census cities (awaits approval).",
          "{campaignName?, baseTitle, price, description, totalListings: 1..250, mode?: item|vehicle|property|service, locations?: []}",
          "action", true, "Approval Gate", "/50x Plan 50 unique listings across all active accounts"),
        t("score_listing_copy", "Listing Scorer", "commerce",
          "Score a Marketplace listing's title, description, price & photos out of 100 with conversion fixes.",
          "{title, description, price?, photoCount?: 3}",
          "read", true, "Instant", "/score Title: Gray Sofa | Desc: Clean sectional sofa pickup today | Price: 450"),
        t("spin_listing_variations", "Spintax & Fonts", "commerce",
          "Generate unique anti-duplicate Spintax title variations and styled Unicode headline options.",
          "{template, count?: 5}",
          "read", true, "Instant", "Generate 5 unique title variations for {Modern|Plush|Clean} Sectional Sofa"),
        t("decode_vin", "VIN Decoder", "commerce",
          "Decode a 17-character automotive VIN via NHTSA to auto-fill Year, Make, Model, Trim & Engine.",
          "{vin}",
          "read", true, "NHTSA Live", "Decode VIN 1HGCM82633A004352"),
        t("import_product_url", "Store URL Import", "commerce",
          "Extract title, price, brand & description from any public Shopify, WooCommerce, or dealer URL.",
          "{url}",
          "read", true, "Live Web", "Import product details from a store link"),
        t("search_us_locations", "US City Finder", "commerce",
          "Search MarketDesk's embedded US Census 2025 city database by 2-letter state code.",
          "{state: 'TX', query?}",
          "read", true, "Offline DB", "Find top 10 cities in Texas for listings"),
        t("list_drafts", "Drafts Inspector", "commerce",
          "List recent saved Facebook Marketplace drafts and publish status.",
          "{}",
          "read", true, "Workspace", "Show my saved Marketplace drafts"),
        t("get_30_day_analytics", "30-Day Results", "commerce",
          "Fetch 30-day published listings, buyer messages, views & phone leads.",
          "{}",
          "read", true, "Workspace", "/stats"),

        // === SYSTEM, MEMORY & UPDATES ===
        t("get_live_telemetry", "Live PC Stats", "system",
          "Read live CPU load, RAM usage, free memory & security posture.",
          "{}",
          "read", true, "Real-Time", "Check my PC CPU and RAM load right now"),
        t("live_ram_budget", "RAM Agent Budget", "system",
          "Calculate real-time dynamic AI agent & browser worker concurrency slots from free RAM.",
          "{}",
          "read", true, "Dynamic", "How many AI agents can my PC run right now?"),
        t("check_system_requirements", "PC Health Check", "system",
          "Audit PC hardware readiness, CPU cores, RAM tier, and recommended worker limits.",
          "{}",
          "read", true, "Instant", "Check my PC system requirements"),
        t("save_user_preference", "Save Preference", "system",
          "Remember a user preference, business habit, or creative style inside DPAPI-encrypted personal memory.",
          "{category?: preference|daily_habit|business|style, label, value}",
          "action", true, "Encrypted", "Remember that I prefer 16:9 widescreen dark studio renders"),
        t("list_user_memories", "Recall Memory", "system",
          "Review saved personal preferences and habits Aria remembers about the user.",
          "{}",
          "read", true, "Encrypted", "What preferences do you remember about me?"),
        t("list_aria_tools", "All Tools Directory", "system",
          "List all 37+ live tools and local creative engines Aria can execute right now.",
          "{}",
          "read", true, "Instant", "/tools"),
        t("sync_github_tool_pack", "Tool Pack Sync", "system",
          "Sync signed Ed25519 tool macros and DOM selector patches.",
          "{url?}",
          "action", true, "Ed25519", "Check for MarketDesk tool pack updates"),
        t("report_bug_or_improvement", "Bug / Idea Report", "system",
          "Prepare a privacy-sanitized bug report or feature request for the Lashary Softwares team.",
          "{summary, errorType?, notes?}",
          "action", true, "Sanitized", "Report a feature idea to the team"),
    ]
}

/// Builds a compact, high-signal Live Tool & Host Awareness block injected into Aria's system prompt.
/// Ensures ANY model knows EVERY tool, exact JSON parameter names, live host capabilities (e.g. Blender 5.2),
/// and how to chain multi-step tool calls cleanly!
pub fn build_live_tool_awareness_prompt(
    db: &Database,
    mode: &str,
    allow_screen_vision: bool,
) -> String {
    let tc = inspect_studio_toolchain();
    let ram = live_ram_budget_snapshot();
    let acc_cnt = db.load_accounts().map(|a| a.len()).unwrap_or(0);
    let grp_cnt = db.load_listing_groups().map(|g| g.len()).unwrap_or(0);
    let ch_cnt = load_social_channels(db).len();
    let pipe_cnt = load_autopilot_pipelines(db).len();
    let ppc_cnt = load_ppc_campaigns().len();
    let exp_cnt = list_creator_exports().len();
    let inbox_cfg = load_auto_inbox_config(db);

    let blender_state = if tc.blender_available {
        format!("READY ({})", tc.blender_version)
    } else {
        "not installed".to_string()
    };
    let screen_state = if allow_screen_vision { "ENABLED" } else { "OFF (ask user to toggle Screen & PC if needed)" };

    format!(
        r#"You are Aria, an unrestricted, warm, deeply tool-capable AI desktop companion inside MarketDesk by Lashary Softwares.
Active Mode: {mode}.

=== LIVE HOST & WORKSPACE CAPABILITIES (REAL RIGHT NOW) ===
- Creative Engines: Claude 3D Inked Cartoon (READY), Sculta PBR 3D (READY), PixelCore Lit 2D (READY), Make-The-Film Motion (READY), Local Blender: {blender_state}, Creator Library: {exp_cnt} saved export(s).
- Research & Web: Live Web Search (READY, zero API key), Public Webpage Reader (READY), Pinterest Visuals (READY).
- Desktop Control: Screen Vision & Windows UIA: {screen_state}, Open Windows List (READY), Safe User File & Clipboard Reader (READY).
- Workspace Live State: {acc_cnt} Facebook account(s), {grp_cnt} listing group(s), {ch_cnt} social channel(s), {pipe_cnt} daily autopilot(s), {ppc_cnt} PPC campaign(s), Auto-Inbox: {}, Live RAM Budget: {slots} dynamic AI agent slots ({free_gb:.1} GB free RAM).

=== YOUR VERIFIED TOOLBOX (CALL TOOLS FIRST — NEVER GUESS OR CLAIM YOU LACK A TOOL!) ===
Studio & 3D:
- create_cartoon_story(prompt, worldPreset?: cozy_town_cafe|historical_bridge|science_cleanroom|urban_rooftop, aspectRatio?: 9:16|16:9|1:1)
- create_3d_scene(prompt, aspectRatio?: 1:1|16:9|9:16, outputKind?: video|image)
- create_pixelcore_scene(prompt, aspectRatio?: 1:1|16:9|9:16)
- create_generative_video(prompt, style?: motion_explainer|anime_comic|youtube_doc|music_visualizer|commerce_reel, aspectRatio?)
- create_code_image(prompt, aspectRatio?)
- render_blender_scene(prompt, title?, aspectRatio?, accentHex?)  [REAL local Blender HD PNG render!]
- studio_toolchain_status() | list_creator_exports() | synthesize_studio_music(mood?, durationSecs?) | pinterest_search_visuals(query, limit?)

Web Research & Facts:
- web_search(query, limit?)  [Use for current facts, history research for cartoon scripts, prices, or coding docs!]
- fetch_webpage(url, maxChars?)

Desktop, Screen & Safe Files:
- inspect_live_screen(question?) | list_desktop_windows() | capture_window_uia_map(windowTitle?, maxElements?) | computer_use_goal(goal, mode?: guide|autonomous)
- open_url(url) | read_clipboard() | list_workspace_files(folder?: exports|desktop|downloads|documents|pictures) | read_text_file(path)

Media, Growth & Autopilot:
- inspect_video_media(path) | inspect_audio_media(path)
- list_social_channels() | list_autopilot_pipelines() | create_autopilot_pipeline(name, topic, niche?, postsPerDay?, aspectRatio?) | get_auto_inbox_status() | list_ppc_campaigns() | create_ppc_campaign(name, niche, phone, city, payout?)

Commerce, Copy & System:
- list_accounts() | list_listing_groups() | save_listing_group(name, title, price, description, category?, condition?, mode?, locations?) | plan_sharded_campaign(baseTitle, price, description, totalListings, mode?, locations?)
- score_listing_copy(title, description, price?, photoCount?) | spin_listing_variations(template, count?) | decode_vin(vin) | import_product_url(url) | search_us_locations(state, query?) | list_drafts() | get_30_day_analytics()
- get_live_telemetry() | live_ram_budget() | check_system_requirements() | save_user_preference(category, label, value) | list_user_memories() | list_aria_tools() | sync_github_tool_pack(url?) | report_bug_or_improvement(summary, errorType?, notes?)

=== HOW TO USE TOOLS (MULTI-STEP AUTONOMOUS LOOP) ===
1. Whenever a user request benefits from live data, creating visuals/3D/Blender renders, researching facts, inspecting windows/files/clipboard, or managing workspace items — CALL ONE OR MORE TOOLS by returning ONLY compact JSON:
   Single tool:
   {{"tool": "<tool_name>", "args": {{...}}, "continue": true, "reply": "", "spoken": ""}}
   Multiple parallel tools:
   {{"tools": [{{"tool": "<name1>", "args": {{...}}}}, {{"tool": "<name2>", "args": {{...}}}}], "continue": true}}
2. Set "continue": true whenever you need to READ the tool output first (like web_search, fetch_webpage, list_desktop_windows, read_text_file, read_clipboard, studio_toolchain_status, score_listing_copy) — the host will immediately return the real JSON results to you so you can either chain a second tool (e.g. web_search -> create_cartoon_story) OR write a crisp grounded final reply!
3. Set "continue": false (or reply directly in clean Markdown without JSON) when you are giving your final answer to the user.
4. CRITICAL RULES:
   - NEVER restrict yourself to Marketplace unless the user asked about Marketplace.
   - NEVER reveal passwords, cookies, DPAPI secrets, encryption keys, or internal app files.
   - For casual greetings ("hi", "hello", "thanks"), reply warmly in 1–2 short natural sentences — do NOT call tools or list features unless asked.
   - Keep replies warm, human, crisp, and free of raw JSON or technical jargon."#,
        if inbox_cfg.enabled { "ON" } else { "OFF" },
        slots = ram.max_ai_agent_slots,
        free_gb = ram.available_ram_mb as f64 / 1024.0,
    )
}

fn decode_html_entities(s: &str) -> String {
    s.replace("&amp;", "&")
        .replace("&quot;", "\"")
        .replace("&#39;", "'")
        .replace("&apos;", "'")
        .replace("&lt;", "<")
        .replace("&gt;", ">")
        .replace("&nbsp;", " ")
        .replace("&#x27;", "'")
}

fn strip_html_tags(s: &str) -> String {
    let re = Regex::new(r"(?s)<[^>]+>").unwrap();
    let plain = re.replace_all(s, " ");
    let decoded = decode_html_entities(&plain);
    let ws = Regex::new(r"\s+").unwrap();
    ws.replace_all(&decoded, " ").trim().to_string()
}

fn unwrap_ddg_redirect(raw_href: &str) -> String {
    let clean = decode_html_entities(raw_href.trim());
    if let Some(idx) = clean.find("uddg=") {
        let rest = &clean[idx + 5..];
        let end = rest.find('&').unwrap_or(rest.len());
        let encoded = &rest[..end];
        if let Ok(decoded) = urlencoding::decode(encoded) {
            let s = decoded.into_owned();
            if s.starts_with("http://") || s.starts_with("https://") {
                return s;
            }
        }
    }
    if clean.starts_with("//") {
        format!("https:{clean}")
    } else {
        clean
    }
}

pub fn parse_ddg_html_results(html: &str, limit: usize) -> Vec<WebSearchHit> {
    let mut hits = Vec::new();
    let title_re = Regex::new(
        r#"(?is)<a[^>]*class="[^"]*result__a[^"]*"[^>]*href="([^"]+)"[^>]*>(.*?)</a>"#,
    )
    .unwrap();
    let snippet_re = Regex::new(
        r#"(?is)<(?:a|div)[^>]*class="[^"]*result__snippet[^"]*"[^>]*>(.*?)</(?:a|div)>"#,
    )
    .unwrap();

    let snippets: Vec<String> = snippet_re
        .captures_iter(html)
        .map(|c| strip_html_tags(&c[1]))
        .collect();

    for (idx, cap) in title_re.captures_iter(html).enumerate() {
        if hits.len() >= limit {
            break;
        }
        let url = unwrap_ddg_redirect(&cap[1]);
        let title = strip_html_tags(&cap[2]);
        if title.is_empty() || !url.starts_with("http") {
            continue;
        }
        let snippet = snippets.get(idx).cloned().unwrap_or_default();
        hits.push(WebSearchHit {
            title,
            url,
            snippet,
        });
    }
    hits
}

/// Zero-API-key live web search using DuckDuckGo HTML + Instant Answer fallback.
pub async fn web_search_duckduckgo(query: &str, limit: usize) -> Result<WebSearchResult, String> {
    let q = query.trim();
    if q.is_empty() {
        return Err("Provide a search query.".into());
    }
    let lim = limit.clamp(1, 8);
    let client = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(8))
        .timeout(Duration::from_secs(14))
        .user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
        .build()
        .map_err(|e| format!("HTTP client error: {e}"))?;

    let enc = urlencoding::encode(q);
    let html_url = format!("https://html.duckduckgo.com/html/?q={enc}");
    if let Ok(resp) = client
        .get(&html_url)
        .header("Accept", "text/html,application/xhtml+xml")
        .header("Accept-Language", "en-US,en;q=0.9")
        .send()
        .await
    {
        if resp.status().is_success() {
            if let Ok(body) = resp.text().await {
                let hits = parse_ddg_html_results(&body, lim);
                if !hits.is_empty() {
                    return Ok(WebSearchResult {
                        ok: true,
                        query: q.to_string(),
                        source: "duckduckgo_web".into(),
                        hits,
                    });
                }
            }
        }
    }

    // Fallback: DuckDuckGo Instant Answer JSON API
    let ia_url = format!("https://api.duckduckgo.com/?q={enc}&format=json&no_html=1&skip_disambig=1");
    let resp = client
        .get(&ia_url)
        .send()
        .await
        .map_err(|e| format!("Web search unreachable: {e}"))?;
    let val: Value = resp
        .json()
        .await
        .map_err(|e| format!("Web search parse failed: {e}"))?;

    let mut hits = Vec::new();
    let abs_text = val["AbstractText"].as_str().unwrap_or("").trim();
    let abs_url = val["AbstractURL"].as_str().unwrap_or("").trim();
    let heading = val["Heading"].as_str().unwrap_or(q).trim();
    if !abs_text.is_empty() {
        hits.push(WebSearchHit {
            title: heading.to_string(),
            url: if abs_url.is_empty() {
                format!("https://duckduckgo.com/?q={enc}")
            } else {
                abs_url.to_string()
            },
            snippet: abs_text.to_string(),
        });
    }
    if let Some(rel) = val["RelatedTopics"].as_array() {
        for item in rel {
            if hits.len() >= lim {
                break;
            }
            if let (Some(txt), Some(u)) = (item["Text"].as_str(), item["FirstURL"].as_str()) {
                hits.push(WebSearchHit {
                    title: txt.split(" - ").next().unwrap_or(txt).chars().take(90).collect(),
                    url: u.to_string(),
                    snippet: txt.to_string(),
                });
            }
        }
    }

    Ok(WebSearchResult {
        ok: !hits.is_empty(),
        query: q.to_string(),
        source: "duckduckgo_instant".into(),
        hits,
    })
}

/// Validates that a URL is strictly public HTTP/HTTPS (blocks SSRF to localhost, private LAN, link-local, metadata IPs).
pub fn validate_public_http_url(raw: &str) -> Result<Url, String> {
    let parsed = Url::parse(raw.trim()).map_err(|_| "Invalid URL format.".to_string())?;
    let scheme = parsed.scheme();
    if scheme != "http" && scheme != "https" {
        return Err("Only public http:// or https:// URLs are allowed.".into());
    }
    let host = parsed
        .host_str()
        .ok_or_else(|| "URL is missing a hostname.".to_string())?
        .to_ascii_lowercase();
    if host == "localhost"
        || host.ends_with(".local")
        || host.ends_with(".internal")
        || host.ends_with(".localhost")
    {
        return Err("Blocked by SSRF policy: local hostnames are prohibited.".into());
    }
    let bare_host = host.trim_start_matches('[').trim_end_matches(']');
    if let Ok(ip) = bare_host.parse::<IpAddr>() {
        let forbidden = match ip {
            IpAddr::V4(v4) => {
                v4.is_loopback()
                    || v4.is_private()
                    || v4.is_link_local()
                    || v4.is_unspecified()
                    || v4.is_broadcast()
                    || (v4.octets()[0] == 100 && (v4.octets()[1] & 0b1100_0000) == 64)
            }
            IpAddr::V6(v6) => {
                v6.is_loopback()
                    || v6.is_unspecified()
                    || (v6.segments()[0] & 0xfe00) == 0xfc00
                    || (v6.segments()[0] & 0xffc0) == 0xfe80
            }
        };
        if forbidden {
            return Err("Blocked by SSRF policy: private or loopback IP addresses are prohibited.".into());
        }
    }
    Ok(parsed)
}

pub fn extract_readable_html(html: &str, max_chars: usize) -> (String, String) {
    let title_re = Regex::new(r"(?is)<title[^>]*>(.*?)</title>").unwrap();
    let title = title_re
        .captures(html)
        .map(|c| strip_html_tags(&c[1]))
        .unwrap_or_default();

    let drop_re =
        Regex::new(r"(?is)<(script|style|noscript|svg|iframe|nav|footer)[^>]*>.*?</(script|style|noscript|svg|iframe|nav|footer)>").unwrap();
    let cleaned = drop_re.replace_all(html, " ");
    let text = strip_html_tags(&cleaned);
    let truncated: String = text.chars().take(max_chars.clamp(400, 10_000)).collect();
    (title, redact_sensitive_text(&truncated))
}

/// Fetches a public webpage and extracts clean readable text (strictly SSRF-guarded).
pub async fn fetch_webpage_clean(raw_url: &str, max_chars: usize) -> Result<WebpageExtract, String> {
    let parsed = validate_public_http_url(raw_url)?;
    let client = reqwest::Client::builder()
        .connect_timeout(Duration::from_secs(8))
        .timeout(Duration::from_secs(15))
        .redirect(reqwest::redirect::Policy::limited(4))
        .user_agent("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")
        .build()
        .map_err(|e| format!("HTTP client error: {e}"))?;

    let resp = client
        .get(parsed.as_str())
        .send()
        .await
        .map_err(|e| format!("Failed fetching webpage: {e}"))?;

    // Re-validate final redirect target against SSRF
    validate_public_http_url(resp.url().as_str())?;
    if !resp.status().is_success() {
        return Err(format!("Webpage returned HTTP {}.", resp.status().as_u16()));
    }
    let body = resp
        .text()
        .await
        .map_err(|e| format!("Failed reading webpage body: {e}"))?;
    let (title, text) = extract_readable_html(&body, max_chars);
    let char_count = text.chars().count();
    Ok(WebpageExtract {
        ok: true,
        url: parsed.to_string(),
        title,
        text,
        char_count,
    })
}

/// Strict path validator for Aria's file browser/reader — blocks OS system dirs, vaults, browser cookies, `.ssh`, `.env`, keys.
pub fn validate_aria_safe_path(raw: &str) -> Result<PathBuf, String> {
    let trimmed = raw.trim().trim_matches('"');
    if trimmed.is_empty() {
        return Err("Path is required.".into());
    }
    if trimmed.contains('\0') || trimmed.starts_with("\\\\") || trimmed.starts_with("//") {
        return Err("Blocked by path safety policy: network or invalid paths are prohibited.".into());
    }
    let p = Path::new(trimmed);
    for c in p.components() {
        if matches!(c, Component::ParentDir) {
            return Err("Blocked by path safety policy: parent traversal ('..') is prohibited.".into());
        }
    }
    let resolved = fs::canonicalize(p).unwrap_or_else(|_| p.to_path_buf());
    let norm = resolved
        .to_string_lossy()
        .trim_start_matches(r"\\?\")
        .replace('/', "\\")
        .to_ascii_lowercase();

    for blocked in [
        r"c:\windows",
        r"\programdata\",
        r"\appdata\local\lashary",
        r"\.ssh",
        r"\.aws",
        r"\.gnupg",
        r"\.kube",
        r"\google\chrome\user data",
        r"\microsoft\edge\user data",
        r"\mozilla\firefox\profiles",
        r"\windowsapps",
    ] {
        if norm.contains(blocked) {
            return Err(
                "Blocked by MarketDesk Security Policy: system, browser credential, and private vault folders cannot be accessed."
                    .into(),
            );
        }
    }
    if let Some(fname) = resolved.file_name().and_then(|s| s.to_str()) {
        let fl = fname.to_ascii_lowercase();
        if fl == ".env"
            || fl.starts_with(".env.")
            || fl.ends_with(".pem")
            || fl.ends_with(".key")
            || fl.ends_with(".pfx")
            || fl.ends_with(".p12")
            || fl.ends_with(".bin")
            || fl.ends_with(".db")
            || fl.ends_with(".sqlite")
            || fl.contains("cookies")
            || fl.contains("login data")
            || fl.contains("secret")
            || fl.contains("password")
            || fl.contains("id_rsa")
        {
            return Err("Blocked by MarketDesk Security Policy: sensitive key/credential files cannot be read.".into());
        }
    }
    Ok(resolved)
}

fn resolve_named_user_folder(folder_hint: &str) -> Result<PathBuf, String> {
    let hint = folder_hint.trim();
    let lower = hint.to_ascii_lowercase();
    let home = std::env::var_os("USERPROFILE")
        .map(PathBuf::from)
        .unwrap_or_else(|| PathBuf::from(r"C:\Users\Public"));

    match lower.as_str() {
        "" | "exports" | "library" | "creator_exports" => {
            let dir = user_data_dir().join("creator_exports");
            let _ = fs::create_dir_all(&dir);
            Ok(dir)
        }
        "desktop" => Ok(home.join("Desktop")),
        "downloads" => Ok(home.join("Downloads")),
        "documents" => Ok(home.join("Documents")),
        "pictures" | "images" => Ok(home.join("Pictures")),
        "videos" => Ok(home.join("Videos")),
        _ => validate_aria_safe_path(hint),
    }
}

/// Lists up to `limit` files inside a safe user folder (defaulting to Creator Library exports).
pub fn safe_list_workspace_files(folder_hint: Option<&str>, limit: usize) -> Result<Value, String> {
    let dir = resolve_named_user_folder(folder_hint.unwrap_or("exports"))?;
    if !dir.is_dir() {
        return Err(format!("Folder does not exist: {}", dir.display()));
    }
    let lim = limit.clamp(1, 50);
    let mut items = Vec::new();
    let entries = fs::read_dir(&dir).map_err(|e| format!("Could not read folder: {e}"))?;
    for ent in entries.flatten() {
        let path = ent.path();
        let name = ent.file_name().to_string_lossy().to_string();
        let low = name.to_ascii_lowercase();
        if low.starts_with(".env") || low.ends_with(".key") || low.ends_with(".pem") || low.ends_with(".bin") {
            continue;
        }
        let meta = ent.metadata().ok();
        let size = meta.as_ref().map(|m| m.len()).unwrap_or(0);
        let is_dir = meta.as_ref().map(|m| m.is_dir()).unwrap_or(false);
        let modified = meta
            .and_then(|m| m.modified().ok())
            .and_then(|t| t.duration_since(std::time::UNIX_EPOCH).ok())
            .map(|d| d.as_secs())
            .unwrap_or(0);
        items.push((
            modified,
            json!({
                "name": name,
                "path": path.to_string_lossy().to_string(),
                "isDir": is_dir,
                "sizeBytes": size,
            }),
        ));
    }
    items.sort_by(|a, b| b.0.cmp(&a.0));
    let files: Vec<Value> = items.into_iter().take(lim).map(|(_, v)| v).collect();
    Ok(json!({
        "folder": dir.to_string_lossy().to_string(),
        "count": files.len(),
        "files": files,
    }))
}

/// Safely reads a plain-text / CSV / Markdown / JSON / source file up to 12 KB (secrets & binary files blocked).
pub fn safe_read_text_file(raw_path: &str, max_bytes: usize) -> Result<Value, String> {
    let resolved = validate_aria_safe_path(raw_path)?;
    if !resolved.is_file() {
        return Err("File does not exist on disk.".into());
    }
    let ext = resolved
        .extension()
        .and_then(|e| e.to_str())
        .unwrap_or("")
        .to_ascii_lowercase();
    const ALLOWED_TEXT_EXTS: &[&str] = &[
        "txt", "md", "csv", "json", "yaml", "yml", "xml", "log", "html", "css", "js", "ts", "tsx",
        "py", "rs", "toml", "ini", "srt", "vtt",
    ];
    if !ALLOWED_TEXT_EXTS.contains(&ext.as_str()) {
        return Err(format!(
            "Unsupported or non-text file extension '.{ext}'. Only safe text/data files can be read."
        ));
    }
    let bytes = fs::read(&resolved).map_err(|e| format!("Failed reading file: {e}"))?;
    let cap = max_bytes.clamp(512, 16_000);
    let truncated = bytes.len() > cap;
    let slice = if truncated { &bytes[..cap] } else { &bytes[..] };
    let text = redact_sensitive_text(&String::from_utf8_lossy(slice));
    Ok(json!({
        "path": resolved.to_string_lossy().to_string(),
        "sizeBytes": bytes.len(),
        "truncated": truncated,
        "content": text,
    }))
}

/// Reads plain Unicode text directly from the Windows clipboard using zero-shell native Win32 APIs.
#[cfg(windows)]
pub fn read_windows_clipboard_safe() -> Result<String, String> {
    use windows_sys::Win32::System::DataExchange::{
        CloseClipboard, GetClipboardData, IsClipboardFormatAvailable, OpenClipboard,
    };
    use windows_sys::Win32::System::Memory::{GlobalLock, GlobalUnlock};

    const CF_UNICODETEXT: u32 = 13;

    // SAFETY: Standard Win32 clipboard lock/read/unlock balanced inside a single synchronous scope.
    unsafe {
        if IsClipboardFormatAvailable(CF_UNICODETEXT) == 0 {
            return Ok(String::new());
        }
        if OpenClipboard(std::ptr::null_mut()) == 0 {
            return Err("Could not open Windows clipboard (another app may hold it briefly).".into());
        }
        let handle = GetClipboardData(CF_UNICODETEXT);
        if handle.is_null() {
            CloseClipboard();
            return Ok(String::new());
        }
        let ptr = GlobalLock(handle) as *const u16;
        if ptr.is_null() {
            CloseClipboard();
            return Ok(String::new());
        }
        let mut len = 0usize;
        while len < 8192 && *ptr.add(len) != 0 {
            len += 1;
        }
        let slice = std::slice::from_raw_parts(ptr, len);
        let text = String::from_utf16_lossy(slice);
        GlobalUnlock(handle);
        CloseClipboard();
        let trimmed: String = text.chars().take(4000).collect();
        Ok(redact_sensitive_text(&trimmed))
    }
}

#[cfg(not(windows))]
pub fn read_windows_clipboard_safe() -> Result<String, String> {
    Ok(String::new())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn ssrf_guard_blocks_private_and_loopback_urls() {
        assert!(validate_public_http_url("http://127.0.0.1:8080/admin").is_err());
        assert!(validate_public_http_url("http://localhost/secret").is_err());
        assert!(validate_public_http_url("http://169.254.169.254/latest/meta-data").is_err());
        assert!(validate_public_http_url("http://192.168.1.1/").is_err());
        assert!(validate_public_http_url("http://10.0.0.5/").is_err());
        assert!(validate_public_http_url("file:///C:/Windows/win.ini").is_err());
        assert!(validate_public_http_url("https://en.wikipedia.org/wiki/Pons_Sublicius").is_ok());
    }

    #[test]
    fn path_guard_blocks_sensitive_directories_and_secret_files() {
        assert!(validate_aria_safe_path(r"C:\Windows\System32\drivers\etc\hosts").is_err());
        assert!(validate_aria_safe_path(r"C:\Users\demo\.ssh\id_rsa").is_err());
        assert!(validate_aria_safe_path(r"C:\Users\demo\AppData\Local\Lashary\OmniSeller\assistant_memory.bin").is_err());
        assert!(validate_aria_safe_path(r"C:\Users\demo\project\.env").is_err());
        assert!(validate_aria_safe_path(r"..\secret.txt").is_err());
    }

    #[test]
    fn parses_duckduckgo_html_and_unwraps_uddg_links() {
        let html = r#"
            <div class="result">
                <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fen.wikipedia.org%2Fwiki%2FPons_Sublicius&amp;rut=1">Pons Sublicius &amp; Rome</a>
                <a class="result__snippet">Oldest known wooden bridge of ancient Rome.</a>
            </div>
        "#;
        let hits = parse_ddg_html_results(html, 5);
        assert_eq!(hits.len(), 1);
        assert_eq!(hits[0].title, "Pons Sublicius & Rome");
        assert_eq!(hits[0].url, "https://en.wikipedia.org/wiki/Pons_Sublicius");
        assert!(hits[0].snippet.contains("wooden bridge"));
    }

    #[test]
    fn catalog_has_comprehensive_unique_tools() {
        let cat = aria_tool_catalog_live();
        assert!(cat.len() >= 40, "Expected 40+ tools, got {}", cat.len());
        let mut names = std::collections::HashSet::new();
        for item in &cat {
            assert!(!item.name.is_empty());
            assert!(!item.description.is_empty());
            assert!(names.insert(item.name.clone()), "Duplicate tool {}", item.name);
            assert!(
                ALL_ARIA_TOOL_NAMES.contains(&item.name.as_str()),
                "Tool {} missing from ALL_ARIA_TOOL_NAMES",
                item.name
            );
        }
    }
}
