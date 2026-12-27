import { Suspense, lazy, useCallback, useEffect, useRef, useState } from "react";
import { api, type CodeStudioProject } from "./ipc";
import type { AppSnapshot, AutomationState, DryRunReport, SystemTelemetry, WorkerFocusEvent } from "./types";
import { NAV_ITEMS, Sidebar, type NavId } from "./components/Sidebar";
import { TopBar } from "./components/TopBar";
import { CommandPalette } from "./components/CommandPalette";
import { DryRunModal, ShortcutsModal } from "./components/DryRunModal";
import { LegalConsentModal } from "./components/LegalConsentModal";
import { FirstLaunchIntro } from "./components/FirstLaunchIntro";
import { WelcomeBackIntro } from "./components/WelcomeBackIntro";
import { FirstBootAiSetup } from "./components/FirstBootAiSetup";
import { LEGAL_POLICY_VERSION } from "./data/policies";
import { AppToaster, toast } from "./components/ui/Toaster";
import { SkeletonCard } from "./components/ui/StatusAndSkeleton";
import { StudioAmbientBackdrop } from "./components/ui/StudioAmbientBackdrop";
import { NotificationCenter } from "./components/NotificationCenter";
import { ariaAudio } from "./lib/audioPlayer";
import { atelierSound } from "./lib/soundEngine";

const DeskPilotDrawer = lazy(() =>
  import("./components/DeskPilotDrawer").then((m) => ({ default: m.DeskPilotDrawer })),
);
const DeskPilotPanel = lazy(() =>
  import("./components/DeskPilotDrawer").then((m) => ({ default: m.DeskPilotPanel })),
);
const CreatorStudioPage = lazy(() =>
  import("./pages/CreatorStudioPage").then((m) => ({ default: m.CreatorStudioPage })),
);
const ActiveProductionsPage = lazy(() =>
  import("./pages/ActiveProductionsPage").then((m) => ({ default: m.ActiveProductionsPage })),
);
const VideoEditorPage = lazy(() =>
  import("./pages/VideoEditorPage").then((m) => ({ default: m.VideoEditorPage })),
);
const AiTeamPage = lazy(() =>
  import("./pages/AiTeamPage").then((m) => ({ default: m.AiTeamPage })),
);
const AssetLibraryPage = lazy(() =>
  import("./pages/AssetLibraryPage").then((m) => ({ default: m.AssetLibraryPage })),
);
const PricingPage = lazy(() =>
  import("./pages/PricingPage").then((m) => ({ default: m.PricingPage })),
);
const AuthGate = lazy(() => import("./pages/AuthGate").then((m) => ({ default: m.AuthGate })));
const DashboardPage = lazy(() =>
  import("./pages/DashboardPage").then((m) => ({ default: m.DashboardPage })),
);
const AccountsPage = lazy(() =>
  import("./pages/AccountsPage").then((m) => ({ default: m.AccountsPage })),
);
const ListingsPage = lazy(() =>
  import("./pages/ListingsPage").then((m) => ({ default: m.ListingsPage })),
);
const CampaignsPage = lazy(() =>
  import("./pages/CampaignsPage").then((m) => ({ default: m.CampaignsPage })),
);
const CommercialPage = lazy(() =>
  import("./pages/CommercialAndSmsPage").then((m) => ({ default: m.CommercialPage })),
);
const SmsPage = lazy(() =>
  import("./pages/CommercialAndSmsPage").then((m) => ({ default: m.SmsPage })),
);
const AiStudioPage = lazy(() =>
  import("./pages/AiStudioPage").then((m) => ({ default: m.AiStudioPage })),
);
const AiMcpHubPage = lazy(() =>
  import("./pages/AiMcpHubPage").then((m) => ({ default: m.AiMcpHubPage })),
);
const AutoClickerPage = lazy(() =>
  import("./pages/ToolsAndSystemPage").then((m) => ({ default: m.AutoClickerPage })),
);
const JobsPage = lazy(() =>
  import("./pages/ToolsAndSystemPage").then((m) => ({ default: m.JobsPage })),
);
const LogsPage = lazy(() =>
  import("./pages/ToolsAndSystemPage").then((m) => ({ default: m.LogsPage })),
);
const MaintenancePage = lazy(() =>
  import("./pages/ToolsAndSystemPage").then((m) => ({ default: m.MaintenancePage })),
);
const SettingsPage = lazy(() =>
  import("./pages/SettingsPage").then((m) => ({ default: m.SettingsPage })),
);
const PpcAndEngagementPage = lazy(() =>
  import("./pages/PpcAndAnalyticsPage").then((m) => ({ default: m.PpcAndEngagementPage })),
);
const AnalyticsAndInventoryPage = lazy(() =>
  import("./pages/PpcAndAnalyticsPage").then((m) => ({ default: m.AnalyticsAndInventoryPage })),
);
const SupportAndGuidePage = lazy(() =>
  import("./pages/PpcAndAnalyticsPage").then((m) => ({ default: m.SupportAndGuidePage })),
);

