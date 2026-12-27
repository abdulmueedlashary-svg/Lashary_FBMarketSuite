import { useEffect, useState } from "react";
import {
  Activity,
  ArrowRight,
  CheckCircle2,
  Clapperboard,
  Cpu,
  Crown,
  ExternalLink,
  Film,
  FolderKanban,
  Layers,
  Mic,
  Play,
  Scissors,
  ShieldCheck,
  SlidersHorizontal,
  Square,
  Users,
  Users2,
  Volume2,
} from "lucide-react";
import { api, type AriaGreetingPayload, type LiveRamBudget, type ProductionJobRecord } from "../ipc";
import { ariaAudio } from "../lib/audioPlayer";
import type { AppSnapshot, SystemTelemetry, WorkerFocusEvent } from "../types";
import type { NavId } from "../components/Sidebar";
import { CraftCheckbox } from "../components/CraftControls";
import { useAppStore } from "../stores/appStore";
import { StatusPill } from "../components/ui/StatusAndSkeleton";
import { AnimatedCounter } from "../components/ui/MotionPrimitives";
import { Animated3DIcon } from "../components/ui/Animated3DIcon";
import { toast } from "../components/ui/Toaster";

const WORKFLOW_LABELS: Record<string, string> = {
  thunder_fast_listings: "Post item listings",
  create_drafts: "Save drafts only",
  publish_drafts: "Publish saved drafts",
  vehicle: "Post vehicles",
  property: "Post rentals / homes",
  service: "Post local services",
  renew: "Renew listings",
  delete_and_relist: "Delete & relist",
  delete_drafts: "Remove drafts",
};

