import { invoke } from "@tauri-apps/api/core";
import { listen, type UnlistenFn } from "@tauri-apps/api/event";
import type {
  AccountSummary,
  AppSnapshot,
  AuthSessionDto,
  AutoClickerStatus,
  AutomationState,
  CampaignRecord,
  CollisionTelemetry,
  DryRunReport,
  DuplicateScanReport,
  ListingGroupSummary,
  ListingQualityScore,
  ProxyTestResult,
  ScheduleRecord,
  SystemTelemetry,
  WorkerFocusEvent,
} from "./types";

export interface SwarmCursorEvent {
  swarmId: string;
  surface: string;
  agentName: string;
  color: string;
  x: number;
  y: number;
  thinking: boolean;
  stepText: string;
  progress: number;
  active: boolean;
  backupPromoted: boolean;
}

export interface AgentProfile {
  name: string;
  role: string;
  color: string;
  isBackupParent: boolean;
}

export interface CodeStudioSceneBeat {
  id: string;
  role: string;
  headline: string;
  subline: string;
  badge: string;
  durationSecs: number;
  transition: string;
  cameraZoom: number;
}

export interface ScultaLightingRig {
  preset: string;
  keyLightHex: string;
  rimLightHex: string;
  fillLightHex: string;
  floorGloss: number;
  objectShape: string;
  orbitSpeed: number;
}

export interface CoverThumbnailSpec {
  id: string;
  label: string;
  headline: string;
  accentHex: string;
  layout: string;
}

export interface PlatformCopyBundle {
  facebookMarketplace: string;
  instagramReels: string;
  youtubeShorts: string;
  tiktok: string;
  xPost: string;
}

export interface ScenePalette {
  backgroundHex: string;
  surfaceHex: string;
  primaryHex: string;
  secondaryHex: string;
  textHex: string;
  skyTopHex: string;
  skyBottomHex: string;
  groundHex: string;
}

export interface CartoonActorSpec {
  id: string;
  name: string;
  species: string;
  primaryHex: string;
  accentHex: string;
  x: number;
  y: number;
  scale: number;
  pose: string;
  expression: string;
  speechBubble: string;
}

export interface ScenePropSpec {
  id: string;
  kind: string;
  label: string;
  x: number;
  y: number;
  scale: number;
  colorHex: string;
}

export interface GenerativeScene {
  id: string;
  title: string;
  caption: string;
  badge: string;
  narration: string;
  durationSecs: number;
  backdropStyle: string;
  cameraMotion: string;
  object3dShape: string;
  actors: CartoonActorSpec[];
  props: ScenePropSpec[];
  sourceImageUrl?: string | null;
}

export interface LiveDrawingOp {
  stepIndex: number;
  agentName: string;
  colorHex: string;
  sceneIndex: number;
  targetX: number;
  targetY: number;
  opKind: string;
  label: string;
  codeLine: string;
}

export interface SceneProgramV2 {
  id: string;
  title: string;
  prompt: string;
  niche: string;
  worldPreset?: string;
  toolPipeline?: string;
  outputKind: "video" | "image" | string;
  aspectRatio: "9:16" | "1:1" | "16:9" | string;
  width: number;
  height: number;
  fps: number;
  palette: ScenePalette;
  voiceoverScript: string;
  musicMood: string;
  bpm: number;
  scenes: GenerativeScene[];
  drawingOps: LiveDrawingOp[];
  sourceCodePreview: string;
  platformCopy: PlatformCopyBundle;
  provenanceLabel: string;
  createdAt: string;
}

export interface StudioToolchainStatus {
  claudeCartoon3d: boolean;
  scultaPbr3d: boolean;
  pixelcoreLit2d: boolean;
  makeTheFilmMotion: boolean;
  blenderAvailable: boolean;
  blenderVersion: string;
  blenderPath: string;
  ffmpegAvailable: boolean;
  ffmpegPath: string;
  scultaCliAvailable: boolean;
  nodeAvailable: boolean;
}

export interface BlenderRenderOutcome {
  ok: boolean;
  outputPath: string;
  scriptPath: string;
  engineUsed: string;
  previewDataUrl: string;
  message: string;
}

export interface LiveRamBudget {
  totalRamMb: number;
  availableRamMb: number;
  usedPercent: number;
  osReserveMb: number;
  maxAiAgentSlots: number;
  activeAiAgents: number;
  maxBrowserWorkerSlots: number;
  pressure: "healthy" | "elevated" | "critical" | string;
}

export interface AgenticPlanStep {
  index: number;
  title: string;
  detail: string;
  toolHint: string;
  status: string;
}

export interface AgenticPlanSpec {
  planId: string;
  goal: string;
  mode: string;
  estimatedAgents: number;
  steps: AgenticPlanStep[];
  executePrompt: string;
}

export interface VoiceTranscriptionResult {
  ok: boolean;
  transcript: string;
  engineUsed: string;
  latencyMs: number;
  error?: string | null;
}

export interface DesktopWindowInfo {
  hwnd: number;
  pid: number;
  title: string;
  className: string;
  x: number;
  y: number;
  width: number;
  height: number;
  isForeground: boolean;
}

export interface UiaElementRef {
  refId: string;
  role: string;
  name: string;
  automationId: string;
  x: number;
  y: number;
  width: number;
  height: number;
  centerX: number;
  centerY: number;
  isEnabled: boolean;
}

export interface WindowUiaMap {
  hwnd: number;
  windowTitle: string;
  processName: string;
  elementCount: number;
  elements: UiaElementRef[];
  compactPromptMap: string;
  capturedMs: number;
}

export interface ComputerUseAction {
  kind: string;
  refId?: string | null;
  x?: number | null;
  y?: number | null;
  isPhysical?: boolean;
  text?: string | null;
  keys?: string | null;
  scrollDelta?: number | null;
  windowQuery?: string | null;
  reason: string;
}

export interface ComputerUseStepResult {
  step: number;
  action: ComputerUseAction;
  ok: boolean;
  summary: string;
  targetX: number;
  targetY: number;
}

export interface ComputerUseRunReport {
  ok: boolean;
  mode: string;
  goal: string;
  abortedByUser: boolean;
  requiresConfirmation: boolean;
  confirmationReason?: string | null;
  activeWindow: string;
  steps: ComputerUseStepResult[];
  finalSummary: string;
  latencyMs: number;
}

export interface PinterestVisualPin {
  id: string;
  title: string;
  imageUrl: string;
  sourceUrl: string;
  paletteHex: string[];
  aspectHint: string;
}

export interface PinterestSearchResult {
  ok: boolean;
  query: string;
  source: string;
  pins: PinterestVisualPin[];
  paletteHex: string[];
  note: string;
}

export interface CodeStudioProject {
  id: string;
  title: string;
  engine: "make_the_film" | "sculta_3d" | "pixelcore" | "editorial_poster" | string;
  outputKind: "video" | "image" | string;
  aspectRatio: "9:16" | "1:1" | "16:9" | string;
  width: number;
  height: number;
  fps: number;
  accentHex: string;
  bgHex: string;
  surfaceHex: string;
  captionStyle: "bold_pop" | "editorial" | "lower_third" | "off" | string;
  safeZone: "clean" | "tiktok" | "reels" | "shorts" | string;
  priceTag: string;
  ctaText: string;
  sourceImagePath?: string | null;
  voiceoverScript: string;
  musicMood: string;
  viralHookScore: number;
  viralHookTips: string[];
  scenes: CodeStudioSceneBeat[];
  lighting: ScultaLightingRig;
  coverVariants: CoverThumbnailSpec[];
  platformCopy: PlatformCopyBundle;
  provenanceLabel: string;
  blenderRelayAvailable: boolean;
  sceneProgram?: SceneProgramV2 | null;
  createdAt: string;
}

export interface ShowcaseTemplateCard {
  id: string;
  name: string;
  category: string;
  aspectRatio: string;
  engine: string;
  outputKind: string;
  tagline: string;
  accentHex: string;
  sampleHeadline: string;
  samplePrice: string;
  sampleBadge: string;
}

export interface VideoInspectionReport {
  ok: boolean;
  path: string;
  fileName: string;
  container: string;
  fileSizeBytes: number;
  durationSecs: number;
  width: number;
  height: number;
  aspectRatio: string;
  hasAudio: boolean;
  codecHint: string;
  keyframePaths: string[];
  recommendedPlatforms: string[];
  agentSummary: string;
}

export interface AudioInspectionReport {
  ok: boolean;
  path: string;
  fileName: string;
  format: string;
  fileSizeBytes: number;
  durationSecs: number;
  sampleRate: number;
  channels: number;
  rmsDbfs: number;
  peakDbfs: number;
  estimatedBpm: number;
  beatTimestampsSecs: number[];
  silenceSegmentsSecs: [number, number][];
  energyCurve: number[];
  transcript?: string | null;
  agentSummary: string;
}

export interface SocialChannelAccount {
  id: string;
  platform: string;
  displayName: string;
  handle: string;
  connected: boolean;
  proxy: string;
  linkedAccountId: string;
  lastVerifiedAt: string;
}

export interface DailyAutopilotPipeline {
  id: string;
  name: string;
  enabled: boolean;
  sourceMode: string;
  topic: string;
  engine: string;
  outputKind: string;
  targetPlatforms: string[];
  postsPerDay: number;
  postTimeLocal: string;
  approvalMode: string;
  commentDmKeyword: string;
  commentDmReply: string;
  evergreenRecycle: boolean;
  aiEffort: string;
  lastRunAt: string;
  totalGenerated: number;
}

export interface CreatorBrandKit {
  brandName: string;
  tagline: string;
  accentHex: string;
  secondaryHex: string;
  logoPath: string;
  watermarkPosition: string;
  defaultVoicePreset: string;
  defaultCta: string;
  defaultHashtags: string[];
}

