//! Pure-Rust Ruflo Multi-Agent Swarm Core & Multiplayer Cursor Event Bus.
//! - Parent Coordinator (`Aria`) + 0-RAM Hot-Standby Backup Parent (`Sora`)
//! - Automatic model failover across all free OpenCode models on a single login
//! - 90-second Per-Model Circuit Breaker (`ModelHealthRegistry`)
//! - Adaptive concurrency Semaphore based on real PC RAM/CPU
//! - Live named Agent Cursor telemetry (`Aria`, `Nova`, `Kira`, `Atlas`, `Milo`, `Sora`)

use std::collections::HashMap;
use std::sync::{Arc, Mutex, OnceLock};
use std::time::{Duration, Instant};

use serde::{Deserialize, Serialize};
use tokio_util::sync::CancellationToken;

use omniseller_core::db::Database;

use crate::cli_hub::{
    active_cli_engine_id, discover_cli_models, invoke_cli_completion_cancellable,
    resolve_cli_binary, CliCompletionResponse,
};
use crate::ram_governor::{acquire_live_agent_slot, live_ram_budget_snapshot};
use crate::skills_router::{route_skills_resilient, SkillRouteDecision};

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AgentProfile {
    pub name: String,
    pub role: String,
    pub color: String,
    pub is_backup_parent: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SwarmCursorEvent {
    pub swarm_id: String,
    pub surface: String, // "assistant" | "creator_studio" | "computer_use"
    pub agent_name: String,
    pub color: String,
    pub x: f32, // 0.0..=1.0 normalized canvas position
    pub y: f32, // 0.0..=1.0 normalized canvas position
    pub thinking: bool,
    pub step_text: String,
    pub progress: u8, // 0..=100
    pub active: bool,
    pub backup_promoted: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SwarmExecutionResult {
    pub swarm_id: String,
    pub content: String,
    pub thinking_summary: Option<String>,
    pub engine_used: String,
    pub model_used: String,
    pub effort_used: String,
    pub active_parent: String,
    pub backup_promoted: bool,
    pub models_tried: Vec<String>,
    pub agents_involved: Vec<AgentProfile>,
    pub skill_route: SkillRouteDecision,
    pub latency_ms: u64,
}

type CursorListener = Arc<dyn Fn(SwarmCursorEvent) + Send + Sync>;

static CURSOR_LISTENER: OnceLock<Mutex<Option<CursorListener>>> = OnceLock::new();
static MODEL_HEALTH: OnceLock<Mutex<HashMap<String, Instant>>> = OnceLock::new();

fn health_map() -> &'static Mutex<HashMap<String, Instant>> {
    MODEL_HEALTH.get_or_init(|| Mutex::new(HashMap::new()))
}

pub fn register_swarm_cursor_listener<F>(f: F)
where
    F: Fn(SwarmCursorEvent) + Send + Sync + 'static,
{
    let slot = CURSOR_LISTENER.get_or_init(|| Mutex::new(None));
    if let Ok(mut g) = slot.lock() {
        *g = Some(Arc::new(f));
    }
}

pub fn emit_swarm_cursor(ev: SwarmCursorEvent) {
    if let Some(slot) = CURSOR_LISTENER.get() {
        if let Ok(g) = slot.lock() {
            if let Some(cb) = g.as_ref() {
                cb(ev);
            }
        }
    }
}

/// Returns the clean, human-named 10-specialist agent roster (zero slashes, distinct studio colors).
pub fn swarm_agent_roster() -> Vec<AgentProfile> {
    vec![
        AgentProfile {
            name: "Aria".into(),
            role: "Lead Director".into(),
            color: "#10B981".into(), // Emerald
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Kira".into(),
            role: "Motion & Camera".into(),
            color: "#F43F5E".into(), // Rose
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Atlas".into(),
            role: "3D Stage & Lighting".into(),
            color: "#F59E0B".into(), // Amber
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Milo".into(),
            role: "Visual Polish & Art".into(),
            color: "#06B6D4".into(), // Cyan
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Nova".into(),
            role: "Story & Script".into(),
            color: "#3B82F6".into(), // Cobalt
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Sora".into(),
            role: "Backup Coordinator".into(),
            color: "#8B5CF6".into(), // Violet
            is_backup_parent: true,
        },
        AgentProfile {
            name: "Vex".into(),
            role: "Sound & Music Mix".into(),
            color: "#EC4899".into(), // Pink
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Kai".into(),
            role: "Continuity & Edit".into(),
            color: "#14B8A6".into(), // Teal
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Lyra".into(),
            role: "Color & Grade".into(),
            color: "#A855F7".into(), // Orchid
            is_backup_parent: false,
        },
        AgentProfile {
            name: "Orin".into(),
            role: "Render & Export".into(),
            color: "#EAB308".into(), // Gold
            is_backup_parent: false,
        },
    ]
}

pub fn agent_color(name: &str) -> String {
    swarm_agent_roster()
        .into_iter()
        .find(|a| a.name.eq_ignore_ascii_case(name))
        .map(|a| a.color)
        .unwrap_or_else(|| "#10B981".into())
}

/// Computes real-time max concurrent AI agent slots from LIVE available RAM (never frozen at boot!).
/// On a 16 GB RAM PC with 6–10 GB free, dynamically scales to 12–24+ concurrent agents.
pub fn adaptive_worker_permits() -> usize {
    live_ram_budget_snapshot().max_ai_agent_slots
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ParallelAgentTask {
    pub agent_name: String,
    pub role_label: String,
    pub system_prompt: String,
    pub user_prompt: String,
    pub target_x: f32,
    pub target_y: f32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ParallelAgentOutput {
    pub agent_name: String,
    pub ok: bool,
    pub content: String,
    pub model_used: String,
    pub latency_ms: u64,
}

/// Executes multiple specialist agents genuinely in parallel via `futures_util::future::join_all`,
/// dynamically governed by real-time PC available RAM (`acquire_live_agent_slot`) and
/// distributing tasks across the healthy failover ladder so 16 GB PCs run 10+ agents smoothly!
pub async fn run_parallel_agent_fanout(
    db: &Database,
    surface: &str,
    engine_override: Option<&str>,
    model_override: Option<&str>,
    effort_override: Option<&str>,
    tasks: Vec<ParallelAgentTask>,
    cancel: CancellationToken,
) -> Vec<ParallelAgentOutput> {
    if tasks.is_empty() {
        return Vec::new();
    }
    let engine_id = engine_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(str::to_string)
        .unwrap_or_else(|| active_cli_engine_id(db));
    let ladder = build_failover_model_ladder(db, &engine_id, model_override, false).await;
    if ladder.is_empty() {
        return Vec::new();
    }

    let swarm_id = uuid::Uuid::new_v4().simple().to_string();
    let futs = tasks.into_iter().enumerate().map(|(idx, task)| {
        let surf = surface.to_string();
        let sid = swarm_id.clone();
        let (cand_eng, cand_mdl) = ladder[idx % ladder.len()].clone();
        let eff_owned = effort_override.map(str::to_string);
        let tok = cancel.clone();

        async move {
            let _slot = acquire_live_agent_slot().await;
            let t0 = Instant::now();
            emit_swarm_cursor(SwarmCursorEvent {
                swarm_id: sid.clone(),
                surface: surf.clone(),
                agent_name: task.agent_name.clone(),
                color: agent_color(&task.agent_name),
                x: task.target_x,
                y: task.target_y,
                thinking: true,
                step_text: task.role_label.clone(),
                progress: 0,
                active: true,
                backup_promoted: false,
            });
            let res = invoke_cli_completion_cancellable(
                db,
                &cand_eng,
                Some(&cand_mdl),
                eff_owned.as_deref(),
                &task.system_prompt,
                &task.user_prompt,
                None,
                Some(tok),
            )
            .await;
            emit_swarm_cursor(SwarmCursorEvent {
                swarm_id: sid,
                surface: surf,
                agent_name: task.agent_name.clone(),
                color: agent_color(&task.agent_name),
                x: task.target_x,
                y: task.target_y,
                thinking: false,
                step_text: "Ready".into(),
                progress: 100,
                active: false,
                backup_promoted: false,
            });
            match res {
                Ok(resp) => ParallelAgentOutput {
                    agent_name: task.agent_name,
                    ok: true,
                    content: resp.content,
                    model_used: resp.model_used,
                    latency_ms: t0.elapsed().as_millis() as u64,
                },
                Err(e) => ParallelAgentOutput {
                    agent_name: task.agent_name,
                    ok: false,
                    content: e,
                    model_used: cand_mdl,
                    latency_ms: t0.elapsed().as_millis() as u64,
                },
            }
        }
    });

    futures_util::future::join_all(futs).await
}

/// Marks a model unhealthy for 90 seconds (Circuit Breaker) after rate-limit or fatal failure.
pub fn trip_model_circuit_breaker(model_id: &str) {
    if let Ok(mut map) = health_map().lock() {
        map.insert(
            model_id.to_ascii_lowercase(),
            Instant::now() + Duration::from_secs(90),
        );
    }
}

pub fn is_model_healthy(model_id: &str) -> bool {
    if let Ok(mut map) = health_map().lock() {
        let key = model_id.to_ascii_lowercase();
        if let Some(&until) = map.get(&key) {
            if Instant::now() < until {
                return false;
            }
            map.remove(&key);
        }
    }
    true
}

pub fn clear_model_circuit_breakers() {
    if let Ok(mut map) = health_map().lock() {
        map.clear();
    }
}

/// Builds the ordered failover ladder of models for an engine, starting with the user's chosen
/// model and automatically backing up with OpenCode's free built-in models (same single login!).
pub async fn build_failover_model_ladder(
    db: &Database,
    engine_id: &str,
    preferred_model: Option<&str>,
    needs_vision: bool,
) -> Vec<(String, String)> {
    let mut ladder: Vec<(String, String)> = Vec::new();
    let mut push_unique = |eng: &str, mdl: &str| {
        if mdl.trim().is_empty() {
            return;
        }
        if !ladder
            .iter()
            .any(|(e, m)| e.eq_ignore_ascii_case(eng) && m.eq_ignore_ascii_case(mdl))
        {
            ladder.push((eng.to_string(), mdl.to_string()));
        }
    };

    if let Some(m) = preferred_model.map(str::trim).filter(|s| !s.is_empty()) {
        push_unique(engine_id, m);
    }

    // Add live discovered models for the active engine (preferring free models first)
    let discovered = discover_cli_models(db, engine_id).await;
    if needs_vision {
        for m in discovered.iter().filter(|m| m.supports_vision && m.is_free) {
            push_unique(engine_id, &m.id);
        }
    }
    for m in discovered.iter().filter(|m| m.is_free) {
        push_unique(engine_id, &m.id);
    }

    // Always append OpenCode free built-in backup pool if OpenCode is installed
    if resolve_cli_binary("opencode").is_some() {
        let backups = if needs_vision {
            &[
                "opencode/nemotron-3.5-super-vl-free",
                "opencode/deepseek-v4.1-flash-free",
                "opencode/big-pickle",
                "opencode/mimo-v2.6-flash-free",
                "opencode/flint-v1.1-free",
            ][..]
        } else {
            &[
                "opencode/deepseek-v4.1-flash-free",
                "opencode/big-pickle",
                "opencode/mimo-v2.6-flash-free",
                "opencode/flint-v1.1-free",
                "opencode/subq-savant-1.4-free",
                "opencode/nemotron-3.5-lightning-free",
            ][..]
        };
        for m in backups {
            push_unique("opencode", m);
        }
    }

    // Prioritize healthy models first, keeping tripped ones at the tail as last-resort recovery
    let (healthy, tripped): (Vec<_>, Vec<_>) = ladder
        .into_iter()
        .partition(|(_, m)| is_model_healthy(m));
    let mut ordered = healthy;
    ordered.extend(tripped);
    ordered.truncate(12);
    ordered
}

/// Runs a resilient Parent + Hot-Standby Backup (`Sora`) Swarm turn with optional live Multiplayer
/// Agent Cursor broadcasts (disabled automatically for fast single-agent casual replies like "hi").
pub async fn run_ruflo_swarm_turn(
    db: &Database,
    surface: &str,
    engine_override: Option<&str>,
    model_override: Option<&str>,
    effort_override: Option<&str>,
    system_prompt: &str,
    user_prompt: &str,
    attach_file: Option<&str>,
    cancel: CancellationToken,
) -> Result<SwarmExecutionResult, String> {
    run_ruflo_swarm_turn_opts(
        db,
        surface,
        engine_override,
        model_override,
        effort_override,
        system_prompt,
        user_prompt,
        attach_file,
        cancel,
        true,
    )
    .await
}

#[allow(clippy::too_many_arguments)]
pub async fn run_ruflo_swarm_turn_opts(
    db: &Database,
    surface: &str,
    engine_override: Option<&str>,
    model_override: Option<&str>,
    effort_override: Option<&str>,
    system_prompt: &str,
    user_prompt: &str,
    attach_file: Option<&str>,
    cancel: CancellationToken,
    emit_cursors: bool,
) -> Result<SwarmExecutionResult, String> {
    let t0 = Instant::now();
    let swarm_id = uuid::Uuid::new_v4().simple().to_string();
    let engine_id = engine_override
        .map(str::trim)
        .filter(|s| !s.is_empty())
        .map(str::to_string)
        .unwrap_or_else(|| active_cli_engine_id(db));

    // Step 1: Only broadcast live cursors when in multi-agent / creative / autonomous mode (never for "hi"!)
    if emit_cursors {
        emit_swarm_cursor(SwarmCursorEvent {
            swarm_id: swarm_id.clone(),
            surface: surface.into(),
            agent_name: "Aria".into(),
            color: agent_color("Aria"),
            x: 0.24,
            y: 0.28,
            thinking: true,
            step_text: "Coordinating plan".into(),
            progress: 0,
            active: true,
            backup_promoted: false,
        });
    }

    let skill_route = route_skills_resilient(db, user_prompt, false).await;
    let lead = skill_route.lead_agent.clone();
    // Single-LLM turn: never fabricate a second fake specialist cursor when only 1 model request runs.
    let _ = &lead;

    let needs_vision = attach_file.map(|p| !p.trim().is_empty()).unwrap_or(false);
    let ladder = build_failover_model_ladder(db, &engine_id, model_override, needs_vision).await;
    if ladder.is_empty() {
        return Err("No AI engine connected yet. Open AI Setup and connect OpenCode Free.".into());
    }

    let _slot = acquire_live_agent_slot().await;

    let mut active_parent = "Aria".to_string();
    let mut backup_promoted = false;
    let mut models_tried: Vec<String> = Vec::new();
    let mut last_err = String::from("All connected AI models were temporarily unavailable.");

    for (idx, (cand_engine, cand_model)) in ladder.iter().enumerate() {
        if cancel.is_cancelled() {
            emit_swarm_cursor(SwarmCursorEvent {
                swarm_id: swarm_id.clone(),
                surface: surface.into(),
                agent_name: active_parent.clone(),
                color: agent_color(&active_parent),
                x: 0.5,
                y: 0.5,
                thinking: false,
                step_text: "Stopped".into(),
                progress: 100,
                active: false,
                backup_promoted,
            });
            return Err("Generation stopped.".into());
        }

        if idx >= 1 && !backup_promoted {
            // Primary Parent model hit rate-limit or failed -> Hot-Standby Backup (`Sora`) seamlessly takes over!
            backup_promoted = true;
            active_parent = "Sora".into();
            if emit_cursors {
                emit_swarm_cursor(SwarmCursorEvent {
                    swarm_id: swarm_id.clone(),
                    surface: surface.into(),
                    agent_name: "Sora".into(),
                    color: agent_color("Sora"),
                    x: 0.44,
                    y: 0.64,
                    thinking: true,
                    step_text: "Backup stepping in smoothly".into(),
                    progress: 0,
                    active: true,
                    backup_promoted: true,
                });
            }
        }

        models_tried.push(cand_model.clone());
        let res: Result<CliCompletionResponse, String> = invoke_cli_completion_cancellable(
            db,
            cand_engine,
            Some(cand_model),
            effort_override,
            system_prompt,
            user_prompt,
            attach_file,
            Some(cancel.clone()),
        )
        .await;

        match res {
            Ok(resp) => {
                if emit_cursors {
                    emit_swarm_cursor(SwarmCursorEvent {
                        swarm_id: swarm_id.clone(),
                        surface: surface.into(),
                        agent_name: active_parent.clone(),
                        color: agent_color(&active_parent),
                        x: 0.78,
                        y: 0.74,
                        thinking: false,
                        step_text: "Done".into(),
                        progress: 100,
                        active: false,
                        backup_promoted,
                    });
                }

                let mut agents = Vec::new();
                for name in [active_parent.as_str(), lead.as_str()] {
                    if let Some(prof) = swarm_agent_roster()
                        .into_iter()
                        .find(|a| a.name.eq_ignore_ascii_case(name))
                    {
                        if !agents.iter().any(|x: &AgentProfile| x.name == prof.name) {
                            agents.push(prof);
                        }
                    }
                }

                return Ok(SwarmExecutionResult {
                    swarm_id,
                    content: resp.content,
                    thinking_summary: resp.thinking_summary,
                    engine_used: resp.engine_id,
                    model_used: resp.model_used,
                    effort_used: resp.effort_used,
                    active_parent,
                    backup_promoted,
                    models_tried,
                    agents_involved: agents,
                    skill_route,
                    latency_ms: t0.elapsed().as_millis() as u64,
                });
            }
            Err(e) => {
                if e.contains("stopped") || cancel.is_cancelled() {
                    return Err("Generation stopped.".into());
                }
                trip_model_circuit_breaker(cand_model);
                last_err = e;
            }
        }
    }

    emit_swarm_cursor(SwarmCursorEvent {
        swarm_id: swarm_id.clone(),
        surface: surface.into(),
        agent_name: active_parent,
        color: agent_color("Sora"),
        x: 0.5,
        y: 0.5,
        thinking: false,
        step_text: "Needs retry".into(),
        progress: 100,
        active: false,
        backup_promoted,
    });
    Err(last_err)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn circuit_breaker_and_roster_behave_cleanly() {
        clear_model_circuit_breakers();
        assert!(is_model_healthy("opencode/deepseek-v4.1-flash-free"));
        trip_model_circuit_breaker("opencode/deepseek-v4.1-flash-free");
        assert!(!is_model_healthy("opencode/deepseek-v4.1-flash-free"));
        clear_model_circuit_breakers();
        assert!(is_model_healthy("opencode/deepseek-v4.1-flash-free"));

        let roster = swarm_agent_roster();
        assert!(roster.iter().any(|a| a.name == "Aria" && !a.is_backup_parent));
        assert!(roster.iter().any(|a| a.name == "Sora" && a.is_backup_parent));
        for a in &roster {
            assert!(!a.name.contains('/'));
            assert!(a.color.starts_with('#'));
        }
    }
}
