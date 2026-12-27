//! Creator Studio & 6-Platform Social Autopilot Data Layer (`social_studio.rs`).
//! Manages:
//! - Connected Social Channels (Facebook Pages/Reels, Marketplace, Instagram, YouTube Shorts, TikTok, X)
//! - Daily Automated Content Creation & Multi-Platform Posting Pipelines (Topic & Marketplace Inventory)
//! - Brand Kit (logo, palette, watermark corner, voice preset, default CTA)
//! - 7-Day Visual Content Calendar & Approval Queue
//! - Comment-to-DM Keyword Funnels & Evergreen Recycling Rules

use serde::{Deserialize, Serialize};
use serde_json::Value;

use omniseller_core::db::Database;

const KEY_CHANNELS: &str = "social_channels_v24";
const KEY_PIPELINES: &str = "autopilot_pipelines_v24";
const KEY_BRAND_KIT: &str = "creator_brand_kit_v24";
const KEY_CALENDAR_QUEUE: &str = "creator_calendar_queue_v24";

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SocialChannelAccount {
    pub id: String,
    pub platform: String, // "facebook_page" | "facebook_marketplace" | "instagram" | "youtube_shorts" | "tiktok" | "x"
    pub display_name: String,
    pub handle: String,
    pub connected: bool,
    pub proxy: String,
    pub linked_account_id: String,
    pub last_verified_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DailyAutopilotPipeline {
    pub id: String,
    pub name: String,
    pub enabled: bool,
    pub source_mode: String, // "topic" | "marketplace_inventory"
    pub topic: String,
    pub engine: String,      // "make_the_film" | "sculta_3d" | "pixelcore" | "editorial_poster"
    pub output_kind: String, // "video" | "image"
    pub target_platforms: Vec<String>,
    pub posts_per_day: u32,
    pub post_time_local: String, // "09:30"
    pub approval_mode: String,   // "auto_post" | "review_first"
    pub comment_dm_keyword: String,
    pub comment_dm_reply: String,
    pub evergreen_recycle: bool,
    pub ai_effort: String, // "high" | "xhigh" | "max"
    pub last_run_at: String,
    pub total_generated: u32,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CreatorBrandKit {
    pub brand_name: String,
    pub tagline: String,
    pub accent_hex: String,
    pub secondary_hex: String,
    pub logo_path: String,
    pub watermark_position: String, // "bottom_right" | "top_right" | "off"
    pub default_voice_preset: String,
    pub default_cta: String,
    pub default_hashtags: Vec<String>,
}

impl Default for CreatorBrandKit {
    fn default() -> Self {
        Self {
            brand_name: "My Store".into(),
            tagline: "Quality local deals & daily drops".into(),
            accent_hex: "#10B981".into(),
            secondary_hex: "#F59E0B".into(),
            logo_path: String::new(),
            watermark_position: "bottom_right".into(),
            default_voice_preset: "aria_soft".into(),
            default_cta: "Message now for same-day pickup".into(),
            default_hashtags: vec!["localdeals".into(), "featured".into(), "deals".into()],
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CalendarQueueItem {
    pub id: String,
    pub pipeline_id: String,
    pub title: String,
    pub platform: String,
    pub scheduled_date: String, // "YYYY-MM-DD"
    pub scheduled_time: String, // "10:00"
    pub status: String,         // "draft" | "scheduled" | "published" | "failed"
    pub media_path: String,
    pub caption: String,
    pub output_kind: String,
    pub provenance_label: String,
    pub created_at: String,
}

pub fn load_social_channels(db: &Database) -> Vec<SocialChannelAccount> {
    db.get_setting(KEY_CHANNELS)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_else(|| {
            vec![
                SocialChannelAccount {
                    id: "ch_fb_market".into(),
                    platform: "facebook_marketplace".into(),
                    display_name: "Facebook Marketplace".into(),
                    handle: "Uses your connected Facebook accounts".into(),
                    connected: true,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: chrono::Utc::now().to_rfc3339(),
                },
                SocialChannelAccount {
                    id: "ch_fb_page".into(),
                    platform: "facebook_page".into(),
                    display_name: "Facebook Pages & Reels".into(),
                    handle: "Not connected yet".into(),
                    connected: false,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: String::new(),
                },
                SocialChannelAccount {
                    id: "ch_instagram".into(),
                    platform: "instagram".into(),
                    display_name: "Instagram Reels & Feed".into(),
                    handle: "Not connected yet".into(),
                    connected: false,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: String::new(),
                },
                SocialChannelAccount {
                    id: "ch_youtube".into(),
                    platform: "youtube_shorts".into(),
                    display_name: "YouTube Shorts".into(),
                    handle: "Not connected yet".into(),
                    connected: false,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: String::new(),
                },
                SocialChannelAccount {
                    id: "ch_tiktok".into(),
                    platform: "tiktok".into(),
                    display_name: "TikTok Studio".into(),
                    handle: "Not connected yet".into(),
                    connected: false,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: String::new(),
                },
                SocialChannelAccount {
                    id: "ch_x".into(),
                    platform: "x".into(),
                    display_name: "X (Twitter)".into(),
                    handle: "Not connected yet".into(),
                    connected: false,
                    proxy: String::new(),
                    linked_account_id: String::new(),
                    last_verified_at: String::new(),
                },
            ]
        })
}

pub fn save_social_channel(
    db: &Database,
    mut channel: SocialChannelAccount,
) -> Result<Vec<SocialChannelAccount>, String> {
    if channel.id.trim().is_empty() {
        channel.id = format!("ch_{}", uuid::Uuid::new_v4().simple());
    }
    if channel.connected && channel.last_verified_at.trim().is_empty() {
        channel.last_verified_at = chrono::Utc::now().to_rfc3339();
    }
    let mut list = load_social_channels(db);
    if let Some(existing) = list.iter_mut().find(|c| c.id == channel.id) {
        *existing = channel;
    } else {
        list.push(channel);
    }
    let val: Value = serde_json::to_value(&list).map_err(|e| e.to_string())?;
    db.set_setting(KEY_CHANNELS, val)?;
    Ok(list)
}

pub fn load_autopilot_pipelines(db: &Database) -> Vec<DailyAutopilotPipeline> {
    db.get_setting(KEY_PIPELINES)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default()
}

pub fn save_autopilot_pipeline(
    db: &Database,
    mut pipeline: DailyAutopilotPipeline,
) -> Result<Vec<DailyAutopilotPipeline>, String> {
    if pipeline.id.trim().is_empty() {
        pipeline.id = format!("pipe_{}", uuid::Uuid::new_v4().simple());
    }
    if pipeline.posts_per_day == 0 {
        pipeline.posts_per_day = 1;
    }
    if pipeline.ai_effort.trim().is_empty() {
        pipeline.ai_effort = "max".into();
    }
    let mut list = load_autopilot_pipelines(db);
    if let Some(existing) = list.iter_mut().find(|p| p.id == pipeline.id) {
        *existing = pipeline;
    } else {
        list.insert(0, pipeline);
    }
    let val: Value = serde_json::to_value(&list).map_err(|e| e.to_string())?;
    db.set_setting(KEY_PIPELINES, val)?;
    Ok(list)
}

pub fn delete_autopilot_pipeline(
    db: &Database,
    id: &str,
) -> Result<Vec<DailyAutopilotPipeline>, String> {
    let mut list = load_autopilot_pipelines(db);
    list.retain(|p| p.id != id);
    let val: Value = serde_json::to_value(&list).map_err(|e| e.to_string())?;
    db.set_setting(KEY_PIPELINES, val)?;
    Ok(list)
}

pub fn load_brand_kit(db: &Database) -> CreatorBrandKit {
    db.get_setting(KEY_BRAND_KIT)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default()
}

pub fn save_brand_kit(db: &Database, kit: CreatorBrandKit) -> Result<CreatorBrandKit, String> {
    let val: Value = serde_json::to_value(&kit).map_err(|e| e.to_string())?;
    db.set_setting(KEY_BRAND_KIT, val)?;
    Ok(kit)
}

pub fn load_calendar_queue(db: &Database) -> Vec<CalendarQueueItem> {
    db.get_setting(KEY_CALENDAR_QUEUE)
        .ok()
        .flatten()
        .and_then(|v| serde_json::from_value(v).ok())
        .unwrap_or_default()
}

pub fn upsert_calendar_item(
    db: &Database,
    mut item: CalendarQueueItem,
) -> Result<Vec<CalendarQueueItem>, String> {
    if item.id.trim().is_empty() {
        item.id = format!("cal_{}", uuid::Uuid::new_v4().simple());
    }
    if item.provenance_label.trim().is_empty() {
        item.provenance_label = crate::code_studio::CODE_PROVENANCE_STAMP.into();
    }
    if item.created_at.trim().is_empty() {
        item.created_at = chrono::Utc::now().to_rfc3339();
    }
    let mut list = load_calendar_queue(db);
    if let Some(existing) = list.iter_mut().find(|x| x.id == item.id) {
        *existing = item;
    } else {
        list.insert(0, item);
    }
    list.truncate(120);
    let val: Value = serde_json::to_value(&list).map_err(|e| e.to_string())?;
    db.set_setting(KEY_CALENDAR_QUEUE, val)?;
    Ok(list)
}

pub fn delete_calendar_item(db: &Database, id: &str) -> Result<Vec<CalendarQueueItem>, String> {
    let mut list = load_calendar_queue(db);
    list.retain(|x| x.id != id);
    let val: Value = serde_json::to_value(&list).map_err(|e| e.to_string())?;
    db.set_setting(KEY_CALENDAR_QUEUE, val)?;
    Ok(list)
}

/// Generates a fresh 7-day rolling schedule of ready-to-publish items for an Autopilot Pipeline.
pub fn schedule_pipeline_week(
    db: &Database,
    pipeline_id: &str,
) -> Result<Vec<CalendarQueueItem>, String> {
    let pipelines = load_autopilot_pipelines(db);
    let pipe = pipelines
        .into_iter()
        .find(|p| p.id == pipeline_id)
        .ok_or_else(|| "Autopilot pipeline not found.".to_string())?;

    let today = chrono::Local::now().date_naive();
    let platforms = if pipe.target_platforms.is_empty() {
        vec!["facebook_marketplace".into(), "instagram".into()]
    } else {
        pipe.target_platforms.clone()
    };

    let mut queue = load_calendar_queue(db);
    let angles = [
        "Hero Spotlight",
        "Price Drop & Value",
        "Quick 3-Second Hook",
        "Customer FAQ Answer",
        "Behind-the-Scenes Studio",
        "Weekend Flash Offer",
        "Top Pick Recap",
    ];
    for day_offset in 0..7 {
        let date_str = (today + chrono::Duration::days(day_offset))
            .format("%Y-%m-%d")
            .to_string();
        let angle = angles[(day_offset as usize) % angles.len()];
        let plat = platforms[(day_offset as usize) % platforms.len()].clone();
        let title = format!("{} — {angle}", pipe.topic.trim());
        let caption = format!(
            "{title}\n\nReady today. {} {}",
            if !pipe.comment_dm_keyword.trim().is_empty() {
                format!("Comment '{}' for instant details!", pipe.comment_dm_keyword.trim())
            } else {
                "Message now to claim yours!".into()
            },
            if pipe.evergreen_recycle { "#featured #deals" } else { "#newdrop" }
        );
        queue.insert(
            0,
            CalendarQueueItem {
                id: format!("cal_{}", uuid::Uuid::new_v4().simple()),
                pipeline_id: pipe.id.clone(),
                title,
                platform: plat,
                scheduled_date: date_str,
                scheduled_time: if pipe.post_time_local.trim().is_empty() {
                    "10:00".into()
                } else {
                    pipe.post_time_local.clone()
                },
                status: if pipe.approval_mode == "review_first" {
                    "draft".into()
                } else {
                    "scheduled".into()
                },
                media_path: String::new(),
                caption,
                output_kind: pipe.output_kind.clone(),
                provenance_label: crate::code_studio::CODE_PROVENANCE_STAMP.into(),
                created_at: chrono::Utc::now().to_rfc3339(),
            },
        );
    }
    queue.truncate(120);
    let val: Value = serde_json::to_value(&queue).map_err(|e| e.to_string())?;
    db.set_setting(KEY_CALENDAR_QUEUE, val)?;
    Ok(queue)
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn persists_channels_brand_kit_pipelines_and_calendar_cleanly() {
        let dir = std::env::temp_dir().join(format!("md_soc_test_{}", uuid::Uuid::new_v4()));
        let db = Database::open_at(&dir, &dir.join("test.db")).unwrap();
        let channels = load_social_channels(&db);
        assert_eq!(channels.len(), 6);

        let kit = save_brand_kit(
            &db,
            CreatorBrandKit {
                brand_name: "Lashary Motors".into(),
                ..Default::default()
            },
        )
        .unwrap();
        assert_eq!(load_brand_kit(&db).brand_name, kit.brand_name);

        let pipes = save_autopilot_pipeline(
            &db,
            DailyAutopilotPipeline {
                id: String::new(),
                name: "Daily Sofa Reels".into(),
                enabled: true,
                source_mode: "topic".into(),
                topic: "Luxury Leather Sofas".into(),
                engine: "make_the_film".into(),
                output_kind: "video".into(),
                target_platforms: vec!["instagram".into(), "tiktok".into(), "youtube_shorts".into()],
                posts_per_day: 1,
                post_time_local: "11:00".into(),
                approval_mode: "review_first".into(),
                comment_dm_keyword: "SOFA".into(),
                comment_dm_reply: "Here are today's models & prices!".into(),
                evergreen_recycle: true,
                ai_effort: "max".into(),
                last_run_at: String::new(),
                total_generated: 0,
            },
        )
        .unwrap();
        assert_eq!(pipes.len(), 1);

        let queue = schedule_pipeline_week(&db, &pipes[0].id).unwrap();
        assert_eq!(queue.len(), 7);
        assert_eq!(queue[0].provenance_label, "Generated purely with code");
        let _ = std::fs::remove_dir_all(&dir);
    }
}
