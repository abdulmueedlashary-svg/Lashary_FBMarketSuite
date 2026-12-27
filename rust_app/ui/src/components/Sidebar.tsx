import { useState } from "react";
import {
  Activity,
  BarChart3,
  Bot,
  CalendarClock,
  ChevronDown,
  ChevronRight,
  Clapperboard,
  Cpu,
  Crown,
  FileText,
  Film,
  FolderKanban,
  HelpCircle,
  Home,
  Layers,
  MessageSquare,
  Mic,
  MousePointerClick,
  PhoneCall,
  Scissors,
  Settings,
  SlidersHorizontal,
  TrendingUp,
  Users,
  Users2,
  Wrench,
} from "lucide-react";
import { api } from "../ipc";
import { atelierSound } from "../lib/soundEngine";

export type NavId =
  | "dashboard"
  | "deskpilot"
  | "creator-studio"
  | "productions"
  | "video_editor"
  | "ai_team"
  | "library"
  | "accounts"
  | "listings"
  | "campaigns"
  | "commercial"
  | "ppc"
  | "sms"
  | "ai-hub"
  | "ai-tools"
  | "autoclicker"
  | "analytics"
  | "jobs"
  | "logs"
  | "maintenance"
  | "support"
  | "pricing"
  | "settings";

interface NavItem {
  id: NavId;
  label: string;
  section: string;
  icon: typeof Home;
}

export const NAV_ITEMS: NavItem[] = [
  { id: "dashboard", label: "Home", section: "Workspace", icon: Home },
  { id: "deskpilot", label: "Aria Assistant", section: "Workspace", icon: Mic },
  { id: "creator-studio", label: "Creator Studio", section: "Workspace", icon: Film },
  { id: "productions", label: "Active Productions", section: "Workspace", icon: Clapperboard },
  { id: "video_editor", label: "Video & Audio Studio", section: "Workspace", icon: Scissors },
  { id: "ai_team", label: "AI Dev Team", section: "Workspace", icon: Users2 },
  { id: "library", label: "Asset Library", section: "Workspace", icon: Layers },
  { id: "listings", label: "My Listings", section: "Commerce", icon: FolderKanban },
  { id: "accounts", label: "Facebook Accounts", section: "Commerce", icon: Users },
  { id: "campaigns", label: "Auto-Poster", section: "Commerce", icon: CalendarClock },
  { id: "commercial", label: "Inbox & Groups", section: "Commerce", icon: Bot },
  { id: "ppc", label: "Pay-Per-Call", section: "Growth", icon: TrendingUp },
  { id: "analytics", label: "Results", section: "Growth", icon: BarChart3 },
  { id: "ai-hub", label: "AI Engines", section: "Studio Tools", icon: Cpu },
  { id: "ai-tools", label: "Copy & Photo Lab", section: "Studio Tools", icon: SlidersHorizontal },
  { id: "sms", label: "Phone Codes (SMS)", section: "Studio Tools", icon: PhoneCall },
  { id: "autoclicker", label: "Auto-Clicker", section: "Studio Tools", icon: MousePointerClick },
  { id: "pricing", label: "Plans & Pricing", section: "System", icon: Crown },
  { id: "jobs", label: "Post History", section: "System", icon: Activity },
  { id: "support", label: "Quick Guides", section: "System", icon: MessageSquare },
  { id: "maintenance", label: "App Health", section: "System", icon: Wrench },
  { id: "logs", label: "Activity Log", section: "System", icon: FileText },
  { id: "settings", label: "Settings", section: "System", icon: Settings },
];

