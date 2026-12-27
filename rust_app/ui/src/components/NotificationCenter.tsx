import { useEffect, useMemo, useState } from "react";
import {
  Bell,
  BellOff,
  CheckCheck,
  Clock,
  ExternalLink,
  Search,
  Trash2,
  Volume2,
  VolumeX,
  X,
} from "lucide-react";
import { api, type NotificationRecord } from "../ipc";
import { atelierSound } from "../lib/soundEngine";
import type { NavId } from "./Sidebar";

interface NotificationCenterProps {
  open: boolean;
  onClose: () => void;
  onNavigate: (nav: NavId) => void;
  onUnreadCountChange?: (count: number) => void;
}

const CATEGORIES = [
  { id: "all", label: "All" },
  { id: "rendering", label: "Cinema & Render" },
  { id: "video_editor", label: "Video Editor" },
  { id: "aria", label: "Aria" },
  { id: "marketplace", label: "Commerce" },
  { id: "security", label: "Security" },
  { id: "system", label: "System" },
];

const ROUTE_MAP: Record<string, NavId> = {
  home: "dashboard",
  dashboard: "dashboard",
  aria: "deskpilot",
  deskpilot: "deskpilot",
  studio: "creator-studio",
  active_productions: "productions",
  productions: "productions",
  video_editor: "video_editor",
  audio_studio: "video_editor",
  library: "library",
  ai_team: "ai_team",
  listings: "listings",
  accounts: "accounts",
  settings: "settings",
};

