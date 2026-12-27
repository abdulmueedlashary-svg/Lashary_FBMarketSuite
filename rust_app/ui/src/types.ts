export interface AccountSummary {
  id: string;
  name: string;
  subName: string;
  group: string;
  loginMethod: string;
  status: string;
  lastActivity: string;
  ready: boolean;
  blocked: boolean;
  restriction: string;
  proxy: string;
  proxyType: string;
  proxyEnabled: boolean;
  preferredBrowser: string;
  browserPath: string;
  profileDir: string;
  cUser: string;
  username: string;
  hasSavedCookies: boolean;
}

export interface ListingGroupSummary {
  name: string;
  listingType: string;
  titleCount: number;
  descriptionPresent: boolean;
  locationCount: number;
  imageCount: number;
  updatedAt: string;
  data: Record<string, unknown>;
}

export interface CampaignRecord {
  id: string;
  name: string;
  mode: string;
  accountIds: string[];
  groupName: string;
  locations: string[];
  enabled: boolean;
  status: string;
  lastRun: string;
  nextRun: string;
  successCount: number;
  failureCount: number;
  attentionCount: number;
}

export interface ScheduleRecord {
  id: string;
  name: string;
  campaignId: string;
  scheduleType: string;
  targetDate: string;
  targetTime: string;
  weekdays: number[];
  timezone: string;
  enabled: boolean;
  lastRun: string;
  nextRun: string;
  lastResult: string;
}

export interface JobRecord {
  id: string;
  account: string;
  jobType: string;
  status: string;
  message: string;
  createdAt: string;
  updatedAt: string;
  requested: number;
  published: number;
  attention: number;
}

export interface DashboardMetrics {
  accountsReady: number;
  totalAccounts: number;
  listingGroups: number;
  listingsToday: number;
  publishedTotal: number;
  needsAttention: number;
  runningTasks: number;
  successRate: number;
  storageBytes: number;
  storageSummary: string;
}

export interface AutomationState {
  running: boolean;
  paused: boolean;
  runId: string;
  status: string;
  stage: string;
  action: string;
  current: number;
  total: number;
  accountIndex: number;
  accountTotal: number;
  currentAccount: string;
  published: number;
  draftsSaved: number;
  failed: number;
  needsAttention: number;
}

export interface UserProfileDto {
  uid: string;
  email: string;
  displayName: string;
  emailVerified: boolean;
  status: string;
  planId: string;
  planName: string;
  expiresAt: string;
  seatLimit: number;
  authorizedDevices: string[];
  isDeviceAuthorized: boolean;
  accountId: string;
  suspensionReason: string;
  demoUsed: boolean;
  isExpired: boolean;
}

export interface AuthSessionDto {
  signedIn: boolean;
  user: UserProfileDto | null;
  hwid: string;
  deviceName: string;
  licenseAllowed: boolean;
  licenseMessage: string;
}

export interface AppSnapshot {
  appName: string;
  version: string;
  updatedAt: string;
  metrics: DashboardMetrics;
  automation: AutomationState;
  accounts: AccountSummary[];
  accountGroups: string[];
  listingGroups: ListingGroupSummary[];
  campaigns: CampaignRecord[];
  schedules: ScheduleRecord[];
  jobs: JobRecord[];
  settings: Record<string, unknown>;
  auth: AuthSessionDto;
}

export interface DryRunReport {
  valid: boolean;
  totalChecks: number;
  passedChecks: number;
  warningChecks: number;
  errorChecks: number;
  items: { category: string; name: string; status: string; message: string }[];
  summary: string;
}

export interface ProxyTestResult {
  raw: string;
  display: string;
  proxyType: string;
  ok: boolean;
  latencyMs: number;
  externalIp: string;
  error: string;
}

export interface CollisionTelemetry {
  safe: boolean;
  statusLabel: string;
  conflictCount: number;
  warnings: string[];
}

export interface AutoClickerStatus {
  running: boolean;
  mode: string;
  action: string;
  intervalMs: number;
  clicksSent: number;
  lastX: number;
  lastY: number;
}

export interface ListingQualityScore {
  score: number;
  grade: string;
  warnings: string[];
  suggestions: string[];
  flaggedWords: string[];
}

export interface DuplicateScanReport {
  scannedFiles: number;
  duplicateGroups: { sha256: string; sizeBytes: number; files: string[] }[];
  duplicateCount: number;
  reclaimableBytes: number;
}

export interface SystemTelemetry {
  cpuPercent: number;
  memoryUsedGb: number;
  memoryTotalGb: number;
  memoryPercent: number;
  appRamMb: number;
  browserWorkersRamMb: number;
  activeBrowserCount: number;
  ramPressure: "normal" | "elevated" | "critical";
  timestampMs: number;
  os: string;
  arch: string;
}

export interface WorkerFocusEvent {
  accountId: string;
  accountName: string;
  step: string;
  targetLabel: string;
  itemIndex: number;
  itemTotal: number;
  windowMode: string;
  timestampMs: number;
}
