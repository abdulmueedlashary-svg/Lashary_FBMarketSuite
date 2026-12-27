use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::{Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use serde_json::{json, Value};

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::db::Database;

use crate::ai_engine::{generate_ai_multimodal, AiModelInfo};

const PROVIDER_COOLDOWN: Duration = Duration::from_secs(60);
pub const DEFAULT_OPENROUTER_FREE_MODEL: &str = "openrouter/free";
pub const DEFAULT_GITHUB_MODEL: &str = "openai/gpt-4o-mini";
pub const DEFAULT_CLOUDFLARE_MODEL: &str = "@cf/meta/llama-3.3-70b-instruct-fp8-fast";
pub const DEFAULT_CUSTOM_AI_BASE_URL: &str = "https://api.openai.com/v1";

static PROVIDER_COOLDOWNS: OnceLock<Mutex<HashMap<String, Instant>>> = OnceLock::new();

fn cooldown_map() -> &'static Mutex<HashMap<String, Instant>> {
    PROVIDER_COOLDOWNS.get_or_init(|| Mutex::new(HashMap::new()))
}

fn mark_provider_cooldown(key: &str) {
    if let Ok(mut guard) = cooldown_map().lock() {
        guard.insert(key.to_string(), Instant::now() + PROVIDER_COOLDOWN);
    }
}