export function NotificationCenter({
  open,
  onClose,
  onNavigate,
  onUnreadCountChange,
}: NotificationCenterProps) {
  const [items, setItems] = useState<NotificationRecord[]>([]);
  const [category, setCategory] = useState("all");
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [soundPrefs, setSoundPrefs] = useState(() => atelierSound.getPrefs());

  const load = async () => {
    setLoading(true);
    try {
      const list = await api.atelierNotificationsList(150);
      setItems(list);
      const unread = list.filter((n) => !n.isRead && !n.dismissed).length;
      onUnreadCountChange?.(unread);
    } catch {
      // ignore on pre-auth
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
    const timer = window.setInterval(load, 15_000);
    return () => window.clearInterval(timer);
  }, []);

  useEffect(() => {
    if (open) {
      load();
      setSoundPrefs(atelierSound.getPrefs());
    }
  }, [open]);

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    const nowIso = new Date().toISOString();
    return items.filter((n) => {
      if (n.snoozedUntil && n.snoozedUntil > nowIso) return false;
      if (category !== "all" && n.category !== category) return false;
      if (q && !`${n.title} ${n.body} ${n.category}`.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [items, category, query]);

  if (!open) return null;

  const toggleDnd = async () => {
    const next = atelierSound.setPrefs({ dndEnabled: !soundPrefs.dndEnabled });
    setSoundPrefs(next);
    await api.saveSettings({ dnd_enabled: next.dndEnabled, atelier_sound_prefs: next }).catch(() => {});
    atelierSound.play(next.dndEnabled ? "toggle_off" : "toggle_on");
  };

  const toggleQuiet = async () => {
    const next = atelierSound.setPrefs({ quietMode: !soundPrefs.quietMode });
    setSoundPrefs(next);
    await api.saveSettings({ quiet_mode: next.quietMode, atelier_sound_prefs: next }).catch(() => {});
  };

  const handleMarkAll = async () => {
    await api.atelierNotificationsMarkAllRead().catch(() => {});
    atelierSound.play("accepted");
    load();
  };

  const handleDismiss = async (id: string) => {
    await api.atelierNotificationDismiss(id).catch(() => {});
    load();
  };

  const handleSnooze = async (id: string, mins: number) => {
    await api.atelierNotificationSnooze(id, mins).catch(() => {});
    atelierSound.play("click");
    load();
  };

  const handleAction = async (n: NotificationRecord) => {
    await api.atelierNotificationMarkRead(n.id, true).catch(() => {});
    const target = ROUTE_MAP[n.actionRoute] || "dashboard";
    onNavigate(target);
    onClose();
  };

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/25 craft-backdrop-enter"
      role="dialog"
      aria-modal="true"
      aria-label="Notification Center"
      onClick={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <aside className="atelier-glass m-3 flex w-full max-w-[420px] flex-col rounded-2xl overflow-hidden animate-[modalSpringIn_200ms_var(--ease-emil)_both]">
        <div
          className="flex items-center justify-between px-4 py-3 border-b"
          style={{ borderColor: "var(--border)" }}
        >
          <div className="flex items-center gap-2">
            <Bell className="h-4 w-4" style={{ color: "var(--accent)" }} strokeWidth={1.75} />
            <h2 className="text-[14px] font-semibold" style={{ color: "var(--text)" }}>
              Notifications
            </h2>
          </div>
          <div className="flex items-center gap-1">
            <button
              type="button"
              onClick={toggleDnd}
              className="rounded-lg p-1.5 text-[11px] flex items-center gap-1 border"
              style={{
                borderColor: soundPrefs.dndEnabled ? "var(--accent-border)" : "var(--border)",
                backgroundColor: soundPrefs.dndEnabled ? "var(--accent-soft)" : "transparent",
                color: soundPrefs.dndEnabled ? "var(--accent)" : "var(--text-secondary)",
              }}
              title="Toggle Do Not Disturb"
              aria-label="Toggle Do Not Disturb"
            >
              {soundPrefs.dndEnabled ? <BellOff className="h-3.5 w-3.5" /> : <Bell className="h-3.5 w-3.5" />}
              <span>DND</span>
            </button>
            <button
              type="button"
              onClick={toggleQuiet}
              className="rounded-lg p-1.5 border"
              style={{
                borderColor: "var(--border)",
                color: soundPrefs.quietMode ? "var(--text-muted)" : "var(--text-secondary)",
              }}
              title={soundPrefs.quietMode ? "Quiet Mode On (Click to unmute)" : "Mute Interface Sounds"}
              aria-label="Toggle Quiet Mode"
            >
              {soundPrefs.quietMode ? <VolumeX className="h-3.5 w-3.5" /> : <Volume2 className="h-3.5 w-3.5" />}
            </button>
            <button
              type="button"
              onClick={handleMarkAll}
              className="rounded-lg p-1.5 border"
              style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
              title="Mark all as read"
              aria-label="Mark all notifications as read"
            >
              <CheckCheck className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              onClick={onClose}
              className="rounded-lg p-1.5"
              style={{ color: "var(--text-muted)" }}
              aria-label="Close notifications"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        <div className="p-3 space-y-2.5 border-b" style={{ borderColor: "var(--border)" }}>
          <div className="relative">
            <Search
              className="h-3.5 w-3.5 absolute left-2.5 top-1/2 -translate-y-1/2"
              style={{ color: "var(--text-muted)" }}
            />
            <input
              type="text"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder="Search notifications..."
              className="w-full rounded-lg pl-8 pr-3 py-1.5 text-[12.5px] border"
              style={{
                backgroundColor: "var(--surface)",
                borderColor: "var(--border)",
                color: "var(--text)",
              }}
            />
          </div>
          <div className="flex items-center gap-1.5 overflow-x-auto no-scrollbar pb-0.5">
            {CATEGORIES.map((c) => {
              const active = category === c.id;
              return (
                <button
                  key={c.id}
                  type="button"
                  onClick={() => setCategory(c.id)}
                  className="shrink-0 rounded-lg px-2.5 py-1 text-[11px] font-medium border transition-colors"
                  style={{
                    backgroundColor: active ? "var(--accent-soft)" : "var(--surface)",
                    borderColor: active ? "var(--accent-border)" : "var(--border)",
                    color: active ? "var(--accent)" : "var(--text-secondary)",
                  }}
                >
                  {c.label}
                </button>
              );
            })}
          </div>
        </div>

        <div className="flex-1 overflow-y-auto p-3 space-y-2">
          {loading && items.length === 0 ? (
            <div className="space-y-2">
              <div className="h-16 rounded-xl craft-shimmer" />
              <div className="h-16 rounded-xl craft-shimmer" />
            </div>
          ) : filtered.length === 0 ? (
            <div className="py-14 text-center space-y-1.5">
              <Bell className="h-7 w-7 mx-auto opacity-35" style={{ color: "var(--text-muted)" }} />
              <div className="text-[13px] font-medium" style={{ color: "var(--text)" }}>
                All caught up
              </div>
              <p className="text-[12px]" style={{ color: "var(--text-muted)" }}>
                Finished productions, Visual QA alerts, and background events appear here.
              </p>
            </div>
          ) : (
            filtered.map((n) => (
              <div
                key={n.id}
                className="rounded-xl p-3 border space-y-2 transition-colors"
                style={{
                  backgroundColor: n.isRead ? "var(--surface)" : "var(--surface-elevated)",
                  borderColor: n.isRead ? "var(--border)" : "var(--accent-border)",
                }}
              >
                <div className="flex items-start justify-between gap-2">
                  <div className="min-w-0">
                    <div className="flex items-center gap-1.5">
                      {!n.isRead && (
                        <span
                          className="h-1.5 w-1.5 rounded-full shrink-0"
                          style={{ backgroundColor: "var(--accent)" }}
                        />
                      )}
                      <span className="text-[12.5px] font-semibold truncate" style={{ color: "var(--text)" }}>
                        {n.title}
                      </span>
                    </div>
                    <p className="text-[12px] mt-0.5 leading-snug" style={{ color: "var(--text-secondary)" }}>
                      {n.body}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDismiss(n.id)}
                    className="rounded p-1 opacity-60 hover:opacity-100"
                    style={{ color: "var(--text-muted)" }}
                    aria-label="Dismiss notification"
                  >
                    <Trash2 className="h-3.5 w-3.5" />
                  </button>
                </div>

                <div className="flex items-center justify-between gap-2 pt-1">
                  <span className="text-[10.5px] font-mono" style={{ color: "var(--text-muted)" }}>
                    {n.category} · {new Date(n.createdAt).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
                  </span>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleSnooze(n.id, 60)}
                      className="inline-flex items-center gap-1 rounded-md px-2 py-0.5 text-[11px] border"
                      style={{ borderColor: "var(--border)", color: "var(--text-secondary)" }}
                      title="Snooze for 1 hour"
                    >
                      <Clock className="h-3 w-3" />
                      <span>1h</span>
                    </button>
                    {n.actionLabel && (
                      <button
                        type="button"
                        onClick={() => handleAction(n)}
                        className="inline-flex items-center gap-1 rounded-md px-2.5 py-0.5 text-[11px] font-medium"
                        style={{ backgroundColor: "var(--accent)", color: "#ffffff" }}
                      >
                        <span>{n.actionLabel}</span>
                        <ExternalLink className="h-3 w-3" />
                      </button>
                    )}
                  </div>
                </div>
              </div>
            ))
          )}
        </div>
      </aside>
    </div>
  );
}
