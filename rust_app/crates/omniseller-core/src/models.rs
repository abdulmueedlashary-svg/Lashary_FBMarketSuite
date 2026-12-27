use serde::{Deserialize, Serialize};
use serde_json::Value;

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct AccountSummary {
    pub id: String,
    pub name: String,
    #[serde(default = "default_sub_name")]
    pub sub_name: String,
    pub group: String,
    pub login_method: String,
    pub status: String,
    pub last_activity: String,
    pub ready: bool,
    pub blocked: bool,
    pub restriction: String,
    pub proxy: String,
    #[serde(default = "default_proxy_type")]
    pub proxy_type: String,
    #[serde(default)]
    pub proxy_enabled: bool,
    #[serde(default)]
    pub preferred_browser: String,
    #[serde(default)]
    pub browser_path: String,
    #[serde(default)]
    pub profile_dir: String,
    #[serde(default)]
    pub c_user: String,
    #[serde(default)]
    pub username: String,
    #[serde(default)]
    pub has_saved_cookies: bool,
}

fn default_sub_name() -> String {
    "Default".to_string()
}

fn default_proxy_type() -> String {
    "SOCKS5".to_string()
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AccountSaveRequest {
    pub id: Option<String>,
    pub name: String,
    pub group: Option<String>,
    pub login_method: Option<String>,
    pub username: Option<String>,
    pub password: Option<String>,
    pub cookies: Option<String>,
    pub c_user: Option<String>,
    pub two_factor_secret: Option<String>,
    pub profile_dir: Option<String>,
    pub preferred_browser: Option<String>,
    pub browser_path: Option<String>,
    pub status: Option<String>,
    pub proxy: Option<String>,
    pub proxy_type: Option<String>,
    pub proxy_enabled: Option<bool>,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ListingGroupSummary {
    pub name: String,
    pub listing_type: String,
    pub title_count: usize,
    pub description_present: bool,
    pub location_count: usize,
    pub image_count: usize,
    pub updated_at: String,
    pub data: Value,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct CampaignRecord {
    pub id: String,
    pub name: String,
    pub mode: String,
    pub account_ids: Vec<String>,
    pub group_name: String,
    pub locations: Vec<String>,
    pub enabled: bool,
    pub status: String,
    pub last_run: String,
    pub next_run: String,
    pub success_count: i64,
    pub failure_count: i64,
    pub attention_count: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct ScheduleRecord {
    pub id: String,
    pub name: String,
    pub campaign_id: String,
    pub schedule_type: String,
    pub target_date: String,
    pub target_time: String,
    pub weekdays: Vec<i32>,
    pub timezone: String,
    pub enabled: bool,
    pub last_run: String,
    pub next_run: String,
    pub last_result: String,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct JobRecord {
    pub id: String,
    pub account: String,
    pub job_type: String,
    pub status: String,
    pub message: String,
    pub created_at: String,
    pub updated_at: String,
    pub requested: i64,
    pub published: i64,
    pub attention: i64,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct DashboardMetrics {
    pub accounts_ready: usize,
    pub total_accounts: usize,
    pub listing_groups: usize,
    pub listings_today: i64,
    pub published_total: i64,
    pub needs_attention: i64,
    pub running_tasks: usize,
    pub success_rate: i64,
    pub storage_bytes: u64,
    pub storage_summary: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AutomationState {
    pub running: bool,
    pub paused: bool,
    pub run_id: String,
    pub status: String,
    pub stage: String,
    pub action: String,
    pub current: usize,
    pub total: usize,
    pub account_index: usize,
    pub account_total: usize,
    pub current_account: String,
    pub published: usize,
    pub drafts_saved: usize,
    pub failed: usize,
    pub needs_attention: usize,
}

impl Default for AutomationState {
    fn default() -> Self {
        Self {
            running: false,
            paused: false,
            run_id: String::new(),
            status: "idle".to_string(),
            stage: "Idle".to_string(),
            action: "Ready for Marketplace automation.".to_string(),
            current: 0,
            total: 0,
            account_index: 0,
            account_total: 0,
            current_account: String::new(),
            published: 0,
            drafts_saved: 0,
            failed: 0,
            needs_attention: 0,
        }
    }
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct UserProfileDto {
    pub uid: String,
    pub email: String,
    pub display_name: String,
    pub email_verified: bool,
    pub status: String,
    pub plan_id: String,
    pub plan_name: String,
    pub expires_at: String,
    pub seat_limit: i32,
    pub authorized_devices: Vec<String>,
    pub is_device_authorized: bool,
    pub account_id: String,
    pub suspension_reason: String,
    pub demo_used: bool,
    pub is_expired: bool,
}

#[derive(Debug, Clone, Serialize, Deserialize, Default)]
#[serde(rename_all = "camelCase")]
pub struct AuthSessionDto {
    pub signed_in: bool,
    pub user: Option<UserProfileDto>,
    pub hwid: String,
    pub device_name: String,
    pub license_allowed: bool,
    pub license_message: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AppSnapshot {
    pub app_name: String,
    pub version: String,
    pub updated_at: String,
    pub metrics: DashboardMetrics,
    pub automation: AutomationState,
    pub accounts: Vec<AccountSummary>,
    pub account_groups: Vec<String>,
    pub listing_groups: Vec<ListingGroupSummary>,
    pub campaigns: Vec<CampaignRecord>,
    pub schedules: Vec<ScheduleRecord>,
    pub jobs: Vec<JobRecord>,
    pub settings: Value,
    pub auth: AuthSessionDto,
}
