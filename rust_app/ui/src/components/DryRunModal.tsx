import { AlertTriangle, CheckCircle2, X, XCircle } from "lucide-react";
import type { DryRunReport } from "../types";

export function DryRunModal({
  report,
  onClose,
  onStartLive,
}: {
  report: DryRunReport | null;
  onClose: () => void;
  onStartLive: () => void;
}) {
  if (!report) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-[2px]">
      <div className="w-full max-w-[580px] rounded-xl card-surface p-5 shadow-xl space-y-4 craft-modal-enter">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="flex items-center gap-2 text-[12px]">
              <span className={report.valid ? "text-emerald-600 dark:text-emerald-400 font-medium" : "text-red-500 font-medium"}>
                {report.valid ? "Ready to post" : "Needs attention first"}
              </span>
              <span className="font-mono tabular-nums" style={{ color: "var(--text-muted)" }}>
                {report.passedChecks}/{report.totalChecks} passed
              </span>
            </div>
            <h2 className="mt-1 type-section text-[16px]">Quick Safety Check</h2>
            <p className="text-[12.5px]" style={{ color: "var(--text-secondary)" }}>
              {report.summary}
            </p>
          </div>
          <button onClick={onClose} className="rounded-lg p-1.5 inset-surface">
            <X className="h-4 w-4" strokeWidth={1.65} />
          </button>
        </div>

        <div className="max-h-[320px] overflow-y-auto space-y-2 pr-1">
          {report.items.map((item, idx) => (
            <div key={idx} className="flex items-start gap-3 rounded-lg p-3 inset-surface">
              {item.status === "passed" ? (
                <CheckCircle2 className="h-4 w-4 text-emerald-600 dark:text-emerald-400 mt-0.5 shrink-0" strokeWidth={1.65} />
              ) : item.status === "warning" ? (
                <AlertTriangle className="h-4 w-4 text-amber-500 mt-0.5 shrink-0" strokeWidth={1.65} />
              ) : (
                <XCircle className="h-4 w-4 text-red-500 mt-0.5 shrink-0" strokeWidth={1.65} />
              )}
              <div className="min-w-0">
                <div className="text-[12.5px] font-medium">
                  <span className="font-mono text-[11px] mr-1.5" style={{ color: "var(--text-muted)" }}>
                    {item.category}
                  </span>
                  {item.name}
                </div>
                <div className="text-[12px]" style={{ color: "var(--text-secondary)" }}>
                  {item.message}
                </div>
              </div>
            </div>
          ))}
        </div>

        <div className="flex justify-end gap-2 pt-2">
          <button
            onClick={onClose}
            className="rounded-lg px-4 py-2 text-[12.5px] font-medium inset-surface"
          >
            Close
          </button>
          {report.valid && (
            <button
              onClick={() => {
                onClose();
                onStartLive();
              }}
              style={{ backgroundColor: "var(--accent)" }}
              className="rounded-lg hover:opacity-95 text-white px-4 py-2 text-[12.5px] font-medium"
            >
              Start Run
            </button>
          )}
        </div>
      </div>
    </div>
  );
}

export function ShortcutsModal({ open, onClose }: { open: boolean; onClose: () => void }) {
  if (!open) return null;
  const rows = [
    ["Ctrl + Shift + Space", "Open Assistant (Voice & Screen)"],
    ["Ctrl + K", "Quick search"],
    ["F2", "Renew active listings"],
    ["Ctrl + D", "Run quick safety check"],
    ["Ctrl + Shift + T", "Switch light and dark theme"],
    ["Ctrl + B", "Collapse or expand sidebar"],
    ["Shift + ?", "Show keyboard shortcuts"],
  ];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/50"
      onMouseDown={(e) => {
        if (e.target === e.currentTarget) onClose();
      }}
    >
      <div className="w-full max-w-[420px] rounded-xl card-surface p-5 shadow-xl space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-[15px] font-semibold">Keyboard Shortcuts</h2>
          <button onClick={onClose} className="rounded-lg p-1.5 inset-surface">
            <X className="h-4 w-4" strokeWidth={1.65} />
          </button>
        </div>
        <div className="space-y-1.5">
          {rows.map(([keys, desc]) => (
            <div key={keys} className="flex items-center justify-between rounded-lg px-3 py-2 inset-surface">
              <span className="text-[12.5px]">{desc}</span>
              <kbd className="rounded px-2 py-0.5 text-[11px] font-mono" style={{ backgroundColor: "var(--bg)", color: "var(--text-secondary)" }}>
                {keys}
              </kbd>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
