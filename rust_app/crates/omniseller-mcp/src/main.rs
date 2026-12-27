#![recursion_limit = "256"]

use std::sync::Arc;

use serde_json::{json, Value};
use tokio::io::{self, AsyncBufReadExt, AsyncWriteExt, BufReader};

use omniseller_auth::AuthService;
use omniseller_core::constants::{APP_NAME, APP_VERSION};
use omniseller_core::db::Database;
use omniseller_core::integrity::security_posture_report;
use omniseller_services::{
    aria_tool_catalog_live, build_code_studio_project, build_sharded_campaign_plan,
    capture_window_uia_map, decode_vin_nhtsa, fetch_webpage_clean, get_30_day_analytics_summary,
    import_product_from_url, inspect_audio_media, inspect_studio_toolchain, inspect_video_media,
    list_creator_exports, list_desktop_windows, live_ram_budget_snapshot, load_auto_inbox_config,
    load_autopilot_pipelines, load_environments, load_ppc_campaigns, load_skills,
    load_social_channels, ppc_summary_metrics, registry_status_summary,
    render_blender_studio_still, route_ai_request, run_skydive_autonomous_goal,
    score_listing_content, search_pinterest_visuals, spin_variations, synthesize_studio_music_wav,
    system_telemetry_snapshot, web_search_duckduckgo, CodeStudioGenerateRequest,
    ShardedCampaignRequest,
};