export interface CalendarQueueItem {
  id: string;
  pipelineId: string;
  title: string;
  platform: string;
  scheduledDate: string;
  scheduledTime: string;
  status: string;
  mediaPath: string;
  caption: string;
  outputKind: string;
  provenanceLabel: string;
  createdAt: string;
}

export interface AutoInboxConfig {
  enabled: boolean;
  intervalMinutes: number;
  accountIds: string[];
  tone: string;
  maxRepliesPerThreadHour: number;
  commentToDmEnabled: boolean;
  lastCheckAt: string;
  totalAutoReplied: number;
}

export interface AutoInboxLogItem {
  id: string;
  accountName: string;
  buyerName: string;
  incomingPreview: string;
  replySent: string;
  intent: string;
  workerModel: string;
  timestamp: string;
}

export interface AriaGreetingPayload {
  greetingText: string;
  spokenText: string;
  timeOfDay: string;
  userName: string;
  voicePreset: string;
  creatorCredit: string;
}

export interface AriaToolSpec {
  name: string;
  friendlyName: string;
  category: "studio" | "research" | "desktop" | "media" | "growth" | "commerce" | "system" | string;
  description: string;
  parameters: string;
  safetyTier: string;
  available: boolean;
  statusBadge: string;
  examplePrompt: string;
}

export interface VoicePresetInfo {
  id: string;
  label: string;
  tagline: string;
  edgeVoice: string;
  style: string;
  pitch: string;
  rate: string;
}

export interface MemoryPreferenceItem {
  id: string;
  category: string;
  label: string;
  value: string;
  updatedAt: string;
}

export interface AssistantThreadSummary {
  id: string;
  title: string;
  pinned: boolean;
  updatedAt: string;
  messageCount: number;
  preview: string;
}

export interface ThreadMessage {
  id: string;
  role: "user" | "assistant";
  content: string;
  createdAt: string;
  pinned?: boolean;
  modelUsed?: string;
  effortUsed?: string;
  artifactJson?: unknown;
}

export interface AssistantThreadRecord {
  id: string;
  title: string;
  pinned: boolean;
  updatedAt: string;
  messages: ThreadMessage[];
}

export interface ProtectedMemoryStore {
  userDisplayName: string;
  preferredVoicePreset: string;
  greetingEnabled: boolean;
  preferences: MemoryPreferenceItem[];
  threads: AssistantThreadRecord[];
  lastGreetedDate: string;
}

export interface CliEngineStatus {
  id: string;
  name: string;
  tagline: string;
  isDefaultRecommended: boolean;
  isActive: boolean;
  installed: boolean;
  signedIn: boolean;
  accountLabel: string;
  binaryPath: string;
  authKind: "browser_oauth" | "browser_code" | "api_key" | string;
  supportsVision: boolean;
  needsNodeForInstall: boolean;
  note: string;
}

export interface CliModelInfo {
  id: string;
  displayName: string;
  providerGroup: string;
  isFree: boolean;
  supportsVision: boolean;
  supportedEfforts: string[];
  defaultEffort: string;
  effortVariantMap: Record<string, string>;
}

