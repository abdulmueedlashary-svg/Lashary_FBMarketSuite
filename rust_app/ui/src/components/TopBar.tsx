import { useEffect, useRef, useState } from "react";
import { Bell, Command, Crown, Info, Keyboard, LogOut, Moon, RefreshCw, Sun, Volume2, VolumeX } from "lucide-react";
import type { AutomationState, SystemTelemetry, UserProfileDto } from "../types";

export function TopBar({
  title,
  dark,
  loading,
  automation,
  telemetry,
  user,
  hideAskAria = false,
  unreadNotifications = 0,
  quietMode = false,
  onToggleTheme,
  onToggleQuietMode,
  onOpenNotifications,
  onOpenPalette,
  onOpenDeskPilot,
  onOpenPricing,
  onOpenShortcuts,
  onRefresh,
  onSignOut,
}: {
  title: string;
  dark: boolean;
  loading: boolean;
  automation: AutomationState;
  telemetry?: SystemTelemetry | null;
  user: UserProfileDto | null;
  hideAskAria?: boolean;
  unreadNotifications?: number;
  quietMode?: boolean;
  onToggleTheme: () => void;
  onToggleQuietMode?: () => void;
  onOpenNotifications?: () => void;
  onOpenPalette: () => void;
  onOpenDeskPilot?: () => void;
  onOpenPricing?: () => void;
  onOpenShortcuts: () => void;
  onRefresh: () => void;
  onSignOut: () => void;
}) {
  const [showTechPop, setShowTechPop] = useState(false);
  const techPopRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!showTechPop) return;
    const onPointerDown = (e: MouseEvent) => {
      if (techPopRef.current && !techPopRef.current.contains(e.target as Node)) {
        setShowTechPop(false);
      }
    };
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") setShowTechPop(false);
    };
    window.addEventListener("mousedown", onPointerDown);
    window.addEventListener("keydown", onKeyDown);
    return () => {
      window.removeEventListener("mousedown", onPointerDown);
      window.removeEventListener("keydown", onKeyDown);
    };
  }, [showTechPop]);

  return (
    <header className="topbar-surface relative flex h-14 shrink-0 items-center justify-between px-6 select-none z-20">
      <div className="flex items-center gap-3 min-w-0">
        <h1 className="font-display text-[15.5px] font-semibold tracking-tight truncate">{title}</h1>

        {/* Clean Aria Summon & Live Worker Status Pill (hidden when already in Aria Assistant!) */}
        {(!hideAskAria || automation.running) && (
          <button
            type="button"
            onClick={onOpenDeskPilot}
            title="Ask Aria (Ctrl+Shift+Space)"
            className="inline-flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[12px] inset-surface"
          >
            <img
              src="/brand/assistant-icon.webp"
              alt=""
              className="h-4 w-4 object-contain shrink-0"
              draggable={false}
            />
            <span className="font-medium truncate max-w-[180px]" style={{ color: "var(--text)" }}>
              {automation.running
                ? `Running ${automation.current}/${automation.total}`
                : "Ask Aria"}
            </span>
            <kbd className="kbd-cap hidden lg:inline-flex">Ctrl+Shift+Space</kbd>
          </button>
        )}
      </div>

      <div className="flex items-center gap-1.5">
        <button
          onClick={onOpenPalette}
          className="hidden sm:inline-flex items-center gap-2 rounded-lg px-2.5 py-1.5 text-[12.5px] inset-surface"
          style={{ color: "var(--text-secondary)" }}
        >
          <Command className="h-3.5 w-3.5" strokeWidth={1.55} />
          <span>Search</span>
          <kbd className="kbd-cap">Ctrl+K</kbd>
        </button>

        {onOpenNotifications && (
          <button
            type="button"
            onClick={onOpenNotifications}
            title="Notifications"
            aria-label={`Notifications${unreadNotifications > 0 ? `, ${unreadNotifications} unread` : ""}`}
            className="relative rounded-lg p-2 inset-surface"
            style={{ color: unreadNotifications > 0 ? "var(--accent)" : "var(--text-secondary)" }}
          >
            <Bell className="h-3.5 w-3.5" strokeWidth={1.55} />
            {unreadNotifications > 0 && (
              <span
                className="absolute -top-1 -right-1 min-w-[16px] h-4 px-1 rounded-full text-[9.5px] font-bold flex items-center justify-center text-white"
                style={{ backgroundColor: "var(--accent)" }}
              >
                {unreadNotifications > 99 ? "99+" : unreadNotifications}
              </span>
            )}
          </button>
        )}

        {onToggleQuietMode && (
          <button
            type="button"
            onClick={onToggleQuietMode}
            title={quietMode ? "Quiet mode active (click to enable sounds)" : "Sound active (click for Quiet mode)"}
            aria-pressed={quietMode}
            className="rounded-lg p-2 inset-surface"
            style={{ color: quietMode ? "var(--text-muted)" : "var(--text-secondary)" }}
          >
            {quietMode ? <VolumeX className="h-3.5 w-3.5" strokeWidth={1.55} /> : <Volume2 className="h-3.5 w-3.5" strokeWidth={1.55} />}
          </button>
        )}

        {/* Quiet Technical Info popover (hidden by default) */}
        {telemetry && (
          <div className="relative" ref={techPopRef}>
            <button
              type="button"
              onClick={() => setShowTechPop((v) => !v)}
              aria-expanded={showTechPop}
              aria-haspopup="dialog"
              title="Technical info"
              className="rounded-lg p-2 inset-surface"
              style={{ color: showTechPop ? "var(--accent)" : "var(--text-muted)" }}
            >
              <Info className="h-3.5 w-3.5" strokeWidth={1.55} />
            </button>
            {showTechPop && (
              <div
                role="dialog"
                aria-label="Technical info"
                className="absolute right-0 mt-2 w-60 rounded-xl p-3.5 atelier-glass z-50 space-y-1.5 text-[12px]"
              >
                <div className="font-medium" style={{ color: "var(--text)" }}>
                  Technical info
                </div>
                <div className="flex justify-between font-mono text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                  <span>CPU load</span>
                  <span>{Number(telemetry.cpuPercent).toFixed(1)}%</span>
                </div>
                <div className="flex justify-between font-mono text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                  <span>Memory</span>
                  <span>
                    {Number(telemetry.memoryUsedGb).toFixed(1)} / {Number(telemetry.memoryTotalGb).toFixed(1)} GB
                  </span>
                </div>
                <div className="flex justify-between font-mono text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                  <span>Active browsers</span>
                  <span>{telemetry.activeBrowserCount}</span>
                </div>
                <div className="flex justify-between font-mono text-[11.5px]" style={{ color: "var(--text-secondary)" }}>
                  <span>Version</span>
                  <span>v2.7.0 Atelier</span>
                </div>
              </div>
            )}
          </div>
        )}

        <button
          onClick={onOpenShortcuts}
          title="Keyboard shortcuts"
          className="rounded-lg p-2 inset-surface"
          style={{ color: "var(--text-secondary)" }}
        >
          <Keyboard className="h-3.5 w-3.5" strokeWidth={1.55} />
        </button>

        <button
          onClick={onToggleTheme}
          title="Switch theme (Ctrl+Shift+T)"
          className="rounded-lg p-2 inset-surface"
          style={{ color: "var(--text-secondary)" }}
        >
          {dark ? <Sun className="h-3.5 w-3.5" strokeWidth={1.55} /> : <Moon className="h-3.5 w-3.5" strokeWidth={1.55} />}
        </button>

        <button
          onClick={onRefresh}
          title="Refresh"
          className="rounded-lg p-2 inset-surface"
          style={{ color: "var(--text-secondary)" }}
        >
          <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} strokeWidth={1.55} />
        </button>

        {user && (
          <div className="flex items-center gap-2 pl-2.5 ml-1 border-l" style={{ borderColor: "var(--border)" }}>
            <button
              type="button"
              onClick={onOpenPricing}
              title="View plans & upgrade"
              className="hidden md:flex items-center gap-1.5 rounded-lg px-2.5 py-1 inset-surface hover:border-[var(--accent-border)] text-left"
            >
              <Crown className="h-3.5 w-3.5 shrink-0" style={{ color: "var(--accent)" }} />
              <div className="leading-tight">
                <div className="text-[12px] font-medium truncate max-w-[130px]">
                  {user.displayName || user.email}
                </div>
                <div className="text-[10.5px] font-medium" style={{ color: "var(--accent)" }}>
                  {user.planName || "Go"} · Plans
                </div>
              </div>
            </button>
            <button
              onClick={onSignOut}
              title="Sign out"
              className="rounded-lg p-2 inset-surface hover:border-red-500/40 hover:text-red-500"
              style={{ color: "var(--text-secondary)" }}
            >
              <LogOut className="h-3.5 w-3.5" strokeWidth={1.55} />
            </button>
          </div>
        )}
      </div>
    </header>
  );
}