export function Sidebar({
  active,
  collapsed,
  onSelect,
  onToggleCollapse,
  running,
}: {
  active: NavId;
  collapsed: boolean;
  onSelect: (id: NavId) => void;
  onToggleCollapse: () => void;
  running: boolean;
}) {
  const [moreOpen, setMoreOpen] = useState(false);
  const primarySections = ["Workspace", "Commerce", "Growth"];
  const moreIds: NavId[] = ["ai-hub", "ai-tools", "sms", "autoclicker", "jobs", "support", "maintenance", "logs"];
  const systemPinnedIds: NavId[] = ["pricing", "settings"];
  const isMoreActive = moreIds.includes(active);

  return (
    <aside
      className={`sidebar-surface flex h-full shrink-0 flex-col select-none transition-[width] duration-150 ease-out ${
        collapsed ? "w-[64px]" : "w-[238px]"
      }`}
    >
      <div
        className="flex h-14 items-center px-3.5 border-b"
        style={{ borderColor: "var(--border)" }}
      >
        <button
          onClick={onToggleCollapse}
          title="Toggle sidebar (Ctrl+B)"
          className="flex items-center gap-2.5 text-left min-w-0"
        >
          <img
            src="/brand/marketdesk-icon.webp"
            alt="MarketDesk"
            className="h-7 w-7 object-contain shrink-0"
            draggable={false}
          />
          {!collapsed && (
            <div className="leading-tight min-w-0">
              <div className="font-display text-[15px] font-semibold tracking-tight truncate">
                MarketDesk
              </div>
              <div className="text-[11px] font-mono tabular-nums" style={{ color: "var(--text-muted)" }}>
                v2.7.0 · Atelier
              </div>
            </div>
          )}
        </button>
      </div>

      <nav className="flex-1 overflow-y-auto px-2.5 py-3 space-y-4">
        {primarySections.map((section) => {
          const items = NAV_ITEMS.filter((i) => i.section === section);
          return (
            <div key={section}>
              {!collapsed && (
                <div className="px-2.5 pb-1 text-[11px] font-medium" style={{ color: "var(--text-muted)" }}>
                  {section}
                </div>
              )}
              <div className="space-y-0.5">
                {items.map((item) => {
                  const Icon = item.icon;
                  const isActive = active === item.id;
                  return (
                    <button
                      key={item.id}
                      onClick={() => {
                        atelierSound.play("click");
                        onSelect(item.id);
                      }}
                      title={collapsed ? item.label : undefined}
                      aria-current={isActive ? "page" : undefined}
                      className={`relative flex w-full items-center gap-2.5 rounded-lg px-2.5 h-8.5 text-[13px] ${
                        isActive ? "nav-item-active" : "nav-item"
                      }`}
                    >
                      <Icon
                        className="h-4 w-4 shrink-0"
                        strokeWidth={1.55}
                        style={{ color: isActive ? "var(--accent)" : "var(--text-muted)" }}
                      />
                      {!collapsed && <span className="truncate">{item.label}</span>}
                    </button>
                  );
                })}
              </div>
            </div>
          );
        })}

        {/* Streamlined Collapsible More Tools Group */}
        <div>
          <button
            type="button"
            onClick={() => {
              atelierSound.play("click");
              setMoreOpen((v) => !v);
            }}
            aria-expanded={moreOpen || isMoreActive}
            title={collapsed ? "Toggle More Tools" : undefined}
            className={`flex w-full items-center ${collapsed ? "justify-center" : "justify-between"} px-2.5 pb-1 text-[11px] font-medium hover:text-[var(--text)]`}
            style={{ color: "var(--text-muted)" }}
          >
            {!collapsed && <span>More Tools</span>}
            {moreOpen || isMoreActive ? <ChevronDown size={12} /> : <ChevronRight size={12} />}
          </button>
          {(moreOpen || isMoreActive) && (
            <div className="space-y-0.5">
              {NAV_ITEMS.filter((i) => moreIds.includes(i.id)).map((item) => {
                const Icon = item.icon;
                const isActive = active === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      atelierSound.play("click");
                      onSelect(item.id);
                    }}
                    title={collapsed ? item.label : undefined}
                    aria-current={isActive ? "page" : undefined}
                    className={`relative flex w-full items-center gap-2.5 rounded-lg px-2.5 h-8.5 text-[13px] ${
                      isActive ? "nav-item-active" : "nav-item"
                    }`}
                  >
                    <Icon
                      className="h-4 w-4 shrink-0"
                      strokeWidth={1.55}
                      style={{ color: isActive ? "var(--accent)" : "var(--text-muted)" }}
                    />
                    {!collapsed && <span className="truncate">{item.label}</span>}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        {/* Always-Visible Account & Settings */}
        <div>
          {!collapsed && (
            <div className="px-2.5 pb-1 text-[11px] font-medium" style={{ color: "var(--text-muted)" }}>
              Account
            </div>
          )}
          <div className="space-y-0.5">
            {NAV_ITEMS.filter((i) => systemPinnedIds.includes(i.id)).map((item) => {
              const Icon = item.icon;
              const isActive = active === item.id;
              return (
                <button
                  key={item.id}
                  onClick={() => onSelect(item.id)}
                  title={collapsed ? item.label : undefined}
                  className={`relative flex w-full items-center gap-2.5 rounded-lg px-2.5 h-8.5 text-[13px] ${
                    isActive ? "nav-item-active" : "nav-item"
                  }`}
                >
                  <Icon
                    className="h-4 w-4 shrink-0"
                    strokeWidth={1.55}
                    style={{ color: isActive ? "var(--accent)" : "var(--text-muted)" }}
                  />
                  {!collapsed && <span className="truncate">{item.label}</span>}
                </button>
              );
            })}
          </div>
        </div>
      </nav>

      <div className="p-3 border-t space-y-2" style={{ borderColor: "var(--border)" }}>
        <div
          className="flex items-center gap-2 rounded-lg px-2.5 py-2 text-[12px] inset-surface"
          title={running ? "Automation active" : "Ready"}
        >
          <span
            className="h-2 w-2 rounded-full shrink-0"
            style={{ backgroundColor: running ? "var(--accent)" : "var(--text-muted)" }}
          />
          {!collapsed && (
            <span className="truncate" style={{ color: "var(--text-secondary)" }}>
              {running ? "Running live" : "Ready"}
            </span>
          )}
        </div>

        {!collapsed && (
          <button
            type="button"
            onClick={() => api.openExternalUrl("https://wa.me/923347881924").catch(() => {})}
            className="flex w-full items-center justify-between px-2 py-1 text-[11.5px] hover:underline"
            style={{ color: "var(--text-muted)" }}
          >
            <span className="inline-flex items-center gap-1.5">
              <HelpCircle className="h-3.5 w-3.5" strokeWidth={1.55} /> WhatsApp Help
            </span>
            <span>Lashary</span>
          </button>
        )}
      </div>
    </aside>
  );
}
