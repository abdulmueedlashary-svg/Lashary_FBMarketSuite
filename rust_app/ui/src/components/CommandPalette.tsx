import { useEffect, useMemo, useState } from "react";
import { ArrowRight, FolderKanban, Search, Terminal, User } from "lucide-react";
import { NAV_ITEMS, type NavId } from "./Sidebar";
import type { AccountSummary, ListingGroupSummary } from "../types";

export function CommandPalette({
  open,
  accounts,
  listingGroups,
  onClose,
  onNavigate,
  onToggleTheme,
  onRunDryRun,
}: {
  open: boolean;
  accounts: AccountSummary[];
  listingGroups: ListingGroupSummary[];
  onClose: () => void;
  onNavigate: (id: NavId) => void;
  onToggleTheme: () => void;
  onRunDryRun: () => void;
}) {
  const [query, setQuery] = useState("");

  useEffect(() => {
    if (open) setQuery("");
  }, [open]);

  const entries = useMemo(() => {
    const q = query.trim().toLowerCase();
    const list: { key: string; title: string; subtitle: string; badge: string; action: () => void }[] = [
      ...NAV_ITEMS.map((nav) => ({
        key: `nav-${nav.id}`,
        title: nav.label,
        subtitle: `${nav.section} section`,
        badge: "Navigate",
        action: () => {
          onNavigate(nav.id);
          onClose();
        },
      })),
      {
        key: "act-productions",
        title: "Open Active Productions & Blender Render Queue",
        subtitle: "Launch unrestricted-duration Blender cinema scenes with Continuous Visual QA",
        badge: "Cinema",
        action: () => {
          onNavigate("productions");
          onClose();
        },
      },
      {
        key: "act-editor",
        title: "Open Non-Destructive Video & Audio Studio",
        subtitle: "Multi-track FFmpeg timeline editor, kinetic titles, .otio export & audio synthesis",
        badge: "Editor",
        action: () => {
          onNavigate("video_editor");
          onClose();
        },
      },
      {
        key: "act-team",
        title: "Manage AI Development Team Crew",
        subtitle: "Configure 18 specialist roles, presets, models, budgets & failover supervisor",
        badge: "Crew",
        action: () => {
          onNavigate("ai_team");
          onClose();
        },
      },
      {
        key: "act-library",
        title: "Browse Universal Asset Library & Poly Haven CC0",
        subtitle: "Managed assets with provenance, deletion protection & SHA-256 Download Manager",
        badge: "Assets",
        action: () => {
          onNavigate("library");
          onClose();
        },
      },
      {
        key: "act-studio",
        title: "Open Creator Studio (Stage 3D, Video & Autopilot)",
        subtitle: "Live Blender Stage 3D bridge, video templates, cast & 6-platform Autopilot",
        badge: "Studio",
        action: () => {
          onNavigate("creator-studio");
          onClose();
        },
      },
      {
        key: "act-pricing",
        title: "View Plans & Pricing (Go · Pro · Pro+ · Max)",
        subtitle: "Compare tiers, 24h flash drop offers & annual -35% savings",
        badge: "Plans",
        action: () => {
          onNavigate("pricing");
          onClose();
        },
      },
      {
        key: "act-dryrun",
        title: "Run Quick Safety Check",
        subtitle: "Verify your selected account and listing before posting",
        badge: "Ctrl+D",
        action: () => {
          onRunDryRun();
          onClose();
        },
      },
      {
        key: "act-theme",
        title: "Switch Color Theme",
        subtitle: "Toggle between light and dark workspace",
        badge: "Ctrl+Shift+T",
        action: () => {
          onToggleTheme();
          onClose();
        },
      },
      ...accounts.map((acc) => ({
        key: `acc-${acc.id}`,
        title: acc.name,
        subtitle: `${acc.group} • ${acc.status} • ${acc.proxy || "Direct"}`,
        badge: "Account",
        action: () => {
          onNavigate("accounts");
          onClose();
        },
      })),
      ...listingGroups.map((g) => ({
        key: `grp-${g.name}`,
        title: g.name,
        subtitle: `${g.listingType} • ${g.titleCount} items`,
        badge: "Group",
        action: () => {
          onNavigate("listings");
          onClose();
        },
      })),
    ];

    if (!q) return list.slice(0, 12);
    return list
      .filter((i) => i.title.toLowerCase().includes(q) || i.subtitle.toLowerCase().includes(q))
      .slice(0, 14);
  }, [query, accounts, listingGroups, onNavigate, onClose, onRunDryRun, onToggleTheme]);

  if (!open) return null;

  return (
    <PaletteBody
      query={query}
      setQuery={setQuery}
      entries={entries}
      onClose={onClose}
    />
  );
}