export const api = {
  getSnapshot: (forceAuth = false) => invoke<AppSnapshot>("get_snapshot", { forceAuth }),
  appReady: () => invoke<void>("app_ready"),
  getListingGroupDetail: (name: string) =>
    invoke<ListingGroupSummary | null>("get_listing_group_detail", { name }),

  signInEmail: (email: string, password: string) =>
    invoke<AuthSessionDto>("auth_sign_in", { email, password }),
  signUpEmail: (email: string, password: string, displayName: string) =>
    invoke<AuthSessionDto>("auth_sign_up", { email, password, displayName }),
  signInGoogle: () => invoke<AuthSessionDto>("auth_sign_in_google"),
  resetPassword: (email: string) => invoke<string>("auth_reset_password", { email }),
  signOut: () => invoke<boolean>("auth_sign_out"),

  saveAccount: (req: Record<string, unknown>) => invoke<AccountSummary>("save_account", { req }),
  deleteAccount: (id: string) => invoke<boolean>("delete_account", { id }),
  createAccountGroup: (name: string) => invoke<string[]>("create_account_group", { name }),
  testProxiesBatch: (proxies: string[]) => invoke<ProxyTestResult[]>("test_proxies_batch", { proxies }),
  openAccountCdp: (id: string, applySavedCookies: boolean) =>
    invoke<{ ok: boolean; cUser: string; status: string; message: string }>("open_account_cdp", {
      id,
      applySavedCookies,
    }),
  syncAccountSession: (id: string) =>
    invoke<{ ok: boolean; cUser: string; status: string; message: string }>(
      "sync_account_session_cmd",
      { id },
    ),

  saveListingGroup: (name: string, data: Record<string, unknown>) =>
    invoke<boolean>("save_listing_group", { name, data }),
  deleteListingGroup: (name: string) => invoke<boolean>("delete_listing_group", { name }),
  loadDemoPack: () => invoke<ListingGroupSummary[]>("load_demo_pack"),

  saveCampaign: (campaign: CampaignRecord) => invoke<CampaignRecord>("save_campaign", { campaign }),
  deleteCampaign: (id: string) => invoke<boolean>("delete_campaign", { id }),
  saveSchedule: (schedule: ScheduleRecord) => invoke<ScheduleRecord[]>("save_schedule", { schedule }),
  deleteSchedule: (id: string) => invoke<ScheduleRecord[]>("delete_schedule", { id }),
  getCollisionTelemetry: () => invoke<CollisionTelemetry>("get_collision_telemetry"),

  validateAutomation: (input: {
    accountIds: string[];
    listingGroup: string;
    automationKey: string;
    headless?: boolean;
    dryRun?: boolean;
  }) => invoke<DryRunReport>("validate_automation", { input }),

  startAutomation: (input: {
    accountIds: string[];
    listingGroup: string;
    automationKey: string;
    headless?: boolean;
    dryRun?: boolean;
  }) => invoke<AutomationState>("start_automation", { input }),

  stopAutomation: () => invoke<AutomationState>("stop_automation"),

  detectBrowsers: () =>
    invoke<{ chrome: string; edge: string; ixbrowser: string }>("get_detect_browsers"),
  getSystemTelemetry: () => invoke<SystemTelemetry>("get_system_telemetry"),
  setTelemetryIntervalMs: (intervalMs: number) =>
    invoke<number>("set_telemetry_interval_ms", { intervalMs }),
  saveSettings: (settings: Record<string, unknown>) =>
    invoke<Record<string, unknown>>("save_settings", { settings }),
  testAiConnection: (provider?: string, apiKey?: string, model?: string) =>
    invoke<string>("test_ai_connection", { provider, apiKey, model }),
  generateAiContent: (prompt: string, structuredJson = false) =>
    invoke<string>("generate_ai_content", { prompt, structuredJson }),

  spinSpintax: (template: string, count: number) =>
    invoke<string[]>("spin_spintax_cmd", { template, count }),
  fancyFonts: (text: string) => invoke<Record<string, string>>("fancy_fonts_cmd", { text }),
  scoreListing: (title: string, description: string, price: string) =>
    invoke<ListingQualityScore>("score_listing_cmd", { title, description, price }),
  scanDuplicateImages: (folderPath: string) =>
    invoke<DuplicateScanReport>("scan_duplicate_images_cmd", { folderPath }),
  generateImageVariations: (
    sourceImage: string,
    count: number,
    outputDir?: string,
    watermarkText?: string,
  ) =>
    invoke<{ outputDir: string; createdFiles: string[]; count: number }>(
      "generate_image_variations_cmd",
      { sourceImage, count, outputDir, watermarkText: watermarkText || null },
    ),
  decodeVin: (vin: string) =>
    invoke<{
      vin: string;
      year: string;
      make: string;
      model: string;
      trim: string;
      bodyStyle: string;
      fuelType: string;
      transmission: string;
      driveType: string;
      doors: string;
      suggestedTitle: string;
      summary: string;
    }>("decode_vin_cmd", { vin }),
  importProductUrl: (url: string) =>
    invoke<{
      url: string;
      title: string;
      price: string;
      description: string;
      imageUrls: string[];
      categoryHint: string;
    }>("import_product_url_cmd", { url }),

  autoclickerStatus: () => invoke<AutoClickerStatus>("autoclicker_status"),
  autoclickerStart: (params: {
    mode: string;
    action: string;
    intervalMs: number;
    jitterPercent: number;
    pixelJitterPx: number;
    repeatCount: number;
  }) => invoke<AutoClickerStatus>("autoclicker_start", params),
  autoclickerStop: () => invoke<AutoClickerStatus>("autoclicker_stop"),

  cleanMaintenance: () =>
    invoke<{ removedFiles: number; freedBytes: number }>("clean_maintenance"),
  getLogs: (limit = 200) => invoke<string[]>("get_logs", { limit }),
  searchLocations: (stateCode: string, query: string) =>
    invoke<{ cityId: string; cityName: string; stateCode: string; population: number }[]>(
      "search_locations",
      { stateCode, query },
    ),

  onAutomationState: (cb: (state: AutomationState) => void): Promise<UnlistenFn> =>
    listen<AutomationState>("automation://state", (event) => cb(event.payload)),
  onSystemTelemetry: (cb: (sample: SystemTelemetry) => void): Promise<UnlistenFn> =>
    listen<SystemTelemetry>("telemetry://system", (event) => cb(event.payload)),
  onWorkerFocus: (cb: (ev: WorkerFocusEvent) => void): Promise<UnlistenFn> =>
    listen<WorkerFocusEvent>("automation://focus", (event) => cb(event.payload)),
  onSwarmCursor: (cb: (ev: SwarmCursorEvent) => void): Promise<UnlistenFn> =>
    listen<SwarmCursorEvent>("swarm://cursor", (event) => cb(event.payload)),
  onAriaAutostartReady: (cb: () => void): Promise<UnlistenFn> =>
    listen("aria://autostart-ready", () => cb()),
  onAutoInboxUpdate: (cb: (payload: { replied: number }) => void): Promise<UnlistenFn> =>
    listen<{ replied: number }>("aria://auto-inbox-update", (event) => cb(event.payload)),

  smsGetBalance: (apiKey?: string) =>
    invoke<{ ok: boolean; balance: number; message: string }>("sms_get_balance", { apiKey }),
  smsOrderNumber: (service: string, country: string, apiKey?: string) =>
    invoke<{ ok: boolean; orderId: string; maskedPhone: string; rawPhone: string; message: string }>(
      "sms_order_number",
      { service, country, apiKey },
    ),
  smsCheckCode: (orderId: string, apiKey?: string) =>
    invoke<{ ok: boolean; ready: boolean; code: string; message: string }>(
      "sms_check_code",
      { orderId, apiKey },
    ),

  scanAutoReplyInbox: (accountId: string, headless = false) =>
    invoke<{
      ok: boolean;
      threadsScanned: number;
      threads: { buyerName: string; snippet: string; listingTitle: string }[];
      message: string;
    }>("scan_auto_reply_inbox", { accountId, headless }),

  runGroupSuiteAction: (params: {
    accountId: string;
    groupUrl: string;
    action: string;
    postText: string;
    imagePaths?: string[];
    headless?: boolean;
  }) =>
    invoke<{ ok: boolean; details: Record<string, unknown>; message: string }>(
      "run_group_suite_action",
      { headless: false, ...params },
    ),

  closeAccountCdp: (id: string) => invoke<boolean>("close_account_cdp", { id }),
  activeBrowserIds: () => invoke<string[]>("active_browser_ids"),
  importCookieSession: (id: string, rawCookies: string) =>
    invoke<AccountSummary>("import_cookie_session", { id, rawCookies }),
  demoActivate: (hours = 24) => invoke<AuthSessionDto>("auth_demo_activate", { hours }),

  replyAutoReplyThread: (params: {
    accountId: string;
    buyerName: string;
    replyText: string;
    headless?: boolean;
  }) => invoke<{ ok: boolean; details: Record<string, unknown> }>("reply_auto_reply_thread", { headless: false, ...params }),

  radarsSnapshot: () =>
    invoke<{
      leads: { id: string; authorName: string; nicheKeyword: string; sourceContext: string; detectedIntentSnippet: string; generatedPitch: string }[];
      audits: { listingId: string; title: string; status: string; isIndexed: boolean }[];
      recoveryThreads: { threadId: string; buyerName: string; productTitle: string; currentTouch: number; status: string }[];
      ffmpegAvailable: boolean;
    }>("radars_snapshot"),

  addHuntedLead: (params: {
    authorName: string;
    badgeText: string;
    sourceContext: string;
    snippet: string;
    niche: string;
  }) => invoke<Record<string, unknown>>("add_hunted_lead_cmd", params),

  auditGhostingLive: (accountId: string, title: string, headless = false) =>
    invoke<Record<string, unknown>[]>("audit_ghosting_live", { accountId, title, headless }),

  previewGeneratedIdentity: (locale: string, gender: string) =>
    invoke<{
      firstName: string;
      lastName: string;
      fullName: string;
      gender: string;
      locale: string;
      birthDay: number;
      birthMonth: number;
      birthYear: number;
      password: string;
    }>("preview_generated_identity", { locale, gender }),

  videoLibrary: () =>
    invoke<{ id: string; title: string; nicheOrCategory: string; durationSeconds: number; videoPath: string; status: string }[]>(
      "video_library",
    ),

  renderVideoSlideshow: (params: {
    title: string;
    niche: string;
    script: string;
    imagePath: string;
    durationSeconds: number;
  }) => invoke<{ id: string; title: string; videoPath: string }>("render_video_slideshow", params),

  speakAlert: (text: string) => invoke<void>("speak_alert", { text }),
  locationPreflight: (stateCode: string, limit = 25) =>
    invoke<{ ok: boolean; statesCount: number; citiesAvailable: number }>("location_preflight", { stateCode, limit }),
  pickImageFiles: () => invoke<string[]>("pick_image_files"),
  pickBrowserExecutableFile: () => invoke<string | null>("pick_browser_executable_file"),
  browseImageFolder: () => invoke<string | null>("browse_image_folder"),

  testAccountsProxies: (accountIds?: string[]) =>
    invoke<{ accountId: string; result: ProxyTestResult }[]>("test_accounts_proxies", {
      accountIds: accountIds && accountIds.length > 0 ? accountIds : null,
    }),

  huntGroupLeadsLive: (params: { accountId: string; groupUrl: string; niche: string; headless?: boolean }) =>
    invoke<{ ok: boolean; added: number; blockedAdmins: number }>("hunt_group_leads_live", {
      headless: false,
      ...params,
    }),

  dispatchRecoveryTouches: (accountId: string, headless = false) =>
    invoke<{ ok: boolean; dispatched: number; attempted?: number; message?: string }>(
      "dispatch_recovery_touches",
      { accountId, headless },
    ),

  warmupAccountLive: (accountId: string, steps = 4, headless = false) =>
    invoke<{ ok: boolean; accountId: string; roundsCompleted: number }>("warmup_account_live", {
      accountId,
      steps,
      headless,
    }),

  createFbAccountCdp: (params: { accountId?: string; locale: string; gender: string; contact: string }) =>
    invoke<{
      identity: {
        firstName: string;
        lastName: string;
        fullName: string;
        gender: string;
        locale: string;
        birthDay: number;
        birthMonth: number;
        birthYear: number;
        password: string;
      };
      cdp: Record<string, unknown>;
    }>("create_fb_account_cdp_cmd", {
      accountId: params.accountId || null,
      locale: params.locale,
      gender: params.gender,
      contact: params.contact,
    }),

  loadFacebookDrafts: () =>
    invoke<{ id: string; batchId: string; accountId: string; productTitle: string; status: string; draftUrl?: string; updatedAt: string; failureReason: string }[]>(
      "load_facebook_drafts_cmd",
    ),

  resendVerification: () => invoke<string>("auth_resend_verification"),
  checkVerified: () => invoke<AuthSessionDto>("auth_check_verified"),
  registerDevice: () => invoke<AuthSessionDto>("auth_register_device"),
  listPlans: () =>
    invoke<{
      id: string;
      name: string;
      seats: number;
      concurrentThreads: number;
      monthlyPriceUsd: number;
      annualPriceUsd: number;
      monthlyPricePkr: number;
      annualPricePkr: number;
      description: string;
    }[]>("auth_list_plans"),
  selectPlan: (planId: string, billingCycle: string) =>
    invoke<AuthSessionDto>("auth_select_plan", { planId, billingCycle }),
  getBroadcastNotice: () =>
    invoke<{
      title: string;
      message: string;
      level: string;
      downloadUrl?: string;
      targetVersion?: string;
      mandatory?: boolean;
    } | null>("get_broadcast_notice"),
  scrapeMarketplaceListings: (params: { accountId: string; query: string; limit?: number; headless?: boolean }) =>
    invoke<{ title: string; price: string; location: string; url: string }[]>("scrape_marketplace_listings", {
      headless: false,
      ...params,
    }),
  generateTotp: (secret: string) =>
    invoke<{ code: string; remainingSeconds: number }>("generate_totp_cmd", { secret }),

  ppcListState: () =>
    invoke<{
      niches: {
        id: string;
        displayName: string;
        minPayoutUsd: number;
        maxPayoutUsd: number;
        targetDurationSecs: number;
        primaryCategory: string;
      }[];
      summary: {
        totalRevenueUsd: number;
        totalCalls: number;
        qualifiedCalls: number;
        qualificationRatePct: number;
        activeCampaigns: number;
      };
      campaigns: {
        id: string;
        nicheId: string;
        name: string;
        phoneNumbers: string[];
        targetLocations: string[];
        status: string;
        totalCalls: number;
        qualifiedCalls: number;
        totalRevenueUsd: number;
        notes: string;
      }[];
    }>("ppc_list_state"),

  ppcCreateCampaign: (params: {
    nicheId: string;
    name: string;
    phoneNumbers: string[];
    targetLocations: string[];
    notes: string;
  }) => invoke<Record<string, unknown>>("ppc_create_campaign_cmd", params),

  ppcDeleteCampaign: (id: string) =>
    invoke<Record<string, unknown>[]>("ppc_delete_campaign_cmd", { id }),

  ppcGenerateAd: (params: { nicheId: string; phone: string; targetCity: string }) =>
    invoke<{
      title: string;
      description: string;
      price: string;
      category: string;
      phone: string;
      suggestedPayout: string;
    }>("ppc_generate_ad_cmd", params),

  ppcRecordCall: (params: {
    campaignId: string;
    callerPhone: string;
    durationSecs: number;
    payoutOverride?: number;
  }) => invoke<Record<string, unknown>>("ppc_record_call_cmd", params),

  analyzeBuyerMessage: (message: string) =>
    invoke<{
      intent: string;
      stage: string;
      leadScore: number;
      phone: string;
      email: string;
      isEscalated: boolean;
      callRequested: boolean;
    }>("analyze_buyer_message_cmd", { message }),

  validateAiReply: (params: {
    reply: string;
    allowedPhone: string;
    pickupOnly: boolean;
    firmPrice: boolean;
  }) => invoke<string>("validate_ai_reply_cmd", params),

  runOrganicEngagement: (params: {
    accountId: string;
    targetUrl: string;
    likeEnabled: boolean;
    commentEnabled: boolean;
    commentText: string;
    browseReels: boolean;
    headless?: boolean;
  }) => invoke<Record<string, unknown>>("run_organic_engagement_cmd", { headless: false, ...params }),

  getGroupPostsHistory: () =>
    invoke<
      {
        id: string;
        account_id: string;
        group_url: string;
        post_text: string;
        posted_at: number;
        status: string;
      }[]
    >("get_group_posts_history_cmd"),

  getAnalyticsSummary: () =>
    invoke<{
      ok: boolean;
      totalPublished: number;
      totalViews: number;
      totalInquiries: number;
      totalPhones: number;
      conversionRatePct: number;
      phoneCaptureRatePct: number;
      growthPct: number;
      recentDaily: {
        date: string;
        listingsPublished: number;
        listingsDrafted: number;
        views: number;
        inquiries: number;
        phonesCaptured: number;
        sales: number;
        conversionRatePct: number;
      }[];
    }>("get_analytics_summary_cmd"),

  runDiagnostics: () =>
    invoke<{ name: string; passed: boolean; message: string; required: boolean }[]>(
      "run_diagnostics_cmd",
    ),

  selfHealSystem: () =>
    invoke<{ integrityOk: boolean; integrityMessage: string; removedFiles: number; freedBytes: number }>(
      "self_heal_system_cmd",
    ),

  supportListMessages: () =>
    invoke<{ id: string; text: string; sender: string; senderName: string; timestamp: string }[]>(
      "support_list_messages_cmd",
    ),

  supportSendMessage: (text: string, customerName: string) =>
    invoke<{ id: string; text: string; sender: string; timestamp: string }>(
      "support_send_message_cmd",
      { text, customerName },
    ),

  aiFetchModels: (provider?: string, apiKey?: string) =>
    invoke<
      {
        id: string;
        displayName: string;
        provider: string;
        tier: string;
        description: string;
        recommended: boolean;
        liveVerified: boolean;
      }[]
    >("ai_fetch_models_cmd", { provider, apiKey }),

  aiTestBenchmark: (provider?: string, apiKey?: string, model?: string) =>
    invoke<{
      ok: boolean;
      provider: string;
      bestModel: string;
      migratedFrom: string;
      latencyMs: number;
      rotationPool: string[];
      testedModels: { model: string; status: string; latencyMs: number; error: string }[];
      discoveredModels: {
        id: string;
        displayName: string;
        provider: string;
        tier: string;
        description: string;
        recommended: boolean;
        liveVerified: boolean;
      }[];
      message: string;
    }>("ai_test_benchmark_cmd", { provider, apiKey, model }),

  aiGenerateListing: (params: {
    topic: string;
    category: string;
    condition: string;
    price: string;
    notes: string;
    titleCount?: number;
    modelOverride?: string;
  }) =>
    invoke<{
      ok: boolean;
      usedModel: string;
      latencyMs: number;
      category: string;
      condition: string;
      title: string;
      titles: string[];
      description: string;
      tags: string[];
      locations: string[];
      suggestedPrice: string;
    }>("ai_generate_listing_cmd", params),

  aiPhotosToListing: (params: {
    imagePaths: string[];
    hintCategory: string;
    notes: string;
    modelOverride?: string;
  }) =>
    invoke<{
      ok: boolean;
      usedModel: string;
      latencyMs: number;
      category: string;
      condition: string;
      title: string;
      titles: string[];
      description: string;
      tags: string[];
      locations: string[];
      suggestedPrice: string;
    }>("ai_photos_to_listing_cmd", params),

  aiGenerateComments: (topic: string, tone: string, count = 8) =>
    invoke<{ comments: string[]; usedModel: string }>("ai_generate_comments_cmd", {
      topic,
      tone,
      count,
    }),

  aiGenerateImages: (prompt: string, engine: string, count = 1) =>
    invoke<string[]>("ai_generate_images_cmd", { prompt, engine, count }),

  aiRouteGenerate: (params: {
    prompt: string;
    systemPrompt?: string;
    environmentId?: string;
    provider?: string;
    model?: string;
    effort?: string;
  }) =>
    invoke<{
      ok: boolean;
      text: string;
      usedProvider: string;
      usedModel: string;
      usedEffort?: string;
      thinkingSummary?: string | null;
      tier: string;
      environmentId: string;
      latencyMs: number;
      attempts: {
        provider: string;
        model: string;
        tier: string;
        ok: boolean;
        latencyMs: number;
        error: string;
      }[];
    }>("ai_route_generate_cmd", params),

  aiDiscoverProviderModels: (provider: string) =>
    invoke<
      {
        id: string;
        displayName: string;
        provider: string;
        tier: string;
        description: string;
        recommended: boolean;
        liveVerified: boolean;
      }[]
    >("ai_discover_provider_models_cmd", { provider }),

  aiGithubDeviceStart: (clientId?: string) =>
    invoke<{
      deviceCode: string;
      userCode: string;
      verificationUri: string;
      expiresIn: number;
      interval: number;
    }>("ai_github_device_start_cmd", { clientId }),

  aiGithubDevicePoll: (clientId: string, deviceCode: string) =>
    invoke<{
      status: string;
      message: string;
      connected: boolean;
    }>("ai_github_device_poll_cmd", { clientId, deviceCode }),

  aiListEnvironments: () =>
    invoke<
      {
        id: string;
        name: string;
        description: string;
        systemPrompt: string;
        tone: string;
        language: string;
        forbiddenWords: string[];
        skillIds: string[];
        pinnedProvider: string;
        pinnedModel: string;
        isDefault: boolean;
      }[]
    >("ai_list_environments_cmd"),

  aiSaveEnvironment: (env: {
    id: string;
    name: string;
    description: string;
    systemPrompt: string;
    tone: string;
    language: string;
    forbiddenWords: string[];
    skillIds: string[];
    pinnedProvider: string;
    pinnedModel: string;
    isDefault: boolean;
  }) =>
    invoke<
      {
        id: string;
        name: string;
        description: string;
        systemPrompt: string;
        tone: string;
        language: string;
        forbiddenWords: string[];
        skillIds: string[];
        pinnedProvider: string;
        pinnedModel: string;
        isDefault: boolean;
      }[]
    >("ai_save_environment_cmd", { env }),

  aiDeleteEnvironment: (envId: string) =>
    invoke<unknown[]>("ai_delete_environment_cmd", { envId }),

  aiListSkills: () =>
    invoke<
      {
        id: string;
        name: string;
        description: string;
        category: string;
        content: string;
        builtin: boolean;
      }[]
    >("ai_list_skills_cmd"),

  aiSaveSkill: (id: string, name: string, content: string) =>
    invoke<
      {
        id: string;
        name: string;
        description: string;
        category: string;
        content: string;
        builtin: boolean;
      }[]
    >("ai_save_skill_cmd", { id, name, content }),

  mcpGetStatus: () =>
    invoke<{
      binaryPath: string;
      binaryExists: boolean;
      skillsBundlePath: string;
      clients: {
        id: string;
        label: string;
        configPath: string;
        installed: boolean;
        skillsInstalled: boolean;
        snippet: string;
      }[];
    }>("mcp_get_status_cmd"),

  mcpInstallClient: (target: string) =>
    invoke<{
      ok: boolean;
      target: string;
      configPath: string;
      skillsPath: string;
      binaryPath: string;
      message: string;
    }>("mcp_install_client_cmd", { target }),

  mcpTestHandshake: () =>
    invoke<{
      ok: boolean;
      binaryPath: string;
      protocolVersion: string;
      serverName: string;
      toolCount: number;
      tools: string[];
      message: string;
    }>("mcp_test_handshake_cmd"),

  openExternalUrl: (url: string) => invoke<void>("open_external_url", { url }),

  cliDetectAll: () => invoke<CliEngineStatus[]>("cli_detect_all_cmd"),
  cliInstallEngine: (engineId: string) =>
    invoke<{
      ok: boolean;
      engineId: string;
      binaryPath: string;
      message: string;
      manualUrl: string | null;
    }>("cli_install_engine_cmd", { engineId }),
  cliStartLogin: (engineId: string) =>
    invoke<{
      ok: boolean;
      engineId: string;
      alreadySignedIn: boolean;
      needsCodeInput: boolean;
      authUrl: string | null;
      deviceCode: string | null;
      message: string;
    }>("cli_start_login_cmd", { engineId }),
  cliSubmitLoginCode: (engineId: string, code: string) =>
    invoke<string>("cli_submit_login_code_cmd", { engineId, code }),
  cliDiscoverModels: (engineId: string) =>
    invoke<CliModelInfo[]>("cli_discover_models_cmd", { engineId }),
  cliSetActive: (engineId: string, model?: string, effort?: string) =>
    invoke<Record<string, unknown>>("cli_set_active_cmd", {
      engineId,
      model: model || null,
      effort: effort || null,
    }),
  cliTestPrompt: (params: {
    engineId: string;
    model?: string;
    effort?: string;
    prompt: string;
  }) =>
    invoke<{
      content: string;
      thinkingSummary: string | null;
      engineId: string;
      modelUsed: string;
      effortUsed: string;
      latencyMs: number;
      isFree: boolean;
    }>("cli_test_prompt_cmd", {
      engineId: params.engineId,
      model: params.model || null,
      effort: params.effort || null,
      prompt: params.prompt,
    }),

  getSecurityPosture: () =>
    invoke<{
      encryptedVaultActive: boolean;
      releaseConfigLocked: boolean;
      antiMitmTlsActive: boolean;
      dpapiActive: boolean;
      devtoolsLocked: boolean;
      clockIntegrityOk: boolean;
      clockSkewSecs: number;
      serverTimeAnchored: boolean;
      debuggerAttached: boolean;
      ed25519RegistryReady: boolean;
      summary: string;
    }>("get_security_posture_cmd"),

  getSystemRequirements: () =>
    invoke<{
      overallTier: string;
      meetsMinimum: boolean;
      osName: string;
      cpuCores: number;
      totalRamGb: number;
      freeDiskGb: number;
      webview2Detected: boolean;
      browserDetected: boolean;
      recommendedMaxWorkers: number;
      checks: {
        id: string;
        label: string;
        detected: string;
        required: string;
        status: "pass" | "warn" | "fail";
        recommendation: string;
      }[];
    }>("get_system_requirements_cmd"),

  githubRegistryStatus: () =>
    invoke<{
      source: string;
      verifiedEd25519: boolean;
      version: string;
      updatedAt: string;
      selectorGroups: number;
      macroCount: number;
      macros: {
        id: string;
        name: string;
        description: string;
        category: string;
        steps: string[];
        defaultParams: Record<string, unknown>;
      }[];
      message: string;
    }>("github_registry_status_cmd"),

  githubRegistrySync: (customUrl?: string) =>
    invoke<{
      source: string;
      verifiedEd25519: boolean;
      version: string;
      updatedAt: string;
      selectorGroups: number;
      macroCount: number;
      macros: {
        id: string;
        name: string;
        description: string;
        category: string;
        steps: string[];
        defaultParams: Record<string, unknown>;
      }[];
      message: string;
    }>("github_registry_sync_cmd", { customUrl: customUrl || null }),

  syncLegalConsent: (legalVersion: string, telemetryOptedIn: boolean) =>
    invoke<Record<string, unknown>>("sync_legal_consent_cmd", {
      legalVersion,
      telemetryOptedIn,
    }),

  submitBugReport: (params: {
    errorType: string;
    errorMessage: string;
    notes: string;
    context?: Record<string, unknown>;
  }) =>
    invoke<{
      crashId: string;
      timestamp: string;
      errorType: string;
      errorMessage: string;
      deliveredFirestore: boolean;
      deliveredWebhook: boolean;
    }>("submit_bug_report_cmd", params),

  listTelemetryAudit: () =>
    invoke<
      {
        crashId: string;
        timestamp: string;
        errorType: string;
        errorMessage: string;
        notes: string;
        deliveredFirestore: boolean;
        deliveredWebhook: boolean;
      }[]
    >("list_telemetry_audit_cmd"),

  deskpilotCaptureScreen: () =>
    invoke<{
      width: number;
      height: number;
      bytesLen: number;
      jpegB64: string;
      dataUrl: string;
    }>("deskpilot_capture_screen_cmd"),

  deskpilotHistory: () =>
    invoke<
      {
        role: "user" | "assistant";
        text: string;
        timestamp: string;
        toolsUsed: string[];
      }[]
    >("deskpilot_history_cmd"),

  deskpilotClear: () => invoke<boolean>("deskpilot_clear_cmd"),

  deskpilotListPlans: () =>
    invoke<
      {
        planId: string;
        campaignName: string;
        mode: string;
        totalListings: number;
        accountCount: number;
        uniqueTitleRatio: number;
        safetyScore: number;
        recommendedDelaySec: [number, number];
        warnings: string[];
        shards: {
          accountId: string;
          accountName: string;
          groupName: string;
          items: Record<string, unknown>[];
          completedIndices: number[];
          velocity: {
            accountId: string;
            accountName: string;
            recent24hCount: number;
            safeDailyCap: number;
            assignedCount: number;
            riskLevel: string;
            note: string;
          };
        }[];
        createdAt: string;
        status: string;
      }[]
    >("deskpilot_list_plans_cmd"),

  deskpilotSendTurn: (req: {
    message: string;
    allowScreenVision?: boolean;
    agentMode?: "chat" | "plan" | "autonomous" | string;
    environmentId?: string;
    engineId?: string;
    model?: string;
    effort?: string;
    attachedFilePath?: string;
    userDisplayName?: string;
    threadId?: string;
  }) =>
    invoke<{
      ok: boolean;
      replyMarkdown: string;
      spokenSummary: string;
      toolTrace: {
        tool: string;
        friendlyLabel?: string;
        ok: boolean;
        summary: string;
        latencyMs: number;
      }[];
      pendingPlan: {
        planId: string;
        campaignName: string;
        mode: string;
        totalListings: number;
        accountCount: number;
        uniqueTitleRatio: number;
        safetyScore: number;
        recommendedDelaySec: [number, number];
        warnings: string[];
        shards: {
          accountId: string;
          accountName: string;
          groupName: string;
          items: Record<string, unknown>[];
          completedIndices: number[];
          velocity: {
            accountId: string;
            accountName: string;
            recent24hCount: number;
            safeDailyCap: number;
            assignedCount: number;
            riskLevel: string;
            note: string;
          };
        }[];
        createdAt: string;
        status: string;
      } | null;
      screenPreviewDataUrl: string | null;
      bugReportDraft: {
        errorType: string;
        errorMessage: string;
        notes: string;
      } | null;
      usedProvider: string;
      usedModel: string;
      usedEffort?: string;
      thinkingSummary?: string | null;
      autoLaunched?: boolean;
      autoLaunchJobId?: string | null;
      studioProject?: CodeStudioProject | null;
      sceneProgram?: SceneProgramV2 | null;
      agenticPlan?: AgenticPlanSpec | null;
      computerUseReport?: ComputerUseRunReport | null;
      pinterestPins?: PinterestVisualPin[];
      uiaWindowTitle?: string | null;
      videoReport?: VideoInspectionReport | null;
      audioReport?: AudioInspectionReport | null;
      blenderPreviewDataUrl?: string | null;
      blenderOutputPath?: string | null;
      activeParent?: string;
      backupPromoted?: boolean;
      creativeQuestions?: CreativeDirectionPrompt | null;
      contextUsage?: ContextUsageTelemetry | null;
      studioJobId?: string | null;
      latencyMs: number;
    }>("deskpilot_send_turn_cmd", { req }),

  deskpilotStopTurn: () => invoke<boolean>("deskpilot_stop_turn_cmd"),
  ariaToolsCatalog: () => invoke<AriaToolSpec[]>("aria_tools_catalog_cmd"),
  cliGetSelection: () =>
    invoke<{
      engineId: string;
      model: string;
      effort: string;
      modelEfforts?: Record<string, string>;
    }>("cli_get_selection_cmd"),
  cliClearModelsCache: (engineId?: string) =>
    invoke<void>("cli_clear_models_cache_cmd", { engineId: engineId || null }),

  ariaGetGreeting: (userName?: string) =>
    invoke<AriaGreetingPayload>("aria_get_greeting_cmd", { userName: userName || null }),
  ariaVoicePresets: () =>
    invoke<{
      presets: VoicePresetInfo[];
      offlinePack: { installed: boolean; path: string; approxSizeMb: number };
    }>("aria_voice_presets_cmd"),
  ariaSpeakVoice: (text: string, presetId?: string) =>
    invoke<{
      ok: boolean;
      presetId: string;
      engineUsed: string;
      mimeType: string;
      audioBase64: string;
      filePath: string;
      durationMs: number;
      cached: boolean;
      error?: string | null;
    }>("aria_speak_voice_cmd", { text, presetId: presetId || null }),

  ariaMemoryGet: () => invoke<ProtectedMemoryStore>("aria_memory_get_cmd"),
  ariaMemoryUpsert: (category: string, label: string, value: string) =>
    invoke<ProtectedMemoryStore>("aria_memory_upsert_cmd", { category, label, value }),
  ariaMemoryDelete: (id: string) =>
    invoke<ProtectedMemoryStore>("aria_memory_delete_cmd", { id }),

  ariaThreadsList: () => invoke<AssistantThreadSummary[]>("aria_threads_list_cmd"),
  ariaThreadGet: (threadId: string) =>
    invoke<AssistantThreadRecord | null>("aria_thread_get_cmd", { threadId }),
  ariaThreadSave: (record: AssistantThreadRecord) =>
    invoke<AssistantThreadSummary[]>("aria_thread_save_cmd", { record }),
  ariaThreadDelete: (threadId: string) =>
    invoke<AssistantThreadSummary[]>("aria_thread_delete_cmd", { threadId }),

  autostartGet: () =>
    invoke<{ enabled: boolean; command: string; supported: boolean }>("autostart_get_cmd"),
  autostartSet: (enabled: boolean) =>
    invoke<{ enabled: boolean; command: string; supported: boolean }>("autostart_set_cmd", {
      enabled,
    }),

  mediaPickAnyFile: () => invoke<string | null>("media_pick_any_file_cmd"),
  mediaInspectVideo: (path: string) =>
    invoke<VideoInspectionReport>("media_inspect_video_cmd", { path }),
  mediaInspectAudio: (path: string) =>
    invoke<AudioInspectionReport>("media_inspect_audio_cmd", { path }),

  studioTemplates: () => invoke<ShowcaseTemplateCard[]>("studio_templates_cmd"),
  studioGenerateProject: (req: {
    prompt: string;
    title?: string;
    price?: string;
    city?: string;
    engine?: string;
    aspectRatio?: string;
    outputKind?: string;
    templateId?: string;
    accentHex?: string;
    sourceImagePath?: string | null;
  }) => invoke<CodeStudioProject>("studio_generate_project_cmd", { req }),
  studioSynthesizeMusic: (mood: string, durationSecs = 9) =>
    invoke<string>("studio_synthesize_music_cmd", { mood, durationSecs }),
  studioSaveExport: (title: string, ext: string, base64Data: string) =>
    invoke<string>("studio_save_export_cmd", { title, ext, base64Data }),
  studioListExports: () =>
    invoke<
      {
        name: string;
        path: string;
        ext: string;
        kind: string;
        sizeBytes: number;
        provenanceLabel: string;
      }[]
    >("studio_list_exports_cmd"),
  studioDeleteExport: (path: string) => invoke<void>("studio_delete_export_cmd", { path }),

  socialChannelsList: () => invoke<SocialChannelAccount[]>("social_channels_list_cmd"),
  socialChannelSave: (channel: SocialChannelAccount) =>
    invoke<SocialChannelAccount[]>("social_channel_save_cmd", { channel }),
  socialChannelOpenLogin: (channelId: string, platform: string, proxy?: string) =>
    invoke<{ ok: boolean; sessionKey: string; url: string }>("social_channel_open_login_cmd", {
      channelId,
      platform,
      proxy: proxy || null,
    }),
  socialPublishPost: (
    req: {
      platform: string;
      accountId?: string;
      profileLabel?: string;
      caption: string;
      title?: string;
      hashtags?: string[];
      mediaPath?: string;
      dryRun?: boolean;
    },
    proxy?: string,
  ) =>
    invoke<{
      ok: boolean;
      platform: string;
      step: string;
      message: string;
      targetUrl: string;
      mediaAttached: boolean;
      dryRun: boolean;
    }>("social_publish_post_cmd", {
      req: {
        accountId: "",
        profileLabel: "",
        title: "",
        hashtags: [],
        mediaPath: "",
        dryRun: false,
        ...req,
      },
      proxy: proxy || null,
    }),

  autopilotPipelinesList: () => invoke<DailyAutopilotPipeline[]>("autopilot_pipelines_list_cmd"),
  autopilotPipelineSave: (pipeline: DailyAutopilotPipeline) =>
    invoke<DailyAutopilotPipeline[]>("autopilot_pipeline_save_cmd", { pipeline }),
  autopilotPipelineDelete: (id: string) =>
    invoke<DailyAutopilotPipeline[]>("autopilot_pipeline_delete_cmd", { id }),
  autopilotScheduleWeek: (pipelineId: string) =>
    invoke<CalendarQueueItem[]>("autopilot_schedule_week_cmd", { pipelineId }),

  brandKitGet: () => invoke<CreatorBrandKit>("brand_kit_get_cmd"),
  brandKitSave: (kit: CreatorBrandKit) => invoke<CreatorBrandKit>("brand_kit_save_cmd", { kit }),
  calendarQueueList: () => invoke<CalendarQueueItem[]>("calendar_queue_list_cmd"),
  calendarQueueUpsert: (item: CalendarQueueItem) =>
    invoke<CalendarQueueItem[]>("calendar_queue_upsert_cmd", { item }),
  calendarQueueDelete: (id: string) =>
    invoke<CalendarQueueItem[]>("calendar_queue_delete_cmd", { id }),

  autoInboxConfigGet: () => invoke<AutoInboxConfig>("auto_inbox_config_get_cmd"),
  autoInboxConfigSave: (config: AutoInboxConfig) =>
    invoke<AutoInboxConfig>("auto_inbox_config_save_cmd", { config }),
  autoInboxLog: () => invoke<AutoInboxLogItem[]>("auto_inbox_log_cmd"),
  autoInboxRunOnce: () => invoke<{ ok: boolean; replied: number }>("auto_inbox_run_once_cmd"),
  swarmRoster: () => invoke<AgentProfile[]>("swarm_roster_cmd"),

  // MarketDesk v2.5.0 Commands
  ramBudgetGet: () => invoke<LiveRamBudget>("ram_budget_get_cmd"),
  ramMaxAgentsSet: (maxAgents?: number | null) =>
    invoke<LiveRamBudget>("ram_max_agents_set_cmd", { maxAgents: maxAgents ?? null }),

  sceneProgramCompile: (params: {
    prompt: string;
    style?: string;
    aspectRatio?: string;
    outputKind?: string;
    sourceImageUrl?: string | null;
    engineId?: string | null;
    model?: string | null;
    effort?: string | null;
  }) => invoke<SceneProgramV2>("scene_program_compile_cmd", params),

  studioToolchainStatus: () => invoke<StudioToolchainStatus>("studio_toolchain_status_cmd"),
  studioRenderBlender: (params: {
    title: string;
    prompt: string;
    niche?: string;
    aspectRatio?: string;
    accentHex?: string;
  }) => invoke<BlenderRenderOutcome>("studio_render_blender_cmd", params),

  // MarketDesk v2.6.0 — Pure-Rust OpenField / Higgsfield Cinema Studio & Free Music Engine
  openfieldCatalog: () => invoke<OpenFieldCatalog>("openfield_catalog_cmd"),
  openfieldMusicTracks: () => invoke<StudioMusicTrackInfo[]>("openfield_music_tracks_cmd"),
  openfieldRenderMusic: (trackId: string, durationSecs = 12) =>
    invoke<StudioMusicRenderResult>("openfield_render_music_cmd", { trackId, durationSecs }),
  openfieldCastList: () => invoke<StudioCastMember[]>("openfield_cast_list_cmd"),
  openfieldCastUpsert: (member: StudioCastMember) =>
    invoke<StudioCastMember[]>("openfield_cast_upsert_cmd", { member }),
  openfieldCastDelete: (id: string) =>
    invoke<StudioCastMember[]>("openfield_cast_delete_cmd", { id }),
  openfieldPlanShots: (prompt: string, shotCount = 4) =>
    invoke<OpenFieldSceneShot[]>("openfield_plan_shots_cmd", { prompt, shotCount }),
  openfieldJobSubmit: (req: StudioJobRequest) =>
    invoke<StudioJobRecord>("openfield_job_submit_cmd", { req }),
  openfieldJobsList: () => invoke<StudioJobRecord[]>("openfield_jobs_list_cmd"),
  openfieldJobDelete: (jobId: string) =>
    invoke<StudioJobRecord[]>("openfield_job_delete_cmd", { jobId }),
  openfieldActiveCount: () =>
    invoke<{ activeStudioJobs: number; activeAriaTurns: number }>("openfield_active_count_cmd"),

  voiceTranscribeWav: (wavBase64: string) =>
    invoke<VoiceTranscriptionResult>("voice_transcribe_wav_cmd", { wavBase64 }),
  voicePrepareSummary: (rawText: string, maxChars = 180) =>
    invoke<string>("voice_prepare_summary_cmd", { rawText, maxChars }),

  desktopListWindows: () => invoke<DesktopWindowInfo[]>("desktop_list_windows_cmd"),
  desktopUiaMap: (windowTitle?: string | null, maxElements = 60) =>
    invoke<WindowUiaMap>("desktop_uia_map_cmd", {
      windowTitle: windowTitle || null,
      maxElements,
    }),
  desktopInspectLive: (question: string) =>
    invoke<{
      ok: boolean;
      answer: string;
      previewDataUrl: string;
      uiaMap?: WindowUiaMap | null;
      model: string;
    }>("desktop_inspect_live_cmd", { question }),

  computerUseRun: (goal: string, mode: "autonomous" | "guide" = "autonomous", maxSteps = 6) =>
    invoke<ComputerUseRunReport>("computer_use_run_cmd", { goal, mode, maxSteps }),
  computerUseAbort: () =>
    invoke<{ running: boolean; aborted: boolean; openWindowsCount: number; overrideHotkeys: string[] }>(
      "computer_use_abort_cmd",
    ),
  computerUseStatus: () =>
    invoke<{ running: boolean; aborted: boolean; openWindowsCount: number; overrideHotkeys: string[] }>(
      "computer_use_status_cmd",
    ),

  pinterestSearch: (query: string, limit = 10) =>
    invoke<PinterestSearchResult>("pinterest_search_cmd", { query, limit }),

  scanFolderImages: (folderPath?: string | null) =>
    invoke<string[]>("scan_folder_images_cmd", { folderPath: folderPath || null }),
  importProductSubfolders: (parentFolder?: string | null) =>
    invoke<{
      ok: boolean;
      cancelled?: boolean;
      rootFolder?: string;
      count?: number;
      products: Record<string, unknown>[];
    }>("import_product_subfolders_cmd", { parentFolder: parentFolder || null }),
  exportListingsBackup: () =>
    invoke<{ ok: boolean; cancelled?: boolean; path?: string; count?: number }>(
      "export_listings_backup_cmd",
    ),
  restoreListingsBackup: () =>
    invoke<{ ok: boolean; cancelled?: boolean; path?: string; restored?: number }>(
      "restore_listings_backup_cmd",
    ),
  aiGenerateScratchVariations: (params: {
    topic: string;
    category: string;
    condition: string;
    price: string;
    states: string[];
    variationCount?: number;
    notes?: string;
  }) =>
    invoke<{
      ok: boolean;
      titles: string[];
      descriptions: string[];
      description: string;
      tags: string[];
      suggestedPrice: string;
      locations: string[];
      usedModel: string;
    }>("ai_generate_scratch_variations_cmd", params),
  aiAutoFulfillCatalog: (params: {
    templateProduct: Record<string, unknown>;
    products: Record<string, unknown>[];
    states: string[];
  }) => invoke<Record<string, unknown>[]>("ai_auto_fulfill_catalog_cmd", params),

  deskpilotApprovePlan: (planId: string, approve: boolean) =>
    invoke<{ ok: boolean; status: string }>("deskpilot_approve_plan_cmd", {
      planId,
      approve,
    }),

  getOffers: (promoCode?: string) =>
    invoke<{
      source: string;
      campaignId: string;
      bannerBadge: string;
      headline: string;
      subheadline: string;
      appliedDiscountPercent: number;
      maxDiscountPercent: number;
      appliedCode: string;
      appliedReason: string;
      promoError: string;
      offerExpiresAtUnix: number;
      remainingSecs: number;
      plans: {
        id: string;
        name: string;
        description: string;
        seats: number;
        concurrentThreads: number;
        baseMonthlyUsd: number;
        finalMonthlyUsd: number;
        baseMonthlyPkr: number;
        finalMonthlyPkr: number;
        baseAnnualUsd: number;
        finalAnnualUsd: number;
        baseAnnualPkr: number;
        finalAnnualPkr: number;
        discountPercent: number;
        savingsMonthlyPkr: number;
        highlightTag: string;
      }[];
      featureHighlights: { title: string; detail: string }[];
    }>("auth_get_offers_cmd", { promoCode: promoCode || null }),

  // ── MarketDesk v2.7 Atelier Commands ─────────────────────────────────────
  atelierNotificationsList: (limit = 100) =>
    invoke<NotificationRecord[]>("atelier_notifications_list_cmd", { limit }),
  atelierNotificationPush: (payload: {
    category: string;
    priority: string;
    title: string;
    body: string;
    dedupKey?: string;
    actionLabel?: string;
    actionRoute?: string;
    actionPayload?: Record<string, unknown>;
    sendWindowsToast?: boolean;
  }) =>
    invoke<NotificationRecord>("atelier_notification_push_cmd", {
      category: payload.category,
      priority: payload.priority,
      title: payload.title,
      body: payload.body,
      dedupKey: payload.dedupKey || null,
      actionLabel: payload.actionLabel || null,
      actionRoute: payload.actionRoute || null,
      actionPayload: payload.actionPayload || null,
      sendWindowsToast: payload.sendWindowsToast ?? false,
    }),
  atelierNotificationMarkRead: (id: string, read: boolean) =>
    invoke<void>("atelier_notification_mark_read_cmd", { id, read }),
  atelierNotificationsMarkAllRead: () =>
    invoke<void>("atelier_notifications_mark_all_read_cmd"),
  atelierNotificationDismiss: (id: string) =>
    invoke<void>("atelier_notification_dismiss_cmd", { id }),
  atelierNotificationSnooze: (id: string, minutes: number) =>
    invoke<string>("atelier_notification_snooze_cmd", { id, minutes }),

  atelierAiCrewList: () => invoke<AiCrewMember[]>("atelier_ai_crew_list_cmd"),
  atelierAiCrewUpsert: (member: AiCrewMember) =>
    invoke<AiCrewMember[]>("atelier_ai_crew_upsert_cmd", { member }),
  atelierAiCrewDelete: (id: string) =>
    invoke<AiCrewMember[]>("atelier_ai_crew_delete_cmd", { id }),
  atelierAiCrewApplyPreset: (preset: string) =>
    invoke<AiCrewMember[]>("atelier_ai_crew_apply_preset_cmd", { preset }),

  atelierProductionJobsList: (limit = 50) =>
    invoke<ProductionJobRecord[]>("atelier_production_jobs_list_cmd", { limit }),
  atelierProductionTasksList: (jobId: string) =>
    invoke<ProductionTaskRecord[]>("atelier_production_tasks_list_cmd", { jobId }),
  atelierProductionJobSetStatus: (jobId: string, status: string, phaseLabel?: string) =>
    invoke<ProductionJobRecord>("atelier_production_job_set_status_cmd", {
      jobId,
      status,
      phaseLabel: phaseLabel || null,
    }),
  onProductionJobUpdated: (cb: (job: ProductionJobRecord) => void): Promise<UnlistenFn> =>
    listen<ProductionJobRecord>("production://job-updated", (e) => cb(e.payload)),

  atelierBlenderStatus: () => invoke<BlenderBridgeStatus>("atelier_blender_status_cmd"),
  atelierBlenderRpc: (method: string, params?: Record<string, unknown>) =>
    invoke<Record<string, unknown>>("atelier_blender_rpc_cmd", {
      method,
      params: params || {},
    }),
  atelierBlenderOpenGui: (blendPath: string) =>
    invoke<string>("atelier_blender_open_gui_cmd", { blendPath }),

  atelierCinemaEstimate: (durationSecs: number, fps: number, width: number, height: number, engine: string) =>
    invoke<DurationWorkloadEstimate>("atelier_cinema_estimate_cmd", {
      durationSecs,
      fps,
      width,
      height,
      engine,
    }),
  atelierCinemaRunProduction: (req: CinemaRenderRequest) =>
    invoke<CinemaProductionOutcome>("atelier_cinema_run_production_cmd", { req }),
  atelierCinemaProjectsList: () =>
    invoke<CinemaProjectRecord[]>("atelier_cinema_projects_list_cmd"),

  atelierQaIssuesList: (projectId?: string) =>
    invoke<QaIssueRecord[]>("atelier_qa_issues_list_cmd", { projectId: projectId || null }),
  atelierQaIssueUpsert: (issue: QaIssueRecord) =>
    invoke<QaIssueRecord>("atelier_qa_issue_upsert_cmd", { issue }),

  atelierEditorTimelinesList: () =>
    invoke<EditorTimelineRecord[]>("atelier_editor_timelines_list_cmd"),
  atelierEditorTimelineSave: (timeline: EditorTimelineRecord) =>
    invoke<EditorTimelineRecord>("atelier_editor_timeline_save_cmd", { timeline }),
  atelierEditorTitlePresets: () =>
    invoke<KineticTitlePreset[]>("atelier_editor_title_presets_cmd"),
  atelierEditorExportOtio: (spec: TimelineProjectSpec) =>
    invoke<Record<string, unknown>>("atelier_editor_export_otio_cmd", { spec }),
  atelierEditorRenderTimeline: (spec: TimelineProjectSpec) =>
    invoke<MediaValidationReport>("atelier_editor_render_timeline_cmd", { spec }),
  atelierMediaValidate: (path: string) =>
    invoke<MediaValidationReport>("atelier_media_validate_cmd", { path }),

  atelierAssetsList: () => invoke<AssetLibraryRecord[]>("atelier_assets_list_cmd"),
  atelierAssetUpsert: (asset: AssetLibraryRecord) =>
    invoke<AssetLibraryRecord>("atelier_asset_upsert_cmd", { asset }),
  atelierAssetDelete: (id: string, force = false) =>
    invoke<void>("atelier_asset_delete_cmd", { id, force }),
  atelierPolyhavenSearch: (query: string, assetType = "all", limit = 24) =>
    invoke<PolyHavenAssetSummary[]>("atelier_polyhaven_search_cmd", {
      query,
      assetType,
      limit,
    }),

  atelierListingFoldersList: () =>
    invoke<ListingFolderRecord[]>("atelier_listing_folders_list_cmd"),
  atelierListingFolderUpsert: (folder: ListingFolderRecord) =>
    invoke<ListingFolderRecord[]>("atelier_listing_folder_upsert_cmd", { folder }),
  atelierListingFolderDelete: (id: string) =>
    invoke<ListingFolderRecord[]>("atelier_listing_folder_delete_cmd", { id }),
  atelierListingGroupRename: (oldName: string, newName: string, listingType: string) =>
    invoke<void>("atelier_listing_group_rename_cmd", { oldName, newName, listingType }),

  atelierDownloadsList: () => invoke<DownloadRecord[]>("atelier_downloads_list_cmd"),
  atelierDownloadVerified: (payload: {
    name: string;
    category: string;
    url: string;
    destFileName: string;
    expectedSha256?: string;
  }) =>
    invoke<DownloadRecord>("atelier_download_verified_cmd", {
      name: payload.name,
      category: payload.category,
      url: payload.url,
      destFileName: payload.destFileName,
      expectedSha256: payload.expectedSha256 || null,
    }),
  atelierCheckUpdates: () =>
    invoke<{
      currentVersion: string;
      version?: string;
      updateAvailable: boolean;
      signed?: boolean;
      downloadUrl?: string;
      sha256?: string;
      releaseNotes?: string[];
      note?: string;
    }>("atelier_check_updates_cmd"),
  atelierOpenFolder: (path: string) => invoke<void>("atelier_open_folder_cmd", { path }),
};

