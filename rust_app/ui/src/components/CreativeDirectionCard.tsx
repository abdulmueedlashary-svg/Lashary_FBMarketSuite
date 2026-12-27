import { useEffect, useState } from "react";
import { Sparkles, Wand2 } from "lucide-react";
import type { CreativeDirectionPrompt } from "../ipc";

interface CreativeDirectionCardProps {
  prompt: CreativeDirectionPrompt;
  disabled?: boolean;
  onSubmitSpecs: (compiledPrompt: string) => void;
}

export function CreativeDirectionCard({
  prompt,
  disabled = false,
  onSubmitSpecs,
}: CreativeDirectionCardProps) {
  const [picks, setPicks] = useState<Record<string, string>>(() => {
    const init: Record<string, string> = {};
    for (const q of prompt.questions) {
      const rec = q.options.find((o) => o.recommended) || q.options[0];
      if (rec) init[q.id] = rec.id;
    }
    return init;
  });
  const [customDuration, setCustomDuration] = useState("");
  const [extraNote, setExtraNote] = useState("");
  const [launched, setLaunched] = useState(false);

  // Reset launched state if parent finishes / cancels / errors out so user can adjust & relaunch
  useEffect(() => {
    if (!disabled && launched) {
      const t = window.setTimeout(() => setLaunched(false), 1200);
      return () => window.clearTimeout(t);
    }
  }, [disabled, launched]);

  const handleLaunch = (useRecommendedOnly: boolean) => {
    setLaunched(true);
    if (useRecommendedOnly) {
      onSubmitSpecs(prompt.quickGeneratePrompt);
      return;
    }
    const specParts = prompt.questions
      .map((q) => {
        if (q.id === "duration" && customDuration.trim()) {
          return `duration=${customDuration.trim()}`;
        }
        return `${q.id}=${picks[q.id] || ""}`;
      })
      .join(", ");
    const notePart = extraNote.trim() ? ` — Extra direction: ${extraNote.trim()}` : "";
    onSubmitSpecs(`${prompt.subject}${notePart} [Specs: ${specParts}]`);
  };

  return (
    <div className="rounded-xl card-surface p-4 space-y-3.5">
      <div className="flex items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-[12.5px] font-semibold" style={{ color: "var(--text)" }}>
          <Wand2 size={14} style={{ color: "var(--accent)" }} />
          <span>Creative Direction Setup</span>
        </div>
        <span className="text-[10.5px]" style={{ color: "var(--text-muted)" }}>
          Pick options or enter any custom duration (e.g. 90s, 10m, 1h)
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
        {prompt.questions.map((q) => (
          <div key={q.id} className="space-y-1.5">
            <div className="text-[11px] font-medium" style={{ color: "var(--text-secondary)" }}>
              {q.title}
            </div>
            <div className="flex flex-wrap gap-1.5">
              {q.options.map((opt) => {
                const selected = picks[q.id] === opt.id && !(q.id === "duration" && customDuration.trim());
                return (
                  <button
                    key={opt.id}
                    type="button"
                    disabled={disabled || launched}
                    onClick={() => {
                      if (q.id === "duration") setCustomDuration("");
                      setPicks((p) => ({ ...p, [q.id]: opt.id }));
                    }}
                    className="px-2.5 py-1 rounded-lg text-[11.5px] font-medium border transition-colors"
                    style={
                      selected
                        ? {
                            backgroundColor: "var(--accent-soft)",
                            borderColor: "var(--accent-border)",
                            color: "var(--accent)",
                          }
                        : {
                            backgroundColor: "var(--inset)",
                            borderColor: "var(--border)",
                            color: "var(--text-secondary)",
                          }
                    }
                  >
                    {opt.label}
                    {opt.recommended && (
                      <span className="ml-1 text-[9.5px]" style={{ color: "var(--accent)" }}>
                        ★
                      </span>
                    )}
                  </button>
                );
              })}
            </div>
            {q.id === "duration" && (
              <input
                type="text"
                value={customDuration}
                disabled={disabled || launched}
                onChange={(e) => setCustomDuration(e.target.value)}
                placeholder="Or custom duration: e.g. 45s, 5m, 1h..."
                className="w-full rounded-lg inset-surface px-2.5 py-1 text-[11.5px] focus:outline-none"
                style={{ color: "var(--text)" }}
              />
            )}
          </div>
        ))}
      </div>

      <input
        type="text"
        value={extraNote}
        disabled={disabled || launched}
        onChange={(e) => setExtraNote(e.target.value)}
        placeholder="Optional tweak (e.g. 'golden-hour mist', 'slow tracking shot', 'include @Marcus')..."
        className="w-full rounded-lg inset-surface px-3 py-1.5 text-[12px] focus:outline-none"
        style={{ color: "var(--text)" }}
      />

      <div className="flex flex-wrap items-center gap-2 pt-0.5">
        <button
          type="button"
          disabled={disabled || launched}
          onClick={() => handleLaunch(false)}
          className="inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-[12px] font-semibold btn-primary disabled:opacity-50"
        >
          <Sparkles size={13} />
          <span>{launched ? "Launching Production..." : "Generate with My Choices"}</span>
        </button>
        <button
          type="button"
          disabled={disabled || launched}
          onClick={() => handleLaunch(true)}
          className="inline-flex items-center gap-1.5 rounded-xl px-3.5 py-2 text-[12px] font-medium btn-secondary disabled:opacity-50"
        >
          Use Recommended ★
        </button>
      </div>
    </div>
  );
}