function PaletteBody({
  query,
  setQuery,
  entries,
  onClose,
}: {
  query: string;
  setQuery: (q: string) => void;
  entries: { key: string; title: string; subtitle: string; badge: string; action: () => void }[];
  onClose: () => void;
}) {
  const [selectedIdx, setSelectedIdx] = useState(0);

  useEffect(() => {
    setSelectedIdx(0);
  }, [query, entries.length]);

  useEffect(() => {
    document.getElementById(`palette-item-${selectedIdx}`)?.scrollIntoView({ block: "nearest" });
  }, [selectedIdx]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-start justify-center pt-[13vh] bg-black/55 backdrop-blur-[2px]"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-[560px] rounded-xl atelier-glass shadow-2xl overflow-hidden">
        <div className="flex items-center gap-3 px-4 py-3 border-b" style={{ borderColor: "var(--border)" }}>
          <Search className="h-4 w-4 shrink-0" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} />
          <input
            autoFocus
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") {
                e.preventDefault();
                onClose();
              } else if (e.key === "ArrowDown") {
                e.preventDefault();
                setSelectedIdx((i) => (entries.length > 0 ? (i + 1) % entries.length : 0));
              } else if (e.key === "ArrowUp") {
                e.preventDefault();
                setSelectedIdx((i) =>
                  entries.length > 0 ? (i - 1 + entries.length) % entries.length : 0,
                );
              } else if (e.key === "Enter" && entries[selectedIdx]) {
                e.preventDefault();
                entries[selectedIdx].action();
              }
            }}
            placeholder="Search pages, accounts, or listing groups (↑↓ to navigate)"
            className="w-full bg-transparent text-[13px] outline-none"
          />
          <kbd className="rounded px-1.5 py-0.5 text-[11px] font-mono inset-surface" style={{ color: "var(--text-muted)" }}>
            Esc
          </kbd>
        </div>

        <div className="max-h-[360px] overflow-y-auto p-1.5 space-y-0.5">
          {entries.length === 0 ? (
            <div className="py-10 text-center text-[12.5px]" style={{ color: "var(--text-muted)" }}>
              No matching pages or items
            </div>
          ) : (
            entries.map((item, idx) => {
              const active = idx === selectedIdx;
              return (
                <button
                  id={`palette-item-${idx}`}
                  key={item.key}
                  onMouseEnter={() => setSelectedIdx(idx)}
                  onClick={item.action}
                  className={`flex w-full items-center justify-between rounded-lg px-3 py-2 text-left transition-colors ${
                    active ? "inset-surface" : "hover:bg-black/[0.04] dark:hover:bg-white/[0.04]"
                  }`}
                >
                  <div className="flex items-center gap-2.5 min-w-0">
                    {item.badge === "Account" ? (
                      <User className="h-3.5 w-3.5 shrink-0" style={{ color: active ? "var(--accent)" : "var(--text-muted)" }} strokeWidth={1.65} />
                    ) : item.badge === "Group" ? (
                      <FolderKanban className="h-3.5 w-3.5 shrink-0" style={{ color: active ? "var(--accent)" : "var(--text-muted)" }} strokeWidth={1.65} />
                    ) : (
                      <Terminal className="h-3.5 w-3.5 shrink-0" style={{ color: active ? "var(--accent)" : "var(--text-muted)" }} strokeWidth={1.65} />
                    )}
                    <div className="min-w-0">
                      <div className="text-[13px] font-medium truncate">{item.title}</div>
                      <div className="text-[11.5px] truncate" style={{ color: "var(--text-muted)" }}>
                        {item.subtitle}
                      </div>
                    </div>
                  </div>
                  <div className="flex items-center gap-2 shrink-0 ml-2">
                    <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
                      {item.badge}
                    </span>
                    <ArrowRight className="h-3.5 w-3.5" style={{ color: active ? "var(--accent)" : "var(--text-muted)" }} strokeWidth={1.65} />
                  </div>
                </button>
              );
            })
          )}
        </div>
      </div>
    </div>
  );
}