export function DashboardPage({
  snapshot,
  telemetry,
  telemetryMs = 1000,
  onChangeTelemetryMs,
  workerFocus = [],
  selectedAccountIds,
  selectedGroup,
  selectedMode,
  onChangeAccountIds,
  onChangeGroup,
  onChangeMode,
  onDryRun,
  onNavigate,
  onOpenDeskPilot,
}: {
  snapshot: AppSnapshot;
  telemetry?: SystemTelemetry | null;
  telemetryHistory?: number[];
  telemetryMs?: number;
  onChangeTelemetryMs?: (ms: number) => void;
  workerFocus?: WorkerFocusEvent[];
  selectedAccountIds: string[];
  selectedGroup: string;
  selectedMode: string;
  onChangeAccountIds: (ids: string[]) => void;
  onChangeGroup: (group: string) => void;
  onChangeMode: (mode: string) => void;
  onDryRun: () => void;
  onNavigate: (id: NavId) => void;
  onOpenDeskPilot?: () => void;
}) {
  const [drafts, setDrafts] = useState<
    { id: string; productTitle: string; status: string; draftUrl?: string; updatedAt: string; failureReason: string }[]
  >([]);
  const [greeting, setGreeting] = useState<AriaGreetingPayload | null>(null);
  const [ramBudget, setRamBudget] = useState<LiveRamBudget | null>(null);
  const [recentProductions, setRecentProductions] = useState<ProductionJobRecord[]>([]);
  const [workspaceFocus, setWorkspaceFocus] = useState<"all" | "cinema" | "commerce">(() => {
    try {
      const saved = localStorage.getItem("md_home_focus");
      if (saved === "cinema" || saved === "commerce") return saved;
    } catch {
      // ignore
    }
    return "all";
  });
  const [err, setErr] = useState("");
  const [showTech, setShowTech] = useState(false);
  const { headless, setHeadless } = useAppStore();

  useEffect(() => {
    api.loadFacebookDrafts().then(setDrafts).catch(() => {});
    api.ariaGetGreeting(snapshot.auth.user?.displayName || undefined).then(setGreeting).catch(() => {});
    api.ramBudgetGet().then(setRamBudget).catch(() => {});
    api.atelierProductionJobsList(6).then(setRecentProductions).catch(() => {});
  }, [snapshot.updatedAt, snapshot.auth.user?.displayName]);

  const setFocusAndPersist = (next: "all" | "cinema" | "commerce") => {
    setWorkspaceFocus(next);
    try {
      localStorage.setItem("md_home_focus", next);
    } catch {
      // ignore
    }
  };

  const sys = telemetry ?? null;
  const { metrics, automation } = snapshot;
  const aiReady = snapshot.settings?.ai_setup_completed === true;
  const hasRealRuns = snapshot.jobs.length > 0 || metrics.publishedTotal > 0;

  const handleStart = async () => {
    setErr("");
    try {
      await api.startAutomation({
        accountIds:
          selectedAccountIds.length > 0
            ? selectedAccountIds
            : snapshot.accounts.slice(0, 1).map((a) => a.id),
        listingGroup: selectedGroup || snapshot.listingGroups[0]?.name || "",
        automationKey: selectedMode,
        headless,
        dryRun: false,
      });
      toast.info("Posting started quietly in the background.");
    } catch (e) {
      const msg = String(e);
      setErr(msg);
      toast.error(msg);
    }
  };

  const needsOnboardingSteps = metrics.accountsReady === 0 || metrics.listingGroups === 0;

  return (
    <div className="space-y-6 max-w-[1440px] page-enter">
      {/* Calm Executive Studio Greeting + 3-Pillar Interactive Launch Dock */}
      <div className="rounded-2xl p-6 card-surface card-hero-lit space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-5">
          <div className="flex items-center gap-4 min-w-0">
            <Animated3DIcon kind="aria" size={56} />
            <div className="min-w-0 space-y-1">
              <h1 className="type-page text-[23px]">
                <span className="kt-line-clip">
                  <span className="kt-line-reveal">
                    {greeting?.greetingText || "Welcome back"} — studio is{" "}
                    <span className="md-highlight">
                      {automation.running ? "running live" : "ready"}
                    </span>
                  </span>
                </span>
              </h1>
              <p className="type-caption max-w-[660px]">
                {ramBudget
                  ? `${ramBudget.maxAiAgentSlots} dynamic AI agent slots (${(ramBudget.availableRamMb / 1024).toFixed(1)} GB free RAM) · ${metrics.accountsReady} ready account(s) · ${metrics.listingGroups} listing group(s).`
                  : "Create cartoons, 3D renders & videos on a blank canvas, talk live with Aria, control Windows via Skydive UIA, or automate Marketplace."}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {greeting && (
              <button
                type="button"
                onClick={() =>
                  ariaAudio.speakAria(greeting.spokenText, greeting.voicePreset, { smartSummary: false }).catch(() => {})
                }
                className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2.5 text-[12.5px] btn-secondary"
                title="Hear Aria's personalized greeting"
              >
                <Volume2 className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
                <span>Hear Aria</span>
              </button>
            )}
            <button
              type="button"
              onClick={onOpenDeskPilot}
              className="inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-[13px] btn-primary"
            >
              <Mic className="h-4 w-4" /> Talk to Aria
            </button>
            <button
              type="button"
              onClick={() => onNavigate("creator-studio")}
              className="inline-flex items-center gap-2 rounded-xl px-3.5 py-2.5 text-[13px] btn-secondary"
            >
              <Film className="h-4 w-4" style={{ color: "var(--accent)" }} /> Blank Studio
            </button>
            <button
              type="button"
              onClick={() => onNavigate("pricing")}
              className="inline-flex items-center gap-1.5 rounded-xl px-3 py-2.5 text-[12.5px] btn-secondary"
            >
              <Crown className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} /> Plans
            </button>
          </div>
        </div>

        {/* Adaptive Workspace Focus Selector */}
        <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
          <div className="inline-flex rounded-xl p-1 inset-surface text-[12px]">
            {(
              [
                { id: "all", label: "All Workspaces" },
                { id: "cinema", label: "Cinema & Creative" },
                { id: "commerce", label: "Commerce & Selling" },
              ] as const
            ).map((opt) => (
              <button
                key={opt.id}
                type="button"
                onClick={() => setFocusAndPersist(opt.id)}
                className={`rounded-lg px-3 py-1 font-medium transition-colors ${
                  workspaceFocus === opt.id ? "btn-primary" : ""
                }`}
                style={workspaceFocus === opt.id ? undefined : { color: "var(--text-secondary)" }}
              >
                {opt.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2 text-[12px]">
            <button
              type="button"
              onClick={() => onNavigate("productions")}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 inset-surface hover:border-[var(--accent-border)]"
            >
              <Clapperboard className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
              <span>Active Productions ({recentProductions.length})</span>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("video_editor")}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 inset-surface hover:border-[var(--accent-border)]"
            >
              <Scissors className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
              <span>Video &amp; Audio Studio</span>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("ai_team")}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 inset-surface hover:border-[var(--accent-border)]"
            >
              <Users2 className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
              <span>AI Dev Team</span>
            </button>
            <button
              type="button"
              onClick={() => onNavigate("library")}
              className="inline-flex items-center gap-1.5 rounded-lg px-2.5 py-1.5 inset-surface hover:border-[var(--accent-border)]"
            >
              <Layers className="h-3.5 w-3.5" style={{ color: "var(--accent)" }} />
              <span>Asset Library</span>
            </button>
          </div>
        </div>

        {/* 4 Sculpted 3D Studio Pillars */}
        <div className="grid sm:grid-cols-2 xl:grid-cols-4 gap-3 pt-1">
          {[
            {
              kind: "aria" as const,
              title: "Aria Voice & Chat",
              desc: "General assistant, live voice calls, Plan & Autonomous modes.",
              action: () => onNavigate("deskpilot"),
            },
            {
              kind: "studio" as const,
              title: "Blender Cinema Studio",
              desc: "Genuine Blender 5.2 renders, custom duration & Visual QA.",
              action: () => onNavigate("productions"),
            },
            {
              kind: "desktop" as const,
              title: "Video & Audio Editor",
              desc: "Multi-track non-destructive FFmpeg timeline & .otio export.",
              action: () => onNavigate("video_editor"),
            },
            {
              kind: "listings" as const,
              title: "Listings & Folders",
              desc: "Organize folders, AI Scratch, VIN decode, CSV & Auto-Poster.",
              action: () => onNavigate("listings"),
            },
          ].map((pillar) => (
            <button
              key={pillar.title}
              type="button"
              onClick={pillar.action}
              className="text-left rounded-xl p-3.5 inset-surface card-interactive flex items-center gap-3.5"
            >
              <Animated3DIcon kind={pillar.kind} size={46} />
              <div className="min-w-0">
                <div className="text-[13.5px] font-semibold truncate">{pillar.title}</div>
                <div className="text-[11.5px] leading-snug mt-0.5 line-clamp-2" style={{ color: "var(--text-secondary)" }}>
                  {pillar.desc}
                </div>
              </div>
            </button>
          ))}
        </div>
      </div>

      {/* Beginner 3-Step Checklist (automatically collapses once user has accounts & listings) */}
      {needsOnboardingSteps && (
        <div className="rounded-2xl p-5 card-surface space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="type-section">Start here in 3 simple steps</h2>
            <button
              type="button"
              onClick={() => onNavigate("support")}
              className="text-[12.5px] font-medium hover:underline"
              style={{ color: "var(--accent)" }}
            >
              Read 5-minute guide
            </button>
          </div>
          <div className="grid sm:grid-cols-3 gap-3">
            {[
              {
                step: "Step 1",
                title: "Connect Free AI",
                desc: "1-click OpenCode sign-in with zero API keys.",
                done: aiReady,
                nav: "ai-hub" as NavId,
              },
              {
                step: "Step 2",
                title: "Add Facebook Account",
                desc: "Sign in to Facebook once and save your session.",
                done: metrics.accountsReady > 0,
                nav: "accounts" as NavId,
              },
              {
                step: "Step 3",
                title: "Create First Listing",
                desc: "Type details, paste a store link, or decode a car VIN.",
                done: metrics.listingGroups > 0,
                nav: "listings" as NavId,
              },
            ].map((item) => (
              <button
                key={item.step}
                type="button"
                onClick={() => onNavigate(item.nav)}
                className="text-left rounded-xl p-4 inset-surface flex flex-col justify-between gap-2.5 transition-colors"
              >
                <div className="flex items-center justify-between">
                  <span className="type-meta">{item.step}</span>
                  {item.done ? (
                    <CheckCircle2 className="h-4 w-4 text-emerald-500" />
                  ) : (
                    <ArrowRight className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} />
                  )}
                </div>
                <div>
                  <div className="text-[14px] font-semibold">{item.title}</div>
                  <div className="type-caption text-[12px] mt-0.5">{item.desc}</div>
                </div>
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Clean Numeric Stat Row (Unslop: numbers only, crisp tabular typography) */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-3.5">
        <div className="rounded-xl p-5 card-surface">
          <div className="type-meta">Ready accounts</div>
          <div className="mt-2 type-kpi">
            <AnimatedCounter value={metrics.accountsReady} />
            <span className="text-[16px] font-normal ml-0.5" style={{ color: "var(--text-muted)" }}>
              /{metrics.totalAccounts}
            </span>
          </div>
          <div className="mt-1 type-caption text-[12px]">Connected Facebook profiles</div>
        </div>

        <div className="rounded-xl p-5 card-surface">
          <div className="type-meta">Posted today</div>
          <div className="mt-2 type-kpi" style={{ color: "var(--accent)" }}>
            <AnimatedCounter value={metrics.listingsToday} />
          </div>
          <div className="mt-1 type-caption text-[12px]">{metrics.publishedTotal} total posted</div>
        </div>

        <div className="rounded-xl p-5 card-surface">
          <div className="type-meta">Success rate</div>
          <div className="mt-2 type-kpi">
            {hasRealRuns ? (
              <AnimatedCounter value={metrics.successRate} suffix="%" />
            ) : (
              <span style={{ color: "var(--text-muted)" }}>—</span>
            )}
          </div>
          <div className="mt-1 type-caption text-[12px]">
            {hasRealRuns ? `${metrics.listingGroups} saved listing groups` : "No posting runs recorded yet"}
          </div>
        </div>

        <div className="rounded-xl p-5 card-surface">
          <div className="type-meta">Items needing review</div>
          <div className="mt-2 type-kpi">
            <AnimatedCounter value={metrics.needsAttention} />
          </div>
          <div className="mt-1 type-caption text-[12px]">Skipped or paused posts</div>
        </div>
      </div>

      {/* Active Cinema Productions Summary (Visible in All & Cinema Focus) */}
      {workspaceFocus !== "commerce" && (
        <div className="rounded-xl p-5 card-surface space-y-3">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="type-section">Recent Cinema Productions</h2>
              <p className="type-caption mt-0.5">Persistent SQLite jobs survive navigation and restarts.</p>
            </div>
            <button
              type="button"
              onClick={() => onNavigate("productions")}
              className="text-[12.5px] font-medium hover:underline"
              style={{ color: "var(--accent)" }}
            >
              Open Active Productions
            </button>
          </div>
          {recentProductions.length === 0 ? (
            <div className="rounded-xl p-4 inset-surface flex items-center justify-between gap-4">
              <div className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
                No cinema productions launched yet. Start a genuine Blender 3D scene with unrestricted duration and continuous visual QA.
              </div>
              <button
                type="button"
                onClick={() => onNavigate("productions")}
                className="rounded-lg px-3.5 py-2 text-[12.5px] btn-primary shrink-0"
              >
                New Production
              </button>
            </div>
          ) : (
            <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {recentProductions.slice(0, 3).map((job) => (
                <button
                  key={job.id}
                  type="button"
                  onClick={() => onNavigate("productions")}
                  className="text-left rounded-xl p-3.5 inset-surface card-interactive space-y-1.5"
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[13px] font-semibold truncate">{job.title}</span>
                    <StatusPill tone={job.status === "completed" ? "success" : job.status === "failed" ? "danger" : "neutral"}>
                      {job.status}
                    </StatusPill>
                  </div>
                  <div className="text-[11.5px] truncate" style={{ color: "var(--text-secondary)" }}>
                    {job.phaseLabel}
                  </div>
                  <div className="text-[11px] font-mono tabular-nums" style={{ color: "var(--text-muted)" }}>
                    {job.resolution} · {job.fps} fps · {Math.round(job.durationSecs)}s
                  </div>
                </button>
              ))}
            </div>
          )}
        </div>
      )}

      {/* Main Action Area: Quick Poster + Right Navigation & Quiet Technical Info */}
      {workspaceFocus !== "cinema" && (
      <div className="grid lg:grid-cols-[1.55fr_1fr] gap-4">
        <div className="rounded-xl p-5 card-surface space-y-4">
          <div className="flex items-center justify-between gap-3">
            <div>
              <h2 className="type-section">Quick Poster</h2>
              <p className="type-caption mt-0.5">
                Choose what to post, pick your listing and account, then click Start Posting.
              </p>
            </div>
            <span className="rounded-md px-2.5 py-1 text-[12px] font-mono inset-surface tabular-nums">
              {automation.current}/{automation.total}
            </span>
          </div>

          <div className="grid sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[12.5px] font-medium mb-1.5" style={{ color: "var(--text-secondary)" }}>
                Action
              </label>
              <select
                value={selectedMode}
                onChange={(e) => onChangeMode(e.target.value)}
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              >
                <option value="thunder_fast_listings">Post item listings</option>
                <option value="create_drafts">Save as drafts only</option>
                <option value="publish_drafts">Publish saved drafts</option>
                <option value="vehicle">Post vehicles</option>
                <option value="property">Post rentals &amp; homes</option>
                <option value="service">Post local services</option>
                <option value="renew">Renew active listings (F2)</option>
                <option value="delete_and_relist">Delete &amp; relist older ads</option>
                <option value="delete_drafts">Remove queued drafts</option>
              </select>
            </div>

            <div>
              <label className="block text-[12.5px] font-medium mb-1.5" style={{ color: "var(--text-secondary)" }}>
                Listing group
              </label>
              <select
                value={selectedGroup}
                onChange={(e) => onChangeGroup(e.target.value)}
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              >
                {snapshot.listingGroups.length === 0 ? (
                  <option value="">No listings created yet</option>
                ) : (
                  snapshot.listingGroups.map((g) => (
                    <option key={g.name} value={g.name}>
                      {g.name} ({g.titleCount})
                    </option>
                  ))
                )}
              </select>
            </div>

            <div>
              <label className="block text-[12.5px] font-medium mb-1.5" style={{ color: "var(--text-secondary)" }}>
                Facebook account
              </label>
              <select
                value={selectedAccountIds[0] || ""}
                onChange={(e) => onChangeAccountIds(e.target.value ? [e.target.value] : [])}
                className="w-full rounded-lg px-3 py-2 text-[13px] inset-surface outline-none"
              >
                <option value="">First ready account</option>
                {snapshot.accounts.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.name} ({a.status})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="rounded-xl p-3.5 inset-surface space-y-2">
            <div className="flex items-center justify-between text-[12.5px]">
              <span className="font-medium">{automation.stage}</span>
              <span className="font-mono text-[12px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                Posted {automation.published} · Drafts {automation.draftsSaved} · Issues {automation.failed}
              </span>
            </div>
            <div className="h-1.5 w-full rounded-full bg-black/10 dark:bg-white/10 overflow-hidden">
              <div
                className="h-full origin-left transition-transform duration-300"
                style={{
                  backgroundColor: "var(--accent)",
                  transform: `scaleX(${
                    automation.total > 0 ? Math.min(1, Math.max(0, automation.current / automation.total)) : 0
                  })`,
                }}
              />
            </div>
            <div className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              {automation.action}
            </div>
          </div>

          {err && (
            <div className="rounded-lg p-3 text-[12.5px] bg-red-500/10 border border-red-500/30 text-red-500">
              {err}
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 pt-1">
            <CraftCheckbox checked={headless} onChange={setHeadless} label="Hide browser window while posting" />

            <div className="flex flex-wrap items-center gap-2">
              {!automation.running && (
                <button
                  onClick={async () => {
                    try {
                      await api.startAutomation({
                        accountIds:
                          selectedAccountIds.length > 0
                            ? selectedAccountIds
                            : snapshot.accounts.slice(0, 1).map((a) => a.id),
                        listingGroup: selectedGroup || snapshot.listingGroups[0]?.name || "",
                        automationKey: "renew",
                        headless,
                        dryRun: false,
                      });
                      toast.info("Renewing active listings...");
                    } catch (e) {
                      toast.error(String(e));
                    }
                  }}
                  title="Renew active listings (F2)"
                  className="inline-flex items-center gap-1.5 rounded-lg px-3 py-2 text-[12.5px] btn-secondary"
                >
                  <kbd className="kbd-cap">F2</kbd>
                  Renew
                </button>
              )}
              <button
                onClick={onDryRun}
                className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
              >
                <CheckCircle2 className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.6} />
                Check First
              </button>
              {automation.running ? (
                <button
                  onClick={() => api.stopAutomation()}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 hover:bg-red-500 text-white px-4 py-2 text-[13px] font-medium"
                >
                  <Square className="h-3.5 w-3.5" /> Stop
                </button>
              ) : (
                <button
                  onClick={handleStart}
                  className="inline-flex items-center gap-1.5 rounded-lg px-4.5 py-2 text-[13px] btn-primary"
                >
                  <Play className="h-3.5 w-3.5" /> Start Posting
                </button>
              )}
            </div>
          </div>
        </div>

        {/* Right Card: Shortcuts + Live Activity + Hidden-by-Default Technical Info */}
        <div className="rounded-xl p-5 card-surface flex flex-col justify-between gap-4">
          <div className="space-y-3">
            <h2 className="type-section">Shortcuts</h2>
            <div className="space-y-2">
              {[
                { label: "Manage Facebook accounts", nav: "accounts" as NavId, icon: Users },
                { label: "Edit listings, VINs & store imports", nav: "listings" as NavId, icon: FolderKanban },
                { label: "Connect or switch free AI models", nav: "ai-hub" as NavId, icon: Cpu },
                { label: "Photos, text styles & copy tools", nav: "ai-tools" as NavId, icon: SlidersHorizontal },
                { label: "Schedules & daily auto-posting", nav: "campaigns" as NavId, icon: ShieldCheck },
              ].map((q) => {
                const Icon = q.icon;
                return (
                  <button
                    key={q.label}
                    onClick={() => onNavigate(q.nav)}
                    className="flex w-full items-center gap-2.5 rounded-lg px-3 py-2.5 text-[13px] inset-surface transition-colors"
                  >
                    <Icon className="h-4 w-4 shrink-0" style={{ color: "var(--text-muted)" }} strokeWidth={1.55} />
                    <span className="truncate">{q.label}</span>
                  </button>
                );
              })}
            </div>

            {automation.running && workerFocus.length > 0 && (
              <div className="rounded-lg p-3 inset-surface space-y-1.5">
                <div className="flex items-center gap-1.5 text-[12px] font-medium" style={{ color: "var(--accent)" }}>
                  <Activity className="h-3.5 w-3.5" />
                  Posting now ({workerFocus.length})
                </div>
                {workerFocus.slice(0, 3).map((wf) => (
                  <div key={wf.accountId} className="text-[12px] truncate" style={{ color: "var(--text-secondary)" }}>
                    <strong style={{ color: "var(--text)" }}>{wf.accountName}</strong>: {wf.targetLabel} ({wf.itemIndex}/{wf.itemTotal})
                  </div>
                ))}
              </div>
            )}
          </div>

          <div className="pt-2 border-t space-y-2" style={{ borderColor: "var(--border)" }}>
            <div className="flex items-center justify-between">
              <button
                type="button"
                onClick={() => setShowTech((v) => !v)}
                className="text-[12px] hover:underline"
                style={{ color: "var(--text-muted)" }}
              >
                {showTech ? "Hide technical info" : "Technical info"}
              </button>
              {showTech && onChangeTelemetryMs && (
                <div className="inline-flex rounded-md p-0.5 inset-surface text-[11px] font-mono">
                  {([1000, 500] as const).map((ms) => (
                    <button
                      key={ms}
                      type="button"
                      onClick={() => onChangeTelemetryMs(ms)}
                      className={`rounded px-1.5 py-0.5 ${telemetryMs === ms ? "btn-primary" : ""}`}
                      style={telemetryMs === ms ? undefined : { color: "var(--text-muted)" }}
                    >
                      {ms === 500 ? "0.5s" : "1s"}
                    </button>
                  ))}
                </div>
              )}
            </div>

            {showTech && sys && (
              <div className="grid grid-cols-2 gap-2 text-[11.5px] font-mono tabular-nums">
                <div className="rounded-lg px-2.5 py-2 inset-surface">
                  <div style={{ color: "var(--text-muted)" }}>CPU</div>
                  <div className="font-medium mt-0.5">{Number(sys.cpuPercent).toFixed(1)}%</div>
                </div>
                <div className="rounded-lg px-2.5 py-2 inset-surface">
                  <div style={{ color: "var(--text-muted)" }}>Memory</div>
                  <div className="font-medium mt-0.5">
                    {Number(sys.memoryUsedGb).toFixed(1)}/{Number(sys.memoryTotalGb).toFixed(1)} GB
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>
      )}

      {/* Bottom History Tables */}
      {workspaceFocus !== "cinema" && (
      <div className="grid lg:grid-cols-[1.45fr_1fr] gap-4">
        <div className="rounded-xl p-5 card-surface">
          <div className="flex items-center justify-between mb-3">
            <h2 className="type-section">Recent Runs</h2>
            <button
              onClick={() => onNavigate("jobs")}
              style={{ color: "var(--accent)" }}
              className="text-[12.5px] font-medium hover:underline"
            >
              View all
            </button>
          </div>
          {snapshot.jobs.length === 0 ? (
            <div className="py-8 text-center type-caption">No posting runs yet.</div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-[13px]">
                <thead>
                  <tr className="border-b text-[12px]" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                    <th className="py-2 pr-3 font-medium">Account</th>
                    <th className="py-2 pr-3 font-medium">Action</th>
                    <th className="py-2 pr-3 font-medium">Status</th>
                    <th className="py-2 pr-3 font-medium">Summary</th>
                    <th className="py-2 font-medium text-right">Posted</th>
                  </tr>
                </thead>
                <tbody>
                  {snapshot.jobs.slice(0, 6).map((job) => (
                    <tr key={job.id} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                      <td className="py-2.5 pr-3 font-medium">{job.account}</td>
                      <td className="py-2.5 pr-3 text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
                        {WORKFLOW_LABELS[job.jobType] || job.jobType}
                      </td>
                      <td className="py-2.5 pr-3 text-[12.5px]">{job.status}</td>
                      <td className="py-2.5 pr-3 max-w-[260px] truncate" style={{ color: "var(--text-secondary)" }}>
                        {job.message}
                      </td>
                      <td className="py-2.5 text-right font-mono tabular-nums">{job.published}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="rounded-xl p-5 card-surface">
          <div className="flex items-center justify-between mb-3">
            <h2 className="type-section">Recent Listings &amp; Drafts</h2>
            <span className="font-mono text-[12px] tabular-nums" style={{ color: "var(--text-muted)" }}>
              {drafts.length} saved
            </span>
          </div>
          {drafts.length === 0 ? (
            <div className="py-8 text-center type-caption">
              Your posted listings and saved drafts will appear here.
            </div>
          ) : (
            <div className="space-y-2 max-h-[250px] overflow-y-auto">
              {drafts.slice(0, 8).map((d) => (
                <div key={d.id} className="flex items-center justify-between gap-2 rounded-lg px-3 py-2 inset-surface text-[12.5px]">
                  <div className="min-w-0">
                    <div className="font-medium truncate flex items-center gap-1.5">
                      <span className="truncate">{d.productTitle}</span>
                      {d.draftUrl && (
                        <button
                          onClick={() => api.openExternalUrl(d.draftUrl!).catch(() => {})}
                          title="Open listing"
                          style={{ color: "var(--accent)" }}
                          className="shrink-0 hover:opacity-80"
                        >
                          <ExternalLink className="h-3.5 w-3.5" />
                        </button>
                      )}
                    </div>
                    {d.failureReason && (
                      <div className="text-[11.5px] truncate text-red-500">{d.failureReason}</div>
                    )}
                  </div>
                  <StatusPill
                    tone={
                      d.status === "published" || d.status === "draft_saved"
                        ? "success"
                        : d.status === "failed"
                          ? "danger"
                          : "warning"
                    }
                  >
                    {d.status === "draft_saved" ? "Draft" : d.status}
                  </StatusPill>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>
      )}
    </div>
  );
}