fn is_provider_in_cooldown(key: &str) -> bool {
    if let Ok(mut guard) = cooldown_map().lock() {
        if let Some(until) = guard.get(key).copied() {
            if Instant::now() < until {
                return true;
            }
            guard.remove(key);
        }
    }
    false
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AiEnvironment {
    pub id: String,
    pub name: String,
    pub description: String,
    pub system_prompt: String,
    pub tone: String,
    pub language: String,
    pub forbidden_words: Vec<String>,
    pub skill_ids: Vec<String>,
    pub pinned_provider: String,
    pub pinned_model: String,
    pub is_default: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SkillPack {
    pub id: String,
    pub name: String,
    pub description: String,
    pub category: String,
    pub content: String,
    pub builtin: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProviderAttempt {
    pub provider: String,
    pub model: String,
    pub tier: String,
    pub ok: bool,
    pub latency_ms: u64,
    pub error: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RoutedAiResponse {
    pub ok: bool,
    pub text: String,
    pub used_provider: String,
    pub used_model: String,
    #[serde(default)]
    pub used_effort: String,
    #[serde(default)]
    pub thinking_summary: Option<String>,
    pub tier: String,
    pub environment_id: String,
    pub latency_ms: u64,
    pub attempts: Vec<ProviderAttempt>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GithubDeviceStartResponse {
    pub device_code: String,
    pub user_code: String,
    pub verification_uri: String,
    pub expires_in: u64,
    pub interval: u64,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct GithubDevicePollResponse {
    pub status: String,
    pub message: String,
    pub connected: bool,
}

#[derive(Debug, Clone)]
pub struct AiRouterSettings {
    pub routing_policy: String, // "free_only" | "free_then_paid" | "pinned"
    pub pinned_provider: String,
    pub pinned_model: String,
    pub active_environment_id: String,
    pub openrouter_api_key: String,
    pub openrouter_free_model: String,
    pub openrouter_paid_model: String,
    pub github_oauth_client_id: String,
    pub github_models_token: String,
    pub github_models_model: String,
    pub cloudflare_account_id: String,
    pub cloudflare_api_token: String,
    pub cloudflare_model: String,
    pub gemini_api_key: String,
    pub gemini_model: String,
    pub custom_ai_base_url: String,
    pub custom_ai_api_key: String,
    pub custom_ai_model: String,
    pub local_cli_enabled: bool,
    pub local_cli_tool: String,
}

impl AiRouterSettings {
    pub fn from_db(db: &Database) -> Result<Self, String> {
        let map = db.load_settings();
        let get = |k: &str| {
            map.get(k)
                .map(|v| match v {
                    Value::String(s) => s.trim().to_string(),
                    Value::Bool(b) => b.to_string(),
                    Value::Number(n) => n.to_string(),
                    _ => String::new(),
                })
                .unwrap_or_default()
        };
        let policy = get("ai_routing_policy");
        let routing_policy = match policy.as_str() {
            "free_only" | "free_then_paid" | "pinned" => policy,
            _ => "free_then_paid".to_string(),
        };
        let openrouter_free_model = {
            let v = get("openrouter_free_model");
            if v.is_empty() {
                DEFAULT_OPENROUTER_FREE_MODEL.to_string()
            } else {
                v
            }
        };
        let github_models_model = {
            let v = get("github_models_model");
            if v.is_empty() {
                DEFAULT_GITHUB_MODEL.to_string()
            } else {
                v
            }
        };
        let cloudflare_model = {
            let v = get("cloudflare_model");
            if v.is_empty() {
                DEFAULT_CLOUDFLARE_MODEL.to_string()
            } else {
                v
            }
        };
        let custom_ai_base_url = {
            let v = get("custom_ai_base_url");
            if v.is_empty() {
                DEFAULT_CUSTOM_AI_BASE_URL.to_string()
            } else {
                v
            }
        };
        let custom_ai_api_key = {
            let v = get("custom_ai_api_key");
            if !v.is_empty() {
                v
            } else {
                get("openai_api_key")
            }
        };
        let custom_ai_model = {
            let v = get("custom_ai_model");
            if !v.is_empty() {
                v
            } else {
                let fallback = get("openai_model");
                if fallback.is_empty() {
                    "gpt-4o-mini".to_string()
                } else {
                    fallback
                }
            }
        };
        let gemini_api_key = {
            let v = get("gemini_api_key");
            if !v.is_empty() {
                v
            } else {
                get("ai_api_key")
            }
        };
        let gemini_model = {
            let v = get("gemini_model");
            if !v.is_empty() {
                v
            } else {
                get("ai_model")
            }
        };
        let local_cli_enabled = {
            let raw = get("local_cli_enabled").to_ascii_lowercase();
            if raw.is_empty() {
                true
            } else {
                matches!(raw.as_str(), "true" | "1" | "yes")
            }
        };
        let local_cli_tool = {
            let active = get("cli_active_engine").to_ascii_lowercase();
            let legacy = get("local_cli_tool").to_ascii_lowercase();
            if !active.is_empty() {
                active
            } else if !legacy.is_empty() {
                legacy
            } else {
                "opencode".to_string()
            }
        };

        Ok(Self {
            routing_policy,
            pinned_provider: get("ai_pinned_provider"),
            pinned_model: get("ai_pinned_model"),
            active_environment_id: get("ai_active_environment"),
            openrouter_api_key: get("openrouter_api_key"),
            openrouter_free_model,
            openrouter_paid_model: get("openrouter_paid_model"),
            github_oauth_client_id: get("github_oauth_client_id"),
            github_models_token: get("github_models_token"),
            github_models_model,
            cloudflare_account_id: get("cloudflare_account_id"),
            cloudflare_api_token: get("cloudflare_api_token"),
            cloudflare_model,
            gemini_api_key,
            gemini_model,
            custom_ai_base_url,
            custom_ai_api_key,
            custom_ai_model,
            local_cli_enabled,
            local_cli_tool,
        })
    }
}

fn environments_file_at(base_dir: &Path) -> PathBuf {
    base_dir.join("ai_environments.json")
}

fn skills_dir_at(base_dir: &Path) -> PathBuf {
    base_dir.join("skills")
}

pub fn default_environments() -> Vec<AiEnvironment> {
    vec![
        AiEnvironment {
            id: "marketplace-closer".into(),
            name: "Marketplace Closer".into(),
            description: "High-converting local Facebook Marketplace listings and fast buyer-ready replies.".into(),
            system_prompt: "You write crisp, natural Facebook Marketplace listings and buyer replies for local sellers. Keep titles scannable, state condition and pickup clarity upfront, never use clickbait ALL-CAPS or spam emojis, and focus on trust and fast local closing.".into(),
            tone: "Direct, trustworthy, local seller".into(),
            language: "English".into(),
            forbidden_words: vec!["guaranteed".into(), "100% free".into(), "click link".into()],
            skill_ids: vec!["marketplace-copywriter".into(), "facebook-policy-shield".into()],
            pinned_provider: String::new(),
            pinned_model: String::new(),
            is_default: true,
        },
        AiEnvironment {
            id: "car-dealership-pro".into(),
            name: "Car Dealership Pro".into(),
            description: "VIN-verified vehicle descriptions with clean title, mileage, and test-drive CTA.".into(),
            system_prompt: "You are an automotive inventory copywriter for Facebook Marketplace Vehicles. Highlight year, make, model, trim, mileage, transmission, fuel economy, title status, and inspection readiness clearly. Close with a short call/message CTA to schedule a test drive.".into(),
            tone: "Transparent dealership specialist".into(),
            language: "English".into(),
            forbidden_words: vec!["no credit check guaranteed".into(), "zero down everyone approved".into()],
            skill_ids: vec!["vehicle-dealership-closer".into(), "facebook-policy-shield".into()],
            pinned_provider: String::new(),
            pinned_model: String::new(),
            is_default: false,
        },
        AiEnvironment {
            id: "ppc-call-qualifier".into(),
            name: "Pay-Per-Call Qualifier".into(),
            description: "Local service posts and Messenger qualification scripts engineered for inbound calls.".into(),
            system_prompt: "You craft local service ads and Messenger replies for Pay-Per-Call lead generation (roofing, towing, plumbing, auto glass, HVAC, moving). Keep messages concise, verify zip code and urgency, and transition smoothly to a phone call.".into(),
            tone: "Helpful local dispatcher".into(),
            language: "English".into(),
            forbidden_words: vec!["cash app".into(), "wire transfer".into()],
            skill_ids: vec!["ppc-call-qualifier".into(), "facebook-policy-shield".into()],
            pinned_provider: String::new(),
            pinned_model: String::new(),
            is_default: false,
        },
        AiEnvironment {
            id: "real-estate-leasing".into(),
            name: "Real Estate & Rentals".into(),
            description: "Fair-housing-compliant property listings for rentals and sales with tour scheduling.".into(),
            system_prompt: "You write compliant Facebook Marketplace property listings for apartments, homes, and rooms. Lead with bedrooms, bathrooms, square footage, parking, laundry, pet policy, and neighborhood convenience. Strictly follow fair housing guidelines.".into(),
            tone: "Professional leasing coordinator".into(),
            language: "English".into(),
            forbidden_words: vec!["no kids".into(), "singles only".into(), "wire deposit".into()],
            skill_ids: vec!["marketplace-copywriter".into(), "facebook-policy-shield".into()],
            pinned_provider: String::new(),
            pinned_model: String::new(),
            is_default: false,
        },
    ]
}

pub fn builtin_skills() -> Vec<SkillPack> {
    vec![
        SkillPack {
            id: "marketplace-copywriter".into(),
            name: "Marketplace Copywriter".into(),
            description: "Converts rough product notes into unique, non-duplicate FB Marketplace titles and descriptions.".into(),
            category: "Listings".into(),
            content: "# Marketplace Copywriter Skill\n- Lead title with Brand + Core Item + Standout Spec (max 75 chars).\n- Generate genuinely distinct title variations (swap structure, angle, and benefit — never just append numbers).\n- Keep description structured in 3 compact blocks: Condition/Highlights, Dimensions/Specs, Pickup/Delivery options.\n- Avoid repetitive punctuation, excessive emojis, and external URLs.".into(),
            builtin: true,
        },
        SkillPack {
            id: "vehicle-dealership-closer".into(),
            name: "Vehicle Dealership Closer".into(),
            description: "Structures automotive listings from NHTSA VIN specs for maximum Marketplace search rank.".into(),
            category: "Vehicles".into(),
            content: "# Vehicle Dealership Closer Skill\n- Title format: `[Year] [Make] [Model] [Trim] — [BodyStyle] ([Mileage] mi)`.\n- Explicitly list Engine, Transmission, Drivetrain, Title Status, Exterior/Interior colors.\n- Emphasize maintenance history, clean inspection, and financing/trade-in availability without prohibited financial claims.\n- End with: Message with your preferred time for a quick walkaround or test drive.".into(),
            builtin: true,
        },
        SkillPack {
            id: "ppc-call-qualifier".into(),
            name: "Pay-Per-Call Qualifier".into(),
            description: "Qualifies Messenger leads in 2 messages and routes high-intent callers to your tracking number.".into(),
            category: "Leads & PPC".into(),
            content: "# Pay-Per-Call Qualifier Skill\n- Reply within 2–3 short sentences; sound like a real local coordinator, never a bot.\n- Confirm service availability in the buyer's zip code and ask one clarifying question (timing or scope).\n- Present the direct dispatch phone number naturally for immediate estimate/booking.".into(),
            builtin: true,
        },
        SkillPack {
            id: "group-engagement-humanizer".into(),
            name: "Group Engagement Humanizer".into(),
            description: "Spins Facebook Group posts and bumps so each community receives fresh, native-sounding copy.".into(),
            category: "Groups".into(),
            content: "# Group Engagement Humanizer Skill\n- Adapt opening hook to feel conversational and local to community buy/sell groups.\n- Vary sentence cadence and opening phrases across every post so Facebook anti-spam filters treat each post as organic.\n- Keep bumps short, polite, and informative (e.g. price drop note or pickup availability update).".into(),
            builtin: true,
        },
        SkillPack {
            id: "facebook-policy-shield".into(),
            name: "Facebook Policy Shield".into(),
            description: "Sanitizes copy against Commerce Policy flags (prohibited medical, weapons, counterfeit, or scam triggers).".into(),
            category: "Compliance".into(),
            content: "# Facebook Policy Shield Skill\n- Strip counterfeit brand claims, medical/cure promises, weapons/tobacco/adult terms, and 'guaranteed approval' financial claims.\n- Replace ALL-CAPS shouting and spam symbol walls with clean natural casing.\n- Keep phone numbers formatted cleanly when needed for local services, avoiding off-platform payment demand language.".into(),
            builtin: true,
        },
    ]
}

fn atomic_write_text(path: &Path, content: &str) -> Result<(), String> {
    if let Some(parent) = path.parent() {
        fs::create_dir_all(parent).map_err(|e| format!("Failed creating dir: {e}"))?;
    }
    let tmp = path.with_extension("tmp");
    fs::write(&tmp, content).map_err(|e| format!("Write error: {e}"))?;
    if path.exists() {
        let _ = fs::remove_file(path);
    }
    fs::rename(&tmp, path).map_err(|e| format!("Rename error: {e}"))?;
    Ok(())
}

pub fn load_environments() -> Vec<AiEnvironment> {
    load_environments_at(&user_data_dir())
}

pub fn load_environments_at(base_dir: &Path) -> Vec<AiEnvironment> {
    let path = environments_file_at(base_dir);
    if let Ok(raw) = fs::read_to_string(&path) {
        if let Ok(list) = serde_json::from_str::<Vec<AiEnvironment>>(&raw) {
            if !list.is_empty() {
                return list;
            }
        }
    }
    let defaults = default_environments();
    if let Ok(json_str) = serde_json::to_string_pretty(&defaults) {
        let _ = atomic_write_text(&path, &json_str);
    }
    defaults
}

pub fn save_environment(env: AiEnvironment) -> Result<Vec<AiEnvironment>, String> {
    save_environment_at(&user_data_dir(), env)
}

pub fn save_environment_at(base_dir: &Path, mut env: AiEnvironment) -> Result<Vec<AiEnvironment>, String> {
    let clean_id = sanitize_slug(&env.id, &env.name);
    if clean_id.is_empty() {
        return Err("Environment name is required.".into());
    }
    env.id = clean_id;
    let mut list = load_environments_at(base_dir);
    if env.is_default {
        for item in &mut list {
            item.is_default = false;
        }
    }
    if let Some(pos) = list.iter().position(|x| x.id == env.id) {
        list[pos] = env;
    } else {
        list.push(env);
    }
    let json_str = serde_json::to_string_pretty(&list).map_err(|e| e.to_string())?;
    atomic_write_text(&environments_file_at(base_dir), &json_str)?;
    Ok(list)
}

pub fn delete_environment(env_id: &str) -> Result<Vec<AiEnvironment>, String> {
    delete_environment_at(&user_data_dir(), env_id)
}

pub fn delete_environment_at(base_dir: &Path, env_id: &str) -> Result<Vec<AiEnvironment>, String> {
    let mut list = load_environments_at(base_dir);
    list.retain(|x| x.id != env_id);
    if list.is_empty() {
        list = default_environments();
    }
    let json_str = serde_json::to_string_pretty(&list).map_err(|e| e.to_string())?;
    atomic_write_text(&environments_file_at(base_dir), &json_str)?;
    Ok(list)
}

fn sanitize_slug(id: &str, fallback_name: &str) -> String {
    let source = if id.trim().is_empty() { fallback_name } else { id };
    let mut out = String::new();
    let mut last_dash = false;
    for ch in source.trim().to_ascii_lowercase().chars() {
        if ch.is_ascii_alphanumeric() {
            out.push(ch);
            last_dash = false;
        } else if !last_dash && !out.is_empty() {
            out.push('-');
            last_dash = true;
        }
    }
    out.trim_matches('-').to_string()
}

pub fn load_skills() -> Vec<SkillPack> {
    load_skills_at(&user_data_dir())
}

pub fn load_skills_at(base_dir: &Path) -> Vec<SkillPack> {
    let dir = skills_dir_at(base_dir);
    let _ = fs::create_dir_all(&dir);

    let builtins = builtin_skills();
    let mut by_id: HashMap<String, SkillPack> = HashMap::new();

    for skill in builtins {
        let md_path = dir.join(format!("{}.md", skill.id));
        if !md_path.exists() {
            let _ = atomic_write_text(&md_path, &skill.content);
        } else if let Ok(custom_md) = fs::read_to_string(&md_path) {
            let mut updated = skill.clone();
            updated.content = custom_md;
            by_id.insert(updated.id.clone(), updated);
            continue;
        }
        by_id.insert(skill.id.clone(), skill);
    }

    if let Ok(entries) = fs::read_dir(&dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().and_then(|e| e.to_str()) != Some("md") {
                continue;
            }
            let Some(stem) = path.file_stem().and_then(|s| s.to_str()) else {
                continue;
            };
            if by_id.contains_key(stem) {
                continue;
            }
            if let Ok(content) = fs::read_to_string(&path) {
                let first_heading = content
                    .lines()
                    .find(|l| l.trim_start().starts_with('#'))
                    .map(|l| l.trim_start_matches('#').trim().to_string())
                    .filter(|s| !s.is_empty())
                    .unwrap_or_else(|| stem.replace('-', " "));
                by_id.insert(
                    stem.to_string(),
                    SkillPack {
                        id: stem.to_string(),
                        name: first_heading,
                        description: "Custom workspace AI skill pack.".into(),
                        category: "Custom".into(),
                        content,
                        builtin: false,
                    },
                );
            }
        }
    }

    let mut list: Vec<SkillPack> = by_id.into_values().collect();
    list.sort_by(|a, b| b.builtin.cmp(&a.builtin).then(a.name.cmp(&b.name)));
    list
}

pub fn save_skill(id: &str, name: &str, content: &str) -> Result<Vec<SkillPack>, String> {
    save_skill_at(&user_data_dir(), id, name, content)
}

pub fn save_skill_at(
    base_dir: &Path,
    id: &str,
    name: &str,
    content: &str,
) -> Result<Vec<SkillPack>, String> {
    let slug = sanitize_slug(id, name);
    if slug.is_empty() {
        return Err("Skill name or ID is required.".into());
    }
    if content.trim().is_empty() {
        return Err("Skill markdown content cannot be empty.".into());
    }
    let path = skills_dir_at(base_dir).join(format!("{slug}.md"));
    atomic_write_text(&path, content)?;
    Ok(load_skills_at(base_dir))
}

pub fn compose_environment_system_prompt(
    base_dir: &Path,
    env_id: &str,
    caller_system_prompt: Option<&str>,
) -> (String, Option<AiEnvironment>) {
    let envs = load_environments_at(base_dir);
    let selected = if !env_id.trim().is_empty() {
        envs.iter().find(|e| e.id == env_id).cloned()
    } else {
        envs.iter().find(|e| e.is_default).cloned()
    };

    let mut parts: Vec<String> = Vec::new();
    if let Some(ref env) = selected {
        if !env.system_prompt.trim().is_empty() {
            parts.push(env.system_prompt.trim().to_string());
        }
        if !env.tone.trim().is_empty() || !env.language.trim().is_empty() {
            parts.push(format!(
                "Tone: {}. Output language: {}.",
                if env.tone.trim().is_empty() { "Natural" } else { env.tone.trim() },
                if env.language.trim().is_empty() { "English" } else { env.language.trim() }
            ));
        }
        if !env.forbidden_words.is_empty() {
            parts.push(format!(
                "Never use these prohibited words/phrases: {}.",
                env.forbidden_words.join(", ")
            ));
        }
        if !env.skill_ids.is_empty() {
            let skills = load_skills_at(base_dir);
            for sid in &env.skill_ids {
                if let Some(sk) = skills.iter().find(|s| &s.id == sid) {
                    parts.push(sk.content.trim().to_string());
                }
            }
        }
    }
    if let Some(extra) = caller_system_prompt {
        if !extra.trim().is_empty() {
            parts.push(extra.trim().to_string());
        }
    }
    (parts.join("\n\n"), selected)
}

#[derive(Debug, Clone, PartialEq, Eq)]
pub struct CandidateRoute {
    pub provider: String,
    pub model: String,
    pub tier: String, // "free" | "paid" | "local"
}

pub fn build_waterfall_candidates(
    cfg: &AiRouterSettings,
    override_provider: Option<&str>,
    override_model: Option<&str>,
    env: Option<&AiEnvironment>,
) -> Vec<CandidateRoute> {
    let mut list: Vec<CandidateRoute> = Vec::new();

    let push_unique = |vec: &mut Vec<CandidateRoute>, provider: &str, model: &str, tier: &str| {
        if provider.is_empty() || model.is_empty() {
            return;
        }
        if !vec.iter().any(|c| c.provider == provider && c.model == model) {
            vec.push(CandidateRoute {
                provider: provider.to_string(),
                model: model.to_string(),
                tier: tier.to_string(),
            });
        }
    };

    // 1. Explicit call override or pinned environment/global preference first
    let explicit_prov = override_provider
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .or_else(|| {
            if cfg.routing_policy == "pinned" && !cfg.pinned_provider.is_empty() {
                Some(cfg.pinned_provider.as_str())
            } else {
                env.map(|e| e.pinned_provider.as_str()).filter(|s| !s.is_empty())
            }
        });
    if let Some(prov) = explicit_prov {
        let chosen_model = override_model
            .map(str::trim)
            .filter(|s| !s.is_empty())
            .map(str::to_string)
            .or_else(|| {
                if cfg.routing_policy == "pinned" && !cfg.pinned_model.is_empty() {
                    Some(cfg.pinned_model.clone())
                } else {
                    env.map(|e| e.pinned_model.clone()).filter(|s| !s.is_empty())
                }
            })
            .unwrap_or_else(|| default_model_for_provider(cfg, prov));
        let tier = if prov == "local_cli" {
            "local"
        } else if prov == "openai_compat" {
            "paid"
        } else {
            "free"
        };
        push_unique(&mut list, prov, &chosen_model, tier);
        if cfg.routing_policy == "pinned" {
            return list;
        }
    }

    // 2. Free-First Tier (installed silent CLI default first, then zero-cost cloud APIs)
    if cfg.local_cli_enabled && crate::cli_hub::resolve_cli_binary(&cfg.local_cli_tool).is_some() {
        push_unique(&mut list, "local_cli", &cfg.local_cli_tool, "free");
    }
    if !cfg.openrouter_api_key.is_empty() {
        push_unique(&mut list, "openrouter", &cfg.openrouter_free_model, "free");
    }
    if !cfg.github_models_token.is_empty() {
        push_unique(&mut list, "github_models", &cfg.github_models_model, "free");
    }
    if !cfg.cloudflare_account_id.is_empty() && !cfg.cloudflare_api_token.is_empty() {
        push_unique(&mut list, "cloudflare", &cfg.cloudflare_model, "free");
    }
    if !cfg.gemini_api_key.is_empty() {
        let gm = if cfg.gemini_model.is_empty() {
            "gemini-flash-latest"
        } else {
            cfg.gemini_model.as_str()
        };
        push_unique(&mut list, "gemini", gm, "free");
    }

    // 3. Paid Safety Net (only if user enabled free_then_paid)
    if cfg.routing_policy != "free_only" {
        if !cfg.openrouter_api_key.is_empty() && !cfg.openrouter_paid_model.is_empty() {
            push_unique(&mut list, "openrouter", &cfg.openrouter_paid_model, "paid");
        }
        let is_local_compat = cfg.custom_ai_base_url.contains("localhost")
            || cfg.custom_ai_base_url.contains("127.0.0.1");
        if !cfg.custom_ai_api_key.is_empty() || is_local_compat {
            push_unique(
                &mut list,
                "openai_compat",
                &cfg.custom_ai_model,
                if is_local_compat { "local" } else { "paid" },
            );
        }
    }

    list
}

fn default_model_for_provider(cfg: &AiRouterSettings, provider: &str) -> String {
    match provider {
        "openrouter" => cfg.openrouter_free_model.clone(),
        "github_models" => cfg.github_models_model.clone(),
        "cloudflare" => cfg.cloudflare_model.clone(),
        "gemini" => {
            if cfg.gemini_model.is_empty() {
                "gemini-flash-latest".into()
            } else {
                cfg.gemini_model.clone()
            }
        }
        "openai_compat" => cfg.custom_ai_model.clone(),
        "local_cli" => cfg.local_cli_tool.clone(),
        _ => "openrouter/free".into(),
    }
}

fn is_rate_or_quota_error(err: &str) -> bool {
    let lower = err.to_ascii_lowercase();
    lower.contains("429")
        || lower.contains("rate limit")
        || lower.contains("quota")
        || lower.contains("503")
        || lower.contains("402")
        || lower.contains("credit")
        || lower.contains("overloaded")
}

async fn call_openai_compatible_http(
    endpoint: &str,
    api_key: &str,
    model: &str,
    system_prompt: &str,
    user_prompt: &str,
    extra_headers: &[(&str, &str)],
) -> Result<String, String> {
    let client = shared_http_client();
    let mut messages = Vec::new();
    if !system_prompt.trim().is_empty() {
        messages.push(json!({ "role": "system", "content": system_prompt.trim() }));
    }
    messages.push(json!({ "role": "user", "content": user_prompt.trim() }));

    let mut req = client
        .post(endpoint)
        .timeout(Duration::from_secs(35))
        .header("Content-Type", "application/json");
    if !api_key.trim().is_empty() {
        req = req.header("Authorization", format!("Bearer {}", api_key.trim()));
    }
    for (k, v) in extra_headers {
        req = req.header(*k, *v);
    }

    let body = json!({
        "model": model,
        "messages": messages,
        "temperature": 0.65,
        "max_tokens": 1400
    });

    let resp = req
        .json(&body)
        .send()
        .await
        .map_err(|e| format!("Network error: {e}"))?;
    let status = resp.status();
    let text = resp.text().await.unwrap_or_default();
    if !status.is_success() {
        let snippet: String = text.chars().take(260).collect();
        return Err(format!("HTTP {}: {}", status.as_u16(), snippet));
    }

    let val: Value = serde_json::from_str(&text)
        .map_err(|e| format!("Invalid JSON response: {e}"))?;
    let content = val
        .pointer("/choices/0/message/content")
        .and_then(|v| v.as_str())
        .or_else(|| val.pointer("/result/response").and_then(|v| v.as_str()))
        .unwrap_or("")
        .trim()
        .to_string();
    if content.is_empty() {
        return Err("Provider returned empty completion text.".into());
    }
    Ok(content)
}

async fn execute_candidate(
    db: &Database,
    cfg: &AiRouterSettings,
    cand: &CandidateRoute,
    system_prompt: &str,
    user_prompt: &str,
    override_model: Option<&str>,
    override_effort: Option<&str>,
) -> Result<(String, String, String, Option<String>), String> {
    match cand.provider.as_str() {
        "openrouter" => {
            if cfg.openrouter_api_key.is_empty() {
                return Err("OpenRouter API key not configured.".into());
            }
            let text = call_openai_compatible_http(
                "https://openrouter.ai/api/v1/chat/completions",
                &cfg.openrouter_api_key,
                &cand.model,
                system_prompt,
                user_prompt,
                &[
                    ("HTTP-Referer", "https://marketdesk.lashary.app"),
                    ("X-Title", "MarketDesk"),
                ],
            )
            .await?;
            let (clean, think) = crate::cli_hub::normalize_ai_output(&text);
            Ok((clean, cand.model.clone(), "auto".into(), think))
        }
        "github_models" => {
            if cfg.github_models_token.is_empty() {
                return Err("GitHub Models token not connected.".into());
            }
            let text = call_openai_compatible_http(
                "https://models.github.ai/inference/chat/completions",
                &cfg.github_models_token,
                &cand.model,
                system_prompt,
                user_prompt,
                &[
                    ("Accept", "application/vnd.github+json"),
                    ("X-GitHub-Api-Version", "2022-11-28"),
                ],
            )
            .await?;
            let (clean, think) = crate::cli_hub::normalize_ai_output(&text);
            Ok((clean, cand.model.clone(), "auto".into(), think))
        }
        "cloudflare" => {
            if cfg.cloudflare_account_id.is_empty() || cfg.cloudflare_api_token.is_empty() {
                return Err("Cloudflare Account ID and Workers AI token are required.".into());
            }
            let acct: String = cfg
                .cloudflare_account_id
                .chars()
                .filter(|c| c.is_ascii_alphanumeric() || *c == '-' || *c == '_')
                .collect();
            let url = format!(
                "https://api.cloudflare.com/client/v4/accounts/{acct}/ai/v1/chat/completions"
            );
            let text = call_openai_compatible_http(
                &url,
                &cfg.cloudflare_api_token,
                &cand.model,
                system_prompt,
                user_prompt,
                &[],
            )
            .await?;
            let (clean, think) = crate::cli_hub::normalize_ai_output(&text);
            Ok((clean, cand.model.clone(), "auto".into(), think))
        }
        "gemini" => {
            if cfg.gemini_api_key.is_empty() {
                return Err("Gemini API key not configured.".into());
            }
            let (text, used_model, _) = generate_ai_multimodal(
                "gemini",
                &cfg.gemini_api_key,
                &cand.model,
                system_prompt,
                user_prompt,
                &[],
                false,
            )
            .await?;
            let (clean, think) = crate::cli_hub::normalize_ai_output(&text);
            Ok((clean, used_model, "auto".into(), think))
        }
        "openai_compat" => {
            let base = cfg.custom_ai_base_url.trim().trim_end_matches('/');
            if !base.starts_with("https://") && !base.starts_with("http://") {
                return Err("Custom AI Base URL must start with http:// or https://".into());
            }
            let endpoint = if base.ends_with("/chat/completions") {
                base.to_string()
            } else {
                format!("{base}/chat/completions")
            };
            let text = call_openai_compatible_http(
                &endpoint,
                &cfg.custom_ai_api_key,
                &cand.model,
                system_prompt,
                user_prompt,
                &[],
            )
            .await?;
            let (clean, think) = crate::cli_hub::normalize_ai_output(&text);
            Ok((clean, cand.model.clone(), "auto".into(), think))
        }
        "local_cli" | "opencode" | "agy" | "claude" | "codex" | "grok" => {
            let engine_id = if cand.provider == "local_cli" {
                let m = cand.model.as_str();
                if matches!(m, "opencode" | "agy" | "claude" | "codex" | "gemini" | "grok") {
                    m
                } else {
                    cfg.local_cli_tool.as_str()
                }
            } else {
                cand.provider.as_str()
            };
            let cli_model = override_model.or_else(|| {
                if cand.provider != "local_cli" && !cand.model.is_empty() && cand.model != engine_id {
                    Some(cand.model.as_str())
                } else {
                    None
                }
            });
            let res = crate::cli_hub::invoke_cli_completion(
                db,
                engine_id,
                cli_model,
                override_effort,
                system_prompt,
                user_prompt,
                None,
            )
            .await?;
            Ok((res.content, res.model_used, res.effort_used, res.thinking_summary))
        }
        other => Err(format!("Unknown AI provider '{other}'.")),
    }
}

/// Primary MarketDesk AI Router with silent built-in CLI support (OpenCode default),
/// real effort forwarding, automatic failover, and persona injection.
pub async fn route_ai_request(
    db: &Database,
    prompt: &str,
    caller_system_prompt: Option<&str>,
    environment_id: Option<&str>,
    override_provider: Option<&str>,
    override_model: Option<&str>,
) -> Result<RoutedAiResponse, String> {
    route_ai_request_with_effort(
        db,
        prompt,
        caller_system_prompt,
        environment_id,
        override_provider,
        override_model,
        None,
    )
    .await
}

pub async fn route_ai_request_with_effort(
    db: &Database,
    prompt: &str,
    caller_system_prompt: Option<&str>,
    environment_id: Option<&str>,
    override_provider: Option<&str>,
    override_model: Option<&str>,
    override_effort: Option<&str>,
) -> Result<RoutedAiResponse, String> {
    if prompt.trim().is_empty() {
        return Err("Prompt cannot be empty.".into());
    }
    let cfg = AiRouterSettings::from_db(db)?;
    let env_id_effective = environment_id
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .unwrap_or(cfg.active_environment_id.as_str());

    let (composed_sys, active_env) =
        compose_environment_system_prompt(&user_data_dir(), env_id_effective, caller_system_prompt);
    let env_id_used = active_env
        .as_ref()
        .map(|e| e.id.clone())
        .unwrap_or_else(|| "default".into());

    let candidates = build_waterfall_candidates(
        &cfg,
        override_provider,
        override_model,
        active_env.as_ref(),
    );

    if candidates.is_empty() {
        return Err(
            "Connect your free AI assistant in AI Setup to get started (no API key needed)."
                .into(),
        );
    }

    let started_total = Instant::now();
    let mut attempts: Vec<ProviderAttempt> = Vec::new();
    let mut deferred_cooled: Vec<CandidateRoute> = Vec::new();

    for cand in &candidates {
        let key = format!("{}:{}", cand.provider, cand.tier);
        if is_provider_in_cooldown(&key) {
            deferred_cooled.push(cand.clone());
            continue;
        }
        let step_start = Instant::now();
        match execute_candidate(
            db,
            &cfg,
            cand,
            &composed_sys,
            prompt,
            override_model,
            override_effort,
        )
        .await
        {
            Ok((text, actual_model, used_effort, thinking_summary)) => {
                let ms = step_start.elapsed().as_millis() as u64;
                attempts.push(ProviderAttempt {
                    provider: cand.provider.clone(),
                    model: actual_model.clone(),
                    tier: cand.tier.clone(),
                    ok: true,
                    latency_ms: ms,
                    error: String::new(),
                });
                let reported_provider = if cand.provider == "local_cli" {
                    cfg.local_cli_tool.clone()
                } else {
                    cand.provider.clone()
                };
                return Ok(RoutedAiResponse {
                    ok: true,
                    text,
                    used_provider: reported_provider,
                    used_model: actual_model,
                    used_effort,
                    thinking_summary,
                    tier: cand.tier.clone(),
                    environment_id: env_id_used,
                    latency_ms: started_total.elapsed().as_millis() as u64,
                    attempts,
                });
            }
            Err(err) => {
                if is_rate_or_quota_error(&err) {
                    mark_provider_cooldown(&key);
                }
                attempts.push(ProviderAttempt {
                    provider: cand.provider.clone(),
                    model: cand.model.clone(),
                    tier: cand.tier.clone(),
                    ok: false,
                    latency_ms: step_start.elapsed().as_millis() as u64,
                    error: err,
                });
            }
        }
    }

    // Last-chance retry of cooled providers if every other candidate failed
    for cand in deferred_cooled {
        let step_start = Instant::now();
        match execute_candidate(
            db,
            &cfg,
            &cand,
            &composed_sys,
            prompt,
            override_model,
            override_effort,
        )
        .await
        {
            Ok((text, actual_model, used_effort, thinking_summary)) => {
                let ms = step_start.elapsed().as_millis() as u64;
                attempts.push(ProviderAttempt {
                    provider: cand.provider.clone(),
                    model: actual_model.clone(),
                    tier: cand.tier.clone(),
                    ok: true,
                    latency_ms: ms,
                    error: String::new(),
                });
                let reported_provider = if cand.provider == "local_cli" {
                    cfg.local_cli_tool.clone()
                } else {
                    cand.provider.clone()
                };
                return Ok(RoutedAiResponse {
                    ok: true,
                    text,
                    used_provider: reported_provider,
                    used_model: actual_model,
                    used_effort,
                    thinking_summary,
                    tier: cand.tier,
                    environment_id: env_id_used,
                    latency_ms: started_total.elapsed().as_millis() as u64,
                    attempts,
                });
            }
            Err(err) => {
                attempts.push(ProviderAttempt {
                    provider: cand.provider,
                    model: cand.model,
                    tier: cand.tier,
                    ok: false,
                    latency_ms: step_start.elapsed().as_millis() as u64,
                    error: err,
                });
            }
        }
    }

    let summary = attempts
        .iter()
        .map(|a| format!("{} ({}): {}", a.provider, a.model, a.error))
        .collect::<Vec<_>>()
        .join(" | ");
    Err(format!("All AI waterfall providers failed: {summary}"))
}

/// Starts GitHub OAuth Device Flow (`POST https://github.com/login/device/code`)
/// so users can click "Continue with GitHub" and unlock GitHub Models (`models:read`).
pub async fn start_github_device_login(client_id: &str) -> Result<GithubDeviceStartResponse, String> {
    let cid = client_id.trim();
    if cid.is_empty() {
        return Err(
            "Enter your GitHub OAuth App Client ID first (enable Device Flow in GitHub Developer Settings), or paste a GitHub Personal Access Token with 'models:read' permission directly below."
                .into(),
        );
    }
    let client = shared_http_client();
    let resp = client
        .post("https://github.com/login/device/code")
        .timeout(Duration::from_secs(15))
        .header("Accept", "application/json")
        .form(&[("client_id", cid), ("scope", "read:user")])
        .send()
        .await
        .map_err(|e| format!("GitHub Device Flow request failed: {e}"))?;

    let status = resp.status();
    let body: Value = resp
        .json()
        .await
        .map_err(|e| format!("Invalid GitHub response: {e}"))?;
    if !status.is_success() || body.get("error").is_some() {
        let msg = body
            .get("error_description")
            .or_else(|| body.get("error"))
            .and_then(|v| v.as_str())
            .unwrap_or("GitHub rejected device authorization request.");
        return Err(msg.to_string());
    }

    Ok(GithubDeviceStartResponse {
        device_code: body["device_code"].as_str().unwrap_or("").to_string(),
        user_code: body["user_code"].as_str().unwrap_or("").to_string(),
        verification_uri: body["verification_uri"]
            .as_str()
            .unwrap_or("https://github.com/login/device")
            .to_string(),
        expires_in: body["expires_in"].as_u64().unwrap_or(900),
        interval: body["interval"].as_u64().unwrap_or(5).max(5),
    })
}

/// Polls GitHub OAuth Device Flow token endpoint and persists encrypted `github_models_token` upon authorization.
pub async fn poll_github_device_login(
    db: &Database,
    client_id: &str,
    device_code: &str,
) -> Result<GithubDevicePollResponse, String> {
    let cid = client_id.trim();
    let dcode = device_code.trim();
    if cid.is_empty() || dcode.is_empty() {
        return Err("Missing GitHub Client ID or device code.".into());
    }
    let client = shared_http_client();
    let resp = client
        .post("https://github.com/login/oauth/access_token")
        .timeout(Duration::from_secs(15))
        .header("Accept", "application/json")
        .form(&[
            ("client_id", cid),
            ("device_code", dcode),
            ("grant_type", "urn:ietf:params:oauth:grant-type:device_code"),
        ])
        .send()
        .await
        .map_err(|e| format!("GitHub token poll failed: {e}"))?;

    let body: Value = resp
        .json()
        .await
        .map_err(|e| format!("Invalid GitHub token response: {e}"))?;

    if let Some(token) = body.get("access_token").and_then(|v| v.as_str()) {
        if !token.trim().is_empty() {
            let patch = json!({
                "github_models_token": token.trim(),
                "github_oauth_client_id": cid,
            });
            db.save_settings(patch)?;
            return Ok(GithubDevicePollResponse {
                status: "authorized".into(),
                message: "Connected to GitHub Models! Token encrypted with Windows DPAPI.".into(),
                connected: true,
            });
        }
    }

    let err = body.get("error").and_then(|v| v.as_str()).unwrap_or("pending");
    match err {
        "authorization_pending" | "slow_down" => Ok(GithubDevicePollResponse {
            status: "pending".into(),
            message: "Waiting for you to confirm the code on github.com/login/device...".into(),
            connected: false,
        }),
        "expired_token" => Ok(GithubDevicePollResponse {
            status: "expired".into(),
            message: "Device code expired. Click 'Continue with GitHub' to start a fresh code.".into(),
            connected: false,
        }),
        "access_denied" => Ok(GithubDevicePollResponse {
            status: "denied".into(),
            message: "GitHub sign-in was cancelled.".into(),
            connected: false,
        }),
        other => Ok(GithubDevicePollResponse {
            status: "error".into(),
            message: body
                .get("error_description")
                .and_then(|v| v.as_str())
                .unwrap_or(other)
                .to_string(),
            connected: false,
        }),
    }
}

/// Discovers live OpenRouter free & popular models (with resilient curated fallback).
pub async fn fetch_openrouter_models(api_key: &str) -> Vec<AiModelInfo> {
    let mut curated = vec![
        AiModelInfo {
            id: "openrouter/free".into(),
            display_name: "OpenRouter Free Auto-Router".into(),
            provider: "openrouter".into(),
            tier: "Free Auto".into(),
            description: "Automatically selects a fast zero-cost model on OpenRouter.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "meta-llama/llama-3.3-70b-instruct:free".into(),
            display_name: "Llama 3.3 70B Instruct (Free)".into(),
            provider: "openrouter".into(),
            tier: "Free".into(),
            description: "Strong open-weights 70B copywriter on OpenRouter free tier.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "deepseek/deepseek-r1-0528:free".into(),
            display_name: "DeepSeek R1 (Free)".into(),
            provider: "openrouter".into(),
            tier: "Free".into(),
            description: "High-reasoning free model ideal for complex listing strategy.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "openai/gpt-4o-mini".into(),
            display_name: "GPT-4o Mini (Paid Safety Net)".into(),
            provider: "openrouter".into(),
            tier: "Paid".into(),
            description: "Low-cost paid safety-net model via OpenRouter.".into(),
            recommended: false,
            live_verified: false,
        },
    ];

    let client = shared_http_client();
    let mut req = client
        .get("https://openrouter.ai/api/v1/models")
        .timeout(Duration::from_secs(12));
    if !api_key.trim().is_empty() {
        req = req.header("Authorization", format!("Bearer {}", api_key.trim()));
    }
    if let Ok(resp) = req.send().await {
        if resp.status().is_success() {
            if let Ok(val) = resp.json::<Value>().await {
                if let Some(arr) = val.get("data").and_then(|v| v.as_array()) {
                    let mut live: Vec<AiModelInfo> = vec![curated[0].clone()];
                    live[0].live_verified = true;
                    for item in arr {
                        let id = item["id"].as_str().unwrap_or("");
                        if id.is_empty() {
                            continue;
                        }
                        let is_free = id.ends_with(":free")
                            || (item.pointer("/pricing/prompt").and_then(|v| v.as_str()) == Some("0"));
                        if !is_free {
                            continue;
                        }
                        let name = item["name"].as_str().unwrap_or(id).to_string();
                        live.push(AiModelInfo {
                            id: id.to_string(),
                            display_name: name,
                            provider: "openrouter".into(),
                            tier: "Free".into(),
                            description: "Live-verified OpenRouter zero-cost model.".into(),
                            recommended: id.contains("llama-3.3") || id.contains("qwen"),
                            live_verified: true,
                        });
                        if live.len() >= 24 {
                            break;
                        }
                    }
                    if live.len() > 1 {
                        return live;
                    }
                }
            }
        }
    }
    curated.shrink_to_fit();
    curated
}

pub fn curated_cloudflare_models() -> Vec<AiModelInfo> {
    vec![
        AiModelInfo {
            id: "@cf/meta/llama-3.3-70b-instruct-fp8-fast".into(),
            display_name: "Llama 3.3 70B FP8 Fast".into(),
            provider: "cloudflare".into(),
            tier: "10k Free Neurons/day".into(),
            description: "Flagship fast 70B instruct model on Cloudflare edge GPUs.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "@cf/meta/llama-3.1-8b-instruct".into(),
            display_name: "Llama 3.1 8B Instruct".into(),
            provider: "cloudflare".into(),
            tier: "Ultra-Low Neurons".into(),
            description: "Stretches Cloudflare's 10,000 daily free Neurons across hundreds of replies.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "@cf/deepseek-ai/deepseek-r1-distill-qwen-32b".into(),
            display_name: "DeepSeek R1 Distill Qwen 32B".into(),
            provider: "cloudflare".into(),
            tier: "Reasoning".into(),
            description: "Strong structured reasoning model hosted on Workers AI.".into(),
            recommended: false,
            live_verified: false,
        },
    ]
}

pub fn curated_github_models() -> Vec<AiModelInfo> {
    vec![
        AiModelInfo {
            id: "openai/gpt-4o-mini".into(),
            display_name: "GPT-4o Mini (GitHub Models)".into(),
            provider: "github_models".into(),
            tier: "Free GitHub Tier".into(),
            description: "Fast OpenAI model available via GitHub Models inference API.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "meta/llama-3.3-70b-instruct".into(),
            display_name: "Llama 3.3 70B Instruct (GitHub)".into(),
            provider: "github_models".into(),
            tier: "Free GitHub Tier".into(),
            description: "High-fluency copywriting model via GitHub Models.".into(),
            recommended: true,
            live_verified: false,
        },
        AiModelInfo {
            id: "openai/gpt-4.1-mini".into(),
            display_name: "GPT-4.1 Mini (GitHub Models)".into(),
            provider: "github_models".into(),
            tier: "Free GitHub Tier".into(),
            description: "Sharp instruction-following model via GitHub Models.".into(),
            recommended: false,
            live_verified: false,
        },
        AiModelInfo {
            id: "deepseek/deepseek-r1".into(),
            display_name: "DeepSeek R1 (GitHub Models)".into(),
            provider: "github_models".into(),
            tier: "Free GitHub Tier".into(),
            description: "Reasoning model via GitHub Models.".into(),
            recommended: false,
            live_verified: false,
        },
    ]
}

/// Routes a vision prompt over local image file paths, preferring OpenCode's free
/// vision model (`opencode/nemotron-3.5-super-vl-free`) with zero API key required,
/// then falling back to configured cloud vision APIs.
pub async fn route_ai_vision_files(
    db: &Database,
    system_prompt: &str,
    user_prompt: &str,
    image_paths: &[String],
) -> Result<(String, String, String), String> {
    let first_photo = image_paths.first().map(String::as_str);
    if let Some(photo) = first_photo {
        if crate::cli_hub::resolve_cli_binary("opencode").is_some() {
            if let Ok(res) = crate::cli_hub::invoke_cli_completion(
                db,
                "opencode",
                Some("opencode/nemotron-3.5-super-vl-free"),
                None,
                system_prompt,
                user_prompt,
                Some(photo),
            )
            .await
            {
                return Ok((res.content, "opencode".into(), res.model_used));
            }
        }
        // Fallback: load first image into JPEG/PNG base64 for HTTP vision providers
        if let Ok(bytes) = fs::read(photo) {
            use base64::Engine as _;
            let b64 = base64::engine::general_purpose::STANDARD.encode(bytes);
            return route_ai_vision_request(db, system_prompt, user_prompt, &b64).await;
        }
    }
    Err("Please select at least one photo and connect your AI assistant in AI Setup.".into())
}

async fn call_vision_openai_compat(
    endpoint: &str,
    api_key: &str,
    model: &str,
    system_prompt: &str,
    user_prompt: &str,
    jpeg_b64: &str,
    extra_headers: &[(&str, &str)],
) -> Result<String, String> {
    let client = shared_http_client();
    let mut messages = Vec::new();
    if !system_prompt.trim().is_empty() {
        messages.push(json!({ "role": "system", "content": system_prompt.trim() }));
    }
    messages.push(json!({
        "role": "user",
        "content": [
            { "type": "text", "text": user_prompt.trim() },
            { "type": "image_url", "image_url": { "url": format!("data:image/jpeg;base64,{jpeg_b64}") } }
        ]
    }));

    let mut req = client
        .post(endpoint)
        .timeout(Duration::from_secs(40))
        .header("Content-Type", "application/json");
    if !api_key.trim().is_empty() {
        req = req.header("Authorization", format!("Bearer {}", api_key.trim()));
    }
    for (k, v) in extra_headers {
        req = req.header(*k, *v);
    }

    let resp = req
        .json(&json!({
            "model": model,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 1200
        }))
        .send()
        .await
        .map_err(|e| format!("Vision HTTP error: {e}"))?;
    let status = resp.status();
    let body = resp.text().await.unwrap_or_default();
    if !status.is_success() {
        return Err(format!(
            "Vision HTTP {}: {}",
            status.as_u16(),
            body.chars().take(240).collect::<String>()
        ));
    }
    let val: Value = serde_json::from_str(&body).map_err(|e| format!("Invalid vision JSON: {e}"))?;
    let text = val
        .pointer("/choices/0/message/content")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim()
        .to_string();
    if text.is_empty() {
        return Err("Vision provider returned empty text.".into());
    }
    Ok(text)
}

async fn call_gemini_vision_b64(
    api_key: &str,
    model: &str,
    system_prompt: &str,
    user_prompt: &str,
    jpeg_b64: &str,
) -> Result<(String, String), String> {
    let (resolved, _) = crate::ai_engine::resolve_canonical_model("gemini", model);
    let url = format!(
        "https://generativelanguage.googleapis.com/v1beta/models/{resolved}:generateContent"
    );
    let mut body = json!({
        "contents": [{
            "role": "user",
            "parts": [
                { "text": user_prompt },
                { "inline_data": { "mime_type": "image/jpeg", "data": jpeg_b64 } }
            ]
        }],
        "generationConfig": { "temperature": 0.25 }
    });
    if !system_prompt.trim().is_empty() {
        body["systemInstruction"] = json!({ "parts": [{ "text": system_prompt.trim() }] });
    }
    let resp = shared_http_client()
        .post(&url)
        .timeout(Duration::from_secs(38))
        .header("x-goog-api-key", api_key.trim())
        .json(&body)
        .send()
        .await
        .map_err(|e| format!("Gemini vision HTTP error: {e}"))?;
    let status = resp.status();
    let raw = resp.text().await.unwrap_or_default();
    if !status.is_success() {
        return Err(format!(
            "Gemini vision HTTP {}: {}",
            status.as_u16(),
            raw.chars().take(240).collect::<String>()
        ));
    }
    let val: Value =
        serde_json::from_str(&raw).map_err(|e| format!("Invalid Gemini vision JSON: {e}"))?;
    let text = val
        .pointer("/candidates/0/content/parts/0/text")
        .and_then(|v| v.as_str())
        .unwrap_or("")
        .trim()
        .to_string();
    if text.is_empty() {
        return Err("Gemini vision returned empty content.".into());
    }
    Ok((text, resolved))
}

/// Routes a multimodal Vision + Text request across the best available Vision-capable provider
/// (Gemini Flash Vision -> GitHub Models GPT-4o-mini -> OpenRouter -> Custom VLM).
pub async fn route_ai_vision_request(
    db: &Database,
    system_prompt: &str,
    user_prompt: &str,
    jpeg_b64: &str,
) -> Result<(String, String, String), String> {
    let cfg = AiRouterSettings::from_db(db)?;
    let mut errs = Vec::new();

    if !cfg.gemini_api_key.is_empty() {
        let model = if cfg.gemini_model.is_empty() {
            "gemini-flash-latest"
        } else {
            cfg.gemini_model.as_str()
        };
        match call_gemini_vision_b64(&cfg.gemini_api_key, model, system_prompt, user_prompt, jpeg_b64).await {
            Ok((txt, used_m)) => return Ok((txt, "gemini".into(), used_m)),
            Err(e) => errs.push(format!("gemini: {e}")),
        }
    }

    if !cfg.github_models_token.is_empty() {
        match call_vision_openai_compat(
            "https://models.github.ai/inference/chat/completions",
            &cfg.github_models_token,
            "openai/gpt-4o-mini",
            system_prompt,
            user_prompt,
            jpeg_b64,
            &[
                ("Accept", "application/vnd.github+json"),
                ("X-GitHub-Api-Version", "2022-11-28"),
            ],
        )
        .await
        {
            Ok(txt) => return Ok((txt, "github_models".into(), "openai/gpt-4o-mini".into())),
            Err(e) => errs.push(format!("github_models: {e}")),
        }
    }

    if !cfg.openrouter_api_key.is_empty() {
        let vis_model = if cfg.openrouter_paid_model.is_empty() {
            "openrouter/free"
        } else {
            cfg.openrouter_paid_model.as_str()
        };
        match call_vision_openai_compat(
            "https://openrouter.ai/api/v1/chat/completions",
            &cfg.openrouter_api_key,
            vis_model,
            system_prompt,
            user_prompt,
            jpeg_b64,
            &[
                ("HTTP-Referer", "https://marketdesk.lashary.app"),
                ("X-Title", "MarketDesk"),
            ],
        )
        .await
        {
            Ok(txt) => return Ok((txt, "openrouter".into(), vis_model.into())),
            Err(e) => errs.push(format!("openrouter: {e}")),
        }
    }

    let is_local = cfg.custom_ai_base_url.contains("127.0.0.1")
        || cfg.custom_ai_base_url.contains("localhost");
    if !cfg.custom_ai_api_key.is_empty() || is_local {
        let base = cfg.custom_ai_base_url.trim().trim_end_matches('/');
        let ep = if base.ends_with("/chat/completions") {
            base.to_string()
        } else {
            format!("{base}/chat/completions")
        };
        match call_vision_openai_compat(
            &ep,
            &cfg.custom_ai_api_key,
            &cfg.custom_ai_model,
            system_prompt,
            user_prompt,
            jpeg_b64,
            &[],
        )
        .await
        {
            Ok(txt) => return Ok((txt, "openai_compat".into(), cfg.custom_ai_model)),
            Err(e) => errs.push(format!("custom: {e}")),
        }
    }

    Err(if errs.is_empty() {
        "Connect a vision-capable AI engine in AI Setup (OpenCode Free or Google Antigravity) to scan photos and screens.".into()
    } else {
        format!("Screen vision could not complete: {}", errs.join(" | "))
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    fn sample_settings(policy: &str) -> AiRouterSettings {
        AiRouterSettings {
            routing_policy: policy.into(),
            pinned_provider: String::new(),
            pinned_model: String::new(),
            active_environment_id: "marketplace-closer".into(),
            openrouter_api_key: "sk-or-test".into(),
            openrouter_free_model: "openrouter/free".into(),
            openrouter_paid_model: "openai/gpt-4o-mini".into(),
            github_oauth_client_id: String::new(),
            github_models_token: "ghp_test".into(),
            github_models_model: "openai/gpt-4o-mini".into(),
            cloudflare_account_id: "acct123".into(),
            cloudflare_api_token: "cf_tok".into(),
            cloudflare_model: DEFAULT_CLOUDFLARE_MODEL.into(),
            gemini_api_key: "AIzaTest".into(),
            gemini_model: "gemini-flash-latest".into(),
            custom_ai_base_url: DEFAULT_CUSTOM_AI_BASE_URL.into(),
            custom_ai_api_key: "sk-paid".into(),
            custom_ai_model: "gpt-4o-mini".into(),
            local_cli_enabled: false,
            local_cli_tool: "gemini".into(),
        }
    }

    #[test]
    fn waterfall_respects_free_only_and_free_then_paid_policies() {
        let free_only = build_waterfall_candidates(&sample_settings("free_only"), None, None, None);
        assert_eq!(free_only.len(), 4);
        assert!(free_only.iter().all(|c| c.tier == "free"));
        assert_eq!(free_only[0].provider, "openrouter");
        assert_eq!(free_only[1].provider, "github_models");
        assert_eq!(free_only[2].provider, "cloudflare");
        assert_eq!(free_only[3].provider, "gemini");

        let hybrid = build_waterfall_candidates(&sample_settings("free_then_paid"), None, None, None);
        assert_eq!(hybrid.len(), 6);
        assert_eq!(hybrid[4].tier, "paid");
        assert_eq!(hybrid[5].provider, "openai_compat");
    }

    #[test]
    fn manages_environments_and_builtin_skills() {
        let dir = std::env::temp_dir().join(format!("md_ai_env_test_{}", uuid::Uuid::new_v4()));
        let envs = load_environments_at(&dir);
        assert!(envs.len() >= 4);

        let skills = load_skills_at(&dir);
        assert!(skills.len() >= 5);

        let (sys, selected) = compose_environment_system_prompt(
            &dir,
            "car-dealership-pro",
            Some("Include VIN disclaimer."),
        );
        assert_eq!(selected.unwrap().id, "car-dealership-pro");
        assert!(sys.contains("Vehicle Dealership Closer Skill"));
        assert!(sys.contains("Include VIN disclaimer."));

        let updated_skills = save_skill_at(&dir, "my-custom-skill", "My Custom", "# My Custom\nAlways reply warmly.").unwrap();
        assert!(updated_skills.iter().any(|s| s.id == "my-custom-skill"));

        let _ = fs::remove_dir_all(&dir);
    }
}
