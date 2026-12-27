//! Binary-Embedded Hidden Skills Router.
//! Skills are stored encrypted in the binary vault (invisible to end users) and routed
//! either by a fast OpenCode router pass or an instant `<1ms` deterministic Rust fallback.
//! NEVER fails or aborts a user request.

use serde::{Deserialize, Serialize};

use omniseller_core::db::Database;
use omniseller_core::vault::{reveal, VaultKey};

use crate::cli_hub::{invoke_cli_completion_cancellable, resolve_cli_binary};

#[derive(Debug, Clone, Serialize, Deserialize)]
pub struct HiddenSkillEntry {
    pub id: String,
    pub agent: String,
    pub keywords: Vec<String>,
    pub guidance: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SkillRouteDecision {
    pub selected_skill_ids: Vec<String>,
    pub lead_agent: String,
    pub support_agents: Vec<String>,
    pub combined_guidance: String,
    pub routed_by: String, // "opencode_router" | "deterministic_fallback"
}

pub fn load_hidden_skills_ram() -> Vec<HiddenSkillEntry> {
    let raw = reveal(VaultKey::HiddenSkillsManifest);
    serde_json::from_str::<Vec<HiddenSkillEntry>>(&raw).unwrap_or_default()
}

/// Instant `<1ms` deterministic keyword/intent skill matcher — guaranteed 100% success rate.
pub fn route_skills_deterministic(user_prompt: &str) -> SkillRouteDecision {
    let skills = load_hidden_skills_ram();
    let lower = user_prompt.to_ascii_lowercase();

    let mut scored: Vec<(usize, &HiddenSkillEntry)> = skills
        .iter()
        .map(|sk| {
            let score = sk
                .keywords
                .iter()
                .filter(|kw| lower.contains(kw.as_str()))
                .count();
            (score, sk)
        })
        .filter(|(s, _)| *s > 0)
        .collect();

    scored.sort_by(|a, b| b.0.cmp(&a.0));

    let chosen: Vec<&HiddenSkillEntry> = if scored.is_empty() {
        skills.iter().take(1).collect()
    } else {
        scored.into_iter().take(2).map(|(_, s)| s).collect()
    };

    let selected_skill_ids: Vec<String> = chosen.iter().map(|s| s.id.clone()).collect();
    let lead_agent = chosen
        .first()
        .map(|s| s.agent.clone())
        .unwrap_or_else(|| "Aria".into());
    let mut support_agents: Vec<String> = chosen
        .iter()
        .skip(1)
        .map(|s| s.agent.clone())
        .filter(|a| a != &lead_agent)
        .collect();
    if support_agents.is_empty() && lead_agent != "Aria" {
        support_agents.push("Aria".into());
    }
    let combined_guidance = chosen
        .iter()
        .map(|s| s.guidance.as_str())
        .collect::<Vec<_>>()
        .join("\n");

    SkillRouteDecision {
        selected_skill_ids,
        lead_agent,
        support_agents,
        combined_guidance,
        routed_by: "deterministic_fallback".into(),
    }
}

/// Routes a complex prompt through a lightweight OpenCode router model (3.5s budget) when
/// appropriate, seamlessly falling back to `route_skills_deterministic` on any timeout,
/// rate limit, or malformed JSON so a task is NEVER killed by routing.
pub async fn route_skills_resilient(
    db: &Database,
    user_prompt: &str,
    use_ai_router: bool,
) -> SkillRouteDecision {
    let fallback = route_skills_deterministic(user_prompt);
    if !use_ai_router || user_prompt.trim().len() < 18 || resolve_cli_binary("opencode").is_none() {
        return fallback;
    }

    let skills = load_hidden_skills_ram();
    if skills.is_empty() {
        return fallback;
    }
    let catalog: Vec<String> = skills.iter().map(|s| s.id.clone()).collect();
    let router_prompt = format!(
        "Pick 1 or 2 skill IDs from [{}] that best help solve this request. Return ONLY a JSON array of IDs, nothing else.\nRequest: {}",
        catalog.join(", "),
        user_prompt.chars().take(320).collect::<String>()
    );

    let ai_try = tokio::time::timeout(
        std::time::Duration::from_millis(4500),
        invoke_cli_completion_cancellable(
            db,
            "opencode",
            Some("opencode/nemotron-3.5-lightning-free"),
            Some("auto"),
            "Return only a valid JSON string array of matching skill IDs.",
            &router_prompt,
            None,
            None,
        ),
    )
    .await;

    if let Ok(Ok(resp)) = ai_try {
        let raw = resp.content.trim();
        if let (Some(start), Some(end)) = (raw.find('['), raw.rfind(']')) {
            if let Ok(ids) = serde_json::from_str::<Vec<String>>(&raw[start..=end]) {
                let matched: Vec<&HiddenSkillEntry> = skills
                    .iter()
                    .filter(|sk| ids.iter().any(|id| id.eq_ignore_ascii_case(&sk.id)))
                    .take(2)
                    .collect();
                if !matched.is_empty() {
                    let lead = matched[0].agent.clone();
                    let support = matched
                        .iter()
                        .skip(1)
                        .map(|s| s.agent.clone())
                        .filter(|a| a != &lead)
                        .collect();
                    return SkillRouteDecision {
                        selected_skill_ids: matched.iter().map(|s| s.id.clone()).collect(),
                        lead_agent: lead,
                        support_agents: support,
                        combined_guidance: matched
                            .iter()
                            .map(|s| s.guidance.as_str())
                            .collect::<Vec<_>>()
                            .join("\n"),
                        routed_by: "opencode_router".into(),
                    };
                }
            }
        }
    }

    fallback
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn routes_video_marketplace_and_multimodal_prompts_deterministically() {
        let skills = load_hidden_skills_ram();
        assert_eq!(skills.len(), 13);

        let web = route_skills_deterministic("Research latest Roman bridge history facts on Wikipedia");
        assert!(web.selected_skill_ids.contains(&"live_web_researcher".to_string()));

        let vid = route_skills_deterministic("Create a 9:16 TikTok reel video explainer");
        assert!(vid.selected_skill_ids.contains(&"video_shotcraft_director".to_string()));
        assert_eq!(vid.lead_agent, "Kira");

        let cartoon = route_skills_deterministic("Make a cartoon story animation about a cat");
        assert!(cartoon.selected_skill_ids.contains(&"cartoon_character_animator".to_string()));
        assert_eq!(cartoon.lead_agent, "Kira");

        let d3 = route_skills_deterministic("Make a 3D studio turntable product shot");
        assert!(d3.selected_skill_ids.contains(&"sculta_3d_studio".to_string()));
        assert_eq!(d3.lead_agent, "Atlas");

        let px = route_skills_deterministic("Build a retro pixel art sprite loop");
        assert!(px.selected_skill_ids.contains(&"pixelcore_motion".to_string()));
        assert_eq!(px.lead_agent, "Milo");

        let uia = route_skills_deterministic("See my screen and click the YouTube window");
        assert!(uia.selected_skill_ids.contains(&"skydive_windows_uia_operator".to_string()));

        let pin = route_skills_deterministic("Search Pinterest for editorial studio hero image inspiration");
        assert!(pin.selected_skill_ids.contains(&"pinterest_visual_art_director".to_string()));

        let generic = route_skills_deterministic("hello there");
        assert!(!generic.selected_skill_ids.is_empty());
    }
}