fn tool_definitions() -> Value {
    json!([
        {
            "name": "marketdesk_status",
            "description": "Return MarketDesk version, live host CPU/RAM telemetry, and workspace database counts (accounts, listing groups, campaigns, jobs, drafts).",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "list_accounts",
            "description": "List Facebook automation accounts managed by MarketDesk (passwords and cookies are strictly redacted).",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "list_listing_groups",
            "description": "List saved Facebook Marketplace listing groups (Item, Vehicle, Property, and Local Service templates).",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "save_listing_group",
            "description": "Create or update a MarketDesk listing group with titles, price, description, category, condition, locations, and mode-specific fields.",
            "inputSchema": {
                "type": "object",
                "required": ["name", "data"],
                "properties": {
                    "name": { "type": "string", "description": "Unique name for the listing group" },
                    "data": { "type": "object", "description": "Listing group payload (listing_type and standard/products fields)" }
                }
            }
        },
        {
            "name": "decode_vin",
            "description": "Decode a 17-character automotive VIN using NHTSA vPIC to auto-fill Year, Make, Model, Trim, Body Style, Fuel Type, and Transmission.",
            "inputSchema": {
                "type": "object",
                "required": ["vin"],
                "properties": {
                    "vin": { "type": "string", "description": "17-character VIN" }
                }
            }
        },
        {
            "name": "import_product_url",
            "description": "Extract product title, price, brand, category, and description from any public Shopify, WooCommerce, or dealer product URL.",
            "inputSchema": {
                "type": "object",
                "required": ["url"],
                "properties": {
                    "url": { "type": "string", "description": "Public HTTP/HTTPS product page URL" }
                }
            }
        },
        {
            "name": "generate_ai_copy",
            "description": "Generate Marketplace copy or buyer replies using MarketDesk's Free-First Multi-AI Waterfall (OpenRouter Free, GitHub Models, Cloudflare Workers AI, Gemini, Custom/Paid) with active Environment and Skill Packs.",
            "inputSchema": {
                "type": "object",
                "required": ["prompt"],
                "properties": {
                    "prompt": { "type": "string", "description": "User prompt or listing brief" },
                    "environmentId": { "type": "string", "description": "Optional AI Environment ID (e.g. marketplace-closer, car-dealership-pro, ppc-call-qualifier)" },
                    "provider": { "type": "string", "description": "Optional provider override (openrouter, github_models, cloudflare, gemini, openai_compat, local_cli)" },
                    "model": { "type": "string", "description": "Optional model override" }
                }
            }
        },
        {
            "name": "get_30_day_analytics",
            "description": "Return 30-day MarketDesk operational metrics: listings published, leads captured, phone conversions, and daily trend.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "list_drafts",
            "description": "List recent Facebook Marketplace drafts tracked in MarketDesk.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "limit": { "type": "integer", "description": "Maximum drafts to return (default 25, max 100)" }
                }
            }
        },
        {
            "name": "search_us_locations",
            "description": "Search MarketDesk's embedded US Census 2025 city database by 2-letter state code and optional city query.",
            "inputSchema": {
                "type": "object",
                "required": ["state"],
                "properties": {
                    "state": { "type": "string", "description": "2-letter US state code (e.g. TX, CA, FL)" },
                    "query": { "type": "string", "description": "Optional city name filter" },
                    "limit": { "type": "integer", "description": "Max cities to return (default 15)" }
                }
            }
        },
        {
            "name": "list_skills",
            "description": "List all installed MarketDesk AI Environments and operator Skill Packs.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "get_skill",
            "description": "Read the full Markdown instructions of a MarketDesk Skill Pack by ID.",
            "inputSchema": {
                "type": "object",
                "required": ["skillId"],
                "properties": {
                    "skillId": { "type": "string", "description": "Skill pack ID (e.g. marketplace-copywriter, vehicle-dealership-closer)" }
                }
            }
        },
        {
            "name": "plan_sharded_campaign",
            "description": "Build an anti-duplicate, velocity-checked multi-account sharded Facebook Marketplace campaign plan (e.g. 50 listings across 5 accounts). Returns a Review & Approval Plan Card without auto-posting.",
            "inputSchema": {
                "type": "object",
                "required": ["baseTitle", "price", "description", "totalListings"],
                "properties": {
                    "campaignName": { "type": "string", "description": "Campaign title" },
                    "mode": { "type": "string", "description": "item | vehicle | property | service" },
                    "baseTitle": { "type": "string", "description": "Base listing title" },
                    "price": { "type": "string", "description": "Listing price" },
                    "description": { "type": "string", "description": "Base listing description" },
                    "category": { "type": "string", "description": "Marketplace category" },
                    "locations": { "type": "array", "items": { "type": "string" }, "description": "Optional target US cities" },
                    "totalListings": { "type": "integer", "description": "Total listings to shard (1-250)" },
                    "accountIds": { "type": "array", "items": { "type": "string" }, "description": "Optional subset of account IDs" }
                }
            }
        },
        {
            "name": "github_registry_status",
            "description": "Inspect the Ed25519-verified declarative GitHub tool macro & Facebook DOM selector patch registry.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "inspect_video_media",
            "description": "Inspect a local video file (.mp4, .mov, .webm, .mkv) natively in Rust to extract resolution, aspect ratio, duration, audio track, recommended social platforms, and optional keyframes.",
            "inputSchema": {
                "type": "object",
                "required": ["path"],
                "properties": {
                    "path": { "type": "string", "description": "Absolute local file path to video" }
                }
            }
        },
        {
            "name": "inspect_audio_media",
            "description": "Analyze a local audio or voice file (.wav, .mp3, .m4a, .ogg) natively in Rust for duration, loudness dBFS, silence pauses, energy curve, and BPM beat markers.",
            "inputSchema": {
                "type": "object",
                "required": ["path"],
                "properties": {
                    "path": { "type": "string", "description": "Absolute local file path to audio" }
                }
            }
        },
        {
            "name": "create_code_video",
            "description": "Generate a Creator Studio pure-code cartoon, explainer, 3D Studio turntable, PixelCore loop, or editorial poster specification stamped 'Generated purely with code'.",
            "inputSchema": {
                "type": "object",
                "required": ["prompt"],
                "properties": {
                    "prompt": { "type": "string", "description": "Creative brief or story idea" },
                    "title": { "type": "string", "description": "Optional headline" },
                    "price": { "type": "string", "description": "Optional price tag (commerce only)" },
                    "aspectRatio": { "type": "string", "description": "9:16 | 1:1 | 16:9" },
                    "engine": { "type": "string", "description": "cartoon_story | motion_explainer | anime_comic | youtube_doc | sculta_3d | music_visualizer | ui_demo | pixelcore | editorial_poster | commerce_reel" }
                }
            }
        },
        {
            "name": "list_desktop_windows",
            "description": "List visible Windows desktop applications with HWND, PID, title, and coordinates for deterministic Computer Use.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "capture_window_uia_map",
            "description": "Capture a deterministic Windows UI Automation control map (@e1..@eN) for the foreground or specified desktop window to prevent misclicks.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "windowTitle": { "type": "string", "description": "Optional substring of target window title (defaults to active foreground window)" },
                    "maxElements": { "type": "integer", "description": "Max controls to enumerate (default 55)" }
                }
            }
        },
        {
            "name": "skydive_computer_use",
            "description": "Run a safety-guarded Skydive Windows autonomous or guide-mode Computer Use loop using Windows UIA control maps (@e1..@eN) with instant physical mouse/Esc override.",
            "inputSchema": {
                "type": "object",
                "required": ["goal"],
                "properties": {
                    "goal": { "type": "string", "description": "Clear desktop task to execute or guide" },
                    "mode": { "type": "string", "description": "autonomous | guide (default guide for safety)" },
                    "maxSteps": { "type": "integer", "description": "Maximum steps (1-10, default 4)" }
                }
            }
        },
        {
            "name": "pinterest_search_visuals",
            "description": "Discover authentic editorial photography and natural color palettes from Pinterest for creative scenes and hero design inspiration.",
            "inputSchema": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": { "type": "string", "description": "Visual style, mood, or subject query" },
                    "limit": { "type": "integer", "description": "Max pins to return (1-16, default 8)" }
                }
            }
        },
        {
            "name": "live_ram_budget",
            "description": "Return real-time host free RAM and dynamic AI agent + browser worker concurrency slots.",
            "inputSchema": {
                "type": "object",
                "properties": {}
            }
        },
        {
            "name": "web_search",
            "description": "Run a zero-API-key live DuckDuckGo web search for current facts, history research, product pricing, or documentation.",
            "inputSchema": {
                "type": "object",
                "required": ["query"],
                "properties": {
                    "query": { "type": "string", "description": "Search query" },
                    "limit": { "type": "integer", "description": "Max results (1-8, default 5)" }
                }
            }
        },
        {
            "name": "fetch_webpage",
            "description": "Fetch and extract clean readable text from a public HTTP/HTTPS webpage (strictly SSRF-guarded).",
            "inputSchema": {
                "type": "object",
                "required": ["url"],
                "properties": {
                    "url": { "type": "string", "description": "Public HTTP/HTTPS URL" },
                    "maxChars": { "type": "integer", "description": "Max characters to extract (default 4800)" }
                }
            }
        },
        {
            "name": "studio_toolchain_status",
            "description": "Inspect installed local creative engines (Blender version, FFmpeg, Sculta, PixelCore, Claude 3D Inked Cartoon).",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "render_blender_scene",
            "description": "Silently render an HD studio PNG using the host's installed Blender (BlendRelay) with Jolteon 3-point lighting and save it to Creator Library.",
            "inputSchema": {
                "type": "object",
                "required": ["prompt"],
                "properties": {
                    "prompt": { "type": "string", "description": "Scene or 3D subject description" },
                    "title": { "type": "string", "description": "Optional filename/title" },
                    "aspectRatio": { "type": "string", "description": "16:9 | 1:1 | 9:16" },
                    "accentHex": { "type": "string", "description": "Optional accent color hex" }
                }
            }
        },
        {
            "name": "list_creator_exports",
            "description": "List rendered MP4 videos, HD PNG posters, and Blender studio renders in MarketDesk's Creator Library.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "synthesize_studio_music",
            "description": "Synthesize an original royalty-free WAV studio music bed (minimal_pulse, luxury_pad, upbeat_drop).",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "mood": { "type": "string", "description": "minimal_pulse | luxury_pad | upbeat_drop" },
                    "durationSecs": { "type": "number", "description": "Duration in seconds (3-20)" }
                }
            }
        },
        {
            "name": "score_listing_copy",
            "description": "Score a Facebook Marketplace listing's title, description, and price out of 100 with actionable improvements.",
            "inputSchema": {
                "type": "object",
                "required": ["title", "description"],
                "properties": {
                    "title": { "type": "string" },
                    "description": { "type": "string" },
                    "price": { "type": "string" }
                }
            }
        },
        {
            "name": "spin_listing_variations",
            "description": "Generate unique anti-duplicate Spintax listing title/copy variations.",
            "inputSchema": {
                "type": "object",
                "required": ["template"],
                "properties": {
                    "template": { "type": "string", "description": "Spintax template e.g. '{Modern|Clean} Sectional Sofa'" },
                    "count": { "type": "integer", "description": "Number of unique variations (1-20)" }
                }
            }
        },
        {
            "name": "list_social_channels",
            "description": "List connected Instagram, TikTok, YouTube Shorts, Facebook Pages, and X publishing accounts.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "list_autopilot_pipelines",
            "description": "List scheduled daily Content Autopilot pipelines.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "get_auto_inbox_status",
            "description": "Inspect Aria Auto-Inbox buyer responder status and configuration.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "list_ppc_campaigns",
            "description": "List active Pay-Per-Call campaigns and call-lead summary metrics.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "list_aria_tools",
            "description": "Return Aria's full live capability catalog with host engine readiness.",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "openfield_catalog",
            "description": "Return the full OpenField Cinema Studio catalog (28 motion presets, 7 Director axes, 5 speed ramps, Era grades 1960-2026 & 8 free procedural music tracks).",
            "inputSchema": { "type": "object", "properties": {} }
        },
        {
            "name": "openfield_submit_video",
            "description": "Submit a detached background OpenField video/3D/cartoon generation job with free procedural music persisted safely across tab switches.",
            "inputSchema": {
                "type": "object",
                "required": ["prompt"],
                "properties": {
                    "prompt": { "type": "string", "description": "Scene or video prompt (supports @Cast mentions)" },
                    "presetId": { "type": "string", "description": "Motion preset id e.g. push-in, orbit-left, dolly-zoom" },
                    "aspectRatio": { "type": "string", "description": "16:9 | 9:16 | 1:1" },
                    "durationSecs": { "type": "integer", "description": "Duration in seconds (4-30)" },
                    "musicTrackId": { "type": "string", "description": "Optional free music track id (e.g. lofi_coffee, cinema_epic, anime_katana)" }
                }
            }
        },
        {
            "name": "openfield_render_music",
            "description": "Synthesize one of MarketDesk's 8 pure-Rust royalty-free multi-track music compositions directly to WAV.",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "trackId": { "type": "string", "description": "lofi_coffee | cinema_epic | anime_katana | synthwave_drive | apple_keynote | noir_rain | upbeat_commerce | ambient_horizon" },
                    "durationSecs": { "type": "number", "description": "Duration in seconds (4-35)" }
                }
            }
        }
    ])
}

