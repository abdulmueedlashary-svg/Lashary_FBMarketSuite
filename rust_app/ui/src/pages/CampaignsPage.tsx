import { useEffect, useState } from "react";
import { AlertTriangle, CalendarClock, Play, Plus, ShieldCheck, Trash2 } from "lucide-react";
import { api } from "../ipc";
import type {
  AccountSummary,
  CampaignRecord,
  CollisionTelemetry,
  ListingGroupSummary,
  ScheduleRecord,
} from "../types";
import { toast } from "../components/ui/Toaster";
import { ConfirmDialog } from "../components/ui/Modal";
import { StatusPill } from "../components/ui/StatusAndSkeleton";

const MODE_LABELS: Record<string, string> = {
  thunder_fast_listings: "Post listings",
  create_drafts: "Save drafts",
  publish_drafts: "Publish drafts",
  renew: "Renew active",
};

const WEEKDAY_OPTIONS: { day: number; short: string }[] = [
  { day: 1, short: "Mon" },
  { day: 2, short: "Tue" },
  { day: 3, short: "Wed" },
  { day: 4, short: "Thu" },
  { day: 5, short: "Fri" },
  { day: 6, short: "Sat" },
  { day: 7, short: "Sun" },
];

function formatWeekdays(days: number[]): string {
  if (!days || days.length === 0) return "Every day";
  const sorted = Array.from(new Set(days)).sort((a, b) => a - b);
  if (sorted.length === 7) return "Every day";
  if (sorted.join(",") === "1,2,3,4,5") return "Mon–Fri";
  if (sorted.join(",") === "6,7") return "Weekends";
  return sorted
    .map((d) => WEEKDAY_OPTIONS.find((w) => w.day === d)?.short || String(d))
    .join(", ");
}

