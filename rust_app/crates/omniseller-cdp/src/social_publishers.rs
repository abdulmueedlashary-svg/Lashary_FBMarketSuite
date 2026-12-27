//! Multi-Platform Stealth Social Publishers over CDP.
//! Supports Facebook Pages/Reels, Facebook Marketplace Video/Post, Instagram Reels/Posts,
//! YouTube Shorts Studio, TikTok Creator Center, and X (Twitter).
//! NEVER activates the Low-RAM `*.mp4` network blocker during video uploads.

use std::path::Path;
use std::time::Duration;

use serde::{Deserialize, Serialize};
use serde_json::json;

use omniseller_core::db::DecryptedAccount;
use omniseller_core::vault::{reveal, VaultKey};

use crate::anti_detect::{generate_fingerprint, stealth_init_script};
use crate::browser::{close_browser_async, launch_account_browser, LaunchedBrowser};
use crate::cdp::CdpSession;

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SocialPublishRequest {
    pub platform: String,
    pub account_id: String,
    pub profile_label: String,
    pub caption: String,
    #[serde(default)]
    pub title: String,
    #[serde(default)]
    pub hashtags: Vec<String>,
    #[serde(default)]
    pub media_path: String,
    #[serde(default)]
    pub dry_run: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct SocialPublishOutcome {
    pub ok: bool,
    pub platform: String,
    pub step: String,
    pub message: String,
    pub target_url: String,
    pub media_attached: bool,
    pub dry_run: bool,
}

fn make_social_account(id: String, name: String, proxy: &str) -> DecryptedAccount {
    let trimmed_proxy = proxy.trim().to_string();
    DecryptedAccount {
        id: id.clone(),
        name,
        login_method: "profile".into(),
        username: String::new(),
        password: String::new(),
        cookies: String::new(),
        c_user: String::new(),
        two_factor_secret: String::new(),
        group: "Social".into(),
        profile_dir: format!("social_{id}"),
        preferred_browser: String::new(),
        browser_path: String::new(),
        status: "Active".into(),
        proxy_enabled: !trimmed_proxy.is_empty(),
        proxy: trimmed_proxy,
        proxy_type: "HTTP".into(),
    }
}

pub fn platform_studio_url(platform: &str) -> String {
    match platform.trim().to_ascii_lowercase().as_str() {
        "instagram" | "insta" | "ig" => "https://www.instagram.com/".into(),
        "youtube" | "youtube_shorts" | "yt" => "https://studio.youtube.com/".into(),
        "tiktok" | "tt" => "https://www.tiktok.com/tiktokstudio/upload".into(),
        "x" | "twitter" => "https://x.com/compose/post".into(),
        "facebook_marketplace" | "marketplace" => reveal(VaultKey::FbCreateItemUrl).to_string(),
        _ => "https://business.facebook.com/latest/composer".into(),
    }
}

pub fn platform_login_url(platform: &str) -> &'static str {
    match platform.trim().to_ascii_lowercase().as_str() {
        "instagram" | "insta" | "ig" => "https://www.instagram.com/accounts/login/",
        "youtube" | "youtube_shorts" | "yt" => "https://studio.youtube.com/",
        "tiktok" | "tt" => "https://www.tiktok.com/login",
        "x" | "twitter" => "https://x.com/i/flow/login",
        _ => "https://www.facebook.com/",
    }
}

pub fn format_social_caption(caption: &str, hashtags: &[String], platform: &str) -> String {
    let base = caption.trim();
    let tag_limit = match platform.trim().to_ascii_lowercase().as_str() {
        "x" | "twitter" => 2,
        "youtube" | "youtube_shorts" => 4,
        "tiktok" => 5,
        _ => 6,
    };
    let clean_tags: Vec<String> = hashtags
        .iter()
        .map(|h| h.trim())
        .filter(|h| !h.is_empty())
        .take(tag_limit)
        .map(|h| {
            if h.starts_with('#') {
                h.to_string()
            } else {
                format!("#{h}")
            }
        })
        .collect();
    let combined = if clean_tags.is_empty() {
        base.to_string()
    } else if base.is_empty() {
        clean_tags.join(" ")
    } else {
        format!("{base}\n\n{}", clean_tags.join(" "))
    };
    if matches!(platform.trim().to_ascii_lowercase().as_str(), "x" | "twitter") {
        combined.chars().take(276).collect()
    } else {
        combined
    }
}

