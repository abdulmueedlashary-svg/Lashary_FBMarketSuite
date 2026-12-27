use std::collections::HashSet;
use std::fs;
use std::path::{Path, PathBuf};

use chrono::Utc;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use omniseller_core::constants::user_data_dir;
use omniseller_core::db::Database;

use crate::allocator::allocate_locations;
use crate::content::score_listing_content;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ShardedCampaignRequest {
    pub campaign_name: String,
    #[serde(default = "default_item_mode")]
    pub mode: String, // "item" | "vehicle" | "property" | "service"
    pub base_title: String,
    #[serde(default)]
    pub title_variants: Vec<String>,
    pub price: String,
    pub description: String,
    #[serde(default)]
    pub category: String,
    #[serde(default = "default_condition")]
    pub condition: String,
    #[serde(default)]
    pub locations: Vec<String>,
    #[serde(default)]
    pub images: Vec<String>,
    pub total_listings: usize,
    #[serde(default)]
    pub account_ids: Vec<String>,
    #[serde(default)]
    pub watermark_text: String,
    #[serde(default)]
    pub service_phone: String,
    #[serde(default)]
    pub extra_fields: Value,
}

fn default_item_mode() -> String {
    "item".into()
}
fn default_condition() -> String {
    "Like New".into()
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AccountVelocityAssessment {
    pub account_id: String,
    pub account_name: String,
    pub recent_24h_count: usize,
    pub safe_daily_cap: usize,
    pub assigned_count: usize,
    pub risk_level: String, // "safe" | "caution" | "high_risk"
    pub note: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ShardedAccountBatch {
    pub account_id: String,
    pub account_name: String,
    pub group_name: String,
    pub items: Vec<Value>,
    pub completed_indices: Vec<usize>,
    pub velocity: AccountVelocityAssessment,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ShardedCampaignPlan {
    pub plan_id: String,
    pub campaign_name: String,
    pub mode: String,
    pub total_listings: usize,
    pub account_count: usize,
    pub unique_title_ratio: f64,
    pub safety_score: u32,
    pub recommended_delay_sec: (u64, u64),
    pub warnings: Vec<String>,
    pub shards: Vec<ShardedAccountBatch>,
    pub created_at: String,
    pub status: String, // "pending_approval" | "running" | "completed" | "partial" | "cancelled"
}

fn plans_file_at(base_dir: &Path) -> PathBuf {
    base_dir.join("sharded_plans.json")
}

/// Computes normalized token Jaccard similarity (`0.0` = completely unique, `1.0` = identical).
pub fn token_jaccard_similarity(a: &str, b: &str) -> f64 {
    let tok = |s: &str| -> HashSet<String> {
        s.to_ascii_lowercase()
            .split(|c: char| !c.is_ascii_alphanumeric())
            .filter(|w| w.len() >= 2)
            .map(ToString::to_string)
            .collect()
    };
    let sa = tok(a);
    let sb = tok(b);
    if sa.is_empty() && sb.is_empty() {
        return 1.0;
    }
    let inter = sa.intersection(&sb).count() as f64;
    let union = sa.union(&sb).count() as f64;
    if union == 0.0 {
        0.0
    } else {
        inter / union
    }
}

/// Generates `count` genuinely distinct, non-spam Marketplace titles passing anti-duplicate Jaccard checks.
pub fn generate_anti_duplicate_titles(
    base_title: &str,
    user_variants: &[String],
    cities: &[String],
    count: usize,
) -> Vec<String> {
    let clean_base = base_title.trim();
    let prefixes = [
        "",
        "Clean",
        "Great Deal:",
        "Local Pickup -",
        "Ready Today:",
        "Quality",
        "Well-Kept",
        "Mint",
        "Verified",
        "Bargain",
        "Top Value",
        "Direct Sale:",
        "Available Now:",
        "Lightly Used",
        "Must See:",
    ];
    let suffixes = [
        "",
        "Fast Local Pickup",
        "Ready for Pickup",
        "Great Condition",
        "Delivery Available",
        "Smoke-Free Home",
        "Priced to Move",
        "Inspect Welcome",
        "Available This Week",
        "Local Seller",
        "Best Offer Welcome",
        "Clean & Tested",
        "Immediate Pickup",
        "Excellent Value",
    ];

    let mut out: Vec<String> = Vec::with_capacity(count);
    let seeds: Vec<String> = if !user_variants.is_empty() {
        user_variants
            .iter()
            .map(|s| s.trim().to_string())
            .filter(|s| !s.is_empty())
            .collect()
    } else {
        vec![clean_base.to_string()]
    };

    for i in 0..count {
        let seed = &seeds[i % seeds.len()];
        let pref = prefixes[(i * 3 + i / 5) % prefixes.len()];
        let suff = suffixes[(i * 5 + i / 3) % suffixes.len()];
        let city_short = cities
            .get(i % cities.len().max(1))
            .map(|c| c.split(',').next().unwrap_or(c).trim())
            .unwrap_or("");

        let mut candidate = match (pref.is_empty(), suff.is_empty()) {
            (true, true) => seed.clone(),
            (false, true) => format!("{pref} {seed}"),
            (true, false) => format!("{seed} - {suff}"),
            (false, false) => format!("{pref} {seed} ({suff})"),
        };

        // Ensure strict uniqueness against all previously generated titles (avoiding identical/high overlap)
        let too_similar = out
            .iter()
            .any(|existing| existing.eq_ignore_ascii_case(&candidate) || token_jaccard_similarity(existing, &candidate) >= 0.88);
        if too_similar && !city_short.is_empty() {
            candidate = format!("{candidate} in {city_short}");
        }
        if out.iter().any(|e| e.eq_ignore_ascii_case(&candidate)) {
            candidate = format!("{candidate} [Batch {}]", (i % 26 + 65) as u8 as char);
            if out.iter().any(|e| e.eq_ignore_ascii_case(&candidate)) {
                candidate = format!("{candidate} #{}", i + 1);
            }
        }
        if candidate.chars().count() > 96 {
            candidate = candidate.chars().take(96).collect();
        }
        out.push(candidate);
    }
    out
}

fn generate_varied_description(base_desc: &str, city: &str, idx: usize, service_phone: &str) -> String {
    let openers = [
        "Available now for quick local pickup.",
        "Clean, ready to go, and available today.",
        "In great shape — message anytime for pickup details.",
        "Well maintained and priced fairly for a fast local sale.",
        "Ready for inspection and local handoff.",
    ];
    let closers = [
        "Message directly if interested — first come, first served.",
        "Feel free to message with any questions or to arrange a pickup time.",
        "Serious inquiries welcome; happy to answer quick questions in chat.",
        "Local meetup or pickup available — send a message to coordinate.",
    ];
    let mut blocks = Vec::new();
    blocks.push(openers[idx % openers.len()].to_string());
    if !base_desc.trim().is_empty() {
        blocks.push(base_desc.trim().to_string());
    }
    if !city.trim().is_empty() {
        blocks.push(format!("Area: {city}."));
    }
    if !service_phone.trim().is_empty() {
        blocks.push(format!("Call or text for immediate scheduling: {}.", service_phone.trim()));
    }
    blocks.push(closers[(idx * 3) % closers.len()].to_string());
    blocks.join("\n\n")
}

pub fn evaluate_account_velocity(
    db: &Database,
    account_id: &str,
    account_name: &str,
    status: &str,
    assigned_count: usize,
) -> AccountVelocityAssessment {
    let drafts = db.load_facebook_drafts(200).unwrap_or_default();
    let cutoff = (Utc::now() - chrono::Duration::hours(24)).to_rfc3339();
    let recent_24h_count = drafts
        .iter()
        .filter(|d| {
            d["accountId"].as_str() == Some(account_id)
                && d["updatedAt"].as_str().unwrap_or("") >= cutoff.as_str()
        })
        .count();

    let safe_daily_cap = if status.eq_ignore_ascii_case("Active") {
        20
    } else {
        8
    };
    let projected = recent_24h_count + assigned_count;
    let (risk_level, note) = if projected > safe_daily_cap + 10 {
        (
            "high_risk",
            format!(
                "Projected {projected} listings in 24h exceeds safe cap ({safe_daily_cap}). Recommended slower pacing (8-18s delay)."
            ),
        )
    } else if projected > safe_daily_cap {
        (
            "caution",
            format!(
                "Projected {projected} listings in 24h slightly above standard cap ({safe_daily_cap}). Moderate pacing advised."
            ),
        )
    } else {
        (
            "safe",
            format!("Healthy velocity ({projected}/{safe_daily_cap} daily headroom)."),
        )
    };

    AccountVelocityAssessment {
        account_id: account_id.to_string(),
        account_name: account_name.to_string(),
        recent_24h_count,
        safe_daily_cap,
        assigned_count,
        risk_level: risk_level.into(),
        note,
    }
}

/// Builds a complete, anti-duplicate, velocity-checked multi-account sharded campaign plan
/// (e.g., 50x Marketplace listings evenly split across 5 accounts = 10 unique listings/account)
/// and saves each shard's listing group + resumable checkpoint manifest cleanly.
pub fn build_sharded_campaign_plan(
    db: &Database,
    req: ShardedCampaignRequest,
) -> Result<ShardedCampaignPlan, String> {
    build_sharded_campaign_plan_at(db, &user_data_dir(), req)
}

pub fn build_sharded_campaign_plan_at(
    db: &Database,
    base_dir: &Path,
    req: ShardedCampaignRequest,
) -> Result<ShardedCampaignPlan, String> {
    let total = req.total_listings.clamp(1, 250);
    if req.base_title.trim().is_empty() && req.title_variants.is_empty() {
        return Err("A base listing title is required to build a sharded campaign.".into());
    }

    let all_accounts = db.load_accounts()?;
    if all_accounts.is_empty() {
        return Err("No Facebook accounts found in MarketDesk. Add at least one account first.".into());
    }

    let selected_accounts = if req.account_ids.is_empty() {
        let active: Vec<_> = all_accounts
            .iter()
            .filter(|a| !a.status.eq_ignore_ascii_case("Restricted") && !a.status.eq_ignore_ascii_case("Banned"))
            .cloned()
            .collect();
        if active.is_empty() {
            all_accounts.clone()
        } else {
            active
        }
    } else {
        all_accounts
            .into_iter()
            .filter(|a| req.account_ids.contains(&a.id))
            .collect()
    };

    if selected_accounts.is_empty() {
        return Err("None of the requested account IDs were found.".into());
    }

    let raw_locs = if req.locations.is_empty() {
        vec!["TX".to_string(), "FL".to_string(), "CA".to_string(), "OH".to_string()]
    } else {
        req.locations.clone()
    };
    let allocated_cities = allocate_locations(db, &raw_locs, total);
    let titles = generate_anti_duplicate_titles(
        &req.base_title,
        &req.title_variants,
        &allocated_cities,
        total,
    );

    let unique_titles_count = titles
        .iter()
        .map(|t| t.to_ascii_lowercase())
        .collect::<HashSet<_>>()
        .len();
    let unique_ratio = ((unique_titles_count as f64 / total as f64) * 1000.0).round() / 10.0;

    let quality = score_listing_content(&titles[0], &req.description, &req.price);
    let plan_id = format!("plan_{}", &Uuid::new_v4().simple().to_string()[..10]);
    let clean_camp_name = if req.campaign_name.trim().is_empty() {
        format!("DeskPilot {}x Batch", total)
    } else {
        req.campaign_name.trim().to_string()
    };

    // Shard items evenly round-robin across selected accounts
    let acc_count = selected_accounts.len();
    let mut per_account_items: Vec<Vec<Value>> = vec![Vec::new(); acc_count];

    for idx in 0..total {
        let shard_idx = idx % acc_count;
        let city = allocated_cities
            .get(idx)
            .cloned()
            .unwrap_or_else(|| "Dallas, TX".into());
        let desc = generate_varied_description(&req.description, &city, idx, &req.service_phone);
        let mut obj = json!({
            "title": titles[idx],
            "price": req.price,
            "description": desc,
            "location": city,
            "category": if req.category.trim().is_empty() { "Miscellaneous" } else { req.category.trim() },
            "condition": req.condition,
            "images": req.images,
            "service_phone": req.service_phone,
            "shard_index": idx,
        });
        if let Some(extra_map) = req.extra_fields.as_object() {
            if let Some(target_map) = obj.as_object_mut() {
                for (k, v) in extra_map {
                    target_map.entry(k.clone()).or_insert_with(|| v.clone());
                }
            }
        }
        per_account_items[shard_idx].push(obj);
    }

    let mut shards = Vec::with_capacity(acc_count);
    let mut warnings = Vec::new();
    let mut max_risk = "safe";

    for (idx, acc) in selected_accounts.iter().enumerate() {
        let shard_items = std::mem::take(&mut per_account_items[idx]);
        let vel = evaluate_account_velocity(db, &acc.id, &acc.name, &acc.status, shard_items.len());
        if vel.risk_level == "high_risk" {
            max_risk = "high_risk";
            warnings.push(format!("{}: {}", acc.name, vel.note));
        } else if vel.risk_level == "caution" && max_risk != "high_risk" {
            max_risk = "caution";
            warnings.push(format!("{}: {}", acc.name, vel.note));
        }

        let group_name = format!("{clean_camp_name} [Shard {} - {}]", idx + 1, acc.name);
        let payload = json!({
            "listing_type": req.mode,
            "products": shard_items,
            "standard": {
                "titles": shard_items.iter().filter_map(|x| x["title"].as_str()).collect::<Vec<_>>(),
                "min_price": req.price,
                "description": req.description,
                "category": req.category,
                "condition": req.condition,
                "locations": shard_items.iter().filter_map(|x| x["location"].as_str()).collect::<Vec<_>>(),
                "images": req.images,
            }
        });
        db.save_listing_group(&group_name, payload)?;

        shards.push(ShardedAccountBatch {
            account_id: acc.id.clone(),
            account_name: acc.name.clone(),
            group_name,
            items: shard_items,
            completed_indices: Vec::new(),
            velocity: vel,
        });
    }

    let recommended_delay_sec = match max_risk {
        "high_risk" => (10, 22),
        "caution" => (6, 14),
        _ => (3, 8),
    };

    let plan = ShardedCampaignPlan {
        plan_id,
        campaign_name: clean_camp_name,
        mode: req.mode,
        total_listings: total,
        account_count: acc_count,
        unique_title_ratio: unique_ratio,
        safety_score: quality.score as u32,
        recommended_delay_sec,
        warnings,
        shards,
        created_at: Utc::now().to_rfc3339(),
        status: "pending_approval".into(),
    };

    save_plan_at(base_dir, &plan)?;
    Ok(plan)
}

pub fn load_sharded_plans_at(base_dir: &Path) -> Vec<ShardedCampaignPlan> {
    let path = plans_file_at(base_dir);
    fs::read_to_string(path)
        .ok()
        .and_then(|s| serde_json::from_str::<Vec<ShardedCampaignPlan>>(&s).ok())
        .unwrap_or_default()
}

pub fn load_sharded_plans() -> Vec<ShardedCampaignPlan> {
    load_sharded_plans_at(&user_data_dir())
}

pub fn save_plan_at(base_dir: &Path, plan: &ShardedCampaignPlan) -> Result<(), String> {
    let mut list = load_sharded_plans_at(base_dir);
    if let Some(pos) = list.iter().position(|p| p.plan_id == plan.plan_id) {
        list[pos] = plan.clone();
    } else {
        list.insert(0, plan.clone());
    }
    list.truncate(25);
    if let Some(parent) = plans_file_at(base_dir).parent() {
        let _ = fs::create_dir_all(parent);
    }
    let tmp = plans_file_at(base_dir).with_extension("tmp");
    let raw = serde_json::to_string_pretty(&list).map_err(|e| e.to_string())?;
    fs::write(&tmp, raw).map_err(|e| e.to_string())?;
    let target = plans_file_at(base_dir);
    if target.exists() {
        let _ = fs::remove_file(&target);
    }
    fs::rename(&tmp, &target).map_err(|e| e.to_string())
}

pub fn update_plan_status(plan_id: &str, status: &str) -> Result<Option<ShardedCampaignPlan>, String> {
    update_plan_status_at(&user_data_dir(), plan_id, status)
}

pub fn update_plan_status_at(
    base_dir: &Path,
    plan_id: &str,
    status: &str,
) -> Result<Option<ShardedCampaignPlan>, String> {
    let mut list = load_sharded_plans_at(base_dir);
    if let Some(plan) = list.iter_mut().find(|p| p.plan_id == plan_id) {
        plan.status = status.to_string();
        let cloned = plan.clone();
        save_plan_at(base_dir, &cloned)?;
        return Ok(Some(cloned));
    }
    Ok(None)
}

pub fn mark_shard_item_completed_at(
    base_dir: &Path,
    plan_id: &str,
    account_id: &str,
    item_index: usize,
) -> Result<(), String> {
    let mut list = load_sharded_plans_at(base_dir);
    if let Some(plan) = list.iter_mut().find(|p| p.plan_id == plan_id) {
        if let Some(shard) = plan.shards.iter_mut().find(|s| s.account_id == account_id) {
            if !shard.completed_indices.contains(&item_index) {
                shard.completed_indices.push(item_index);
            }
        }
        let cloned = plan.clone();
        save_plan_at(base_dir, &cloned)?;
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use omniseller_core::models::AccountSaveRequest;

    #[test]
    fn shards_50_unique_listings_across_5_accounts_and_tracks_checkpoint() {
        let dir = std::env::temp_dir().join(format!("md_shard_test_{}", Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        for i in 1..=5 {
            db.save_account(AccountSaveRequest {
                id: None,
                name: format!("Store Acc {i}"),
                group: Some("Fleet".into()),
                login_method: Some("cookies".into()),
                username: None,
                password: None,
                cookies: Some("c_user=123; xs=abc".into()),
                c_user: Some("123".into()),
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

        let plan = build_sharded_campaign_plan_at(
            &db,
            &dir,
            ShardedCampaignRequest {
                campaign_name: "50x Patio Furniture".into(),
                mode: "item".into(),
                base_title: "Solid Teak Outdoor Patio Table Set".into(),
                title_variants: vec![],
                price: "395".into(),
                description: "Weather-resistant teak wood dining set with 4 chairs.".into(),
                category: "Furniture".into(),
                condition: "Like New".into(),
                locations: vec!["TX".into(), "FL".into()],
                images: vec![],
                total_listings: 50,
                account_ids: vec![],
                watermark_text: String::new(),
                service_phone: String::new(),
                extra_fields: json!({}),
            },
        )
        .unwrap();

        assert_eq!(plan.total_listings, 50);
        assert_eq!(plan.account_count, 5);
        assert_eq!(plan.shards.len(), 5);
        assert!(plan.shards.iter().all(|s| s.items.len() == 10));
        assert_eq!(plan.unique_title_ratio, 100.0);

        let acc0 = plan.shards[0].account_id.clone();
        mark_shard_item_completed_at(&dir, &plan.plan_id, &acc0, 0).unwrap();
        let reloaded = load_sharded_plans_at(&dir);
        assert_eq!(reloaded[0].shards[0].completed_indices, vec![0]);

        let _ = fs::remove_dir_all(&dir);
    }
}