export interface OpenFieldPreset {
  id: string;
  name: string;
  category: "camera" | "epic" | "vfx" | "mood" | string;
  text: string;
  accentHex: string;
  secondaryHex: string;
}

export interface DirectorAxisOption {
  id: string;
  label: string;
  text: string;
}

export interface DirectorAxis {
  id: string;
  label: string;
  options: DirectorAxisOption[];
}

export interface EraGrade {
  year: number;
  decadeLabel: string;
  text: string;
  sat: number;
  contrast: number;
  fade: number;
  lift: [number, number, number];
  gain: [number, number, number];
  grain: number;
  bloom: number;
  vignette: number;
}

export interface SpeedRampOption {
  id: string;
  label: string;
  note: string;
}

export interface StudioMusicTrackInfo {
  id: string;
  name: string;
  genre: string;
  bpm: number;
  mood: string;
  accentHex: string;
  description: string;
}

export interface StudioMusicRenderResult {
  trackId: string;
  trackName: string;
  wavPath: string;
  dataUrl: string;
  durationSecs: number;
  sampleRate: number;
}

export interface OpenFieldCatalog {
  presets: OpenFieldPreset[];
  directorAxes: DirectorAxis[];
  genreDefaults: Record<string, Record<string, string>>;
  speedRamps: SpeedRampOption[];
  eraMin: number;
  eraMax: number;
  musicTracks: StudioMusicTrackInfo[];
}

