import { useCallback, useEffect, useState } from "react";
import { CheckCircle2, ChevronDown, ChevronRight, Chrome, Cpu, ExternalLink, MousePointerClick, Play, RefreshCw, ShieldCheck, Square, Timer, Trash } from "lucide-react";
import { api } from "../ipc";
import type { AutoClickerStatus, JobRecord } from "../types";
import { toast } from "../components/ui/Toaster";
import { StatusPill } from "../components/ui/StatusAndSkeleton";

export function AutoClickerPage() {
  const [status, setStatus] = useState<AutoClickerStatus | null>(null);
  const [mode, setMode] = useState<"cursor" | "fixed">("cursor");
  const [intervalMs, setIntervalMs] = useState(150);
  const [jitterPercent, setJitterPercent] = useState(15);
  const [pixelJitter, setPixelJitter] = useState(2);
  const [repeatCount, setRepeatCount] = useState(25);
  const [action, setAction] = useState("left");
  const [countdown, setCountdown] = useState<number | null>(null);

  const fetchStatus = useCallback(() => {
    api.autoclickerStatus().then(setStatus).catch(() => {});
  }, []);

  useEffect(() => {
    fetchStatus();
  }, [fetchStatus]);

  // Poll only while running so idle CPU usage stays zero.
  useEffect(() => {
    if (!status?.running) return;
    const id = setInterval(fetchStatus, 350);
    return () => clearInterval(id);
  }, [status?.running, fetchStatus]);

  const startImmediate = useCallback(() => {
    api
      .autoclickerStart({
        mode,
        action,
        intervalMs,
        jitterPercent,
        pixelJitterPx: pixelJitter,
        repeatCount,
      })
      .then((s) => {
        setStatus(s);
        toast.success(`Auto clicker started (${mode} mode).`);
      })
      .catch((e) => toast.error(String(e)));
  }, [mode, action, intervalMs, jitterPercent, pixelJitter, repeatCount]);

  const stopClicker = useCallback(() => {
    setCountdown(null);
    api
      .autoclickerStop()
      .then((s) => {
        setStatus(s);
        toast.info("Auto clicker stopped.");
      })
      .catch((e) => toast.error(String(e)));
  }, []);

  // 3-second launch countdown handler
  useEffect(() => {
    if (countdown === null) return;
    if (countdown <= 0) {
      setCountdown(null);
      startImmediate();
      return;
    }
    const timer = setTimeout(() => setCountdown((c) => (c !== null ? c - 1 : null)), 1000);
    return () => clearTimeout(timer);
  }, [countdown, startImmediate]);

  // F6 toggle inside window
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (e.key === "F6") {
        e.preventDefault();
        if (status?.running || countdown !== null) {
          stopClicker();
        } else {
          startImmediate();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [status?.running, countdown, startImmediate, stopClicker]);

  return (
    <div className="rounded-xl p-6 card-surface space-y-5 max-w-[780px]">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-[15.5px] font-semibold flex items-center gap-2">
            <MousePointerClick className="h-4 w-4" style={{ color: "var(--text-muted)" }} strokeWidth={1.65} /> Desktop Auto Clicker
          </h2>
          <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
            Clicks at your mouse position or a saved spot with natural timing. Press <kbd className="rounded px-1.5 py-0.5 text-[11px] font-mono inset-surface">F6</kbd> to start or stop.
          </p>
        </div>
        <StatusPill tone={status?.running ? "success" : countdown !== null ? "warning" : "neutral"} pulse={Boolean(status?.running)}>
          {status?.running ? "Running" : countdown !== null ? `Starting in ${countdown}s` : "Stopped"}
        </StatusPill>
      </div>

      <div className="grid sm:grid-cols-5 gap-3">
        <div>
          <label className="block text-[11.5px] font-medium mb-1">Anchor Mode</label>
          <select
            value={mode}
            onChange={(e) => setMode(e.target.value === "fixed" ? "fixed" : "cursor")}
            className="w-full rounded-lg px-3 py-2 text-[12.5px] inset-surface"
          >
            <option value="cursor">Follow Cursor</option>
            <option value="fixed">Fixed Start Pos</option>
          </select>
        </div>
        <div>
          <label className="block text-[11.5px] font-medium mb-1">Interval (ms)</label>
          <input
            type="number"
            min={25}
            max={60000}
            value={intervalMs}
            onChange={(e) => setIntervalMs(Number(e.target.value))}
            className="w-full rounded-lg px-3 py-2 text-[13px] font-mono inset-surface"
          />
        </div>
        <div>
          <label className="block text-[11.5px] font-medium mb-1">Timing jitter (%)</label>
          <input
            type="number"
            min={0}
            max={50}
            value={jitterPercent}
            onChange={(e) => setJitterPercent(Number(e.target.value))}
            className="w-full rounded-lg px-3 py-2 text-[13px] font-mono inset-surface"
          />
        </div>
        <div>
          <label className="block text-[11.5px] font-medium mb-1">Pixel jitter (px)</label>
          <input
            type="number"
            min={0}
            max={20}
            value={pixelJitter}
            onChange={(e) => setPixelJitter(Number(e.target.value))}
            className="w-full rounded-lg px-3 py-2 text-[13px] font-mono inset-surface"
          />
        </div>
        <div>
          <label className="block text-[11.5px] font-medium mb-1">Repeat (0=Loop)</label>
          <input
            type="number"
            min={0}
            value={repeatCount}
            onChange={(e) => setRepeatCount(Number(e.target.value))}
            className="w-full rounded-lg px-3 py-2 text-[13px] font-mono inset-surface"
          />
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-4 rounded-lg p-4 inset-surface">
        <div className="font-mono text-[12.5px] tabular-nums">
          Cursor ({status?.lastX ?? 0}, {status?.lastY ?? 0}) • Sent {status?.clicksSent ?? 0}
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select
            value={action}
            onChange={(e) => setAction(e.target.value)}
            className="rounded-lg px-3 py-2 text-[12px] card-surface"
          >
            <option value="left">Left click</option>
            <option value="right">Right click</option>
            <option value="double">Double click</option>
          </select>
          {status?.running || countdown !== null ? (
            <button
              onClick={stopClicker}
              className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 hover:bg-red-700 text-white px-4 py-2 text-[12.5px] font-medium"
            >
              <Square className="h-3.5 w-3.5" /> Stop (F6)
            </button>
          ) : (
            <>
              <button
                onClick={() => setCountdown(3)}
                className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
              >
                <Timer className="h-3.5 w-3.5" /> 3s Countdown
              </button>
              <button
                onClick={startImmediate}
                className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
              >
                <Play className="h-3.5 w-3.5" /> Start (F6)
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export function JobsPage({ jobs }: { jobs: JobRecord[] }) {
  const [drafts, setDrafts] = useState<
    { id: string; productTitle: string; status: string; draftUrl?: string; updatedAt: string; failureReason: string }[]
  >([]);

  useEffect(() => {
    api.loadFacebookDrafts().then(setDrafts).catch(() => {});
  }, [jobs]);

  const statusTone = (st: string) => {
    const low = st.toLowerCase();
    if (low === "completed" || low === "published" || low === "draft_saved") return "success";
    if (low === "failed" || low === "error") return "danger";
    if (low === "running") return "accent";
    return "warning";
  };

  const jobTypeLabel = (t: string) => {
    const map: Record<string, string> = {
      thunder_fast_listings: "Post listings",
      create_drafts: "Save drafts",
      publish_drafts: "Publish drafts",
      renew: "Renew active",
      deskpilot_sharded_campaign: "Assistant batch",
    };
    return map[t] || t.replace(/_/g, " ");
  };

  return (
    <div className="space-y-4 max-w-[1440px]">
      <div className="rounded-xl p-5 card-surface">
        <h2 className="text-[15px] font-semibold mb-4">Recent Runs ({jobs.length})</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-[12.5px]">
            <thead>
              <tr className="border-b text-[11.5px]" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                <th className="py-2 pr-3 font-medium">Account</th>
                <th className="py-2 pr-3 font-medium">Task</th>
                <th className="py-2 pr-3 font-medium">Status</th>
                <th className="py-2 pr-3 font-medium">Summary</th>
                <th className="py-2 font-medium text-right">Posted</th>
              </tr>
            </thead>
            <tbody>
              {jobs.map((j) => (
                <tr key={j.id} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                  <td className="py-2.5 pr-3 font-medium">{j.account}</td>
                  <td className="py-2.5 pr-3 text-[12px]">{jobTypeLabel(j.jobType)}</td>
                  <td className="py-2.5 pr-3">
                    <StatusPill tone={statusTone(j.status)}>{j.status}</StatusPill>
                  </td>
                  <td className="py-2.5 pr-3 max-w-[380px] truncate">{j.message}</td>
                  <td className="py-2.5 text-right font-mono tabular-nums">{j.published}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      <div className="rounded-xl p-5 card-surface">
        <h2 className="text-[15px] font-semibold mb-3">Facebook Drafts & Submissions ({drafts.length})</h2>
        {drafts.length === 0 ? (
          <div className="py-6 text-[12.5px]" style={{ color: "var(--text-muted)" }}>
            No recorded listing items yet.
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-[12.5px]">
              <thead>
                <tr className="border-b text-[11.5px]" style={{ borderColor: "var(--border)", color: "var(--text-muted)" }}>
                  <th className="py-2 pr-3 font-medium">Title</th>
                  <th className="py-2 pr-3 font-medium">Status</th>
                  <th className="py-2 pr-3 font-medium">Notes</th>
                  <th className="py-2 font-medium text-right">Updated</th>
                </tr>
              </thead>
              <tbody>
                {drafts.map((d) => (
                  <tr key={d.id} className="border-b last:border-0" style={{ borderColor: "var(--border)" }}>
                    <td className="py-2 pr-3 font-medium">
                      <div className="flex items-center gap-1.5">
                        <span>{d.productTitle}</span>
                        {d.draftUrl && (
                          <button
                            onClick={() => api.openExternalUrl(d.draftUrl!).catch(() => {})}
                            title="Open listing URL"
                            style={{ color: "var(--accent)" }}
                            className="inline-flex items-center hover:opacity-80"
                          >
                            <ExternalLink className="h-3 w-3" />
                          </button>
                        )}
                      </div>
                    </td>
                    <td className="py-2 pr-3">
                      <StatusPill tone={statusTone(d.status)}>{d.status}</StatusPill>
                    </td>
                    <td className="py-2 pr-3 max-w-[340px] truncate" style={{ color: "var(--text-secondary)" }}>
                      {d.failureReason || "OK"}
                    </td>
                    <td className="py-2 text-right font-mono text-[11px] tabular-nums" style={{ color: "var(--text-muted)" }}>
                      {d.updatedAt.slice(0, 19).replace("T", " ")}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  );
}

export function LogsPage() {
  const [lines, setLines] = useState<string[]>([]);

  const load = () => api.getLogs(250).then(setLines).catch(() => {});
  useEffect(() => {
    load();
  }, []);

  return (
    <div className="rounded-xl p-5 card-surface space-y-3 max-w-[1440px]">
      <div className="flex items-center justify-between">
        <h2 className="text-[15px] font-semibold">Activity Logs ({lines.length})</h2>
        <button onClick={load} className="inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-[12px] btn-secondary">
          <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.65} /> Refresh
        </button>
      </div>
      <pre className="rounded-lg p-4 inset-surface font-mono text-[11.5px] max-h-[540px] overflow-auto whitespace-pre-wrap">
        {lines.length === 0 ? "No log entries recorded yet." : lines.join("\n")}
      </pre>
    </div>
  );
}

export function MaintenancePage({ onRefresh }: { onRefresh: () => Promise<void> }) {
  const [browsers, setBrowsers] = useState<{ chrome: string; edge: string; ixbrowser: string } | null>(null);
  const [diagnostics, setDiagnostics] = useState<
    { name: string; passed: boolean; message: string; required: boolean }[]
  >([]);
  const [security, setSecurity] = useState<Awaited<ReturnType<typeof api.getSecurityPosture>> | null>(null);
  const [sysReq, setSysReq] = useState<Awaited<ReturnType<typeof api.getSystemRequirements>> | null>(null);
  const [auditLogs, setAuditLogs] = useState<
    { id: string; category: string; message: string; timestamp: string; delivered: boolean }[]
  >([]);
  const [showTech, setShowTech] = useState(false);
  const [busy, setBusy] = useState(false);

  const loadAll = useCallback(() => {
    api.detectBrowsers().then(setBrowsers).catch(() => {});
    api.runDiagnostics().then(setDiagnostics).catch(() => {});
    api.getSecurityPosture().then(setSecurity).catch(() => {});
    api.getSystemRequirements().then(setSysReq).catch(() => {});
    api
      .listTelemetryAudit()
      .then((rows) => {
        if (Array.isArray(rows)) {
          setAuditLogs(
            rows.slice(0, 8).map((r, i) => ({
              id: r.crashId || String(i),
              category: r.errorType || "report",
              message: r.errorMessage || "",
              timestamp: r.timestamp || "",
              delivered: Boolean(r.deliveredFirestore || r.deliveredWebhook),
            })),
          );
        }
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const diagnosticsLoaded = diagnostics.length > 0 && sysReq !== null;
  const failedRequired = diagnostics.filter((d) => d.required && !d.passed);
  const allReady = diagnosticsLoaded && failedRequired.length === 0 && (sysReq?.meetsMinimum ?? false);

  return (
    <div className="space-y-4 max-w-[920px]">
      <div className="rounded-xl p-6 card-surface space-y-4">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <CheckCircle2
                className={`h-5 w-5 ${!diagnosticsLoaded ? "text-slate-400" : allReady ? "text-emerald-500" : "text-amber-500"}`}
                strokeWidth={1.75}
              />
              <h2 className="type-section">
                {!diagnosticsLoaded
                  ? "Checking system health..."
                  : allReady
                    ? "Everything is ready"
                    : `${failedRequired.length} item(s) need attention`}
              </h2>
            </div>
            <p className="text-[13px]" style={{ color: "var(--text-secondary)" }}>
              {sysReq
                ? `Your PC can smoothly run up to ${sysReq.recommendedMaxWorkers} Facebook window${sysReq.recommendedMaxWorkers === 1 ? "" : "s"} at the same time.`
                : "Checking your computer and browser setup..."}
            </p>
          </div>
          <StatusPill tone={!diagnosticsLoaded ? "neutral" : allReady ? "success" : "warning"}>
            {!diagnosticsLoaded ? "Checking..." : allReady ? "Healthy" : `${failedRequired.length} issue(s)`}
          </StatusPill>
        </div>

        <div className="grid sm:grid-cols-3 gap-3">
          <div className="rounded-lg p-3.5 inset-surface">
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>Browser</div>
            <div className="text-[13.5px] font-semibold mt-0.5">
              {browsers?.chrome ? "Chrome ready" : browsers?.edge ? "Edge ready" : "Not found"}
            </div>
          </div>
          <div className="rounded-lg p-3.5 inset-surface">
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>Account Protection</div>
            <div className="text-[13.5px] font-semibold mt-0.5">
              {security?.clockIntegrityOk ? "Active & locked" : "Checking..."}
            </div>
          </div>
          <div className="rounded-lg p-3.5 inset-surface">
            <div className="text-[11.5px]" style={{ color: "var(--text-muted)" }}>App Checks</div>
            <div className="text-[13.5px] font-semibold tabular-nums mt-0.5">
              {diagnostics.filter((d) => d.passed).length} of {diagnostics.length} passed
            </div>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5 pt-1">
          <button
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                const res = await api.selfHealSystem();
                toast.success(
                  `App checked & repaired (${res.removedFiles} old file(s) cleared, ${Math.round(res.freedBytes / 1024)} KB freed).`,
                );
                loadAll();
                await onRefresh();
              } catch (e) {
                toast.error(String(e));
              } finally {
                setBusy(false);
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-primary"
          >
            <ShieldCheck className="h-4 w-4" strokeWidth={1.65} /> Check &amp; repair app
          </button>
          <button
            disabled={busy}
            onClick={async () => {
              setBusy(true);
              try {
                const res = await api.cleanMaintenance();
                toast.success(`Cleared ${res.removedFiles} temporary file(s), freed ${Math.round(res.freedBytes / 1024)} KB.`);
                await onRefresh();
              } catch (e) {
                toast.error(String(e));
              } finally {
                setBusy(false);
              }
            }}
            className="inline-flex items-center gap-1.5 rounded-lg px-4 py-2 text-[12.5px] btn-secondary"
          >
            <Trash className="h-4 w-4" strokeWidth={1.65} /> Clean temporary files
          </button>
          <button
            type="button"
            onClick={loadAll}
            className="inline-flex items-center gap-1.5 rounded-lg px-3.5 py-2 text-[12.5px] btn-secondary"
          >
            <RefreshCw className="h-3.5 w-3.5" strokeWidth={1.65} /> Refresh
          </button>
        </div>
      </div>

      {/* Quiet Technical Info disclosure — hidden unless clicked */}
      <div className="rounded-xl card-surface overflow-hidden">
        <button
          type="button"
          onClick={() => setShowTech((v) => !v)}
          className="w-full px-5 py-3 flex items-center justify-between text-[12px] font-medium"
          style={{ color: "var(--text-muted)" }}
        >
          <span className="inline-flex items-center gap-1.5">
            {showTech ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
            Technical info
          </span>
          <span className="font-mono text-[11px]">{showTech ? "Hide" : "Show"}</span>
        </button>

        {showTech && (
          <div className="px-5 pb-5 pt-2 space-y-4 border-t" style={{ borderColor: "var(--border)" }}>
            {sysReq && (
              <div className="space-y-2">
                <div className="text-[12.5px] font-semibold flex items-center gap-1.5">
                  <Cpu className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} />
                  PC Hardware Summary ({sysReq.overallTier})
                </div>
                <div className="grid sm:grid-cols-2 gap-2">
                  {sysReq.checks.map((c) => (
                    <div key={c.id} className="rounded-lg p-3 inset-surface flex items-start justify-between gap-2 text-[12px]">
                      <div className="min-w-0">
                        <div className="font-medium">{c.label}</div>
                        <div className="text-[11px] font-mono" style={{ color: "var(--text-secondary)" }}>
                          {c.detected} • Min: {c.required}
                        </div>
                      </div>
                      <StatusPill tone={c.status === "pass" ? "success" : c.status === "warn" ? "warning" : "danger"}>
                        {c.status}
                      </StatusPill>
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="space-y-2">
              <div className="text-[12.5px] font-semibold flex items-center gap-1.5">
                <Chrome className="h-3.5 w-3.5" style={{ color: "var(--text-muted)" }} />
                Detected Browsers
              </div>
              <div className="grid sm:grid-cols-3 gap-2 font-mono text-[11.5px]">
                <div className="rounded-lg p-2.5 inset-surface truncate" title={browsers?.chrome || ""}>
                  Chrome: {browsers?.chrome ? "Found" : "None"}
                </div>
                <div className="rounded-lg p-2.5 inset-surface truncate" title={browsers?.edge || ""}>
                  Edge: {browsers?.edge ? "Found" : "None"}
                </div>
                <div className="rounded-lg p-2.5 inset-surface truncate" title={browsers?.ixbrowser || ""}>
                  iXBrowser: {browsers?.ixbrowser ? "Found" : "None"}
                </div>
              </div>
            </div>

            {diagnostics.length > 0 && (
              <div className="space-y-2">
                <div className="text-[12.5px] font-semibold">Check Results</div>
                <div className="grid sm:grid-cols-2 gap-2">
                  {diagnostics.map((d) => (
                    <div key={d.name} className="rounded-lg p-2.5 inset-surface flex items-center justify-between gap-2 text-[11.5px]">
                      <span className="truncate">{d.name}</span>
                      <StatusPill tone={d.passed ? "success" : d.required ? "danger" : "neutral"}>
                        {d.passed ? "OK" : d.required ? "Fix" : "Optional"}
                      </StatusPill>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {auditLogs.length > 0 && (
              <div className="space-y-2">
                <div className="text-[12.5px] font-semibold">Recent Problem Reports ({auditLogs.length})</div>
                <div className="space-y-1.5">
                  {auditLogs.map((a) => (
                    <div key={a.id} className="rounded-lg px-3 py-2 inset-surface text-[11.5px] flex items-center justify-between gap-2">
                      <span className="truncate">{a.message || a.category}</span>
                      <span className="font-mono text-[10.5px] shrink-0" style={{ color: "var(--text-muted)" }}>
                        {a.delivered ? "Sent" : "Local"}
                      </span>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
