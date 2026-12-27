use std::fs::{self, OpenOptions};
use std::io::Write;
use std::sync::{Mutex, OnceLock};
use std::time::{SystemTime, UNIX_EPOCH};

use rand::seq::IndexedRandom;
use regex::Regex;
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use omniseller_core::constants::user_data_dir;

static PPC_FILE_LOCK: OnceLock<Mutex<()>> = OnceLock::new();

fn ppc_lock() -> &'static Mutex<()> {
    PPC_FILE_LOCK.get_or_init(|| Mutex::new(()))
}

fn phone_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}\b|\b\d{10,11}\b").unwrap())
}

fn email_regex() -> &'static Regex {
    static RE: OnceLock<Regex> = OnceLock::new();
    RE.get_or_init(|| Regex::new(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b").unwrap())
}

fn normalize_us10(digits: &str) -> &str {
    if digits.len() == 11 && digits.starts_with('1') {
        &digits[1..]
    } else {
        digits
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PPCNicheConfig {
    pub id: String,
    pub display_name: String,
    pub min_payout_usd: f64,
    pub max_payout_usd: f64,
    pub target_duration_secs: u64,
    pub primary_category: String,
    pub sample_hooks: Vec<String>,
    pub call_to_action_templates: Vec<String>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct PPCCampaign {
    pub id: String,
    pub niche_id: String,
    pub name: String,
    pub phone_numbers: Vec<String>,
    pub target_locations: Vec<String>,
    pub status: String,
    pub total_calls: u64,
    pub qualified_calls: u64,
    pub total_revenue_usd: f64,
    pub created_at: f64,
    pub notes: String,
}

pub fn ppc_niches() -> Vec<PPCNicheConfig> {
    vec![
        PPCNicheConfig {
            id: "auto_insurance".into(),
            display_name: "Auto Insurance Relief".into(),
            min_payout_usd: 40.0,
            max_payout_usd: 80.0,
            target_duration_secs: 90,
            primary_category: "auto_services".into(),
            sample_hooks: vec![
                "Compare lower monthly auto coverage rates in minutes.".into(),
                "Check driver multi-policy discounts available in your ZIP code.".into(),
                "Licensed local agents ready for a quick rate comparison.".into(),
            ],
            call_to_action_templates: vec![
                "Call {phone} now for a free 3-minute rate quote.".into(),
                "Speak with a licensed agent today at {phone}.".into(),
                "Call {phone} to check driver relief eligibility.".into(),
            ],
        },
        PPCNicheConfig {
            id: "aca_healthcare".into(),
            display_name: "ACA Healthcare Subsidies".into(),
            min_payout_usd: 50.0,
            max_payout_usd: 90.0,
            target_duration_secs: 120,
            primary_category: "health_services".into(),
            sample_hooks: vec![
                "Check $0 or low-premium health plan eligibility by household size.".into(),
                "Special enrollment assistance for families and self-employed drivers.".into(),
                "Review dental, vision, and medical coverage options with one call.".into(),
            ],
            call_to_action_templates: vec![
                "Call {phone} to confirm health subsidy eligibility.".into(),
                "Reach an enrollment advisor directly at {phone}.".into(),
                "Call {phone} today for free plan comparison.".into(),
            ],
        },
        PPCNicheConfig {
            id: "roofing".into(),
            display_name: "Storm Damage & Roof Repair".into(),
            min_payout_usd: 75.0,
            max_payout_usd: 150.0,
            target_duration_secs: 120,
            primary_category: "home_services".into(),
            sample_hooks: vec![
                "Free hail & wind roof inspection for local homeowners.".into(),
                "Fast leak repair, shingle replacement, and insurance documentation.".into(),
                "Licensed local roofing crews with same-week estimates.".into(),
            ],
            call_to_action_templates: vec![
                "Call {phone} to book a free roof inspection.".into(),
                "Speak with local dispatch now at {phone}.".into(),
                "Call {phone} for same-day storm repair scheduling.".into(),
            ],
        },
        PPCNicheConfig {
            id: "solar".into(),
            display_name: "Residential Solar Incentives".into(),
            min_payout_usd: 80.0,
            max_payout_usd: 160.0,
            target_duration_secs: 180,
            primary_category: "home_services".into(),
            sample_hooks: vec![
                "Check local utility solar credits and battery rebates for homeowners.".into(),
                "Lock predictable monthly energy bills with zero upfront panel options.".into(),
                "Free roof shade & savings assessment in under 3 minutes.".into(),
            ],
            call_to_action_templates: vec![
                "Call {phone} for a custom roof savings check.".into(),
                "Connect with a solar specialist at {phone}.".into(),
                "Call {phone} to see local ZIP utility incentives.".into(),
            ],
        },
        PPCNicheConfig {
            id: "junk_cars".into(),
            display_name: "Instant Cash for Junk Cars".into(),
            min_payout_usd: 35.0,
            max_payout_usd: 70.0,
            target_duration_secs: 60,
            primary_category: "auto_parts".into(),
            sample_hooks: vec![
                "Top cash paid on the spot for running or non-running vehicles.".into(),
                "Free same-day flatbed towing across the metro area.".into(),
                "Get an instant payout quote in 2 minutes with or without title options.".into(),
            ],
            call_to_action_templates: vec![
                "Call {phone} now for an instant pickup quote.".into(),
                "Dispatch a free tow truck today at {phone}.".into(),
                "Call {phone} to get paid today for your old vehicle.".into(),
            ],
        },
    ]
}

fn now_secs() -> f64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .map(|d| d.as_secs_f64())
        .unwrap_or(0.0)
}

pub fn load_ppc_campaigns() -> Vec<PPCCampaign> {
    let path = user_data_dir().join("ppc_campaigns.json");
    let Ok(raw) = fs::read_to_string(path) else { return Vec::new() };
    let Ok(val) = serde_json::from_str::<Value>(&raw) else { return Vec::new() };
    val.get("campaigns")
        .and_then(|v| v.as_array())
        .map(|arr| {
            arr.iter()
                .filter_map(|x| serde_json::from_value::<PPCCampaign>(x.clone()).ok())
                .collect()
        })
        .unwrap_or_default()
}

pub fn save_ppc_campaigns(campaigns: &[PPCCampaign]) -> Result<(), String> {
    let _guard = ppc_lock().lock().map_err(|_| "PPC store lock poisoned.".to_string())?;
    let dir = user_data_dir();
    fs::create_dir_all(&dir).map_err(|e| e.to_string())?;
    let path = dir.join("ppc_campaigns.json");
    let tmp = dir.join(format!("ppc_campaigns.{}.tmp", std::process::id()));
    let body = serde_json::to_string_pretty(&json!({ "campaigns": campaigns }))
        .map_err(|e| e.to_string())?;
    fs::write(&tmp, body).map_err(|e| e.to_string())?;
    fs::rename(&tmp, &path).map_err(|e| {
        let _ = fs::remove_file(&tmp);
        e.to_string()
    })
}

pub fn create_ppc_campaign(
    niche_id: &str,
    name: &str,
    phone_numbers: Vec<String>,
    target_locations: Vec<String>,
    notes: &str,
) -> Result<PPCCampaign, String> {
    let niche = ppc_niches()
        .into_iter()
        .find(|n| n.id == niche_id.trim())
        .unwrap_or_else(|| ppc_niches().remove(0));
    let id_suffix = Uuid::new_v4().simple().to_string();
    let camp = PPCCampaign {
        id: format!("ppc_{}", &id_suffix[..12]),
        niche_id: niche.id.clone(),
        name: if name.trim().is_empty() { format!("{} Campaign", niche.display_name) } else { name.trim().to_string() },
        phone_numbers: phone_numbers.into_iter().map(|p| p.trim().to_string()).filter(|p| !p.is_empty()).collect(),
        target_locations: target_locations.into_iter().map(|l| l.trim().to_string()).filter(|l| !l.is_empty()).collect(),
        status: "active".into(),
        total_calls: 0,
        qualified_calls: 0,
        total_revenue_usd: 0.0,
        created_at: now_secs(),
        notes: notes.trim().to_string(),
    };
    let mut all = load_ppc_campaigns();
    all.insert(0, camp.clone());
    save_ppc_campaigns(&all)?;
    Ok(camp)
}

pub fn delete_ppc_campaign(id: &str) -> Result<Vec<PPCCampaign>, String> {
    let mut all = load_ppc_campaigns();
    all.retain(|c| c.id != id.trim());
    save_ppc_campaigns(&all)?;
    Ok(all)
}

pub fn format_us_phone(raw: &str) -> String {
    let digits: String = raw.chars().filter(|c| c.is_ascii_digit()).collect();
    if digits.len() == 10 {
        format!("({}) {}-{}", &digits[..3], &digits[3..6], &digits[6..])
    } else if digits.len() == 11 && digits.starts_with('1') {
        format!("+1 ({}) {}-{}", &digits[1..4], &digits[4..7], &digits[7..])
    } else {
        raw.trim().to_string()
    }
}

pub fn generate_ppc_listing_ad(niche_id: &str, phone_raw: &str, target_city: &str) -> Value {
    let niche = ppc_niches()
        .into_iter()
        .find(|n| n.id == niche_id.trim())
        .unwrap_or_else(|| ppc_niches().remove(0));
    let mut rng = rand::rng();
    let hook = niche.sample_hooks.choose(&mut rng).cloned().unwrap_or_default();
    let cta_tpl = niche.call_to_action_templates.choose(&mut rng).cloned().unwrap_or_default();
    let phone = if phone_raw.trim().is_empty() {
        "(800) 555-0199".to_string()
    } else {
        format_us_phone(phone_raw)
    };
    let city_short = target_city.split(',').next().unwrap_or("Local").trim();
    let cta = cta_tpl.replace("{phone}", &phone);
    let description = format!(
        "{hook}\n\nHelpline open for residents in and around {target_city}.\n• Free consultation\n• Quick 2-3 minute call\n\n{cta}\n\nHours: Monday - Sunday, 8 AM - 9 PM EST."
    );
    json!({
        "title": format!("{} - {} Area", niche.display_name, city_short),
        "description": description,
        "price": "0",
        "category": niche.primary_category,
        "phone": phone,
        "nicheId": niche.id,
        "targetCity": target_city,
        "suggestedPayout": format!("${:.0} - ${:.0}/call", niche.min_payout_usd, niche.max_payout_usd),
    })
}

pub fn record_ppc_call_event(
    campaign_id: &str,
    caller_phone: &str,
    duration_secs: u64,
    payout_override: Option<f64>,
) -> Result<PPCCampaign, String> {
    if let Some(p) = payout_override {
        if !p.is_finite() || p < 0.0 {
            return Err("Payout override must be a valid non-negative amount.".to_string());
        }
    }
    let mut all = load_ppc_campaigns();
    let target = all
        .iter_mut()
        .find(|c| c.id == campaign_id.trim())
        .ok_or_else(|| "PPC campaign not found.".to_string())?;
    let niche = ppc_niches()
        .into_iter()
        .find(|n| n.id == target.niche_id)
        .unwrap_or_else(|| ppc_niches().remove(0));
    let qualified = duration_secs >= niche.target_duration_secs;
    let earned = payout_override.unwrap_or(if qualified { niche.min_payout_usd } else { 0.0 });
    target.total_calls += 1;
    if qualified {
        target.qualified_calls += 1;
    }
    if qualified || payout_override.is_some() {
        target.total_revenue_usd = ((target.total_revenue_usd + earned) * 100.0).round() / 100.0;
    }
    let updated = target.clone();
    save_ppc_campaigns(&all)?;

    let digits: String = caller_phone.chars().filter(|c| c.is_ascii_digit()).collect();
    let masked = if digits.len() > 4 {
        format!("{}{}", "*".repeat(digits.len() - 4), &digits[digits.len() - 4..])
    } else {
        "****".to_string()
    };
    let log_path = user_data_dir().join("ppc_call_logs.jsonl");
    if let Ok(mut f) = OpenOptions::new().create(true).append(true).open(log_path) {
        let _ = writeln!(
            f,
            "{}",
            json!({
                "timestamp": now_secs(),
                "campaign_id": campaign_id,
                "caller_phone": masked,
                "duration_secs": duration_secs,
                "qualified": qualified,
                "payout_usd": earned,
            })
        );
    }
    Ok(updated)
}

pub fn ppc_summary_metrics(campaigns: &[PPCCampaign]) -> Value {
    let total_calls: u64 = campaigns.iter().map(|c| c.total_calls).sum();
    let qualified_calls: u64 = campaigns.iter().map(|c| c.qualified_calls).sum();
    let total_rev: f64 = campaigns.iter().map(|c| c.total_revenue_usd).sum();
    let rate = if total_calls > 0 {
        ((qualified_calls as f64 / total_calls as f64) * 1000.0).round() / 10.0
    } else {
        0.0
    };
    json!({
        "totalRevenueUsd": (total_rev * 100.0).round() / 100.0,
        "totalCalls": total_calls,
        "qualifiedCalls": qualified_calls,
        "qualificationRatePct": rate,
        "activeCampaigns": campaigns.iter().filter(|c| c.status == "active").count(),
    })
}

/// Lead Intelligence & Anti-Hallucination validator (ported from `lead_intelligence_service.py`).
pub fn analyze_buyer_message(message: &str) -> Value {
    let lower = message.trim().to_ascii_lowercase();
    let escalation_terms = [
        "refund", "complaint", "scam", "fraud", "police", "lawyer", "attorney",
        "fake", "damaged", "broken", "cheated", "rip off", "report you", "stolen",
        "illegal", "harassment", "dispute", "shut up", "idiot", "sue you", "liar", "thief",
    ];
    let escalated = escalation_terms.iter().any(|t| lower.contains(t));

    let phone_re = phone_regex();
    let email_re = email_regex();
    let phone = phone_re.find(message).map(|m| m.as_str().to_string()).unwrap_or_default();
    let email = email_re.find(message).map(|m| m.as_str().to_string()).unwrap_or_default();

    let intent = if escalated {
        "ESCALATION"
    } else if !phone.is_empty() || ["call me", "your number", "phone number", "whatsapp number", "text me"].iter().any(|k| lower.contains(k)) {
        "PHONE_CALL"
    } else if ["lowest price", "bottom dollar", "best price", "negotiable", "discount", "will you take"].iter().any(|k| lower.contains(k)) {
        "PRICE_NEGOTIATION"
    } else if ["deliver", "delivery", "shipping", "courier"].iter().any(|k| lower.contains(k)) {
        "DELIVERY_SHIPPING"
    } else if ["where located", "your location", "pickup", "address", "meet"].iter().any(|k| lower.contains(k)) {
        "LOCATION_PICKUP"
    } else if ["still available", "is this available", "available today"].iter().any(|k| lower.contains(k)) {
        "AVAILABILITY"
    } else if ["more pictures", "more photos", "condition", "scratches", "receipt"].iter().any(|k| lower.contains(k)) {
        "CONDITION_PHOTOS"
    } else if ["deposit", "rent per month", "utilities", "mileage", "warranty"].iter().any(|k| lower.contains(k)) {
        "VERTICAL_SPECIFIC"
    } else {
        "GENERAL"
    };

    let stage = if escalated {
        "HUMAN REVIEW"
    } else if !phone.is_empty() || intent == "PHONE_CALL" {
        "HIGH INTENT"
    } else if matches!(intent, "PRICE_NEGOTIATION" | "DELIVERY_SHIPPING" | "LOCATION_PICKUP" | "VERTICAL_SPECIFIC") {
        "QUALIFIED"
    } else if matches!(intent, "AVAILABILITY" | "CONDITION_PHOTOS") {
        "INTERESTED"
    } else if ["not interested", "nevermind", "too far"].iter().any(|k| lower.contains(k)) {
        "NOT A LEAD"
    } else {
        "NEW"
    };

    let score = match stage {
        "HIGH INTENT" => 92,
        "QUALIFIED" => 78,
        "INTERESTED" => 62,
        "HUMAN REVIEW" => 15,
        _ => 40,
    };

    json!({
        "intent": intent,
        "stage": stage,
        "leadScore": score,
        "phone": phone,
        "email": email,
        "isEscalated": escalated,
        "callRequested": intent == "PHONE_CALL",
    })
}

pub fn validate_ai_reply(reply: &str, allowed_phone: &str, pickup_only: bool, firm_price: bool) -> Result<String, String> {
    let trimmed = reply.trim();
    if trimmed.is_empty() {
        return Err("Reply cannot be empty.".to_string());
    }
    let phone_re = phone_regex();
    let allowed_raw: String = allowed_phone.chars().filter(|c| c.is_ascii_digit()).collect();
    let allowed_norm = normalize_us10(&allowed_raw);
    for m in phone_re.find_iter(trimmed) {
        let found: String = m.as_str().chars().filter(|c| c.is_ascii_digit()).collect();
        let found_norm = normalize_us10(&found);
        if found_norm.len() >= 7 && (allowed_norm.is_empty() || found_norm != allowed_norm) {
            return Err("Blocked unconfigured phone number hallucination in reply.".to_string());
        }
    }
    let lower = trimmed.to_ascii_lowercase();
    if pickup_only && ["yes i can deliver", "deliver for free", "i will ship it"].iter().any(|k| lower.contains(k)) {
        return Err("Blocked delivery promise violating Pickup Only policy.".to_string());
    }
    if firm_price && ["i can do 50%", "half price"].iter().any(|k| lower.contains(k)) {
        return Err("Blocked steep discount violating Firm Price policy.".to_string());
    }
    Ok(trimmed.to_string())
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn analyzes_buyer_intent_and_blocks_hallucinated_phone() {
        let hi = analyze_buyer_message("Can you call me at (512) 555-8821 about pickup?");
        assert_eq!(hi["intent"], "PHONE_CALL");
        assert_eq!(hi["stage"], "HIGH INTENT");
        assert_eq!(hi["phone"], "(512) 555-8821");

        let esc = analyze_buyer_message("This is a scam I will call the police");
        assert_eq!(esc["intent"], "ESCALATION");
        assert_eq!(esc["isEscalated"], true);

        assert!(validate_ai_reply("Call me on 512-555-9999", "2145550100", true, true).is_err());
        assert!(validate_ai_reply("Pickup today at oak desk, message at 214-555-0100", "214-555-0100", true, true).is_ok());
        assert!(validate_ai_reply("Call +1 (214) 555-0100 today", "2145550100", true, true).is_ok());
        assert_eq!(format_us_phone("2145550100"), "(214) 555-0100");
    }
}