fn resource_definitions() -> Value {
    let mut resources = vec![
        json!({
            "uri": "marketdesk://telemetry/live",
            "name": "Live Host Telemetry",
            "description": "Current CPU load, RAM usage, and process memory snapshot.",
            "mimeType": "application/json"
        }),
        json!({
            "uri": "marketdesk://analytics/30d",
            "name": "30-Day Performance Analytics",
            "description": "30-day Facebook Marketplace posting, lead, and PPC analytics.",
            "mimeType": "application/json"
        }),
    ];
    for skill in load_skills() {
        resources.push(json!({
            "uri": format!("marketdesk://skills/{}", skill.id),
            "name": format!("Skill: {}", skill.name),
            "description": skill.description,
            "mimeType": "text/markdown"
        }));
    }
    Value::Array(resources)
}

fn prompt_definitions() -> Value {
    let prompts: Vec<Value> = load_environments()
        .into_iter()
        .map(|env| {
            json!({
                "name": env.id,
                "description": format!("{} — {}", env.name, env.description),
                "arguments": [
                    {
                        "name": "topic",
                        "description": "Product, vehicle, property, or service details",
                        "required": true
                    }
                ]
            })
        })
        .collect();
    Value::Array(prompts)
}

fn jsonrpc_ok(id: Value, result: Value) -> Value {
    json!({
        "jsonrpc": "2.0",
        "id": id,
        "result": result
    })
}

