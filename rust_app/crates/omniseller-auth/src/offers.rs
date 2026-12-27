use std::collections::HashMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::time::{Duration, SystemTime, UNIX_EPOCH};

use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};

use omniseller_core::constants::{shared_http_client, user_data_dir};
use omniseller_core::vault::{reveal, VaultKey};

use crate::firebase::{pricing_catalogue, SubscriptionPlanDto};

const OFFER_WINDOW_SECS: u64 = 24 * 60 * 60;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PromoRule {
    pub code: String,
    pub discount_percent: u32,
    pub label: String,
    #[serde(default)]
    pub starter_monthly_override_pkr: Option<u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct EmailCohortRule {
    #[serde(default)]
    pub email_sha256: String,
    #[serde(default)]
    pub domain: String,
    pub discount_percent: u32,
    pub label: String,
    #[serde(default)]
    pub tier_tag: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct RemoteOffersConfig {
    pub version: String,
    pub campaign_id: String,
    pub banner_badge: String,
    pub headline: String,
    pub subheadline: String,
    pub default_discount_percent: u32,
    pub max_discount_percent: u32,
    pub starter_flash_price_pkr: u32,
    pub starter_flash_price_usd: u32,
    pub duration_hours: u64,
    #[serde(default)]
    pub promos: Vec<PromoRule>,
    #[serde(default)]
    pub email_cohorts: Vec<EmailCohortRule>,
    #[serde(default)]
    pub plan_overrides_pkr: HashMap<String, u32>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PricedPlanOffer {
    pub id: String,
    pub name: String,
    pub description: String,
    pub seats: u32,
    pub concurrent_threads: u32,
    pub base_monthly_usd: u32,
    pub final_monthly_usd: u32,
    pub base_monthly_pkr: u32,
    pub final_monthly_pkr: u32,
    pub base_annual_usd: u32,
    pub final_annual_usd: u32,
    pub base_annual_pkr: u32,
    pub final_annual_pkr: u32,
    pub discount_percent: u32,
    pub savings_monthly_pkr: u32,
    pub highlight_tag: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct FeatureHighlight {
    pub title: String,
    pub detail: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ActiveOffersBundle {
    pub source: String,
    pub campaign_id: String,
    pub banner_badge: String,
    pub headline: String,
    pub subheadline: String,
    pub applied_discount_percent: u32,
    pub max_discount_percent: u32,
    pub applied_code: String,
    pub applied_reason: String,
    pub promo_error: String,
    pub offer_expires_at_unix: u64,
    pub remaining_secs: u64,
    pub plans: Vec<PricedPlanOffer>,
    pub feature_highlights: Vec<FeatureHighlight>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
struct OfferWindowState {
    started_at_unix: u64,
    expires_at_unix: u64,
}

fn now_unix() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

pub fn builtin_offers_config() -> RemoteOffersConfig {
    RemoteOffersConfig {
        version: "2026.4".into(),
        campaign_id: "marketdesk-v24-launch".into(),
        banner_badge: "FLASH DROP • 20% OFF — Go Rs. 999/mo".into(),
        headline: "24-Hour Launch Drop — Go, Pro, Pro+ & Max Up to 50% OFF".into(),
        subheadline: "Start on Go at Rs. 999/mo today, or unlock Creator Studio, 24/7 Auto-Inbox & 6-Platform Autopilot on Pro, Pro+, and Max.".into(),
        default_discount_percent: 20,
        max_discount_percent: 50,
        starter_flash_price_pkr: 999,
        starter_flash_price_usd: 5,
        duration_hours: 24,
        promos: vec![
            PromoRule {
                code: "FLASH20".into(),
                discount_percent: 20,
                label: "24h Launch Flash Drop (Go Rs. 999/mo)".into(),
                starter_monthly_override_pkr: Some(999),
            },
            PromoRule {
                code: "VIP35".into(),
                discount_percent: 35,
                label: "Creator VIP 35% OFF".into(),
                starter_monthly_override_pkr: Some(849),
            },
            PromoRule {
                code: "PRO35".into(),
                discount_percent: 35,
                label: "Creator Growth 35% OFF".into(),
                starter_monthly_override_pkr: Some(849),
            },
            PromoRule {
                code: "AGENCY40".into(),
                discount_percent: 40,
                label: "Studio & Agency 40% OFF".into(),
                starter_monthly_override_pkr: Some(799),
            },
            PromoRule {
                code: "SWITCH50".into(),
                discount_percent: 50,
                label: "Competitor Switcher 50% OFF".into(),
                starter_monthly_override_pkr: Some(699),
            },
            PromoRule {
                code: "FIRST50".into(),
                discount_percent: 50,
                label: "Founding Member 50% OFF".into(),
                starter_monthly_override_pkr: Some(699),
            },
        ],
        email_cohorts: vec![
            EmailCohortRule {
                email_sha256: String::new(),
                domain: "lasharysoftwares.online".into(),
                discount_percent: 50,
                label: "Lashary Partner Tier (50% OFF)".into(),
                tier_tag: "PARTNER-50".into(),
            },
        ],
        plan_overrides_pkr: HashMap::new(),
    }
}

pub fn default_feature_highlights() -> Vec<FeatureHighlight> {
    vec![
        FeatureHighlight {
            title: "Aria Voice + Multi-Agent Swarm".into(),
            detail: "Warm expressive neural voice, saved model/Max thinking state, and zero-failover Ruflo workers.".into(),
        },
        FeatureHighlight {
            title: "Creator Studio — Pure Code MP4".into(),
            detail: "60fps 9:16/1:1/16:9 promo videos, 3D Studio turntables, PixelCore motion & zero-FFmpeg H.264 export.".into(),
        },
        FeatureHighlight {
            title: "6-Platform Daily Autopilot".into(),
            detail: "Automate Facebook Marketplace, Pages/Reels, Instagram, YouTube Shorts, TikTok & X from one desk.".into(),
        },
        FeatureHighlight {
            title: "50x Sharded Marketplace Engine".into(),
            detail: "Background-docked visible Chrome with 2026 stealth CDP — use your PC freely while listings ship.".into(),
        },
        FeatureHighlight {
            title: "24/7 Smart Auto-Inbox Closer".into(),
            detail: "Replies to Marketplace buyers & comments automatically on an isolated fast background model.".into(),
        },
        FeatureHighlight {
            title: "Multimodal Video & Voice Eyes".into(),
            detail: "Attach any product video or voice note and let Aria turn it into live listings, cuts, or replies.".into(),
        },
    ]
}

fn ensure_offer_window_at(base_dir: &Path, duration_hours: u64) -> OfferWindowState {
    let path: PathBuf = base_dir.join("offer_window.json");
    let now = now_unix();
    let window_secs = duration_hours.clamp(1, 168) * 3600;

    if let Ok(raw) = fs::read_to_string(&path) {
        if let Ok(state) = serde_json::from_str::<OfferWindowState>(&raw) {
            // Preserve the persisted window honestly (never fabricate an evergreen resetting countdown).
            if state.started_at_unix > 0 && state.expires_at_unix >= state.started_at_unix {
                return state;
            }
        }
    }

    let fresh = OfferWindowState {
        started_at_unix: now,
        expires_at_unix: now.saturating_add(window_secs.max(OFFER_WINDOW_SECS)),
    };
    if let Some(parent) = path.parent() {
        let _ = fs::create_dir_all(parent);
    }
    if let Ok(body) = serde_json::to_string_pretty(&fresh) {
        let _ = fs::write(&path, body);
    }
    fresh
}

fn sha256_hex(input: &str) -> String {
    let mut hasher = Sha256::new();
    hasher.update(input.trim().to_ascii_lowercase().as_bytes());
    let digest = hasher.finalize();
    digest.iter().map(|b| format!("{b:02x}")).collect()
}

pub async fn fetch_remote_offers(custom_url: Option<&str>) -> (RemoteOffersConfig, String) {
    let default_url = reveal(VaultKey::OffersGithubDefaultUrl);
    let target_url = custom_url
        .map(str::trim)
        .filter(|u| u.starts_with("https://"))
        .unwrap_or(default_url.as_str());

    let client = shared_http_client();
    let resp = client
        .get(target_url)
        .timeout(Duration::from_secs(3))
        .header("Accept", "application/json")
        .send()
        .await;

    if let Ok(r) = resp {
        if r.status().is_success() {
            if let Ok(cfg) = r.json::<RemoteOffersConfig>().await {
                if cfg.max_discount_percent > 0 && cfg.starter_flash_price_pkr > 0 {
                    return (cfg, "github_live".into());
                }
            }
        }
    }

    (builtin_offers_config(), "builtin_default".into())
}

pub fn evaluate_offers(
    cfg: &RemoteOffersConfig,
    source: &str,
    base_dir: &Path,
    user_email: Option<&str>,
    promo_code: Option<&str>,
) -> ActiveOffersBundle {
    let window = ensure_offer_window_at(base_dir, cfg.duration_hours);
    let remaining_secs = window.expires_at_unix.saturating_sub(now_unix());
    let max_cap = cfg.max_discount_percent.clamp(20, 60);

    let mut applied_discount = cfg.default_discount_percent.min(max_cap);
    let mut applied_code = "FLASH20".to_string();
    let mut applied_reason = "24-Hour Limited Flash Drop".to_string();
    let mut starter_override_pkr = Some(cfg.starter_flash_price_pkr);
    let mut promo_error = String::new();

    // 1. Evaluate email cohort / buying-rate tier from public GitHub data
    if let Some(email) = user_email.map(str::trim).filter(|e| !e.is_empty()) {
        let email_hash = sha256_hex(email);
        let domain = email
            .split('@')
            .nth(1)
            .unwrap_or("")
            .to_ascii_lowercase();
        for cohort in &cfg.email_cohorts {
            let hash_match = !cohort.email_sha256.is_empty()
                && cohort.email_sha256.eq_ignore_ascii_case(&email_hash);
            let domain_match =
                !cohort.domain.is_empty() && cohort.domain.eq_ignore_ascii_case(&domain);
            if hash_match || domain_match {
                let disc = cohort.discount_percent.min(max_cap);
                if disc >= applied_discount {
                    applied_discount = disc;
                    applied_code = if cohort.tier_tag.is_empty() {
                        format!("VIP{disc}")
                    } else {
                        cohort.tier_tag.clone()
                    };
                    applied_reason = cohort.label.clone();
                    starter_override_pkr = None;
                }
            }
        }
    }

    // 2. Evaluate explicit promo code (takes precedence if valid & higher)
    if let Some(raw_code) = promo_code.map(str::trim).filter(|c| !c.is_empty()) {
        let upper = raw_code.to_ascii_uppercase();
        if let Some(rule) = cfg
            .promos
            .iter()
            .find(|p| p.code.eq_ignore_ascii_case(&upper))
        {
            let disc = rule.discount_percent.min(max_cap);
            if disc >= applied_discount || rule.starter_monthly_override_pkr.is_some() {
                applied_discount = disc;
                applied_code = rule.code.to_ascii_uppercase();
                applied_reason = rule.label.clone();
                starter_override_pkr = rule.starter_monthly_override_pkr;
            }
        } else {
            promo_error = format!(
                "Code '{upper}' not recognized. Try FLASH20, PRO35, AGENCY40, or SWITCH50."
            );
        }
    }

    let base_plans: Vec<SubscriptionPlanDto> = pricing_catalogue();
    let priced_plans: Vec<PricedPlanOffer> = base_plans
        .into_iter()
        .map(|p| {
            let apply_pct = |base: u32, pct: u32| -> u32 {
                let keep = 100u32.saturating_sub(pct.min(max_cap));
                ((base as u64 * keep as u64 + 50) / 100).max(1) as u32
            };

            let base_monthly_pkr = p.monthly_price_pkr.max(0) as u32;
            let base_monthly_usd = p.monthly_price_usd.max(0) as u32;
            let base_annual_pkr = p.annual_price_pkr.max(0) as u32;
            let base_annual_usd = p.annual_price_usd.max(0) as u32;

            let mut final_monthly_pkr = apply_pct(base_monthly_pkr, applied_discount);
            let mut final_monthly_usd = apply_pct(base_monthly_usd, applied_discount);

            if let Some(&override_val) = cfg.plan_overrides_pkr.get(&p.id) {
                final_monthly_pkr = final_monthly_pkr.min(override_val);
            }
            if p.id == "go" || p.id == "starter" {
                if let Some(st_pkr) = starter_override_pkr {
                    final_monthly_pkr = final_monthly_pkr.min(st_pkr);
                }
                if applied_discount == cfg.default_discount_percent {
                    final_monthly_usd = final_monthly_usd.min(cfg.starter_flash_price_usd);
                }
            }
            if applied_discount == cfg.default_discount_percent {
                match p.id.as_str() {
                    "pro" => {
                        final_monthly_pkr = 2499;
                        final_monthly_usd = 14;
                    }
                    "pro_plus" => {
                        final_monthly_pkr = 4999;
                        final_monthly_usd = 29;
                    }
                    "max" => {
                        final_monthly_pkr = 9999;
                        final_monthly_usd = 59;
                    }
                    _ => {}
                }
            }

            let final_annual_pkr = apply_pct(base_annual_pkr, applied_discount);
            let final_annual_usd = apply_pct(base_annual_usd, applied_discount);
            let effective_pct = if base_monthly_pkr > 0 {
                let saved = base_monthly_pkr.saturating_sub(final_monthly_pkr);
                ((saved as f64 / base_monthly_pkr as f64) * 100.0).round() as u32
            } else {
                applied_discount
            };

            let highlight_tag = match p.id.as_str() {
                "go" => format!("SOLO • Rs. {final_monthly_pkr}/mo"),
                "pro" => "MOST POPULAR".into(),
                "pro_plus" => "BEST FOR STUDIOS".into(),
                "max" => "AGENCY FLEET".into(),
                _ => format!("SAVE {effective_pct}%"),
            };

            PricedPlanOffer {
                id: p.id,
                name: p.name,
                description: p.description,
                seats: p.seats.max(0) as u32,
                concurrent_threads: p.concurrent_threads.max(0) as u32,
                base_monthly_usd,
                final_monthly_usd,
                base_monthly_pkr,
                final_monthly_pkr,
                base_annual_usd,
                final_annual_usd,
                base_annual_pkr,
                final_annual_pkr,
                discount_percent: effective_pct,
                savings_monthly_pkr: base_monthly_pkr.saturating_sub(final_monthly_pkr),
                highlight_tag,
            }
        })
        .collect();

    let banner_badge = if applied_discount >= 40 {
        format!("VIP UNLOCKED • {applied_discount}% OFF ({applied_code})")
    } else {
        cfg.banner_badge.clone()
    };

    ActiveOffersBundle {
        source: source.to_string(),
        campaign_id: cfg.campaign_id.clone(),
        banner_badge,
        headline: cfg.headline.clone(),
        subheadline: cfg.subheadline.clone(),
        applied_discount_percent: applied_discount,
        max_discount_percent: max_cap,
        applied_code,
        applied_reason,
        promo_error,
        offer_expires_at_unix: window.expires_at_unix,
        remaining_secs,
        plans: priced_plans,
        feature_highlights: default_feature_highlights(),
    }
}

pub async fn get_active_offers(
    custom_github_url: Option<&str>,
    user_email: Option<&str>,
    promo_code: Option<&str>,
) -> ActiveOffersBundle {
    let (cfg, source) = fetch_remote_offers(custom_github_url).await;
    evaluate_offers(&cfg, &source, &user_data_dir(), user_email, promo_code)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn evaluates_flash_sale_promo_and_24h_timer() {
        let dir = std::env::temp_dir().join(format!("md_offers_test_{}", uuid::Uuid::new_v4()));
        let cfg = builtin_offers_config();

        // 1. Default 24h flash drop gives Rs. 999 Go, Rs. 2,499 Pro & non-zero countdown
        let def = evaluate_offers(&cfg, "builtin_default", &dir, Some("seller@example.com"), None);
        assert!(def.remaining_secs > 23 * 3600);
        let go = def.plans.iter().find(|p| p.id == "go").unwrap();
        assert_eq!(go.final_monthly_pkr, 999);
        assert!(go.savings_monthly_pkr > 0);
        let pro_def = def.plans.iter().find(|p| p.id == "pro").unwrap();
        assert_eq!(pro_def.final_monthly_pkr, 2499);
        assert_eq!(def.feature_highlights.len(), 6);

        // 2. Promo SWITCH50 unlocks 50% OFF cleanly
        let promo = evaluate_offers(&cfg, "builtin_default", &dir, Some("seller@example.com"), Some("switch50"));
        assert_eq!(promo.applied_discount_percent, 50);
        assert_eq!(promo.applied_code, "SWITCH50");
        assert!(promo.promo_error.is_empty());
        let pro = promo.plans.iter().find(|p| p.id == "pro").unwrap();
        assert_eq!(pro.final_monthly_pkr, 1563);

        // 3. Invalid promo falls back cleanly with helpful message
        let invalid = evaluate_offers(&cfg, "builtin_default", &dir, None, Some("NOPE99"));
        assert!(!invalid.promo_error.is_empty());

        let _ = fs::remove_dir_all(&dir);
    }
}