function syncThemeDom(isDark: boolean) {
  document.documentElement.classList.toggle("dark", isDark);
  document.documentElement.style.colorScheme = isDark ? "dark" : "light";
  try {
    localStorage.setItem("omni_theme", isDark ? "dark" : "light");
  } catch {
    // ignore
  }
}

function syncAppearanceDom(settings?: Record<string, unknown> | null) {
  if (!settings) return;
  const el = document.documentElement;
  const density = String(settings.ui_density || "comfortable");
  const fontScale = String(settings.ui_font_scale || "100");
  const reducedMotion = settings.reduced_motion === true;
  const reducedTrans = settings.reduced_transparency === true;
  el.dataset.density = density;
  el.dataset.fontScale = fontScale;
  el.dataset.reducedMotion = reducedMotion ? "true" : "false";
  el.dataset.reducedTransparency = reducedTrans ? "true" : "false";
}

export function App() {
  const [snapshot, setSnapshot] = useState<AppSnapshot | null>(null);
  const [liveAutomation, setLiveAutomation] = useState<AutomationState | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadErr, setLoadErr] = useState("");
  const [nav, setNav] = useState<NavId>("dashboard");
  const [collapsed, setCollapsed] = useState(false);
  const [dark, setDark] = useState(() => document.documentElement.classList.contains("dark"));
  const [paletteOpen, setPaletteOpen] = useState(false);
  const [notificationsOpen, setNotificationsOpen] = useState(false);
  const [unreadNotifications, setUnreadNotifications] = useState(0);
  const [quietMode, setQuietMode] = useState(false);
  const [deskpilotOpen, setDeskpilotOpen] = useState(false);
  const [legalViewerOpen, setLegalViewerOpen] = useState(false);
  const [introOpen, setIntroOpen] = useState(false);
  const [pendingStudioProject, setPendingStudioProject] = useState<CodeStudioProject | null>(null);

  const [introDismissed, setIntroDismissed] = useState(() => {
    try {
      return localStorage.getItem("md_intro_v24_seen") === "1";
    } catch {
      return false;
    }
  });
  const [welcomeBackDismissed, setWelcomeBackDismissed] = useState(() => {
    try {
      return sessionStorage.getItem("md_welcome_back_shown") === "1";
    } catch {
      return false;
    }
  });
  const [aiSetupDismissed, setAiSetupDismissed] = useState(() => {
    try {
      return localStorage.getItem("md_ai_setup_seen") === "1";
    } catch {
      return false;
    }
  });
  const [legalAcceptedLocal, setLegalAcceptedLocal] = useState(() => {
    try {
      return localStorage.getItem("md_legal_version") === LEGAL_POLICY_VERSION;
    } catch {
      return false;
    }
  });
  const [shortcutsOpen, setShortcutsOpen] = useState(false);
  const [dryRunReport, setDryRunReport] = useState<DryRunReport | null>(null);
  const [globalErr, setGlobalErr] = useState("");
  const [broadcast, setBroadcast] = useState<{
    title: string;
    message: string;
    level: string;
    downloadUrl?: string;
    targetVersion?: string;
    mandatory?: boolean;
  } | null>(null);

  const [selectedAccountIds, setSelectedAccountIds] = useState<string[]>([]);
  const [selectedGroup, setSelectedGroup] = useState("");
  const [selectedMode, setSelectedMode] = useState("thunder_fast_listings");
  const [telemetry, setTelemetry] = useState<SystemTelemetry | null>(null);
  const [telemetryHistory, setTelemetryHistory] = useState<number[]>([]);
  const [telemetryMs, setTelemetryMs] = useState<number>(1000);
  const [workerFocusMap, setWorkerFocusMap] = useState<Record<string, WorkerFocusEvent>>({});
  const wasRunningRef = useRef(false);

  const navigateTo = useCallback((nextNav: NavId) => {
    const doc = document as Document & {
      startViewTransition?: (cb: () => void) => void;
    };
    if (typeof doc.startViewTransition === "function") {
      doc.startViewTransition(() => setNav(nextNav));
    } else {
      setNav(nextNav);
    }
  }, []);

  const refresh = useCallback(async (forceAuth = false) => {
    setLoading(true);
    try {
      const snap = await api.getSnapshot(forceAuth);
      setSnapshot(snap);
      setLiveAutomation(snap.automation);
      setLoadErr("");
      atelierSound.syncFromSettings(snap.settings);
      syncAppearanceDom(snap.settings);
      setQuietMode(snap.settings?.sound_quiet_mode === true);
      setDark((prev) => {
        const themeVal = String(snap.settings?.theme || "").toLowerCase();
        if (themeVal === "light") return false;
        if (themeVal === "dark") return true;
        if (themeVal === "system") {
          return window.matchMedia?.("(prefers-color-scheme: dark)").matches ?? prev;
        }
        return prev;
      });
    } catch (err) {
      setLoadErr(String(err));
    } finally {
      setLoading(false);
    }
  }, []);

  const isUnlocked = Boolean(snapshot?.auth.signedIn && snapshot?.auth.licenseAllowed);

  const refreshUnreadNotifications = useCallback(async () => {
    try {
      const items = await api.atelierNotificationsList(100);
      const now = Date.now();
      const unread = items.filter(
        (n) => !n.isRead && (!n.snoozedUntil || new Date(n.snoozedUntil).getTime() <= now),
      ).length;
      setUnreadNotifications(unread);
    } catch {
      // ignore
    }
  }, []);

  useEffect(() => {
    api.appReady().catch(() => {});
    refresh(false);
  }, [refresh]);

  useEffect(() => {
    if (!isUnlocked) return;
    void refreshUnreadNotifications();
    const timer = window.setInterval(() => void refreshUnreadNotifications(), 15000);
    let unlistenProd: (() => void) | undefined;
    api
      .onProductionJobUpdated((job) => {
        void refreshUnreadNotifications();
        if (job.status === "completed") {
          atelierSound.play("production_complete");
        } else if (job.status === "failed") {
          atelierSound.play("error");
        }
      })
      .then((fn) => {
        unlistenProd = fn;
      })
      .catch(() => {});
    return () => {
      window.clearInterval(timer);
      if (unlistenProd) unlistenProd();
    };
  }, [isUnlocked, refreshUnreadNotifications]);

  useEffect(() => {
    if (!isUnlocked) {
      setBroadcast(null);
      return;
    }
    let active = true;
    api
      .getBroadcastNotice()
      .then((notice) => {
        if (active) setBroadcast(notice);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, [isUnlocked]);

  // Listen for Windows `--autostart` greeting & Background Auto-Inbox events
  useEffect(() => {
    if (!isUnlocked) return;
    let active = true;
    let unlistenBoot: (() => void) | undefined;
    let unlistenInbox: (() => void) | undefined;

    api
      .onAriaAutostartReady(async () => {
        if (!active) return;
        if (snapshot?.settings?.sound_voice_greeting === false || snapshot?.settings?.sound_quiet_mode === true) return;
        const g = await api.ariaGetGreeting().catch(() => null);
        if (g) {
          ariaAudio.speakAria(g.spokenText, g.voicePreset).catch(() => {});
        }
      })
      .then((fn) => {
        if (active) unlistenBoot = fn;
        else fn();
      })
      .catch(() => {});

    api
      .onAutoInboxUpdate((payload) => {
        if (!active) return;
        toast.success(`Aria Auto-Inbox replied cleanly to ${payload.replied} buyer message(s).`);
      })
      .then((fn) => {
        if (active) unlistenInbox = fn;
        else fn();
      })
      .catch(() => {});

    return () => {
      active = false;
      if (unlistenBoot) unlistenBoot();
      if (unlistenInbox) unlistenInbox();
    };
  }, [isUnlocked]);

  useEffect(() => {
    syncThemeDom(dark);
  }, [dark]);

  useEffect(() => {
    let active = true;
    let unlisten: (() => void) | undefined;
    api
      .onAutomationState((next) => {
        if (!active) return;
        setLiveAutomation(next);
        if (wasRunningRef.current && !next.running) {
          if (next.status === "completed") {
            toast.success(next.action || "Automation run finished.");
          } else if (next.status === "failed") {
            toast.error(next.action || "Automation run failed.");
          } else if (next.status === "cancelled") {
            toast.info(next.action || "Automation stopped.");
          }
          refresh(false);
        }
        wasRunningRef.current = next.running;
      })
      .then((fn) => {
        if (active) unlisten = fn;
        else fn();
      })
      .catch(() => {});
    return () => {
      active = false;
      if (unlisten) unlisten();
    };
  }, [refresh]);

  useEffect(() => {
    if (!isUnlocked) return;
    let active = true;
    let unlistenTel: (() => void) | undefined;
    let unlistenFocus: (() => void) | undefined;
    api
      .getSystemTelemetry()
      .then((s) => {
        if (!active) return;
        setTelemetry(s);
        setTelemetryHistory((prev) => [...prev.slice(-29), Number(s.cpuPercent) || 0]);
      })
      .catch(() => {});
    api
      .onSystemTelemetry((s) => {
        if (!active) return;
        setTelemetry(s);
        setTelemetryHistory((prev) => [...prev.slice(-29), Number(s.cpuPercent) || 0]);
      })
      .then((fn) => {
        if (active) unlistenTel = fn;
        else fn();
      })
      .catch(() => {});
    api
      .onWorkerFocus((ev) => {
        if (!active) return;
        setWorkerFocusMap((prev) => ({ ...prev, [ev.accountId]: ev }));
      })
      .then((fn) => {
        if (active) unlistenFocus = fn;
        else fn();
      })
      .catch(() => {});
    return () => {
      active = false;
      if (unlistenTel) unlistenTel();
      if (unlistenFocus) unlistenFocus();
    };
  }, [isUnlocked]);

  const handleChangeTelemetryMs = useCallback((ms: number) => {
    setTelemetryMs(ms);
    api.setTelemetryIntervalMs(ms).catch(() => {});
  }, []);

  const toggleTheme = useCallback(() => {
    setDark((prev) => {
      const next = !prev;
      syncThemeDom(next);
      api.saveSettings({ theme: next ? "dark" : "light" }).catch(() => {});
      return next;
    });
  }, []);

  const triggerDryRun = useCallback(async () => {
    if (!snapshot || !snapshot.auth.signedIn || !snapshot.auth.licenseAllowed) return;
    setGlobalErr("");
    try {
      const accIds =
        selectedAccountIds.length > 0
          ? selectedAccountIds
          : snapshot.accounts.slice(0, 1).map((a) => a.id);
      const grp = selectedGroup || snapshot.listingGroups[0]?.name || "";
      const rep = await api.validateAutomation({
        accountIds: accIds,
        listingGroup: grp,
        automationKey: selectedMode,
      });
      setDryRunReport(rep);
    } catch (err) {
      const msg = String(err);
      setGlobalErr(msg);
      toast.error(msg);
    }
  }, [snapshot, selectedAccountIds, selectedGroup, selectedMode]);

  const toggleQuietMode = useCallback(() => {
    setQuietMode((prev) => {
      const next = !prev;
      atelierSound.setPrefs({ quietMode: next });
      api.saveSettings({ sound_quiet_mode: next }).catch(() => {});
      if (!next) atelierSound.play("toggle_on");
      return next;
    });
  }, []);

  const legalAcceptedFromDb =
    String(snapshot?.settings?.legal_accepted_version || "") === LEGAL_POLICY_VERSION;
  const needsLegalConsent = Boolean(snapshot) && !legalAcceptedLocal && !legalAcceptedFromDb;
  const introSeenKey = "md_intro_v24_seen";
  const shouldAutoShowIntro = isUnlocked && !needsLegalConsent && !introDismissed;
  const shouldShowWelcomeBack =
    isUnlocked &&
    !needsLegalConsent &&
    introDismissed &&
    !introOpen &&
    !welcomeBackDismissed &&
    snapshot?.settings?.welcome_back_enabled !== false;
  const aiSetupDoneFromDb = snapshot?.settings?.ai_setup_completed === true;
  const shouldShowFirstBootAi =
    isUnlocked &&
    !needsLegalConsent &&
    !shouldAutoShowIntro &&
    !shouldShowWelcomeBack &&
    !introOpen &&
    !aiSetupDismissed &&
    !aiSetupDoneFromDb;

  // Centralized Single-Modal Startup Coordinator: strictly ONE blocking modal may appear at a time.
  const activeBlockingModal: "legal" | "intro" | "welcome" | "ai_setup" | "legal_view" | null = needsLegalConsent
    ? "legal"
    : introOpen || shouldAutoShowIntro
      ? "intro"
      : shouldShowWelcomeBack
        ? "welcome"
        : shouldShowFirstBootAi
          ? "ai_setup"
          : legalViewerOpen
            ? "legal_view"
            : null;
  const anyOverlayOpen =
    activeBlockingModal !== null || paletteOpen || shortcutsOpen || dryRunReport !== null || notificationsOpen;

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.ctrlKey && e.shiftKey && e.key.toLowerCase() === "t") {
        e.preventDefault();
        toggleTheme();
        return;
      }
      if (!isUnlocked || activeBlockingModal !== null) return;

      if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === "k") {
        e.preventDefault();
        setPaletteOpen((v) => !v);
        return;
      }
      if (anyOverlayOpen) return;

      if (e.ctrlKey && e.shiftKey && e.code === "Space") {
        e.preventDefault();
        setDeskpilotOpen((v) => !v);
      } else if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === "b") {
        e.preventDefault();
        setCollapsed((v) => !v);
      } else if (e.ctrlKey && !e.shiftKey && e.key.toLowerCase() === "d") {
        e.preventDefault();
        triggerDryRun();
      } else if (e.key === "F2" && !e.ctrlKey && !e.altKey && !e.metaKey) {
        e.preventDefault();
        if (!snapshot) return;
        const accIds =
          selectedAccountIds.length > 0
            ? selectedAccountIds
            : snapshot.accounts.slice(0, 1).map((a) => a.id);
        if (accIds.length === 0) {
          toast.warning("Add or select an account before triggering F2 Instant Renew.");
          return;
        }
        toast.info("F2 Instant Renew triggered...");
        api
          .startAutomation({
            accountIds: accIds,
            listingGroup: selectedGroup || snapshot.listingGroups[0]?.name || "",
            automationKey: "renew",
            headless: false,
            dryRun: false,
          })
          .catch((err) => toast.error(String(err)));
      } else if (e.shiftKey && e.key === "?") {
        const tag = (e.target as HTMLElement | null)?.tagName;
        if (tag !== "INPUT" && tag !== "TEXTAREA" && tag !== "SELECT") {
          e.preventDefault();
          setShortcutsOpen((v) => !v);
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [isUnlocked, activeBlockingModal, anyOverlayOpen, toggleTheme, triggerDryRun, snapshot, selectedAccountIds, selectedGroup]);

  if (!snapshot) {
    return (
      <>
        <AppToaster dark={dark} />
        <div className="flex h-screen w-screen items-center justify-center p-6">
          <div className="text-center space-y-3">
            <img src="/brand/marketdesk-icon.webp" alt="MarketDesk" className="h-11 w-11 mx-auto rounded-lg" />
            <div className="text-[13.5px] font-medium">
              {loadErr ? `Backend error: ${loadErr}` : "Starting MarketDesk..."}
            </div>
            {loadErr && (
              <button onClick={() => refresh(false)} className="rounded-lg px-4 py-2 text-[12px] btn-primary">
                Retry
              </button>
            )}
          </div>
        </div>
      </>
    );
  }

  if (!isUnlocked) {
    return (
      <>
        <AppToaster dark={dark} />
        <LegalConsentModal
          open={needsLegalConsent}
          initialTelemetry={snapshot.settings?.telemetry_opted_in !== false}
          onAccepted={() => {
            try {
              localStorage.setItem("md_legal_version", LEGAL_POLICY_VERSION);
            } catch {
              // ignore
            }
            setLegalAcceptedLocal(true);
            refresh(false);
          }}
        />
        <Suspense
          fallback={
            <div className="flex h-screen w-screen items-center justify-center p-6">
              <div className="w-full max-w-[440px]">
                <SkeletonCard rows={4} />
              </div>
            </div>
          }
        >
          <AuthGate
            auth={snapshot.auth}
            onAuthUpdated={(auth) => {
              setSnapshot((prev) => (prev ? { ...prev, auth } : prev));
              refresh(false);
            }}
          />
        </Suspense>
      </>
    );
  }

  const automation = liveAutomation ?? snapshot.automation;
  const liveSnapshot = automation === snapshot.automation ? snapshot : { ...snapshot, automation };
  const activeTitle = NAV_ITEMS.find((i) => i.id === nav)?.label || "MarketDesk";
  const isFullBleed = nav === "deskpilot" || nav === "creator-studio";
  const userFriendlyName =
    snapshot.auth.user?.displayName || snapshot.auth.user?.email?.split("@")[0] || "Seller";

  const openProjectInStudio = (proj: CodeStudioProject) => {
    setPendingStudioProject(proj);
    navigateTo("creator-studio");
  };

  return (
    <div className="relative flex h-screen w-screen overflow-hidden">
      <StudioAmbientBackdrop />
      <AppToaster dark={dark} />
      <div className="relative z-10 flex h-full shrink-0">
        <Sidebar
          active={nav}
          collapsed={collapsed}
          onSelect={navigateTo}
          onToggleCollapse={() => setCollapsed((v) => !v)}
          running={automation.running}
        />
      </div>

      <div className="relative z-10 flex flex-1 flex-col min-w-0 overflow-hidden">
        <TopBar
          title={activeTitle}
          dark={dark}
          loading={loading}
          hideAskAria={nav === "deskpilot"}
          unreadNotifications={unreadNotifications}
          quietMode={quietMode}
          automation={automation}
          telemetry={telemetry}
          user={snapshot.auth.user}
          onToggleTheme={toggleTheme}
          onToggleQuietMode={toggleQuietMode}
          onOpenNotifications={() => {
            atelierSound.play("click");
            setNotificationsOpen((v) => !v);
          }}
          onOpenPalette={() => setPaletteOpen(true)}
          onOpenDeskPilot={() => setDeskpilotOpen(true)}
          onOpenPricing={() => navigateTo("pricing")}
          onOpenShortcuts={() => setShortcutsOpen(true)}
          onRefresh={() => refresh(false)}
          onSignOut={async () => {
            await api.signOut();
            await refresh(false);
          }}
        />
        <div className="studio-horizon-beam" aria-hidden="true" />

        <main
          className={
            isFullBleed
              ? "flex-1 overflow-hidden flex flex-col p-0 min-h-0"
              : "flex-1 overflow-y-auto p-6"
          }
        >
          {!isFullBleed && broadcast && (
            <div className="mb-4 rounded-xl px-4 py-2.5 text-[12.5px] card-surface flex items-center justify-between gap-3">
              <div className="min-w-0">
                <span className="font-semibold">{broadcast.title}: </span>
                <span style={{ color: "var(--text-secondary)" }}>{broadcast.message}</span>
              </div>
              <div className="flex items-center gap-3 shrink-0">
                {broadcast.downloadUrl && (
                  <button
                    onClick={() => api.openExternalUrl(broadcast.downloadUrl!).catch(() => {})}
                    className="text-[11.5px] font-medium hover:underline"
                    style={{ color: "var(--accent)" }}
                  >
                    Open Update{broadcast.targetVersion ? ` (v${broadcast.targetVersion})` : ""}
                  </button>
                )}
                {broadcast.mandatory ? (
                  <span className="text-[11px] font-semibold text-amber-500">Required update</span>
                ) : (
                  <button onClick={() => setBroadcast(null)} className="text-[11.5px] underline">
                    Dismiss
                  </button>
                )}
              </div>
            </div>
          )}
          {!isFullBleed && globalErr && (
            <div
              key={globalErr}
              className="mb-4 rounded-xl px-4 py-2.5 text-[12.5px] bg-red-500/10 border border-red-500/30 text-red-500 flex items-center justify-between craft-shake"
            >
              <span>{globalErr}</span>
              <button onClick={() => setGlobalErr("")} className="text-[11.5px] underline">
                Dismiss
              </button>
            </div>
          )}

          <div
            key={nav}
            className={isFullBleed ? "flex-1 min-h-0 h-full w-full flex flex-col" : "craft-view-enter"}
          >
            <Suspense
              fallback={
                <div className="space-y-4 max-w-[1440px] p-6">
                  <SkeletonCard rows={4} />
                  <SkeletonCard rows={3} />
                </div>
              }
            >
              {nav === "dashboard" && (
                <DashboardPage
                  snapshot={liveSnapshot}
                  telemetry={telemetry}
                  telemetryHistory={telemetryHistory}
                  telemetryMs={telemetryMs}
                  onChangeTelemetryMs={handleChangeTelemetryMs}
                  workerFocus={Object.values(workerFocusMap)}
                  selectedAccountIds={selectedAccountIds}
                  selectedGroup={selectedGroup}
                  selectedMode={selectedMode}
                  onChangeAccountIds={setSelectedAccountIds}
                  onChangeGroup={setSelectedGroup}
                  onChangeMode={setSelectedMode}
                  onDryRun={triggerDryRun}
                  onNavigate={navigateTo}
                  onOpenDeskPilot={() => setDeskpilotOpen(true)}
                />
              )}
              {nav === "deskpilot" && (
                <DeskPilotPanel
                  embedded
                  userName={userFriendlyName}
                  onLaunched={() => navigateTo("dashboard")}
                  onOpenInCreatorStudio={openProjectInStudio}
                />
              )}
              {nav === "creator-studio" && (
                <CreatorStudioPage
                  listingGroups={snapshot.listingGroups}
                  initialProject={pendingStudioProject}
                />
              )}
              {nav === "productions" && (
                <ActiveProductionsPage
                  onOpenEditor={() => {
                    navigateTo("video_editor");
                  }}
                />
              )}
              {nav === "video_editor" && <VideoEditorPage />}
              {nav === "ai_team" && <AiTeamPage />}
              {nav === "library" && <AssetLibraryPage />}
              {nav === "pricing" && <PricingPage auth={snapshot.auth} />}
              {nav === "accounts" && (
                <AccountsPage
                  accounts={snapshot.accounts}
                  groups={snapshot.accountGroups}
                  onRefresh={() => refresh(false)}
                />
              )}
              {nav === "listings" && (
                <ListingsPage
                  groups={snapshot.listingGroups}
                  accounts={snapshot.accounts}
                  onRefresh={() => refresh(false)}
                />
              )}
              {nav === "campaigns" && (
                <CampaignsPage
                  campaigns={snapshot.campaigns}
                  schedules={snapshot.schedules}
                  accounts={snapshot.accounts}
                  groups={snapshot.listingGroups}
                  onRefresh={() => refresh(false)}
                  onRunCampaign={async (c) => {
                    setGlobalErr("");
                    try {
                      await api.startAutomation({
                        accountIds: c.accountIds,
                        listingGroup: c.groupName,
                        automationKey: c.mode,
                        headless: false,
                        dryRun: false,
                      });
                      navigateTo("dashboard");
                    } catch (err) {
                      const msg = String(err);
                      setGlobalErr(msg);
                      toast.error(msg);
                    }
                  }}
                />
              )}
              {nav === "commercial" && <CommercialPage accounts={snapshot.accounts} onRefresh={() => refresh(false)} />}
              {nav === "ppc" && <PpcAndEngagementPage accounts={snapshot.accounts} onRefresh={() => refresh(false)} />}
              {nav === "sms" && <SmsPage />}
              {nav === "ai-hub" && (
                <AiMcpHubPage settings={snapshot.settings} onSaved={() => void refresh(false)} />
              )}
              {nav === "ai-tools" && <AiStudioPage onRefresh={() => refresh(false)} />}
              {nav === "autoclicker" && <AutoClickerPage />}
              {nav === "analytics" && <AnalyticsAndInventoryPage listingGroups={snapshot.listingGroups} />}
              {nav === "jobs" && <JobsPage jobs={snapshot.jobs} />}
              {nav === "logs" && <LogsPage />}
              {nav === "maintenance" && <MaintenancePage onRefresh={() => refresh(false)} />}
              {nav === "support" && (
                <SupportAndGuidePage
                  userDisplayName={snapshot.auth.user?.displayName || snapshot.auth.user?.email || "Customer"}
                  onReplayIntro={() => setIntroOpen(true)}
                  onOpenPolicies={() => setLegalViewerOpen(true)}
                />
              )}
              {nav === "settings" && (
                <SettingsPage
                  settings={snapshot.settings}
                  dark={dark}
                  onToggleTheme={toggleTheme}
                  onSaved={() => refresh(false)}
                />
              )}
            </Suspense>
          </div>
        </main>
      </div>

      <NotificationCenter
        open={notificationsOpen}
        onClose={() => setNotificationsOpen(false)}
        onNavigate={(route) => {
          setNotificationsOpen(false);
          navigateTo(route);
        }}
        onUnreadCountChange={setUnreadNotifications}
      />
      <CommandPalette
        open={paletteOpen}
        accounts={snapshot.accounts}
        listingGroups={snapshot.listingGroups}
        onClose={() => setPaletteOpen(false)}
        onNavigate={navigateTo}
        onToggleTheme={toggleTheme}
        onRunDryRun={triggerDryRun}
      />
      <ShortcutsModal open={shortcutsOpen} onClose={() => setShortcutsOpen(false)} />
      <LegalConsentModal
        open={activeBlockingModal === "legal" || activeBlockingModal === "legal_view"}
        readOnly={activeBlockingModal === "legal_view"}
        initialTelemetry={snapshot.settings?.telemetry_opted_in !== false}
        onClose={() => setLegalViewerOpen(false)}
        onAccepted={() => {
          try {
            localStorage.setItem("md_legal_version", LEGAL_POLICY_VERSION);
          } catch {
            // ignore
          }
          setLegalAcceptedLocal(true);
          refresh(false);
        }}
      />
      <FirstLaunchIntro
        open={activeBlockingModal === "intro"}
        userName={userFriendlyName}
        onComplete={() => {
          try {
            localStorage.setItem(introSeenKey, "1");
          } catch {
            // ignore
          }
          setIntroDismissed(true);
          setIntroOpen(false);
        }}
      />
      <WelcomeBackIntro
        open={activeBlockingModal === "welcome"}
        userName={userFriendlyName}
        onDismiss={() => {
          try {
            sessionStorage.setItem("md_welcome_back_shown", "1");
          } catch {
            // ignore
          }
          setWelcomeBackDismissed(true);
        }}
      />
      <FirstBootAiSetup
        open={activeBlockingModal === "ai_setup"}
        onComplete={() => {
          setAiSetupDismissed(true);
          refresh(false);
        }}
        onSkipOffline={() => {
          setAiSetupDismissed(true);
        }}
      />
      <Suspense fallback={null}>
        <DeskPilotDrawer
          open={deskpilotOpen}
          userName={userFriendlyName}
          onClose={() => setDeskpilotOpen(false)}
          onLaunched={() => {
            setDeskpilotOpen(false);
            navigateTo("dashboard");
          }}
          onOpenInCreatorStudio={openProjectInStudio}
        />
      </Suspense>
      <DryRunModal
        report={dryRunReport}
        onClose={() => setDryRunReport(null)}
        onStartLive={() => {
          setGlobalErr("");
          api
            .startAutomation({
              accountIds:
                selectedAccountIds.length > 0
                  ? selectedAccountIds
                  : snapshot.accounts.slice(0, 1).map((a) => a.id),
              listingGroup: selectedGroup || snapshot.listingGroups[0]?.name || "",
              automationKey: selectedMode,
              dryRun: false,
            })
            .catch((err) => {
              const msg = String(err);
              setGlobalErr(msg);
              toast.error(msg);
            });
        }}
      />
    </div>
  );
}
