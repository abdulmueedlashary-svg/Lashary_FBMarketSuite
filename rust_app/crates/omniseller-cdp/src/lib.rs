pub mod anti_detect;
pub mod browser;
pub mod cdp;
pub mod social_publishers;
pub mod workflows;

pub use anti_detect::{
    generate_fingerprint, low_ram_chromium_args, quiet_chromium_args, stealth_init_script,
    ua_override_params, FingerprintProfile,
};
pub use browser::{
    active_browser_worker_pids, close_browser, close_browser_async, detect_browsers,
    launch_account_browser, shared_browser_registry, BrowserRegistry, BrowserWindowMode,
    DetectedBrowsers, LaunchedBrowser,
};
pub use social_publishers::{
    format_social_caption, open_social_channel_login, platform_login_url, platform_studio_url,
    publish_social_post_cdp, SocialPublishOutcome, SocialPublishRequest,
};
pub use workflows::{
    audit_ghosted_listing_cdp, compute_sharded_total_steps, create_facebook_account_cdp,
    dispatch_lead_recovery_cdp, extract_live_session_cdp, hunt_group_leads_cdp,
    load_group_posts_history, open_and_sync_account_cdp, register_focus_listener,
    run_auto_reply_dispatch_cdp, run_group_suite_cdp, run_marketplace_cdp_batch,
    run_marketplace_sharded_batch, run_organic_engagement_cdp, scan_auto_reply_inbox_cdp,
    scrape_marketplace_listings_cdp, validate_dry_run, warmup_account_cdp, AutoReplyOutcome,
    DryRunReport, MarketplaceBatchOutcome, RecordedItemOutcome, ScannedGroupLead,
    ScrapedMarketplaceItem, WorkerFocusEvent,
};
