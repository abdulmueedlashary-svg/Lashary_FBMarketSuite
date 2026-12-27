pub mod account_creator;
pub mod ai_engine;
pub mod ai_router;
pub mod allocator;
pub mod analytics;
pub mod aria_tools;
pub mod autoclicker;
pub mod autopilot;
pub mod blender_bridge;
pub mod campaign_orchestrator;
pub mod cinema_pipeline;
pub mod cli_hub;
pub mod code_studio;
pub mod computer_use;
pub mod content;
pub mod deskpilot;
pub mod github_registry;
pub mod mcp_installer;
pub mod media;
pub mod media_perception;
pub mod media_studio;
pub mod neural_voice;
pub mod openfield_music;
pub mod openfield_studio;
pub mod persona_memory;
pub mod pinterest_discovery;
pub mod ppc;
pub mod radars;
pub mod ram_governor;
pub mod ruflo_swarm;
pub mod scene_program;
pub mod scheduler;
pub mod screen_vision;
pub mod skills_router;
pub mod sms;
pub mod social_studio;
pub mod studio_tools_bridge;
pub mod sys_requirements;
pub mod telemetry_reporter;
pub mod video_editor;
pub mod vin_decoder;
pub mod visual_qa;
pub mod voice_call;
pub mod windows_uia_map;