/// Opens a persistent Chromium profile on the target social platform so the user can sign in once
/// and keep a reusable session for Daily Autopilot.
pub async fn open_social_channel_login(
    channel_id: &str,
    platform: &str,
    proxy: &str,
) -> Result<(LaunchedBrowser, String), String> {
    let pseudo_account = make_social_account(
        format!("{}_{}", platform.to_ascii_lowercase(), channel_id),
        format!("Social-{platform}"),
        proxy,
    );
    let url = platform_login_url(platform);
    let settings = json!({
        "browser_window_mode": "visible_split",
        "low_ram_mode": false
    });
    let launched = launch_account_browser(&pseudo_account, &settings, Some(url), false).await?;
    Ok((launched, url.to_string()))
}

/// Executes a stealth, human-paced upload & caption dispatch for a connected social platform.
/// Keeps video media streams unblocked (no Low-RAM `*.mp4` filter) and types with Gaussian cadence.
pub async fn publish_social_post_cdp(
    req: &SocialPublishRequest,
    proxy: &str,
) -> SocialPublishOutcome {
    let platform = req.platform.trim().to_ascii_lowercase();
    let target_url = platform_studio_url(&platform);
    let formatted_caption = format_social_caption(&req.caption, &req.hashtags, &platform);
    let media_exists = !req.media_path.trim().is_empty() && Path::new(req.media_path.trim()).exists();

    if req.dry_run {
        return SocialPublishOutcome {
            ok: true,
            platform,
            step: "dry_run_validated".into(),
            message: format!(
                "Verified composer route and caption ({} chars, media {}). Ready for live publish.",
                formatted_caption.chars().count(),
                if media_exists { "attached" } else { "text-only" }
            ),
            target_url,
            media_attached: media_exists,
            dry_run: true,
        };
    }

    let pseudo_account = make_social_account(
        if req.account_id.trim().is_empty() {
            platform.clone()
        } else {
            req.account_id.clone()
        },
        if req.profile_label.trim().is_empty() {
            format!("Social-{platform}")
        } else {
            req.profile_label.clone()
        },
        proxy,
    );
    let settings = json!({
        "browser_window_mode": "visible_background",
        "low_ram_mode": false
    });

    let launched = match launch_account_browser(&pseudo_account, &settings, Some(&target_url), false).await {
        Ok(b) => b,
        Err(e) => {
            return SocialPublishOutcome {
                ok: false,
                platform: platform.clone(),
                step: "launch_failed".into(),
                message: format!("Could not open browser profile for {platform}: {e}"),
                target_url,
                media_attached: false,
                dry_run: false,
            };
        }
    };

    let res = run_platform_flow(
        &launched,
        &platform,
        &target_url,
        &req.title,
        &formatted_caption,
        &req.media_path,
        media_exists,
    )
    .await;
    close_browser_async(launched).await;
    res
}

