import { Check, Eye, Monitor, ShieldAlert, Square, X } from "lucide-react";
import type { ComputerUseRunReport } from "../ipc";
import { api } from "../ipc";
import { toast } from "./ui/Toaster";

interface SkydiveControlHudProps {
  running: boolean;
  activeWindow?: string | null;
  report?: ComputerUseRunReport | null;
  onAborted?: () => void;
  onApproveConfirmation?: () => void;
  onDismissReport?: () => void;
}

/**
 * Live Skydive Autonomous / Guide Desktop Control HUD.
 * Displays the active Windows app control-map target, step trace, confirmation buttons, and instant abort.
 */
export function SkydiveControlHud({
  running,
  activeWindow,
  report,
  onAborted,
  onApproveConfirmation,
  onDismissReport,
}: SkydiveControlHudProps) {
  if (!running && !report) return null;

  const handleAbort = async () => {
    try {
      await api.computerUseAbort();
      toast.info("Desktop control paused — you have full control.");
      onAborted?.();
    } catch {
      // ignore
    }
  };

  return (
    <div className="rounded-xl card-surface p-3 text-[12px]">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 min-w-0">
          <span
            className="flex h-7 w-7 shrink-0 items-center justify-center rounded-lg inset-surface"
            style={{ color: "var(--accent)" }}
          >
            {report?.mode === "guide" ? <Eye className="h-3.5 w-3.5" /> : <Monitor className="h-3.5 w-3.5" />}
          </span>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <span className="font-semibold" style={{ color: "var(--text)" }}>
                Desktop Operator {report?.mode === "guide" ? "(Guide Mode)" : "(Skydive)"}
              </span>
              {running && (
                <span
                  className="inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10.5px] font-medium"
                  style={{ backgroundColor: "var(--accent-soft)", color: "var(--accent)" }}
                >
                  <span className="h-1.5 w-1.5 rounded-full animate-pulse" style={{ backgroundColor: "var(--accent)" }} />
                  Live
                </span>
              )}
            </div>
            <p className="truncate text-[11px]" style={{ color: "var(--text-secondary)" }}>
              {activeWindow || report?.activeWindow || "Mapping Windows UIA controls (@e1..@eN)"}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2">
          <span className="hidden sm:inline text-[10.5px]" style={{ color: "var(--text-muted)" }}>
            Move mouse or press Esc to take over
          </span>
          {running ? (
            <button
              type="button"
              onClick={handleAbort}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-500/15 px-2.5 py-1 text-[11px] font-semibold text-rose-500 transition-colors hover:bg-rose-500/25"
            >
              <Square className="h-3 w-3 fill-current" />
              Stop Control
            </button>
          ) : (
            onDismissReport && (
              <button
                type="button"
                onClick={onDismissReport}
                className="rounded-md p-1 inset-surface"
                style={{ color: "var(--text-muted)" }}
                title="Dismiss desktop report"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            )
          )}
        </div>
      </div>

      {report?.requiresConfirmation && report.confirmationReason && (
        <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-[11.5px] text-amber-600 dark:text-amber-300">
          <div className="flex items-center gap-2 min-w-0">
            <ShieldAlert className="h-4 w-4 shrink-0" />
            <span>{report.confirmationReason}</span>
          </div>
          <div className="flex items-center gap-1.5 shrink-0">
            {onApproveConfirmation && (
              <button
                type="button"
                onClick={onApproveConfirmation}
                className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-semibold btn-primary"
              >
                <Check className="h-3 w-3" />
                Approve &amp; Continue
              </button>
            )}
            {onDismissReport && (
              <button
                type="button"
                onClick={onDismissReport}
                className="inline-flex items-center gap-1 rounded-lg px-2.5 py-1 text-[11px] font-medium btn-secondary"
              >
                Cancel
              </button>
            )}
          </div>
        </div>
      )}

      {report && report.steps.length > 0 && (
        <div className="mt-2.5 space-y-1 border-t pt-2" style={{ borderColor: "var(--border)" }}>
          {report.steps.slice(-4).map((st) => (
            <div key={st.step} className="flex items-center justify-between gap-2 text-[11px]">
              <span className="truncate" style={{ color: "var(--text-secondary)" }}>
                <strong style={{ color: "var(--text)" }}>#{st.step}</strong> {st.action.kind}
                {st.action.refId ? ` ${st.action.refId}` : ""} — {st.summary}
              </span>
              <span className={`shrink-0 text-[10px] font-medium ${st.ok ? "text-emerald-500" : "text-amber-500"}`}>
                {st.ok ? "OK" : "Paused"}
              </span>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