export interface StudioCastMember {
  id: string;
  handle: string;
  name: string;
  kind: "character" | "prop" | "place" | string;
  species: string;
  description: string;
  accentHex: string;
  referenceImage?: string | null;
  createdAt: string;
}

export interface OpenFieldSceneShot {
  id: string;
  framing: string;
  moveId: string;
  action: string;
  seconds: number;
  ramp: string;
}

export interface StudioJobRequest {
  prompt: string;
  mode?: string;
  engine?: string;
  presetId?: string;
  aspectRatio?: string;
  durationSecs?: number;
  musicTrackId?: string;
  withSound?: boolean;
  eraYear?: number | null;
  speedRamp?: string;
  directorPicks?: Record<string, string>;
  shots?: OpenFieldSceneShot[];
  focalLengthMm?: number | null;
  startImagePath?: string | null;
  endImagePath?: string | null;
  renderBlenderHero?: boolean;
}

export interface StudioJobRecord {
  id: string;
  title: string;
  prompt: string;
  compiledPrompt: string;
  mode: string;
  engine: string;
  presetId: string;
  presetName: string;
  aspectRatio: string;
  durationSecs: number;
  status: "queued" | "running" | "done" | "error" | string;
  stageLabel: string;
  progress: number;
  activeAgentCount: number;
  musicTrackId: string;
  musicWavPath?: string | null;
  musicDataUrl?: string | null;
  blenderStillPath?: string | null;
  error?: string | null;
  project?: CodeStudioProject | null;
  shots: OpenFieldSceneShot[];
  eraGrade?: EraGrade | null;
  speedRamp: string;
  focalLengthMm: number;
  provenanceLabel: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreativeQuestionOption {
  id: string;
  label: string;
  recommended: boolean;
}

export interface CreativeDirectionQuestion {
  id: string;
  title: string;
  options: CreativeQuestionOption[];
}

export interface CreativeDirectionPrompt {
  subject: string;
  intro: string;
  questions: CreativeDirectionQuestion[];
  quickGeneratePrompt: string;
}

export interface AriaTurnStepEvent {
  threadId: string;
  stepId: string;
  status: "running" | "done" | "error" | string;
  label: string;
  tool: string;
  detail: string;
  elapsedMs: number;
}

export interface ContextUsageTelemetry {
  contextLimit: number;
  totalTokens: number;
  inputTokens: number;
  outputTokens: number;
  reasoningTokens: number;
  cacheReadTokens: number;
  usagePercent: number;
  estimatedCostUsd: number;
}

export function parseCsvLine(line: string): string[] {
  const out: string[] = [];
  let cur = "";
  let inQuotes = false;
  for (let i = 0; i < line.length; i++) {
    const ch = line[i];
    if (ch === '"') {
      if (inQuotes && line[i + 1] === '"') {
        cur += '"';
        i++;
      } else {
        inQuotes = !inQuotes;
      }
    } else if (ch === "," && !inQuotes) {
      out.push(cur.trim());
      cur = "";
    } else {
      cur += ch;
    }
  }
  out.push(cur.trim());
  return out;
}

// ── MarketDesk v2.7 Atelier DTOs ─────────────────────────────────────────────
export interface NotificationRecord {
  id: string;
  dedupKey: string;
  category: string;
  priority: string;
  title: string;
  body: string;
  actionLabel: string;
  actionRoute: string;
  actionPayload: Record<string, unknown>;
  isRead: boolean;
  dismissed: boolean;
  snoozedUntil: string;
  createdAt: string;
}

export interface AiCrewMember {
  id: string;
  name: string;
  avatar: string;
  color: string;
  role: string;
  provider: string;
  model: string;
  effort: string;
  skills: string[];
  permissions: string[];
  assignedProject: string;
  budgetMb: number;
  fallbackProvider: string;
  active: boolean;
  isStandbySupervisor: boolean;
  updatedAt: string;
}

export interface ProductionJobRecord {
  id: string;
  idempotencyKey: string;
  title: string;
  brief: string;
  projectId: string;
  status: string;
  phaseLabel: string;
  progressMeasured: number | null;
  totalUnits: number;
  completedUnits: number;
  durationSecs: number;
  fps: number;
  resolution: string;
  engine: string;
  outputPath: string;
  previewPath: string;
  metadata: Record<string, unknown>;
  errorText: string;
  createdAt: string;
  updatedAt: string;
}

export interface ProductionTaskRecord {
  id: string;
  jobId: string;
  name: string;
  role: string;
  assignedCrewId: string;
  dependsOn: string[];
  priority: number;
  status: string;
  leaseOwner: string;
  leaseExpiresAt: string;
  heartbeatAt: string;
  retryCount: number;
  maxRetries: number;
  ownedFiles: string[];
  checkpoint: Record<string, unknown>;
  result: Record<string, unknown>;
  errorText: string;
  createdAt: string;
  updatedAt: string;
}

export interface BlenderBridgeStatus {
  installed: boolean;
  running: boolean;
  exePath: string;
  version: string;
  port: number;
  activeEngine: string;
  availableEngines: string[];
  objectCount: number;
  blendPath: string;
}

export interface DurationWorkloadEstimate {
  durationSecs: number;
  fps: number;
  width: number;
  height: number;
  totalFrames: number;
  shotCount: number;
  estimatedFrameCacheMb: number;
  estimatedFinalMp4Mb: number;
  estimatedRenderMinutes: number;
  requiresConfirmation: boolean;
  advisory: string;
}

export interface CinemaRenderRequest {
  projectId?: string;
  title: string;
  brief: string;
  characterName?: string;
  durationSecs: number;
  fps: number;
  width: number;
  height: number;
  engine: string;
  cameraMotion: string;
  focalLengthMm: number;
  musicTrackId: string;
  sunElevationDeg?: number;
  sunIntensity?: number;
  exposure?: number;
  mistDensity?: number;
  idempotencyKey?: string;
}

export interface CinemaProjectRecord {
  id: string;
  title: string;
  brief: string;
  durationSecs: number;
  fps: number;
  width: number;
  height: number;
  aspectRatio: string;
  engine: string;
  blendPath: string;
  script: Record<string, unknown>;
  storyboard: unknown;
  shots: unknown;
  characters: unknown;
  audio: Record<string, unknown>;
  renderManifest: Record<string, unknown>;
  revision: number;
  updatedAt: string;
}

export interface QaIssueRecord {
  id: string;
  projectId: string;
  jobId: string;
  sceneId: string;
  shotId: string;
  frameRange: string;
  evidencePath: string;
  description: string;
  severity: string;
  assignedCrew: string;
  proposedFix: string;
  state: string;
  verificationNote: string;
  createdAt: string;
  updatedAt: string;
}

export interface MediaValidationReport {
  ok: boolean;
  path: string;
  exists: boolean;
  sizeBytes: number;
  durationSecs: number;
  width: number;
  height: number;
  fps: number;
  hasVideo: boolean;
  hasAudio: boolean;
  decodeErrors: number;
  summary: string;
}

export interface CinemaProductionOutcome {
  job: ProductionJobRecord;
  project: CinemaProjectRecord;
  viewportPreviewPath: string;
  correctionApplied: boolean;
  issues: QaIssueRecord[];
  mediaValidation: MediaValidationReport;
  blendPath: string;
  audioPath: string;
  outputMp4: string;
}

export interface TimelineClip {
  id: string;
  name: string;
  trackType: string;
  sourcePath: string;
  sourceIn: number;
  sourceOut: number;
  timelineStart: number;
  speed: number;
  volume: number;
  fadeIn: number;
  fadeOut: number;
  transitionIn: string;
  transitionDur: number;
  brightness: number;
  contrast: number;
  saturation: number;
  titleText: string;
  titlePreset: string;
}

export interface TimelineTrack {
  id: string;
  name: string;
  kind: string;
  locked: boolean;
  muted: boolean;
  solo: boolean;
  visible: boolean;
  clips: TimelineClip[];
}

export interface TimelineProjectSpec {
  id: string;
  title: string;
  width: number;
  height: number;
  fps: number;
  format: string;
  crf: number;
  tracks: TimelineTrack[];
}

export interface EditorTimelineRecord {
  id: string;
  projectId: string;
  title: string;
  width: number;
  height: number;
  fps: number;
  durationSecs: number;
  tracks: TimelineTrack[];
  markers: unknown[];
  exportSettings: Record<string, unknown>;
  revision: number;
  updatedAt: string;
}

export interface KineticTitlePreset {
  id: string;
  name: string;
  category: string;
  description: string;
  fontSize: number;
  yExpr: string;
}

export interface AssetLibraryRecord {
  id: string;
  name: string;
  assetType: string;
  filePath: string;
  thumbnailPath: string;
  sha256: string;
  sizeBytes: number;
  folder: string;
  tags: string[];
  favorite: boolean;
  sourceProvider: string;
  author: string;
  license: string;
  commercialAllowed: boolean;
  attribution: string;
  usedByProjects: string[];
  createdAt: string;
}

export interface PolyHavenAssetSummary {
  id: string;
  name: string;
  assetType: string;
  categories: string[];
  tags: string[];
  thumbnailUrl: string;
  license: string;
  attribution: string;
}

export interface ListingFolderRecord {
  id: string;
  name: string;
  color: string;
  favorite: boolean;
  archived: boolean;
  groupNames: string[];
  createdAt: string;
  updatedAt: string;
}

export interface DownloadRecord {
  id: string;
  name: string;
  category: string;
  url: string;
  destPath: string;
  expectedSha256: string;
  actualSha256: string;
  totalBytes: number;
  downloadedBytes: number;
  status: string;
  errorText: string;
  createdAt: string;
  updatedAt: string;
}
