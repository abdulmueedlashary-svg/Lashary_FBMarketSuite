import { Download, X } from "lucide-react";
import type { ContextUsageTelemetry } from "../ipc";
import { toast } from "./ui/Toaster";

interface RawMessageSummary {
  id: string;
  role: "user" | "assistant";
  timestamp: string;
  preview: string;
  fullText?: string;
}

interface AriaContextInspectorProps {
  sessionTitle: string;
  provider: string;
  model: string;
  usage: ContextUsageTelemetry | null;
  messages: RawMessageSummary[];
  onClose: () => void;
}

function fmtNum(n: number | undefined): string {
  return (n ?? 0).toLocaleString();
}

function fmtTime(iso?: string): string {
  if (!iso) return "—";
  try {
    return new Date(iso).toLocaleString([], {
      month: "short",
      day: "numeric",
      hour: "numeric",
      minute: "2-digit",
    });
  } catch {
    return iso;
  }
}

/**
 * OpenCode-inspired Context Window & Session Telemetry Split Pane.
 * Uses Atelier semantic tokens for crisp Dark + Warm Porcelain Light Mode contrast,
 * labels provider-reported vs estimated tokens honestly, and exports full untruncated transcripts.
 */
export function AriaContextInspector({
  sessionTitle,
  provider,
  model,
  usage,
  messages,
  onClose,
}: AriaContextInspectorProps) {
  const userCount = messages.filter((m) => m.role === "user").length;
  const assistantCount = messages.filter((m) => m.role === "assistant").length;
  const createdAt = messages[0]?.timestamp;
  const lastAt = messages[messages.length - 1]?.timestamp;

  const isProviderMeasured = Boolean(usage && usage.totalTokens > 0);
  const estTotal = messages.reduce(
    (s, m) => s + Math.ceil((m.fullText ?? m.preview).length / 4) + 16,
    0,
  );
  const totalTokens = isProviderMeasured ? usage!.totalTokens : estTotal;
  const contextLimit = usage?.contextLimit ?? 131_072;
  const usagePct = isProviderMeasured
    ? usage!.usagePercent
    : Number(((totalTokens / Math.max(1, contextLimit)) * 100).toFixed(1));
  const inputTokens = isProviderMeasured ? usage!.inputTokens : null;
  const outputTokens = isProviderMeasured ? usage!.outputTokens : null;
  const reasoningTokens = isProviderMeasured ? usage!.reasoningTokens : null;
  const cacheReadTokens = isProviderMeasured ? usage!.cacheReadTokens : null;
  const cost = isProviderMeasured ? usage!.estimatedCostUsd : null;

  const handleExportSession = () => {
    const payload = {
      session: sessionTitle || "Aria Session",
      provider,
      model,
      measuredByProvider: isProviderMeasured,
      contextLimit,
      totalTokens,
      usagePercent: usagePct,
      inputTokens,
      outputTokens,
      reasoningTokens,
      cacheReadTokens,
      estimatedCostUsd: cost,
      messages: messages.map((m) => ({
        id: m.id,
        role: m.role,
        timestamp: m.timestamp,
        text: m.fullText ?? m.preview,
      })),
    };
    const blob = new Blob([JSON.stringify(payload, null, 2)], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `aria_context_${Date.now()}.json`;
    a.click();
    URL.revokeObjectURL(url);
    toast.success("Exported full session context snapshot.");
  };

  return (
    <aside
      className="flex w-[360px] xl:w-[440px] shrink-0 flex-col border-l overflow-hidden"
      style={{
        backgroundColor: "var(--surface)",
        borderColor: "var(--border)",
        color: "var(--text)",
      }}
    >
      <div
        className="flex items-center justify-between px-4 py-2.5 border-b shrink-0"
        style={{ borderColor: "var(--border)" }}
      >
        <div className="flex items-center gap-2 text-[12px] font-medium">
          <span className="h-3.5 w-3.5 rounded-full border-2 border-emerald-500 inline-block" />
          <span>Context</span>
          <span className="text-[11px] font-mono" style={{ color: "var(--text-muted)" }}>
            {usagePct.toFixed(1)}%{isProviderMeasured ? "" : " est."}
          </span>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-md p-1 inset-surface"
          style={{ color: "var(--text-secondary)" }}
          title="Close Context Inspector"
        >
          <X size={14} />
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-5 space-y-6">
        {!isProviderMeasured && (
          <div
            className="rounded-lg px-3 py-2 text-[11px] inset-surface"
            style={{ color: "var(--text-secondary)" }}
          >
            Provider did not return exact token headers for this turn; total token count is estimated from text length (~4 chars/token).
          </div>
        )}

        <div className="grid grid-cols-2 gap-x-6 gap-y-4 text-[12px]">
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Session</div>
            <div className="font-medium mt-0.5 truncate" title={sessionTitle}>
              {sessionTitle || "Untitled Session"}
            </div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Messages</div>
            <div className="font-semibold font-mono mt-0.5">{messages.length}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Provider</div>
            <div className="font-medium mt-0.5 truncate">{provider || "OpenCode"}</div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Model</div>
            <div className="font-medium mt-0.5 truncate">{model || "Auto"}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Context Limit</div>
            <div className="font-semibold font-mono mt-0.5">{fmtNum(contextLimit)}</div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>
              {isProviderMeasured ? "Total Tokens" : "Est. Tokens"}
            </div>
            <div className="font-semibold font-mono mt-0.5">{fmtNum(totalTokens)}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Usage</div>
            <div className="font-semibold font-mono mt-0.5" style={{ color: "var(--accent)" }}>
              {usagePct.toFixed(1)}%
            </div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Input Tokens</div>
            <div className="font-mono mt-0.5">{inputTokens !== null ? fmtNum(inputTokens) : "—"}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Output Tokens</div>
            <div className="font-mono mt-0.5">{outputTokens !== null ? fmtNum(outputTokens) : "—"}</div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Reasoning Tokens</div>
            <div className="font-mono mt-0.5">{reasoningTokens !== null ? fmtNum(reasoningTokens) : "—"}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Cache Read</div>
            <div className="font-mono mt-0.5">{cacheReadTokens !== null ? fmtNum(cacheReadTokens) : "—"}</div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>User / Assistant</div>
            <div className="font-mono mt-0.5">{userCount} / {assistantCount}</div>
          </div>

          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Reported Cost</div>
            <div className="font-semibold font-mono mt-0.5" style={{ color: "var(--accent)" }}>
              {cost !== null ? `$${cost.toFixed(4)}` : "—"}
            </div>
          </div>
          <div>
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Session Created</div>
            <div className="text-[11.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
              {fmtTime(createdAt)}
            </div>
          </div>

          <div className="col-span-2">
            <div className="text-[11px]" style={{ color: "var(--text-muted)" }}>Last Activity</div>
            <div className="text-[11.5px] mt-0.5" style={{ color: "var(--text-secondary)" }}>
              {fmtTime(lastAt)}
            </div>
          </div>
        </div>

        <div className="pt-4 border-t space-y-2.5" style={{ borderColor: "var(--border)" }}>
          <div className="flex items-center justify-between">
            <span className="text-[11.5px] font-medium" style={{ color: "var(--text-secondary)" }}>
              Raw messages
            </span>
            <button
              type="button"
              onClick={handleExportSession}
              className="inline-flex items-center gap-1.5 text-[11px] hover:underline"
              style={{ color: "var(--accent)" }}
            >
              <Download size={12} />
              Export full session
            </button>
          </div>
          <div className="space-y-1">
            {messages.length === 0 ? (
              <div className="text-[11.5px] py-4 text-center" style={{ color: "var(--text-muted)" }}>
                No messages in this session yet.
              </div>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className="flex items-center justify-between gap-2 px-2.5 py-2 rounded-lg inset-surface text-[11px]"
                >
                  <div className="flex items-center gap-2 min-w-0">
                    <span
                      className="font-semibold"
                      style={{ color: m.role === "user" ? "var(--accent)" : "var(--text)" }}
                    >
                      {m.role}
                    </span>
                    <span className="font-mono truncate" style={{ color: "var(--text-muted)" }}>
                      · {m.id}
                    </span>
                  </div>
                  <span className="text-[10.5px] shrink-0" style={{ color: "var(--text-muted)" }}>
                    {fmtTime(m.timestamp)}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </aside>
  );
}