export function CampaignsPage({
  campaigns,
  schedules,
  accounts,
  groups,
  onRefresh,
  onRunCampaign,
}: {
  campaigns: CampaignRecord[];
  schedules: ScheduleRecord[];
  accounts: AccountSummary[];
  groups: ListingGroupSummary[];
  onRefresh: () => Promise<void>;
  onRunCampaign: (c: CampaignRecord) => Promise<void>;
}) {
  const [telemetry, setTelemetry] = useState<CollisionTelemetry | null>(null);
  const [campName, setCampName] = useState("Daily Inventory");
  const [campMode, setCampMode] = useState("thunder_fast_listings");
  const [campGroup, setCampGroup] = useState(groups[0]?.name || "");
  const [selectedAccIds, setSelectedAccIds] = useState<string[]>(
    accounts[0]?.id ? [accounts[0].id] : [],
  );
  const [schedTime, setSchedTime] = useState("09:00");
  const [schedType, setSchedType] = useState<"daily" | "weekly" | "once">("daily");
  const [schedDate, setSchedDate] = useState("");
  const [schedTimezone, setSchedTimezone] = useState(() => {
    try {
      return Intl.DateTimeFormat().resolvedOptions().timeZone || "Local";
    } catch {
      return "Local";
    }
  });
  const [schedCampId, setSchedCampId] = useState(campaigns[0]?.id || "");
  const [schedWeekdays, setSchedWeekdays] = useState<number[]>([1, 2, 3, 4, 5]);
  const [deleteTarget, setDeleteTarget] = useState<{ kind: "campaign" | "schedule"; id: string; label: string } | null>(
    null,
  );
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    api.getCollisionTelemetry().then(setTelemetry).catch(() => {});
  }, [campaigns, schedules]);

  const toggleAccount = (id: string) => {
    setSelectedAccIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    );
  };

  const toggleWeekday = (day: number) => {
    setSchedWeekdays((prev) =>
      prev.includes(day) ? prev.filter((d) => d !== day) : [...prev, day].sort((a, b) => a - b),
    );
  };

  const handleAddCampaign = async () => {
    const accIds = selectedAccIds.length > 0 ? selectedAccIds : accounts.slice(0, 1).map((a) => a.id);
    if (accIds.length === 0) {
      toast.warning("Add a Facebook account first before creating a campaign.");
      return;
    }
    try {
      await api.saveCampaign({
        id: "",
        name: campName.trim() || "Campaign",
        mode: campMode,
        accountIds: accIds,
        groupName: campGroup || groups[0]?.name || "",
        locations: [],
        enabled: true,
        status: "Ready",
        lastRun: "",
        nextRun: "",
        successCount: 0,
        failureCount: 0,
        attentionCount: 0,
      });
      await onRefresh();
      toast.success(`Created campaign "${campName.trim() || "Campaign"}" for ${accIds.length} account(s).`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleToggleCampaign = async (c: CampaignRecord) => {
    try {
      await api.saveCampaign({ ...c, enabled: !c.enabled });
      await onRefresh();
      toast.info(`${c.name} ${!c.enabled ? "enabled" : "paused"}.`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleToggleSchedule = async (s: ScheduleRecord) => {
    try {
      await api.saveSchedule({ ...s, enabled: !s.enabled });
      await onRefresh();
      toast.info(`${s.name} ${!s.enabled ? "enabled" : "paused"}.`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  const handleAddSchedule = async () => {
    try {
      const cid = schedCampId || campaigns[0]?.id || "";
      if (!cid) {
        toast.warning("Create a campaign first before scheduling.");
        return;
      }
      if (schedType === "once" && !schedDate.trim()) {
        toast.warning("Pick a target date for a one-time schedule.");
        return;
      }
      if (schedType !== "once" && schedWeekdays.length === 0) {
        toast.warning("Pick at least one day of the week.");
        return;
      }
      const label =
        schedType === "once"
          ? `Once on ${schedDate} at ${schedTime}`
          : `${formatWeekdays(schedWeekdays)} at ${schedTime}`;
      await api.saveSchedule({
        id: "",
        name: label,
        campaignId: cid,
        scheduleType: schedType,
        targetDate: schedType === "once" ? schedDate : "",
        targetTime: schedTime,
        weekdays: schedType === "once" ? [] : schedWeekdays,
        timezone: schedTimezone || "Local",
        enabled: true,
        lastRun: "",
        nextRun: schedType === "once" ? `${schedDate} ${schedTime}` : schedTime,
        lastResult: "",
      });
      await onRefresh();
      toast.success(`Scheduled ${label} (${schedTimezone}).`);
    } catch (e) {
      toast.error(String(e));
    }
  };

  return (
    <div className="space-y-4 max-w-[1440px]">
      {telemetry && (
        <div
          className={`rounded-xl p-4 border flex flex-wrap items-center justify-between gap-3 ${
            telemetry.safe ? "inset-surface" : "bg-amber-500/10 border-amber-500/30"
          }`}
        >
          <div className="flex items-center gap-3">
            {telemetry.safe ? (
              <ShieldCheck className="h-4 w-4 text-emerald-600 dark:text-emerald-400 shrink-0" strokeWidth={1.65} />
            ) : (
              <AlertTriangle className="h-4 w-4 text-amber-500 shrink-0" strokeWidth={1.65} />
            )}
            <div>
              <div className="text-[13.5px] font-semibold">
                Schedule Collision Check: {telemetry.safe ? "Clear" : "Conflicts detected"}
              </div>
              <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                {telemetry.safe
                  ? "No shared proxy or overlapping schedule window conflicts."
                  : telemetry.warnings.join(" • ")}
              </div>
            </div>
          </div>
          <StatusPill tone={telemetry.safe ? "success" : "warning"}>{telemetry.statusLabel}</StatusPill>
        </div>
      )}

      <div className="grid lg:grid-cols-2 gap-4">
        <div className="rounded-xl p-5 card-surface space-y-4">
          <h2 className="text-[15px] font-semibold">Campaigns ({campaigns.length})</h2>
          <div className="grid sm:grid-cols-2 gap-2.5">
            <input
              value={campName}
              onChange={(e) => setCampName(e.target.value)}
              placeholder="Campaign name"
              className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            />
            <select
              value={campMode}
              onChange={(e) => setCampMode(e.target.value)}
              className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
            >
              <option value="thunder_fast_listings">Publish listings</option>
              <option value="create_drafts">Save drafts</option>
              <option value="publish_drafts">Publish drafts</option>
              <option value="renew">Renew active</option>
            </select>
            <select
              value={campGroup}
              onChange={(e) => setCampGroup(e.target.value)}
              className="rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none sm:col-span-2"
            >
              <option value="">Select listing group</option>
              {groups.map((g) => (
                <option key={g.name} value={g.name}>
                  {g.name}
                </option>
              ))}
            </select>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between text-[11.5px]" style={{ color: "var(--text-muted)" }}>
              <span>Accounts ({selectedAccIds.length} selected)</span>
              {accounts.length > 1 && (
                <button
                  type="button"
                  onClick={() =>
                    setSelectedAccIds(
                      selectedAccIds.length === accounts.length ? [] : accounts.map((a) => a.id),
                    )
                  }
                  className="hover:underline"
                  style={{ color: "var(--accent)" }}
                >
                  {selectedAccIds.length === accounts.length ? "Clear all" : "Select all"}
                </button>
              )}
            </div>
            {accounts.length === 0 ? (
              <div className="rounded-lg px-3 py-2 text-[12px] inset-surface" style={{ color: "var(--text-muted)" }}>
                Add a Facebook account first to assign it here.
              </div>
            ) : (
              <div className="flex flex-wrap gap-1.5">
                {accounts.map((a) => {
                  const checked = selectedAccIds.includes(a.id);
                  return (
                    <button
                      key={a.id}
                      type="button"
                      onClick={() => toggleAccount(a.id)}
                      className={`rounded-lg px-2.5 py-1 text-[12px] transition-colors ${
                        checked ? "btn-primary" : "btn-secondary"
                      }`}
                    >
                      {a.name}
                    </button>
                  );
                })}
              </div>
            )}
          </div>

          <button
            onClick={handleAddCampaign}
            className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-primary"
          >
            <Plus className="h-4 w-4" strokeWidth={1.65} /> Create campaign
          </button>

          <div className="space-y-2 pt-1">
            {campaigns.length === 0 ? (
              <div className="rounded-lg p-6 text-center text-[12.5px] inset-surface" style={{ color: "var(--text-muted)" }}>
                No campaigns yet. Pick a listing group and account(s) above to create one.
              </div>
            ) : (
              campaigns.map((c) => (
                <div key={c.id} className="flex items-center justify-between gap-2 rounded-lg px-3.5 py-2.5 inset-surface">
                  <div className="min-w-0">
                    <div className="text-[13px] font-medium truncate">{c.name}</div>
                    <div className="text-[11.5px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                      {MODE_LABELS[c.mode] || c.mode} • {c.groupName || "No group"} • {c.accountIds.length} account{c.accountIds.length === 1 ? "" : "s"}
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      onClick={() => handleToggleCampaign(c)}
                      className="rounded-md px-2 py-1 text-[11px] btn-secondary"
                    >
                      <StatusPill tone={c.enabled ? "success" : "neutral"}>
                        {c.enabled ? "Active" : "Paused"}
                      </StatusPill>
                    </button>
                    <button
                      onClick={() => onRunCampaign(c)}
                      title="Run now"
                      className="rounded-lg p-1.5 btn-secondary hover:text-[#10b981]"
                    >
                      <Play className="h-3.5 w-3.5" strokeWidth={1.65} />
                    </button>
                    <button
                      onClick={() => setDeleteTarget({ kind: "campaign", id: c.id, label: c.name })}
                      className="p-1.5 opacity-60 hover:text-red-500 hover:opacity-100"
                      title="Delete campaign"
                    >
                      <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-xl p-5 card-surface space-y-4">
          <h2 className="text-[15px] font-semibold">Scheduled Times ({schedules.length})</h2>
          <div className="grid grid-cols-3 gap-2">
            <select
              value={schedType}
              onChange={(e) => setSchedType(e.target.value as "daily" | "weekly" | "once")}
              className="rounded-lg px-2.5 py-2 text-[12px] inset-surface outline-none"
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="once">One-time</option>
            </select>
            <input
              type="time"
              value={schedTime}
              onChange={(e) => setSchedTime(e.target.value)}
              className="rounded-lg px-2.5 py-2 text-[12px] font-mono inset-surface outline-none"
            />
            <input
              type="text"
              value={schedTimezone}
              onChange={(e) => setSchedTimezone(e.target.value)}
              placeholder="Timezone"
              className="rounded-lg px-2.5 py-2 text-[12px] font-mono inset-surface outline-none"
            />
          </div>
          {schedType === "once" && (
            <input
              type="date"
              value={schedDate}
              onChange={(e) => setSchedDate(e.target.value)}
              className="w-full rounded-lg px-3 py-2 text-[12.5px] font-mono inset-surface outline-none"
            />
          )}
          <select
            value={schedCampId}
            onChange={(e) => setSchedCampId(e.target.value)}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface outline-none"
          >
            <option value="">Target campaign</option>
            {campaigns.map((c) => (
              <option key={c.id} value={c.id}>
                {c.name}
              </option>
            ))}
          </select>

          {schedType !== "once" && (
          <div className="flex flex-wrap gap-1.5">
            {WEEKDAY_OPTIONS.map((w) => {
              const active = schedWeekdays.includes(w.day);
              return (
                <button
                  key={w.day}
                  type="button"
                  onClick={() => toggleWeekday(w.day)}
                  className={`rounded-md px-2.5 py-1 text-[11.5px] font-medium transition-colors ${
                    active ? "btn-primary" : "btn-secondary"
                  }`}
                >
                  {w.short}
                </button>
              );
            })}
          </div>
          )}

          <button
            onClick={handleAddSchedule}
            className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-primary"
          >
            <CalendarClock className="h-4 w-4" strokeWidth={1.65} /> Add schedule
          </button>

          <div className="space-y-2 pt-1">
            {schedules.length === 0 ? (
              <div className="rounded-lg p-6 text-center text-[12.5px] inset-surface" style={{ color: "var(--text-muted)" }}>
                No scheduled runs yet. Choose a time and days above to run automatically.
              </div>
            ) : (
              schedules.map((s) => (
                <div key={s.id} className="flex items-center justify-between gap-2 rounded-lg px-3.5 py-2.5 inset-surface">
                  <div className="min-w-0">
                    <div className="text-[13px] font-medium font-mono tabular-nums truncate">
                      {s.targetTime} — {s.name}
                    </div>
                    <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>
                      {formatWeekdays(s.weekdays)}{s.lastResult ? ` • ${s.lastResult}` : ""}
                    </div>
                  </div>
                  <div className="flex items-center gap-1.5 shrink-0">
                    <button
                      onClick={() => handleToggleSchedule(s)}
                      className="rounded-md px-2 py-1 text-[11px] btn-secondary"
                    >
                      <StatusPill tone={s.enabled ? "success" : "neutral"}>
                        {s.enabled ? "Active" : "Paused"}
                      </StatusPill>
                    </button>
                    <button
                      onClick={() => setDeleteTarget({ kind: "schedule", id: s.id, label: s.name })}
                      className="p-1.5 opacity-60 hover:text-red-500 hover:opacity-100"
                      title="Delete schedule"
                    >
                      <Trash2 className="h-3.5 w-3.5" strokeWidth={1.65} />
                    </button>
                  </div>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <ConfirmDialog
        open={Boolean(deleteTarget)}
        title={`Delete ${deleteTarget?.kind === "campaign" ? "Campaign" : "Schedule"}?`}
        message={`Remove "${deleteTarget?.label || ""}"? This cannot be undone.`}
        confirmLabel="Delete"
        busy={deleting}
        onCancel={() => setDeleteTarget(null)}
        onConfirm={async () => {
          if (!deleteTarget) return;
          setDeleting(true);
          try {
            if (deleteTarget.kind === "campaign") {
              await api.deleteCampaign(deleteTarget.id);
            } else {
              await api.deleteSchedule(deleteTarget.id);
            }
            setDeleteTarget(null);
            await onRefresh();
            toast.success("Removed.");
          } catch (e) {
            toast.error(String(e));
          } finally {
            setDeleting(false);
          }
        }}
      />
    </div>
  );
}
