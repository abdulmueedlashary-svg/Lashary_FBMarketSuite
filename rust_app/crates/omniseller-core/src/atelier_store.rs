use chrono::Utc;
use rusqlite::{params, Connection};
use serde::{Deserialize, Serialize};
use serde_json::{json, Value};
use uuid::Uuid;

use crate::db::Database;

pub const CURRENT_SCHEMA_VERSION: i32 = 2;

const ATELIER_V2_STATEMENTS: &[&str] = &[
    "CREATE TABLE IF NOT EXISTS notifications (
        id TEXT PRIMARY KEY,
        dedup_key TEXT NOT NULL DEFAULT '',
        category TEXT NOT NULL DEFAULT 'system',
        priority TEXT NOT NULL DEFAULT 'normal',
        title TEXT NOT NULL,
        body TEXT NOT NULL,
        action_label TEXT NOT NULL DEFAULT '',
        action_route TEXT NOT NULL DEFAULT '',
        action_payload_json TEXT NOT NULL DEFAULT '{}',
        is_read INTEGER NOT NULL DEFAULT 0,
        dismissed INTEGER NOT NULL DEFAULT 0,
        snoozed_until TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL
    )",
    "CREATE INDEX IF NOT EXISTS idx_notifications_created ON notifications(created_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_notifications_dedup ON notifications(dedup_key, created_at DESC)",
    "CREATE TABLE IF NOT EXISTS ai_crew_members (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        avatar TEXT NOT NULL DEFAULT 'spark',
        color TEXT NOT NULL DEFAULT '#10B981',
        role TEXT NOT NULL,
        provider TEXT NOT NULL DEFAULT 'opencode',
        model TEXT NOT NULL DEFAULT 'auto',
        effort TEXT NOT NULL DEFAULT 'high',
        skills_json TEXT NOT NULL DEFAULT '[]',
        permissions_json TEXT NOT NULL DEFAULT '[]',
        assigned_project TEXT NOT NULL DEFAULT '',
        budget_mb INTEGER NOT NULL DEFAULT 256,
        fallback_provider TEXT NOT NULL DEFAULT 'openrouter',
        active INTEGER NOT NULL DEFAULT 1,
        is_standby_supervisor INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL
    )",
    "CREATE TABLE IF NOT EXISTS production_jobs (
        id TEXT PRIMARY KEY,
        idempotency_key TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL,
        brief TEXT NOT NULL DEFAULT '',
        project_id TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL DEFAULT 'queued',
        phase_label TEXT NOT NULL DEFAULT 'Queued',
        progress_measured REAL,
        total_units INTEGER NOT NULL DEFAULT 0,
        completed_units INTEGER NOT NULL DEFAULT 0,
        duration_secs REAL NOT NULL DEFAULT 10.0,
        fps INTEGER NOT NULL DEFAULT 24,
        resolution TEXT NOT NULL DEFAULT '1280x720',
        engine TEXT NOT NULL DEFAULT 'blender_eevee',
        output_path TEXT NOT NULL DEFAULT '',
        preview_path TEXT NOT NULL DEFAULT '',
        metadata_json TEXT NOT NULL DEFAULT '{}',
        error_text TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )",
    "CREATE INDEX IF NOT EXISTS idx_prod_jobs_status ON production_jobs(status, updated_at DESC)",
    "CREATE INDEX IF NOT EXISTS idx_prod_jobs_idem ON production_jobs(idempotency_key)",
    "CREATE TABLE IF NOT EXISTS production_tasks (
        id TEXT PRIMARY KEY,
        job_id TEXT NOT NULL,
        name TEXT NOT NULL,
        role TEXT NOT NULL,
        assigned_crew_id TEXT NOT NULL DEFAULT '',
        depends_on_json TEXT NOT NULL DEFAULT '[]',
        priority INTEGER NOT NULL DEFAULT 50,
        status TEXT NOT NULL DEFAULT 'queued',
        lease_owner TEXT NOT NULL DEFAULT '',
        lease_expires_at TEXT NOT NULL DEFAULT '',
        heartbeat_at TEXT NOT NULL DEFAULT '',
        retry_count INTEGER NOT NULL DEFAULT 0,
        max_retries INTEGER NOT NULL DEFAULT 2,
        owned_files_json TEXT NOT NULL DEFAULT '[]',
        checkpoint_json TEXT NOT NULL DEFAULT '{}',
        result_json TEXT NOT NULL DEFAULT '{}',
        error_text TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )",
    "CREATE INDEX IF NOT EXISTS idx_prod_tasks_job ON production_tasks(job_id, priority DESC)",
    "CREATE TABLE IF NOT EXISTS cinema_projects (
        id TEXT PRIMARY KEY,
        title TEXT NOT NULL,
        brief TEXT NOT NULL DEFAULT '',
        duration_secs REAL NOT NULL DEFAULT 10.0,
        fps INTEGER NOT NULL DEFAULT 24,
        width INTEGER NOT NULL DEFAULT 1280,
        height INTEGER NOT NULL DEFAULT 720,
        aspect_ratio TEXT NOT NULL DEFAULT '16:9',
        engine TEXT NOT NULL DEFAULT 'blender_eevee',
        blend_path TEXT NOT NULL DEFAULT '',
        script_json TEXT NOT NULL DEFAULT '{}',
        storyboard_json TEXT NOT NULL DEFAULT '[]',
        shots_json TEXT NOT NULL DEFAULT '[]',
        characters_json TEXT NOT NULL DEFAULT '[]',
        audio_json TEXT NOT NULL DEFAULT '{}',
        render_manifest_json TEXT NOT NULL DEFAULT '{}',
        revision INTEGER NOT NULL DEFAULT 1,
        updated_at TEXT NOT NULL
    )",
    "CREATE TABLE IF NOT EXISTS qa_issues (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL DEFAULT '',
        job_id TEXT NOT NULL DEFAULT '',
        scene_id TEXT NOT NULL DEFAULT '',
        shot_id TEXT NOT NULL DEFAULT '',
        frame_range TEXT NOT NULL DEFAULT '',
        evidence_path TEXT NOT NULL DEFAULT '',
        description TEXT NOT NULL,
        severity TEXT NOT NULL DEFAULT 'warning',
        assigned_crew TEXT NOT NULL DEFAULT '',
        proposed_fix TEXT NOT NULL DEFAULT '',
        state TEXT NOT NULL DEFAULT 'open',
        verification_note TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )",
    "CREATE INDEX IF NOT EXISTS idx_qa_issues_proj ON qa_issues(project_id, state)",
    "CREATE TABLE IF NOT EXISTS editor_timelines (
        id TEXT PRIMARY KEY,
        project_id TEXT NOT NULL DEFAULT '',
        title TEXT NOT NULL,
        width INTEGER NOT NULL DEFAULT 1920,
        height INTEGER NOT NULL DEFAULT 1080,
        fps INTEGER NOT NULL DEFAULT 24,
        duration_secs REAL NOT NULL DEFAULT 0.0,
        tracks_json TEXT NOT NULL DEFAULT '[]',
        markers_json TEXT NOT NULL DEFAULT '[]',
        export_settings_json TEXT NOT NULL DEFAULT '{}',
        revision INTEGER NOT NULL DEFAULT 1,
        updated_at TEXT NOT NULL
    )",
    "CREATE TABLE IF NOT EXISTS asset_library (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        asset_type TEXT NOT NULL DEFAULT 'document',
        file_path TEXT NOT NULL,
        thumbnail_path TEXT NOT NULL DEFAULT '',
        sha256 TEXT NOT NULL DEFAULT '',
        size_bytes INTEGER NOT NULL DEFAULT 0,
        folder TEXT NOT NULL DEFAULT 'General',
        tags_json TEXT NOT NULL DEFAULT '[]',
        favorite INTEGER NOT NULL DEFAULT 0,
        source_provider TEXT NOT NULL DEFAULT 'local',
        author TEXT NOT NULL DEFAULT '',
        license TEXT NOT NULL DEFAULT 'User Owned',
        commercial_allowed INTEGER NOT NULL DEFAULT 1,
        attribution TEXT NOT NULL DEFAULT '',
        used_by_projects_json TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL
    )",
    "CREATE INDEX IF NOT EXISTS idx_assets_type ON asset_library(asset_type, created_at DESC)",
    "CREATE TABLE IF NOT EXISTS listing_folders (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL UNIQUE,
        color TEXT NOT NULL DEFAULT '#10B981',
        favorite INTEGER NOT NULL DEFAULT 0,
        archived INTEGER NOT NULL DEFAULT 0,
        group_names_json TEXT NOT NULL DEFAULT '[]',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )",
    "CREATE TABLE IF NOT EXISTS downloads (
        id TEXT PRIMARY KEY,
        name TEXT NOT NULL,
        category TEXT NOT NULL DEFAULT 'dependency',
        url TEXT NOT NULL,
        dest_path TEXT NOT NULL,
        expected_sha256 TEXT NOT NULL DEFAULT '',
        actual_sha256 TEXT NOT NULL DEFAULT '',
        total_bytes INTEGER NOT NULL DEFAULT 0,
        downloaded_bytes INTEGER NOT NULL DEFAULT 0,
        status TEXT NOT NULL DEFAULT 'queued',
        error_text TEXT NOT NULL DEFAULT '',
        created_at TEXT NOT NULL,
        updated_at TEXT NOT NULL
    )",
];

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct NotificationRecord {
    pub id: String,
    pub dedup_key: String,
    pub category: String,
    pub priority: String,
    pub title: String,
    pub body: String,
    pub action_label: String,
    pub action_route: String,
    pub action_payload: Value,
    pub is_read: bool,
    pub dismissed: bool,
    pub snoozed_until: String,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AiCrewMember {
    pub id: String,
    pub name: String,
    pub avatar: String,
    pub color: String,
    pub role: String,
    pub provider: String,
    pub model: String,
    pub effort: String,
    pub skills: Vec<String>,
    pub permissions: Vec<String>,
    pub assigned_project: String,
    pub budget_mb: u32,
    pub fallback_provider: String,
    pub active: bool,
    pub is_standby_supervisor: bool,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProductionJobRecord {
    pub id: String,
    pub idempotency_key: String,
    pub title: String,
    pub brief: String,
    pub project_id: String,
    pub status: String,
    pub phase_label: String,
    /// `None` when indeterminate; `Some(0.0..=100.0)` ONLY when computed from real measured units/frames.
    pub progress_measured: Option<f32>,
    pub total_units: u32,
    pub completed_units: u32,
    pub duration_secs: f64,
    pub fps: u32,
    pub resolution: String,
    pub engine: String,
    pub output_path: String,
    pub preview_path: String,
    pub metadata: Value,
    pub error_text: String,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ProductionTaskRecord {
    pub id: String,
    pub job_id: String,
    pub name: String,
    pub role: String,
    pub assigned_crew_id: String,
    pub depends_on: Vec<String>,
    pub priority: i32,
    pub status: String,
    pub lease_owner: String,
    pub lease_expires_at: String,
    pub heartbeat_at: String,
    pub retry_count: u32,
    pub max_retries: u32,
    pub owned_files: Vec<String>,
    pub checkpoint: Value,
    pub result: Value,
    pub error_text: String,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct CinemaProjectRecord {
    pub id: String,
    pub title: String,
    pub brief: String,
    pub duration_secs: f64,
    pub fps: u32,
    pub width: u32,
    pub height: u32,
    pub aspect_ratio: String,
    pub engine: String,
    pub blend_path: String,
    pub script: Value,
    pub storyboard: Value,
    pub shots: Value,
    pub characters: Value,
    pub audio: Value,
    pub render_manifest: Value,
    pub revision: u32,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct QaIssueRecord {
    pub id: String,
    pub project_id: String,
    pub job_id: String,
    pub scene_id: String,
    pub shot_id: String,
    pub frame_range: String,
    pub evidence_path: String,
    pub description: String,
    pub severity: String,
    pub assigned_crew: String,
    pub proposed_fix: String,
    pub state: String,
    pub verification_note: String,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct EditorTimelineRecord {
    pub id: String,
    pub project_id: String,
    pub title: String,
    pub width: u32,
    pub height: u32,
    pub fps: u32,
    pub duration_secs: f64,
    pub tracks: Value,
    pub markers: Value,
    pub export_settings: Value,
    pub revision: u32,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct AssetLibraryRecord {
    pub id: String,
    pub name: String,
    pub asset_type: String,
    pub file_path: String,
    pub thumbnail_path: String,
    pub sha256: String,
    pub size_bytes: u64,
    pub folder: String,
    pub tags: Vec<String>,
    pub favorite: bool,
    pub source_provider: String,
    pub author: String,
    pub license: String,
    pub commercial_allowed: bool,
    pub attribution: String,
    pub used_by_projects: Vec<String>,
    pub created_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct ListingFolderRecord {
    pub id: String,
    pub name: String,
    pub color: String,
    pub favorite: bool,
    pub archived: bool,
    pub group_names: Vec<String>,
    pub created_at: String,
    pub updated_at: String,
}

#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(rename_all = "camelCase")]
pub struct DownloadRecord {
    pub id: String,
    pub name: String,
    pub category: String,
    pub url: String,
    pub dest_path: String,
    pub expected_sha256: String,
    pub actual_sha256: String,
    pub total_bytes: u64,
    pub downloaded_bytes: u64,
    pub status: String,
    pub error_text: String,
    pub created_at: String,
    pub updated_at: String,
}

pub fn run_atelier_migrations(conn: &Connection) -> Result<(), String> {
    let ver: i32 = conn
        .query_row("PRAGMA user_version", [], |r| r.get(0))
        .unwrap_or(0);
    if ver < CURRENT_SCHEMA_VERSION {
        for stmt in ATELIER_V2_STATEMENTS {
            conn.execute_batch(stmt)
                .map_err(|e| format!("Atelier v2 migration failed: {e}"))?;
        }
        conn.execute_batch(&format!("PRAGMA user_version = {CURRENT_SCHEMA_VERSION};"))
            .map_err(|e| format!("Failed updating PRAGMA user_version: {e}"))?;
    } else {
        // Ensure tables exist idempotently even if a backup was partially restored.
        for stmt in ATELIER_V2_STATEMENTS {
            conn.execute_batch(stmt)
                .map_err(|e| format!("Atelier table check failed: {e}"))?;
        }
    }
    seed_default_ai_crew_conn(conn)?;
    Ok(())
}

pub fn default_crew_roster_for_preset(preset: &str) -> Vec<AiCrewMember> {
    let now = Utc::now().to_rfc3339();
    let mk = |id: &str, name: &str, avatar: &str, color: &str, role: &str, effort: &str, skills: &[&str], perms: &[&str], standby: bool| -> AiCrewMember {
        AiCrewMember {
            id: id.into(),
            name: name.into(),
            avatar: avatar.into(),
            color: color.into(),
            role: role.into(),
            provider: "opencode".into(),
            model: "auto".into(),
            effort: effort.into(),
            skills: skills.iter().map(|s| s.to_string()).collect(),
            permissions: perms.iter().map(|s| s.to_string()).collect(),
            assigned_project: String::new(),
            budget_mb: 256,
            fallback_provider: "openrouter".into(),
            active: true,
            is_standby_supervisor: standby,
            updated_at: now.clone(),
        }
    };

    let full = vec![
        mk("crew_aria", "Aria", "director", "#10B981", "Film Director", "high", &["directing", "story", "qa_review"], &["orchestrate", "blender", "render", "qa"], false),
        mk("crew_nova", "Nova", "writer", "#3B82F6", "Screenwriter", "high", &["screenplay", "dialogue", "storyboard"], &["write_script", "storyboard"], false),
        mk("crew_kai", "Kai", "world", "#14B8A6", "Environment Artist", "medium", &["blender_terrain", "foliage", "water"], &["blender", "assets"], false),
        mk("crew_kira", "Kira", "camera", "#F43F5E", "Cinematographer", "high", &["camera_rig", "framing", "dof"], &["blender", "camera"], false),
        mk("crew_atlas", "Atlas", "character", "#F59E0B", "Character Artist", "high", &["rigging", "animation", "pose"], &["blender", "assets"], false),
        mk("crew_iris", "Iris", "lighting", "#A855F7", "Lighting Artist", "medium", &["nishita_sky", "volumetrics", "grading"], &["blender", "materials"], false),
        mk("crew_vex", "Vex", "sound", "#EC4899", "Sound Director", "medium", &["ambience", "foley", "mixing"], &["audio", "ffmpeg"], false),
        mk("crew_vera", "Vera", "qa", "#06B6D4", "Visual Quality Inspector", "medium", &["frame_qa", "exposure", "audio_sync"], &["qa_read", "issue_log"], false),
        mk("crew_orin", "Orin", "editor", "#EAB308", "Film Editor", "medium", &["timeline", "transitions", "export"], &["editor", "ffmpeg"], false),
        mk("crew_sora", "Sora", "supervisor", "#8B5CF6", "Executive Producer", "high", &["failover", "checkpoints", "budget"], &["orchestrate", "recover"], true),
    ];

    match preset.trim().to_ascii_lowercase().as_str() {
        "solo_creator" => full.into_iter().filter(|m| matches!(m.id.as_str(), "crew_aria" | "crew_orin" | "crew_sora")).collect(),
        "small_studio" => full.into_iter().filter(|m| matches!(m.id.as_str(), "crew_aria" | "crew_nova" | "crew_kai" | "crew_kira" | "crew_vera" | "crew_sora")).collect(),
        "fast_preview" => full.into_iter().map(|mut m| { m.effort = "low".into(); m }).filter(|m| matches!(m.id.as_str(), "crew_aria" | "crew_kai" | "crew_kira" | "crew_orin" | "crew_sora")).collect(),
        "high_quality" => full.into_iter().map(|mut m| { m.effort = "max".into(); m }).collect(),
        _ => full, // full_production_crew / custom
    }
}

fn seed_default_ai_crew_conn(conn: &Connection) -> Result<(), String> {
    let count: i64 = conn
        .query_row("SELECT COUNT(*) FROM ai_crew_members", [], |r| r.get(0))
        .unwrap_or(0);
    if count > 0 {
        return Ok(());
    }
    for m in default_crew_roster_for_preset("full_production_crew") {
        upsert_ai_crew_conn(conn, &m)?;
    }
    Ok(())
}

fn upsert_ai_crew_conn(conn: &Connection, m: &AiCrewMember) -> Result<(), String> {
    conn.execute(
        "INSERT OR REPLACE INTO ai_crew_members
         (id, name, avatar, color, role, provider, model, effort, skills_json, permissions_json,
          assigned_project, budget_mb, fallback_provider, active, is_standby_supervisor, updated_at)
         VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, ?10, ?11, ?12, ?13, ?14, ?15, ?16)",
        params![
            m.id,
            m.name,
            m.avatar,
            m.color,
            m.role,
            m.provider,
            m.model,
            m.effort,
            serde_json::to_string(&m.skills).unwrap_or_else(|_| "[]".into()),
            serde_json::to_string(&m.permissions).unwrap_or_else(|_| "[]".into()),
            m.assigned_project,
            m.budget_mb as i64,
            m.fallback_provider,
            if m.active { 1 } else { 0 },
            if m.is_standby_supervisor { 1 } else { 0 },
            m.updated_at,
        ],
    )
    .map_err(|e| e.to_string())?;
    Ok(())
}

impl Database {
    // ── Notifications ────────────────────────────────────────────────────────
    pub fn push_notification(
        &self,
        category: &str,
        priority: &str,
        title: &str,
        body: &str,
        dedup_key: &str,
        action_label: &str,
        action_route: &str,
        action_payload: Value,
    ) -> Result<NotificationRecord, String> {
        let now = Utc::now();
        let now_iso = now.to_rfc3339();
        let clean_dedup = dedup_key.trim();
        let conn = self.conn_lock()?;

        // Deduplicate identical notifications within a 5-minute window to prevent spam.
        if !clean_dedup.is_empty() {
            let cutoff = (now - chrono::Duration::minutes(5)).to_rfc3339();
            let existing: Option<String> = conn
                .query_row(
                    "SELECT id FROM notifications WHERE dedup_key = ?1 AND dismissed = 0 AND created_at >= ?2 ORDER BY created_at DESC LIMIT 1",
                    params![clean_dedup, cutoff],
                    |r| r.get(0),
                )
                .ok();
            if let Some(existing_id) = existing {
                conn.execute(
                    "UPDATE notifications SET title = ?1, body = ?2, is_read = 0, created_at = ?3, action_label = ?4, action_route = ?5, action_payload_json = ?6 WHERE id = ?7",
                    params![
                        title,
                        body,
                        now_iso,
                        action_label,
                        action_route,
                        serde_json::to_string(&action_payload).unwrap_or_else(|_| "{}".into()),
                        existing_id,
                    ],
                )
                .map_err(|e| e.to_string())?;
                return Ok(NotificationRecord {
                    id: existing_id,
                    dedup_key: clean_dedup.to_string(),
                    category: category.to_string(),
                    priority: priority.to_string(),
                    title: title.to_string(),
                    body: body.to_string(),
                    action_label: action_label.to_string(),
                    action_route: action_route.to_string(),
                    action_payload,
                    is_read: false,
                    dismissed: false,
                    snoozed_until: String::new(),
                    created_at: now_iso,
                });
            }
        }

        let rec = NotificationRecord {
            id: format!("ntf_{}", &Uuid::new_v4().simple().to_string()[..12]),
            dedup_key: clean_dedup.to_string(),
            category: category.to_string(),
            priority: priority.to_string(),
            title: title.to_string(),
            body: body.to_string(),
            action_label: action_label.to_string(),
            action_route: action_route.to_string(),
            action_payload: action_payload.clone(),
            is_read: false,
            dismissed: false,
            snoozed_until: String::new(),
            created_at: now_iso.clone(),
        };
        conn.execute(
            "INSERT INTO notifications (id, dedup_key, category, priority, title, body, action_label, action_route, action_payload_json, is_read, dismissed, snoozed_until, created_at)
             VALUES (?1, ?2, ?3, ?4, ?5, ?6, ?7, ?8, ?9, 0, 0, '', ?10)",
            params![
                rec.id,
                rec.dedup_key,
                rec.category,
                rec.priority,
                rec.title,
                rec.body,
                rec.action_label,
                rec.action_route,
                serde_json::to_string(&action_payload).unwrap_or_else(|_| "{}".into()),
                now_iso,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(rec)
    }

    pub fn list_notifications(&self, limit: usize, include_dismissed: bool) -> Result<Vec<NotificationRecord>, String> {
        let conn = self.conn_lock()?;
        let sql = if include_dismissed {
            "SELECT id, dedup_key, category, priority, title, body, action_label, action_route, action_payload_json, is_read, dismissed, snoozed_until, created_at
             FROM notifications ORDER BY created_at DESC LIMIT ?1"
        } else {
            "SELECT id, dedup_key, category, priority, title, body, action_label, action_route, action_payload_json, is_read, dismissed, snoozed_until, created_at
             FROM notifications WHERE dismissed = 0 ORDER BY created_at DESC LIMIT ?1"
        };
        let mut stmt = conn.prepare(sql).map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![limit.clamp(1, 500) as i64], |r| {
                let payload_str: String = r.get(8)?;
                Ok(NotificationRecord {
                    id: r.get(0)?,
                    dedup_key: r.get(1)?,
                    category: r.get(2)?,
                    priority: r.get(3)?,
                    title: r.get(4)?,
                    body: r.get(5)?,
                    action_label: r.get(6)?,
                    action_route: r.get(7)?,
                    action_payload: serde_json::from_str(&payload_str).unwrap_or_else(|_| json!({})),
                    is_read: r.get::<_, i64>(9)? != 0,
                    dismissed: r.get::<_, i64>(10)? != 0,
                    snoozed_until: r.get(11)?,
                    created_at: r.get(12)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn mark_notification_read(&self, id: &str, read: bool) -> Result<(), String> {
        let conn = self.conn_lock()?;
        conn.execute(
            "UPDATE notifications SET is_read = ?1 WHERE id = ?2",
            params![if read { 1 } else { 0 }, id],
        )
        .map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn mark_all_notifications_read(&self) -> Result<(), String> {
        let conn = self.conn_lock()?;
        conn.execute("UPDATE notifications SET is_read = 1 WHERE dismissed = 0", [])
            .map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn dismiss_notification(&self, id: &str) -> Result<(), String> {
        let conn = self.conn_lock()?;
        conn.execute("UPDATE notifications SET dismissed = 1, is_read = 1 WHERE id = ?1", params![id])
            .map_err(|e| e.to_string())?;
        Ok(())
    }

    pub fn snooze_notification(&self, id: &str, minutes: i64) -> Result<String, String> {
        let until = (Utc::now() + chrono::Duration::minutes(minutes.clamp(5, 10_080))).to_rfc3339();
        let conn = self.conn_lock()?;
        conn.execute(
            "UPDATE notifications SET snoozed_until = ?1, is_read = 1 WHERE id = ?2",
            params![until, id],
        )
        .map_err(|e| e.to_string())?;
        Ok(until)
    }

    // ── AI Development Team Crew ─────────────────────────────────────────────
    pub fn list_ai_crew(&self) -> Result<Vec<AiCrewMember>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, name, avatar, color, role, provider, model, effort, skills_json, permissions_json,
                        assigned_project, budget_mb, fallback_provider, active, is_standby_supervisor, updated_at
                 FROM ai_crew_members ORDER BY is_standby_supervisor ASC, name ASC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                let sk: String = r.get(8)?;
                let pm: String = r.get(9)?;
                Ok(AiCrewMember {
                    id: r.get(0)?,
                    name: r.get(1)?,
                    avatar: r.get(2)?,
                    color: r.get(3)?,
                    role: r.get(4)?,
                    provider: r.get(5)?,
                    model: r.get(6)?,
                    effort: r.get(7)?,
                    skills: serde_json::from_str(&sk).unwrap_or_default(),
                    permissions: serde_json::from_str(&pm).unwrap_or_default(),
                    assigned_project: r.get(10)?,
                    budget_mb: r.get::<_, i64>(11)?.max(64) as u32,
                    fallback_provider: r.get(12)?,
                    active: r.get::<_, i64>(13)? != 0,
                    is_standby_supervisor: r.get::<_, i64>(14)? != 0,
                    updated_at: r.get(15)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn upsert_ai_crew_member(&self, mut member: AiCrewMember) -> Result<Vec<AiCrewMember>, String> {
        if member.id.trim().is_empty() {
            member.id = format!("crew_{}", &Uuid::new_v4().simple().to_string()[..10]);
        }
        member.updated_at = Utc::now().to_rfc3339();
        {
            let conn = self.conn_lock()?;
            upsert_ai_crew_conn(&conn, &member)?;
        }
        self.list_ai_crew()
    }

    pub fn delete_ai_crew_member(&self, id: &str) -> Result<Vec<AiCrewMember>, String> {
        {
            let conn = self.conn_lock()?;
            conn.execute("DELETE FROM ai_crew_members WHERE id = ?1", params![id])
                .map_err(|e| e.to_string())?;
        }
        self.list_ai_crew()
    }

    pub fn apply_ai_team_preset(&self, preset: &str) -> Result<Vec<AiCrewMember>, String> {
        let roster = default_crew_roster_for_preset(preset);
        {
            let conn = self.conn_lock()?;
            conn.execute("DELETE FROM ai_crew_members", [])
                .map_err(|e| e.to_string())?;
            for m in &roster {
                upsert_ai_crew_conn(&conn, m)?;
            }
        }
        self.list_ai_crew()
    }

    // ── Persistent Production Jobs & Task DAG ────────────────────────────────
    pub fn create_production_job_idempotent(
        &self,
        mut job: ProductionJobRecord,
    ) -> Result<(ProductionJobRecord, bool), String> {
        if !job.idempotency_key.trim().is_empty() {
            let existing: Option<String> = {
                let conn = self.conn_lock()?;
                conn.query_row(
                    "SELECT id FROM production_jobs WHERE idempotency_key = ?1 AND status NOT IN ('failed', 'cancelled') LIMIT 1",
                    params![job.idempotency_key.trim()],
                    |r| r.get(0),
                )
                .ok()
            };
            if let Some(eid) = existing {
                if let Some(found) = self.get_production_job(&eid)? {
                    return Ok((found, false));
                }
            }
        }
        let now = Utc::now().to_rfc3339();
        if job.id.trim().is_empty() {
            job.id = format!("job_{}", &Uuid::new_v4().simple().to_string()[..12]);
        }
        if job.created_at.is_empty() {
            job.created_at = now.clone();
        }
        job.updated_at = now;
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO production_jobs
             (id, idempotency_key, title, brief, project_id, status, phase_label, progress_measured,
              total_units, completed_units, duration_secs, fps, resolution, engine, output_path,
              preview_path, metadata_json, error_text, created_at, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16,?17,?18,?19,?20)",
            params![
                job.id,
                job.idempotency_key,
                job.title,
                job.brief,
                job.project_id,
                job.status,
                job.phase_label,
                job.progress_measured.map(|v| v as f64),
                job.total_units as i64,
                job.completed_units as i64,
                job.duration_secs,
                job.fps as i64,
                job.resolution,
                job.engine,
                job.output_path,
                job.preview_path,
                serde_json::to_string(&job.metadata).unwrap_or_else(|_| "{}".into()),
                job.error_text,
                job.created_at,
                job.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok((job, true))
    }

    pub fn update_production_job(&self, mut job: ProductionJobRecord) -> Result<ProductionJobRecord, String> {
        job.updated_at = Utc::now().to_rfc3339();
        let conn = self.conn_lock()?;
        conn.execute(
            "UPDATE production_jobs SET title=?1, brief=?2, project_id=?3, status=?4, phase_label=?5,
             progress_measured=?6, total_units=?7, completed_units=?8, duration_secs=?9, fps=?10,
             resolution=?11, engine=?12, output_path=?13, preview_path=?14, metadata_json=?15,
             error_text=?16, updated_at=?17 WHERE id=?18",
            params![
                job.title,
                job.brief,
                job.project_id,
                job.status,
                job.phase_label,
                job.progress_measured.map(|v| v as f64),
                job.total_units as i64,
                job.completed_units as i64,
                job.duration_secs,
                job.fps as i64,
                job.resolution,
                job.engine,
                job.output_path,
                job.preview_path,
                serde_json::to_string(&job.metadata).unwrap_or_else(|_| "{}".into()),
                job.error_text,
                job.updated_at,
                job.id,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(job)
    }

    pub fn get_production_job(&self, id: &str) -> Result<Option<ProductionJobRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, idempotency_key, title, brief, project_id, status, phase_label, progress_measured,
                        total_units, completed_units, duration_secs, fps, resolution, engine, output_path,
                        preview_path, metadata_json, error_text, created_at, updated_at
                 FROM production_jobs WHERE id = ?1",
            )
            .map_err(|e| e.to_string())?;
        let mut rows = stmt
            .query_map(params![id], map_production_job_row)
            .map_err(|e| e.to_string())?;
        Ok(rows.next().and_then(Result::ok))
    }

    pub fn list_production_jobs(&self, limit: usize) -> Result<Vec<ProductionJobRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, idempotency_key, title, brief, project_id, status, phase_label, progress_measured,
                        total_units, completed_units, duration_secs, fps, resolution, engine, output_path,
                        preview_path, metadata_json, error_text, created_at, updated_at
                 FROM production_jobs ORDER BY updated_at DESC LIMIT ?1",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![limit.clamp(1, 200) as i64], map_production_job_row)
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn recover_interrupted_jobs_on_startup(&self) -> Result<usize, String> {
        let now = Utc::now().to_rfc3339();
        let conn = self.conn_lock()?;
        let count = conn
            .execute(
                "UPDATE production_jobs
                 SET status = 'paused',
                     phase_label = 'Recovered after restart — ready to resume',
                     updated_at = ?1
                 WHERE status IN ('preparing', 'in_production', 'rendering', 'inspecting', 'correcting')",
                params![now],
            )
            .map_err(|e| e.to_string())?;
        let _ = conn.execute(
            "UPDATE production_tasks
             SET status = 'queued', lease_owner = '', lease_expires_at = '', updated_at = ?1
             WHERE status = 'running'",
            params![now],
        );
        Ok(count)
    }

    pub fn upsert_production_task(&self, mut task: ProductionTaskRecord) -> Result<ProductionTaskRecord, String> {
        let now = Utc::now().to_rfc3339();
        if task.id.trim().is_empty() {
            task.id = format!("tsk_{}", &Uuid::new_v4().simple().to_string()[..12]);
        }
        if task.created_at.is_empty() {
            task.created_at = now.clone();
        }
        task.updated_at = now;
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO production_tasks
             (id, job_id, name, role, assigned_crew_id, depends_on_json, priority, status,
              lease_owner, lease_expires_at, heartbeat_at, retry_count, max_retries,
              owned_files_json, checkpoint_json, result_json, error_text, created_at, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16,?17,?18,?19)",
            params![
                task.id,
                task.job_id,
                task.name,
                task.role,
                task.assigned_crew_id,
                serde_json::to_string(&task.depends_on).unwrap_or_else(|_| "[]".into()),
                task.priority,
                task.status,
                task.lease_owner,
                task.lease_expires_at,
                task.heartbeat_at,
                task.retry_count as i64,
                task.max_retries as i64,
                serde_json::to_string(&task.owned_files).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&task.checkpoint).unwrap_or_else(|_| "{}".into()),
                serde_json::to_string(&task.result).unwrap_or_else(|_| "{}".into()),
                task.error_text,
                task.created_at,
                task.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(task)
    }

    pub fn list_production_tasks(&self, job_id: &str) -> Result<Vec<ProductionTaskRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, job_id, name, role, assigned_crew_id, depends_on_json, priority, status,
                        lease_owner, lease_expires_at, heartbeat_at, retry_count, max_retries,
                        owned_files_json, checkpoint_json, result_json, error_text, created_at, updated_at
                 FROM production_tasks WHERE job_id = ?1 ORDER BY priority DESC, created_at ASC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map(params![job_id], map_production_task_row)
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    /// Claims the next DAG-ready task (all dependencies `completed`) or takes over a task whose worker lease expired.
    pub fn claim_next_ready_task(
        &self,
        job_id: &str,
        worker_id: &str,
        lease_secs: i64,
    ) -> Result<Option<ProductionTaskRecord>, String> {
        let tasks = self.list_production_tasks(job_id)?;
        let now = Utc::now();
        let now_iso = now.to_rfc3339();
        let expires_iso = (now + chrono::Duration::seconds(lease_secs.clamp(15, 600))).to_rfc3339();

        let completed_ids: std::collections::HashSet<String> = tasks
            .iter()
            .filter(|t| t.status == "completed")
            .map(|t| t.id.clone())
            .collect();

        for mut t in tasks {
            let deps_met = t.depends_on.iter().all(|d| completed_ids.contains(d));
            if !deps_met {
                continue;
            }
            let lease_expired = t.status == "running"
                && !t.lease_expires_at.is_empty()
                && t.lease_expires_at < now_iso
                && t.retry_count < t.max_retries;
            if t.status == "queued" || lease_expired {
                if lease_expired {
                    t.retry_count = t.retry_count.saturating_add(1);
                }
                t.status = "running".into();
                t.lease_owner = worker_id.to_string();
                t.lease_expires_at = expires_iso;
                t.heartbeat_at = now_iso;
                return Ok(Some(self.upsert_production_task(t)?));
            }
        }
        Ok(None)
    }

    // ── Cinema Projects ──────────────────────────────────────────────────────
    pub fn save_cinema_project(&self, mut proj: CinemaProjectRecord) -> Result<CinemaProjectRecord, String> {
        if proj.id.trim().is_empty() {
            proj.id = format!("cin_{}", &Uuid::new_v4().simple().to_string()[..12]);
        }
        proj.updated_at = Utc::now().to_rfc3339();
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO cinema_projects
             (id, title, brief, duration_secs, fps, width, height, aspect_ratio, engine, blend_path,
              script_json, storyboard_json, shots_json, characters_json, audio_json, render_manifest_json,
              revision, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16,?17,?18)",
            params![
                proj.id,
                proj.title,
                proj.brief,
                proj.duration_secs,
                proj.fps as i64,
                proj.width as i64,
                proj.height as i64,
                proj.aspect_ratio,
                proj.engine,
                proj.blend_path,
                serde_json::to_string(&proj.script).unwrap_or_else(|_| "{}".into()),
                serde_json::to_string(&proj.storyboard).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&proj.shots).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&proj.characters).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&proj.audio).unwrap_or_else(|_| "{}".into()),
                serde_json::to_string(&proj.render_manifest).unwrap_or_else(|_| "{}".into()),
                proj.revision as i64,
                proj.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(proj)
    }

    pub fn list_cinema_projects(&self) -> Result<Vec<CinemaProjectRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, title, brief, duration_secs, fps, width, height, aspect_ratio, engine, blend_path,
                        script_json, storyboard_json, shots_json, characters_json, audio_json, render_manifest_json,
                        revision, updated_at
                 FROM cinema_projects ORDER BY updated_at DESC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], map_cinema_project_row)
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn get_cinema_project(&self, id: &str) -> Result<Option<CinemaProjectRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, title, brief, duration_secs, fps, width, height, aspect_ratio, engine, blend_path,
                        script_json, storyboard_json, shots_json, characters_json, audio_json, render_manifest_json,
                        revision, updated_at
                 FROM cinema_projects WHERE id = ?1",
            )
            .map_err(|e| e.to_string())?;
        let mut rows = stmt
            .query_map(params![id], map_cinema_project_row)
            .map_err(|e| e.to_string())?;
        Ok(rows.next().and_then(Result::ok))
    }

    // ── Continuous Visual QA Issue Register ──────────────────────────────────
    pub fn upsert_qa_issue(&self, mut issue: QaIssueRecord) -> Result<QaIssueRecord, String> {
        let now = Utc::now().to_rfc3339();
        if issue.id.trim().is_empty() {
            issue.id = format!("QA-{}", &Uuid::new_v4().simple().to_string()[..8].to_uppercase());
        }
        if issue.created_at.is_empty() {
            issue.created_at = now.clone();
        }
        issue.updated_at = now;
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO qa_issues
             (id, project_id, job_id, scene_id, shot_id, frame_range, evidence_path, description,
              severity, assigned_crew, proposed_fix, state, verification_note, created_at, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15)",
            params![
                issue.id,
                issue.project_id,
                issue.job_id,
                issue.scene_id,
                issue.shot_id,
                issue.frame_range,
                issue.evidence_path,
                issue.description,
                issue.severity,
                issue.assigned_crew,
                issue.proposed_fix,
                issue.state,
                issue.verification_note,
                issue.created_at,
                issue.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(issue)
    }

    pub fn list_qa_issues(&self, project_id: Option<&str>) -> Result<Vec<QaIssueRecord>, String> {
        let conn = self.conn_lock()?;
        let (sql, filter) = if let Some(pid) = project_id.filter(|s| !s.trim().is_empty()) {
            (
                "SELECT id, project_id, job_id, scene_id, shot_id, frame_range, evidence_path, description,
                        severity, assigned_crew, proposed_fix, state, verification_note, created_at, updated_at
                 FROM qa_issues WHERE project_id = ?1 ORDER BY created_at DESC",
                Some(pid.to_string()),
            )
        } else {
            (
                "SELECT id, project_id, job_id, scene_id, shot_id, frame_range, evidence_path, description,
                        severity, assigned_crew, proposed_fix, state, verification_note, created_at, updated_at
                 FROM qa_issues ORDER BY created_at DESC LIMIT 200",
                None,
            )
        };
        let mut stmt = conn.prepare(sql).map_err(|e| e.to_string())?;
        let mapper = |r: &rusqlite::Row<'_>| {
            Ok(QaIssueRecord {
                id: r.get(0)?,
                project_id: r.get(1)?,
                job_id: r.get(2)?,
                scene_id: r.get(3)?,
                shot_id: r.get(4)?,
                frame_range: r.get(5)?,
                evidence_path: r.get(6)?,
                description: r.get(7)?,
                severity: r.get(8)?,
                assigned_crew: r.get(9)?,
                proposed_fix: r.get(10)?,
                state: r.get(11)?,
                verification_note: r.get(12)?,
                created_at: r.get(13)?,
                updated_at: r.get(14)?,
            })
        };
        let out = if let Some(pid) = filter {
            stmt.query_map(params![pid], mapper)
                .map_err(|e| e.to_string())?
                .filter_map(Result::ok)
                .collect()
        } else {
            stmt.query_map([], mapper)
                .map_err(|e| e.to_string())?
                .filter_map(Result::ok)
                .collect()
        };
        Ok(out)
    }

    // ── Non-Destructive Video Editor Timelines ───────────────────────────────
    pub fn save_editor_timeline(&self, mut tl: EditorTimelineRecord) -> Result<EditorTimelineRecord, String> {
        if tl.id.trim().is_empty() {
            tl.id = format!("tl_{}", &Uuid::new_v4().simple().to_string()[..12]);
        }
        tl.updated_at = Utc::now().to_rfc3339();
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO editor_timelines
             (id, project_id, title, width, height, fps, duration_secs, tracks_json, markers_json, export_settings_json, revision, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12)",
            params![
                tl.id,
                tl.project_id,
                tl.title,
                tl.width as i64,
                tl.height as i64,
                tl.fps as i64,
                tl.duration_secs,
                serde_json::to_string(&tl.tracks).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&tl.markers).unwrap_or_else(|_| "[]".into()),
                serde_json::to_string(&tl.export_settings).unwrap_or_else(|_| "{}".into()),
                tl.revision as i64,
                tl.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(tl)
    }

    pub fn list_editor_timelines(&self) -> Result<Vec<EditorTimelineRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, project_id, title, width, height, fps, duration_secs, tracks_json, markers_json, export_settings_json, revision, updated_at
                 FROM editor_timelines ORDER BY updated_at DESC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                let tr: String = r.get(7)?;
                let mk: String = r.get(8)?;
                let ex: String = r.get(9)?;
                Ok(EditorTimelineRecord {
                    id: r.get(0)?,
                    project_id: r.get(1)?,
                    title: r.get(2)?,
                    width: r.get::<_, i64>(3)?.max(320) as u32,
                    height: r.get::<_, i64>(4)?.max(240) as u32,
                    fps: r.get::<_, i64>(5)?.clamp(1, 120) as u32,
                    duration_secs: r.get(6)?,
                    tracks: serde_json::from_str(&tr).unwrap_or_else(|_| json!([])),
                    markers: serde_json::from_str(&mk).unwrap_or_else(|_| json!([])),
                    export_settings: serde_json::from_str(&ex).unwrap_or_else(|_| json!({})),
                    revision: r.get::<_, i64>(10)?.max(1) as u32,
                    updated_at: r.get(11)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    // ── Universal Asset Library (with Provenance & Usage Protection) ─────────
    pub fn upsert_asset(&self, mut asset: AssetLibraryRecord) -> Result<AssetLibraryRecord, String> {
        if asset.id.trim().is_empty() {
            asset.id = format!("ast_{}", &Uuid::new_v4().simple().to_string()[..12]);
        }
        if asset.created_at.is_empty() {
            asset.created_at = Utc::now().to_rfc3339();
        }
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO asset_library
             (id, name, asset_type, file_path, thumbnail_path, sha256, size_bytes, folder, tags_json,
              favorite, source_provider, author, license, commercial_allowed, attribution, used_by_projects_json, created_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13,?14,?15,?16,?17)",
            params![
                asset.id,
                asset.name,
                asset.asset_type,
                asset.file_path,
                asset.thumbnail_path,
                asset.sha256,
                asset.size_bytes as i64,
                asset.folder,
                serde_json::to_string(&asset.tags).unwrap_or_else(|_| "[]".into()),
                if asset.favorite { 1 } else { 0 },
                asset.source_provider,
                asset.author,
                asset.license,
                if asset.commercial_allowed { 1 } else { 0 },
                asset.attribution,
                serde_json::to_string(&asset.used_by_projects).unwrap_or_else(|_| "[]".into()),
                asset.created_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(asset)
    }

    pub fn list_assets(&self) -> Result<Vec<AssetLibraryRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, name, asset_type, file_path, thumbnail_path, sha256, size_bytes, folder, tags_json,
                        favorite, source_provider, author, license, commercial_allowed, attribution, used_by_projects_json, created_at
                 FROM asset_library ORDER BY favorite DESC, created_at DESC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                let tags_s: String = r.get(8)?;
                let used_s: String = r.get(15)?;
                Ok(AssetLibraryRecord {
                    id: r.get(0)?,
                    name: r.get(1)?,
                    asset_type: r.get(2)?,
                    file_path: r.get(3)?,
                    thumbnail_path: r.get(4)?,
                    sha256: r.get(5)?,
                    size_bytes: r.get::<_, i64>(6)?.max(0) as u64,
                    folder: r.get(7)?,
                    tags: serde_json::from_str(&tags_s).unwrap_or_default(),
                    favorite: r.get::<_, i64>(9)? != 0,
                    source_provider: r.get(10)?,
                    author: r.get(11)?,
                    license: r.get(12)?,
                    commercial_allowed: r.get::<_, i64>(13)? != 0,
                    attribution: r.get(14)?,
                    used_by_projects: serde_json::from_str(&used_s).unwrap_or_default(),
                    created_at: r.get(16)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn delete_asset_safe(&self, id: &str, force: bool) -> Result<(), String> {
        let conn = self.conn_lock()?;
        if !force {
            let used_s: String = conn
                .query_row("SELECT used_by_projects_json FROM asset_library WHERE id = ?1", params![id], |r| r.get(0))
                .unwrap_or_else(|_| "[]".into());
            let used: Vec<String> = serde_json::from_str(&used_s).unwrap_or_default();
            if !used.is_empty() {
                return Err(format!(
                    "Asset is still referenced by {} project(s): {}. Confirm force delete to remove it.",
                    used.len(),
                    used.join(", ")
                ));
            }
        }
        conn.execute("DELETE FROM asset_library WHERE id = ?1", params![id])
            .map_err(|e| e.to_string())?;
        Ok(())
    }

    // ── Listing Folders & Atomic Group Rename ────────────────────────────────
    pub fn list_listing_folders(&self) -> Result<Vec<ListingFolderRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, name, color, favorite, archived, group_names_json, created_at, updated_at
                 FROM listing_folders ORDER BY favorite DESC, archived ASC, name ASC",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                let g: String = r.get(5)?;
                Ok(ListingFolderRecord {
                    id: r.get(0)?,
                    name: r.get(1)?,
                    color: r.get(2)?,
                    favorite: r.get::<_, i64>(3)? != 0,
                    archived: r.get::<_, i64>(4)? != 0,
                    group_names: serde_json::from_str(&g).unwrap_or_default(),
                    created_at: r.get(6)?,
                    updated_at: r.get(7)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }

    pub fn upsert_listing_folder(&self, mut folder: ListingFolderRecord) -> Result<Vec<ListingFolderRecord>, String> {
        let now = Utc::now().to_rfc3339();
        if folder.id.trim().is_empty() {
            folder.id = format!("fld_{}", &Uuid::new_v4().simple().to_string()[..10]);
        }
        if folder.name.trim().is_empty() {
            return Err("Folder name is required.".into());
        }
        if folder.created_at.is_empty() {
            folder.created_at = now.clone();
        }
        folder.updated_at = now;
        {
            let conn = self.conn_lock()?;
            conn.execute(
                "INSERT OR REPLACE INTO listing_folders (id, name, color, favorite, archived, group_names_json, created_at, updated_at)
                 VALUES (?1,?2,?3,?4,?5,?6,?7,?8)",
                params![
                    folder.id,
                    folder.name.trim(),
                    folder.color,
                    if folder.favorite { 1 } else { 0 },
                    if folder.archived { 1 } else { 0 },
                    serde_json::to_string(&folder.group_names).unwrap_or_else(|_| "[]".into()),
                    folder.created_at,
                    folder.updated_at,
                ],
            )
            .map_err(|e| e.to_string())?;
        }
        self.list_listing_folders()
    }

    pub fn delete_listing_folder(&self, id: &str) -> Result<Vec<ListingFolderRecord>, String> {
        {
            let conn = self.conn_lock()?;
            conn.execute("DELETE FROM listing_folders WHERE id = ?1", params![id])
                .map_err(|e| e.to_string())?;
        }
        self.list_listing_folders()
    }

    pub fn rename_listing_group(&self, old_name: &str, new_name: &str, listing_type: &str) -> Result<(), String> {
        let old_t = old_name.trim();
        let new_t = new_name.trim();
        if old_t.is_empty() || new_t.is_empty() {
            return Err("Both old and new listing group names are required.".into());
        }
        let conn = self.conn_lock()?;
        conn.execute(
            "UPDATE listing_groups SET name = ?1, updated_at = ?2 WHERE name = ?3 AND listing_type = ?4",
            params![new_t, Utc::now().to_rfc3339(), old_t, listing_type],
        )
        .map_err(|e| format!("Could not rename listing group: {e}"))?;
        Ok(())
    }

    // ── Download Manager Persistence ─────────────────────────────────────────
    pub fn upsert_download(&self, mut dl: DownloadRecord) -> Result<DownloadRecord, String> {
        let now = Utc::now().to_rfc3339();
        if dl.id.trim().is_empty() {
            dl.id = format!("dl_{}", &Uuid::new_v4().simple().to_string()[..10]);
        }
        if dl.created_at.is_empty() {
            dl.created_at = now.clone();
        }
        dl.updated_at = now;
        let conn = self.conn_lock()?;
        conn.execute(
            "INSERT OR REPLACE INTO downloads
             (id, name, category, url, dest_path, expected_sha256, actual_sha256, total_bytes, downloaded_bytes, status, error_text, created_at, updated_at)
             VALUES (?1,?2,?3,?4,?5,?6,?7,?8,?9,?10,?11,?12,?13)",
            params![
                dl.id,
                dl.name,
                dl.category,
                dl.url,
                dl.dest_path,
                dl.expected_sha256,
                dl.actual_sha256,
                dl.total_bytes as i64,
                dl.downloaded_bytes as i64,
                dl.status,
                dl.error_text,
                dl.created_at,
                dl.updated_at,
            ],
        )
        .map_err(|e| e.to_string())?;
        Ok(dl)
    }

    pub fn list_downloads(&self) -> Result<Vec<DownloadRecord>, String> {
        let conn = self.conn_lock()?;
        let mut stmt = conn
            .prepare(
                "SELECT id, name, category, url, dest_path, expected_sha256, actual_sha256, total_bytes, downloaded_bytes, status, error_text, created_at, updated_at
                 FROM downloads ORDER BY updated_at DESC LIMIT 100",
            )
            .map_err(|e| e.to_string())?;
        let rows = stmt
            .query_map([], |r| {
                Ok(DownloadRecord {
                    id: r.get(0)?,
                    name: r.get(1)?,
                    category: r.get(2)?,
                    url: r.get(3)?,
                    dest_path: r.get(4)?,
                    expected_sha256: r.get(5)?,
                    actual_sha256: r.get(6)?,
                    total_bytes: r.get::<_, i64>(7)?.max(0) as u64,
                    downloaded_bytes: r.get::<_, i64>(8)?.max(0) as u64,
                    status: r.get(9)?,
                    error_text: r.get(10)?,
                    created_at: r.get(11)?,
                    updated_at: r.get(12)?,
                })
            })
            .map_err(|e| e.to_string())?;
        Ok(rows.filter_map(Result::ok).collect())
    }
}

fn map_production_job_row(r: &rusqlite::Row<'_>) -> rusqlite::Result<ProductionJobRecord> {
    let meta_s: String = r.get(16)?;
    let pm: Option<f64> = r.get(7)?;
    Ok(ProductionJobRecord {
        id: r.get(0)?,
        idempotency_key: r.get(1)?,
        title: r.get(2)?,
        brief: r.get(3)?,
        project_id: r.get(4)?,
        status: r.get(5)?,
        phase_label: r.get(6)?,
        progress_measured: pm.map(|v| v as f32),
        total_units: r.get::<_, i64>(8)?.max(0) as u32,
        completed_units: r.get::<_, i64>(9)?.max(0) as u32,
        duration_secs: r.get(10)?,
        fps: r.get::<_, i64>(11)?.clamp(1, 120) as u32,
        resolution: r.get(12)?,
        engine: r.get(13)?,
        output_path: r.get(14)?,
        preview_path: r.get(15)?,
        metadata: serde_json::from_str(&meta_s).unwrap_or_else(|_| json!({})),
        error_text: r.get(17)?,
        created_at: r.get(18)?,
        updated_at: r.get(19)?,
    })
}

fn map_production_task_row(r: &rusqlite::Row<'_>) -> rusqlite::Result<ProductionTaskRecord> {
    let deps_s: String = r.get(5)?;
    let files_s: String = r.get(13)?;
    let cp_s: String = r.get(14)?;
    let res_s: String = r.get(15)?;
    Ok(ProductionTaskRecord {
        id: r.get(0)?,
        job_id: r.get(1)?,
        name: r.get(2)?,
        role: r.get(3)?,
        assigned_crew_id: r.get(4)?,
        depends_on: serde_json::from_str(&deps_s).unwrap_or_default(),
        priority: r.get(6)?,
        status: r.get(7)?,
        lease_owner: r.get(8)?,
        lease_expires_at: r.get(9)?,
        heartbeat_at: r.get(10)?,
        retry_count: r.get::<_, i64>(11)?.max(0) as u32,
        max_retries: r.get::<_, i64>(12)?.max(0) as u32,
        owned_files: serde_json::from_str(&files_s).unwrap_or_default(),
        checkpoint: serde_json::from_str(&cp_s).unwrap_or_else(|_| json!({})),
        result: serde_json::from_str(&res_s).unwrap_or_else(|_| json!({})),
        error_text: r.get(16)?,
        created_at: r.get(17)?,
        updated_at: r.get(18)?,
    })
}

fn map_cinema_project_row(r: &rusqlite::Row<'_>) -> rusqlite::Result<CinemaProjectRecord> {
    let s = |idx: usize, fallback: Value| -> Value {
        r.get::<_, String>(idx)
            .ok()
            .and_then(|raw| serde_json::from_str(&raw).ok())
            .unwrap_or(fallback)
    };
    Ok(CinemaProjectRecord {
        id: r.get(0)?,
        title: r.get(1)?,
        brief: r.get(2)?,
        duration_secs: r.get(3)?,
        fps: r.get::<_, i64>(4)?.clamp(1, 120) as u32,
        width: r.get::<_, i64>(5)?.max(320) as u32,
        height: r.get::<_, i64>(6)?.max(240) as u32,
        aspect_ratio: r.get(7)?,
        engine: r.get(8)?,
        blend_path: r.get(9)?,
        script: s(10, json!({})),
        storyboard: s(11, json!([])),
        shots: s(12, json!([])),
        characters: s(13, json!([])),
        audio: s(14, json!({})),
        render_manifest: s(15, json!({})),
        revision: r.get::<_, i64>(16)?.max(1) as u32,
        updated_at: r.get(17)?,
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn atelier_v2_migrations_notifications_dag_qa_and_asset_guard_work() {
        let dir = std::env::temp_dir().join(format!("md_atelier_v2_{}", Uuid::new_v4().simple()));
        let db = Database::open_at(&dir, &dir.join("test.db")).expect("open db");

        // 1. Default AI Crew seeded
        let crew = db.list_ai_crew().unwrap();
        assert!(crew.len() >= 8);
        assert!(crew.iter().any(|c| c.is_standby_supervisor));

        // 2. Notification deduplication
        let n1 = db.push_notification("rendering", "high", "Render complete", "Bridge clip ready", "render_job_1", "Watch", "studio", json!({"jobId":"1"})).unwrap();
        let n2 = db.push_notification("rendering", "high", "Render complete", "Bridge clip ready v2", "render_job_1", "Watch", "studio", json!({"jobId":"1"})).unwrap();
        assert_eq!(n1.id, n2.id);

        // 3. Idempotent job creation & DAG dependency claim
        let job = ProductionJobRecord {
            id: String::new(),
            idempotency_key: "bridge_scene_v1".into(),
            title: "Marcus on Sunlit Bridge".into(),
            brief: "Cinematic bridge shot".into(),
            project_id: "cin_1".into(),
            status: "queued".into(),
            phase_label: "Queued".into(),
            progress_measured: None,
            total_units: 48,
            completed_units: 0,
            duration_secs: 120.0,
            fps: 24,
            resolution: "1280x720".into(),
            engine: "blender_eevee".into(),
            output_path: String::new(),
            preview_path: String::new(),
            metadata: json!({}),
            error_text: String::new(),
            created_at: String::new(),
            updated_at: String::new(),
        };
        let (created, is_new) = db.create_production_job_idempotent(job.clone()).unwrap();
        assert!(is_new);
        let (dup, is_new2) = db.create_production_job_idempotent(job).unwrap();
        assert!(!is_new2);
        assert_eq!(created.id, dup.id);

        let t1 = db.upsert_production_task(ProductionTaskRecord {
            id: "t1".into(), job_id: created.id.clone(), name: "Build Scene".into(), role: "Environment Artist".into(),
            assigned_crew_id: "crew_kai".into(), depends_on: vec![], priority: 100, status: "queued".into(),
            lease_owner: String::new(), lease_expires_at: String::new(), heartbeat_at: String::new(),
            retry_count: 0, max_retries: 2, owned_files: vec!["scene.blend".into()], checkpoint: json!({}),
            result: json!({}), error_text: String::new(), created_at: String::new(), updated_at: String::new(),
        }).unwrap();
        let _t2 = db.upsert_production_task(ProductionTaskRecord {
            id: "t2".into(), job_id: created.id.clone(), name: "Inspect Frames".into(), role: "Visual Quality Inspector".into(),
            assigned_crew_id: "crew_vera".into(), depends_on: vec![t1.id.clone()], priority: 90, status: "queued".into(),
            lease_owner: String::new(), lease_expires_at: String::new(), heartbeat_at: String::new(),
            retry_count: 0, max_retries: 2, owned_files: vec![], checkpoint: json!({}),
            result: json!({}), error_text: String::new(), created_at: String::new(), updated_at: String::new(),
        }).unwrap();

        let claimed1 = db.claim_next_ready_task(&created.id, "worker_1", 60).unwrap().unwrap();
        assert_eq!(claimed1.id, "t1");
        assert!(db.claim_next_ready_task(&created.id, "worker_2", 60).unwrap().is_none());

        // 4. Asset usage deletion protection
        let ast = db.upsert_asset(AssetLibraryRecord {
            id: "ast_bridge".into(), name: "Wood Planks".into(), asset_type: "material".into(),
            file_path: "planks.png".into(), thumbnail_path: String::new(), sha256: "abc".into(),
            size_bytes: 1024, folder: "Environments".into(), tags: vec!["wood".into()], favorite: false,
            source_provider: "polyhaven".into(), author: "Poly Haven".into(), license: "CC0 1.0".into(),
            commercial_allowed: true, attribution: "Powered by Poly Haven".into(),
            used_by_projects: vec!["cin_1".into()], created_at: String::new(),
        }).unwrap();
        assert!(db.delete_asset_safe(&ast.id, false).is_err());
        assert!(db.delete_asset_safe(&ast.id, true).is_ok());

        let _ = std::fs::remove_dir_all(&dir);
    }
}