pub use account_creator::{generate_identity, GeneratedIdentity};
pub use ai_engine::{
    analyze_photos_to_listing, analyze_photos_to_listing_routed, benchmark_ai_models,
    curated_gemini_models, curated_openai_models, fetch_available_models,
    generate_ai_multimodal, generate_engagement_comments_ai, generate_engagement_comments_routed,
    generate_marketplace_listing, generate_marketplace_listing_routed, generate_product_images,
    resolve_canonical_model, AiBenchmarkResult, AiModelInfo, GeneratedListingPackage,
    DEFAULT_GEMINI_MODEL, DEFAULT_OPENAI_MODEL,
};
pub use ai_router::{
    curated_cloudflare_models, curated_github_models, delete_environment,
    fetch_openrouter_models, load_environments, load_skills,
    poll_github_device_login, route_ai_request, route_ai_request_with_effort,
    route_ai_vision_files, route_ai_vision_request, save_environment,
    save_skill, start_github_device_login, AiEnvironment, GithubDevicePollResponse,
    GithubDeviceStartResponse, ProviderAttempt, RoutedAiResponse, SkillPack,
};
pub use cli_hub::{
    active_cli_engine_id, begin_cancellable_turn, begin_cancellable_turn_with_id,
    cancel_active_turn, cancel_turn, check_cli_auth_status, clear_cli_models_cache,
    detect_all_cli_engines, discover_cli_models, finish_cancellable_turn,
    get_active_cli_selection, infer_opencode_real_efforts, install_cli_engine,
    invoke_cli_completion, invoke_cli_completion_cancellable, normalize_ai_output,
    resolve_cli_binary, save_active_cli_selection, start_cli_login, submit_cli_login_code,
    CliCompletionResponse, CliEngineStatus, CliInstallResult, CliLoginStartResult, CliModelInfo,
    CliSelectionState,
};
pub use computer_use::{
    abort_computer_use, check_destructive_action_guard, computer_use_status_json,
    inspect_live_desktop_with_uia, is_computer_use_aborted, is_computer_use_running,
    parse_hotkey_vk_codes, physical_px_to_win32_abs, reset_computer_use_abort,
    run_skydive_autonomous_goal, ComputerUseAction, ComputerUseRunReport, ComputerUseStepResult,
};
pub use pinterest_discovery::{
    extract_pinimg_urls_from_html, search_pinterest_visuals, PinterestSearchResult,
    PinterestVisualPin,
};
pub use ram_governor::{
    acquire_live_agent_slot, compute_agent_slots_for_ram, compute_browser_slots_for_ram,
    current_user_max_ai_agents, live_ram_budget_snapshot, set_user_max_ai_agents,
    LiveAgentSlotGuard, LiveRamBudget,
};
pub use scene_program::{
    build_deterministic_scene_program, compile_scene_program_with_ai, detect_creative_niche,
    CartoonActorSpec, GenerativeScene, LiveDrawingOp, ScenePalette, SceneProgramV2, ScenePropSpec,
};
pub use voice_call::{
    prepare_spoken_summary, split_spoken_sentences, transcribe_wav_base64,
    VoiceTranscriptionResult,
};
pub use windows_uia_map::{
    capture_window_uia_map, format_compact_uia_map, list_desktop_windows, resolve_cached_uia_ref,
    DesktopWindowInfo, UiaElementRef, WindowUiaMap,
};
pub use autopilot::{
    append_auto_inbox_log, check_and_record_thread_rate_limit, compute_message_dedup_hash,
    draft_isolated_auto_reply, has_replied_to_hash, load_auto_inbox_config, load_auto_inbox_log,
    mark_replied_hash, save_auto_inbox_config, AutoInboxConfig, AutoInboxLogItem,
};
pub use code_studio::{
    build_code_studio_project, curated_showcase_templates, delete_creator_export,
    detect_local_blender, list_creator_exports, save_creator_export_file, score_viral_hook,
    synthesize_studio_music_wav, CodeStudioGenerateRequest, CodeStudioProject,
    CodeStudioSceneBeat, CoverThumbnailSpec, PlatformCopyBundle, ScultaLightingRig,
    ShowcaseTemplateCard, CODE_PROVENANCE_STAMP,
};
pub use media_perception::{
    inspect_audio_media, inspect_video_media, AudioInspectionReport, VideoInspectionReport,
};
pub use neural_voice::{
    build_expressive_ssml, compute_sec_ms_gec, kokoro_offline_pack_status, resolve_voice_preset,
    synthesize_aria_voice, voice_presets, SynthesizedVoiceClip, VoicePresetInfo,
};
pub use openfield_music::{
    render_studio_music_track, resolve_track_id, studio_music_catalog, synthesize_music_pcm,
    StudioMusicRenderResult, StudioMusicTrackInfo,
};
pub use openfield_studio::{
    active_background_studio_jobs, build_openfield_catalog, compile_openfield_prompt,
    compute_era_grade, delete_studio_cast, delete_studio_job, director_axes, expand_cast_mentions,
    genre_default_picks, load_studio_cast, load_studio_jobs, openfield_presets,
    plan_openfield_scene_shots, preset_by_id, register_studio_job_listener, speed_ramps,
    submit_background_studio_job, upsert_studio_cast, DirectorAxis, DirectorAxisOption, EraGrade,
    OpenFieldCatalog, OpenFieldPreset, OpenFieldSceneShot, SpeedRampOption, StudioCastMember,
    StudioJobRecord, StudioJobRequest,
};
pub use persona_memory::{
    build_time_of_day_greeting, compose_aria_system_prompt, delete_memory_preference,
    delete_thread_record, get_thread_record, immutable_creator_credit, learn_from_user_message,
    list_thread_summaries, load_protected_memory, maybe_creator_attribution_reply,
    resolve_user_display_name, save_protected_memory, save_thread_record,
    upsert_memory_preference, AriaGreetingPayload, AssistantThreadRecord, AssistantThreadSummary,
    MemoryPreferenceItem, ProtectedMemoryStore, ThreadMessage,
};
pub use ruflo_swarm::{
    adaptive_worker_permits, agent_color, build_failover_model_ladder,
    clear_model_circuit_breakers, emit_swarm_cursor, is_model_healthy,
    register_swarm_cursor_listener, run_parallel_agent_fanout, run_ruflo_swarm_turn,
    run_ruflo_swarm_turn_opts, swarm_agent_roster, trip_model_circuit_breaker, AgentProfile,
    SwarmCursorEvent, SwarmExecutionResult,
};
pub use skills_router::{
    load_hidden_skills_ram, route_skills_deterministic, route_skills_resilient, HiddenSkillEntry,
    SkillRouteDecision,
};
pub use social_studio::{
    delete_autopilot_pipeline, delete_calendar_item, load_autopilot_pipelines, load_brand_kit,
    load_calendar_queue, load_social_channels, save_autopilot_pipeline, save_brand_kit,
    save_social_channel, schedule_pipeline_week, upsert_calendar_item, CalendarQueueItem,
    CreatorBrandKit, DailyAutopilotPipeline, SocialChannelAccount,
};
pub use studio_tools_bridge::{
    detect_local_blender_dynamic, detect_local_ffmpeg_dynamic, inspect_studio_toolchain,
    render_blender_studio_still, BlenderRenderOutcome, StudioToolchainStatus,
};
pub use campaign_orchestrator::{
    build_sharded_campaign_plan, load_sharded_plans, update_plan_status,
    AccountVelocityAssessment, ShardedAccountBatch, ShardedCampaignPlan, ShardedCampaignRequest,
};
pub use deskpilot::{
    active_aria_turns, clear_deskpilot_history, emit_turn_step, load_deskpilot_history,
    maybe_build_creative_direction_questions, register_turn_step_listener, run_deskpilot_turn,
    AgenticPlanSpec, AgenticPlanStep, AriaTurnStepEvent, ContextUsageTelemetry,
    CreativeDirectionPrompt, CreativeDirectionQuestion, CreativeQuestionOption, DeskPilotBugDraft,
    DeskPilotMemoryItem, DeskPilotToolTrace, DeskPilotTurnRequest, DeskPilotTurnResponse,
};
pub use github_registry::{
    active_selector_patches, load_active_registry, registry_status_summary, sync_github_registry,
    DomSelectorPatches, RegistryStatusDto, ToolMacroSpec,
};
pub use mcp_installer::{
    export_agent_skills_bundle, get_mcp_status, install_mcp_client, resolve_mcp_binary_path,
    test_mcp_handshake, McpClientStatusItem, McpInstallResult, McpSelfTestResult, McpStatusReport,
};
pub use screen_vision::{
    capture_primary_screen_ram, normalized_to_physical_px, ScreenCaptureFrame, ScreenMetadata,
};
pub use sys_requirements::{
    compute_recommended_max_workers, evaluate_system_requirements, SystemCheckItem,
    SystemRequirementsReport,
};
pub use telemetry_reporter::{
    build_sanitized_report, load_local_telemetry_audit, record_local_telemetry_audit,
    send_custom_telemetry_webhook, should_send_deduped, TelemetryReportEntry,
};
pub use allocator::{allocate_descriptions, allocate_images, allocate_locations, allocate_tags, scan_image_folder};
pub use analytics::{get_30_day_analytics_summary, record_analytics_event, run_system_diagnostics, DiagnosticCheck};
pub use aria_tools::{
    aria_tool_catalog_live, build_live_tool_awareness_prompt, fetch_webpage_clean,
    friendly_tool_label, read_windows_clipboard_safe, safe_list_workspace_files,
    safe_read_text_file, validate_aria_safe_path, validate_public_http_url, web_search_duckduckgo,
    AriaToolSpec, WebSearchHit, WebSearchResult, WebpageExtract, ALL_ARIA_TOOL_NAMES,
};
pub use autoclicker::{AutoClickerEngine, AutoClickerStatus};
pub use content::{all_fancy_fonts, score_listing_content, spin_variations, to_fancy_font};
pub use media::{
    generate_image_variations, generate_image_variations_with_watermark, scan_duplicate_images,
};
pub use media_studio::{detect_ffmpeg, load_video_library, render_slideshow_video, speak_voice_alert, write_sound_effects_wav};
pub use ppc::{
    analyze_buyer_message, create_ppc_campaign, delete_ppc_campaign, generate_ppc_listing_ad,
    load_ppc_campaigns, ppc_niches, ppc_summary_metrics, record_ppc_call_event, validate_ai_reply,
    PPCCampaign, PPCNicheConfig,
};
pub use radars::{
    add_hunted_lead, add_hunted_leads_batch, due_recovery_touch, enroll_recovery_threads,
    load_ghosting_audits, load_hunted_leads, load_recovery_threads, save_ghosting_audit,
};
pub use scheduler::{
    compute_collision_telemetry, dispatch_completion_notifications, generate_ai_completion,
    system_telemetry_snapshot,
};
pub use sms::{SmsBalanceResponse, SmsClient, SmsCodeResponse, SmsOrderResponse};
pub use vin_decoder::{decode_vin_nhtsa, import_product_from_url, DecodedVehicle, ImportedProduct};
pub use blender_bridge::{
    blender_bridge_call, blender_bridge_status, detect_blender_semver,
    ensure_blender_bridge_running, open_blend_in_blender_gui, shutdown_blender_bridge,
    BlenderBridgeStatus,
};
pub use cinema_pipeline::{
    build_shot_segments, compute_file_sha256, download_verified_file, emit_production_job_update,
    estimate_cinema_workload, execute_genuine_cinema_production, register_production_job_listener,
    search_polyhaven_assets, CinemaProductionOutcome, CinemaRenderRequest, CinemaShotSegment,
    DurationWorkloadEstimate, PolyHavenAssetSummary,
};
pub use video_editor::{
    assemble_png_sequence_to_mp4, detect_ffmpeg_universal, export_opentimelineio_json,
    kinetic_title_presets, render_timeline_project, split_timeline_clip, validate_media_file,
    KineticTitlePreset, MediaValidationReport, TimelineClip, TimelineProjectSpec, TimelineTrack,
};
pub use visual_qa::{
    inspect_frame_sequence_and_log, inspect_rendered_frame, FrameQualityMetrics, SequenceQaReport,
};