fn jsonrpc_err(id: Value, code: i64, message: &str) -> Value {
    json!({
        "jsonrpc": "2.0",
        "id": id,
        "error": {
            "code": code,
            "message": message
        }
    })
}

fn tool_text_result(val: Value, is_error: bool) -> Value {
    let text = match val {
        Value::String(s) => s,
        other => serde_json::to_string_pretty(&other).unwrap_or_else(|_| other.to_string()),
    };
    json!({
        "content": [{ "type": "text", "text": text }],
        "isError": is_error
    })
}

async fn handle_tool_call(
    db: &Arc<Database>,
    auth: &Arc<AuthService>,
    name: &str,
    args: &Value,
) -> Value {
    // Enforce HWID-bound license verification on all operational MCP tools.
    if name != "marketdesk_status" {
        let sess = auth.auth_session(false).await;
        if !sess.signed_in || !sess.license_allowed {
            return tool_text_result(
                Value::String(format!(
                    "MarketDesk license required to execute MCP tool '{name}': {}",
                    sess.license_message
                )),
                true,
            );
        }
    }

    match name {
        "marketdesk_status" => {
            let sess = auth.auth_session(false).await;
            let accounts = db.load_accounts().map(|v| v.len()).unwrap_or(0);
            let groups = db.load_listing_groups().map(|v| v.len()).unwrap_or(0);
            let campaigns = db.load_campaigns().map(|v| v.len()).unwrap_or(0);
            let jobs = db.load_jobs(50).map(|v| v.len()).unwrap_or(0);
            let drafts = db.load_facebook_drafts(50).map(|v| v.len()).unwrap_or(0);
            let telemetry = system_telemetry_snapshot();
            tool_text_result(
                json!({
                    "app": APP_NAME,
                    "version": APP_VERSION,
                    "licensed": sess.signed_in && sess.license_allowed,
                    "licenseMessage": sess.license_message,
                    "securityPosture": security_posture_report(),
                    "counts": {
                        "accounts": accounts,
                        "listingGroups": groups,
                        "campaigns": campaigns,
                        "recentJobs": jobs,
                        "recentDrafts": drafts
                    },
                    "telemetry": telemetry
                }),
                false,
            )
        }
        "list_accounts" => match db.load_accounts() {
            Ok(list) => tool_text_result(json!(list), false),
            Err(e) => tool_text_result(Value::String(e), true),
        },
        "list_listing_groups" => match db.load_listing_groups() {
            Ok(list) => tool_text_result(json!(list), false),
            Err(e) => tool_text_result(Value::String(e), true),
        },
        "save_listing_group" => {
            let gname = args["name"].as_str().unwrap_or("").trim();
            if gname.is_empty() {
                return tool_text_result(Value::String("Missing 'name' parameter.".into()), true);
            }
            let data = args.get("data").cloned().unwrap_or_else(|| json!({}));
            match db.save_listing_group(gname, data) {
                Ok(saved) => tool_text_result(json!({ "ok": saved, "name": gname }), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "decode_vin" => {
            let vin = args["vin"].as_str().unwrap_or("");
            match decode_vin_nhtsa(vin).await {
                Ok(spec) => tool_text_result(json!(spec), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "import_product_url" => {
            let url = args["url"].as_str().unwrap_or("");
            match import_product_from_url(url).await {
                Ok(prod) => tool_text_result(json!(prod), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "generate_ai_copy" => {
            let prompt = args["prompt"].as_str().unwrap_or("");
            let env_id = args["environmentId"].as_str();
            let provider = args["provider"].as_str();
            let model = args["model"].as_str();
            match route_ai_request(db, prompt, None, env_id, provider, model).await {
                Ok(res) => tool_text_result(json!(res), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "get_30_day_analytics" => {
            let summary = get_30_day_analytics_summary(db);
            tool_text_result(summary, false)
        }
        "list_drafts" => {
            let limit = args["limit"].as_u64().unwrap_or(25).clamp(1, 100) as usize;
            match db.load_facebook_drafts(limit) {
                Ok(drafts) => tool_text_result(json!(drafts), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "search_us_locations" => {
            let state = args["state"].as_str().unwrap_or("TX");
            let query = args["query"].as_str().unwrap_or("");
            let limit = args["limit"].as_u64().unwrap_or(15).clamp(1, 100) as usize;
            match db.search_location_cities(state, query, limit) {
                Ok(rows) => tool_text_result(json!(rows), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "list_skills" => tool_text_result(
            json!({
                "environments": load_environments(),
                "skills": load_skills()
            }),
            false,
        ),
        "get_skill" => {
            let sid = args["skillId"].as_str().unwrap_or("").trim();
            let skills = load_skills();
            match skills.into_iter().find(|s| s.id == sid) {
                Some(sk) => tool_text_result(Value::String(sk.content), false),
                None => tool_text_result(
                    Value::String(format!("Skill '{sid}' not found. Call list_skills to view IDs.")),
                    true,
                ),
            }
        }
        "plan_sharded_campaign" => {
            let req = ShardedCampaignRequest {
                campaign_name: args["campaignName"]
                    .as_str()
                    .filter(|s| !s.trim().is_empty())
                    .unwrap_or("MCP Sharded Campaign")
                    .to_string(),
                mode: args["mode"].as_str().unwrap_or("item").to_string(),
                base_title: args["baseTitle"].as_str().unwrap_or("Marketplace Item").to_string(),
                title_variants: args["titleVariants"]
                    .as_array()
                    .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
                    .unwrap_or_default(),
                price: args["price"].as_str().unwrap_or("0").to_string(),
                description: args["description"].as_str().unwrap_or("").to_string(),
                category: args["category"].as_str().unwrap_or("").to_string(),
                condition: args["condition"].as_str().unwrap_or("Like New").to_string(),
                locations: args["locations"]
                    .as_array()
                    .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
                    .unwrap_or_default(),
                images: args["images"]
                    .as_array()
                    .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
                    .unwrap_or_default(),
                total_listings: args["totalListings"].as_u64().unwrap_or(10).clamp(1, 250) as usize,
                account_ids: args["accountIds"]
                    .as_array()
                    .map(|a| a.iter().filter_map(|v| v.as_str().map(|s| s.to_string())).collect())
                    .unwrap_or_default(),
                watermark_text: args["watermarkText"].as_str().unwrap_or("").to_string(),
                service_phone: args["servicePhone"].as_str().unwrap_or("").to_string(),
                extra_fields: args.get("extraFields").cloned().unwrap_or_else(|| json!({})),
            };
            match build_sharded_campaign_plan(db, req) {
                Ok(plan) => tool_text_result(json!(plan), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "github_registry_status" => tool_text_result(json!(registry_status_summary()), false),
        "inspect_video_media" => {
            let p = args["path"].as_str().unwrap_or("");
            match inspect_video_media(p) {
                Ok(rep) => tool_text_result(json!(rep), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "inspect_audio_media" => {
            let p = args["path"].as_str().unwrap_or("");
            match inspect_audio_media(p) {
                Ok(rep) => tool_text_result(json!(rep), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "create_code_video" => {
            let proj = build_code_studio_project(&CodeStudioGenerateRequest {
                prompt: args["prompt"].as_str().unwrap_or("").into(),
                title: args["title"].as_str().unwrap_or("").into(),
                price: args["price"].as_str().unwrap_or("").into(),
                city: args["city"].as_str().unwrap_or("").into(),
                engine: args["engine"].as_str().unwrap_or("").into(),
                aspect_ratio: args["aspectRatio"].as_str().unwrap_or("").into(),
                output_kind: args["outputKind"].as_str().unwrap_or("").into(),
                template_id: args["templateId"].as_str().unwrap_or("").into(),
                accent_hex: args["accentHex"].as_str().unwrap_or("").into(),
                source_image_path: None,
            });
            tool_text_result(json!(proj), false)
        }
        "list_desktop_windows" => tool_text_result(json!(list_desktop_windows()), false),
        "capture_window_uia_map" => {
            let title_q = args["windowTitle"].as_str().map(str::trim).filter(|s| !s.is_empty());
            let target_hwnd = title_q.and_then(|q| {
                let ql = q.to_ascii_lowercase();
                list_desktop_windows()
                    .into_iter()
                    .find(|w| w.title.to_ascii_lowercase().contains(&ql))
                    .map(|w| w.hwnd)
            });
            let max_el = args["maxElements"].as_u64().unwrap_or(55).clamp(5, 120) as usize;
            match capture_window_uia_map(target_hwnd, true, max_el).await {
                Ok(map) => tool_text_result(json!(map), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "skydive_computer_use" => {
            let goal = args["goal"].as_str().unwrap_or("").trim();
            if goal.is_empty() {
                return tool_text_result(Value::String("Missing 'goal' parameter.".into()), true);
            }
            let mode = args["mode"].as_str().unwrap_or("guide");
            let max_steps = args["maxSteps"].as_u64().unwrap_or(4).clamp(1, 10) as usize;
            let report = run_skydive_autonomous_goal(db, goal, mode, max_steps).await;
            tool_text_result(json!(report), !report.ok)
        }
        "pinterest_search_visuals" => {
            let query = args["query"].as_str().unwrap_or("");
            let limit = args["limit"].as_u64().unwrap_or(8).clamp(1, 16) as usize;
            let res = search_pinterest_visuals(query, limit).await;
            tool_text_result(json!(res), !res.ok)
        }
        "live_ram_budget" => tool_text_result(json!(live_ram_budget_snapshot()), false),
        "web_search" => {
            let q = args["query"].as_str().unwrap_or("");
            let lim = args["limit"].as_u64().unwrap_or(5).clamp(1, 8) as usize;
            match web_search_duckduckgo(q, lim).await {
                Ok(r) => tool_text_result(json!(r), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "fetch_webpage" => {
            let u = args["url"].as_str().unwrap_or("");
            let max_c = args["maxChars"].as_u64().unwrap_or(4800) as usize;
            match fetch_webpage_clean(u, max_c).await {
                Ok(p) => tool_text_result(json!(p), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "studio_toolchain_status" => tool_text_result(json!(inspect_studio_toolchain()), false),
        "render_blender_scene" => {
            let prompt_s = args["prompt"].as_str().unwrap_or("3D studio centerpiece").to_string();
            let title_s = args["title"]
                .as_str()
                .map(ToString::to_string)
                .unwrap_or_else(|| prompt_s.chars().take(40).collect());
            let aspect_s = args["aspectRatio"].as_str().unwrap_or("16:9").to_string();
            let accent_s = args["accentHex"].as_str().unwrap_or("#10B981").to_string();
            match tokio::task::spawn_blocking(move || {
                render_blender_studio_still(&title_s, &prompt_s, "studio_3d", &aspect_s, &accent_s)
            })
            .await
            {
                Ok(Ok(mut out)) => {
                    // Omit huge base64 string from stdio JSON-RPC payload; return saved path & status!
                    out.preview_data_url = "[saved-to-creator-library]".into();
                    tool_text_result(json!(out), false)
                }
                Ok(Err(e)) => tool_text_result(Value::String(e), true),
                Err(e) => tool_text_result(Value::String(format!("Task error: {e}")), true),
            }
        }
        "list_creator_exports" => tool_text_result(json!(list_creator_exports()), false),
        "synthesize_studio_music" => {
            let mood = args["mood"].as_str().unwrap_or("minimal_pulse");
            let dur = args["durationSecs"].as_f64().unwrap_or(10.0) as f32;
            match synthesize_studio_music_wav(mood, dur) {
                Ok(wav_path) => {
                    let size_bytes = std::fs::metadata(&wav_path).map(|m| m.len()).unwrap_or(0);
                    tool_text_result(
                        json!({ "ok": size_bytes > 44, "mood": mood, "durationSecs": dur, "wavPath": wav_path, "sizeBytes": size_bytes }),
                        false,
                    )
                }
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "score_listing_copy" => {
            let t = args["title"].as_str().unwrap_or("");
            let d = args["description"].as_str().unwrap_or("");
            let p = args["price"].as_str().unwrap_or("0");
            tool_text_result(json!(score_listing_content(t, d, p)), false)
        }
        "spin_listing_variations" => {
            let tpl = args["template"].as_str().unwrap_or("");
            let cnt = args["count"].as_u64().unwrap_or(5).clamp(1, 20) as usize;
            tool_text_result(json!({ "variations": spin_variations(tpl, cnt) }), false)
        }
        "list_social_channels" => {
            let sanitized: Vec<_> = load_social_channels(db)
                .into_iter()
                .map(|mut ch| {
                    if !ch.proxy.trim().is_empty() {
                        ch.proxy = omniseller_core::security::mask_proxy_display(&ch.proxy);
                    }
                    ch
                })
                .collect();
            tool_text_result(json!(sanitized), false)
        }
        "list_autopilot_pipelines" => tool_text_result(json!(load_autopilot_pipelines(db)), false),
        "get_auto_inbox_status" => tool_text_result(json!(load_auto_inbox_config(db)), false),
        "list_ppc_campaigns" => {
            let camps = load_ppc_campaigns();
            let metrics = ppc_summary_metrics(&camps);
            tool_text_result(
                json!({ "campaigns": camps, "metrics": metrics }),
                false,
            )
        }
        "list_aria_tools" => tool_text_result(json!(aria_tool_catalog_live()), false),
        "openfield_catalog" => tool_text_result(json!(omniseller_services::build_openfield_catalog()), false),
        "openfield_submit_video" => {
            let prompt = args["prompt"].as_str().unwrap_or("").to_string();
            let req = omniseller_services::StudioJobRequest {
                prompt,
                mode: "video".into(),
                engine: String::new(),
                preset_id: args["presetId"].as_str().unwrap_or("push-in").into(),
                aspect_ratio: args["aspectRatio"].as_str().unwrap_or("16:9").into(),
                duration_secs: args["durationSecs"].as_u64().unwrap_or(10).clamp(2, 43_200) as u32,
                music_track_id: args["musicTrackId"].as_str().unwrap_or("").into(),
                with_sound: true,
                era_year: Some(2026),
                speed_ramp: "linear".into(),
                director_picks: std::collections::HashMap::new(),
                shots: vec![],
                focal_length_mm: Some(35),
                start_image_path: None,
                end_image_path: None,
                render_blender_hero: false,
            };
            match omniseller_services::submit_background_studio_job(req) {
                Ok(job) => tool_text_result(json!(job), false),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        "openfield_render_music" => {
            let tid = args["trackId"].as_str().unwrap_or("lofi_coffee");
            let dur = args["durationSecs"].as_f64().unwrap_or(10.0) as f32;
            match omniseller_services::render_studio_music_track(tid, dur) {
                Ok(m) => tool_text_result(
                    json!({ "trackId": m.track_id, "trackName": m.track_name, "wavPath": m.wav_path, "durationSecs": m.duration_secs }),
                    false,
                ),
                Err(e) => tool_text_result(Value::String(e), true),
            }
        }
        other => tool_text_result(Value::String(format!("Unknown tool '{other}'.")), true),
    }
}

async fn handle_request(db: &Arc<Database>, auth: &Arc<AuthService>, msg: Value) -> Option<Value> {
    let method = msg.get("method").and_then(|v| v.as_str()).unwrap_or("");
    let id = msg.get("id").cloned();

    // JSON-RPC notifications have no `id` and expect no reply.
    let req_id = match id {
        Some(v) if !v.is_null() => v,
        _ => return None,
    };

    let params = msg.get("params").cloned().unwrap_or_else(|| json!({}));

    let resp = match method {
        "initialize" => {
            let client_proto = params
                .get("protocolVersion")
                .and_then(|v| v.as_str())
                .unwrap_or("2024-11-05");
            let negotiated = if client_proto.starts_with("2025-") || client_proto == "2024-11-05" {
                client_proto
            } else {
                "2024-11-05"
            };
            jsonrpc_ok(
                req_id,
                json!({
                    "protocolVersion": negotiated,
                    "capabilities": {
                        "tools": { "listChanged": false },
                        "resources": { "subscribe": false, "listChanged": false },
                        "prompts": { "listChanged": false }
                    },
                    "serverInfo": {
                        "name": "marketdesk-mcp",
                        "version": APP_VERSION
                    },
                    "instructions": "MarketDesk MCP server controls local Facebook Marketplace templates, NHTSA VIN decoding, URL product extraction, US Census city targeting, 30-day analytics, operator skill packs, and the Free-First Multi-AI Waterfall."
                }),
            )
        }
        "ping" => jsonrpc_ok(req_id, json!({})),
        "tools/list" => jsonrpc_ok(req_id, json!({ "tools": tool_definitions() })),
        "tools/call" => {
            let tool_name = params["name"].as_str().unwrap_or("");
            let args = params.get("arguments").cloned().unwrap_or_else(|| json!({}));
            let res = handle_tool_call(db, auth, tool_name, &args).await;
            jsonrpc_ok(req_id, res)
        }
        "resources/list" => jsonrpc_ok(req_id, json!({ "resources": resource_definitions() })),
        "resources/read" => {
            let sess = auth.auth_session(false).await;
            if !sess.signed_in || !sess.license_allowed {
                return Some(jsonrpc_err(
                    req_id,
                    -32001,
                    &format!("MarketDesk license required to read resources: {}", sess.license_message),
                ));
            }
            let uri = params["uri"].as_str().unwrap_or("");
            if uri == "marketdesk://telemetry/live" {
                let text = serde_json::to_string_pretty(&system_telemetry_snapshot()).unwrap_or_default();
                jsonrpc_ok(
                    req_id,
                    json!({ "contents": [{ "uri": uri, "mimeType": "application/json", "text": text }] }),
                )
            } else if uri == "marketdesk://analytics/30d" {
                let text = serde_json::to_string_pretty(&get_30_day_analytics_summary(db)).unwrap_or_default();
                jsonrpc_ok(
                    req_id,
                    json!({ "contents": [{ "uri": uri, "mimeType": "application/json", "text": text }] }),
                )
            } else if let Some(skill_id) = uri.strip_prefix("marketdesk://skills/") {
                match load_skills().into_iter().find(|s| s.id == skill_id) {
                    Some(sk) => jsonrpc_ok(
                        req_id,
                        json!({ "contents": [{ "uri": uri, "mimeType": "text/markdown", "text": sk.content }] }),
                    ),
                    None => jsonrpc_err(req_id, -32602, &format!("Skill resource '{uri}' not found.")),
                }
            } else {
                jsonrpc_err(req_id, -32602, &format!("Unknown resource URI '{uri}'."))
            }
        }
        "prompts/list" => jsonrpc_ok(req_id, json!({ "prompts": prompt_definitions() })),
        "prompts/get" => {
            let sess = auth.auth_session(false).await;
            if !sess.signed_in || !sess.license_allowed {
                return Some(jsonrpc_err(
                    req_id,
                    -32001,
                    &format!("MarketDesk license required to read prompts: {}", sess.license_message),
                ));
            }
            let pname = params["name"].as_str().unwrap_or("");
            let topic = params.pointer("/arguments/topic").and_then(|v| v.as_str()).unwrap_or("");
            match load_environments().into_iter().find(|e| e.id == pname) {
                Some(env) => jsonrpc_ok(
                    req_id,
                    json!({
                        "description": env.description,
                        "messages": [
                            {
                                "role": "user",
                                "content": {
                                    "type": "text",
                                    "text": format!("{}\n\nTone: {}\nLanguage: {}\n\nBrief:\n{}", env.system_prompt, env.tone, env.language, topic)
                                }
                            }
                        ]
                    }),
                ),
                None => jsonrpc_err(req_id, -32602, &format!("Prompt '{pname}' not found.")),
            }
        }
        other => jsonrpc_err(req_id, -32601, &format!("Method not found: {other}")),
    };

    Some(resp)
}

#[tokio::main]
async fn main() {
    omniseller_core::integrity::apply_startup_hardening();
    let db = match Database::open_default() {
        Ok(d) => Arc::new(d),
        Err(e) => {
            eprintln!("marketdesk-mcp failed to open SQLite database: {e}");
            std::process::exit(1);
        }
    };
    let auth = Arc::new(AuthService::new());

    let stdin = io::stdin();
    let mut stdout = io::stdout();
    let mut lines = BufReader::new(stdin).lines();

    while let Ok(Some(line)) = lines.next_line().await {
        let trimmed = line.trim_start_matches('\u{feff}').trim();
        if trimmed.is_empty() {
            continue;
        }
        let parsed: Value = match serde_json::from_str(trimmed) {
            Ok(v) => v,
            Err(e) => {
                let err_resp = jsonrpc_err(Value::Null, -32700, &format!("Parse error: {e}"));
                let _ = stdout.write_all(format!("{err_resp}\n").as_bytes()).await;
                let _ = stdout.flush().await;
                continue;
            }
        };

        if let Some(reply) = handle_request(&db, &auth, parsed).await {
            if let Ok(serialized) = serde_json::to_string(&reply) {
                if stdout.write_all(format!("{serialized}\n").as_bytes()).await.is_err() {
                    break;
                }
                let _ = stdout.flush().await;
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[tokio::test]
    async fn handles_initialize_tools_list_and_status_call() {
        let dir = std::env::temp_dir().join(format!("md_mcp_test_{}", std::process::id()));
        let db = Arc::new(Database::open_at(&dir, &dir.join("test.db")).unwrap());
        let auth = Arc::new(AuthService::with_data_dir(dir.clone()));

        let init = handle_request(
            &db,
            &auth,
            json!({
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": { "protocolVersion": "2024-11-05" }
            }),
        )
        .await
        .unwrap();
        assert_eq!(init["result"]["serverInfo"]["name"], "marketdesk-mcp");
        assert_eq!(init["result"]["protocolVersion"], "2024-11-05");

        let tools = handle_request(
            &db,
            &auth,
            json!({ "jsonrpc": "2.0", "id": 2, "method": "tools/list", "params": {} }),
        )
        .await
        .unwrap();
        let arr = tools["result"]["tools"].as_array().unwrap();
        assert_eq!(arr.len(), 38);

        let status = handle_request(
            &db,
            &auth,
            json!({
                "jsonrpc": "2.0",
                "id": 3,
                "method": "tools/call",
                "params": { "name": "marketdesk_status", "arguments": {} }
            }),
        )
        .await
        .unwrap();
        assert_eq!(status["result"]["isError"], false);
        let text = status["result"]["content"][0]["text"].as_str().unwrap();
        assert!(text.contains("MarketDesk"));

        // Operational tools must fail-closed when unlicensed
        let gated = handle_request(
            &db,
            &auth,
            json!({
                "jsonrpc": "2.0",
                "id": 4,
                "method": "tools/call",
                "params": { "name": "list_accounts", "arguments": {} }
            }),
        )
        .await
        .unwrap();
        assert_eq!(gated["result"]["isError"], true);
        assert!(gated["result"]["content"][0]["text"]
            .as_str()
            .unwrap()
            .contains("license required"));

        let _ = std::fs::remove_dir_all(&dir);
    }
}