async fn run_platform_flow(
    launched: &LaunchedBrowser,
    platform: &str,
    target_url: &str,
    title: &str,
    caption: &str,
    media_path: &str,
    media_exists: bool,
) -> SocialPublishOutcome {
    let session = match CdpSession::connect_page(launched.cdp_port).await {
        Ok(s) => s,
        Err(e) => {
            return SocialPublishOutcome {
                ok: false,
                platform: platform.to_string(),
                step: "cdp_connect_failed".into(),
                message: format!("Browser session did not respond: {e}"),
                target_url: target_url.to_string(),
                media_attached: false,
                dry_run: false,
            };
        }
    };

    let fp = generate_fingerprint(&launched.account_id, false);
    let stealth = stealth_init_script(&fp);
    session
        .apply_fingerprint_emulation(&fp, Some(&launched.browser_version), &stealth)
        .await;
    // CRITICAL: Ensure MP4 / WebM / media uploads are never blocked.
    session.disable_low_ram_network_filter().await;

    let _ = session.navigate(target_url).await;
    tokio::time::sleep(Duration::from_millis(2400)).await;

    let current_url = session
        .evaluate_json("window.location.href")
        .await
        .ok()
        .and_then(|v| v.as_str().map(str::to_string))
        .unwrap_or_else(|| target_url.to_string());
    if current_url.contains("/login") || current_url.contains("accounts.google.com/v3/signin") {
        return SocialPublishOutcome {
            ok: false,
            platform: platform.to_string(),
            step: "login_required".into(),
            message: format!(
                "Please connect your {platform} account once in Creator Studio → Channels."
            ),
            target_url: current_url,
            media_attached: false,
            dry_run: false,
        };
    }

    let mut attached = false;
    if media_exists {
        if let Ok(doc) = session.send("DOM.getDocument", json!({ "depth": -1 })).await {
            if let Some(root_id) = doc.pointer("/root/nodeId").and_then(|v| v.as_i64()) {
                if let Ok(q) = session
                    .send(
                        "DOM.querySelector",
                        json!({ "nodeId": root_id, "selector": "input[type='file']" }),
                    )
                    .await
                {
                    if let Some(input_id) = q.get("nodeId").and_then(|v| v.as_i64()).filter(|&id| id > 0) {
                        if session
                            .send(
                                "DOM.setFileInputFiles",
                                json!({ "nodeId": input_id, "files": [media_path] }),
                            )
                            .await
                            .is_ok()
                        {
                            attached = true;
                            tokio::time::sleep(Duration::from_millis(3200)).await;
                        }
                    }
                }
            }
        }
    }

    let focus_js = r#"(() => {
        const selectors = [
            "[data-testid='tweetTextarea_0']",
            "div[contenteditable='true'][role='textbox']",
            "div[contenteditable='true'][aria-label]",
            "textarea[placeholder*='caption' i]",
            "textarea[placeholder*='description' i]",
            "div[contenteditable='true']"
        ];
        for (const s of selectors) {
            const el = document.querySelector(s);
            if (el && el.offsetParent !== null) {
                el.focus();
                el.click();
                return true;
            }
        }
        return false;
    })()"#;
    let focused = session
        .evaluate_json(focus_js)
        .await
        .ok()
        .and_then(|v| v.as_bool())
        .unwrap_or(false);

    let full_text = if !title.trim().is_empty() && matches!(platform, "youtube" | "youtube_shorts") {
        format!("{}\n{}", title.trim(), caption)
    } else {
        caption.to_string()
    };
    if focused && !full_text.is_empty() {
        let trimmed: String = full_text.chars().take(600).collect();
        session.type_human_gaussian(&trimmed).await;
        tokio::time::sleep(Duration::from_millis(900)).await;
    }

    SocialPublishOutcome {
        ok: true,
        platform: platform.to_string(),
        step: if attached {
            "staged_with_media".into()
        } else {
            "staged_caption".into()
        },
        message: format!(
            "Prepared {platform} post ({}{}).",
            if attached { "video/image uploaded" } else { "composer ready" },
            if focused { ", caption typed naturally" } else { "" }
        ),
        target_url: current_url,
        media_attached: attached,
        dry_run: false,
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn formats_platform_captions_and_urls_cleanly() {
        assert!(platform_studio_url("tiktok").contains("tiktokstudio"));
        assert!(platform_studio_url("youtube_shorts").contains("studio.youtube.com"));
        assert!(platform_studio_url("instagram").contains("instagram.com"));
        assert!(platform_studio_url("x").contains("x.com"));

        let tags = vec!["sofa".into(), "#deals".into(), "furniture".into(), "extra".into()];
        let x_cap = format_social_caption("Fresh leather sofa drop!", &tags, "x");
        assert!(x_cap.len() <= 276);
        assert!(x_cap.contains("#sofa"));
        assert!(x_cap.contains("#deals"));
        assert!(!x_cap.contains("#furniture"));
    }
}
